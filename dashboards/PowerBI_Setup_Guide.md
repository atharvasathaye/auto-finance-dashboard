# Power BI Dashboard Setup Guide

This guide explains how to connect Power BI to the underlying data architecture of the Captive Auto Finance Portfolio Performance Dashboard to build the visualizations.

## 1. Connecting to the Database

1. Open Power BI Desktop.
2. Click **Get Data** > **More...**
3. Search for **ODBC** or **SQLite**. (If you don't have a direct SQLite connector, you may need to install the SQLite ODBC Driver, or use Python integration to load the data).
   - *Pro Tip: A quick way to load this locally is to use the Python script data source in Power BI:*
     ```python
     import sqlite3
     import pandas as pd
     conn = sqlite3.connect(r'C:\path\to\your\repo\data\auto_finance.db')
     portfolio_data = pd.read_sql('SELECT * FROM normalized_portfolio', conn)
     ```
4. Load the `normalized_portfolio` table.

## 2. Recommended Data Model Relationships
Since we denormalized into a single large target table (`normalized_portfolio`) for simplicity, you won't need complex DAX relationships initially. However, in a production environment, you should create:
- A **Date Table** (linked to `reporting_period_date` and `origination_date`).
- A **Credit Tier Dimension Table** (linked to `credit_tier`).
- An **Issuer Dimension Table** (linked to `issuer_name`).

## 3. Essential Visualizations to Build

Based on the data we mapped from the SEC EDGAR ABS-EE files, you can build the following critical portfolio views:

### A. Originations by Credit Tier
- **Visual:** Stacked Column Chart
- **Axis:** `origination_date` (grouped by Month/Year)
- **Legend:** `credit_tier`
- **Values:** Sum of `original_loan_amount`
- *Purpose:* Shows the shifting risk appetite of the captive lender over time.

### B. Delinquency Roll Rates (30/60/90+)
- **Visual:** Line Chart
- **Axis:** `reporting_period_date`
- **Values:** Count of loans where `delinquency_bucket` is '30-59', '60-89', '90+'.
- *Purpose:* Tracks the health of the portfolio. Spikes in the 30-day bucket usually roll into the 60-day bucket the following month.

### C. Prepayment vs. Charge-off Behaviors
- **Visual:** Donut Chart or 100% Stacked Bar
- **Legend:** `zero_balance_code` ('Prepaid' vs 'Charged-off')
- **Values:** Count of `asset_number`
- *Purpose:* Analyzes the termination velocity of the pool. High prepayments mean capital returns faster (affecting yield), while high charge-offs indicate credit risk materializing.

### D. Portfolio Balance Month-over-Month
- **Visual:** Waterfall Chart
- **Category:** `reporting_period_date`
- **Y-Axis:** Sum of `current_balance`
- *Purpose:* Reconciles the total amortizing pool balance, providing a high-level view for Data Governance that matches the Excel reconciliation output.
