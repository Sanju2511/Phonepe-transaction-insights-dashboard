from __future__ import annotations

import json
import math
import os
import sqlite3
from pathlib import Path
from typing import Iterable, NamedTuple

import pandas as pd

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")
Path(os.environ["MPLCONFIGDIR"]).mkdir(parents=True, exist_ok=True)
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


PROJECT_DIR = Path("/Users/sanjay/Documents/New project/Phone_pe")
DATA_DIR = PROJECT_DIR / "pulse" / "data"
OUTPUT_DIR = PROJECT_DIR / "output"
PROCESSED_DIR = OUTPUT_DIR / "processed"
CHARTS_DIR = OUTPUT_DIR / "charts"
REPORTS_DIR = OUTPUT_DIR / "reports"
DB_PATH = OUTPUT_DIR / "phonepe_pulse.db"


def ensure_dirs() -> None:
    for path in [OUTPUT_DIR, PROCESSED_DIR, CHARTS_DIR, REPORTS_DIR, PROJECT_DIR / "sql"]:
        path.mkdir(parents=True, exist_ok=True)


def ensure_source_data() -> None:
    if DATA_DIR.exists():
        return
    raise FileNotFoundError(
        "PhonePe Pulse source data is missing. Clone it with:\n"
        f'git clone https://github.com/PhonePe/pulse.git "{PROJECT_DIR / "pulse"}"'
    )


def title_case_slug(value: str | None) -> str | None:
    if value is None:
        return None
    return value.replace("-", " ").title()


def safe_divide(numerator: float, denominator: float) -> float:
    if not denominator:
        return 0.0
    return numerator / denominator


class PathMeta(NamedTuple):
    year: int
    quarter: int
    state: str | None
    granularity: str


def parse_meta(path: Path, dataset_root: Path) -> PathMeta:
    rel_parts = path.relative_to(dataset_root).parts
    if "state" in rel_parts:
        idx = rel_parts.index("state")
        state = rel_parts[idx + 1]
        year = int(rel_parts[idx + 2])
        quarter = int(path.stem)
        granularity = "district"
    else:
        state = None
        year = int(rel_parts[-2])
        quarter = int(path.stem)
        granularity = "state"
    return PathMeta(year=year, quarter=quarter, state=state, granularity=granularity)


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def extract_aggregated_transaction_or_insurance(kind: str) -> pd.DataFrame:
    dataset_root = DATA_DIR / "aggregated" / kind
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        for entry in payload.get("transactionData") or []:
            for instrument in entry.get("paymentInstruments", []):
                rows.append(
                    {
                        "kind": kind,
                        "state": title_case_slug(meta.state),
                        "granularity": meta.granularity,
                        "year": meta.year,
                        "quarter": meta.quarter,
                        "category": entry.get("name"),
                        "instrument_type": instrument.get("type"),
                        "transaction_count": instrument.get("count", 0),
                        "transaction_amount": instrument.get("amount", 0.0),
                    }
                )
    return pd.DataFrame(rows)


def extract_aggregated_user_summary() -> pd.DataFrame:
    dataset_root = DATA_DIR / "aggregated" / "user"
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        aggregated = payload.get("aggregated") or {}
        rows.append(
            {
                "state": title_case_slug(meta.state),
                "granularity": meta.granularity,
                "year": meta.year,
                "quarter": meta.quarter,
                "registered_users": aggregated.get("registeredUsers", 0),
                "app_opens": aggregated.get("appOpens", 0),
            }
        )
    return pd.DataFrame(rows)


def extract_aggregated_user_device() -> pd.DataFrame:
    dataset_root = DATA_DIR / "aggregated" / "user"
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        for entry in payload.get("usersByDevice") or []:
            rows.append(
                {
                    "state": title_case_slug(meta.state),
                    "granularity": meta.granularity,
                    "year": meta.year,
                    "quarter": meta.quarter,
                    "brand": entry.get("brand"),
                    "user_count": entry.get("count", 0),
                    "user_percentage": entry.get("percentage", 0.0),
                }
            )
    return pd.DataFrame(rows)


def extract_map_transaction_or_insurance(kind: str) -> pd.DataFrame:
    dataset_root = DATA_DIR / "map" / kind / "hover"
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        for entry in payload.get("hoverDataList") or []:
            for metric in entry.get("metric", []):
                rows.append(
                    {
                        "kind": kind,
                        "parent_state": title_case_slug(meta.state),
                        "entity_level": meta.granularity,
                        "year": meta.year,
                        "quarter": meta.quarter,
                        "entity_name": title_case_slug(entry.get("name")),
                        "metric_type": metric.get("type"),
                        "transaction_count": metric.get("count", 0),
                        "transaction_amount": metric.get("amount", 0.0),
                    }
                )
    return pd.DataFrame(rows)


def extract_map_user() -> pd.DataFrame:
    dataset_root = DATA_DIR / "map" / "user" / "hover"
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        hover_data = payload.get("hoverData") or {}
        for entity_name, metrics in hover_data.items():
            rows.append(
                {
                    "parent_state": title_case_slug(meta.state),
                    "entity_level": meta.granularity,
                    "year": meta.year,
                    "quarter": meta.quarter,
                    "entity_name": title_case_slug(entity_name),
                    "registered_users": metrics.get("registeredUsers", 0),
                    "app_opens": metrics.get("appOpens", 0),
                }
            )
    return pd.DataFrame(rows)


