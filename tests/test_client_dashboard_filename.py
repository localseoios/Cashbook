"""Regression test for client dashboard filename resolution (issue #424).

update_last_accessed/show_quick_stats recomputed the company's db
filename as name.lower().replace(' ', '_') + '.db' instead of using the
registry's stored db_filename - the same root-cause class as the
critical company-delete issue (#401). For any company name with
characters the creation-time sanitizer stripped/altered, this guess
won't match the real file and both features silently no-op / show
"not found".
"""

import pytest

from model.company_registry import CompanyRegistry
from view.client_frame import ClientFrame


def _make_frame(users_db):
    frame = ClientFrame.__new__(ClientFrame)
    frame.users_db = users_db
    return frame


@pytest.mark.unit
class TestClientDashboardFilenameResolution:
    def test_resolves_real_filename_not_a_guess(self, users_db, tmp_path):
        registry = CompanyRegistry(users_db)
        real_db_path = str(tmp_path / "bobs_cafe_grill.db")
        registry.register_company("Bob's Cafe & Grill", real_db_path)

        frame = _make_frame(users_db)
        resolved = frame._resolve_company_db_file("Bob's Cafe & Grill")

        assert resolved == real_db_path
        # The broken guess would never have matched this real filename.
        guessed = "bob's cafe & grill".lower().replace(' ', '_') + '.db'
        assert resolved != guessed

    def test_unknown_company_returns_none_not_a_guess(self, users_db):
        frame = _make_frame(users_db)
        assert frame._resolve_company_db_file("Does Not Exist") is None


@pytest.mark.unit
class TestClientDashboardQuickStatsTypeCasing:
    """Issue #491: show_quick_stats()'s monthly income/expense query used
    WHEN type = 'Income'/'Expense' (capitalized), but transactions.type is
    always stored lowercase - the CASE WHEN never matched any real row, so
    the popup always showed $0.00 regardless of actual activity."""

    def test_monthly_income_and_expenses_are_not_zero(self, users_db, company_db):
        from unittest import mock
        from utils.db_utils import get_db_connection

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, "
                "current_balance, created_date) VALUES "
                "('Cheque Account', 'bank', 'USD', 0.0, 0.0, '2026-01-01')"
            )
            account_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO transactions (date, amount, description, account_id, "
                "reconciled, type) VALUES (date('now', 'start of month'), 500.0, "
                "'Sale', ?, 1, 'income')",
                (account_id,),
            )
            cursor.execute(
                "INSERT INTO transactions (date, amount, description, account_id, "
                "reconciled, type) VALUES (date('now', 'start of month'), 120.0, "
                "'Supplies', ?, 1, 'expense')",
                (account_id,),
            )
            conn.commit()

        registry = CompanyRegistry(users_db)
        registry.register_company("Test Co", company_db)

        frame = _make_frame(users_db)
        with mock.patch("view.client_frame.messagebox.showinfo") as mock_showinfo:
            frame.show_quick_stats("Test Co")

        stats_text = mock_showinfo.call_args[0][1]
        assert "Income: NZ$500.00" in stats_text
        assert "Expenses: NZ$120.00" in stats_text
        assert "Net: NZ$380.00" in stats_text
