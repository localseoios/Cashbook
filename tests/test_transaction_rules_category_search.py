"""Focused checks for the Transaction Rules Management category editor."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

from view.transaction_rules_frame import TransactionRulesFrame


def _frame():
    frame = TransactionRulesFrame.__new__(TransactionRulesFrame)
    frame.category_map = {
        "Bank Fees (Expense)": 2,
        "Office Supplies (Expense)": 3,
        "Sales Revenue (Revenue)": 4,
    }
    frame.category_var = Mock()
    frame.category_combo = Mock()
    return frame


def test_typing_shows_matching_categories_without_replacing_input():
    frame = _frame()
    frame.category_var.get.return_value = "fees"
    frame.show_autocomplete = Mock()

    frame._show_category_choices()

    frame.show_autocomplete.assert_called_once_with(
        ["Bank Fees (Expense)"], frame.category_combo, frame.category_var
    )
    frame.category_var.set.assert_not_called()


def test_empty_search_opens_full_category_list_for_browsing():
    frame = _frame()
    frame.category_var.get.return_value = ""
    frame.show_autocomplete = Mock()

    frame._show_category_choices()

    frame.show_autocomplete.assert_called_once_with(
        list(frame.category_map), frame.category_combo, frame.category_var
    )


def test_return_can_select_a_search_result():
    frame = _frame()
    frame.category_var.get.return_value = "Fees"
    frame.autocomplete_enter = Mock(return_value="break")
    event = SimpleNamespace(keysym="Return")

    assert frame._on_category_enter(event) == "break"
    frame.autocomplete_enter.assert_called_once_with(
        event, ["Bank Fees (Expense)"], frame.category_combo, frame.category_var
    )


def test_return_does_not_fuzzy_select_unrelated_category():
    frame = _frame()
    frame.category_var.get.return_value = "unknown"
    frame.autocomplete_enter = Mock(return_value="break")
    frame.hide_autocomplete = Mock()

    assert frame._on_category_enter(SimpleNamespace(keysym="Return")) == "break"

    frame.hide_autocomplete.assert_called_once()
    frame.autocomplete_enter.assert_not_called()


def test_invalid_regex_is_rejected_before_saving_rule():
    frame = _frame()
    frame.name_var = Mock(get=Mock(return_value="Invalid regex"))
    frame.pattern_var = Mock(get=Mock(return_value="["))
    frame.category_var.get.return_value = "Bank Fees (Expense)"
    frame.priority_var = Mock(get=Mock(return_value=0))
    frame.regex_var = Mock(get=Mock(return_value=True))
    frame.rules_engine = Mock()

    with patch("view.transaction_rules_frame.messagebox") as messagebox:
        frame.save_rule()

    assert "Invalid regular expression" in messagebox.showerror.call_args.args[1]
    frame.rules_engine.add_rule.assert_not_called()
    frame.rules_engine.update_rule.assert_not_called()
