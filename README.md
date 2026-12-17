# Captive Auto Finance Portfolio Performance Dashboard

## Overview
This project is an end-to-end data pipeline and analytics dashboard designed to track loan-level auto and equipment finance securitizations (Reg AB II) using publicly available SEC EDGAR ABS-EE filings. 

It simulates a complex legacy-to-target system migration and implements a rigorous data governance framework for a multi-billion dollar auto loan portfolio.

## Data
All inputs are public SEC EDGAR ABS-EE filings; no employer or client data is used. If EDGAR can't be reached, `src/ingestion/edgar_pull.py` loads 50,000 mock loan records under the filing ID `MOCK_FILING_2023-A` so the pipeline still runs end to end. Check that filing ID before reading any figure as real issuer data.

## Architecture
- **Data Ingestion (Python):** Scripts to query the SEC EDGAR API, parse multi-gigabyte XML datasets, and load raw loan-level data into a SQL database.
- **Data Mapping & Normalization (SQL):** Complex ETL processes to manage schema drift across 4 distinct captive issuers (e.g., Ford Credit, GM Financial), mapping 70+ Reg AB II mandated fields to a unified target schema.
- **Data Governance Layer (SQL/Excel):** Automated validation checks, field completeness monitoring, and month-over-month pool balance reconciliation to ensure data integrity.
- **Analytics (Power BI):** Interactive dashboards modeling originations, delinquency roll rates, loss severity, and lease residual performance.

## Repository Structure
- `src/ingestion/`: Python scripts for downloading and parsing SEC EDGAR ABS-EE XML files.
- `src/sql/ddl/`: SQL definitions for raw and normalized target schemas.
- `src/sql/etl/`: SQL scripts for transforming and mapping raw issuer data.
- `src/sql/validation/`: SQL queries for data quality checks and governance reporting.
- `dashboards/`: Power BI setup guide for building the dashboard on the normalized tables.
- `reconciliation/`: Excel templates for monthly pool balance reconciliations.

## Getting Started

### Prerequisites
- Python 3.9+
- SQLite3
- Power BI Desktop (for dashboard visualization)
- Python packages: `pandas`, `openpyxl`, `requests`

### Running the Pipeline
To run the entire pipeline end-to-end (Data Ingestion -> ETL -> Validation -> Excel Reconciliation):

```bash
pip install -r requirements.txt
python run_pipeline.py
```

This master script will:
1. Initialize the SQLite database schemas (`raw` and `normalized`).
2. Query the SEC EDGAR API for ABS-EE XML filings (or generate realistic fallback data if unavailable).
3. Execute the SQL ETL scripts to normalize the data and map credit tiers.
4. Run Data Governance checks and generate the `Month_Over_Month_Reconciliation.xlsx` report via Pandas.

### Power BI
Check the `dashboards/` directory for the `PowerBI_Setup_Guide.md` on how to connect Power BI to the resulting `data/auto_finance.db` and build the visualizations.

