"""Regression test: similarity grouping is purely description-based
(see utils/similarity_engine.py's _calculate_similarity - type/amount
are accepted but not used), so a group can legitimately contain both
Income and Expense transactions (e.g. a charge and its refund sharing
near-identical description text). Applying one category to the whole
group in that case miscategorizes whichever type doesn't match, with no
warning to the user before Skip Group would normally save them from it.
Added a non-blocking warning shown per-group in load_current_group().
"""
from unittest import mock

import pytest

from view.smart_categorization_frame import SmartCategorizationFrame


def _make_frame(representative, similar_transactions):
    frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
    frame.current_group_index = 0
    frame.groups = [mock.Mock(
        get_total_count=lambda: 1 + len(similar_transactions),
        representative=representative,
        similar_transactions=similar_transactions)]
    frame.progress_label = mock.Mock()
    frame.progress_bar = mock.MagicMock()
    frame.category_var = mock.Mock()
    frame.hide_autocomplete = mock.Mock()
    frame.transaction_tree = mock.Mock()
    frame.transaction_tree.get_children.return_value = ["existing_item"]
    frame.category_combo = mock.Mock()
    frame.after = mock.Mock()
    frame.currency_symbol = "$"
    frame.stats_label = mock.Mock()
    frame.applied_count = 0
    frame.skipped_count = 0
    frame.mixed_type_warning_var = mock.Mock()
    frame.mixed_type_warning_frame = mock.Mock()
    return frame


@pytest.mark.unit
class TestMixedTypeWarning:
    def test_warning_card_shown_when_group_mixes_income_and_expense(self):
        frame = _make_frame(
            representative={'id': 1, 'type': 'income', 'amount': 100,
                             'date': '2025-01-01', 'description': 'x'},
            similar_transactions=[{'id': 2, 'type': 'expense', 'amount': -50,
                                    'date': '2025-01-01', 'description': 'y'}])

        SmartCategorizationFrame.load_current_group(frame)

        frame.mixed_type_warning_var.set.assert_called_once()
        assert "mixes" in frame.mixed_type_warning_var.set.call_args[0][0].lower()
        frame.mixed_type_warning_frame.pack.assert_called_once()
        frame.mixed_type_warning_frame.pack_forget.assert_not_called()

    def test_warning_card_hidden_when_group_is_all_expense(self):
        frame = _make_frame(
            representative={'id': 1, 'type': 'expense', 'amount': -100,
                             'date': '2025-01-01', 'description': 'x'},
            similar_transactions=[{'id': 2, 'type': 'expense', 'amount': -50,
                                    'date': '2025-01-01', 'description': 'y'}])

        SmartCategorizationFrame.load_current_group(frame)

        frame.mixed_type_warning_frame.pack_forget.assert_called_once()
        frame.mixed_type_warning_frame.pack.assert_not_called()

    def test_warning_card_hidden_for_single_transaction_group(self):
        frame = _make_frame(
            representative={'id': 1, 'type': 'income', 'amount': 100,
                             'date': '2025-01-01', 'description': 'x'},
            similar_transactions=[])

        SmartCategorizationFrame.load_current_group(frame)

        frame.mixed_type_warning_frame.pack_forget.assert_called_once()
        frame.mixed_type_warning_frame.pack.assert_not_called()
