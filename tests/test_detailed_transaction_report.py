"""Regression test for DetailedTransactionReport transfer/balance-sheet
exclusion (issue #445).

_query_all_transactions() queried v_transaction_gst with only date/account
filters, never applying TRANSFER_FILTER or BALANCE_SHEET_FILTER like the
sibling query_income_by_category/query_expense_by_category do. Inter-
account transfers and balance-sheet-category transactions (loan proceeds,
asset purchases) were counted as ordinary income/expense, so this
report's totals didn't reconcile with Profit & Loss or Trial Balance for
the same period.
"""

import pytest

from model.reports.detailed_transaction_report import DetailedTransactionReport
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
class TestDetailedReportReconciliation:
    def test_balance_sheet_transactions_excluded_from_income_expense(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")
            office = _seed_category(cursor, 2, "Office Expenses", "Expense")
            loan = _seed_category(cursor, 3, "Bank Loan", "Current Liability")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=1000.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=office,
                              amount=200.0, date="2025-09-10",
                              description="Stationery", trans_type="expense")
            _seed_transaction(cursor, account_id=acct, category_id=loan,
                              amount=5000.0, date="2025-09-12",
                              description="Loan proceeds", trans_type="income")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = DetailedTransactionReport(company_db, "2025-09-01", "2025-09-30")
        results = report.generate()

        all_categories = set()
        for categories in results['grouped_transactions'].values():
            all_categories.update(categories.keys())

        assert "Sales" in all_categories
        assert "Office Expenses" in all_categories
        assert "Bank Loan" not in all_categories

        assert results['grand_totals']['total_income'] == 1000.0
        assert results['grand_totals']['total_expense'] == 200.0

    def test_transfers_excluded_by_description_pattern(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=1000.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=None,
                              amount=500.0, date="2025-09-06",
                              description="Transfer (to Savings)", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = DetailedTransactionReport(company_db, "2025-09-01", "2025-09-30")
        results = report.generate()

        assert results['grand_totals']['total_income'] == 1000.0
        assert results['grand_totals']['total_expense'] == 0.0
