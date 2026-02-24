"""Tests for model/account.py — Account CRUD, balance, and classification."""
import sqlite3
import pytest

from model.account import Account


class TestCreateAccount:
    def test_create_checking(self, account_model):
        aid = account_model.create_account(
            name="Main Checking",
            account_type="Checking Account",
            currency="NZD",
            opening_balance=1000.0,
        )
        assert isinstance(aid, int)
        assert aid > 0

    def test_create_sets_opening_balance(self, account_model):
        aid = account_model.create_account(
            name="Savings",
            account_type="Savings Account",
            currency="NZD",
            opening_balance=5000.0,
        )
        acct = account_model.get_account(aid)
        assert acct["opening_balance"] == 5000.0

    def test_auto_classification_asset(self, account_model):
        aid = account_model.create_account(name="Cash", account_type="Cash", currency="NZD")
        acct = account_model.get_account(aid)
        assert acct["classification"] == "Asset"

    def test_auto_classification_liability(self, account_model):
        aid = account_model.create_account(name="CC", account_type="Credit Cards", currency="NZD")
        acct = account_model.get_account(aid)
        assert acct["classification"] == "Liability"

    def test_auto_classification_revenue(self, account_model):
        aid = account_model.create_account(name="Sales", account_type="Sales Revenue", currency="NZD")
        acct = account_model.get_account(aid)
        assert acct["classification"] == "Revenue"


class TestGetAccounts:
    def test_get_all_accounts(self, account_model):
        account_model.create_account("A1", "Cash", "NZD")
        account_model.create_account("A2", "Savings Account", "NZD")
        account_model.create_account("A3", "Credit Cards", "NZD")

        all_accts = account_model.get_all_accounts()
        assert len(all_accts) >= 3

    def test_get_single_account(self, account_model):
        aid = account_model.create_account("Test", "Cash", "NZD", opening_balance=500)
        acct = account_model.get_account(aid)
        assert acct is not None
        assert acct["name"] == "Test"

    def test_get_nonexistent(self, account_model):
        assert account_model.get_account(9999) is None


class TestUpdateAccount:
    def test_update_name(self, account_model):
        aid = account_model.create_account("Old Name", "Cash", "NZD")
        result = account_model.update_account(aid, name="New Name")
        assert result is True
        acct = account_model.get_account(aid)
        assert acct["name"] == "New Name"


class TestDeleteAccount:
    def test_delete_empty_account(self, account_model):
        aid = account_model.create_account("Empty", "Cash", "NZD")
        result = account_model.delete_account(aid, cascade=True)
        assert result["success"] is True


class TestDefaultAccount:
    def test_set_and_get_default(self, account_model):
        aid = account_model.create_account("Default", "Cash", "NZD")
        account_model.set_default_account(aid)
        assert account_model.get_default_account() == aid

    def test_clear_default(self, account_model):
        aid = account_model.create_account("Default", "Cash", "NZD")
        account_model.set_default_account(aid)
        account_model.clear_default_account()
        assert account_model.get_default_account() is None


class TestClassificationInfo:
    def test_all_classifications(self):
        classifications = Account.get_all_classifications()
        assert "Asset" in classifications
        assert "Liability" in classifications
        assert "Equity" in classifications
        assert "Revenue" in classifications
        assert "Expense" in classifications

    def test_classification_for_type(self):
        assert Account.get_classification_for_type("Cash") == "Asset"
        assert Account.get_classification_for_type("Credit Cards") == "Liability"
        assert Account.get_classification_for_type("Sales Revenue") == "Revenue"


class TestBalanceOperations:
    def test_update_balance(self, account_model):
        aid = account_model.create_account("Test", "Cash", "NZD", opening_balance=1000)
        account_model.update_balance(aid, 1500.0)
        acct = account_model.get_account(aid)
        assert acct["current_balance"] == 1500.0
