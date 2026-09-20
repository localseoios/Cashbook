"""Regression tests for issue #524: update_totals()/_fill_remaining_amount()
computed `allocated = total_income + total_expense` and compared that
against the (always-unsigned) original_amount. That's only correct when
every split line is the same type - a split mixing an Expense line and
an Income line should have them NET against each other (matching
_determine_transaction_type's existing correct logic), not add, or a
perfectly balanced mixed-type split is reported as wildly over-allocated.
"""
from unittest import mock

import pytest

from view.simple_split_dialog import SimpleSplitDialog


class _FakeTree:
    def __init__(self, rows):
        # rows: list of (category, notes, income_str, expense_str, gst)
        self._rows = {i: values for i, values in enumerate(rows)}

    def get_children(self):
        return list(self._rows.keys())

    def item(self, item_id, key=None):
        return self._rows[item_id]


def _make_dialog(rows, original_amount, currency_symbol="$"):
    dlg = SimpleSplitDialog.__new__(SimpleSplitDialog)
    dlg.tree = _FakeTree(rows)
    dlg.currency_symbol = currency_symbol
    dlg.original_amount = original_amount
    dlg._editing_item = None
    dlg.total_income_var = mock.Mock()
    dlg.total_expense_var = mock.Mock()
    dlg._net_amount_var = mock.Mock()
    dlg._for_summary_var = mock.Mock()
    dlg._net_label = mock.Mock()
    dlg._remaining_var = mock.Mock()
    dlg._remaining_label = mock.Mock()
    dlg._line_count_var = mock.Mock()
    return dlg


@pytest.mark.unit
class TestUpdateTotalsRemainingCalculation:
    def test_same_type_lines_still_work_as_before(self):
        """Sanity: all-Expense split (the common case) is unaffected."""
        rows = [
            ("Bank Fees", "Visa Purchase 1", "", "2,832.23", "0%"),
            ("Bank Fees", "Visa Purchase", "", "3,000.00", "0%"),
        ]
        dlg = _make_dialog(rows, original_amount=5832.23)
        SimpleSplitDialog.update_totals(dlg)

        remaining_call = dlg._remaining_var.set.call_args[0][0]
        assert "0.00" in remaining_call

    def test_mixed_income_and_expense_lines_net_instead_of_sum(self):
        """A $150 expense + $50 income against a $100 original must be
        reported as fully allocated (net = 100), not $100 over-allocated
        (sum = 200)."""
        rows = [
            ("Purchase", "line 1", "", "150.00", "0%"),
            ("Refund", "line 2", "50.00", "", "0%"),
        ]
        dlg = _make_dialog(rows, original_amount=100.0)
        SimpleSplitDialog.update_totals(dlg)

        remaining_call = dlg._remaining_var.set.call_args[0][0]
        assert "0.00" in remaining_call, (
            f"Expected fully allocated (remaining ~0), got: {remaining_call!r}"
        )
        # Must not be colored as over-allocated (red)
        dlg._remaining_label.configure.assert_called_with(foreground="#2e7d32")


@pytest.mark.unit
class TestFillRemainingAmountCalculation:
    def test_mixed_lines_fill_correct_remaining(self):
        rows = [
            ("Purchase", "line 1", "", "150.00", "0%"),
            ("Refund", "line 2", "30.00", "", "0%"),
        ]
        dlg = _make_dialog(rows, original_amount=150.0)
        dlg._inline_amount_var = mock.Mock()
        dlg._inline_amount_entry = mock.Mock()

        SimpleSplitDialog._fill_remaining_amount(dlg)

        # net allocated = 150 - 30 = 120, remaining = 150 - 120 = 30
        dlg._inline_amount_var.set.assert_called_once_with("30.00")
