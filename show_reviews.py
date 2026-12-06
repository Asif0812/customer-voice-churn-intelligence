import sys
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

df = pd.read_csv("tagged_500.csv")
for rid in [70, 217, 320]:
    r = df[df["review_id"] == rid].iloc[0]
    print(f"review_id {rid} | rating {r['Rating']} | recommended {r['Recommended IND']}")
    print(f"  Reason: {r['reason']}")
    print(f"  Text  : {r['Review Text']}\n")