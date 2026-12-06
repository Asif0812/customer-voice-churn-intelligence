import json
import time

from google import genai
from google.genai import types

MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
SENTIMENTS = ["Positive", "Neutral", "Negative"]
TOPICS = [
    "Size & Fit", "Quality & Material", "Style & Look", "Comfort",
    "Price & Value", "Color", "Delivery & Service", "Other",
]
RISKS = ["High", "Medium", "Low"]
TOPIC_MAP = {t.lower(): t for t in TOPICS}
BATCH_SIZE = 20

RULES = """You tag customer reviews of women's clothing for a business analysis.
For EACH review return one JSON object with these fields:
- review_id: copy the id exactly as given (integer)
- sentiment: exactly one of Positive, Neutral, Negative
- topic: the MAIN thing the review is about, exactly one of:
  Size & Fit, Quality & Material, Style & Look, Comfort, Price & Value, Color, Delivery & Service, Other
- churn_risk: exactly one of High, Medium, Low
  High = customer is clearly unhappy and likely to stop buying (returned the item, says never again, strong disappointment)
  Medium = mixed feelings or a real problem, but may buy again
  Low = satisfied, likely to buy again
- reason: max 12 words explaining the tags

Judge ONLY from the review text. Return ONLY a JSON array with one object per review, in the same order. No extra text."""


def get_client(api_key):
    return genai.Client(api_key=api_key)


def build_prompt(batch):
    lines = []
    for item in batch:
        text = str(item["text"]).replace("\n", " ")
        title = str(item.get("title", "")).replace("\n", " ")
        lines.append(f"[{int(item['id'])}] Title: {title} | Review: {text}")
    return RULES + "\n\nReviews:\n" + "\n".join(lines)


def call_models(client, prompt, retries=2, wait=5):
    """Try each model in turn. Key and quota problems are raised at once because retrying will not fix them."""
    last_error = None
    for model in MODELS:
        for _ in range(retries):
            try:
                resp = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0,
                    ),
                )
                return resp.text, model
            except Exception as e:  # noqa: BLE001
                last_error = e
                msg = str(e)
                if any(k in msg for k in (
                    "API key", "API_KEY", "INVALID_ARGUMENT", "PERMISSION_DENIED",
                    "UNAUTHENTICATED", "RESOURCE_EXHAUSTED", "429",
                )):
                    raise
                time.sleep(wait)
    raise last_error


def parse_and_validate(text, expected_ids):
    """Keep only tags whose values are inside the allowed lists. Returns {review_id: tags}."""
    data = json.loads(text)
    if isinstance(data, dict):
        lists = [v for v in data.values() if isinstance(v, list)]
        data = lists[0] if lists else []
    good = {}
    for item in data:
        try:
            rid = int(item["review_id"])
            sentiment = str(item["sentiment"]).strip().title()
            risk = str(item["churn_risk"]).strip().title()
            topic = TOPIC_MAP.get(str(item["topic"]).strip().lower())
        except (KeyError, TypeError, ValueError):
            continue
        if rid in expected_ids and sentiment in SENTIMENTS and risk in RISKS and topic:
            good[rid] = {
                "sentiment": sentiment,
                "topic": topic,
                "churn_risk": risk,
                "reason": str(item.get("reason", "")).strip(),
            }
    return good


def tag_batch(client, batch):
    """batch = list of {'id': int, 'title': str, 'text': str}. Returns (tags_by_id, model_used)."""
    text, model = call_models(client, build_prompt(batch))
    ids = {int(item["id"]) for item in batch}
    return parse_and_validate(text, ids), model


def explain_error(e):
    msg = str(e)
    if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
        return "Gemini's free limit was reached. Wait a few minutes and try again."
    if "API key" in msg or "API_KEY" in msg or "INVALID_ARGUMENT" in msg:
        return "Gemini did not accept this API key. Check that you pasted the full key."
    if "PERMISSION_DENIED" in msg or "UNAUTHENTICATED" in msg:
        return "This API key does not have permission to use Gemini."
    if "NOT_FOUND" in msg or "404" in msg:
        return "The Gemini model names in tagger.py are no longer available. Update the MODELS list."
    if isinstance(e, json.JSONDecodeError):
        return "Gemini returned a reply that could not be read. Try again."
    return f"Something went wrong: {msg[:200]}"