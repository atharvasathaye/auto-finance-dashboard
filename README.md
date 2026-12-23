# Auto Finance Securitization Pipeline

Loan-level data from Ford Credit auto loan securitizations (SEC EDGAR ABS-EE filings), loaded into SQLite, mapped to a normalized schema, checked for data quality and reconciled month over month into an Excel report.

Securitization tapes are large, issuer-specific and change format over time. Before anyone reports delinquency or losses on a pool, the pool balance has to roll forward cleanly from one month to the next. This project builds that check.

## What it does

- Pulls the newest ABS-EE asset data (EX-102 XML) for a Ford Credit trust from the SEC submissions API and streams it into a raw table (25 Reg AB II fields).
- Maps the raw fields to a normalized loan table with credit tiers (`src/sql/etl/map_ford_credit.sql`).
- Rolls each period's pool balance forward: prior balance, minus loans that paid off or charged off, minus scheduled and partial paydowns. Any remainder is `unexplained_change`, which should be zero after the first period.
- Flags missing critical fields on active loans.
- Writes the results to `src/reconciliation/Month_Over_Month_Reconciliation.xlsx`.

If EDGAR can't be reached, the pipeline generates 20,000 mock loans over 6 monthly periods under the filing ID `MOCK_FILING_2023-A` so the steps still run. Check that filing ID before reading any figure as real issuer data.

## Pipeline

```mermaid
flowchart LR
    sec[("SEC EDGAR<br/>ABS-EE EX-102 XML")] --> pull["edgar_pull.py"]
    pull -->|"no EDGAR access"| mock["20,000 mock loans<br/>MOCK_FILING_2023-A"]
    pull --> raw["raw_abs_ee_ford<br/>25 Reg AB II fields"]
    mock --> raw
    raw --> map["map_ford_credit.sql"] --> norm["normalized_portfolio"]
    norm --> chk["reconciliation_checks.sql<br/>vw_reconciliation_mom"]
    chk --> xl["generate_report.py<br/>Month_Over_Month_Reconciliation.xlsx"]
```

`run_pipeline.py` runs each step in order and stops on the first failure. CI runs it on demo data, twice in a row to check that a rerun stays clean, and once against EDGAR.


| Step | File | Tools |
|---|---|---|
| Ingest ABS-EE XML | `src/ingestion/edgar_pull.py` | Python, requests, SQLite |
| Raw and normalized schemas | `src/sql/ddl/` | SQL |
| Mapping | `src/sql/etl/map_ford_credit.sql` | SQL |
| Data quality and roll-forward checks | `src/sql/validation/reconciliation_checks.sql` | SQL |
| Excel report | `src/reconciliation/generate_report.py` | pandas, openpyxl |
| Orchestration and CI | `run_pipeline.py`, `.github/workflows/pipeline.yml` | Python, GitHub Actions |
| Reporting views (no .pbix in the repo) | `docs/power-bi.md` | Power BI |

## Running it

Requires Python 3.9+.

```bash
git clone https://github.com/atharvasathaye/auto-finance-dashboard.git
cd auto-finance-dashboard
pip install -r requirements.txt
python run_pipeline.py      # builds data/auto_finance.db and the Excel report
pip install pytest && pytest
```

[docs/power-bi.md](docs/power-bi.md) covers loading `data/auto_finance.db` into Power BI and the views it supports.

## Next steps

- Add a second captive issuer. `raw_abs_ee_gm` is already defined in `src/sql/ddl/raw_schema.sql` but nothing loads it yet.
- Add delinquency roll rates and loss severity to the normalized layer.

## Data

All inputs are public SEC EDGAR filings. No employer or client data is used.

## Author

Atharva Sathaye
