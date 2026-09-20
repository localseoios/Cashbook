"""Regression test for Simple Split Management hardcoded currency symbol
(issue #440).

load_split_transactions() hardcoded "$" for total income, total expense,
and balance on every split row and its child lines, while the
near-identical split_transaction_frame.py was correctly updated to use
self.currency_symbol for issue #392 - this sibling file was missed.
"""

from unittest import mock

import pytest

from view.simple_split_management_frame import SimpleSplitManagementFrame


class _FakeTree:
    def __init__(self):
        self._rows = {}
        self._order = []
        self._next_id = 0

    def get_children(self):
        return list(self._order)

    def delete(self, item_id):
        self._order.remove(item_id)
        del self._rows[item_id]

    def insert(self, parent, index, iid=None, values=None, tags=None):
        item_id = iid or f"I{self._next_id}"
        self._next_id += 1
        self._rows[item_id] = values
        self._order.append(item_id)
        return item_id


def _make_frame(currency_symbol):
    frame = SimpleSplitManagementFrame.__new__(SimpleSplitManagementFrame)
    frame.currency_symbol = currency_symbol
    frame.tree = _FakeTree()
    frame.status_var = mock.Mock()
    frame.split_transaction_model = mock.Mock()
    frame.split_transaction_model.get_all_split_transactions.return_value = [
        {
            "id": 1,
            "date": "2026-01-01",
            "description": "Mixed transaction",
            "lines": [
                {"amount": 100.0, "type": "expense", "category_name": "Office Expenses"},
                {"amount": 60.0, "type": "income", "category_name": "Sales"},
            ],
        }
    ]
    return frame


@pytest.mark.unit
class TestSimpleSplitManagementCurrencySymbol:
    def test_parent_row_uses_real_currency_symbol(self):
        frame = _make_frame("€")

        frame.load_split_transactions()

        parent_row = frame.tree._rows["split_1"]
        income_display, expense_display, balance_display = parent_row[5], parent_row[6], parent_row[7]

        assert income_display == "€60.00"
        assert expense_display == "€100.00"
        assert balance_display == "€-40.00"
        assert "$" not in income_display
        assert "$" not in expense_display
        assert "$" not in balance_display
