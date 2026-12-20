"""Regression tests for Split Transaction dialog polish fixes:

- #526: typing into the inline category field and picking a match from
  the popup must go through the StringVar (matching the dropdown-button
  path in _toggle_category_dropdown), not silently no-op because
  filter_and_show() was never told which StringVar to update.
- #528: clicking "Use Remaining" when nothing is left to allocate (fully
  allocated, or already over-allocated) must tell the user why, instead
  of doing nothing with no feedback.
"""
from types import SimpleNamespace
from unittest import mock

import pytest

from view.simple_split_dialog import SimpleSplitDialog


class _FakeTree:
    def __init__(self, rows):
        self._rows = {i: values for i, values in enumerate(rows)}

    def get_children(self):
        return list(self._rows.keys())

    def item(self, item_id, key=None):
        return self._rows[item_id]


def _make_dialog(rows, original_amount):
    dlg = SimpleSplitDialog.__new__(SimpleSplitDialog)
    dlg.tree = _FakeTree(rows)
    dlg.currency_symbol = "$"
    dlg.original_amount = original_amount
    dlg._editing_item = None
    dlg._inline_amount_var = mock.Mock()
    dlg._inline_amount_entry = mock.Mock()
    return dlg


@pytest.mark.unit
class TestFilterCategoriesPassesStringVar:
    def test_filter_and_show_receives_the_inline_category_stringvar(self):
        dlg = SimpleSplitDialog.__new__(SimpleSplitDialog)
        dlg._cached_categories_selectable = ["Bank Fees", "Rent"]
        dlg._inline_category_var = mock.Mock()
        dlg._on_category_selected = mock.Mock()
        dlg.filter_and_show = mock.Mock()

        combo_widget = mock.Mock()
        SimpleSplitDialog._filter_categories_by_text(dlg, combo_widget, "ban")

        dlg.filter_and_show.assert_called_once_with(
            "ban", dlg._cached_categories_selectable, combo_widget,
            string_var=dlg._inline_category_var,
            on_select=dlg._on_category_selected)


@pytest.mark.unit
class TestFillRemainingAmountFeedback:
    @mock.patch("view.simple_split_dialog.messagebox")
    def test_fully_allocated_shows_info_and_does_not_touch_amount_field(self, mock_msgbox):
        rows = [("Bank Fees", "line 1", "", "100.00", "0%")]
        dlg = _make_dialog(rows, original_amount=100.0)

        SimpleSplitDialog._fill_remaining_amount(dlg)

        mock_msgbox.showinfo.assert_called_once()
        dlg._inline_amount_var.set.assert_not_called()

    @mock.patch("view.simple_split_dialog.messagebox")
    def test_over_allocated_shows_warning_and_does_not_touch_amount_field(self, mock_msgbox):
        rows = [("Bank Fees", "line 1", "", "150.00", "0%")]
        dlg = _make_dialog(rows, original_amount=100.0)

        SimpleSplitDialog._fill_remaining_amount(dlg)

        mock_msgbox.showwarning.assert_called_once()
        dlg._inline_amount_var.set.assert_not_called()

    @mock.patch("view.simple_split_dialog.messagebox")
    def test_remaining_balance_still_fills_amount_field_no_message(self, mock_msgbox):
        rows = [("Bank Fees", "line 1", "", "40.00", "0%")]
        dlg = _make_dialog(rows, original_amount=100.0)

        SimpleSplitDialog._fill_remaining_amount(dlg)

        dlg._inline_amount_var.set.assert_called_once_with("60.00")
        mock_msgbox.showinfo.assert_not_called()
        mock_msgbox.showwarning.assert_not_called()


@pytest.mark.unit
class TestSplitLineContextMenus:
    @mock.patch("view.simple_split_dialog.tk.Menu")
    def test_right_click_uses_tree_widget_for_screen_geometry(self, menu_cls):
        dlg = SimpleSplitDialog.__new__(SimpleSplitDialog)
        dlg.tree = mock.Mock()
        dlg.tree.identify_row.return_value = "row-1"
        dlg.tree.winfo_screenwidth.return_value = 800
        dlg.tree.winfo_screenheight.return_value = 600
        dlg._start_inline_edit = mock.Mock()
        dlg.duplicate_split_line = mock.Mock()
        dlg.remove_split_line = mock.Mock()
        event = SimpleNamespace(y=10, x_root=790, y_root=590)

        SimpleSplitDialog._show_tree_context_menu(dlg, event)

        dlg.tree.selection_set.assert_called_once_with("row-1")
        menu_cls.return_value.tk_popup.assert_called_once_with(600, 400)

    @mock.patch("view.simple_split_dialog.tk.Menu")
    def test_keyboard_menu_uses_tree_widget_for_screen_geometry(self, menu_cls):
        dlg = SimpleSplitDialog.__new__(SimpleSplitDialog)
        dlg.tree = mock.Mock()
        dlg.tree.selection.return_value = ("row-1",)
        dlg.tree.bbox.return_value = (0, 0, 20, 20)
        dlg.tree.winfo_rootx.return_value = 790
        dlg.tree.winfo_rooty.return_value = 590
        dlg.tree.winfo_screenwidth.return_value = 800
        dlg.tree.winfo_screenheight.return_value = 600
        dlg._start_inline_edit = mock.Mock()
        dlg.duplicate_split_line = mock.Mock()
        dlg.remove_split_line = mock.Mock()

        result = SimpleSplitDialog._show_tree_context_menu_keyboard(dlg)

        assert result == "break"
        menu_cls.return_value.tk_popup.assert_called_once_with(600, 400)
