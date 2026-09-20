"""Regression tests for the quick-filter-by-account summary cards
(issue #408).

update_summary_for_filtered_transactions() summed raw amount by type for
'income'/'expense' only, ignoring split-transaction net line amounts and
completely dropping 'initial' (opening balance) transactions. The
Income/Expense/Balance summary cards shown after quick-filtering by
account were wrong whenever splits or an opening-balance transaction
existed for that account - both common.

update_summary_for_filtered_transactions is a pure computation method (no
tkinter widget construction beyond three label .config() calls at the
end), so it's exercised directly via a minimal fake self exposing just
transaction_manager/company_db_path/currency_symbol and stub labels.
"""

import pytest

from model.split_transaction import SplitTransaction
from model.transaction import TransactionManager
from view.company_frame import CompanyFrame


class _StubLabel:
    def __init__(self):
        self.text = None
        self.foreground = None

    def config(self, **kwargs):
        if "text" in kwargs:
            self.text = kwargs["text"]
        if "foreground" in kwargs:
            self.foreground = kwargs["foreground"]


class _FakeCompanyFrame:
    def __init__(self, db_path):
        self.transaction_manager = TransactionManager(db_path)
        self.company_db_path = db_path
        self.currency_symbol = "$"
        self.income_label = _StubLabel()
        self.expenses_label = _StubLabel()
        self.balance_label = _StubLabel()

    format_currency = CompanyFrame.format_currency


def _amount_from_label(label):
    """Extract the numeric amount from a formatted currency string,
    regardless of currency symbol/code prefix."""
    import re
    match = re.search(r"-?[\d,]+\.\d+", label.text)
    return float(match.group().replace(",", ""))


@pytest.mark.unit
class TestQuickFilterSummaryIncludesInitialAndSplits:
    def test_initial_transaction_counted_in_balance(self, company_db):
        from utils.db_utils import get_db_connection

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) "
                "VALUES ('Cash', 'bank', 'USD', 500.0, 500.0, '2026-01-01')"
            )
            account_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO transactions (date, amount, description, account_id, reconciled, type) "
                "VALUES ('2026-01-01', 500.0, 'Opening Balance', ?, 1, 'initial')",
                (account_id,),
            )
            conn.commit()

        fake_self = _FakeCompanyFrame(company_db)
        transactions = fake_self.transaction_manager.get_transactions(account_id=account_id)

        CompanyFrame.update_summary_for_filtered_transactions(fake_self, transactions)

        assert _amount_from_label(fake_self.income_label) == 0.0
        assert _amount_from_label(fake_self.balance_label) == 500.0

    def test_split_transaction_counted_by_true_net_lines(self, company_db):
        from utils.db_utils import get_db_connection

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) "
                "VALUES ('Cash', 'bank', 'USD', 0.0, 0.0, '2026-01-01')"
            )
            account_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO categories (name, type) VALUES ('Office Expenses', 'expense')"
            )
            expense_cat = cursor.lastrowid
            cursor.execute(
                "INSERT INTO categories (name, type) VALUES ('Sales', 'income')"
            )
            income_cat = cursor.lastrowid
            conn.commit()

        split_model = SplitTransaction(company_db)
        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-01-15",
            description="Mixed transaction",
            total_amount=40.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=[
                {"category_id": expense_cat, "amount": 100.0, "type": "expense"},
                {"category_id": income_cat, "amount": 60.0, "type": "income"},
            ],
        )
        parent_id = split_model.get_split_transaction(split_id)["parent_transaction_id"]

        fake_self = _FakeCompanyFrame(company_db)
        transactions = fake_self.transaction_manager.get_transactions(account_id=account_id)
        assert any(t["id"] == parent_id for t in transactions)

        CompanyFrame.update_summary_for_filtered_transactions(fake_self, transactions)

        # True net lines: $100 expense, $60 income - not the parent row's
        # own collapsed amount/type (net $40 expense).
        assert _amount_from_label(fake_self.income_label) == 60.0
        assert _amount_from_label(fake_self.expenses_label) == 100.0

    def test_transfer_contributes_zero(self, company_db):
        from utils.db_utils import get_db_connection

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) "
                "VALUES ('Cash', 'bank', 'USD', 0.0, 0.0, '2026-01-01')"
            )
            account_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO transactions (date, amount, description, account_id, reconciled, type) "
                "VALUES ('2026-01-10', 200.0, 'Manual transfer', ?, 1, 'transfer')",
                (account_id,),
            )
            conn.commit()

        fake_self = _FakeCompanyFrame(company_db)
        transactions = fake_self.transaction_manager.get_transactions(account_id=account_id)

        CompanyFrame.update_summary_for_filtered_transactions(fake_self, transactions)

        assert _amount_from_label(fake_self.income_label) == 0.0
        assert _amount_from_label(fake_self.expenses_label) == 0.0
        assert _amount_from_label(fake_self.balance_label) == 0.0
