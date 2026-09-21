"""Regression tests for batch GST-setting in Category Management: setting
GST one category at a time was time-consuming. Added a "Batch GST %"
action that applies one value to every selected category across all
three columns (Income/Expense/Balance Sheet trees), reusing the existing
validated, audit-trailed model.category.Category.update_gst_percentage()
per selected category rather than a new bulk-SQL path.
"""
from unittest import mock

import pytest

from view.category_management_frame import CategoryManagementFrame


class _FakeTree:
    """Minimal ttk.Treeview stand-in for .selection()/.item()."""

    def __init__(self, selected_rows):
        # selected_rows: list of (item_id, values_tuple)
        self._rows = {item_id: values for item_id, values in selected_rows}
        self._selected = [item_id for item_id, _ in selected_rows]

    def selection(self):
        return self._selected

    def item(self, item_id, key=None):
        return self._rows.get(item_id, ())


@pytest.mark.unit
class TestGetAllSelectedCategoryIds:
    def test_aggregates_selection_across_all_three_trees(self):
        frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
        frame.income_tree = _FakeTree([("i1", (10, "Sales", "15%"))])
        frame.expense_tree = _FakeTree([("e1", (20, "Rent", "0%")),
                                         ("e2", (21, "Wages", "0%"))])
        frame.balance_tree = _FakeTree([])

        ids = CategoryManagementFrame._get_all_selected_category_ids(frame)

        assert ids == [10, 20, 21]

    def test_empty_when_nothing_selected_anywhere(self):
        frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
        frame.income_tree = _FakeTree([])
        frame.expense_tree = _FakeTree([])
        frame.balance_tree = _FakeTree([])

        assert CategoryManagementFrame._get_all_selected_category_ids(frame) == []


def _make_frame(selected_ids):
    frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
    frame.income_tree = _FakeTree(
        [(str(i), (cid, f"Cat{cid}", "0%")) for i, cid in enumerate(selected_ids)])
    frame.expense_tree = _FakeTree([])
    frame.balance_tree = _FakeTree([])
    frame.category_model = mock.Mock()
    frame.load_categories = mock.Mock()
    frame.winfo_toplevel = mock.Mock()
    return frame


@pytest.mark.unit
class TestBatchSetGst:
    @mock.patch("view.category_management_frame.messagebox")
    def test_no_selection_shows_error_and_does_nothing(self, mock_msgbox):
        frame = _make_frame([])

        CategoryManagementFrame.batch_set_gst(frame)

        mock_msgbox.showerror.assert_called_once()
        frame.load_categories.assert_not_called()

    @mock.patch("view.category_management_frame.simpledialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_cancelled_dialog_does_nothing(self, mock_msgbox, mock_simpledialog):
        mock_simpledialog.askstring.return_value = None
        frame = _make_frame([1, 2])

        CategoryManagementFrame.batch_set_gst(frame)

        frame.category_model.update_gst_percentage.assert_not_called()
        frame.load_categories.assert_not_called()

    @mock.patch("view.category_management_frame.simpledialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_non_numeric_input_shows_error_and_does_not_update(self, mock_msgbox, mock_simpledialog):
        mock_simpledialog.askstring.return_value = "not-a-number"
        frame = _make_frame([1, 2])

        CategoryManagementFrame.batch_set_gst(frame)

        mock_msgbox.showerror.assert_called_once()
        frame.category_model.update_gst_percentage.assert_not_called()

    @mock.patch("view.category_management_frame.simpledialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_out_of_range_input_shows_error_and_does_not_update(self, mock_msgbox, mock_simpledialog):
        mock_simpledialog.askstring.return_value = "150"
        frame = _make_frame([1, 2])

        CategoryManagementFrame.batch_set_gst(frame)

        mock_msgbox.showerror.assert_called_once()
        frame.category_model.update_gst_percentage.assert_not_called()

    @mock.patch("view.components.notification_system.NotificationManager")
    @mock.patch("view.category_management_frame.simpledialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_valid_input_applies_to_every_selected_category(
            self, mock_msgbox, mock_simpledialog, mock_notif):
        mock_simpledialog.askstring.return_value = "15"
        frame = _make_frame([1, 2, 3])

        CategoryManagementFrame.batch_set_gst(frame)

        assert frame.category_model.update_gst_percentage.call_count == 3
        frame.category_model.update_gst_percentage.assert_any_call(1, 15.0)
        frame.category_model.update_gst_percentage.assert_any_call(2, 15.0)
        frame.category_model.update_gst_percentage.assert_any_call(3, 15.0)
        frame.load_categories.assert_called_once()
        mock_msgbox.showerror.assert_not_called()

    @mock.patch("view.category_management_frame.simpledialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_partial_failure_reports_warning_not_success(self, mock_msgbox, mock_simpledialog):
        mock_simpledialog.askstring.return_value = "15"
        frame = _make_frame([1, 2])
        frame.category_model.update_gst_percentage.side_effect = [None, ValueError("boom")]

        CategoryManagementFrame.batch_set_gst(frame)

        mock_msgbox.showwarning.assert_called_once()
        frame.load_categories.assert_called_once()
