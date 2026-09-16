"""
Hybrid DuckDB Analytics Engine for Cashbook Financial Reporting.

Provides zero-copy attached analytical query execution over SQLite databases
using DuckDB's native SQLite scanner extension, with seamless automatic fallback
to SQLite if duckdb is not installed in the environment.
"""

import logging
from typing import Dict, List, Optional, Any
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)

# Check if duckdb package is installed
try:
    import duckdb
    HAS_DUCKDB = True
except ImportError:
    duckdb = None
    HAS_DUCKDB = False


class DuckDBAnalyticsEngine:
    """
    Hybrid reporting engine leveraging DuckDB for vectorized analytics
    attached to SQLite database files, with SQLite fallback.
    """

    def __init__(self, db_path: str, force_sqlite_fallback: bool = False):
        self.db_path = db_path
        self.use_duckdb = HAS_DUCKDB and not force_sqlite_fallback

    def is_duckdb_available(self) -> bool:
        """Returns True if DuckDB is installed and active."""
        return self.use_duckdb

    def _get_duckdb_connection(self):
        """Initialize in-memory DuckDB connection attached to SQLite db."""
        con = duckdb.connect(database=":memory:")
        try:
            con.execute("INSTALL sqlite; LOAD sqlite;")
        except Exception as e:
            logger.debug(f"DuckDB sqlite extension load note: {e}")
        con.execute(f"ATTACH '{self.db_path}' AS sqlite_db (TYPE SQLITE);")
        return con

    def get_monthly_category_summary(
        self, date_from: str, date_to: str, account_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Calculates monthly category gross, net, and GST totals across a period.
        """
        if self.use_duckdb:
            con = None
            try:
                con = self._get_duckdb_connection()
                where_clause = "WHERE v.date >= ? AND v.date <= ?"
                params = [date_from, date_to]

                if account_id is not None:
                    where_clause += " AND v.account_id = ?"
                    params.append(account_id)

                query = f"""
                    SELECT
                        COALESCE(v.category_name, 'Uncategorized') as category_name,
                        v.type,
                        SUBSTR(v.date, 1, 7) as month,
                        COUNT(*) as transaction_count,
                        ROUND(SUM(v.gross_amount), 2) as total_gross,
                        ROUND(SUM(v.gst_amount), 2) as total_gst,
                        ROUND(SUM(v.net_amount), 2) as total_net
                    FROM sqlite_db.v_transaction_gst v
                    {where_clause}
                    GROUP BY 1, 2, 3
                    ORDER BY month DESC, v.type, category_name
                """
                rel = con.execute(query, params)
                cols = [desc[0] for desc in rel.description]
                rows = rel.fetchall()
                return [dict(zip(cols, row)) for row in rows]
            except Exception as e:
                logger.warning(f"DuckDB query failed, falling back to SQLite: {e}")
            finally:
                if con is not None:
                    con.close()

        # Fallback: Native SQLite execution
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            from utils.db_utils import ensure_gst_view
            ensure_gst_view(conn, db_path=self.db_path)

            where_clause = "WHERE v.date >= ? AND v.date <= ?"
            params = [date_from, date_to]

            if account_id is not None:
                where_clause += " AND v.account_id = ?"
                params.append(account_id)

            query = f"""
                SELECT
                    COALESCE(v.category_name, 'Uncategorized') as category_name,
                    v.type,
                    SUBSTR(v.date, 1, 7) as month,
                    COUNT(*) as transaction_count,
                    ROUND(SUM(v.gross_amount), 2) as total_gross,
                    ROUND(SUM(v.gst_amount), 2) as total_gst,
                    ROUND(SUM(v.net_amount), 2) as total_net
                FROM v_transaction_gst v
                {where_clause}
                GROUP BY COALESCE(v.category_name, 'Uncategorized'), v.type, SUBSTR(v.date, 1, 7)
                ORDER BY month DESC, v.type, category_name
            """
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_period_totals(
        self, date_from: str, date_to: str, account_id: Optional[int] = None
    ) -> Dict[str, float]:
        """
        Calculates income, expense, and net totals for a date range.
        """
        if self.use_duckdb:
            con = None
            try:
                con = self._get_duckdb_connection()
                where_clause = "WHERE date >= ? AND date <= ?"
                params = [date_from, date_to]

                if account_id is not None:
                    where_clause += " AND account_id = ?"
                    params.append(account_id)

                query = f"""
                    SELECT
                        ROUND(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 2) as total_income,
                        ROUND(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 2) as total_expense
                    FROM sqlite_db.transactions
                    {where_clause}
                """
                res = con.execute(query, params).fetchone()
                inc = res[0] or 0.0
                exp = res[1] or 0.0
                return {
                    'total_income': inc,
                    'total_expense': exp,
                    'net_movement': round(inc - exp, 2)
                }
            except Exception as e:
                logger.warning(f"DuckDB query failed, falling back to SQLite: {e}")
            finally:
                if con is not None:
                    con.close()

        # Fallback: Native SQLite
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            where_clause = "WHERE date >= ? AND date <= ?"
            params = [date_from, date_to]

            if account_id is not None:
                where_clause += " AND account_id = ?"
                params.append(account_id)

            query = f"""
                SELECT
                    ROUND(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 2) as total_income,
                    ROUND(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 2) as total_expense
                FROM transactions
                {where_clause}
            """
            cursor.execute(query, params)
            row = cursor.fetchone()
            inc = row['total_income'] or 0.0 if row else 0.0
            exp = row['total_expense'] or 0.0 if row else 0.0
            return {
                'total_income': inc,
                'total_expense': exp,
                'net_movement': round(inc - exp, 2)
            }
