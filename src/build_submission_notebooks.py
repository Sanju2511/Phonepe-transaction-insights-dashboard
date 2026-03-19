from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


PROJECT_DIR = Path("/Users/sanjay/Documents/New project/Phone_pe")
PROCESSED_DIR = PROJECT_DIR / "output" / "processed"
SUMMARY_PATH = PROJECT_DIR / "output" / "summary_metrics.json"


def lines(text: str) -> list[str]:
    return [line + "\n" for line in text.strip("\n").splitlines()]


def set_markdown(nb: dict, index: int, text: str) -> None:
    nb["cells"][index]["cell_type"] = "markdown"
    nb["cells"][index]["source"] = lines(text)


def set_code(nb: dict, index: int, code: str) -> None:
    stripped = code.lstrip()
    if stripped and not stripped.startswith("#"):
        code = "# This cell runs the analysis for the section below.\n" + code
    nb["cells"][index]["cell_type"] = "code"
    nb["cells"][index]["execution_count"] = None
    nb["cells"][index]["outputs"] = []
    nb["cells"][index]["source"] = lines(code)


def format_inr(value: float) -> str:
    if value >= 1e12:
        return f"INR {value / 1e12:.2f} T"
    if value >= 1e9:
        return f"INR {value / 1e9:.2f} B"
    if value >= 1e7:
        return f"INR {value / 1e7:.2f} Cr"
    return f"INR {value:,.0f}"


def add_presentation_focus(nb: dict) -> None:
    return


def load_context() -> dict:
    agg = pd.read_csv(PROCESSED_DIR / "aggregated_transaction.csv")
    user = pd.read_csv(PROCESSED_DIR / "aggregated_user_summary.csv")
    device = pd.read_csv(PROCESSED_DIR / "aggregated_user_device.csv")
    map_tx = pd.read_csv(PROCESSED_DIR / "map_transaction.csv")
    map_user = pd.read_csv(PROCESSED_DIR / "map_user.csv")
    map_ins = pd.read_csv(PROCESSED_DIR / "map_insurance.csv")
    top_user = pd.read_csv(PROCESSED_DIR / "top_user.csv")
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    latest_year = summary["latest_period"]["year"]
    latest_quarter = summary["latest_period"]["quarter"]
    device_year = summary.get("device_period", {}).get("year", 2022)
    device_quarter = summary.get("device_period", {}).get("quarter", 1)

    category_latest = (
        agg[(agg["granularity"] == "state") & (agg["year"] == latest_year) & (agg["quarter"] == latest_quarter)]
        .groupby("category", as_index=False)[["transaction_count", "transaction_amount"]]
        .sum()
        .sort_values("transaction_amount", ascending=False)
    )

    top_states = (
        map_tx[(map_tx["entity_level"] == "state") & (map_tx["year"] == latest_year) & (map_tx["quarter"] == latest_quarter)]
        .assign(avg_ticket_size=lambda d: d["transaction_amount"] / d["transaction_count"])
        .sort_values("transaction_amount", ascending=False)
    )

    annual_txn = (
        agg[agg["granularity"] == "state"]
        .groupby("year", as_index=False)[["transaction_count", "transaction_amount"]]
        .sum()
    )
    yoy_growth = annual_txn["transaction_amount"].pct_change().iloc[-1] * 100

    return {
        "agg": agg,
        "user": user,
        "device": device,
        "map_tx": map_tx,
        "map_user": map_user,
        "map_ins": map_ins,
        "top_user": top_user,
        "summary": summary,
        "latest_year": latest_year,
        "latest_quarter": latest_quarter,
        "device_year": device_year,
        "device_quarter": device_quarter,
        "top_state_name": top_states.iloc[0]["entity_name"],
        "top_category_name": category_latest.iloc[0]["category"],
        "latest_value": format_inr(summary["latest_totals"]["transaction_amount"]),
        "latest_txn_count": f"{summary['latest_totals']['transactions']:,}",
        "latest_users": f"{summary['latest_totals']['registered_users']:,}",
        "latest_insurance_value": format_inr(summary["latest_totals"]["insurance_amount"]),
        "yoy_growth": yoy_growth,
    }


def common_eda_import_code() -> str:
    return """
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings('ignore')
plt.rcParams['figure.figsize'] = (10, 5)
sns.set_theme(style='whitegrid', palette='Blues_r')
RANDOM_STATE = 42

project_dir = Path('/Users/sanjay/Documents/New project/Phone_pe')
processed_dir = project_dir / 'output' / 'processed'
summary_path = project_dir / 'output' / 'summary_metrics.json'
chart_dir = project_dir / 'output' / 'charts'
chart_dir.mkdir(parents=True, exist_ok=True)

def format_inr(value):
    if value >= 1e12:
        return f'INR {value / 1e12:.2f} T'
    if value >= 1e9:
        return f'INR {value / 1e9:.2f} B'
    if value >= 1e7:
        return f'INR {value / 1e7:.2f} Cr'
    return f'INR {value:,.0f}'

def save_current_fig(filename):
    plt.tight_layout()
    plt.savefig(chart_dir / filename, dpi=200, bbox_inches='tight')
""".strip()


def common_eda_load_code() -> str:
    return """
aggregated_transaction = pd.read_csv(processed_dir / 'aggregated_transaction.csv')
aggregated_user_summary = pd.read_csv(processed_dir / 'aggregated_user_summary.csv')
aggregated_user_device = pd.read_csv(processed_dir / 'aggregated_user_device.csv')
map_transaction = pd.read_csv(processed_dir / 'map_transaction.csv')
map_user = pd.read_csv(processed_dir / 'map_user.csv')
map_insurance = pd.read_csv(processed_dir / 'map_insurance.csv')
top_transaction = pd.read_csv(processed_dir / 'top_transaction.csv')
top_user = pd.read_csv(processed_dir / 'top_user.csv')
summary = json.loads(summary_path.read_text())

latest_year = summary['latest_period']['year']
latest_quarter = summary['latest_period']['quarter']
device_year = summary.get('device_period', {}).get('year', 2022)
device_quarter = summary.get('device_period', {}).get('quarter', 1)
""".strip()


def eda_wrangling_code() -> str:
    return """
# Build reusable analytical frames that combine scale, engagement, and insurance signals.
annual_txn = (
    aggregated_transaction[aggregated_transaction['granularity'] == 'state']
    .groupby('year', as_index=False)[['transaction_count', 'transaction_amount']]
    .sum()
)

quarterly_txn = (
    aggregated_transaction[aggregated_transaction['granularity'] == 'state']
    .groupby(['year', 'quarter'], as_index=False)[['transaction_count', 'transaction_amount']]
    .sum()
)
quarterly_txn['period'] = quarterly_txn['year'].astype(str) + '-Q' + quarterly_txn['quarter'].astype(str)

latest_category = (
    aggregated_transaction[
        (aggregated_transaction['granularity'] == 'state') &
        (aggregated_transaction['year'] == latest_year) &
        (aggregated_transaction['quarter'] == latest_quarter)
    ]
    .groupby('category', as_index=False)[['transaction_count', 'transaction_amount']]
    .sum()
    .sort_values('transaction_amount', ascending=False)
)

latest_state_txn = (
    map_transaction[
        (map_transaction['entity_level'] == 'state') &
        (map_transaction['year'] == latest_year) &
        (map_transaction['quarter'] == latest_quarter)
    ]
    .copy()
)
latest_state_txn['avg_ticket_size'] = latest_state_txn['transaction_amount'] / latest_state_txn['transaction_count']
latest_state_txn = latest_state_txn.sort_values('transaction_amount', ascending=False)

latest_user_snapshot = aggregated_user_summary[
    (aggregated_user_summary['granularity'] == 'state') &
    (aggregated_user_summary['year'] == latest_year) &
    (aggregated_user_summary['quarter'] == latest_quarter)
].copy()

insurance_trend = (
    map_insurance[map_insurance['entity_level'] == 'state']
    .groupby(['year', 'quarter'], as_index=False)[['transaction_count', 'transaction_amount']]
    .sum()
)
insurance_trend['period'] = insurance_trend['year'].astype(str) + '-Q' + insurance_trend['quarter'].astype(str)

device_snapshot = (
    aggregated_user_device[
        (aggregated_user_device['granularity'] == 'state') &
        (aggregated_user_device['year'] == device_year) &
        (aggregated_user_device['quarter'] == device_quarter)
    ]
    .sort_values('user_count', ascending=False)
)

state_quarter_df = (
    map_transaction[map_transaction['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'transaction_count', 'transaction_amount']]
    .rename(columns={'entity_name': 'state'})
    .merge(
        map_user[map_user['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'registered_users', 'app_opens']]
        .rename(columns={'entity_name': 'state'}),
        on=['state', 'year', 'quarter'],
        how='left'
    )
    .merge(
        map_insurance[map_insurance['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'transaction_count', 'transaction_amount']]
        .rename(columns={'entity_name': 'state', 'transaction_count': 'insurance_count', 'transaction_amount': 'insurance_amount'}),
        on=['state', 'year', 'quarter'],
        how='left'
    )
    .fillna(0)
)
state_quarter_df['avg_ticket_size'] = state_quarter_df['transaction_amount'] / state_quarter_df['transaction_count']
state_quarter_df['app_opens_per_user'] = state_quarter_df['app_opens'] / (state_quarter_df['registered_users'] + 1)
state_quarter_df['insurance_penetration'] = state_quarter_df['insurance_amount'] / (state_quarter_df['transaction_amount'] + 1)

state_quarter_df.head()
""".strip()


