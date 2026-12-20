"""Visible ledger totals exclude account openings and count split lines once."""

import pytest

from model.split_transaction import SplitTransaction
from model.ledger_summary import summarize_transactions
from model.transaction import TransactionManager


@pytest.mark.unit
class TestQuickFilterSummaryIncludesInitialAndSplits:
    def test_initial_transaction_is_not_a_visible_transaction(self, company_db):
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

        transactions = TransactionManager(company_db).get_transactions(account_id=account_id)
        totals = summarize_transactions(transactions, {})
        assert transactions == []
        assert totals['income'] == 0.0
        assert totals['ending_balance'] == 0.0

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

        transactions = TransactionManager(company_db).get_transactions(account_id=account_id)
        assert any(t["id"] == parent_id for t in transactions)

        totals = summarize_transactions(transactions, {}, split_model.get_splits_for_ids([parent_id]))

        # True net lines: $100 expense, $60 income - not the parent row's
        # own collapsed amount/type (net $40 expense).
        assert totals['income'] == 60.0
        assert totals['expenses'] == 100.0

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

        transactions = TransactionManager(company_db).get_transactions(account_id=account_id)
        totals = summarize_transactions(transactions, {})
        assert totals['income'] == 0.0
        assert totals['expenses'] == 0.0
        assert totals['ending_balance'] == 0.0
