import os
import sqlite3
import pytest

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "auto_finance.db")

@pytest.fixture
def db_conn():
    if not os.path.exists(DB_PATH):
        pytest.skip(f"Database file not found at {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    yield conn
    conn.close()

def test_database_exists():
    assert os.path.exists(DB_PATH), "auto_finance.db should exist in data directory"

def test_normalized_portfolio_table(db_conn):
    cursor = db_conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM normalized_portfolio")
    count = cursor.fetchone()[0]
    assert count > 0, "normalized_portfolio should contain populated records"

def test_raw_table_exists(db_conn):
    cursor = db_conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM raw_abs_ee_ford")
    count = cursor.fetchone()[0]
    assert count > 0, "raw_abs_ee_ford should contain populated raw records"

def test_vw_reconciliation_mom_view(db_conn):
    cursor = db_conn.cursor()
    cursor.execute("SELECT * FROM vw_reconciliation_mom")
    row = cursor.fetchone()
    assert row is not None, "vw_reconciliation_mom should return reconciliation metrics"
