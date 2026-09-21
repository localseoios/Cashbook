"""Regression tests for Smart Categorization polish fixes:

- #507: rapid typing should cancel a previous pending autocomplete
  lookup instead of stacking overlapping calls.
- #509: transaction_tree height should track the actual group size
  (min 3, max 15) instead of always being a fixed 15.
- #513: a progress bar should track group index/count alongside the
  text label.
"""
from unittest import mock

import pytest

from utils.autocomplete_mixin import CategoryAutocompleteMixin
from view.smart_categorization_frame import SmartCategorizationFrame


class _Widget(CategoryAutocompleteMixin):
    """Minimal host exercising the mixin's _ac_after/_ac_after_cancel."""
    def __init__(self):
        self.after_calls = []
        self.after_cancel_calls = []
        self._next_id = 0

    def after(self, ms, func):
        self._next_id += 1
        self.after_calls.append((ms, func))
        return self._next_id

    def after_cancel(self, after_id):
        self.after_cancel_calls.append(after_id)


@pytest.mark.unit
class TestAutocompleteDebounce:
    def test_second_keypress_cancels_first_pending_lookup(self):
        widget = _Widget()
        cb = mock.Mock()

        event1 = mock.Mock(keysym='a')
        event2 = mock.Mock(keysym='b')
        widget.autocomplete_keypress(event1, mock.Mock(), cb)
        first_id = widget._ac_keypress_after_id
        widget.autocomplete_keypress(event2, mock.Mock(), cb)

        assert widget.after_cancel_calls == [first_id]
        assert len(widget.after_calls) == 2

    def test_special_keys_do_not_schedule_or_cancel(self):
        widget = _Widget()
        cb = mock.Mock()
        event = mock.Mock(keysym='Return')
        widget.autocomplete_keypress(event, mock.Mock(), cb)
        assert widget.after_calls == []


@pytest.mark.unit
class TestDynamicTreeHeight:
    def _make_frame(self, total_count):
        frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
        frame.current_group_index = 0
        frame.groups = [mock.Mock(get_total_count=lambda: total_count,
                                   representative={'id': 1, 'amount': 10, 'date': '2025-01-01', 'description': 'x'},
                                   similar_transactions=[{'id': 2, 'amount': 5, 'date': '2025-01-01', 'description': 'y'}])]
        frame.progress_label = mock.Mock()
        frame.progress_bar = mock.MagicMock()
        frame.category_var = mock.Mock()
        frame.hide_autocomplete = mock.Mock()
        frame.transaction_tree = mock.Mock()
        frame.transaction_tree.get_children.return_value = ["existing_item"]
        frame.category_combo = mock.Mock()
        frame.after = mock.Mock()
        frame.currency_symbol = "$"
        frame._determine_transaction_type = mock.Mock(return_value="expense")
        frame.stats_label = mock.Mock()
        frame.applied_count = 0
        frame.skipped_count = 0
        frame.mixed_type_warning_var = mock.Mock()
        frame.mixed_type_warning_frame = mock.Mock()
        return frame

    def test_small_group_gets_minimum_height_not_fifteen(self):
        frame = self._make_frame(total_count=2)
        SmartCategorizationFrame.load_current_group(frame)
        frame.transaction_tree.configure.assert_any_call(height=3)

    def test_large_group_is_capped_at_fifteen(self):
        frame = self._make_frame(total_count=40)
        SmartCategorizationFrame.load_current_group(frame)
        frame.transaction_tree.configure.assert_any_call(height=15)

    def test_medium_group_matches_actual_count(self):
        frame = self._make_frame(total_count=7)
        SmartCategorizationFrame.load_current_group(frame)
        frame.transaction_tree.configure.assert_any_call(height=7)


@pytest.mark.unit
class TestProgressBarTracksGroupIndex:
    def test_progress_bar_value_and_maximum_are_set(self):
        frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
        frame.current_group_index = 2
        frame.groups = [mock.Mock(get_total_count=lambda: 1,
                                   representative={'id': 1, 'amount': 10, 'date': '2025-01-01', 'description': 'x'},
                                   similar_transactions=[{'id': 2, 'amount': 5, 'date': '2025-01-01', 'description': 'y'}])] * 7
        frame.progress_label = mock.Mock()
        frame.progress_bar = mock.MagicMock()
        frame.category_var = mock.Mock()
        frame.hide_autocomplete = mock.Mock()
        frame.transaction_tree = mock.Mock()
        frame.transaction_tree.get_children.return_value = ["existing_item"]
        frame.category_combo = mock.Mock()
        frame.after = mock.Mock()
        frame.currency_symbol = "$"
        frame._determine_transaction_type = mock.Mock(return_value="expense")
        frame.stats_label = mock.Mock()
        frame.applied_count = 0
        frame.skipped_count = 0
        frame.mixed_type_warning_var = mock.Mock()
        frame.mixed_type_warning_frame = mock.Mock()

        SmartCategorizationFrame.load_current_group(frame)

        frame.progress_bar.configure.assert_called_once_with(maximum=7)
        assert frame.progress_bar.__setitem__.call_args == mock.call('value', 2)
