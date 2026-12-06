import io
import math
import time

import altair as alt
import pandas as pd
import streamlit as st

from common import RISK_COLORS, RISK_ORDER, SENT_COLORS, SENT_ORDER
from tagger import BATCH_SIZE, explain_error, get_client, tag_batch

st.set_page_config(page_title="Upload reviews", page_icon="📤", layout="wide")

MAX_ROWS = 200
MAX_CHARS = 1500
PAUSE_SECONDS = 5
MIN_GROUP = 5
NONE = "(none)"


@st.cache_data
def list_sheets(raw):
    return pd.ExcelFile(io.BytesIO(raw)).sheet_names


@st.cache_data
def load_table(raw, name, sheet):
    if name.lower().endswith(".xlsx"):
        table = pd.read_excel(io.BytesIO(raw), sheet_name=sheet)
    else:
        try:
            table = pd.read_csv(io.BytesIO(raw))
        except UnicodeDecodeError:
            table = pd.read_csv(io.BytesIO(raw), encoding="latin1")
    table.columns = [str(c) for c in table.columns]
    return table


def guess(options, keywords, fallback):
    for kw in keywords:
        for c in options:
            if kw in c.lower():
                return c
    return fallback


def longest_text_column(table):
    best, best_len = table.columns[0], -1
    for c in table.columns:
        if table[c].dtype == object:
            avg = table[c].dropna().astype(str).str.len().mean()
            if avg == avg and avg > best_len:
                best, best_len = c, avg
    return best


def risk_scale():
    return alt.Scale(domain=RISK_ORDER, range=RISK_COLORS)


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


def risk_share_chart(frame, col):
    top = frame[col].value_counts().head(12).index
    frame = frame[frame[col].isin(top)]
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
        x=alt.X(f"{col}:N", sort="-y", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("high_pct:Q", title="High-risk reviews (%)"),
        tooltip=[
            alt.Tooltip(f"{col}:N", title="Group"),
            alt.Tooltip("reviews:Q", title="Reviews"),
            alt.Tooltip("high:Q", title="High risk"),
            alt.Tooltip("high_pct:Q", title="High risk %"),
        ],
    )
    bars = base.mark_bar(color="#EF4444")
    labels = base.mark_text(dy=-8, color="#F1F5F9").encode(text=alt.Text("high_pct:Q", format=".1f"))
    return (bars + labels).properties(height=300, width="container"), small


# ================= page =================
st.title("Upload your own reviews")
st.write(
    "Upload a CSV or Excel file of customer reviews. Gemini tags up to "
    f"{MAX_ROWS} of them and this page builds a dashboard from the tags."
)
st.warning(
    "Your review text is sent to Google's Gemini API using **your own API key**. "
    "Do not upload confidential or personal data. Your key is used only in this session and is not saved."
)

api_key = st.text_input(
    "Your Gemini API key",
    type="password",
    key="upload_api_key",
    help="Create a free key at aistudio.google.com/apikey",
)

uploaded = st.file_uploader("Upload a CSV or Excel (.xlsx) file", type=["csv", "xlsx"])
if uploaded is None:
    st.info(
        "The file needs one column with the review text. A rating column and a group column "
        "(for example department or product) are optional and add more charts."
    )
    st.stop()

raw = uploaded.getvalue()
sheet = None
if uploaded.name.lower().endswith(".xlsx"):
    sheets = list_sheets(raw)
    sheet = st.selectbox("Sheet", sheets) if len(sheets) > 1 else sheets[0]

try:
    table = load_table(raw, uploaded.name, sheet)
except Exception as e:  # noqa: BLE001
    st.error(f"Could not read this file: {str(e)[:150]}")
    st.stop()

if table.empty:
    st.error("This file has no rows.")
    st.stop()

st.subheader("1. Check your file")
st.caption(f"{len(table)} rows and {len(table.columns)} columns. First 5 rows:")
st.dataframe(table.head(5), hide_index=True)

