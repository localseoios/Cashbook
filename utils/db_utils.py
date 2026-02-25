"""
Shared database utilities.

Provides a context manager for safe SQLite connection handling
and shared schema definitions.
"""
import sqlite3
from contextlib import contextmanager


# ---------------------------------------------------------------------------
# Shared GST view SQL — single source of truth for v_transaction_gst
# ---------------------------------------------------------------------------

_GST_VIEW_SPLIT_TABLES = """
CREATE TABLE IF NOT EXISTS split_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_transaction_id INTEGER,
    date TEXT NOT NULL,
    description TEXT NOT NULL,
    total_amount REAL NOT NULL,
    account_id INTEGER NOT NULL,
    type TEXT NOT NULL,
    created_date TEXT NOT NULL,
    created_by TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS split_transaction_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    split_transaction_id INTEGER NOT NULL,
    category_id INTEGER,
    account_id INTEGER,
    amount REAL NOT NULL,
    description TEXT,
    percentage REAL,
    line_order INTEGER DEFAULT 0
);
"""

GST_VIEW_SQL = """
CREATE VIEW IF NOT EXISTS v_transaction_gst AS
-- Regular (non-split) transactions
SELECT
    t.id as transaction_id,
    t.account_id,
    t.date,
    t.description,
    t.amount as gross_amount,
    t.type,
    t.category_id,
    c.name as category_name,
    COALESCE(c.gst_percentage, 0) as gst_percentage,
    CASE
        WHEN COALESCE(c.gst_percentage, 0) > 0
        THEN ROUND(t.amount * COALESCE(c.gst_percentage, 0)
             / (100 + COALESCE(c.gst_percentage, 0)), 2)
        ELSE 0
    END as gst_amount,
    CASE
        WHEN COALESCE(c.gst_percentage, 0) > 0
        THEN ROUND(t.amount * 100
             / (100 + COALESCE(c.gst_percentage, 0)), 2)
        ELSE t.amount
    END as net_amount
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
WHERE t.description NOT LIKE '%(SPLIT)%'

UNION ALL

-- Split transaction lines (per-line GST calculation)
SELECT
    st.parent_transaction_id as transaction_id,
    st.account_id,
    st.date,
    stl.description as description,
    stl.amount as gross_amount,
    st.type,
    stl.category_id,
    c.name as category_name,
    COALESCE(c.gst_percentage, 0) as gst_percentage,
    CASE
        WHEN COALESCE(c.gst_percentage, 0) > 0
        THEN ROUND(stl.amount * COALESCE(c.gst_percentage, 0)
             / (100 + COALESCE(c.gst_percentage, 0)), 2)
        ELSE 0
    END as gst_amount,
    CASE
        WHEN COALESCE(c.gst_percentage, 0) > 0
        THEN ROUND(stl.amount * 100
             / (100 + COALESCE(c.gst_percentage, 0)), 2)
        ELSE stl.amount
    END as net_amount
FROM split_transaction_lines stl
JOIN split_transactions st ON stl.split_transaction_id = st.id
LEFT JOIN categories c ON stl.category_id = c.id
"""


def ensure_gst_view(conn):
    """Create (or recreate) the v_transaction_gst view with split support.

    Safe to call multiple times — uses DROP VIEW IF EXISTS + CREATE VIEW IF NOT EXISTS.
    Also ensures the split_transactions tables exist for older databases.
    """
    cursor = conn.cursor()
    for stmt in _GST_VIEW_SPLIT_TABLES.strip().split(';'):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)
    cursor.execute("DROP VIEW IF EXISTS v_transaction_gst")
    cursor.execute(GST_VIEW_SQL)


@contextmanager
def get_db_connection(db_path, timeout=30, row_factory=False):
    """Open a SQLite connection and yield ``(conn, cursor)``.

    The connection is always closed on exit, even if an exception occurs.
    Changes are **not** auto-committed — call ``conn.commit()`` explicitly.

    Parameters
    ----------
    db_path : str
        Path to the SQLite database file.
    timeout : int
        Connection timeout in seconds (default 30).
    row_factory : bool
        If True, set ``conn.row_factory = sqlite3.Row`` so rows
        behave like dicts.

    Usage::

        with get_db_connection("path/to.db") as (conn, cursor):
            cursor.execute("SELECT ...")
            conn.commit()

        # With row_factory for dict-like rows:
        with get_db_connection("path/to.db", row_factory=True) as (conn, cursor):
            cursor.execute("SELECT ...")
            row = cursor.fetchone()
            print(row["column_name"])
    """
    conn = sqlite3.connect(db_path, timeout=timeout)
    if row_factory:
        conn.row_factory = sqlite3.Row
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout = 10000")
        cursor.execute("PRAGMA foreign_keys = ON")
        yield conn, cursor
    finally:
        conn.close()
