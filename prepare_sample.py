import pandas as pd

df = pd.read_csv("Womens Clothing E-Commerce Reviews.csv")
df = df.dropna(subset=["Review Text"]).copy()
df["Title"] = df["Title"].fillna("")

parts = [df[df["Rating"] == r].sample(100, random_state=42) for r in [1, 2, 3, 4, 5]]
sample = pd.concat(parts).sample(frac=1, random_state=42).reset_index(drop=True)
sample.insert(0, "review_id", range(1, len(sample) + 1))

cols = ["review_id", "Clothing ID", "Age", "Title", "Review Text",
        "Rating", "Recommended IND", "Department Name", "Class Name"]
sample = sample[cols]
sample.to_csv("sample_500.csv", index=False)

print(sample.shape)
print(sample["Rating"].value_counts().sort_index())
print(sample["Department Name"].value_counts(dropna=False))
print("Average review length:", int(sample["Review Text"].str.len().mean()))
print(sample.head(3))