cols = list(table.columns)
text_guess = guess(cols, ["review text", "review", "comment", "feedback", "text"], longest_text_column(table))
c1, c2, c3 = st.columns(3)
text_col = c1.selectbox("Review text column (required)", cols, index=cols.index(text_guess))
others = [c for c in cols if c != text_col]
rating_opts = [NONE] + others
rating_guess = guess(others, ["rating", "stars", "score"], NONE)
rating_col = c2.selectbox("Rating column (optional)", rating_opts, index=rating_opts.index(rating_guess))
group_opts = [NONE] + [c for c in others if c != rating_col]
group_guess = guess([c for c in others if c != rating_col], ["department", "category", "product", "class", "type"], NONE)
group_col = c3.selectbox("Group column (optional)", group_opts, index=group_opts.index(group_guess))

# ----- build the working table -----
work = table[table[text_col].notna()].copy()
work["review_text"] = work[text_col].astype(str).str.strip()
work = work[work["review_text"].str.len() >= 3]
if rating_col != NONE:
    work["rating"] = pd.to_numeric(work[rating_col], errors="coerce")
    if work["rating"].notna().sum() == 0:
        st.warning("The rating column has no numbers, so it is ignored.")
        rating_col = NONE
        work = work.drop(columns=["rating"])
if group_col != NONE:
    work["group"] = work[group_col].fillna("Unknown").astype(str)

if work.empty:
    st.error("No usable review text was found in that column. Pick another column.")
    st.stop()

total_usable = len(work)
if total_usable > MAX_ROWS:
    work = work.sample(MAX_ROWS, random_state=42)
work = work.reset_index(drop=True)
work.insert(0, "review_id", range(1, len(work) + 1))
keep = ["review_id", "review_text"] + [c for c in ("rating", "group") if c in work.columns]
work = work[keep]

n = len(work)
calls = math.ceil(n / BATCH_SIZE)
if total_usable > MAX_ROWS:
    st.info(
        f"Your file has {total_usable} usable reviews. To stay within Gemini's free limits, this page tags "
        f"a random sample of {MAX_ROWS}."
    )

# ----- tagging state (kept in the session so a stopped run can continue) -----
sig = (uploaded.name, uploaded.size, sheet, text_col, n)
if st.session_state.get("upload_sig") != sig:
    st.session_state["upload_sig"] = sig
    st.session_state["upload_tags"] = {}
tags = st.session_state["upload_tags"]

st.subheader("2. Tag the reviews")
pending = [int(r) for r in work["review_id"] if int(r) not in tags]
st.write(f"{n - len(pending)} of {n} reviews tagged. This needs about {math.ceil(len(pending) / BATCH_SIZE)} Gemini call(s) "
         f"({BATCH_SIZE} reviews each) and roughly {max(1, math.ceil(len(pending) / BATCH_SIZE)) * 10} seconds.")

if st.session_state.get("upload_error"):
    st.error(st.session_state["upload_error"])

if pending:
    label = "Tag these reviews" if not tags else "Continue tagging"
    if st.button(label, type="primary"):
        st.session_state.pop("upload_error", None)
        if not api_key.strip():
            st.error("Paste your Gemini API key above.")
        else:
            client = get_client(api_key.strip())
            text_by_id = dict(zip(work["review_id"].astype(int), work["review_text"]))
            chunks = [pending[i:i + BATCH_SIZE] for i in range(0, len(pending), BATCH_SIZE)]
            bar = st.progress(0.0, text="Starting...")
            for k, ids in enumerate(chunks, 1):
                batch = [{"id": rid, "title": "", "text": text_by_id[rid][:MAX_CHARS]} for rid in ids]
                try:
                    got, _model = tag_batch(client, batch)
                except Exception as e:  # noqa: BLE001
                    st.session_state["upload_error"] = (
                        explain_error(e) + " Your progress is saved. Press the button again to continue."
                    )
                    break
                tags.update(got)
                bar.progress(k / len(chunks), text=f"Batch {k} of {len(chunks)} done")
                if k < len(chunks):
                    time.sleep(PAUSE_SECONDS)
            st.rerun()
