# Reporting in Power BI

The repo has no `.pbix` file. These are the views the normalized table supports, and how to load it.

## Loading the data

`python run_pipeline.py` writes `data/auto_finance.db` (SQLite). Power BI has no built-in SQLite connector, so either install the SQLite ODBC driver and use **Get Data > ODBC**, or use a Python script source:

```python
import sqlite3
import pandas as pd

conn = sqlite3.connect(r"C:\path\to\auto-finance-dashboard\data\auto_finance.db")
portfolio = pd.read_sql("SELECT * FROM normalized_portfolio", conn)
```

`normalized_portfolio` is one wide table, one row per loan per reporting period. A date table on `reporting_period_date` and `origination_date` is the only extra table worth adding at this size.

## Views

| View | Visual | Fields |
|---|---|---|
| Originations by credit tier | stacked column | `origination_date` by month, `credit_tier`, sum of `original_loan_amount` |
| Delinquency over time | line | `reporting_period_date`, count of loans by `delinquency_bucket` (30-59, 60-89, 90+) |
| How loans leave the pool | 100% stacked bar | `zero_balance_code` (prepaid or charged off), count of `asset_number` |
| Pool balance by month | waterfall | `reporting_period_date`, sum of `current_balance` |

The pool balance view should match the roll-forward in `Month_Over_Month_Reconciliation.xlsx`. If it does not, the difference is the `unexplained_change` column in that report.
