"""Regression tests for issue #523: the "Category Type" dropdown showed the
7 raw stored values (Current Asset, Non-Current Asset, Current Liability,
Current/Non-Current Liability, Equity, Revenue, Expense) with no indication
of which of the 3 displayed columns (Income/Expense/Balance Sheet) each one
maps to. The fix groups the *display* labels only - the raw stored value
must stay exactly as before, since model/reports/base_report.py and
utils/chart_analysis.py both key off these exact 7 strings.
"""
import tkinter as tk
from unittest import mock

import pytest

from view.category_management_frame import (
    CATEGORY_TYPE_LABEL_TO_VALUE,
    CATEGORY_TYPE_OPTIONS,
    CATEGORY_TYPE_VALUE_TO_LABEL,
    CategoryDialog,
)

RAW_VALUES_OTHER_MODULES_DEPEND_ON = [
    "Current Asset", "Non-Current Asset", "Current Liability",
    "Current/Non-Current Liability", "Equity", "Revenue", "Expense",
]


@pytest.mark.unit
class TestCategoryTypeLabelMapping:
    def test_all_seven_raw_values_are_preserved_exactly(self):
        raw_values = [value for value, _label in CATEGORY_TYPE_OPTIONS]
        assert sorted(raw_values) == sorted(RAW_VALUES_OTHER_MODULES_DEPEND_ON)

    def test_every_label_round_trips_to_its_raw_value(self):
        for value, label in CATEGORY_TYPE_OPTIONS:
            assert CATEGORY_TYPE_LABEL_TO_VALUE[label] == value
            assert CATEGORY_TYPE_VALUE_TO_LABEL[value] == label

    def test_labels_indicate_which_report_column_they_belong_to(self):
        assert "Income" in CATEGORY_TYPE_VALUE_TO_LABEL["Revenue"]
        for balance_sheet_value in ("Current Asset", "Non-Current Asset",
                                     "Current Liability",
                                     "Current/Non-Current Liability", "Equity"):
            assert "Balance Sheet" in CATEGORY_TYPE_VALUE_TO_LABEL[balance_sheet_value]


@pytest.mark.ui
class TestCategoryDialogTypeSync:
    def test_selecting_a_display_label_updates_the_raw_stored_type(self, tk_root):
        dlg = CategoryDialog.__new__(CategoryDialog)
        dlg.type_var = tk.StringVar(master=tk_root)
        dlg.type_display_var = tk.StringVar(master=tk_root)

        dlg.type_display_var.set("Revenue (Income)")
        CategoryDialog._on_type_display_changed(dlg)

        assert dlg.type_var.get() == "Revenue"

    def test_load_category_data_shows_grouped_label_for_stored_raw_value(self, tk_root):
        dlg = CategoryDialog.__new__(CategoryDialog)
        dlg.type_var = tk.StringVar(master=tk_root)
        dlg.type_display_var = tk.StringVar(master=tk_root)
        dlg.type_display_var.trace_add(
            "write", lambda *a: CategoryDialog._on_type_display_changed(dlg))
        dlg.name_var = tk.StringVar(master=tk_root)
        dlg.gst_var = tk.StringVar(master=tk_root)
        dlg.category_id = 5
        dlg.category_model = mock.Mock()
        dlg.category_model.get_category.return_value = {
            "name": "Office Equipment", "type": "Non-Current Asset", "gst_percentage": 15.0,
        }

        CategoryDialog.load_category_data(dlg)

        assert dlg.type_display_var.get() == "Non-Current Asset (Balance Sheet)"
        assert dlg.type_var.get() == "Non-Current Asset"
