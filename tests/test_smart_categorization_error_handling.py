"""Regression test for issue #506: apply_and_next()/apply_all_remaining()
called transaction_manager.update_transaction_category() with no
try/except. When that raised for any reason (permission error, DB lock,
bad category ID), the exception propagated out uncaught, so
load_current_group() (the only place that reschedules focus back to the
category entry) never ran - the group index never advanced, and focus
was left stranded on the "Apply & Next" button with no error shown.
"""
from unittest import mock

import pytest

from view.smart_categorization_frame import SmartCategorizationFrame


def _make_frame():
    frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
    frame.category_var = mock.Mock()
    frame.category_var.get.return_value = "Office Expenses"
    frame.category_map = {"Office Expenses": 5}
    frame.create_rule_var = mock.Mock()
    frame.create_rule_var.get.return_value = False
    frame.current_group_transactions = [
        {'transaction': {'id': 1}}, {'transaction': {'id': 2}},
    ]
    frame.transaction_manager = mock.Mock()
    frame.category_combo = mock.Mock()
    frame.applied_count = 0
    frame.skipped_count = 0
    frame.current_group_index = 0
    frame.groups = [mock.Mock(get_transaction_ids=lambda: [1, 2])]
    frame.load_current_group = mock.Mock()
    return frame


@pytest.mark.unit
class TestApplyAndNextErrorHandling:
    def test_db_error_shows_message_and_does_not_crash(self):
        frame = _make_frame()
        frame.transaction_manager.update_transaction_category.side_effect = RuntimeError("db locked")

        with mock.patch('view.smart_categorization_frame.messagebox') as mb:
            SmartCategorizationFrame.apply_and_next(frame)
            mb.showerror.assert_called_once()

    def test_db_error_does_not_advance_group_or_count(self):
        frame = _make_frame()
        frame.transaction_manager.update_transaction_category.side_effect = RuntimeError("db locked")

        with mock.patch('view.smart_categorization_frame.messagebox'):
            SmartCategorizationFrame.apply_and_next(frame)

        assert frame.current_group_index == 0
        assert frame.applied_count == 0

    def test_db_error_restores_focus_to_category_entry(self):
        frame = _make_frame()
        frame.transaction_manager.update_transaction_category.side_effect = RuntimeError("db locked")

        with mock.patch('view.smart_categorization_frame.messagebox'):
            SmartCategorizationFrame.apply_and_next(frame)

        frame.category_combo.focus_set.assert_called_once()

    def test_success_path_still_advances_as_before(self):
        frame = _make_frame()

        with mock.patch('view.smart_categorization_frame.messagebox'):
            SmartCategorizationFrame.apply_and_next(frame)

        assert frame.current_group_index == 1
        assert frame.applied_count == 1
        frame.load_current_group.assert_called_once()


@pytest.mark.unit
class TestApplyAllRemainingErrorHandling:
    def test_db_error_shows_message_and_still_refreshes(self):
        frame = _make_frame()
        frame.transaction_manager.update_transaction_category.side_effect = RuntimeError("db locked")

        with mock.patch('view.smart_categorization_frame.messagebox') as mb:
            mb.askyesno.return_value = True
            SmartCategorizationFrame.apply_all_remaining(frame)
            mb.showerror.assert_called_once()
            # load_current_group must still run to restore focus, even on failure
            frame.load_current_group.assert_called_once()
