# PhonePe Transaction Insights

This repository contains a complete PhonePe Pulse analytics project built from the public `PhonePe/pulse` dataset. The work covers data extraction, structured analytical outputs, exploratory analysis, advanced analytics, SQL business questions, and an interactive Streamlit dashboard.

## Final deliverables

- `PhonePe_Transaction_Insights_EDA.ipynb`
  Completed EDA submission notebook with full storytelling, chart interpretation, and business recommendations.
- `PhonePe_Transaction_Insights_Advanced_Analytics.ipynb`
  Final advanced analytics / ML submission notebook with hypothesis testing, feature engineering, preprocessing, regression models, tuning, and model saving.
- `app.py`
  Streamlit dashboard for year, quarter, and state-level exploration.
- `sql/business_case_queries.sql`
  Reusable SQL analysis queries for the business case.
- `output/phonepe_pulse.db`
  SQLite database containing the flattened PhonePe Pulse tables.
- `output/processed/*.csv`
  Cleaned analytical tables exported as CSV.
- `output/reports/PhonePe_Insights_Report.pdf`
  Final insight report.
- `output/artifacts/best_phonepe_model.joblib`
  Saved best-performing model from the advanced analytics notebook.
- `output/artifacts/model_metrics_summary.csv`
  Model comparison summary generated from the notebook workflow.

## Project structure

```text
Phone_pe/
|- PhonePe_Transaction_Insights_EDA.ipynb
|- PhonePe_Transaction_Insights_Advanced_Analytics.ipynb
|- app.py
|- run_pipeline.py
|- requirements.txt
|- sql/
|- src/
`- output/
```

## Dataset coverage

The processed outputs in this repository are based on PhonePe Pulse data available through **Q4 2024**.

## Setup

The raw PhonePe Pulse repository is intentionally not stored here to keep the GitHub repo lightweight.

Install dependencies:

```bash
python3 -m pip install --user -r requirements.txt
```

If you want to rebuild the processed outputs from raw source data, clone the dataset into this project folder:

```bash
git clone https://github.com/PhonePe/pulse.git "/Users/sanjay/Documents/New project/Phone_pe/pulse"
```

## Run locally

Refresh notebooks from existing processed outputs:

```bash
python3 run_pipeline.py
```

Run the dashboard:

```bash
python3 -m streamlit run app.py
```

If the raw `pulse` folder is present, `run_pipeline.py` will rebuild the structured outputs first. If not, it will reuse the already generated processed files and refresh the notebooks.