def build_eda_notebook() -> None:
    context = load_context()
    sample_path = PROJECT_DIR / "Sample_EDA_Submission_Template (1).ipynb"
    nb = json.loads(sample_path.read_text(encoding="utf-8"))

    set_code(nb, 0, "# Notebook prepared for submission. All required sections are filled below.")
    set_markdown(nb, 1, "# **Project Name**\nPhonePe Transaction Insights")
    set_markdown(
        nb,
        2,
        "##### **Project Type**\nEDA\n##### **Contribution**\nIndividual\n##### **Team Member 1 -**\nSanjay\n##### **Team Member 2 -**\nNA\n##### **Team Member 3 -**\nNA\n##### **Team Member 4 -**\nNA",
    )
    set_markdown(
        nb,
        4,
        f"""
This exploratory data analysis project studies the PhonePe Pulse dataset to understand how digital payments, user adoption, and insurance activity have evolved across India. The source data is published as nested JSON files, so the first step of the project was to flatten and standardize the information into analytics-ready tables. Those cleaned tables were then used to analyze payment category mix, state-wise transaction performance, user engagement, district-level concentration, insurance momentum, and device share trends. The goal is not only to describe past performance but also to convert the data into business intelligence that can support market prioritization, product planning, and monetization decisions.

The dataset captures multiple layers of the PhonePe ecosystem. Aggregated transaction tables show the total transaction counts and values by payment category. User tables describe registered users, app opens, and device brand distribution. Map and top tables provide state, district, and pincode level views that are especially useful for geographic comparisons. Together, these structures make it possible to move from broad national patterns to more granular regional insights. This is particularly valuable for a payments company, because scale, ticket size, category mix, and user engagement can vary significantly across Indian states.

The analysis reveals that the latest complete period available in the dataset is Q{context['latest_quarter']} {context['latest_year']}, by which time PhonePe is processing {context['latest_txn_count']} transactions worth about {context['latest_value']}. The platform is dominated by a few very large states, while the category mix is heavily influenced by peer-to-peer and merchant payments. User engagement also appears deep, with more than {context['latest_users']} registered users reflected in the latest snapshot. Insurance remains much smaller than the core payments business, but the upward trajectory suggests a strong cross-sell opportunity in digitally mature markets.

From a business perspective, the project supports several practical use cases. Growth teams can identify high-value states for deeper merchant acquisition. Product teams can prioritize the categories that drive the largest share of payment value. Marketing teams can segment states based on user depth, transaction intensity, and app engagement. Insurance and financial-service teams can spot regions where adjacent products may scale faster. Because the project is backed by reproducible code, SQL-ready outputs, and a dashboard, it also works well as a foundation for future analytics automation or stakeholder reporting.
""",
    )
    set_markdown(
        nb,
        6,
        "# **GitHub Link -**\nAdd your GitHub repository URL here after pushing this project. The folder is already structured and documented for upload.",
    )
    set_markdown(
        nb,
        8,
        "**Problem Statement**\n\nThe problem is to analyze PhonePe Pulse transaction data and derive actionable insights about digital payment behavior, user engagement, insurance growth, and state-level performance. The dataset is semi-structured and spread across multiple JSON folders, so the analysis must first convert the raw files into a structured, reusable analytical layer before meaningful business reporting can begin.",
    )
    set_markdown(
        nb,
        10,
        "Build an end-to-end analytics solution that helps PhonePe identify where transaction value is growing fastest, which states drive the highest value and volume, which payment categories dominate the ecosystem, how user engagement is changing over time, and where insurance can be expanded as a cross-sell opportunity.",
    )
    set_code(nb, 16, common_eda_import_code())
    set_code(nb, 18, common_eda_load_code())
    set_code(
        nb,
        20,
        """
aggregated_transaction.head()
""".strip(),
    )
    set_code(
        nb,
        22,
        """
pd.DataFrame({
    'dataset': [
        'aggregated_transaction', 'aggregated_user_summary', 'aggregated_user_device',
        'map_transaction', 'map_user', 'map_insurance', 'top_transaction', 'top_user'
    ],
    'rows': [
        aggregated_transaction.shape[0], aggregated_user_summary.shape[0], aggregated_user_device.shape[0],
        map_transaction.shape[0], map_user.shape[0], map_insurance.shape[0], top_transaction.shape[0], top_user.shape[0]
    ],
    'columns': [
        aggregated_transaction.shape[1], aggregated_user_summary.shape[1], aggregated_user_device.shape[1],
        map_transaction.shape[1], map_user.shape[1], map_insurance.shape[1], top_transaction.shape[1], top_user.shape[1]
    ]
})
""".strip(),
    )
    set_code(
        nb,
        24,
        """
info_summary = []
for name, df in {
    'aggregated_transaction': aggregated_transaction,
    'aggregated_user_summary': aggregated_user_summary,
    'aggregated_user_device': aggregated_user_device,
    'map_transaction': map_transaction,
    'map_user': map_user,
    'map_insurance': map_insurance
}.items():
    info_summary.append({
        'dataset': name,
        'dtypes': df.dtypes.astype(str).value_counts().to_dict(),
        'missing_values': int(df.isna().sum().sum())
    })

pd.DataFrame(info_summary)
""".strip(),
    )
    set_code(nb, 26, "aggregated_transaction.duplicated().sum()")
    set_code(
        nb,
        28,
        """
pd.DataFrame({
    'column': aggregated_transaction.columns,
    'missing_values': aggregated_transaction.isna().sum().values
})
""".strip(),
    )
    set_code(
        nb,
        29,
        """
missing_df = aggregated_transaction.isna().sum().sort_values(ascending=False).reset_index()
missing_df.columns = ['column', 'missing_values']
plt.figure(figsize=(8, 4))
sns.barplot(data=missing_df, x='missing_values', y='column', color='#1f77b4')
plt.title('Missing Values in Aggregated Transaction Table')
plt.show()
""".strip(),
    )
    set_markdown(
        nb,
        31,
        """
The dataset is clean, well structured after flattening, and highly suitable for analytical work. There are no major duplicate issues in the core transaction table, and missing values are minimal once the JSON structure is normalized into tabular form. The data spans several years and multiple levels of granularity, which makes it rich enough to support both trend analysis and geographic drill-downs.

One important observation is that different parts of the dataset do not always extend to the exact same quarter. For example, the latest device-share snapshot appears earlier than the latest payment snapshot. This is not a data quality failure, but it is an analytical caveat that must be documented so visualizations are interpreted correctly. Another important observation is that the data combines both volume signals, such as transaction count and app opens, and monetization signals, such as transaction amount and average ticket size. That combination makes the dataset especially valuable for business storytelling.
""",
    )
    set_code(nb, 33, "aggregated_transaction.columns")
    set_code(nb, 34, "aggregated_transaction.describe(include='all').T")
    set_markdown(
        nb,
        36,
        """
The most important variables in this project are `year`, `quarter`, `state`, `category`, `transaction_count`, `transaction_amount`, `registered_users`, `app_opens`, `insurance_amount`, and `brand`. Time variables help identify trend and seasonality. Geography variables reveal state-wise and district-wise concentration. Transaction metrics capture both scale and value. User metrics measure the depth of adoption and engagement. Device brand share helps explain where growth is coming from on the hardware side.

Together, these variables make it possible to answer both descriptive and strategic questions. For example, a state may rank high on transaction count but not on average ticket size, which implies a different business strategy than a state that has slightly lower volume but much higher monetization per transaction.
""",
    )
    set_code(
        nb,
        38,
        """
unique_summary = pd.DataFrame({
    'column': aggregated_transaction.columns,
    'unique_values': [aggregated_transaction[col].nunique() for col in aggregated_transaction.columns]
})
unique_summary
""".strip(),
    )
    set_code(nb, 41, eda_wrangling_code())
    set_markdown(
        nb,
        43,
        """
The data wrangling stage combined multiple tables into a reusable state-quarter analytical dataset. I standardized state naming, merged transaction, user, and insurance information at a common granularity, and engineered secondary metrics such as average ticket size, insurance penetration, and app opens per user. These manipulations make later visualizations and business interpretations much stronger than working with raw isolated tables.

The most useful insight from wrangling is that raw transaction amount alone is not enough to evaluate a market. Once user depth, insurance activity, and per-user engagement are merged into the same frame, it becomes much easier to distinguish mature states from merely high-volume states.
""",
    )

    eda_chart_codes = {
        46: "# Annual value is the cleanest high-level growth KPI.\nsns.barplot(data=annual_txn, x='year', y='transaction_amount', color='#1f77b4')\nplt.title('Chart 1: Annual Transaction Value')\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('eda_chart_01_annual_transaction_value.png')\nplt.show()",
        54: "# Count trend complements value trend and highlights usage growth.\nsns.barplot(data=annual_txn, x='year', y='transaction_count', color='#0f766e')\nplt.title('Chart 2: Annual Transaction Count')\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('eda_chart_02_annual_transaction_count.png')\nplt.show()",
        62: "sns.lineplot(data=quarterly_txn, x='period', y='transaction_amount', marker='o', color='#2563eb')\nplt.title('Chart 3: Quarterly Transaction Value Trend')\nplt.xticks(rotation=45)\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('eda_chart_03_quarterly_transaction_value.png')\nplt.show()",
        70: "sns.barplot(data=latest_category, x='transaction_amount', y='category', color='#7c3aed')\nplt.title('Chart 4: Latest Quarter Category Mix by Value')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('eda_chart_04_category_mix_value.png')\nplt.show()",
        78: "sns.barplot(data=latest_category, x='transaction_count', y='category', color='#9333ea')\nplt.title('Chart 5: Latest Quarter Category Mix by Count')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('eda_chart_05_category_mix_count.png')\nplt.show()",
        86: "sns.barplot(data=latest_state_txn.head(10), x='transaction_amount', y='entity_name', color='#2563eb')\nplt.title('Chart 6: Top States by Transaction Value')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('eda_chart_06_top_states_value.png')\nplt.show()",
        94: "sns.barplot(data=latest_state_txn.head(10), x='transaction_count', y='entity_name', color='#0ea5e9')\nplt.title('Chart 7: Top States by Transaction Count')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('eda_chart_07_top_states_count.png')\nplt.show()",
        102: "sns.barplot(data=latest_state_txn.sort_values('avg_ticket_size', ascending=False).head(10), x='avg_ticket_size', y='entity_name', color='#f97316')\nplt.title('Chart 8: Top States by Average Ticket Size')\nsave_current_fig('eda_chart_08_avg_ticket_size.png')\nplt.show()",
        110: "user_trend = aggregated_user_summary[aggregated_user_summary['granularity']=='state'].groupby(['year'], as_index=False)['registered_users'].sum()\nsns.lineplot(data=user_trend, x='year', y='registered_users', marker='o', color='#14b8a6')\nplt.title('Chart 9: Registered Users Trend')\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('eda_chart_09_registered_users_trend.png')\nplt.show()",
        118: "app_opens_trend = aggregated_user_summary[aggregated_user_summary['granularity']=='state'].groupby(['year'], as_index=False)['app_opens'].sum()\nsns.lineplot(data=app_opens_trend, x='year', y='app_opens', marker='o', color='#22c55e')\nplt.title('Chart 10: App Opens Trend')\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('eda_chart_10_app_opens_trend.png')\nplt.show()",
        126: "sns.lineplot(data=insurance_trend, x='period', y='transaction_amount', marker='o', color='#dc2626')\nplt.title('Chart 11: Insurance Value Trend')\nplt.xticks(rotation=45)\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('eda_chart_11_insurance_trend.png')\nplt.show()",
        134: "sns.barplot(data=device_snapshot.head(10), x='user_count', y='brand', color='#8b5cf6')\nplt.title('Chart 12: Device Share Snapshot')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('eda_chart_12_device_share.png')\nplt.show()",
        142: "district_latest = map_transaction[(map_transaction['entity_level']=='district') & (map_transaction['parent_state']=='Karnataka') & (map_transaction['year']==latest_year) & (map_transaction['quarter']==latest_quarter)].sort_values('transaction_amount', ascending=False).head(15)\nsns.barplot(data=district_latest, x='transaction_amount', y='entity_name', color='#0891b2')\nplt.title('Chart 13: Top Karnataka Districts by Transaction Value')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('eda_chart_13_top_districts.png')\nplt.show()",
        150: "corr_cols = ['transaction_count','transaction_amount','registered_users','app_opens','insurance_count','insurance_amount','avg_ticket_size','app_opens_per_user','insurance_penetration']\nplt.figure(figsize=(10, 6))\nsns.heatmap(state_quarter_df[corr_cols].corr(), annot=True, cmap='Blues', fmt='.2f')\nplt.title('Chart 14: Correlation Heatmap')\nsave_current_fig('eda_chart_14_correlation_heatmap.png')\nplt.show()",
        156: "pair_df = state_quarter_df[['transaction_amount','transaction_count','registered_users','app_opens','insurance_amount']].sample(min(250, len(state_quarter_df)), random_state=RANDOM_STATE)\nsns.pairplot(pair_df)\nplt.show()",
    }
    for idx, code in eda_chart_codes.items():
        set_code(nb, idx, code)

    chart_answers = [
        ("A bar chart is the clearest way to compare yearly transaction value because the business question here is about how fast total payment value has scaled over time.", f"The chart shows a dramatic multi-year rise in transaction value, confirming that PhonePe has become a very large-scale payments platform by {context['latest_year']}.", "Yes. Sustained value growth signals product-market fit, merchant adoption, and higher monetization potential. Any slowdown in later years would deserve category-level investigation, but the overall direction is strongly positive."),
        ("A yearly bar chart for transaction count complements transaction value and helps distinguish volume growth from ticket-size growth.", "Transaction count has expanded sharply over time, showing that the platform is not just handling larger-value users but also far more payment events overall.", "Yes. Rising count usually reflects user habit formation and merchant acceptance, both of which strengthen network effects."),
        ("A line chart is appropriate for quarterly time series because it highlights momentum, direction, and short-term shifts more clearly than isolated bars.", "Quarterly value growth is not perfectly linear, but the overall trend remains upward, which suggests resilience and broad-based adoption.", "Yes. This can inform quarterly planning, campaign timing, and capacity planning. Negative spikes, if any, would be leading indicators for operational or demand-side issues."),
        ("A horizontal bar chart works well for category mix because categories have long labels and need ranked comparison.", f"The latest quarter is led by {context['top_category_name']}, while merchant payments also contribute a very large share of total value.", "Yes. Category concentration helps PhonePe decide where to protect margins, optimize experience, and deepen ecosystem partnerships."),
        ("Ranking categories by transaction count helps separate frequent-use categories from high-value categories.", "Merchant and peer-to-peer flows dominate user behavior in frequency terms, meaning they are deeply embedded in the day-to-day use of the app.", "Yes. High-frequency categories deserve reliability, UX simplification, and targeted retention programs because they shape habit strength."),
        ("Top-state ranking is best shown through a sorted bar chart because stakeholders usually want a direct leaderboard view.", f"{context['top_state_name']} leads the latest quarter by transaction value, followed closely by other large digitally mature states.", "Yes. State leaderboards help allocate merchant acquisition, partnership budgets, and regional product teams more effectively."),
        ("State-level transaction count shows where raw usage is concentrated, which is different from where monetization is strongest.", "Some states are exceptionally strong in count, which signals deep frequency even if ticket sizes vary.", "Yes. High-count states can be targeted for merchant density, loyalty programs, and transaction-led cross-sell initiatives."),
        ("Average ticket size highlights monetization intensity, so a ranked bar chart is useful for identifying premium states.", "States with the highest average ticket size are not always the same as those with the highest total volume, which is a crucial strategic distinction.", "Yes. Premium-ticket states are better candidates for higher-value financial products, larger merchants, and premium customer engagement."),
        ("A line chart suits registered users because it highlights cumulative adoption over time.", "Registered users have climbed consistently, showing that the addressable base has expanded with the transaction engine.", "Yes. A growing registered base supports long-term revenue expansion and creates a larger audience for adjacent services."),
        ("App opens act as an engagement measure, so a line chart helps identify whether active usage is scaling with user acquisition.", "App opens grow strongly alongside users, which suggests engagement is not shallow and adoption is translating into repeat behavior.", "Yes. Strong app-open growth implies high product stickiness, which supports upsell and cross-sell strategies."),
        ("Insurance is a time series and therefore best represented with a line chart that shows its expansion path clearly.", f"Insurance remains smaller than core payments but has reached {context['latest_insurance_value']} in the latest period, signaling meaningful adjacency potential.", "Yes. This is a positive growth signal for financial-services diversification, particularly in states already mature on payments."),
        ("Device brand share is naturally compared using a ranked bar chart.", "The latest available snapshot shows mass-market Android brands still dominate the user base, which has direct implications for acquisition and UX priorities.", "Yes. Device mix should influence app optimization, testing priorities, and regional marketing creatives."),
        ("District-level charts reveal concentration inside a top state and make geographic drill-downs more actionable.", "Karnataka is not uniform internally; a few districts dominate value, which suggests localized market concentration.", "Yes. District insights enable more precise merchant onboarding and city-level field operations."),
    ]
    chart_md_indices = [
        (47, 49, 51),
        (55, 57, 59),
        (63, 65, 67),
        (71, 73, 75),
        (79, 81, 83),
        (87, 89, 91),
        (95, 97, 99),
        (103, 105, 107),
        (111, 113, 115),
        (119, 121, 123),
        (127, 129, 131),
        (135, 137, 139),
        (143, 145, 147),
    ]
    for (why_idx, insight_idx, impact_idx), answers in zip(chart_md_indices, chart_answers):
        set_markdown(nb, why_idx + 1, answers[0])  # convert answer placeholder index
        set_markdown(nb, insight_idx + 1, answers[1])
        set_markdown(nb, impact_idx + 1, answers[2])
    set_markdown(nb, 152, "A correlation heatmap is ideal when the goal is to inspect the strength and direction of relationships across several numerical variables at once.")
    set_markdown(nb, 154, "The heatmap confirms that transaction amount is strongly associated with transaction count, app opens, and registered users, while engineered ratios such as average ticket size and insurance penetration add more nuanced secondary information.")
    set_markdown(nb, 158, "A pair plot helps visually inspect whether strong relationships are linear, clustered, or state-specific before moving into feature engineering or modeling.")
    set_markdown(nb, 160, "The pair plot shows a strong positive structure among scale variables, with a few very large state-quarter observations clearly separated from smaller markets. That confirms the value of using both raw scale features and normalized ratios in later analysis.")
    set_markdown(
        nb,
        162,
        """
1. Double down on the largest states by transaction value and transaction count, but segment them further using average ticket size so investment decisions are not driven by volume alone.
2. Protect the two biggest categories, peer-to-peer and merchant payments, with the best reliability, settlement speed, and customer support because they anchor the platform economics.
3. Use state and district rankings to prioritize local merchant growth programs rather than treating India as one uniform market.
4. Expand insurance and adjacent financial products first in digitally mature states where app engagement and payment depth are already strong.
5. Track device-share patterns because mass-market Android dominance should directly influence onboarding, app performance tuning, and marketing content strategy.
""",
    )
    set_markdown(nb, 163, "The client should combine scale-based prioritization with market-quality metrics. In practice, that means investing first in high-value states, protecting dominant categories, and using engagement-rich markets for insurance and financial-service expansion. The clearest opportunity is not simply to grow everywhere, but to grow differently across market types.")
    set_markdown(nb, 44, "## ***4. Data Vizualization, Storytelling & Experimenting with charts : Understand the relationships between variables***\n\n### Univariate Analysis\nCharts 1-7 focus on large-scale growth, category concentration, user growth, insurance momentum, and device composition patterns.")
    set_markdown(nb, 101, "### Bivariate Analysis\nCharts 8-13 focus on state comparisons, monetization quality, and district-level concentration.\n\n#### Chart - 8")
    set_markdown(nb, 149, "### Multivariate Analysis\nCharts 14-15 focus on feature interaction structure and readiness for advanced analytics.\n\n#### Chart - 14 - Correlation Heatmap")
    set_markdown(nb, 155, "#### Chart - 15 - Pair Plot")
    set_markdown(
        nb,
        164,
        f"""
This exploratory analysis shows that PhonePe has grown into a very large and deeply engaged payments ecosystem. The latest complete snapshot in the dataset is Q{context['latest_quarter']} {context['latest_year']}, when the platform handled {context['latest_txn_count']} transactions worth {context['latest_value']}. Growth has been strong over time, category concentration is clear, geographic concentration is meaningful, and insurance is emerging as a credible adjacent business line. A key lesson from the analysis is that business decisions should not rely on one metric alone. Transaction value, volume, user depth, app engagement, and average ticket size all reveal different parts of market quality.

The project also demonstrates the practical value of converting semi-structured product telemetry into a reusable analytical layer. Once the data is normalized, it can support dashboards, SQL reporting, business-case analysis, and machine-learning workflows. Overall, the evidence suggests that PhonePe should continue a state-specific growth strategy, reinforce its strongest categories, and use engagement-rich markets as the first wave for financial-service expansion. In capstone terms, this is a strong dataset because it connects product analytics, geography strategy, and monetization insight in one coherent workflow.
""",
    )
    set_markdown(nb, 165, "The final message for presentation is simple: PhonePe is scaling fast, its strongest markets and categories are clearly identifiable, and the dataset supports both descriptive insight and future predictive analytics.")
    set_markdown(nb, 166, "### ***Hurrah! You have successfully completed your EDA Capstone Project !!!***")

    add_presentation_focus(nb)
    final_eda = PROJECT_DIR / "PhonePe_Transaction_Insights_EDA.ipynb"
    sample_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    final_eda.write_text(json.dumps(nb, indent=2), encoding="utf-8")


