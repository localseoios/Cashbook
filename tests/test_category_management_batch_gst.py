"""Regression tests for batch GST-setting in Category Management:

- Setting GST one category at a time was time-consuming. Added a
  "Batch GST %" action that applies one value to every selected category
  across all three columns (Income/Expense/Balance Sheet trees), reusing
  the existing validated, audit-trailed
  model.category.Category.update_gst_percentage() per selected category
  rather than a new bulk-SQL path.
- The GST value prompt originally used tkinter's generic
  simpledialog.askstring(), which looked out of place against this
  screen's ttkbootstrap styling and gave no inline validation feedback.
  Replaced with BatchGstDialog, a small styled dialog built on the shared
  create_modal_dialog() utility, matching CategoryDialog's own
  error_var-based inline validation pattern.
- Clicking an already-selected category row did nothing (ttk's default:
  a plain click always resets selection to just that row, with no way to
  clear it). Added a click handler so clicking an already-selected row
  deselects it instead.
"""
from unittest import mock

import pytest

from view.category_management_frame import BatchGstDialog, CategoryManagementFrame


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

    @mock.patch("view.category_management_frame.BatchGstDialog")
    def test_cancelled_dialog_does_nothing(self, mock_dialog_cls):
        mock_dialog_cls.return_value.result = None
        frame = _make_frame([1, 2])

        CategoryManagementFrame.batch_set_gst(frame)

        frame.category_model.update_gst_percentage.assert_not_called()
        frame.load_categories.assert_not_called()

    @mock.patch("view.components.notification_system.NotificationManager")
    @mock.patch("view.category_management_frame.BatchGstDialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_confirmed_dialog_applies_to_every_selected_category(
            self, mock_msgbox, mock_dialog_cls, mock_notif):
        mock_dialog_cls.return_value.result = 15.0
        frame = _make_frame([1, 2, 3])

        CategoryManagementFrame.batch_set_gst(frame)

        mock_dialog_cls.assert_called_once_with(frame, 3)
        assert frame.category_model.update_gst_percentage.call_count == 3
        frame.category_model.update_gst_percentage.assert_any_call(1, 15.0)
        frame.category_model.update_gst_percentage.assert_any_call(2, 15.0)
        frame.category_model.update_gst_percentage.assert_any_call(3, 15.0)
        frame.load_categories.assert_called_once()
        mock_msgbox.showerror.assert_not_called()

    @mock.patch("view.category_management_frame.BatchGstDialog")
    @mock.patch("view.category_management_frame.messagebox")
    def test_partial_failure_reports_warning_not_success(self, mock_msgbox, mock_dialog_cls):
        mock_dialog_cls.return_value.result = 15.0
        frame = _make_frame([1, 2])
        frame.category_model.update_gst_percentage.side_effect = [None, ValueError("boom")]

        CategoryManagementFrame.batch_set_gst(frame)

        mock_msgbox.showwarning.assert_called_once()
        frame.load_categories.assert_called_once()


def _make_dialog(gst_input):
    dialog = BatchGstDialog.__new__(BatchGstDialog)
    dialog.gst_var = mock.Mock(get=mock.Mock(return_value=gst_input))
    dialog.error_var = mock.Mock()
    dialog.dialog = mock.Mock()
    dialog.result = None
    return dialog


@pytest.mark.unit
class TestBatchGstDialogValidation:
    def test_valid_value_sets_result_and_closes(self):
        dialog = _make_dialog("15")

        BatchGstDialog._apply(dialog)

        assert dialog.result == 15.0
        dialog.dialog.destroy.assert_called_once()
        dialog.error_var.set.assert_not_called()

    def test_non_numeric_shows_inline_error_and_stays_open(self):
        dialog = _make_dialog("abc")

        BatchGstDialog._apply(dialog)

        assert dialog.result is None
        dialog.error_var.set.assert_called_once()
        dialog.dialog.destroy.assert_not_called()

    def test_out_of_range_shows_inline_error_and_stays_open(self):
        dialog = _make_dialog("150")

        BatchGstDialog._apply(dialog)

        assert dialog.result is None
        dialog.error_var.set.assert_called_once()
        dialog.dialog.destroy.assert_not_called()

    def test_cancel_sets_result_none_and_closes(self):
        dialog = _make_dialog("15")

        BatchGstDialog._cancel(dialog)

        assert dialog.result is None
        dialog.dialog.destroy.assert_called_once()


class _FakeTreeWithClick:
    def __init__(self, selected=None):
        self._selected = set(selected or [])
        self._region = "cell"
        self._row = "item_10"

    def identify(self, kind, x, y):
        return self._region

    def identify_row(self, y):
        return self._row

    def selection(self):
        return list(self._selected)

    def selection_remove(self, item):
        self._selected.discard(item)


@pytest.mark.unit
class TestTreeClickToggleDeselect:
    def test_clicking_selected_row_deselects_and_blocks_default(self):
        frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
        tree = _FakeTreeWithClick(selected={"item_10"})
        event = mock.Mock(x=5, y=10)

        result = CategoryManagementFrame._on_tree_click(frame, event, tree)

        assert result == "break"
        assert "item_10" not in tree.selection()

    def test_clicking_unselected_row_does_not_block_default(self):
        frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
        tree = _FakeTreeWithClick(selected=set())
        event = mock.Mock(x=5, y=10)

        result = CategoryManagementFrame._on_tree_click(frame, event, tree)

        assert result is None

    def test_click_outside_any_row_does_nothing(self):
        frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
        tree = _FakeTreeWithClick(selected={"item_10"})
        tree._row = ""
        event = mock.Mock(x=5, y=999)

        result = CategoryManagementFrame._on_tree_click(frame, event, tree)

        assert result is None
        assert "item_10" in tree.selection()

    def test_click_on_heading_region_does_nothing(self):
        frame = CategoryManagementFrame.__new__(CategoryManagementFrame)
        tree = _FakeTreeWithClick(selected={"item_10"})
        tree._region = "heading"
        event = mock.Mock(x=5, y=0)

        result = CategoryManagementFrame._on_tree_click(frame, event, tree)

        assert result is None
        assert "item_10" in tree.selection()
