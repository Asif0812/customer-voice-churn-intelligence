import re

import pandas as pd
import streamlit as st

from tagger import explain_error, get_client, tag_batch

st.set_page_config(page_title="Tag a review", page_icon="📝", layout="wide")

MAX_REVIEWS = 10
MAX_CHARS = 2000
RISK_LABELS = {"High": "🔴 High", "Medium": "🟠 Medium", "Low": "🟢 Low"}
EXAMPLES = {
    "Lovely but returned": (
        "The dress is beautiful and the fabric feels great, but the zipper broke the second time "
        "I wore it. I am sending it back."
    ),
    "Happy customer": (
        "Love this sweater. Soft, true to size and the color is exactly like the photo. "
        "I already ordered it in a second color."
    ),
    "Mixed review": (
        "The jeans look great but they run very small in the waist. I kept them and will try "
        "the next size up, hoping the fit is better."
    ),
}


def use_example():
    st.session_state["review_text"] = EXAMPLES[st.session_state["example_choice"]]


st.title("Tag a review")
st.write(
    "Paste one or more customer reviews. Gemini returns sentiment, the main topic, churn risk and a short reason."
)

st.warning(
    "Your review text is sent to Google's Gemini API using **your own API key**. "
    "Do not paste confidential or personal data. Your key is used only in this session and is not saved."
)

api_key = st.text_input(
    "Your Gemini API key",
    type="password",
    help="Create a free key at aistudio.google.com/apikey",
)

st.selectbox("Try an example", list(EXAMPLES), key="example_choice")
st.button("Use this example", on_click=use_example)

text = st.text_area(
    f"Reviews (separate several reviews with a blank line, up to {MAX_REVIEWS})",
    key="review_text",
    height=220,
)

if st.button("Tag reviews", type="primary"):
    reviews = [r.strip() for r in re.split(r"\n\s*\n", text) if r.strip()]
    st.session_state.pop("tag_result", None)
    if not api_key.strip():
        st.error("Paste your Gemini API key above.")
    elif not reviews:
        st.error("Paste at least one review.")
    elif len(reviews) > MAX_REVIEWS:
        st.error(f"Please paste at most {MAX_REVIEWS} reviews at a time. You pasted {len(reviews)}.")
    elif any(len(r) > MAX_CHARS for r in reviews):
        st.error(f"One review is longer than {MAX_CHARS} characters. Please shorten it.")
    else:
        batch = [{"id": i + 1, "title": "", "text": r} for i, r in enumerate(reviews)]
        try:
            with st.spinner("Asking Gemini..."):
                tags, model = tag_batch(get_client(api_key.strip()), batch)
        except Exception as e:  # noqa: BLE001
            st.error(explain_error(e))
        else:
            rows = []
            for item in batch:
                t = tags.get(item["id"])
                rows.append({
                    "#": item["id"],
                    "Review": item["text"][:110] + ("..." if len(item["text"]) > 110 else ""),
                    "Sentiment": t["sentiment"] if t else "-",
                    "Topic": t["topic"] if t else "-",
                    "Churn risk": RISK_LABELS[t["churn_risk"]] if t else "-",
                    "Reason": t["reason"] if t else "Gemini did not return a valid tag. Try again.",
                })
            st.session_state["tag_result"] = {"rows": rows, "model": model, "missing": len(batch) - len(tags)}

result = st.session_state.get("tag_result")
if result:
    st.subheader("Result")
    out = pd.DataFrame(result["rows"])
    st.dataframe(out, hide_index=True)
    if result["missing"]:
        st.warning(f"{result['missing']} review(s) did not get a valid tag. Press Tag reviews again.")
    st.download_button(
        "Download result as CSV",
        out.to_csv(index=False).encode("utf-8"),
        file_name="tagged_reviews.csv",
        mime="text/csv",
    )
    st.caption(f"Model used: {result['model']}")

st.info(
    "AI tags can be wrong. In a 30-review manual check on the Women's Clothing dataset, the tags matched my own "
    "labels for sentiment 86.7%, topic 73.3% and churn risk 86.7%. The topics are designed for clothing reviews, "
    "and the `reason` text can overstate what a review says."
)