else:
    st.success("All reviews are tagged.")

# ----- results -----
if not tags:
    st.stop()

tag_df = pd.DataFrame.from_dict(tags, orient="index").rename_axis("review_id").reset_index()
res = work.merge(tag_df, on="review_id", how="inner")
if len(res) < n:
    st.caption(f"Showing the {len(res)} reviews tagged so far.")

st.subheader("3. Dashboard")
st.caption("Tags were created by Gemini from the review text. They can be wrong, so check important reviews yourself.")

other_pct = 100 * (res["topic"] == "Other").mean()
if other_pct >= 25:
    st.info(
        f"{other_pct:.0f}% of reviews were tagged 'Other'. The topic list was designed for clothing reviews, "
        "so it may not fit other products."
    )

has_rating = "rating" in res.columns
has_group = "group" in res.columns

kpis = [
    ("Reviews tagged", f"{len(res)}"),
    ("High risk", f"{100 * (res['churn_risk'] == 'High').mean():.1f}%"),
    ("Negative", f"{100 * (res['sentiment'] == 'Negative').mean():.1f}%"),
]
if has_rating:
    kpis.append(("Avg rating", f"{res['rating'].mean():.2f}"))
for col, (label, value) in zip(st.columns(len(kpis)), kpis):
    col.metric(label, value)

tab1, tab2 = st.tabs(["Overview", "Reviews"])

with tab1:
    a, b = st.columns(2)
    with a:
        st.subheader("Churn risk by topic")
        st.altair_chart(stacked_topic_chart(res, "churn_risk", risk_scale(), "Churn risk"))
    with b:
        st.subheader("Sentiment by topic")
        sent_scale = alt.Scale(domain=SENT_ORDER, range=SENT_COLORS)
        st.altair_chart(stacked_topic_chart(res, "sentiment", sent_scale, "Sentiment"))

    if has_group:
        st.subheader("High-risk share by group")
        chart, small = risk_share_chart(res, "group")
        if chart is None:
            st.info(f"No group has at least {MIN_GROUP} reviews yet.")
        else:
            st.altair_chart(chart)
        if small:
            st.caption(f"Not charted (fewer than {MIN_GROUP} reviews): {', '.join(small)}")

    if has_rating:
        st.subheader("Rating vs churn risk")
        rating_chart = (
            alt.Chart(res.dropna(subset=["rating"]))
            .mark_bar()
            .encode(
                x=alt.X("rating:O", title="Rating", axis=alt.Axis(labelAngle=0)),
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
            .properties(height=300, width="container")
        )
        st.altair_chart(rating_chart)
        if res["rating"].max() <= 5:
            hid = res[(res["rating"] >= 4) & (res["churn_risk"] == "High")]
            st.subheader(f"Hidden risk: rated 4+ but High churn risk ({len(hid)})")
            if hid.empty:
                st.caption("None found.")
            else:
                st.dataframe(hid[["review_id", "rating", "topic", "reason", "review_text"]], hide_index=True)

with tab2:
    e1, e2 = st.columns(2)
    sel_risk = e1.multiselect("Churn risk", RISK_ORDER, default=RISK_ORDER)
    sel_sent = e2.multiselect("Sentiment", SENT_ORDER, default=SENT_ORDER)
    query = st.text_input("Search inside review text")
    ex = res[res["churn_risk"].isin(sel_risk) & res["sentiment"].isin(sel_sent)]
    if query:
        ex = ex[ex["review_text"].str.contains(query, case=False, na=False, regex=False)]
    st.caption(f"{len(ex)} reviews match")
    show = ["review_id", "review_text"] + [c for c in ("rating", "group") if c in ex.columns]
    show += ["sentiment", "topic", "churn_risk", "reason"]
    st.dataframe(ex[show], hide_index=True)
    st.download_button(
        "Download all tagged reviews as CSV",
        res[show].to_csv(index=False).encode("utf-8"),
        file_name="tagged_upload.csv",
        mime="text/csv",
    )