"""Tests for model/account.py — Account CRUD, balance, and classification."""
import sqlite3
import pytest

from model.account import Account


class TestCreateAccount:
    def test_dated_opening_balance_is_not_a_transaction(self, account_model):
        from model.ledger_summary import company_ending_balance, dated_opening_events
        from utils.db_utils import get_db_connection

        aid = account_model.create_account('Overdraft', 'Checking Account', 'NZD',
                                           opening_balance=-120.50,
                                           opening_balance_date='2025-03-17')
        with get_db_connection(account_model.db_path) as (_conn, cursor):
            cursor.execute('SELECT COUNT(*) FROM transactions WHERE account_id = ?', (aid,))
            assert cursor.fetchone()[0] == 0
        assert account_model.get_account(aid)['opening_balance_date'] == '2025-03-17'
        assert dated_opening_events(account_model.db_path, account_id=aid) == [('2025-03-17', -120.5)]
        assert company_ending_balance(account_model.db_path) == -120.5

    def test_invalid_opening_date_does_not_create_account(self, account_model):
        with pytest.raises(ValueError):
            account_model.create_account('Invalid', 'Cash', 'NZD',
                                         opening_balance_date='17/03/2025')
        assert not any(a['name'] == 'Invalid' for a in account_model.get_all_accounts())

    def test_editing_dated_opening_recalculates_balance_without_ledger_row(self, account_model):
        from model.ledger_summary import company_ending_balance
        from utils.db_utils import get_db_connection

        aid = account_model.create_account('Savings', 'Cash', 'NZD', 100,
                                           opening_balance_date='2025-01-01')
        account_model.update_account(aid, opening_balance=-25,
                                     opening_balance_date='2025-02-01',
                                     classification='Asset', account_number='1234')
        updated = account_model.get_account(aid)
        assert (updated['opening_balance'], updated['current_balance']) == (-25, -25)
        assert updated['opening_balance_date'] == '2025-02-01'
        assert updated['account_number'] == '1234'
        assert company_ending_balance(account_model.db_path) == -25
        with get_db_connection(account_model.db_path) as (_conn, cursor):
            cursor.execute('SELECT COUNT(*) FROM transactions WHERE account_id=?', (aid,))
            assert cursor.fetchone()[0] == 0

    def test_editing_legacy_opening_preserves_its_existing_row(self, account_model):
        from model.ledger_summary import company_ending_balance
        from utils.db_utils import get_db_connection

        aid = account_model.create_account('Old', 'Cash', 'NZD')
        with get_db_connection(account_model.db_path) as (conn, cursor):
            cursor.execute('''UPDATE accounts SET opening_balance=80,
                              current_balance=80, opening_balance_date=NULL WHERE id=?''', (aid,))
            cursor.execute('''INSERT INTO transactions (account_id, date, amount,
                              description, type) VALUES (?, '2024-01-01', 80,
                              'Opening Balance', 'initial')''', (aid,))
            row_id = cursor.lastrowid
            conn.commit()
        account_model.update_account(aid, opening_balance=120,
                                     opening_balance_date='2024-02-01')
        with get_db_connection(account_model.db_path) as (_conn, cursor):
            cursor.execute('''SELECT id, date, amount FROM transactions
                              WHERE account_id=? AND type='initial' ''', (aid,))
            assert cursor.fetchall() == [(row_id, '2024-02-01', 120)]
        assert account_model.get_account(aid)['opening_balance_date'] is None
        assert account_model.get_account(aid)['current_balance'] == 120
        assert company_ending_balance(account_model.db_path) == 120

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
