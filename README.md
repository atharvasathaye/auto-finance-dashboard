# Auto Finance Securitization Pipeline

Loan-level data from Ford Credit auto loan securitizations (SEC EDGAR ABS-EE filings), loaded into SQLite, mapped to a normalized schema, checked for data quality and reconciled month over month, with a Power BI build guide for the reporting layer.

<!-- Visuals to add:
     1. docs/images/powerbi_overview.png    - delinquency and pool balance page in Power BI
     2. docs/images/reconciliation_xlsx.png - Month_Over_Month_Reconciliation.xlsx with the unexplained_change column
-->

## Business problem

Securitization tapes are large, issuer-specific and change format over time. Before anyone reports delinquency or losses on a pool, the pool balance has to roll forward cleanly from one month to the next. This project builds that check.

## What it does and what it found

- Pulls the newest ABS-EE asset data (EX-102 XML) for a Ford Credit trust from the SEC submissions API and streams it into a raw table (25 Reg AB II fields).
- Maps the raw fields to a normalized loan table with credit tiers (`src/sql/etl/map_ford_credit.sql`).
- Rolls each period's pool balance forward: prior balance, minus loans that paid off or charged off, minus scheduled and partial paydowns. Any remainder is `unexplained_change`, which should be zero after the first period.
- Flags missing critical fields on active loans.
- Writes the results to `src/reconciliation/Month_Over_Month_Reconciliation.xlsx`.

If EDGAR can't be reached, the pipeline generates 20,000 mock loans over 6 monthly periods under the filing ID `MOCK_FILING_2023-A` so the steps still run. Check that filing ID before reading any figure as real issuer data.

## Architecture and stack

| Step | File | Tools |
|---|---|---|
| Ingest ABS-EE XML | `src/ingestion/edgar_pull.py` | Python, requests, SQLite |
| Raw and normalized schemas | `src/sql/ddl/` | SQL |
| Mapping | `src/sql/etl/map_ford_credit.sql` | SQL |
| Data quality and roll-forward checks | `src/sql/validation/reconciliation_checks.sql` | SQL |
| Excel report | `src/reconciliation/generate_report.py` | pandas, openpyxl |
| Orchestration and CI | `run_pipeline.py`, `.github/workflows/pipeline.yml` | Python, GitHub Actions |
| Dashboard | `dashboards/PowerBI_Setup_Guide.md` | Power BI |

## Run it locally

Requires Python 3.9+.

```bash
git clone https://github.com/atharvasathaye/auto-finance-dashboard.git
cd auto-finance-dashboard
pip install -r requirements.txt
python run_pipeline.py      # builds data/auto_finance.db and the Excel report
pip install pytest && pytest
```

Then follow `dashboards/PowerBI_Setup_Guide.md` to connect Power BI Desktop to `data/auto_finance.db`.

## Next steps

- Add a second captive issuer (for example GM Financial) to test the mapping against a different tape layout.
- Add delinquency roll rates and loss severity to the normalized layer.

## Data

All inputs are public SEC EDGAR filings. No employer or client data is used.

## Author

Atharva Sathaye
