"""The edit dialog offers searchable categories and rejects unknown entries."""

from unittest.mock import Mock

import pytest

from view.improved_transaction_dialog import ImprovedTransactionDialog


class Var:
    def __init__(self, value=''):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def make_dialog():
    dialog = ImprovedTransactionDialog.__new__(ImprovedTransactionDialog)
    dialog.type_var = Var('income')
    dialog.category_var = Var()
    dialog.amount_var = Var('115.00')
    dialog.date_var = Var('2026-12-03')
    dialog.account_var = Var('Cash (Bank)')
    dialog.reconciled_var = Var(False)
    dialog.error_var = Var()
    dialog.gst_preview_var = Var()
    dialog.description_text = Mock()
    dialog.description_text.get.return_value = 'Payment'
    dialog.account_combo = Mock()
    dialog.category_combo = Mock()
    dialog.category_model = Mock()
    dialog.category_model.get_all_categories.return_value = [
        {'id': 2, 'name': 'Office Expenses', 'type': 'Expense', 'gst_percentage': 15},
        {'id': 3, 'name': 'Sales Revenue', 'type': 'Revenue', 'gst_percentage': 15},
        {'id': 4, 'name': 'Sales Revenue', 'type': 'Expense', 'gst_percentage': 0},
        {'id': 5, 'name': 'Drawings', 'type': 'Balance Sheet', 'gst_percentage': 0},
    ]
    dialog.account_model = Mock()
    dialog.account_model.get_all_accounts.return_value = [
        {'id': 1, 'name': 'Cash', 'type': 'Bank'},
    ]
    dialog.transaction_manager = Mock(db_path='example.db')
    dialog.hide_autocomplete = Mock()
    dialog.load_data()
    return dialog


def test_income_search_suggests_revenue_and_keeps_other_categories_available():
    dialog = make_dialog()
    assert dialog._available_categories[0] == 'Sales Revenue (Revenue)'
    assert 'Office Expenses (Expense)' in dialog._available_categories
    dialog.category_combo.get.return_value = 'sales'
    dialog.show_autocomplete = Mock()
    dialog._on_category_search()
    matches = dialog.show_autocomplete.call_args.args[0]
    assert matches == ['Sales Revenue (Revenue)', 'Sales Revenue (Expense)']


def test_unknown_category_cannot_be_silently_saved_as_uncategorized():
    dialog = make_dialog()
    dialog.category_var.set('Not a real category')
    with pytest.raises(ValueError, match='Choose a category'):
        dialog.validate_input()
    dialog.category_var.set('Sales Revenue (Revenue)')
    assert dialog.validate_input()['category_id'] == 3
    dialog.category_var.set('Sales Revenue')
    with pytest.raises(ValueError, match='Choose a category'):
        dialog.validate_input()  # Same name exists in two category types.


def test_selected_category_shows_its_gst_amount(monkeypatch):
    dialog = make_dialog()
    monkeypatch.setattr('view.improved_transaction_dialog.format_currency',
                        lambda amount, db_path: f'NZ$ {amount:.2f}')
    dialog.category_var.set('Sales Revenue (Revenue)')
    dialog._update_gst_preview()
    assert dialog.gst_preview_var.get() == 'GST 15% · NZ$ 15.00'
    dialog.category_var.set('')
    dialog._update_gst_preview()
    assert 'Choose a category' in dialog.gst_preview_var.get()


def test_unchanged_edit_dialog_does_not_prompt_to_discard():
    dialog = make_dialog()
    dialog._initial_state = dialog._form_snapshot()
    assert not dialog._has_unsaved_changes()
    dialog.category_var.set('Office Expenses (Expense)')
    assert dialog._has_unsaved_changes()
