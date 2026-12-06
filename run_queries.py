import os
import re
import sqlite3
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 20)

with open("queries.sql", "r", encoding="utf-8-sig") as f:
    text = f.read()

blocks = re.split(r"^-- name:\s*", text, flags=re.MULTILINE)[1:]
os.makedirs("powerbi_data", exist_ok=True)

conn = sqlite3.connect("voice_churn.db")
for block in blocks:
    name, _, sql = block.partition("\n")
    name = name.strip()
    sql = sql.strip().rstrip(";")
    df = pd.read_sql(sql, conn)
    df.to_csv(f"powerbi_data/{name}.csv", index=False, encoding="utf-8-sig")
    print(f"\n=== {name} ({len(df)} rows) ===")
    print(df.head(10).to_string(index=False, max_colwidth=60))
conn.close()

print(f"\nKul {len(blocks)} queries chali. CSV files powerbi_data folder mein hain.")