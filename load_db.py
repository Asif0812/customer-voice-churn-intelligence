import sqlite3
import pandas as pd

pd.set_option("display.width", 200)

df = pd.read_csv("tagged_500.csv")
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

conn = sqlite3.connect("voice_churn.db")
df.to_sql("reviews", conn, if_exists="replace", index=False)

print(pd.read_sql("""
    SELECT COUNT(*) AS total_rows,
           COUNT(DISTINCT review_id) AS unique_ids,
           SUM(sentiment IS NULL) AS null_sentiment,
           SUM(topic IS NULL) AS null_topic,
           SUM(churn_risk IS NULL) AS null_risk
    FROM reviews
""", conn))

print(pd.read_sql("PRAGMA table_info(reviews)", conn)[["name", "type"]])

print(pd.read_sql("""
    SELECT churn_risk, COUNT(*) AS reviews, ROUND(AVG(rating), 2) AS avg_rating
    FROM reviews
    GROUP BY churn_risk
    ORDER BY reviews DESC
""", conn))

conn.close()