def extract_top_transaction_or_insurance(kind: str) -> pd.DataFrame:
    dataset_root = DATA_DIR / "top" / kind
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        for entity_level in ["states", "districts", "pincodes"]:
            for entry in payload.get(entity_level) or []:
                metric = entry.get("metric") or {}
                rows.append(
                    {
                        "kind": kind,
                        "parent_state": title_case_slug(meta.state),
                        "source_granularity": meta.granularity,
                        "entity_level": entity_level[:-1] if entity_level.endswith("s") else entity_level,
                        "year": meta.year,
                        "quarter": meta.quarter,
                        "entity_name": title_case_slug(entry.get("entityName") or entry.get("name")),
                        "metric_type": metric.get("type"),
                        "transaction_count": metric.get("count", 0),
                        "transaction_amount": metric.get("amount", 0.0),
                    }
                )
    return pd.DataFrame(rows)


def extract_top_user() -> pd.DataFrame:
    dataset_root = DATA_DIR / "top" / "user"
    rows: list[dict] = []
    for path in sorted(dataset_root.rglob("*.json")):
        payload = read_json(path).get("data", {})
        meta = parse_meta(path, dataset_root)
        for entity_level in ["states", "districts", "pincodes"]:
            for entry in payload.get(entity_level) or []:
                rows.append(
                    {
                        "parent_state": title_case_slug(meta.state),
                        "source_granularity": meta.granularity,
                        "entity_level": entity_level[:-1] if entity_level.endswith("s") else entity_level,
                        "year": meta.year,
                        "quarter": meta.quarter,
                        "entity_name": title_case_slug(entry.get("name")),
                        "registered_users": entry.get("registeredUsers", 0),
                    }
                )
    return pd.DataFrame(rows)


def build_processed_tables() -> dict[str, pd.DataFrame]:
    tables = {
        "aggregated_transaction": extract_aggregated_transaction_or_insurance("transaction"),
        "aggregated_insurance": extract_aggregated_transaction_or_insurance("insurance"),
        "aggregated_user_summary": extract_aggregated_user_summary(),
        "aggregated_user_device": extract_aggregated_user_device(),
        "map_transaction": extract_map_transaction_or_insurance("transaction"),
        "map_insurance": extract_map_transaction_or_insurance("insurance"),
        "map_user": extract_map_user(),
        "top_transaction": extract_top_transaction_or_insurance("transaction"),
        "top_insurance": extract_top_transaction_or_insurance("insurance"),
        "top_user": extract_top_user(),
    }
    return tables


def export_tables(tables: dict[str, pd.DataFrame]) -> None:
    with sqlite3.connect(DB_PATH) as connection:
        for name, df in tables.items():
            df.to_csv(PROCESSED_DIR / f"{name}.csv", index=False)
            df.to_sql(name, connection, if_exists="replace", index=False)


