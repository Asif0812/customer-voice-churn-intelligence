import pandas as pd

df = pd.read_csv("Womens Clothing E-Commerce Reviews.csv")
print(df.shape)
print(df.columns.tolist())
print(df.isna().sum())
print(df["Rating"].value_counts().sort_index())
print(df["Review Text"].dropna().head(3).tolist())