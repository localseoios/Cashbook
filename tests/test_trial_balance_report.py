"""Regression tests for TrialBalanceReport.

Root-cause fix for a client/audit-reported bug: the trial balance's
is_balanced check went "out of balance" on essentially any company with a
real balance-sheet transaction (loan, asset purchase, drawing) because
(a) the balance-sheet credit total was never added to total_credits,
(b) the debit/credit split in _query_balance_sheet_items relied on
transactions.amount being negative, which it never is (direction comes
from transactions.type), so 'credit' was always zero, and
(c) BALANCE_SHEET_FILTER excluded category type literals ('Asset',
'Liability') that never occur in categories.type - only the qualified
forms ('Current Asset', 'Current Liability', ...) shown in the category
type dropdown ever do - so P&L totals never actually excluded balance
sheet categories at all.
"""

import pytest

from model.reports.trial_balance_report import TrialBalanceReport
from utils.db_utils import get_db_connection, ensure_gst_view


def _seed_metadata(cursor):
    rows = [
        ('company_name', 'Test Company'),
        ('company_trd_no', 'GST-123456'),
    ]
    cursor.executemany(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)", rows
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


def _seed_category(cursor, category_id, name, cat_type, gst_percentage=0.0):
    cursor.execute(
        "INSERT OR REPLACE INTO categories (id, name, type, gst_percentage) "
        "VALUES (?, ?, ?, ?)",
        (category_id, name, cat_type, gst_percentage),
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
class TestTrialBalanceReport:
    def test_balances_with_only_income_and_expense(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")
            office = _seed_category(cursor, 2, "Office Expenses", "Expense")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=1000.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=office,
                              amount=200.0, date="2025-09-10",
                              description="Stationery", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = TrialBalanceReport(company_db, "2025-09-01", "2025-09-30")
        results = report.generate()

        assert results["is_balanced"], (
            f"debits={results['total_debits']} credits={results['total_credits']}"
        )

    def test_balances_with_loan_proceeds_and_asset_purchase(self, company_db):
        """The exact failure scenario from issue #397: a loan (Liability,
        cash in) and an asset purchase (Asset, cash out) alongside normal
        income/expense must still balance."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")
            office = _seed_category(cursor, 2, "Office Expenses", "Expense")
            loan = _seed_category(cursor, 3, "Bank Loan", "Current Liability")
            equipment = _seed_category(cursor, 4, "Equipment", "Current Asset")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=1000.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=office,
                              amount=200.0, date="2025-09-10",
                              description="Stationery", trans_type="expense")
            _seed_transaction(cursor, account_id=acct, category_id=loan,
                              amount=5000.0, date="2025-09-12",
                              description="Loan proceeds", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=equipment,
                              amount=3000.0, date="2025-09-15",
                              description="Laptop purchase", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = TrialBalanceReport(company_db, "2025-09-01", "2025-09-30")
        results = report.generate()

        assert results["is_balanced"], (
            f"debits={results['total_debits']} credits={results['total_credits']}"
        )
        # Balance sheet transactions must not leak into P&L totals.
        assert results["income_total"] == 1000.0
        assert results["expense_total"] == 200.0


@pytest.mark.unit
class TestTrialBalanceCreditOnlyBalanceSheet:
    """Issue #448: a balance-sheet category with ONLY credit-side activity
    (e.g. loan proceeds, no repayment) has debit=0 for that category, so the
    screen/PDF renderers - which only ever displayed the debit column for
    balance sheet items - dropped the row and its credit value entirely,
    even though it's folded into total_credits. balance_sheet_credit_total
    is the field the renderers need to display that credit side at all."""

    def test_credit_only_category_reported_in_credit_total(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")
            loan = _seed_category(cursor, 3, "Bank Loan", "Current Liability")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=1000.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=loan,
                              amount=5000.0, date="2025-09-12",
                              description="Loan proceeds", trans_type="income")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = TrialBalanceReport(company_db, "2025-09-01", "2025-09-30")
        results = report.generate()

        assert results["is_balanced"]
        assert results["balance_sheet_total"] == 0.0
        assert results["balance_sheet_credit_total"] == 5000.0
        loan_row = next(
            item for item in results["balance_sheet"]
            if item["category_name"] == "Bank Loan"
        )
        assert (loan_row["debit"] or 0) == 0
        assert loan_row["credit"] == 5000.0