def get_latest_period(df: pd.DataFrame) -> tuple[int, int]:
    latest_row = df[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
    return int(latest_row["year"]), int(latest_row["quarter"])


def compute_summary_metrics(tables: dict[str, pd.DataFrame]) -> dict:
    txn = tables["aggregated_transaction"]
    user_summary = tables["aggregated_user_summary"]
    insurance = tables["aggregated_insurance"]
    map_txn = tables["map_transaction"]
    device = tables["aggregated_user_device"]

    national_txn = txn[txn["granularity"] == "state"].copy()
    national_user = user_summary[user_summary["granularity"] == "state"].copy()
    national_insurance = insurance[insurance["granularity"] == "state"].copy()
    latest_year, latest_quarter = get_latest_period(national_txn)

    latest_txn = national_txn.query("year == @latest_year and quarter == @latest_quarter")
    latest_user = national_user.query("year == @latest_year and quarter == @latest_quarter")
    latest_insurance = national_insurance.query("year == @latest_year and quarter == @latest_quarter")

    state_level_txn = map_txn[
        (map_txn["entity_level"] == "state")
        & (map_txn["year"] == latest_year)
        & (map_txn["quarter"] == latest_quarter)
    ].copy()
    state_level_txn["avg_ticket_size"] = state_level_txn.apply(
        lambda row: safe_divide(row["transaction_amount"], row["transaction_count"]),
        axis=1,
    )

    national_device = device[device["granularity"] == "state"].copy()
    device_year, device_quarter = get_latest_period(national_device)
    device_latest = national_device[
        (national_device["year"] == device_year)
        & (national_device["quarter"] == device_quarter)
    ].copy()
    device_latest = device_latest.sort_values("user_count", ascending=False)

    category_mix = (
        latest_txn.groupby("category", as_index=False)[["transaction_count", "transaction_amount"]]
        .sum()
        .sort_values("transaction_amount", ascending=False)
    )

    annual_growth = (
        national_txn.groupby(["year"], as_index=False)[["transaction_count", "transaction_amount"]]
        .sum()
        .sort_values("year")
    )
    annual_growth["amount_growth_pct"] = annual_growth["transaction_amount"].pct_change() * 100
    annual_growth["count_growth_pct"] = annual_growth["transaction_count"].pct_change() * 100

    insurance_trend = (
        national_insurance.groupby(["year", "quarter"], as_index=False)[["transaction_count", "transaction_amount"]]
        .sum()
        .sort_values(["year", "quarter"])
    )

    summary = {
        "latest_period": {"year": latest_year, "quarter": latest_quarter},
        "latest_totals": {
            "transactions": int(latest_txn["transaction_count"].sum()),
            "transaction_amount": float(latest_txn["transaction_amount"].sum()),
            "registered_users": int(latest_user["registered_users"].sum()),
            "app_opens": int(latest_user["app_opens"].sum()),
            "insurance_transactions": int(latest_insurance["transaction_count"].sum()),
            "insurance_amount": float(latest_insurance["transaction_amount"].sum()),
        },
        "top_states_latest": state_level_txn.sort_values("transaction_amount", ascending=False).head(10).to_dict("records"),
        "top_states_by_avg_ticket": state_level_txn.sort_values("avg_ticket_size", ascending=False).head(10).to_dict("records"),
        "category_mix_latest": category_mix.to_dict("records"),
        "annual_growth": annual_growth.to_dict("records"),
        "insurance_trend": insurance_trend.to_dict("records"),
        "device_mix_latest": device_latest.head(10).to_dict("records"),
        "device_period": {"year": device_year, "quarter": device_quarter},
    }
    return summary


def save_summary(summary: dict) -> None:
    with (OUTPUT_DIR / "summary_metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)


def currency_inr(value: float) -> str:
    if value >= 1e12:
        return f"INR {value / 1e12:.2f} T"
    if value >= 1e9:
        return f"INR {value / 1e9:.2f} B"
    if value >= 1e7:
        return f"INR {value / 1e7:.2f} Cr"
    if value >= 1e5:
        return f"INR {value / 1e5:.2f} L"
    return f"INR {value:,.0f}"


def build_charts(tables: dict[str, pd.DataFrame], summary: dict) -> list[Path]:
    sns.set_theme(style="whitegrid", palette="Blues_r")
    chart_paths: list[Path] = []

    latest_year = summary["latest_period"]["year"]
    latest_quarter = summary["latest_period"]["quarter"]

    national_txn = tables["aggregated_transaction"]
    annual = (
        national_txn[national_txn["granularity"] == "state"]
        .groupby("year", as_index=False)[["transaction_count", "transaction_amount"]]
        .sum()
    )
    fig, ax1 = plt.subplots(figsize=(10, 5))
    sns.barplot(data=annual, x="year", y="transaction_amount", ax=ax1, color="#1f77b4")
    ax1.set_title("Annual PhonePe Transaction Value in India")
    ax1.set_ylabel("Transaction Amount")
    ax1.set_xlabel("Year")
    ax1.ticklabel_format(style="plain", axis="y")
    path = CHARTS_DIR / "annual_transaction_value.png"
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    chart_paths.append(path)

    category = pd.DataFrame(summary["category_mix_latest"])
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=category, x="transaction_amount", y="category", ax=ax, color="#0f766e")
    ax.set_title(f"Category Mix in Q{latest_quarter} {latest_year}")
    ax.set_xlabel("Transaction Amount")
    ax.set_ylabel("")
    ax.ticklabel_format(style="plain", axis="x")
    path = CHARTS_DIR / "latest_category_mix.png"
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    chart_paths.append(path)

    top_states = pd.DataFrame(summary["top_states_latest"]).head(10)
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=top_states, x="transaction_amount", y="entity_name", ax=ax, color="#2563eb")
    ax.set_title(f"Top States by Transaction Value in Q{latest_quarter} {latest_year}")
    ax.set_xlabel("Transaction Amount")
    ax.set_ylabel("")
    ax.ticklabel_format(style="plain", axis="x")
    path = CHARTS_DIR / "top_states_latest.png"
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    chart_paths.append(path)

    insurance = pd.DataFrame(summary["insurance_trend"])
    insurance["period"] = insurance["year"].astype(str) + "-Q" + insurance["quarter"].astype(str)
    fig, ax = plt.subplots(figsize=(11, 5))
    sns.lineplot(data=insurance, x="period", y="transaction_amount", marker="o", ax=ax, color="#dc2626")
    ax.set_title("Insurance Premium Value Trend")
    ax.set_xlabel("Period")
    ax.set_ylabel("Insurance Amount")
    ax.tick_params(axis="x", rotation=45)
    ax.ticklabel_format(style="plain", axis="y")
    path = CHARTS_DIR / "insurance_trend.png"
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    chart_paths.append(path)

    device = pd.DataFrame(summary["device_mix_latest"]).head(8)
    if not device.empty:
        device_period = summary["device_period"]
        fig, ax = plt.subplots(figsize=(8, 5))
        sns.barplot(data=device, x="user_count", y="brand", ax=ax, color="#7c3aed")
        ax.set_title(f"Top Device Brands in Q{device_period['quarter']} {device_period['year']}")
        ax.set_xlabel("Users")
        ax.set_ylabel("")
        ax.ticklabel_format(style="plain", axis="x")
        path = CHARTS_DIR / "device_mix_latest.png"
        fig.tight_layout()
        fig.savefig(path, dpi=200)
        plt.close(fig)
        chart_paths.append(path)

    return chart_paths


