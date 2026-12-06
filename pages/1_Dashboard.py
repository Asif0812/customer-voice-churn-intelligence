import altair as alt
import pandas as pd
import streamlit as st

from common import (
    AGE_ORDER, DATA_FILE, RISK_COLORS, RISK_ORDER, SENT_COLORS, SENT_ORDER, load_data,
)

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")

MIN_GROUP = 10  # groups with fewer reviews are not charted as percentages


def risk_scale():
    return alt.Scale(domain=RISK_ORDER, range=RISK_COLORS)


def risk_share_chart(frame, col, sort):
    """Bar chart of the share of High-risk reviews per group (only groups with enough reviews)."""
    g = (
        frame.groupby(col)
        .agg(reviews=("review_id", "count"), high=("churn_risk", lambda s: int((s == "High").sum())))
        .reset_index()
    )
    g["high_pct"] = (100 * g["high"] / g["reviews"]).round(1)
    small = g[g["reviews"] < MIN_GROUP][col].tolist()
    g = g[g["reviews"] >= MIN_GROUP]
    if g.empty:
        return None, small
    base = alt.Chart(g).encode(
        x=alt.X(f"{col}:N", sort=sort, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("high_pct:Q", title="High-risk reviews (%)"),
        tooltip=[
            alt.Tooltip(f"{col}:N", title=col),
            alt.Tooltip("reviews:Q", title="Reviews"),
            alt.Tooltip("high:Q", title="High risk"),
            alt.Tooltip("high_pct:Q", title="High risk %"),
        ],
    )
    bars = base.mark_bar(color="#EF4444")
    labels = base.mark_text(dy=-8, color="#F1F5F9").encode(text=alt.Text("high_pct:Q", format=".1f"))
    return (bars + labels).properties(height=300, width="container"), small


def stacked_topic_chart(frame, color_field, scale, legend_title):
    return (
        alt.Chart(frame)
        .mark_bar()
        .encode(
            y=alt.Y("topic:N", sort="-x", title=None),
            x=alt.X("count():Q", title="Reviews"),
            color=alt.Color(
                f"{color_field}:N", scale=scale, legend=alt.Legend(title=legend_title, orient="bottom")
            ),
            tooltip=[
                alt.Tooltip("topic:N", title="Topic"),
                alt.Tooltip(f"{color_field}:N", title=legend_title),
                alt.Tooltip("count():Q", title="Reviews"),
            ],
        )
        .properties(height=320, width="container")
    )


try:
    df = load_data()
except FileNotFoundError:
    st.error(f"`{DATA_FILE}` was not found. Run the app from the project 8 folder.")
    st.stop()

# ----- sidebar filters -----
st.sidebar.header("Filters")
dept_opts = sorted(df["department"].unique())
sel_dept = st.sidebar.multiselect("Department", dept_opts, default=dept_opts)
sel_age = st.sidebar.multiselect("Age band", AGE_ORDER, default=AGE_ORDER)
sel_rating = st.sidebar.multiselect("Star rating", [1, 2, 3, 4, 5], default=[1, 2, 3, 4, 5])

f = df[
    df["department"].isin(sel_dept)
    & df["age_band"].isin(sel_age)
    & df["rating"].isin(sel_rating)
]

st.title("Dashboard")
st.caption(
    "500-review balanced sample (100 reviews per star rating). Percentages describe this sample, "
    "not the whole store. Tags were created by Gemini from the review text only."
)

if f.empty:
    st.warning("No reviews match these filters. Select more options in the sidebar.")
    st.stop()

# ----- KPI row -----
total = len(f)
high = int((f["churn_risk"] == "High").sum())
hidden = int(((f["rating"] >= 4) & (f["churn_risk"] == "High")).sum())

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total reviews", f"{total}")
k2.metric("High risk", f"{100 * high / total:.1f}%")
k3.metric("Avg rating", f"{f['rating'].mean():.2f}")
k4.metric("Hidden risk reviews", f"{hidden}", help="Rated 4 or 5 stars but tagged High churn risk")

tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Deep dive", "Review explorer", "Method & accuracy"])

# ===== tab 1: overview =====
with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Churn risk by topic")
        st.altair_chart(stacked_topic_chart(f, "churn_risk", risk_scale(), "Churn risk"))
    with c2:
        st.subheader("High-risk share by department")
        chart, small = risk_share_chart(f, "department", sort="-y")
        if chart is None:
            st.info("Not enough reviews per department for the current filters.")
        else:
            st.altair_chart(chart)
        if small:
            st.caption(f"Not charted (fewer than {MIN_GROUP} reviews): {', '.join(small)}")

    c3, c4 = st.columns(2)
    with c3:
        st.subheader("High-risk share by clothing class")
        chart, small = risk_share_chart(f, "class_name", sort="-y")
        if chart is None:
            st.info("Not enough reviews per class for the current filters.")
        else:
            st.altair_chart(chart)
        if small:
            st.caption(f"Not charted (fewer than {MIN_GROUP} reviews): {', '.join(small)}")
    with c4:
        st.subheader("High-risk share by age band")
        chart, small = risk_share_chart(f, "age_band", sort=AGE_ORDER)
        if chart is None:
            st.info("Not enough reviews per age band for the current filters.")
        else:
            st.altair_chart(chart)
        st.caption("Differences between age bands are small and each band has few reviews, so treat them as a weak trend.")

# ===== tab 2: deep dive =====
with tab2:
    d1, d2 = st.columns(2)
    with d1:
        st.subheader("Sentiment by topic")
        sent_scale = alt.Scale(domain=SENT_ORDER, range=SENT_COLORS)
        st.altair_chart(stacked_topic_chart(f, "sentiment", sent_scale, "Sentiment"))
    with d2:
        st.subheader("Star rating vs churn risk")
        rating_chart = (
            alt.Chart(f)
            .mark_bar()
            .encode(
                x=alt.X("rating:O", title="Star rating", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("count():Q", title="Reviews"),
                color=alt.Color(
                    "churn_risk:N", scale=risk_scale(), legend=alt.Legend(title="Churn risk", orient="bottom")
                ),
                tooltip=[
                    alt.Tooltip("rating:O", title="Rating"),
                    alt.Tooltip("churn_risk:N", title="Churn risk"),
                    alt.Tooltip("count():Q", title="Reviews"),
                ],
            )
            .properties(height=320, width="container")
        )
        st.altair_chart(rating_chart)
        st.caption("The model never saw the star rating, yet 5-star reviews carry no High risk and 1-star reviews mostly do.")

    st.subheader("Hidden risk: rated 4+ stars but tagged High churn risk")
    hid = f[(f["rating"] >= 4) & (f["churn_risk"] == "High")].sort_values("review_id")
    if hid.empty:
        st.info("No hidden-risk reviews for the current filters.")
    else:
        st.dataframe(
            hid[["review_id", "rating", "recommended", "topic", "reason"]],
            hide_index=True,
        )
        pick = st.selectbox("Read the full review", hid["review_id"].tolist())
        row = hid[hid["review_id"] == pick].iloc[0]
        st.markdown(f"**{row['title'] or 'No title'}**")
        st.write(row["review_text"])
        st.caption(f"Gemini's reason: {row['reason']}")
    st.info(
        "In the full sample, 11 of the 14 hidden-risk reviews say in their text that the item was returned or is "
        "being sent back. The other three describe a repeated defect, an in-store try-on where the item was too "
        "short, and an itchy fabric. The `reason` text is a helper note and can overstate what the review says."
    )

# ===== tab 3: explorer =====
with tab3:
    st.subheader("Review explorer")
    e1, e2, e3 = st.columns(3)
    sel_risk = e1.multiselect("Churn risk", RISK_ORDER, default=RISK_ORDER)
    sel_sent = e2.multiselect("Sentiment", SENT_ORDER, default=SENT_ORDER)
    topic_opts = sorted(f["topic"].unique())
    sel_topic = e3.multiselect("Topic", topic_opts, default=topic_opts)
    query = st.text_input("Search inside review text (for example: return, tight, itchy)")

    ex = f[
        f["churn_risk"].isin(sel_risk) & f["sentiment"].isin(sel_sent) & f["topic"].isin(sel_topic)
    ]
    if query:
        ex = ex[ex["review_text"].str.contains(query, case=False, na=False, regex=False)]

    st.caption(f"{len(ex)} reviews match")
    st.dataframe(
        ex[["review_id", "rating", "topic", "sentiment", "churn_risk", "department", "review_text"]],
        hide_index=True,
    )
    st.download_button(
        "Download these reviews as CSV",
        ex.to_csv(index=False).encode("utf-8"),
        file_name="filtered_reviews.csv",
        mime="text/csv",
    )

# ===== tab 4: method & accuracy =====
with tab4:
    st.subheader("How it works")
    st.markdown(
        """
1. **Data:** Women's E-Commerce Clothing Reviews (Kaggle). 500 reviews, 100 per star rating.
2. **Tagging:** Gemini reads each review text (not the star rating) and returns sentiment, one main topic,
   churn risk (High / Medium / Low) and a short reason. Reviews go in batches of 20 and results are saved after each batch.
3. **Analysis:** tags are loaded into SQLite and analysed with SQL. A Power BI dashboard shows the same results.
4. **This page:** an interactive view of the tagged data. It does not call any AI model.
        """
    )
    st.subheader("Tagging accuracy (manual check)")
    st.caption(
        "30 random reviews (6 per star rating), labelled by the author without seeing the rating or Gemini's tags."
    )
    acc = pd.DataFrame(
        {
            "Measure": ["Sentiment", "Topic", "Churn risk", "All three correct"],
            "Agreement": ["26 / 30", "22 / 30", "26 / 30", "18 / 30"],
            "Percent": ["86.7%", "73.3%", "86.7%", "60.0%"],
            "Approx. 95% interval": ["70% to 95%", "56% to 86%", "70% to 95%", "n/a"],
        }
    )
    st.table(acc)
    st.markdown(
        """
- No High-vs-Low churn-risk flips. All 4 churn-risk mismatches are High vs Medium and all are 3-star reviews.
- All 4 sentiment mismatches involve Neutral. Topic is the weakest tag because many reviews cover more than one topic.
        """
    )
    st.subheader("Limitations")
    st.markdown(
        """
- The sample is balanced by star rating, so overall percentages are not store-wide rates.
- Churn risk is a judgement from review text. The dataset has no purchase history, so real churn is not observed.
- The accuracy check used 30 reviews and one annotator, so the intervals above are wide.
- Delivery & Service has almost no reviews because this dataset is about products.
        """
    )