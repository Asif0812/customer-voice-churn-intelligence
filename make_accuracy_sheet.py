import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.datavalidation import DataValidation

df = pd.read_csv("tagged_500.csv")
df["Title"] = df["Title"].fillna("")

parts = [df[df["Rating"] == r].sample(6, random_state=7) for r in [1, 2, 3, 4, 5]]
sample = pd.concat(parts).sample(frac=1, random_state=7).reset_index(drop=True)

sheet = sample[["review_id", "Title", "Review Text"]].copy()
sheet.columns = ["review_id", "title", "review_text"]
sheet["my_sentiment"] = ""
sheet["my_topic"] = ""
sheet["my_churn_risk"] = ""
sheet.to_excel("accuracy_check.xlsx", index=False)

key = sample[["review_id", "Rating", "Recommended IND", "sentiment", "topic", "churn_risk", "reason"]]
key.to_csv("accuracy_answer_key.csv", index=False)

wb = load_workbook("accuracy_check.xlsx")
ws = wb.active


def add_dropdown(col, options):
    dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col}2:{col}{len(sheet) + 1}")


add_dropdown("D", ["Positive", "Neutral", "Negative"])
add_dropdown("E", ["Size & Fit", "Quality & Material", "Style & Look", "Comfort",
                   "Price & Value", "Color", "Delivery & Service", "Other"])
add_dropdown("F", ["High", "Medium", "Low"])

for col, width in zip("ABCDEF", [10, 30, 90, 14, 22, 16]):
    ws.column_dimensions[col].width = width
for row in ws.iter_rows(min_row=2):
    for cell in row[:3]:
        cell.alignment = Alignment(wrap_text=True, vertical="top")

wb.save("accuracy_check.xlsx")

print(len(sheet), "reviews chune gaye")
print(sample["Rating"].value_counts().sort_index())
print("accuracy_check.xlsx aur accuracy_answer_key.csv ban gayi")