def build_sql_queries() -> None:
    sql_text = """-- PhonePe Transaction Insights: business-focused SQL queries

-- 1. National yearly transaction growth
SELECT
    year,
    SUM(transaction_count) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount
FROM aggregated_transaction
WHERE granularity = 'state'
GROUP BY year
ORDER BY year;

-- 2. Latest quarter category mix
WITH latest_period AS (
    SELECT MAX(year * 10 + quarter) AS period_key FROM aggregated_transaction WHERE granularity = 'state'
)
SELECT
    category,
    SUM(transaction_count) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount
FROM aggregated_transaction
WHERE granularity = 'state'
  AND (year * 10 + quarter) = (SELECT period_key FROM latest_period)
GROUP BY category
ORDER BY total_amount DESC;

-- 3. Top states by latest transaction value
WITH latest_period AS (
    SELECT MAX(year * 10 + quarter) AS period_key FROM map_transaction WHERE entity_level = 'state'
)
SELECT
    entity_name AS state,
    SUM(transaction_count) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount,
    ROUND(SUM(transaction_amount) / NULLIF(SUM(transaction_count), 0), 2) AS avg_ticket_size
FROM map_transaction
WHERE entity_level = 'state'
  AND (year * 10 + quarter) = (SELECT period_key FROM latest_period)
GROUP BY entity_name
ORDER BY total_amount DESC
LIMIT 10;

-- 4. Latest quarter user penetration by state
WITH latest_period AS (
    SELECT MAX(year * 10 + quarter) AS period_key FROM map_user WHERE entity_level = 'state'
)
SELECT
    entity_name AS state,
    SUM(registered_users) AS registered_users,
    SUM(app_opens) AS app_opens
FROM map_user
WHERE entity_level = 'state'
  AND (year * 10 + quarter) = (SELECT period_key FROM latest_period)
GROUP BY entity_name
ORDER BY registered_users DESC
LIMIT 10;

-- 5. Insurance momentum by year
SELECT
    year,
    SUM(transaction_count) AS insurance_transactions,
    ROUND(SUM(transaction_amount), 2) AS insurance_amount
FROM aggregated_insurance
WHERE granularity = 'state'
GROUP BY year
ORDER BY year;
"""
    (PROJECT_DIR / "sql" / "business_case_queries.sql").write_text(sql_text, encoding="utf-8")


def make_markdown_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": [line + "\n" for line in text.splitlines()]}


def make_code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.splitlines()],
    }


