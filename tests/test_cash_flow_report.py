"""Regression test for Cash Flow report transfer exclusion (issue #417).

_classify_transactions() didn't exclude inter-account transfers the way
IncomeExpenseReport.TRANSFER_FILTER does for P&L/Trial Balance, so
transfers landed in Operating income/expense. Net cash flow only netted
to zero when "all accounts" was selected; for a single-account view, a
transfer was misrepresented as real operating cash flow.
"""

import pytest

from model.reports.cash_flow_report import CashFlowReport
from utils.db_utils import get_db_connection, ensure_gst_view


def _seed_metadata(cursor):
    cursor.executemany(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
        [('company_name', 'Test Company')],
    )


def _seed_account(cursor, account_id=1, name="Cheque Account"):
    cursor.execute(
        "INSERT OR REPLACE INTO accounts "
        "(id, name, type, currency, opening_balance, current_balance, "
        "created_date) "
        "VALUES (?, ?, 'bank', 'NZD', 0.0, 0.0, '2025-01-01')",
        (account_id, name),
    )
    return account_id


def _seed_category(cursor, category_id, name, cat_type):
    cursor.execute(
        "INSERT OR REPLACE INTO categories (id, name, type) VALUES (?, ?, ?)",
        (category_id, name, cat_type),
    )
    return category_id


def _seed_transaction(cursor, *, account_id, category_id, amount, date,
                      description, trans_type):
    cursor.execute(
        "INSERT INTO transactions "
        "(account_id, category_id, amount, date, description, type) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (account_id, category_id, amount, date, description, trans_type),
    )


@pytest.mark.unit
class TestCashFlowTransferExclusion:
    def test_transfer_excluded_from_operating_cash_flow(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=1000.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            # A single-account view of a transfer out - only the expense
            # side is visible here, exactly the scenario the issue names.
            _seed_transaction(cursor, account_id=acct, category_id=None,
                              amount=500.0, date="2025-09-06",
                              description="Transfer (to Savings)", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = CashFlowReport(company_db, "2025-09-01", "2025-09-30", account_id=acct)
        results = report.generate()

        assert results["operating"]["total_income"] == 1000.0
        assert results["operating"]["total_expense"] == 0.0
        assert results["net_operating"] == 1000.0

    def test_non_transfer_expense_still_counted(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            office = _seed_category(cursor, 1, "Office Expenses", "Expense")

            _seed_transaction(cursor, account_id=acct, category_id=office,
                              amount=200.0, date="2025-09-10",
                              description="Stationery", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = CashFlowReport(company_db, "2025-09-01", "2025-09-30", account_id=acct)
        results = report.generate()

        assert results["operating"]["total_expense"] == 200.0
