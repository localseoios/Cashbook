"""Regression test for auto-apply-category scroll/selection preservation
(issue #421).

_refresh_preserving_state (inner function of
_auto_apply_category_to_matching) referenced self.transaction_tree, which
doesn't exist (the real attribute is self.tree). This always raised
AttributeError, silently caught by the bare except, falling back to a
plain reload - scroll position/selection was never actually preserved
after auto-applying a category, despite the code's intent.
"""

from unittest import mock

import pytest

from model.account import Account
from model.category import Category
from model.transaction import TransactionManager
from view.company_frame import CompanyFrame


@pytest.mark.unit
class TestAutoApplyCategoryPreservesTreeState:
    def test_refresh_preserving_state_uses_real_tree_attribute(self, company_db):
        account_id = Account(company_db).create_account(
            name="Cash", account_type="Asset", currency="USD",
            opening_balance=0.0, classification="Asset",
        )
        cat = Category(company_db)
        category_id = cat.create_category("Office Expenses", "Expense")

        tm = TransactionManager(company_db)
        source_id = tm.add_transaction(
            date="2026-01-01", amount=50.0, description="Coffee Shop",
            account_id=account_id, category_id=category_id, type_name="expense",
        )
        # A matching, uncategorized duplicate that should get auto-categorized.
        tm.add_transaction(
            date="2026-01-02", amount=50.0, description="Coffee Shop",
            account_id=account_id, category_id=None, type_name="expense",
        )

        frame = CompanyFrame.__new__(CompanyFrame)
        frame.transaction_manager = tm
        frame.tree = mock.Mock()
        frame.tree.yview.return_value = (0.0, 1.0)
        frame.tree.selection.return_value = ()
        frame.tree.focus.return_value = ""
        frame.load_transactions = mock.Mock()

        captured_callback = {}
        frame.after = lambda delay, func: captured_callback.setdefault("fn", func)

        count = frame._auto_apply_category_to_matching(
            source_id, "Coffee Shop", category_id, "Office Expenses"
        )

        assert count == 1
        assert "fn" in captured_callback

        # Run the deferred refresh callback directly (bypassing the real
        # 100ms `after` delay) - this is where the bug lived.
        captured_callback["fn"]()

        # If self.tree had resolved correctly, these real Treeview methods
        # get called on the successful path, not swallowed by the except
        # fallback.
        frame.tree.yview.assert_called()
        frame.tree.selection.assert_called()
        frame.tree.yview_moveto.assert_called_once_with(0.0)
