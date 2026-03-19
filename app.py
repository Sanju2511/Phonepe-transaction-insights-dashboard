from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_DIR = Path("/Users/sanjay/Documents/New project/Phone_pe")
DB_PATH = PROJECT_DIR / "output" / "phonepe_pulse.db"
SUMMARY_PATH = PROJECT_DIR / "output" / "summary_metrics.json"


st.set_page_config(page_title="PhonePe Transaction Insights", layout="wide")


@st.cache_data
def load_table(name: str) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(f"SELECT * FROM {name}", connection)


@st.cache_data
def load_summary() -> dict:
    return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))


summary = load_summary()
aggregated_transaction = load_table("aggregated_transaction")
aggregated_user_summary = load_table("aggregated_user_summary")
aggregated_user_device = load_table("aggregated_user_device")
map_transaction = load_table("map_transaction")
map_user = load_table("map_user")
map_insurance = load_table("map_insurance")
top_transaction = load_table("top_transaction")


def format_inr(value: float) -> str:
    if value >= 1e12:
        return f"INR {value / 1e12:.2f} T"
    if value >= 1e9:
        return f"INR {value / 1e9:.2f} B"
    if value >= 1e7:
        return f"INR {value / 1e7:.2f} Cr"
    return f"INR {value:,.0f}"


st.title("PhonePe Transaction Insights")
st.caption(
    f"Interactive dashboard built from the public PhonePe Pulse dataset through Q{summary['latest_period']['quarter']} {summary['latest_period']['year']}."
)

all_years = sorted(aggregated_transaction["year"].unique())
selected_year = st.sidebar.selectbox("Year", all_years, index=len(all_years) - 1)
quarters = sorted(
    aggregated_transaction.loc[aggregated_transaction["year"] == selected_year, "quarter"].unique()
)
selected_quarter = st.sidebar.selectbox("Quarter", quarters, index=len(quarters) - 1)

state_txn = map_transaction[
    (map_transaction["entity_level"] == "state")
    & (map_transaction["year"] == selected_year)
    & (map_transaction["quarter"] == selected_quarter)
].copy()
state_user = map_user[
    (map_user["entity_level"] == "state")
    & (map_user["year"] == selected_year)
    & (map_user["quarter"] == selected_quarter)
].copy()
state_insurance = map_insurance[
    (map_insurance["entity_level"] == "state")
    & (map_insurance["year"] == selected_year)
    & (map_insurance["quarter"] == selected_quarter)
].copy()

category_mix = (
    aggregated_transaction[
        (aggregated_transaction["granularity"] == "state")
        & (aggregated_transaction["year"] == selected_year)
        & (aggregated_transaction["quarter"] == selected_quarter)
    ]
    .groupby("category", as_index=False)[["transaction_count", "transaction_amount"]]
    .sum()
    .sort_values("transaction_amount", ascending=False)
)

annual_trend = (
    aggregated_transaction[aggregated_transaction["granularity"] == "state"]
    .groupby("year", as_index=False)[["transaction_count", "transaction_amount"]]
    .sum()
)

insurance_trend = (
    load_table("aggregated_insurance")
    .query("granularity == 'state'")
    .groupby(["year", "quarter"], as_index=False)[["transaction_count", "transaction_amount"]]
    .sum()
)
insurance_trend["period"] = insurance_trend["year"].astype(str) + "-Q" + insurance_trend["quarter"].astype(str)

selected_state = st.sidebar.selectbox(
    "State Drill-down",
    sorted(state_txn["entity_name"].dropna().unique()),
)

district_txn = map_transaction[
    (map_transaction["entity_level"] == "district")
    & (map_transaction["parent_state"] == selected_state)
    & (map_transaction["year"] == selected_year)
    & (map_transaction["quarter"] == selected_quarter)
].sort_values("transaction_amount", ascending=False)

district_user = map_user[
    (map_user["entity_level"] == "district")
    & (map_user["parent_state"] == selected_state)
    & (map_user["year"] == selected_year)
    & (map_user["quarter"] == selected_quarter)
].sort_values("registered_users", ascending=False)

device_data = aggregated_user_device[
    (aggregated_user_device["granularity"] == "state")
    & (aggregated_user_device["year"] == summary["device_period"]["year"])
    & (aggregated_user_device["quarter"] == summary["device_period"]["quarter"])
].sort_values("user_count", ascending=False)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Latest Transactions", f"{summary['latest_totals']['transactions']:,}")
kpi2.metric("Latest Transaction Value", format_inr(summary["latest_totals"]["transaction_amount"]))
kpi3.metric("Registered Users", f"{summary['latest_totals']['registered_users']:,}")
kpi4.metric("Insurance Value", format_inr(summary["latest_totals"]["insurance_amount"]))

col1, col2 = st.columns(2)
with col1:
    st.subheader(f"Top States by Value: Q{selected_quarter} {selected_year}")
    st.bar_chart(
        state_txn.sort_values("transaction_amount", ascending=False)
        .head(10)
        .set_index("entity_name")["transaction_amount"]
    )

with col2:
    st.subheader(f"Category Mix: Q{selected_quarter} {selected_year}")
    st.bar_chart(category_mix.set_index("category")["transaction_amount"])

col3, col4 = st.columns(2)
with col3:
    st.subheader("Annual Transaction Value Trend")
    st.line_chart(annual_trend.set_index("year")["transaction_amount"])

with col4:
    st.subheader("Insurance Trend")
    st.line_chart(insurance_trend.set_index("period")["transaction_amount"])

st.subheader(f"{selected_state} Drill-down")
col5, col6 = st.columns(2)
with col5:
    st.write("Top districts by transaction value")
    st.dataframe(
        district_txn[["entity_name", "transaction_count", "transaction_amount"]].head(15),
        width="stretch",
        hide_index=True,
    )

with col6:
    st.write("Top districts by registered users")
    st.dataframe(
        district_user[["entity_name", "registered_users", "app_opens"]].head(15),
        width="stretch",
        hide_index=True,
    )

st.subheader("Device Mix Snapshot")
st.caption(
    f"Latest device-share snapshot available in the dataset is Q{summary['device_period']['quarter']} {summary['device_period']['year']}."
)
st.bar_chart(device_data.head(10).set_index("brand")["user_count"])

st.subheader("Strategic Takeaways")
st.markdown(
    f"""
- The latest full national snapshot in this dataset is **Q{summary['latest_period']['quarter']} {summary['latest_period']['year']}**.
- **{summary['top_states_latest'][0]['entity_name']}** leads states by transaction value in the latest quarter.
- **{summary['category_mix_latest'][0]['category']}** is the largest category by transaction value.
- States with high value and high average ticket size are strong candidates for premium merchant and financial-service expansion.
- Insurance is still smaller than core payments, but the trend line supports focused cross-sell plays in digitally mature states.
"""
)
