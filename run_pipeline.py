import subprocess
import sys
import logging
from pathlib import Path
import sqlite3

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def run_script(script_path, cwd):
    """Helper to run a python script and stream output."""
    logging.info(f"--- Running {script_path} ---")
    try:
        subprocess.run([sys.executable, script_path], cwd=cwd, check=True)
    except subprocess.CalledProcessError as e:
        logging.error(f"Script {script_path} failed with error code {e.returncode}")
        raise

def run_sql_script(db_path, sql_path):
    """Helper to execute a SQL script file against the SQLite DB."""
    logging.info(f"--- Executing SQL script {sql_path} ---")
    conn = sqlite3.connect(db_path)
    try:
        with open(sql_path, 'r') as f:
            conn.executescript(f.read())
        conn.commit()
    except Exception as e:
        logging.error(f"SQL execution failed: {e}")
        raise
    finally:
        conn.close()

def main():
    base_dir = Path(__file__).parent.resolve()
    db_path = base_dir / 'data' / 'auto_finance.db'
    
    logging.info("=========================================")
    logging.info("Starting Auto Finance Portfolio Pipeline")
    logging.info("=========================================\n")
    
    # 1. Ingestion (Creates DB, DDL schemas, and loads Raw Data)
    run_script('edgar_pull.py', cwd=base_dir / 'src' / 'ingestion')
    
    # 2. ETL (Maps Raw Data to Normalized Target Schema)
    run_sql_script(db_path, base_dir / 'src' / 'sql' / 'etl' / 'map_ford_credit.sql')
    
    # 3. Validation (Creates views and runs governance checks)
    run_sql_script(db_path, base_dir / 'src' / 'sql' / 'validation' / 'reconciliation_checks.sql')
    
    # 4. Reconciliation Reporting (Generates Excel)
    run_script('generate_report.py', cwd=base_dir / 'src' / 'reconciliation')
    
    logging.info("\n=========================================")
    logging.info("Pipeline Complete!")
    logging.info(f"Database ready for Power BI at: {db_path}")
    logging.info(f"Excel report generated in: {base_dir / 'src' / 'reconciliation'}")
    logging.info("=========================================")

if __name__ == '__main__':
    main()
