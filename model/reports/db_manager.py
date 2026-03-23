"""
Database Connection Manager for Reports
Provides efficient connection management with context manager pattern
"""
import sqlite3
from contextlib import contextmanager
from typing import Optional, Generator
import threading

from utils.db_utils import get_db_connection, ensure_gst_view


class ReportDatabaseManager:
    """
    Thread-safe database connection manager for report generation.
    Uses context manager pattern for proper resource management.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, db_path: str = None):
        """Singleton pattern for connection management"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path: str = None):
        if self._initialized and self._db_path == db_path:
            return

        # Reset state when db_path changes (company switch)
        self._db_path = db_path
        self._local = threading.local()
        self._view_created = False
        self._initialized = True

    def set_db_path(self, db_path: str):
        """Update database path"""
        self._db_path = db_path
        self._view_created = False

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """
        Context manager for database connections.
        Ensures proper cleanup and consistent settings.

        Usage:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(...)
        """
        with get_db_connection(self._db_path, timeout=30, row_factory=True) as (conn, cursor):
            try:
                # Set pragmas for performance and reliability
                cursor.execute("PRAGMA journal_mode = WAL")  # Better concurrency
                cursor.execute("PRAGMA cache_size = -2000")  # 2MB cache

                # Ensure GST view exists (only once per session)
                if not self._view_created:
                    self._ensure_gst_view(cursor)
                    conn.commit()
                    self._view_created = True

                yield conn

            except sqlite3.Error:
                conn.rollback()
                raise

    @contextmanager
    def get_cursor(self) -> Generator[sqlite3.Cursor, None, None]:
        """
        Context manager for getting a cursor directly.

        Usage:
            with db_manager.get_cursor() as cursor:
                cursor.execute(...)
                results = cursor.fetchall()
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            yield cursor

    def _ensure_gst_view(self, cursor: sqlite3.Cursor):
        """Create v_transaction_gst view if it doesn't exist"""
        ensure_gst_view(cursor.connection, db_path=self._db_path)

    def execute_query(self, query: str, params: tuple = None,
                      fetch_all: bool = True) -> list:
        """
        Execute a query and return results.

        Args:
            query: SQL query string
            params: Query parameters
            fetch_all: If True, fetch all results; else return cursor

        Returns:
            List of dict results
        """
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            if fetch_all:
                return [dict(row) for row in cursor.fetchall()]
            return cursor

    def execute_chunked(self, query: str, params: tuple = None,
                        chunk_size: int = 1000) -> Generator[list, None, None]:
        """
        Execute query and yield results in chunks for memory efficiency.

        Args:
            query: SQL query string
            params: Query parameters
            chunk_size: Number of rows per chunk

        Yields:
            List of dict results (chunk_size at a time)
        """
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            while True:
                rows = cursor.fetchmany(chunk_size)
                if not rows:
                    break
                yield [dict(row) for row in rows]

    def get_transaction_count(self, date_from: str, date_to: str,
                              account_id: int = None) -> int:
        """Get count of transactions for pagination"""
        query = """
            SELECT COUNT(*) as count FROM transactions
            WHERE date >= ? AND date <= ?
        """
        params = [date_from, date_to]

        if account_id:
            query += " AND account_id = ?"
            params.append(account_id)

        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchone()['count']

    def get_data_hash(self, date_from: str, date_to: str,
                      account_id: int = None) -> str:
        """
        Generate a hash of the data for cache invalidation.
        Based on transaction count and sum for the period.
        """
        import hashlib

        query = """
            SELECT COUNT(*) as cnt, COALESCE(SUM(amount), 0) as total
            FROM transactions
            WHERE date >= ? AND date <= ?
        """
        params = [date_from, date_to]

        if account_id:
            query += " AND account_id = ?"
            params.append(account_id)

        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
            data_str = f"{row['cnt']}:{row['total']}"
            return hashlib.md5(data_str.encode()).hexdigest()


# Global instance getter
_db_manager: Optional[ReportDatabaseManager] = None


def get_db_manager(db_path: str = None) -> ReportDatabaseManager:
    """Get or create the global database manager instance"""
    global _db_manager

    if _db_manager is None or (db_path and db_path != _db_manager._db_path):
        _db_manager = ReportDatabaseManager(db_path)

    return _db_manager