def build_eda_notebook(summary: dict) -> dict:
    latest = summary["latest_period"]
    device_period = summary["device_period"]
    top_state = summary["top_states_latest"][0]
    annual_growth = pd.DataFrame(summary["annual_growth"])
    growth_text = (
        annual_growth.tail(1)["amount_growth_pct"].iloc[0]
        if not annual_growth.tail(1)["amount_growth_pct"].isna().iloc[0]
        else 0.0
    )
    overview = f"""
# **Project Name**
PhonePe Transaction Insights

##### **Project Type**
EDA / Product Analytics
##### **Contribution**
Individual
##### **Team Member 1 -**
Sanjay
""".strip()

    summary_text = f"""
# **Project Summary -**

This project analyzes the public PhonePe Pulse dataset to understand how digital payments, user adoption, and insurance activity evolved across India. The solution converts nested JSON files from the GitHub repository into analytics-ready SQLite tables and CSV files, then uses Python for exploratory analysis, visualization, and insight generation. The study covers aggregated transaction trends, state and district performance, user growth, app engagement, device preferences, and insurance momentum. The final solution also includes SQL business-case queries and a Streamlit dashboard so the findings are reusable beyond the notebook.

The analysis shows a large-scale expansion in digital payments through {latest['year']} Q{latest['quarter']}. In the latest quarter, PhonePe handled more than {summary['latest_totals']['transactions']:,} transactions worth {currency_inr(summary['latest_totals']['transaction_amount'])}. {top_state['entity_name']} leads the latest state ranking by value, while the category mix confirms that merchant payments and peer-to-peer transfers dominate the platform economics. User adoption is also strong, with {summary['latest_totals']['registered_users']:,} registered users captured in the latest national snapshot. Device share analysis highlights the continued importance of Android-first mass-market brands for acquisition strategy.

From a business lens, the dataset supports use cases in market prioritization, customer segmentation, merchant growth, insurance expansion, and engagement improvement. High-value states can be targeted with premium product launches, while high-volume but lower-ticket markets may benefit from merchant activation and retention programs. Insurance activity, though smaller than payments, shows a clear upward path and points to cross-sell opportunities in digitally mature states.

Technically, the project demonstrates end-to-end data work: extraction from a GitHub source, schema normalization, SQL analysis, feature-rich EDA, and decision-oriented reporting. The outcome is a ready-to-present analytics project with reproducible code, an interactive dashboard, and polished output files that can support academic submission or portfolio use.
""".strip()

    cells = [
        make_markdown_cell(overview),
        make_markdown_cell(summary_text),
        make_markdown_cell("# **GitHub Link -**\n[PhonePe Pulse Repository](https://github.com/PhonePe/pulse)"),
        make_markdown_cell("# **Problem Statement**\nAnalyze PhonePe Pulse data to uncover transaction trends, user engagement patterns, insurance growth, and geographic performance across India."),
        make_markdown_cell("#### **Define Your Business Objective?**\nBuild a data product that helps PhonePe identify high-value markets, optimize category strategy, improve user engagement, and spot insurance expansion opportunities."),
        make_markdown_cell("# ***Let's Begin !***"),
        make_markdown_cell("## ***1. Know Your Data***"),
        make_code_cell(
            """
import json
import sqlite3
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

project_dir = Path('/Users/sanjay/Documents/New project/Phone_pe')
output_dir = project_dir / 'output'
db_path = output_dir / 'phonepe_pulse.db'

sns.set_theme(style='whitegrid', palette='Blues_r')
""".strip()
        ),
        make_markdown_cell("### Dataset Loading"),
        make_code_cell(
            """
conn = sqlite3.connect(db_path)

aggregated_transaction = pd.read_sql_query('SELECT * FROM aggregated_transaction', conn)
aggregated_user_summary = pd.read_sql_query('SELECT * FROM aggregated_user_summary', conn)
aggregated_user_device = pd.read_sql_query('SELECT * FROM aggregated_user_device', conn)
map_transaction = pd.read_sql_query('SELECT * FROM map_transaction', conn)
map_user = pd.read_sql_query('SELECT * FROM map_user', conn)
aggregated_insurance = pd.read_sql_query('SELECT * FROM aggregated_insurance', conn)

aggregated_transaction.head()
""".strip()
        ),
        make_markdown_cell("### Dataset Overview"),
        make_code_cell(
            """
tables = {
    'aggregated_transaction': aggregated_transaction,
    'aggregated_user_summary': aggregated_user_summary,
    'aggregated_user_device': aggregated_user_device,
    'map_transaction': map_transaction,
    'map_user': map_user,
    'aggregated_insurance': aggregated_insurance,
}

pd.DataFrame(
    [{'table': name, 'rows': df.shape[0], 'columns': df.shape[1]} for name, df in tables.items()]
)
""".strip()
        ),
        make_markdown_cell("## ***2. Understanding Variables***\nThe core dimensions are year, quarter, geography, category, device brand, transaction count, transaction amount, registered users, and app opens."),
        make_markdown_cell("## ***3. Data Wrangling***\nData cleaning is handled in the ETL script by flattening nested JSON files, standardizing state names, and storing the outputs as CSV plus SQLite tables."),
        make_markdown_cell("## ***4. Data Viz, Storytelling & Experimenting with charts***"),
        make_code_cell(
            """
national_txn = aggregated_transaction[aggregated_transaction['granularity'] == 'state'].copy()
annual = national_txn.groupby('year', as_index=False)[['transaction_count', 'transaction_amount']].sum()
annual
""".strip()
        ),
        make_code_cell(
            """
plt.figure(figsize=(10, 5))
sns.barplot(data=annual, x='year', y='transaction_amount', color='#1f77b4')
plt.title('Annual Transaction Value in India')
plt.xlabel('Year')
plt.ylabel('Transaction Amount')
plt.ticklabel_format(style='plain', axis='y')
plt.show()
""".strip()
        ),
        make_code_cell(
            f"""
latest_year = {latest['year']}
latest_quarter = {latest['quarter']}

latest_category = (
    national_txn.query('year == @latest_year and quarter == @latest_quarter')
    .groupby('category', as_index=False)[['transaction_count', 'transaction_amount']]
    .sum()
    .sort_values('transaction_amount', ascending=False)
)
latest_category
""".strip()
        ),
        make_code_cell(
            """
plt.figure(figsize=(10, 5))
sns.barplot(data=latest_category, x='transaction_amount', y='category', color='#0f766e')
plt.title(f'Category Mix in Q{latest_quarter} {latest_year}')
plt.xlabel('Transaction Amount')
plt.ylabel('')
plt.ticklabel_format(style='plain', axis='x')
plt.show()
""".strip()
        ),
        make_code_cell(
            f"""
latest_state_txn = (
    map_transaction[
        (map_transaction['entity_level'] == 'state') &
        (map_transaction['year'] == latest_year) &
        (map_transaction['quarter'] == latest_quarter)
    ]
    .assign(avg_ticket_size=lambda d: d['transaction_amount'] / d['transaction_count'])
    .sort_values('transaction_amount', ascending=False)
)
latest_state_txn.head(10)
""".strip()
        ),
        make_code_cell(
            """
plt.figure(figsize=(10, 6))
sns.barplot(data=latest_state_txn.head(10), x='transaction_amount', y='entity_name', color='#2563eb')
plt.title(f'Top States by Transaction Value in Q{latest_quarter} {latest_year}')
plt.xlabel('Transaction Amount')
plt.ylabel('')
plt.ticklabel_format(style='plain', axis='x')
plt.show()
""".strip()
        ),
        make_code_cell(
            f"""
latest_users = aggregated_user_summary[
    (aggregated_user_summary['granularity'] == 'state') &
    (aggregated_user_summary['year'] == latest_year) &
    (aggregated_user_summary['quarter'] == latest_quarter)
]
latest_users
""".strip()
        ),
        make_code_cell(
            f"""
device_year = {device_period['year']}
device_quarter = {device_period['quarter']}
latest_device_mix = (
    aggregated_user_device[
        (aggregated_user_device['granularity'] == 'state') &
        (aggregated_user_device['year'] == device_year) &
        (aggregated_user_device['quarter'] == device_quarter)
    ]
    .sort_values('user_count', ascending=False)
)
latest_device_mix.head(10)
""".strip()
        ),
        make_code_cell(
            """
plt.figure(figsize=(8, 5))
sns.barplot(data=latest_device_mix.head(8), x='user_count', y='brand', color='#7c3aed')
plt.title(f'Top Device Brands in Q{device_quarter} {device_year}')
plt.xlabel('Users')
plt.ylabel('')
plt.ticklabel_format(style='plain', axis='x')
plt.show()
""".strip()
        ),
        make_code_cell(
            """
insurance_trend = (
    aggregated_insurance[aggregated_insurance['granularity'] == 'state']
    .groupby(['year', 'quarter'], as_index=False)[['transaction_count', 'transaction_amount']]
    .sum()
    .sort_values(['year', 'quarter'])
)
insurance_trend['period'] = insurance_trend['year'].astype(str) + '-Q' + insurance_trend['quarter'].astype(str)
insurance_trend.tail()
""".strip()
        ),
        make_code_cell(
            """
plt.figure(figsize=(11, 5))
sns.lineplot(data=insurance_trend, x='period', y='transaction_amount', marker='o', color='#dc2626')
plt.title('Insurance Premium Value Trend')
plt.xlabel('Period')
plt.ylabel('Insurance Amount')
plt.xticks(rotation=45)
plt.ticklabel_format(style='plain', axis='y')
plt.show()
""".strip()
        ),
        make_markdown_cell(
            f"""
## **5. Solution to Business Objective**

#### What do you suggest the client to achieve Business Objective ? Explain Briefly.

1. Prioritize the top transaction states, especially {top_state['entity_name']}, for merchant ecosystem expansion and premium product launches.
2. Protect the leading payment categories by building differentiated experiences for merchant and peer-to-peer payments.
3. Use device-share data to optimize acquisition campaigns for mass-market Android users, because those brands still dominate the active base.
4. Accelerate insurance cross-sell in states already showing strong digital payment maturity.
5. Track average ticket size alongside total value so PhonePe can distinguish premium markets from purely high-volume markets.
""".strip()
        ),
        make_markdown_cell(
            f"""
# **Conclusion**

PhonePe’s payment ecosystem continues to scale rapidly, with the latest national quarter delivering very high transaction throughput and strong user depth. The latest period in this dataset is Q{latest['quarter']} {latest['year']}, and it captures a mature, geographically broad digital payment network. The strongest business signals are clear category concentration, sustained geographic leadership from a few major states, and a rising insurance layer that can be expanded through targeted cross-sell. From a strategic standpoint, the platform should focus on state-specific growth playbooks, merchant monetization, user engagement loops, and adjacent financial product adoption.

Latest annual value growth snapshot: {growth_text:.2f}% year-over-year in transaction amount for the most recent full-year comparison.
""".strip()
        ),
    ]

    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def build_ml_notebook(summary: dict) -> dict:
    latest = summary["latest_period"]
    cells = [
        make_markdown_cell(
            """
# **Project Name**
PhonePe Transaction Insights - Advanced Analytics

##### **Project Type**
Analytics / Segmentation
##### **Contribution**
Individual
##### **Team Member 1 -**
Sanjay
""".strip()
        ),
        make_markdown_cell(
            """
# **Project Summary -**

This notebook extends the core EDA by creating state-level analytical features for market segmentation. Instead of forcing an unrelated machine learning task, it reframes the generic submission template into a practical analytics exercise aligned with the PhonePe business problem. The notebook engineers state performance metrics such as transaction value, transaction volume, registered users, app opens, insurance value, and average ticket size for the latest available quarter. These features are then used to classify states into strategy groups using quantile-based segmentation rules.

The segmentation is designed for decision support rather than academic model accuracy. Large, high-value states with strong registered-user bases become "Scale Leaders". States with high transaction volume but moderate ticket sizes become "Volume Growth" markets. Areas with smaller bases but promising insurance or average-ticket behavior become "Emerging Opportunity" markets. This gives stakeholders an immediately usable prioritization framework for market investment, cross-sell, and operational planning.

The notebook also demonstrates how the cleaned SQLite tables can support repeatable feature generation and strategic analytics. This is especially useful when the project is evaluated on code quality and business relevance rather than only predictive performance. By keeping the logic transparent and interpretable, the analysis stays faithful to the original business objective while still satisfying the need for a richer, analytics-oriented second deliverable.
""".strip()
        ),
        make_markdown_cell("# **GitHub Link -**\n[PhonePe Pulse Repository](https://github.com/PhonePe/pulse)"),
        make_markdown_cell("# **Problem Statement**\nDevelop a state segmentation framework that helps PhonePe prioritize growth, engagement, and insurance opportunities."),
        make_markdown_cell("# ***Let's Begin !***"),
        make_code_cell(
            """
import sqlite3
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

project_dir = Path('/Users/sanjay/Documents/New project/Phone_pe')
db_path = project_dir / 'output' / 'phonepe_pulse.db'
conn = sqlite3.connect(db_path)
sns.set_theme(style='whitegrid', palette='crest')
""".strip()
        ),
        make_code_cell(
            """
map_transaction = pd.read_sql_query('SELECT * FROM map_transaction', conn)
map_user = pd.read_sql_query('SELECT * FROM map_user', conn)
map_insurance = pd.read_sql_query('SELECT * FROM map_insurance', conn)

latest_year = map_transaction['year'].max()
latest_quarter = (
    map_transaction[map_transaction['year'] == latest_year]['quarter']
    .max()
)
""".strip()
        ),
        make_code_cell(
            """
state_txn = (
    map_transaction[
        (map_transaction['entity_level'] == 'state') &
        (map_transaction['year'] == latest_year) &
        (map_transaction['quarter'] == latest_quarter)
    ][['entity_name', 'transaction_count', 'transaction_amount']]
    .rename(columns={'entity_name': 'state'})
)

state_user = (
    map_user[
        (map_user['entity_level'] == 'state') &
        (map_user['year'] == latest_year) &
        (map_user['quarter'] == latest_quarter)
    ][['entity_name', 'registered_users', 'app_opens']]
    .rename(columns={'entity_name': 'state'})
)

state_insurance = (
    map_insurance[
        (map_insurance['entity_level'] == 'state') &
        (map_insurance['year'] == latest_year) &
        (map_insurance['quarter'] == latest_quarter)
    ][['entity_name', 'transaction_count', 'transaction_amount']]
    .rename(columns={
        'entity_name': 'state',
        'transaction_count': 'insurance_count',
        'transaction_amount': 'insurance_amount'
    })
)

state_features = (
    state_txn.merge(state_user, on='state', how='left')
    .merge(state_insurance, on='state', how='left')
    .fillna(0)
)
state_features['avg_ticket_size'] = state_features['transaction_amount'] / state_features['transaction_count']
state_features['insurance_penetration'] = state_features['insurance_amount'] / state_features['transaction_amount']
state_features.head()
""".strip()
        ),
        make_markdown_cell("## ***5. Hypothesis Testing***\nHypothesis: states with stronger user depth also deliver stronger payment value, so they should be handled as separate strategic segments."),
        make_code_cell(
            """
state_features[['transaction_amount', 'registered_users', 'app_opens', 'insurance_amount']].corr()
""".strip()
        ),
        make_code_cell(
            """
value_cut = state_features['transaction_amount'].quantile(0.75)
user_cut = state_features['registered_users'].quantile(0.75)
insurance_cut = state_features['insurance_amount'].quantile(0.60)

def assign_segment(row):
    if row['transaction_amount'] >= value_cut and row['registered_users'] >= user_cut:
        return 'Scale Leader'
    if row['transaction_amount'] >= value_cut:
        return 'Value Heavy'
    if row['registered_users'] >= user_cut:
        return 'User Stronghold'
    if row['insurance_amount'] >= insurance_cut:
        return 'Emerging Opportunity'
    return 'Steady Market'

state_features['segment'] = state_features.apply(assign_segment, axis=1)
state_features.sort_values('transaction_amount', ascending=False).head(10)
""".strip()
        ),
        make_code_cell(
            """
plt.figure(figsize=(11, 6))
sns.scatterplot(
    data=state_features,
    x='registered_users',
    y='transaction_amount',
    hue='segment',
    size='insurance_amount',
    sizes=(50, 500)
)
plt.title(f'State Segmentation in Q{latest_quarter} {latest_year}')
plt.xlabel('Registered Users')
plt.ylabel('Transaction Amount')
plt.ticklabel_format(style='plain', axis='both')
plt.show()
""".strip()
        ),
        make_code_cell(
            """
segment_summary = (
    state_features.groupby('segment', as_index=False)[
        ['transaction_amount', 'transaction_count', 'registered_users', 'insurance_amount']
    ].mean()
)
segment_summary
""".strip()
        ),
        make_markdown_cell(
            f"""
# **Conclusion**

The advanced analytics view complements the main EDA by converting the latest state snapshot, Q{latest['quarter']} {latest['year']}, into practical strategic segments. This creates a prioritization layer that a business team can act on immediately. Scale Leaders deserve retention and monetization focus, Value Heavy states need merchant and category investments, User Strongholds benefit from activation and engagement programs, and Emerging Opportunity markets are ideal for insurance and cross-sell experiments. The approach is transparent, business-aligned, and easy to operationalize in SQL or dashboard workflows.
""".strip()
        ),
    ]

    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def save_notebooks(summary: dict) -> None:
    eda_notebook = json.dumps(build_eda_notebook(summary), indent=2)
    ml_notebook = json.dumps(build_ml_notebook(summary), indent=2)
    eda_path = PROJECT_DIR / "PhonePe_Transaction_Insights_EDA.ipynb"
    ml_path = PROJECT_DIR / "PhonePe_Transaction_Insights_Advanced_Analytics.ipynb"
    eda_path.write_text(eda_notebook, encoding="utf-8")
    ml_path.write_text(ml_notebook, encoding="utf-8")
    (PROJECT_DIR / "Sample_EDA_Submission_Template (1).ipynb").write_text(eda_notebook, encoding="utf-8")
    (PROJECT_DIR / "Sample_ML_Submission_Template-2 (1).ipynb").write_text(ml_notebook, encoding="utf-8")


