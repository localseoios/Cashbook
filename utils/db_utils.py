"""
Shared database utilities.

Provides a context manager for safe SQLite connection handling.
"""
import sqlite3
from contextlib import contextmanager


@contextmanager
def get_db_connection(db_path, timeout=30):
    """Open a SQLite connection and yield ``(conn, cursor)``.

    The connection is always closed on exit, even if an exception occurs.
    Changes are **not** auto-committed — call ``conn.commit()`` explicitly.

    Usage::

        with get_db_connection("path/to.db") as (conn, cursor):
            cursor.execute("SELECT ...")
            conn.commit()
    """
    conn = sqlite3.connect(db_path, timeout=timeout)
    try:
        yield conn, conn.cursor()
    finally:
        conn.close()
