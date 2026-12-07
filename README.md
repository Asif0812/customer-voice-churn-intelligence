\# Customer Voice \& Churn Intelligence Engine



Turns raw customer reviews into churn-risk insight, with \*\*no machine-learning model\*\*. Gemini tags each review, SQL analyses the tags, and the results are shown in a Power BI dashboard and an interactive Streamlit app.



\*\*Live app:\*\* https://customer-voice-churn.streamlit.app/



Author: Asif Raza



\---



\## Business problem



Star ratings hide \*why\* customers are unhappy and \*who\* is likely to leave. A 4-star review can still describe a return or a defect. This project reads the review text, tags it, and shows where churn risk is concentrated, so a retailer knows which problems to fix first.



> "Churn risk" here is a judgement made from the review text. The dataset has no purchase history, so real churn is not observed.



\## What is in this project



| Part | What it is |

|---|---|

| Analysis pipeline | Python scripts for sampling, Gemini tagging, a SQLite database and 9 SQL queries |

| Power BI dashboard | 2 pages (`project8\_dashboard.pbix`) |

| Streamlit app | 3 pages: an interactive dashboard, a "tag a review" tool and a "tag your own CSV" tool |

| Accuracy check | A blind manual check of 30 reviews |



\## Dataset



\[Women's E-Commerce Clothing Reviews](https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews) on Kaggle: 23,486 reviews, 11 columns.



\*\*Sample used:\*\* 500 reviews.

\- 845 reviews with missing text were dropped.

\- 100 reviews were drawn at random from each star rating (1 to 5), `random\_state=42`.

\- The sample is \*\*balanced by rating\*\*, so percentages describe the sample, not the whole store. The original data is heavily skewed towards 5-star reviews.



\## Pipeline



```

Kaggle CSV

&#x20;  |  prepare\_sample.py      500 balanced reviews

&#x20;  v

sample\_500.csv

&#x20;  |  tag\_reviews.py         Gemini tagging, 20 reviews per call, saved after every batch

&#x20;  v

tagged\_results.json / tagged\_500.csv

&#x20;  |  load\_db.py             load into SQLite

&#x20;  v

voice\_churn.db

&#x20;  |  queries.sql + run\_queries.py     9 SQL queries, results exported to CSV

&#x20;  v

powerbi\_data/\*.csv

&#x20;  |  project8\_dashboard.pbix          Power BI dashboard (2 pages)

&#x20;  |  Home.py + pages/                 Streamlit app

&#x20;  v

Accuracy check: make\_accuracy\_sheet.py -> manual labels -> score\_accuracy.py

```



\## How the tagging works



\- Model: `gemini-3.5-flash-lite` through the `google-genai` library (the app falls back to `gemini-3.1-flash-lite`).

\- Each review gets \*\*sentiment\*\* (Positive / Neutral / Negative), \*\*topic\*\* (one of 8: Size \& Fit, Quality \& Material, Style \& Look, Comfort, Price \& Value, Color, Delivery \& Service, Other), \*\*churn risk\*\* (High / Medium / Low) and a short \*\*reason\*\*.

\- The star rating is \*\*not\*\* shown to the model. It tags from the text only, so the rating stays available as an independent check.

\- 500 reviews go in batches of 20 (25 calls), which fits inside free-tier limits.

\- Results are written to `tagged\_results.json` after every batch, so an interrupted run continues where it stopped.

\- Every tag is validated against the allowed values. A tag outside the allowed list is rejected, not guessed.

\- The same logic lives in `tagger.py` and powers the Streamlit pages.



\## Key findings (500-review balanced sample)



| # | Finding |

|---|---|

| 1 | \*\*Size \& Fit and Quality \& Material drive the risk.\*\* Together they account for 173 of the 229 high-risk reviews (about 75%). |

| 2 | \*\*Quality \& Material is the riskiest topic:\*\* 80 of 120 reviews (66.7%) are high risk. Comfort is the safest: 3 of 32 (9.4%). |

| 3 | \*\*Bottoms is the riskiest department\*\* (44 of 75, 58.7%), followed by Dresses (50.0%). Tops is 39.4%. At class level, Pants is highest at 64.5% (20 of 31). |

| 4 | \*\*14 reviews rated 4 stars are tagged high risk.\*\* In 11 of them the text says the item was returned or is being sent back. The other three describe a repeated hole defect, an in-store try-on where the shirt was too short, and an itchy fabric. A rating-only view would miss these customers. |

| 5 | \*\*Tags agree with the dataset's own `Recommended` flag.\*\* Of 258 reviews that do not recommend the item, 203 (78.7%) are high risk. Of 242 that recommend it, 181 (74.8%) are low risk. |

| 6 | \*\*Tags track ratings without seeing them.\*\* 5-star reviews: 0 high risk out of 100. 1-star reviews: 86 high risk out of 100. |



Groups with very few reviews (Delivery \& Service has 1, Trend has 5) are not interpreted.



\## Dashboards



\### Power BI



Page 1: overview (KPI cards, risk by topic, risk by department, filters).



!\[Dashboard page 1](screenshots/dashboard\_page1.png)



Page 2: deep dive (sentiment by topic, rating vs churn risk, hidden-risk reviews).



!\[Dashboard page 2](screenshots/dashboard\_page2.png)



\### Streamlit app



| Page | What it does |

|---|---|

| Dashboard | Filters, KPI cards, risk by topic, department, class and age band, sentiment, rating vs risk, hidden-risk table, review explorer with search and CSV download, and a method and accuracy tab |

| Tag a review | Paste 1 to 10 reviews and get sentiment, topic, churn risk and reason from Gemini |

| Upload your reviews | Upload a CSV or Excel file, pick the review text column, tag up to 200 reviews in batches (progress is saved if a run stops) and get a dashboard built from the tags |



The two Gemini pages ask the visitor for \*\*their own API key\*\*. The key is used only in that session and is never stored, and the author's key is never used. Review text is sent to Google's Gemini API, so confidential data should not be uploaded.



\## Tagging accuracy (manual check)



\*\*Method\*\*

\- 30 reviews drawn at random, 6 from each star rating (`random\_state=7`).

\- I labelled them myself, blind: the sheet showed only the review text, not the star rating and not Gemini's tags.

\- Labels were then compared with Gemini's tags. I did not change any label after seeing the results.



\*\*Results\*\*



| Measure | Agreement | Approx. 95% interval |

|---|---|---|

| Sentiment | 26 / 30 (86.7%) | 70% to 95% |

| Topic | 22 / 30 (73.3%) | 56% to 86% |

| Churn risk | 26 / 30 (86.7%) | 70% to 95% |

| All three correct | 18 / 30 (60.0%) | n/a |



\*\*Error analysis\*\*

\- \*\*No severe churn-risk errors.\*\* Zero High-vs-Low flips. All 4 churn-risk mismatches are High vs Medium, two in each direction, so there is no sign of a one-sided bias in this sample.

\- \*\*All 4 churn-risk mismatches are 3-star reviews.\*\* On 1, 2, 4 and 5-star reviews, risk agreement was 24 of 24. Mixed reviews ("beautiful fabric but it arrived with holes") are where a human and the model disagree.

\- \*\*All 4 sentiment mismatches involve Neutral.\*\* There were no Positive vs Negative flips.

\- \*\*Topic is the weakest tag (8 mismatches).\*\* Many reviews cover more than one topic, so "main topic" is subjective. Four of the 8 involve Size \& Fit versus another topic, and in several cases both labels are defensible.

\- \*\*The `reason` text can overstate the evidence.\*\* In reviews 282 and 320, Gemini's reason mentions a return that the review text does not state. The tags are the primary output; the reason is a helper note, not proof.



\## Limitations



\- The sample is balanced by rating, so overall percentages (for example 45.8% high risk) are not store-wide rates.

\- Churn risk is an LLM judgement from text, not observed customer behaviour.

\- The accuracy check uses 30 reviews and one annotator (the author), who also wrote the label definitions. The intervals above show how wide the uncertainty is.

\- Accuracy was measured only on this clothing dataset. The topic list is designed for clothing reviews, so other products will need a different list.

\- This dataset is about products, so Delivery \& Service reviews are almost absent (1 review).

\- Some long reviews in the source data appear cut off, which can lose context for tagging.



\## Run it yourself



```

pip install -r requirements.txt

streamlit run Home.py

```



The app reads `tagged\_500.csv`, which is included. To rebuild the analysis from scratch:



1\. Download the Kaggle CSV into the project folder (it is not included in this repository).

2\. Set your Gemini key as an environment variable (never commit it): `set GEMINI\_API\_KEY=your\_key` on Windows.

3\. Run in order:

&#x20;  ```

&#x20;  python prepare\_sample.py

&#x20;  python tag\_reviews.py

&#x20;  python load\_db.py

&#x20;  python run\_queries.py

&#x20;  ```

4\. Open `project8\_dashboard.pbix` in Power BI Desktop (it reads `powerbi\_data/powerbi\_reviews.csv`).



\## Project structure



```

Home.py, pages/          Streamlit app (3 pages)

common.py                shared data loading and colours

tagger.py                Gemini tagging logic used by the app

.streamlit/config.toml   dark theme

requirements.txt         app dependencies

check\_data.py            quick look at the raw dataset

prepare\_sample.py        build the 500-review balanced sample

tag\_reviews.py           Gemini tagging with batching, validation and resume

load\_db.py               load tagged data into SQLite

queries.sql              9 analysis queries

run\_queries.py           run the queries and export CSVs

make\_accuracy\_sheet.py   build the blind labelling sheet

score\_accuracy.py        compare manual labels with Gemini tags

check\_hidden\_risk.py     read the hidden-risk reviews' text

show_reviews.py          print the full text of chosen reviews (helper)

sample_500.csv           the 500-review balanced sample

tagged_500.csv           reviews with Gemini's tags (used by the app)

tagged_results.json      raw tagging results saved after each batch

voice_churn.db           SQLite database

accuracy_*.csv / .xlsx   blind labelling sheet, answer key and results

churn_dark_theme.json    Power BI dark theme

powerbi\_data/            query results used by Power BI

project8\_dashboard.pbix  Power BI dashboard

screenshots/             dashboard images

```



\## Tech stack



Python (pandas, Altair, Streamlit, google-genai, sqlite3, openpyxl), Gemini API, SQLite, SQL, Power BI, DAX.

