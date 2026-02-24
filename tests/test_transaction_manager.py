"""Tests for model/transaction.py — TransactionManager operations."""
import sqlite3
import pytest

from model.account import Account
from model.category import Category


@pytest.fixture
def setup_data(company_db):
    """Create categories and accounts for transaction tests."""
    cat = Category(company_db)
    cat.create_category("Office Supplies", "expense")
    cat.create_category("Sales Revenue", "income")

    acct = Account(company_db)
    acct.create_account("Main Checking", "Checking Account", "NZD", opening_balance=10000.0)
    acct.create_account("Savings", "Savings Account", "NZD", opening_balance=5000.0)
    return company_db


class TestAddTransaction:
    def test_add_expense(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(
            date="2024-01-15",
            amount=150.00,
            account_id=1,
            description="Office paper",
            category_id=1,
            type_name="expense",
        )
        assert isinstance(tid, int)
        assert tid > 0

    def test_add_income(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(
            date="2024-01-20",
            amount=5000.00,
            account_id=1,
            description="Client payment",
            category_id=2,
            type_name="income",
        )
        txn = transaction_manager.get_transaction(tid)
        assert txn is not None
        assert txn["amount"] == 5000.00
        assert txn["type"] == "income"

    def test_add_without_category(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(
            date="2024-02-01",
            amount=25.00,
            account_id=1,
            description="Uncategorised purchase",
        )
        txn = transaction_manager.get_transaction(tid)
        assert txn is not None


class TestGetTransactions:
    def test_get_all(self, transaction_manager, setup_data):
        # Note: setup_data creates accounts with opening balances which auto-create initial transactions
        before = len(transaction_manager.get_transactions())
        transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1, type_name="expense")
        transaction_manager.add_transaction(date="2024-01-02", amount=200, account_id=1, type_name="income")
        transaction_manager.add_transaction(date="2024-01-03", amount=50, account_id=1, type_name="expense")

        results = transaction_manager.get_transactions()
        assert len(results) == before + 3

    def test_filter_by_type(self, transaction_manager, setup_data):
        transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1, type_name="expense")
        transaction_manager.add_transaction(date="2024-01-02", amount=200, account_id=1, type_name="income")

        expenses = transaction_manager.get_transactions(type_name="expense")
        assert all(t["type"] == "expense" for t in expenses)

    def test_filter_by_date_range(self, transaction_manager, setup_data):
        transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1)
        transaction_manager.add_transaction(date="2024-06-15", amount=200, account_id=1)
        transaction_manager.add_transaction(date="2024-12-31", amount=300, account_id=1)

        results = transaction_manager.get_transactions(date_from="2024-03-01", date_to="2024-09-01")
        assert len(results) == 1
        assert results[0]["amount"] == 200


class TestEditTransaction:
    def test_edit_description(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1, description="Old")
        result = transaction_manager.update_transaction_description(tid, "New description")
        assert result is True

        txn = transaction_manager.get_transaction(tid)
        assert txn["description"] == "New description"

    def test_edit_category(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1)
        transaction_manager.update_transaction_category(tid, 1)

        txn = transaction_manager.get_transaction(tid)
        assert txn["category_id"] == 1

    def test_edit_type(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1, type_name="expense")
        transaction_manager.update_transaction_type(tid, "income")

        txn = transaction_manager.get_transaction(tid)
        assert txn["type"] == "income"


class TestDeleteTransaction:
    def test_delete_existing(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1)
        result = transaction_manager.delete_transaction(tid)
        assert result is True
        assert transaction_manager.get_transaction(tid) is None

    def test_get_nonexistent_transaction(self, transaction_manager, setup_data):
        assert transaction_manager.get_transaction(9999) is None


class TestBalanceSummary:
    def test_balance_summary(self, transaction_manager, setup_data):
        transaction_manager.add_transaction(date="2024-01-01", amount=1000, account_id=1, type_name="income")
        transaction_manager.add_transaction(date="2024-01-02", amount=300, account_id=1, type_name="expense")
        transaction_manager.add_transaction(date="2024-01-03", amount=200, account_id=1, type_name="expense")

        summary = transaction_manager.get_balance_summary(account_id=1)
        assert summary is not None
        assert summary["income"] == 1000
        assert summary["expenses"] == 500


class TestReconciliation:
    def test_mark_reconciled(self, transaction_manager, setup_data):
        tid = transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1)
        result = transaction_manager.mark_as_reconciled(tid)
        assert result is True

        txn = transaction_manager.get_transaction(tid)
        assert txn["reconciled"] == 1

    def test_get_unreconciled(self, transaction_manager, setup_data):
        tid1 = transaction_manager.add_transaction(date="2024-01-01", amount=100, account_id=1)
        tid2 = transaction_manager.add_transaction(date="2024-01-02", amount=200, account_id=1)
        transaction_manager.mark_as_reconciled(tid1)

        unreconciled = transaction_manager.get_unreconciled_transactions(account_id=1)
        assert len(unreconciled) == 1
        assert unreconciled[0]["id"] == tid2


class TestDuplicateDetection:
    def test_detect_duplicate(self, transaction_manager, setup_data):
        transaction_manager.add_transaction(
            date="2024-01-15", amount=99.99, account_id=1,
            description="Unique transaction"
        )
        is_dup = transaction_manager.is_duplicate_transaction(
            date="2024-01-15", amount=99.99,
            description="Unique transaction", account_id=1
        )
        assert is_dup is True

    def test_no_false_positive(self, transaction_manager, setup_data):
        transaction_manager.add_transaction(
            date="2024-01-15", amount=99.99, account_id=1,
            description="Transaction A"
        )
        is_dup = transaction_manager.is_duplicate_transaction(
            date="2024-01-15", amount=99.99,
            description="Completely different", account_id=1
        )
        assert is_dup is False


class TestBatchOperations:
    def test_add_batch(self, transaction_manager, setup_data):
        batch = [
            {"date": "2024-01-01", "amount": 100, "description": "Item 1", "type_name": "expense"},
            {"date": "2024-01-02", "amount": 200, "description": "Item 2", "type_name": "expense"},
            {"date": "2024-01-03", "amount": 300, "description": "Item 3", "type_name": "income"},
        ]
        ids = transaction_manager.add_transactions_batch(batch, account_id=1)
        assert len(ids) == 3
        assert all(isinstance(i, int) for i in ids)
