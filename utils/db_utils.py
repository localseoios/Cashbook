"""
Shared database utilities.

Provides a context manager for safe SQLite connection handling
and shared schema definitions.
"""
import sqlite3
from contextlib import contextmanager

# Track db_paths that have already had WAL mode set (persists for process lifetime)
_wal_initialized_paths = set()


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
    type TEXT NOT NULL DEFAULT 'expense',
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
LEFT JOIN split_transactions sp ON t.id = sp.parent_transaction_id
WHERE sp.id IS NULL

UNION ALL

-- Split transaction lines (per-line GST calculation)
SELECT
    st.parent_transaction_id as transaction_id,
    st.account_id,
    st.date,
    stl.description as description,
    stl.amount as gross_amount,
    COALESCE(stl.type, st.type) as type,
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


def add_column_if_not_exists(cursor, table, column, definition):
    """Add a column to a table if it doesn't already exist.

    Parameters
    ----------
    cursor : sqlite3.Cursor
        An open database cursor.
    table : str
        Table name.
    column : str
        Column name to add.
    definition : str
        Column type and defaults, e.g. ``"TEXT DEFAULT 'posted'"``.
    """
    import logging
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    if column not in columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        logging.getLogger(__name__).debug(f"Added column {column} to {table}")


def recalculate_account_balance(cursor, account_id):
    """Recalculate an account's current_balance from opening_balance + transactions.

    Parameters
    ----------
    cursor : sqlite3.Cursor
        An open database cursor (caller is responsible for commit).
    account_id : int
        The account ID to recalculate.

    Returns
    -------
    float
        The newly calculated balance.
    """
    cursor.execute("SELECT opening_balance FROM accounts WHERE id = ?", (account_id,))
    row = cursor.fetchone()
    opening_balance = row[0] if row else 0

    cursor.execute("""
        SELECT SUM(CASE WHEN type = 'expense' THEN -amount
                        WHEN type = 'income' THEN amount
                        ELSE 0 END)
        FROM transactions
        WHERE account_id = ? AND type != 'initial'
    """, (account_id,))
    transaction_sum = cursor.fetchone()[0] or 0
    new_balance = opening_balance + transaction_sum

    cursor.execute("UPDATE accounts SET current_balance = ? WHERE id = ?", (new_balance, account_id))
    return new_balance


_gst_view_ensured_paths: set = set()


def ensure_gst_view(conn, db_path: str = None):
    """Create the v_transaction_gst view with split support (idempotent).

    Safe to call multiple times — uses CREATE VIEW IF NOT EXISTS.
    Skips entirely if already ensured for this db_path in this process.
    Also ensures the split_transactions tables exist for older databases.
    """
    # Skip if already ensured for this database
    if db_path and db_path in _gst_view_ensured_paths:
        return
    cursor = conn.cursor()
    for stmt in _GST_VIEW_SPLIT_TABLES.strip().split(';'):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)
    # Ensure type column exists on older databases
    add_column_if_not_exists(cursor, 'split_transaction_lines', 'type',
                             "TEXT NOT NULL DEFAULT 'expense'")
    cursor.execute(GST_VIEW_SQL)
    if db_path:
        _gst_view_ensured_paths.add(db_path)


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
        if db_path not in _wal_initialized_paths:
            try:
                cursor.execute("PRAGMA journal_mode = WAL")
                _wal_initialized_paths.add(db_path)
            except sqlite3.OperationalError:
                pass
        cursor.execute("PRAGMA busy_timeout = 10000")
        cursor.execute("PRAGMA foreign_keys = ON")
        yield conn, cursor
    finally:
        conn.close()


def with_db_retry(max_retries=3, backoff_sec=0.2):
    """Decorator to retry SQLite operational errors (database locked/busy)."""
    import time
    from functools import wraps

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while True:
                try:
                    return func(*args, **kwargs)
                except sqlite3.OperationalError as e:
                    if ("locked" in str(e).lower() or "busy" in str(e).lower()) and retries < max_retries:
                        retries += 1
                        time.sleep(backoff_sec * retries)
                    else:
                        raise
        return wrapper
    return decorator
