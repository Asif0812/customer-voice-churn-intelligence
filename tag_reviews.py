import os
import json
import time
import pandas as pd
from google import genai
from google.genai import types

# Project 7 ke ask.py mein jo model names the, wahi yahan likhna (agar alag hon)
MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
BATCH_SIZE = 20
RESULT_FILE = "tagged_results.json"

SENTIMENTS = {"Positive", "Neutral", "Negative"}
TOPICS = ["Size & Fit", "Quality & Material", "Style & Look", "Comfort",
          "Price & Value", "Color", "Delivery & Service", "Other"]
TOPIC_MAP = {t.lower(): t for t in TOPICS}
RISKS = {"High", "Medium", "Low"}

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

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise SystemExit("GEMINI_API_KEY set nahi hai. Pehle terminal mein chalao: set GEMINI_API_KEY=apni_key")
client = genai.Client(api_key=api_key)

df = pd.read_csv("sample_500.csv")
df["Title"] = df["Title"].fillna("")

if os.path.exists(RESULT_FILE):
    with open(RESULT_FILE, "r", encoding="utf-8") as f:
        results = json.load(f)
else:
    results = {}


def build_prompt(batch):
    lines = []
    for _, row in batch.iterrows():
        text = str(row["Review Text"]).replace("\n", " ")
        title = str(row["Title"]).replace("\n", " ")
        lines.append(f"[{int(row['review_id'])}] Title: {title} | Review: {text}")
    return RULES + "\n\nReviews:\n" + "\n".join(lines)


def call_models(prompt):
    last_error = None
    for model in MODELS:
        for attempt in range(2):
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
            except Exception as e:
                last_error = e
                print(f"   {model} fail (try {attempt + 1}): {str(e)[:120]}")
                time.sleep(10)
    raise last_error


def parse_and_validate(text, expected_ids):
    data = json.loads(text)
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
            good[str(rid)] = {
                "sentiment": sentiment,
                "topic": topic,
                "churn_risk": risk,
                "reason": str(item.get("reason", "")).strip(),
            }
    return good


pending = df[~df["review_id"].astype(str).isin(results.keys())]
print(f"Total: {len(df)} | Pehle se tagged: {len(results)} | Baaki: {len(pending)}")

batches = [pending.iloc[i:i + BATCH_SIZE] for i in range(0, len(pending), BATCH_SIZE)]

for n, batch in enumerate(batches, 1):
    ids = set(int(x) for x in batch["review_id"])
    try:
        text, model = call_models(build_prompt(batch))
        good = parse_and_validate(text, ids)
    except Exception as e:
        print("Roka gaya:", str(e)[:200])
        break
    results.update(good)
    with open(RESULT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print(f"Batch {n}/{len(batches)} done ({model}): {len(good)}/{len(batch)} tagged | total {len(results)}")
    if n == 1:
        for rid, tag in list(good.items())[:3]:
            print("  ", rid, tag)
    time.sleep(6)

if len(results) == len(df):
    tags = pd.DataFrame.from_dict(results, orient="index")
    tags.index = tags.index.astype(int)
    tags = tags.rename_axis("review_id").reset_index()
    final = df.merge(tags, on="review_id", how="left")
    final.to_csv("tagged_500.csv", index=False)
    print("\nSab tag ho gaya. tagged_500.csv ban gayi.")
    print(final["sentiment"].value_counts())
    print(final["topic"].value_counts())
    print(final["churn_risk"].value_counts())
    print(pd.crosstab(final["Rating"], final["churn_risk"]))
else:
    print(f"\n{len(df) - len(results)} reviews abhi baaki hain. Wahi command dobara chalao.")