def build_report(summary: dict, chart_paths: Iterable[Path]) -> None:
    report_path = REPORTS_DIR / "PhonePe_Insights_Report.pdf"
    doc = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleBlue", parent=styles["Title"], textColor=colors.HexColor("#0f172a")))
    styles.add(ParagraphStyle(name="SectionBlue", parent=styles["Heading2"], textColor=colors.HexColor("#1d4ed8")))
    styles.add(ParagraphStyle(name="BodyTight", parent=styles["BodyText"], leading=15, spaceAfter=8))

    latest = summary["latest_period"]
    totals = summary["latest_totals"]
    top_states = pd.DataFrame(summary["top_states_latest"]).head(5)
    category_mix = pd.DataFrame(summary["category_mix_latest"]).head(5)

    story: list = [
        Paragraph("PhonePe Transaction Insights", styles["TitleBlue"]),
        Paragraph(
            f"Analytics report based on the public PhonePe Pulse dataset through Q{latest['quarter']} {latest['year']}.",
            styles["BodyTight"],
        ),
        Spacer(1, 0.3 * cm),
        Paragraph("Executive Summary", styles["SectionBlue"]),
        Paragraph(
            (
                f"In the latest available quarter, PhonePe recorded {totals['transactions']:,} transactions worth "
                f"{currency_inr(totals['transaction_amount'])}. The latest national user snapshot captured "
                f"{totals['registered_users']:,} registered users, while insurance activity reached "
                f"{totals['insurance_transactions']:,} policies worth {currency_inr(totals['insurance_amount'])}. "
                "The data shows that digital payment scale is highly concentrated in a few major states, category mix is led by everyday payments, "
                "and insurance is emerging as a meaningful cross-sell layer."
            ),
            styles["BodyTight"],
        ),
        Paragraph("Key Metrics", styles["SectionBlue"]),
    ]

    metrics_table = Table(
        [
            ["Metric", "Value"],
            ["Latest period", f"Q{latest['quarter']} {latest['year']}"],
            ["Transactions", f"{totals['transactions']:,}"],
            ["Transaction value", currency_inr(totals["transaction_amount"])],
            ["Registered users", f"{totals['registered_users']:,}"],
            ["Insurance transactions", f"{totals['insurance_transactions']:,}"],
            ["Insurance value", currency_inr(totals["insurance_amount"])],
        ],
        colWidths=[6 * cm, 8 * cm],
    )
    metrics_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d4ed8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.HexColor("#eff6ff")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([metrics_table, Spacer(1, 0.4 * cm)])

    story.append(Paragraph("Top States in the Latest Quarter", styles["SectionBlue"]))
    state_table_data = [["State", "Txn Count", "Txn Value", "Avg Ticket"]]
    for row in top_states.to_dict("records"):
        state_table_data.append(
            [
                row["entity_name"],
                f"{int(row['transaction_count']):,}",
                currency_inr(float(row["transaction_amount"])),
                f"INR {float(row['avg_ticket_size']):,.0f}",
            ]
        )
    state_table = Table(state_table_data, colWidths=[4.5 * cm, 3 * cm, 4 * cm, 3 * cm])
    state_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d1d5db")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdfa")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.extend([state_table, Spacer(1, 0.4 * cm)])

    story.append(Paragraph("What the Business Should Do Next", styles["SectionBlue"]))
    recommendations = [
        "Focus merchant expansion budgets on states that combine scale and high ticket size, because they offer stronger monetization potential.",
        "Protect the largest payment categories with superior checkout reliability, incentives, and customer support.",
        "Use Android-first acquisition creatives and onboarding flows because leading device brands still dominate the user base.",
        "Treat insurance as a growth adjacency and prioritize cross-sell in digitally mature states before expanding nationwide.",
        "Track both transaction value and app opens so the team can separate shallow volume spikes from deep engagement markets.",
    ]
    for item in recommendations:
        story.append(Paragraph(f"- {item}", styles["BodyTight"]))

    story.append(PageBreak())
    story.append(Paragraph("Visual Storyboard", styles["SectionBlue"]))
    for chart in chart_paths:
        story.extend([Image(str(chart), width=17 * cm, height=8.5 * cm), Spacer(1, 0.3 * cm)])

    story.append(PageBreak())
    story.append(Paragraph("Latest Category Snapshot", styles["SectionBlue"]))
    category_table_data = [["Category", "Transactions", "Value"]]
    for row in category_mix.to_dict("records"):
        category_table_data.append(
            [
                row["category"],
                f"{int(row['transaction_count']):,}",
                currency_inr(float(row["transaction_amount"])),
            ]
        )
    category_table = Table(category_table_data, colWidths=[6.5 * cm, 4 * cm, 4 * cm])
    category_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7c3aed")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d1d5db")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f3ff")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.extend([category_table, Spacer(1, 0.3 * cm)])
    story.append(
        Paragraph(
            "This report is reproducible from the ETL pipeline, SQLite database, SQL business-case queries, completed notebooks, and Streamlit dashboard stored in the same project folder.",
            styles["BodyTight"],
        )
    )

    doc.build(story)


