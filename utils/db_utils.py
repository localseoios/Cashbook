"""
Shared database utilities.

Provides a context manager for safe SQLite connection handling.
"""
import sqlite3
from contextlib import contextmanager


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