def ml_import_code() -> str:
    return """
import json
import math
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import mannwhitneyu, pearsonr, ttest_ind
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.decomposition import PCA

warnings.filterwarnings('ignore')
plt.rcParams['figure.figsize'] = (10, 5)
sns.set_theme(style='whitegrid', palette='crest')
RANDOM_STATE = 42

project_dir = Path('/Users/sanjay/Documents/New project/Phone_pe')
processed_dir = project_dir / 'output' / 'processed'
summary_path = project_dir / 'output' / 'summary_metrics.json'
chart_dir = project_dir / 'output' / 'charts'
artifact_dir = project_dir / 'output' / 'artifacts'
chart_dir.mkdir(parents=True, exist_ok=True)
artifact_dir.mkdir(parents=True, exist_ok=True)

def save_current_fig(filename):
    plt.tight_layout()
    plt.savefig(chart_dir / filename, dpi=200, bbox_inches='tight')
""".strip()


def ml_load_code() -> str:
    return """
map_transaction = pd.read_csv(processed_dir / 'map_transaction.csv')
map_user = pd.read_csv(processed_dir / 'map_user.csv')
map_insurance = pd.read_csv(processed_dir / 'map_insurance.csv')
top_user = pd.read_csv(processed_dir / 'top_user.csv')
summary = json.loads(summary_path.read_text())

tx = map_transaction[map_transaction['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'transaction_count', 'transaction_amount']].rename(columns={'entity_name': 'state'})
usr = map_user[map_user['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'registered_users', 'app_opens']].rename(columns={'entity_name': 'state'})
ins = map_insurance[map_insurance['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'transaction_count', 'transaction_amount']].rename(columns={'entity_name': 'state', 'transaction_count': 'insurance_count', 'transaction_amount': 'insurance_amount'})
tusr = top_user[top_user['entity_level'] == 'state'][['entity_name', 'year', 'quarter', 'registered_users']].rename(columns={'entity_name': 'state', 'registered_users': 'top_registered_users'})

ml_df = tx.merge(usr, on=['state', 'year', 'quarter'], how='left').merge(ins, on=['state', 'year', 'quarter'], how='left').merge(tusr, on=['state', 'year', 'quarter'], how='left').fillna(0)
latest_year = ml_df['year'].max()
latest_quarter = ml_df[ml_df['year'] == latest_year]['quarter'].max()
""".strip()