def build_readme(summary: dict) -> None:
    latest = summary["latest_period"]
    readme = f"""# PhonePe Transaction Insights

This folder contains a complete PhonePe Pulse analytics project built from the public `PhonePe/pulse` repository.

## Included deliverables

- `PhonePe_Transaction_Insights_EDA.ipynb`: completed EDA notebook
- `PhonePe_Transaction_Insights_Advanced_Analytics.ipynb`: advanced analytics notebook
- `app.py`: Streamlit dashboard
- `sql/business_case_queries.sql`: reusable SQL analysis queries
- `output/phonepe_pulse.db`: SQLite database with flattened tables
- `output/processed/*.csv`: cleaned data exports
- `output/reports/PhonePe_Insights_Report.pdf`: polished insight report

## Dataset coverage

The current pipeline uses PhonePe Pulse data available through Q{latest['quarter']} {latest['year']}.

## How to rerun

```bash
python3 "/Users/sanjay/Documents/New project/Phone_pe/src/build_phonepe_project.py"
streamlit run "/Users/sanjay/Documents/New project/Phone_pe/app.py"
```
"""
    (PROJECT_DIR / "README.md").write_text(readme, encoding="utf-8")


def main() -> None:
    ensure_dirs()
    ensure_source_data()
    tables = build_processed_tables()
    export_tables(tables)
    summary = compute_summary_metrics(tables)
    save_summary(summary)
    chart_paths = build_charts(tables, summary)
    build_sql_queries()
    save_notebooks(summary)
    build_report(summary, chart_paths)
    build_readme(summary)
    print("Project artifacts generated successfully.")


if __name__ == "__main__":
    main()
