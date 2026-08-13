# Captive Auto Finance Portfolio Performance Dashboard

## Overview
This project is an end-to-end data pipeline and analytics dashboard designed to track loan-level auto and equipment finance securitizations (Reg AB II) using publicly available SEC EDGAR ABS-EE filings. 

It simulates a complex legacy-to-target system migration and implements a rigorous data governance framework for a multi-billion dollar auto loan portfolio.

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
- `dashboards/`: Power BI templates (`.pbix`).
- `reconciliation/`: Excel templates for monthly pool balance reconciliations.

## Getting Started
(Detailed setup instructions to come)