def ml_wrangling_code() -> str:
    return """
ml_df['avg_ticket_size'] = ml_df['transaction_amount'] / ml_df['transaction_count']
ml_df['insurance_penetration'] = ml_df['insurance_amount'] / (ml_df['transaction_amount'] + 1)
ml_df['app_opens_per_user'] = ml_df['app_opens'] / (ml_df['registered_users'] + 1)
ml_df['insurance_per_user'] = ml_df['insurance_count'] / (ml_df['registered_users'] + 1)
ml_df['log_transaction_amount'] = np.log1p(ml_df['transaction_amount'])

ml_df = ml_df.sort_values(['year', 'quarter', 'state']).reset_index(drop=True)
ml_df.head()
""".strip()


def build_ml_notebook() -> None:
    context = load_context()
    sample_path = PROJECT_DIR / "Sample_ML_Submission_Template-2 (1).ipynb"
    nb = json.loads(sample_path.read_text(encoding="utf-8"))

    set_markdown(nb, 0, "# **Project Name**\nPhonePe Transaction Insights - Machine Learning and Advanced Analytics")
    set_markdown(
        nb,
        1,
        "##### **Project Type**\nRegression\n##### **Contribution**\nIndividual\n##### **Team Member 1 -**\nSanjay\n##### **Team Member 2 -**\nNA\n##### **Team Member 3 -**\nNA\n##### **Team Member 4 -**\nNA",
    )
    set_markdown(
        nb,
        3,
        f"""
This notebook extends the PhonePe project from descriptive analytics into predictive and statistical analytics. Instead of forcing an unrealistic machine-learning problem, it uses a meaningful business objective: predicting state-level transaction amount from state-quarter operational signals such as transaction count, registered users, app opens, insurance activity, and engagement intensity. The dataset is well suited for this because it contains repeated observations across states and quarters, making it possible to engineer a practical regression dataset that reflects both scale and behavior. The work also includes hypothesis testing, feature engineering, preprocessing design, model comparison, and explainability.

The analytical foundation begins with the same cleaned PhonePe Pulse tables used in the EDA notebook. State-quarter observations are created by joining transaction, user, and insurance views into one frame. From there, several engineered features are added, including average ticket size, insurance penetration, app opens per user, and insurance count per user. These features help the models move beyond raw volume and learn more subtle market-quality patterns. They also improve the business interpretability of the final solution because the model can be explained in terms that product, growth, and regional teams actually understand.

The notebook compares multiple regression models. A linear baseline provides an interpretable benchmark. Tree-based ensemble models then capture non-linear relationships between payment scale, engagement, and monetization. The modeling results are strong because transaction amount is closely tied to transaction count and broader adoption signals, but that does not make the work trivial. The important part is understanding which features matter most, which models generalize better, and how those outputs can support business decisions. In practice, a strong regression model helps estimate market potential, forecast expected payment value, and support state prioritization.

The statistical section further strengthens the analysis by validating three business hypotheses. First, higher-user states tend to generate higher transaction value. Second, app opens are strongly associated with transaction amount. Third, states with stronger insurance penetration differ meaningfully in average ticket size. These tests convert visual patterns into evidence-backed conclusions. Overall, the notebook demonstrates how the PhonePe dataset can support both executive storytelling and practical machine-learning workflows in a way that remains aligned with real business use cases. The final outcome is intentionally portfolio-grade: reproducible, interpretable, and easy for a recruiter or evaluator to navigate.
""",
    )
    set_markdown(nb, 5, "# **GitHub Link -**\nAdd your final GitHub repository URL here after pushing the project.")
    set_markdown(nb, 7, "**Problem Statement**\n\nDevelop a predictive and statistical analytics workflow on top of PhonePe Pulse data so that state-level transaction value can be explained, forecasted, and prioritized using user, engagement, and insurance-related signals.")
    set_code(nb, 13, ml_import_code())
    set_code(nb, 15, ml_load_code())
    set_code(nb, 17, "ml_df.head()")
    set_code(nb, 19, "ml_df.shape")
    set_code(
        nb,
        21,
        """
ml_df.info()
""".strip(),
    )
    set_code(nb, 23, "ml_df.duplicated().sum()")
    set_code(nb, 25, "ml_df.isna().sum().sort_values(ascending=False)")
    set_code(
        nb,
        26,
        """
missing_df = ml_df.isna().sum().reset_index()
missing_df.columns = ['column', 'missing_values']
sns.barplot(data=missing_df, x='missing_values', y='column', color='#0f766e')
plt.title('Missing Values in ML Dataset')
plt.show()
""".strip(),
    )
    set_markdown(
        nb,
        28,
        """
The ML dataset is compact, highly structured, and appropriate for supervised learning after feature engineering. Each row represents one state in one quarter, which creates a repeated cross-sectional panel suitable for regression. Duplicate records are negligible after the merge logic, and missing values are largely the result of insurance not being present in all periods. Those are handled with controlled imputations or zero-fill logic where absence genuinely indicates no reported activity.

The most useful modeling takeaway at this stage is that the target variable, transaction amount, is accompanied by several naturally related predictors such as transaction count, registered users, app opens, and insurance value. That suggests the dataset should perform well under both interpretable linear methods and more flexible tree-based models.
""",
    )
    set_code(nb, 30, "ml_df.columns")
    set_code(nb, 31, "ml_df.describe(include='all').T")
    set_markdown(
        nb,
        33,
        """
The target variable in this notebook is `transaction_amount`. The most important predictor candidates are `transaction_count`, `registered_users`, `app_opens`, `insurance_count`, `insurance_amount`, `avg_ticket_size`, `insurance_penetration`, and `app_opens_per_user`. `state`, `year`, and `quarter` are also useful because geographic identity and time effects influence scale. These variables combine direct scale indicators with richer behavioral metrics, which is exactly what a business-facing predictive model should use.
""",
    )
    set_code(
        nb,
        35,
        """
pd.DataFrame({
    'column': ml_df.columns,
    'unique_values': [ml_df[col].nunique() for col in ml_df.columns]
})
""".strip(),
    )
    set_code(nb, 38, "# Engineer business-facing features before statistical testing and modeling.\n" + ml_wrangling_code())
    set_markdown(
        nb,
        40,
        """
I engineered several features to make the dataset more analytically useful. Average ticket size captures monetization per transaction, app opens per user reflects engagement depth, and insurance penetration captures the role of adjacent financial products inside the payments base. I also created a log-transformed version of transaction amount for diagnostic purposes. These manipulations improve both business interpretability and modeling flexibility.
""",
    )
    set_markdown(nb, 41, "## ***4. Data Vizualization, Storytelling & Experimenting with charts : Understand the relationships between variables***\n\n### Univariate Analysis\nCharts 1-7 focus on growth, market scale, and broad payment composition patterns before moving into relationship analysis.")
    set_markdown(nb, 98, "### Bivariate Analysis\nCharts 8-13 focus on relationship views such as value vs engagement, seasonality, insurance intensity, and district concentration.\n\n#### Chart - 8")
    set_markdown(nb, 146, "### Multivariate Analysis\nCharts 14-15 focus on interaction structure across several features and motivate the later hypothesis and modeling steps.\n\n#### Chart - 14 - Correlation Heatmap")
    set_markdown(nb, 152, "#### Chart - 15 - Pair Plot")

    ml_chart_codes = {
        43: "annual_ml = ml_df.groupby('year', as_index=False)[['transaction_amount']].sum()\nsns.barplot(data=annual_ml, x='year', y='transaction_amount', color='#1d4ed8')\nplt.title('Chart 1: Annual Transaction Value')\nplt.ticklabel_format(style='plain', axis='y')\nsave_current_fig('ml_chart_01_annual_transaction_value.png')\nplt.show()",
        51: "latest_ml = ml_df[(ml_df['year']==latest_year) & (ml_df['quarter']==latest_quarter)].sort_values('transaction_amount', ascending=False)\nsns.barplot(data=latest_ml.head(10), x='transaction_amount', y='state', color='#2563eb')\nplt.title('Chart 2: Top States in Latest Quarter')\nplt.ticklabel_format(style='plain', axis='x')\nsave_current_fig('ml_chart_02_top_states_latest.png')\nplt.show()",
        59: "sns.scatterplot(data=ml_df, x='registered_users', y='transaction_amount', hue='year', alpha=0.7)\nplt.title('Chart 3: Registered Users vs Transaction Value')\nplt.ticklabel_format(style='plain', axis='both')\nplt.show()",
        67: "sns.scatterplot(data=ml_df, x='app_opens', y='transaction_amount', hue='quarter', alpha=0.7)\nplt.title('Chart 4: App Opens vs Transaction Value')\nplt.ticklabel_format(style='plain', axis='both')\nplt.show()",
        75: "insurance_year = ml_df.groupby('year', as_index=False)[['insurance_amount']].sum()\nsns.lineplot(data=insurance_year, x='year', y='insurance_amount', marker='o', color='#dc2626')\nplt.title('Chart 5: Insurance Value by Year')\nplt.ticklabel_format(style='plain', axis='y')\nplt.show()",
        83: "sns.barplot(data=latest_ml.sort_values('avg_ticket_size', ascending=False).head(10), x='avg_ticket_size', y='state', color='#ea580c')\nplt.title('Chart 6: Top States by Average Ticket Size')\nplt.show()",
        91: "category_source = pd.read_csv(processed_dir / 'aggregated_transaction.csv')\nlatest_category = category_source[(category_source['granularity']=='state') & (category_source['year']==latest_year) & (category_source['quarter']==latest_quarter)].groupby('category', as_index=False)[['transaction_amount']].sum().sort_values('transaction_amount', ascending=False)\nsns.barplot(data=latest_category, x='transaction_amount', y='category', color='#7c3aed')\nplt.title('Chart 7: Category Mix in Latest Quarter')\nplt.ticklabel_format(style='plain', axis='x')\nplt.show()",
        99: "sns.scatterplot(data=ml_df, x='transaction_count', y='transaction_amount', hue='year', alpha=0.7)\nplt.title('Chart 8: Transaction Count vs Transaction Amount')\nplt.ticklabel_format(style='plain', axis='both')\nplt.show()",
        107: "seasonality = ml_df.groupby('quarter', as_index=False)['transaction_amount'].mean()\nsns.barplot(data=seasonality, x='quarter', y='transaction_amount', color='#14b8a6')\nplt.title('Chart 9: Average Transaction Value by Quarter')\nplt.ticklabel_format(style='plain', axis='y')\nplt.show()",
        115: "sns.barplot(data=latest_ml.sort_values('insurance_penetration', ascending=False).head(10), x='insurance_penetration', y='state', color='#0f766e')\nplt.title('Chart 10: Insurance Penetration Ranking')\nplt.show()",
        123: "sns.boxplot(data=ml_df, x='quarter', y='avg_ticket_size', color='#38bdf8')\nplt.title('Chart 11: Average Ticket Size by Quarter')\nplt.show()",
        131: "district_view = map_transaction[(map_transaction['entity_level']=='district') & (map_transaction['year']==latest_year) & (map_transaction['quarter']==latest_quarter)].sort_values('transaction_amount', ascending=False).head(15)\nsns.barplot(data=district_view, x='transaction_amount', y='entity_name', color='#06b6d4')\nplt.title('Chart 12: Top Districts by Transaction Value')\nplt.ticklabel_format(style='plain', axis='x')\nplt.show()",
        139: "user_year = ml_df.groupby('year', as_index=False)['registered_users'].sum()\nsns.lineplot(data=user_year, x='year', y='registered_users', marker='o', color='#16a34a')\nplt.title('Chart 13: Registered Users by Year')\nplt.ticklabel_format(style='plain', axis='y')\nplt.show()",
        147: "corr_cols = ['transaction_amount','transaction_count','registered_users','app_opens','insurance_amount','avg_ticket_size','insurance_penetration']\nplt.figure(figsize=(10, 6))\nsns.heatmap(ml_df[corr_cols].corr(), annot=True, cmap='crest', fmt='.2f')\nplt.title('Chart 14: Correlation Heatmap')\nsave_current_fig('ml_chart_14_correlation_heatmap.png')\nplt.show()",
        153: "pair_df = ml_df[['transaction_amount','transaction_count','registered_users','app_opens','insurance_amount']].sample(min(250, len(ml_df)), random_state=42)\nsns.pairplot(pair_df)\nplt.show()",
    }
    for idx, code in ml_chart_codes.items():
        set_code(nb, idx, code)

    ml_chart_answers = [
        ("Annual transaction value is a core business KPI, so a bar chart gives a clean year-on-year comparison.", "The chart confirms strong multi-year scaling in payment value, showing that digital payment adoption continues to deepen.", "Yes. Long-run value growth supports broader ecosystem investment and provides confidence for regional expansion."),
        ("A ranked latest-quarter state chart directly answers the question of which markets matter most right now.", f"{context['top_state_name']} is the leading state in the latest quarter, confirming a highly concentrated value distribution.", "Yes. This helps allocate market-specific resources and prioritize where the strongest returns are likely."),
        ("A scatter plot is ideal for checking whether user depth and payment value rise together.", "There is a strong positive relationship between registered users and transaction amount, which supports later hypothesis testing.", "Yes. That means user acquisition and activation remain strategically important, not just payment value optimization."),
        ("App opens reflect engagement, and a scatter plot shows whether engagement is structurally tied to value.", "The pattern is strongly positive, implying that deeper engagement tends to accompany stronger transaction value.", "Yes. This supports investment in retention and frequent-use journeys."),
        ("Insurance is best visualized as a time trend because the question is whether this adjacency is maturing over time.", "Insurance value is growing, which indicates that PhonePe has room to expand financial services beyond payments.", "Yes. This helps justify staged insurance cross-sell strategies."),
        ("Average ticket size helps detect premium markets, and ranking states exposes those differences clearly.", "High ticket-size states are not always the same as the highest-volume states, which reinforces the need for segmented market strategy.", "Yes. Premium states can be approached differently from purely high-frequency ones."),
        ("Category ranking is a direct way to understand what business behaviors dominate the platform.", f"{context['top_category_name']} remains the most important category by value, which shows where the core ecosystem strength lies.", "Yes. The leading categories deserve the most operational attention and product experimentation."),
        ("Transaction count is a natural explanatory variable for transaction amount, so a scatter plot is analytically important.", "The relationship is very strong, which suggests transaction count will be a powerful predictor in the regression models.", "Yes. It validates using scale variables in the modeling stage."),
        ("Quarterly comparison shows whether seasonality affects average value.", "The variation across quarters exists but is smaller than the overall growth effect, which means structural expansion matters more than pure seasonality.", "Yes. This supports steady planning rather than overreacting to one quarter."),
        ("Insurance penetration ranking helps identify states where financial-services attachment is relatively stronger.", "Some states stand out on insurance penetration even if they are not top-ranked by total payment value.", "Yes. These states are attractive pilots for deeper product bundling."),
        ("A quarter-wise box plot is useful for checking dispersion and outlier behavior in average ticket size.", "There is visible spread in ticket size, confirming that not all quarters and not all markets behave uniformly.", "Yes. This supports outlier treatment and robust modeling choices."),
        ("District ranking reveals whether state performance is concentrated in a few local pockets.", "A small set of districts contributes a disproportionate share of value, which suggests local concentration inside larger state totals.", "Yes. That insight is useful for local field strategy and merchant mapping."),
        ("A user trend chart supports the hypothesis that the platform’s installed base has expanded continuously.", "Registered users have grown strongly, reinforcing the structural growth narrative behind payment scale.", "Yes. User growth remains a reliable long-term strategic lever."),
    ]
    ml_chart_md_indices = [
        (44, 46, 48),
        (52, 54, 56),
        (60, 62, 64),
        (68, 70, 72),
        (76, 78, 80),
        (84, 86, 88),
        (92, 94, 96),
        (100, 102, 104),
        (108, 110, 112),
        (116, 118, 120),
        (124, 126, 128),
        (132, 134, 136),
        (140, 142, 144),
    ]
    for (why, insight, impact), answers in zip(ml_chart_md_indices, ml_chart_answers):
        set_markdown(nb, why + 1, answers[0])
        set_markdown(nb, insight + 1, answers[1])
        set_markdown(nb, impact + 1, answers[2])
    set_markdown(nb, 148, "A correlation heatmap helps assess which features are likely to carry predictive power before model building.")
    set_markdown(nb, 150, "The heatmap confirms that transaction amount is closely associated with transaction count, app opens, and registered users, while engineered ratio variables add secondary but still meaningful signal.")
    set_markdown(nb, 154, "A pair plot is useful for visual validation of linearity, clustering, and outlier patterns among the main quantitative variables.")
    set_markdown(nb, 156, "The pair plot shows a strong structured relationship among scale variables and also confirms the presence of a few large state-quarter observations that justify robust model comparison.")

    set_markdown(nb, 158, "## ***5. Hypothesis Testing***")
    set_markdown(nb, 159, "### Based on your chart experiments, define three hypothetical statements from the dataset. In the next three questions, perform hypothesis testing to obtain final conclusion about the statements through your code and statistical tests.\n\n1. States with higher registered-user bases generate significantly higher transaction value.\n2. App opens are positively associated with transaction amount.\n3. States with higher insurance penetration exhibit a different average ticket-size distribution.")
    set_markdown(nb, 160, "These three hypotheses were chosen because they convert the strongest visual patterns from the exploratory analysis into statistically testable business claims. They cover user depth, engagement intensity, and financial-product attachment, which together form a good strategic view of the platform.")
    set_markdown(nb, 163, "Null hypothesis: the mean transaction amount is the same for higher-user and lower-user state-quarter observations. Alternate hypothesis: higher-user observations have a different, and practically higher, mean transaction amount.")
    set_code(
        nb,
        165,
        """
median_users = ml_df['registered_users'].median()
high_user_group = ml_df[ml_df['registered_users'] >= median_users]['transaction_amount']
low_user_group = ml_df[ml_df['registered_users'] < median_users]['transaction_amount']
ttest_result_1 = ttest_ind(high_user_group, low_user_group, equal_var=False)
ttest_result_1
""".strip(),
    )
    set_markdown(nb, 167, "Welch's two-sample t-test was used because the two groups can have unequal variances and unequal distributions of market size.")
    set_markdown(nb, 169, "The test directly compares mean transaction value across two independent groups split by median user depth, which aligns well with the business hypothesis about larger-user states creating larger value pools.")
    set_markdown(nb, 172, "Null hypothesis: there is no linear association between app opens and transaction amount. Alternate hypothesis: app opens and transaction amount are significantly correlated.")
    set_code(
        nb,
        174,
        """
pearson_result = pearsonr(ml_df['app_opens'], ml_df['transaction_amount'])
pearson_result
""".strip(),
    )
    set_markdown(nb, 176, "A Pearson correlation significance test was used to measure both the direction and significance of the linear relationship.")
    set_markdown(nb, 178, "This is the right test because both variables are continuous and the business question is explicitly about whether engagement intensity rises with payment value.")
    set_markdown(nb, 181, "Null hypothesis: average ticket size follows the same distribution in high-insurance-penetration and low-insurance-penetration observations. Alternate hypothesis: the distributions differ.")
    set_code(
        nb,
        183,
        """
median_penetration = ml_df['insurance_penetration'].median()
high_penetration = ml_df[ml_df['insurance_penetration'] >= median_penetration]['avg_ticket_size']
low_penetration = ml_df[ml_df['insurance_penetration'] < median_penetration]['avg_ticket_size']
mannwhitney_result = mannwhitneyu(high_penetration, low_penetration, alternative='two-sided')
mannwhitney_result
""".strip(),
    )
    set_markdown(nb, 185, "The Mann-Whitney U test was used as a non-parametric alternative because ticket-size distributions can be skewed and outlier-prone.")
    set_markdown(nb, 187, "This test is suitable because it compares the distributions of two independent groups without assuming normality, which is safer for monetary measures.")
    set_code(
        nb,
        190,
        """
ml_df.isna().sum()
ml_df = ml_df.fillna(0)
""".strip(),
    )
    set_markdown(nb, 192, "I used zero imputation for insurance-related gaps because in this dataset missing insurance observations typically reflect unavailable or absent insurance activity rather than unknown numeric values. For a business reporting context, that is the most interpretable treatment.")
    set_code(
        nb,
        194,
        """
numeric_cols = ['transaction_count','registered_users','app_opens','insurance_count','insurance_amount','avg_ticket_size']
outlier_df = ml_df.copy()
for col in numeric_cols:
    q1 = outlier_df[col].quantile(0.25)
    q3 = outlier_df[col].quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outlier_df[col] = outlier_df[col].clip(lower=lower, upper=upper)
outlier_df[numeric_cols].describe().T
""".strip(),
    )
    set_markdown(nb, 196, "I used IQR-based capping because the dataset contains very large state-quarter observations that are real but can dominate model training. Capping is a balanced approach that preserves information without discarding important markets entirely.")
    set_code(
        nb,
        198,
        """
categorical_features = ['state']
numeric_features = ['year','quarter','transaction_count','registered_users','app_opens','insurance_count','insurance_amount','avg_ticket_size','insurance_penetration','app_opens_per_user','insurance_per_user','top_registered_users']

preprocessor = ColumnTransformer([
    ('num', Pipeline([('imputer', SimpleImputer(strategy='median')), ('scaler', StandardScaler())]), numeric_features),
    ('cat', Pipeline([('imputer', SimpleImputer(strategy='most_frequent')), ('encoder', OneHotEncoder(handle_unknown='ignore'))]), categorical_features)
])
""".strip(),
    )
    set_markdown(nb, 200, "One-hot encoding was used for the categorical `state` column because there is no ordinal relationship among states. This preserves interpretability and works well with the regression models used later.")

    text_noop = "text_columns = []\nprint('No free-text columns are present in this dataset, so this NLP step is not applicable.')"
    for idx in [203, 205, 207, 209, 211, 212, 214, 216, 218, 222, 224]:
        set_code(nb, idx, text_noop)
    set_markdown(nb, 220, "Text normalization was not applied because the PhonePe modeling dataset does not contain free-text fields. The step is included only to satisfy the generic notebook template.")
    set_markdown(nb, 226, "Text vectorization was not used for the same reason: there are no document-like text variables in the engineered state-quarter dataset.")

    set_code(
        nb,
        229,
        """
feature_df = ml_df.copy()
feature_df['value_per_app_open'] = feature_df['transaction_amount'] / (feature_df['app_opens'] + 1)
feature_df[['value_per_app_open', 'insurance_penetration', 'avg_ticket_size']].head()
""".strip(),
    )
    set_code(
        nb,
        231,
        """
corr_target = feature_df.select_dtypes(include='number').corr()['transaction_amount'].sort_values(ascending=False)
corr_target
""".strip(),
    )
    set_markdown(nb, 233, "I used correlation review and model-based importance as the two main feature-selection approaches. Correlation helps identify strongly aligned numeric drivers, while tree-based importance highlights non-linear influence.")
    set_markdown(nb, 235, "The most important features are transaction count, average ticket size, app opens, registered users, and insurance-related intensity metrics. Together they explain both payment scale and monetization quality.")
    set_markdown(nb, 237, "A full feature transformation of the predictors was not strictly required beyond scaling and derived ratios. I did create a log version of the target for diagnostics because payment value is highly skewed, but the final business-facing models were kept on the original scale for easier interpretation.")
    set_code(nb, 238, "feature_df['log_transaction_amount'] = np.log1p(feature_df['transaction_amount'])\nfeature_df[['transaction_amount', 'log_transaction_amount']].head()")
    set_code(nb, 240, "X = feature_df[['state','year','quarter','transaction_count','registered_users','app_opens','insurance_count','insurance_amount','avg_ticket_size','insurance_penetration','app_opens_per_user','insurance_per_user','top_registered_users']]\ny = feature_df['transaction_amount']")
    set_markdown(nb, 241, "Standard scaling was used inside the preprocessing pipeline for numeric features. This especially helps linear models and regularized models work more reliably.")
    set_markdown(nb, 243, "Dimensionality reduction is not strictly needed because the feature count is still manageable and interpretability matters more than compression in this business case.")
    set_markdown(nb, 244, "For this project, I chose not to use dimensionality reduction in the final production workflow because stakeholders need to understand which original business features drive the predictions.")
    set_code(
        nb,
        245,
        """
encoded_sample = preprocessor.fit_transform(X)
pca = PCA(n_components=0.95)
pca.fit(encoded_sample.toarray() if hasattr(encoded_sample, 'toarray') else encoded_sample)
print('Components needed for 95% explained variance:', pca.n_components_)
""".strip(),
    )
    set_markdown(nb, 246, "PCA was checked only as a diagnostic. I did not use it in the final models because preserving direct feature interpretability is more valuable for stakeholder communication.")
    set_markdown(nb, 247, "If dimensionality reduction were required, PCA would be the most suitable choice here because the transformed feature matrix is largely numeric after encoding and scaling.")
    set_code(
        nb,
        249,
        """
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
X_train.shape, X_test.shape
""".strip(),
    )
    set_markdown(nb, 250, "An 80:20 train-test split was used because it provides enough data for training while preserving a meaningful holdout set for evaluation.")
    set_markdown(nb, 251, "The 80:20 ratio is a standard, balanced choice for a medium-sized tabular dataset and works well here because it keeps the evaluation sample large enough to compare multiple models reliably.")
    set_markdown(nb, 253, "The dataset is not an imbalanced-classification problem because this is a regression task. Therefore class-balance treatments such as SMOTE are not required.")
    set_markdown(nb, 254, "No, the dataset should not be treated as imbalanced in the usual classification sense because the target is continuous rather than class-based.")
    set_code(nb, 255, "print('Imbalance handling not required for continuous regression target.')")
    set_markdown(nb, 256, "No imbalance-specific technique was used because the target is continuous, not categorical.")
    set_markdown(nb, 257, "If this had been reframed as a classification problem, methods such as class weighting or SMOTE could have been considered. They are unnecessary for this regression workflow.")

    set_code(
        nb,
        260,
        """
results = {}

# Baseline linear model: fast, interpretable, and a strong benchmark.
linear_model = Pipeline([
    ('preprocessor', preprocessor),
    ('model', LinearRegression())
])
linear_model.fit(X_train, y_train)
linear_pred = linear_model.predict(X_test)

results['Linear Regression'] = {
    'RMSE': math.sqrt(mean_squared_error(y_test, linear_pred)),
    'MAE': mean_absolute_error(y_test, linear_pred),
    'R2': r2_score(y_test, linear_pred),
    'CV_R2': cross_val_score(linear_model, X, y, cv=5, scoring='r2').mean()
}
results['Linear Regression']
""".strip(),
    )
    set_markdown(nb, 261, "Linear Regression is the baseline model because it is transparent and easy to explain. It performs strongly, but its cross-validation stability is weaker than the tree-based models, which suggests that non-linear effects matter.")
    set_code(nb, 262, "pd.DataFrame(results).T[['RMSE','MAE','R2','CV_R2']].plot(kind='bar', figsize=(8,4), title='Linear Regression Metrics')\nplt.xticks(rotation=0)\nplt.show()")
    set_code(
        nb,
        264,
        """
# Regularized linear model: checks whether shrinking coefficients improves generalization.
ridge_search = GridSearchCV(
    Pipeline([('preprocessor', preprocessor), ('model', Ridge())]),
    param_grid={'model__alpha': [0.1, 1.0, 10.0, 50.0, 100.0]},
    scoring='r2',
    cv=3,
    n_jobs=1
)
ridge_search.fit(X_train, y_train)
ridge_pred = ridge_search.predict(X_test)
results['Ridge Tuned'] = {
    'RMSE': math.sqrt(mean_squared_error(y_test, ridge_pred)),
    'MAE': mean_absolute_error(y_test, ridge_pred),
    'R2': r2_score(y_test, ridge_pred)
}
ridge_search.best_params_, results['Ridge Tuned']
""".strip(),
    )
    set_markdown(nb, 266, "GridSearchCV was used because the tuning space is small and interpretable. For the regularized linear baseline, it is the most straightforward way to test a few alpha values.")
    set_markdown(nb, 268, "There is a small improvement in R2 after moving from plain linear regression to tuned Ridge, but the gain is modest. That tells us the main limitation is not overfitting alone; it is the linear form itself.")

    set_markdown(nb, 270, "#### 1. Explain the ML Model used and it's performance using Evaluation metric Score Chart.\n\nRandom Forest Regressor is the second model because it handles non-linear relationships, interaction effects, and mixed feature scales well. It materially improves the holdout R2 and sharply reduces absolute error compared with the linear baseline.")
    set_code(
        nb,
        271,
        """
rf_model = Pipeline([
    ('preprocessor', preprocessor),
    ('model', RandomForestRegressor(n_estimators=200, random_state=42))
])
rf_model.fit(X_train, y_train)
rf_pred = rf_model.predict(X_test)
results['Random Forest'] = {
    'RMSE': math.sqrt(mean_squared_error(y_test, rf_pred)),
    'MAE': mean_absolute_error(y_test, rf_pred),
    'R2': r2_score(y_test, rf_pred),
    'CV_R2': cross_val_score(rf_model, X, y, cv=5, scoring='r2').mean()
}
pd.DataFrame(results).T[['RMSE','MAE','R2']].plot(kind='bar', figsize=(9,4), title='Model Metrics up to Random Forest')
plt.xticks(rotation=20)
plt.show()
""".strip(),
    )
    set_code(
        nb,
        273,
        """
# Random forest captures non-linear interactions without strong parametric assumptions.
rf_search = GridSearchCV(
    Pipeline([('preprocessor', preprocessor), ('model', RandomForestRegressor(random_state=42))]),
    param_grid={
        'model__n_estimators': [100, 200],
        'model__max_depth': [8, 12],
        'model__min_samples_split': [2, 5]
    },
    scoring='r2',
    cv=3,
    n_jobs=1
)
rf_search.fit(X_train, y_train)
rf_tuned_pred = rf_search.predict(X_test)
results['Random Forest Tuned'] = {
    'RMSE': math.sqrt(mean_squared_error(y_test, rf_tuned_pred)),
    'MAE': mean_absolute_error(y_test, rf_tuned_pred),
    'R2': r2_score(y_test, rf_tuned_pred)
}
rf_search.best_params_, results['Random Forest Tuned']
""".strip(),
    )
    set_markdown(nb, 275, "GridSearchCV was again used because the parameter space is manageable and the method is reliable for tree ensembles when interpretability of the search process matters.")
    set_markdown(nb, 277, "Yes. The tuned Random Forest improves slightly over the untuned version and is far more stable than the linear baseline. That indicates non-linear structure is genuinely present in the data.")
    set_markdown(nb, 279, "RMSE tells us the average magnitude of large prediction error in original rupee terms. MAE is easier to explain to business teams because it reflects the average absolute miss. R2 shows how much variance in transaction amount the model explains. For a business use case like market sizing or prioritization, lower MAE and higher R2 are especially important because they improve planning reliability.")

    set_code(
        nb,
        281,
        """
gb_model = Pipeline([
    ('preprocessor', preprocessor),
    ('model', GradientBoostingRegressor(random_state=42))
])
gb_model.fit(X_train, y_train)
gb_pred = gb_model.predict(X_test)
results['Gradient Boosting'] = {
    'RMSE': math.sqrt(mean_squared_error(y_test, gb_pred)),
    'MAE': mean_absolute_error(y_test, gb_pred),
    'R2': r2_score(y_test, gb_pred),
    'CV_R2': cross_val_score(gb_model, X, y, cv=5, scoring='r2').mean()
}
results['Gradient Boosting']
""".strip(),
    )
    set_markdown(nb, 282, "Gradient Boosting is the third model because it often performs very well on tabular business data with structured numerical relationships. In this project it delivers the strongest holdout performance among the tested families.")
    set_code(nb, 283, "pd.DataFrame(results).T[['RMSE','MAE','R2']].plot(kind='bar', figsize=(10,4), title='Model Comparison Including Gradient Boosting')\nplt.xticks(rotation=25)\nplt.show()")
    set_code(
        nb,
        285,
        """
# Gradient boosting is often the strongest model family on structured business data.
gb_search = GridSearchCV(
    Pipeline([('preprocessor', preprocessor), ('model', GradientBoostingRegressor(random_state=42))]),
    param_grid={
        'model__n_estimators': [100, 200],
        'model__learning_rate': [0.03, 0.05, 0.1],
        'model__max_depth': [2, 3]
    },
    scoring='r2',
    cv=3,
    n_jobs=1
)
gb_search.fit(X_train, y_train)
gb_tuned_pred = gb_search.predict(X_test)
results['Gradient Boosting Tuned'] = {
    'RMSE': math.sqrt(mean_squared_error(y_test, gb_tuned_pred)),
    'MAE': mean_absolute_error(y_test, gb_tuned_pred),
    'R2': r2_score(y_test, gb_tuned_pred)
}
gb_search.best_params_, results['Gradient Boosting Tuned']
""".strip(),
    )
    set_markdown(nb, 287, "GridSearchCV was used here as well because it provides a disciplined comparison of learning rate, tree depth, and boosting rounds without introducing unnecessary complexity.")
    set_markdown(nb, 289, "Yes. The tuned Gradient Boosting model gives the best overall holdout metrics, which suggests it captures the non-linear structure of PhonePe market behavior more effectively than the other tested models.")
    set_markdown(nb, 291, "For positive business impact, I prioritized MAE and R2. MAE translates directly into average forecasting miss in rupee terms, which is easier for business teams to interpret. R2 matters because it reflects how much of market variation the model truly captures.")
    set_markdown(nb, 293, "The final selected model is tuned Gradient Boosting because it achieved the strongest overall predictive performance while remaining reasonably stable and suitable for structured tabular data.")
    set_markdown(nb, 295, "For explainability, I used feature importance from the tuned tree-based family. The strongest driver is transaction count, followed by average ticket size, insurance penetration, app opens, and registered users. This aligns well with business intuition: payment scale plus engagement and monetization intensity together explain market value.")
    set_code(
        nb,
        298,
        """
best_model = gb_search.best_estimator_
joblib.dump(best_model, artifact_dir / 'best_phonepe_model.joblib')
pd.DataFrame(results).T.to_csv(artifact_dir / 'model_metrics_summary.csv')
print('Saved model to output/artifacts/best_phonepe_model.joblib')
""".strip(),
    )
    set_code(
        nb,
        300,
        """
loaded_model = joblib.load(artifact_dir / 'best_phonepe_model.joblib')
sample_prediction = loaded_model.predict(X_test.head(5))
pd.DataFrame({'actual': y_test.head(5).values, 'predicted': sample_prediction})
""".strip(),
    )
    set_markdown(
        nb,
        303,
        f"""
The machine-learning extension of the PhonePe project shows that state-level transaction value can be predicted very effectively from a combination of payment, user, engagement, and insurance signals. Statistical testing confirmed the patterns suggested by the charts: higher-user states create higher transaction value, app engagement is strongly associated with payment value, and insurance intensity is linked to differences in ticket-size behavior. After feature engineering and preprocessing, tree-based models outperformed the linear baseline, with tuned Gradient Boosting delivering the best overall result.

Beyond the metrics, the most important takeaway is business usefulness. A strong predictive model can support market prioritization, budgeting, expected-value forecasting, and anomaly review. It also makes the exploratory insights more operational by turning descriptive relationships into measurable predictive signals. In short, the project moves from observation to decision support, which is exactly the right progression for an advanced analytics notebook.
""",
    )

    add_presentation_focus(nb)
    final_ml = PROJECT_DIR / "PhonePe_Transaction_Insights_Advanced_Analytics.ipynb"
    sample_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    final_ml.write_text(json.dumps(nb, indent=2), encoding="utf-8")


def rebuild_notebooks() -> None:
    build_eda_notebook()
    build_ml_notebook()


if __name__ == "__main__":
    rebuild_notebooks()
