"""
Test suite for DuckDB Analytics Engine and SQLite fallback parity.
"""

import pytest
from analytics.duckdb_reporting import DuckDBAnalyticsEngine
from utils.db_utils import get_db_connection, ensure_gst_view


@pytest.fixture
def setup_reporting_db(company_db):
    """Seed test company database with income and expense transactions."""
    with get_db_connection(company_db, row_factory=True) as (conn, cursor):
        cursor.execute(
            "INSERT OR REPLACE INTO accounts (id, name, type, currency, opening_balance, current_balance, created_date) "
            "VALUES (1, 'Checking', 'bank', 'NZD', 0, 0, '2025-01-01')"
        )
        cursor.execute(
            "INSERT OR REPLACE INTO categories (id, name, type, gst_percentage) "
            "VALUES (1, 'Sales', 'income', 15.0)"
        )
        cursor.execute(
            "INSERT OR REPLACE INTO categories (id, name, type, gst_percentage) "
            "VALUES (2, 'Office Expense', 'expense', 15.0)"
        )

        cursor.execute(
            "INSERT INTO transactions (account_id, category_id, amount, date, description, type) "
            "VALUES (1, 1, 1150.00, '2025-09-10', 'Sales Income', 'income')"
        )
        cursor.execute(
            "INSERT INTO transactions (account_id, category_id, amount, date, description, type) "
            "VALUES (1, 2, 230.00, '2025-09-15', 'Stationery', 'expense')"
        )

        ensure_gst_view(conn, db_path=company_db)
        conn.commit()

    return company_db


class TestDuckDBReportingEngine:
    """Tests for DuckDB reporting engine and fallback handling."""

    def test_sqlite_fallback_totals(self, setup_reporting_db):
        """Test period totals via SQLite fallback engine."""
        engine = DuckDBAnalyticsEngine(setup_reporting_db, force_sqlite_fallback=True)
        assert engine.is_duckdb_available() is False

        totals = engine.get_period_totals("2025-09-01", "2025-09-30")
        assert totals['total_income'] == 1150.00
        assert totals['total_expense'] == 230.00
        assert totals['net_movement'] == 920.00

    def test_sqlite_fallback_monthly_summary(self, setup_reporting_db):
        """Test monthly category summary via SQLite fallback engine."""
        engine = DuckDBAnalyticsEngine(setup_reporting_db, force_sqlite_fallback=True)
        summary = engine.get_monthly_category_summary("2025-09-01", "2025-09-30")

        assert len(summary) == 2
        categories = {row['category_name']: row for row in summary}
        assert 'Sales' in categories
        assert 'Office Expense' in categories
        assert categories['Sales']['total_gross'] == 1150.00
        assert categories['Office Expense']['total_gross'] == 230.00

    def test_duckdb_engine_if_available(self, setup_reporting_db):
        """Test DuckDB attached engine if duckdb package is installed."""
        engine = DuckDBAnalyticsEngine(setup_reporting_db)
        totals = engine.get_period_totals("2025-09-01", "2025-09-30")

        assert totals['total_income'] == 1150.00
        assert totals['total_expense'] == 230.00
        assert totals['net_movement'] == 920.00
