import pandas as pd
import streamlit as st

DATA_FILE = "tagged_500.csv"
RISK_ORDER = ["High", "Medium", "Low"]
RISK_COLORS = ["#EF4444", "#F59E0B", "#22C55E"]
SENT_ORDER = ["Negative", "Neutral", "Positive"]
SENT_COLORS = ["#EF4444", "#94A3B8", "#22C55E"]
AGE_ORDER = ["Under 30", "30-39", "40-49", "50-59", "60+"]


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)
    df = df.rename(columns={
        "Clothing ID": "clothing_id",
        "Age": "age",
        "Title": "title",
        "Review Text": "review_text",
        "Rating": "rating",
        "Recommended IND": "recommended",
        "Department Name": "department",
        "Class Name": "class_name",
    })
    df["title"] = df["title"].fillna("")
    df["department"] = df["department"].fillna("Unknown")
    df["class_name"] = df["class_name"].fillna("Unknown")
    df["age_band"] = pd.cut(
        df["age"], bins=[0, 29, 39, 49, 59, 200], labels=AGE_ORDER
    ).astype(str)
    return df