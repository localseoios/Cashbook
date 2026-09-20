"""Regression test for ImprovedTransactionDialog (issue #406).

save_transaction()'s edit branch called
transaction_manager.edit_transaction_fields(...) without passing
reconciled=data['reconciled'], even though validate_input() computes it
and edit_transaction_fields accepts a reconciled kwarg. Toggling "Mark as
reconciled" while editing an existing transaction was silently discarded.
"""

import pytest

from model.account import Account
from model.category import Category
from model.transaction import TransactionManager
from view.improved_transaction_dialog import ImprovedTransactionDialog


def _setup_transaction(company_db):
    account_model = Account(company_db)
    account_id = account_model.create_account(
        name="Cash", account_type="Asset", currency="USD",
        opening_balance=0.0, classification="Asset",
    )
    category_model = Category(company_db)
    category_id = category_model.create_category("Office Expenses", "Expense")

    tm = TransactionManager(company_db)
    transaction_id = tm.add_transaction(
        date="2026-02-01", amount=50.0, description="Stationery",
        account_id=account_id, category_id=category_id, type_name="expense",
    )
    return tm, transaction_id, account_id, category_id


@pytest.mark.ui
class TestAccountDropdownPopulates:
    """Regression for #490: load_data() called .config(values=...) on
    category_combo, a plain ttk.Entry with no such option, which always
    raised and aborted before the accounts dict below it ever populated -
    the Account dropdown was empty in every add/edit dialog instance."""

    def test_accounts_dict_populates_on_load(self, tk_root, company_db):
        tm, transaction_id, account_id, category_id = _setup_transaction(company_db)
        dialog = ImprovedTransactionDialog(tk_root, tm, mode="add")

        assert dialog.accounts
        assert any(acc_id == account_id for acc_id in dialog.accounts.values())

    def test_edit_mode_preselects_the_real_account(self, tk_root, company_db):
        tm, transaction_id, account_id, category_id = _setup_transaction(company_db)
        transaction = tm.get_transaction(transaction_id)

        dialog = ImprovedTransactionDialog(tk_root, tm, mode="edit", transaction_data=transaction)

        assert dialog.account_var.get() != ""
        assert dialog.accounts[dialog.account_var.get()] == account_id


@pytest.mark.ui
class TestReconciledFlagPersistsOnEdit:
    def test_toggling_reconciled_on_and_saving_persists_it(self, tk_root, company_db):
        tm, transaction_id, account_id, category_id = _setup_transaction(company_db)
        transaction = tm.get_transaction(transaction_id)
        assert not transaction.get('reconciled')

        dialog = ImprovedTransactionDialog(tk_root, tm, mode="edit", transaction_data=transaction)
        dialog.reconciled_var.set(True)
        dialog.save_transaction()

        updated = tm.get_transaction(transaction_id)
        assert updated['reconciled']

    def test_toggling_reconciled_off_and_saving_persists_it(self, tk_root, company_db):
        tm, transaction_id, account_id, category_id = _setup_transaction(company_db)
        tm.edit_transaction_fields(transaction_id, reconciled=1)
        transaction = tm.get_transaction(transaction_id)
        assert transaction.get('reconciled')

        dialog = ImprovedTransactionDialog(tk_root, tm, mode="edit", transaction_data=transaction)
        dialog.reconciled_var.set(False)
        dialog.save_transaction()

        updated = tm.get_transaction(transaction_id)
        assert not updated['reconciled']
