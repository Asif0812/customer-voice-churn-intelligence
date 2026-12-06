import sys
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

df = pd.read_csv("tagged_500.csv")
h = df[(df["Rating"] >= 4) & (df["churn_risk"] == "High")].copy()

words = ["return", "send back", "sent back", "exchange", "refund", "gave away", "give away", "donat"]


def context(text):
    low = text.lower()
    for w in words:
        i = low.find(w)
        if i != -1:
            return text[max(0, i - 80): i + 80].replace("\n", " ")
    return ""


h["ctx"] = h["Review Text"].apply(context)
h["mentions_return"] = h["ctx"] != ""

print(f"{len(h)} reviews | text mein return jaisa shabd: {int(h['mentions_return'].sum())}\n")
for _, r in h.sort_values("review_id").iterrows():
    print(f"review_id {r['review_id']} | return shabd: {r['mentions_return']}")
    print(f"  Reason : {r['reason']}")
    print(f"  Shuru  : {str(r['Review Text'])[:200]}")
    if r["mentions_return"]:
        print(f"  Return wali jagah: ...{r['ctx']}...")
    print()