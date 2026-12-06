import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 80)

mine = pd.read_excel("accuracy_check.xlsx")
key = pd.read_csv("accuracy_answer_key.csv")

my_cols = ["my_sentiment", "my_topic", "my_churn_risk"]
blank = int(mine[my_cols].isna().any(axis=1).sum())
if blank:
    raise SystemExit(f"{blank} reviews ke labels khali hain. Excel mein bharo, save karo aur dobara chalao.")

df = mine.merge(key, on="review_id", how="left")
if df["sentiment"].isna().any():
    raise SystemExit("review_id match nahi hua. Shayad make_accuracy_sheet.py dobara chala diya tha.")

for c in my_cols:
    df[c] = df[c].astype(str).str.strip()

df["sentiment_ok"] = df["my_sentiment"] == df["sentiment"]
df["topic_ok"] = df["my_topic"] == df["topic"]
df["risk_ok"] = df["my_churn_risk"] == df["churn_risk"]
df["all_ok"] = df["sentiment_ok"] & df["topic_ok"] & df["risk_ok"]

order = {"Low": 0, "Medium": 1, "High": 2}
df["risk_diff"] = df["churn_risk"].map(order) - df["my_churn_risk"].map(order)
n = len(df)


def show(label, col):
    k = int(df[col].sum())
    print(f"{label}: {k}/{n} = {100 * k / n:.1f}%")


print(f"\n=== Accuracy ({n} reviews) ===")
show("Sentiment", "sentiment_ok")
show("Topic", "topic_ok")
show("Churn risk", "risk_ok")
show("Teeno sahi", "all_ok")
print(f"Churn risk mein High vs Low ka bada ulta farq: {int((df['risk_diff'].abs() == 2).sum())}")
print(f"Gemini mere se zyada sakht (risk upar): {int((df['risk_diff'] > 0).sum())} | zyada naram (risk neeche): {int((df['risk_diff'] < 0).sum())}")

print("\n=== Churn risk: meri taraf se (rows) vs Gemini (columns) ===")
print(pd.crosstab(df["my_churn_risk"], df["churn_risk"]))

print("\n=== Rating ke hisaab se churn risk (sum = sahi, count = total) ===")
print(df.groupby("Rating")["risk_ok"].agg(["sum", "count"]))

bad = df[~df["all_ok"]]
print(f"\n=== Mismatch wale reviews ({len(bad)}) ===")
for _, r in bad.iterrows():
    print(f"\nreview_id {r['review_id']} | rating {r['Rating']} | recommended {r['Recommended IND']}")
    print(f"  Me    : {r['my_sentiment']} / {r['my_topic']} / {r['my_churn_risk']}")
    print(f"  Gemini: {r['sentiment']} / {r['topic']} / {r['churn_risk']}  ({r['reason']})")
    print(f"  Text  : {str(r['review_text'])[:180]}")

df.to_csv("accuracy_results.csv", index=False, encoding="utf-8-sig")
print("\naccuracy_results.csv save ho gayi.")