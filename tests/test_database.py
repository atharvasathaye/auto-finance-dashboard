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


def test_rerun_does_not_duplicate(db_conn):
    raw = db_conn.execute("SELECT COUNT(*) FROM raw_abs_ee_ford").fetchone()[0]
    norm = db_conn.execute("SELECT COUNT(*) FROM normalized_portfolio").fetchone()[0]
    dupes = db_conn.execute(
        "SELECT COUNT(*) FROM (SELECT asset_number, reporting_period_date FROM normalized_portfolio "
        "GROUP BY 1, 2 HAVING COUNT(*) > 1)").fetchone()[0]
    assert raw == norm and dupes == 0


def test_pool_balance_rolls_forward(db_conn):
    rows = db_conn.execute(
        "SELECT reporting_period_date, unexplained_change FROM vw_reconciliation_mom "
        "WHERE prior_pool_balance IS NOT NULL").fetchall()
    assert rows, "need at least two reporting periods"
    assert all(abs(diff) < 0.05 for _, diff in rows), rows


def test_every_period_has_a_date(db_conn):
    missing = db_conn.execute(
        "SELECT COUNT(*) FROM normalized_portfolio WHERE reporting_period_date IS NULL").fetchone()[0]
    assert missing == 0
