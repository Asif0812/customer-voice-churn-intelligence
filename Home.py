import streamlit as st

from common import load_data

st.set_page_config(page_title="Customer Voice & Churn Intelligence", page_icon="📊", layout="wide")

st.title("Customer Voice & Churn Intelligence")
st.write(
    "This app turns customer review text into churn-risk insight. Gemini tags each review with sentiment, "
    "topic and churn risk, and charts show where the risk sits. No machine-learning model is trained."
)

st.subheader("Pages")
c1, c2, c3 = st.columns(3)
with c1:
    st.page_link("pages/1_Dashboard.py", label="Dashboard", icon="📊")
    st.caption("Explore 500 tagged clothing reviews with filters, charts, a hidden-risk table and a review explorer.")
with c2:
    st.page_link("pages/2_Tag_a_review.py", label="Tag a review", icon="📝")
    st.caption("Paste one or more reviews and see Gemini's sentiment, topic and churn-risk tags (your own API key).")
with c3:
    st.page_link("pages/3_Upload_CSV.py", label="Upload your reviews", icon="📤")
    st.caption("Upload a CSV or Excel file (up to 200 reviews) and get a dashboard built from Gemini's tags.")

try:
    df = load_data()
except FileNotFoundError:
    df = None

if df is not None:
    high = df[df["churn_risk"] == "High"]
    top_two = high["topic"].isin(["Size & Fit", "Quality & Material"]).mean() * 100
    hidden = int(((df["rating"] >= 4) & (df["churn_risk"] == "High")).sum())
    st.subheader("What the 500-review sample shows")
    st.markdown(
        f"- Size & Fit and Quality & Material account for about **{top_two:.0f}%** of all high-risk reviews.\n"
        f"- **{hidden} reviews rated 4 stars** are still tagged high risk because the text describes a return or a serious problem.\n"
        "- The sample is balanced (100 reviews per star rating), so percentages describe the sample, not the whole store."
    )

st.caption("Built by Asif Raza")