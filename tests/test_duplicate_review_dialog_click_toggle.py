"""Regression tests for issue #505: DuplicateReviewDialog._on_click only
toggled a duplicate's checkbox when the click landed on the narrow 50px
"Sel" column - clicking anywhere else in the row highlighted it (native
ttk selection) but left the checkbox untouched, so a user could click
through several rows expecting them "selected" for import and get zero
transactions imported.
"""
from unittest import mock

import pytest

from view.import_frame import DuplicateReviewDialog


@pytest.mark.unit
class TestRowClickTogglesCheckbox:
    def _make_dialog(self):
        dlg = DuplicateReviewDialog.__new__(DuplicateReviewDialog)
        dlg.tree = mock.Mock()
        dlg._toggle_item = mock.Mock()
        return dlg

    def test_click_on_description_cell_toggles_checkbox(self):
        """The exact regression: clicking a cell OTHER than the Sel
        column must still toggle the row's checkbox."""
        dlg = self._make_dialog()
        dlg.tree.identify.return_value = "cell"
        dlg.tree.identify_row.return_value = "item1"
        dlg.tree.identify_column.return_value = "#3"  # description column, not "#1"

        event = mock.Mock(x=100, y=50)
        DuplicateReviewDialog._on_click(dlg, event)

        dlg._toggle_item.assert_called_once_with("item1")

    def test_click_on_sel_column_still_toggles_checkbox(self):
        dlg = self._make_dialog()
        dlg.tree.identify.return_value = "cell"
        dlg.tree.identify_row.return_value = "item1"
        dlg.tree.identify_column.return_value = "#1"

        event = mock.Mock(x=10, y=50)
        DuplicateReviewDialog._on_click(dlg, event)

        dlg._toggle_item.assert_called_once_with("item1")

    def test_click_outside_a_cell_does_not_toggle(self):
        dlg = self._make_dialog()
        dlg.tree.identify.return_value = "heading"
        dlg.tree.identify_row.return_value = ""

        event = mock.Mock(x=10, y=5)
        DuplicateReviewDialog._on_click(dlg, event)

        dlg._toggle_item.assert_not_called()
