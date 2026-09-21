"""Regression tests: the transaction table's right-side column gap
(previously fixed for first load in company_frame.py's
_create_transaction_tree, via after_idle(reconfigure_tree_columns))
reappeared every time Smart Categorization closed and returned to the
Company Dashboard, via either exit path:

- Manual "Close" button -> close_frame() -> close_callback()
  (_return_to_company in import_frame.py) never called
  reconfigure_tree_columns() at all.
- All groups completed -> show_completion_summary() called
  refresh_callback() (which does call reconfigure_tree_columns()) BEFORE
  close_frame()/show_screen() - so the recompute ran while the company
  frame wasn't the current, visible screen yet, the same timing bug
  class the original fix targeted.
"""
import inspect
from unittest import mock

import pytest

from view.import_frame import ImportFrame
from view.smart_categorization_frame import SmartCategorizationFrame


@pytest.mark.unit
class TestCompletionSummaryOrdering:
    def test_shows_screen_before_scheduling_refresh(self):
        frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
        frame.applied_count = 3
        frame.skipped_count = 1
        call_order = []
        frame.close_frame = mock.Mock(side_effect=lambda: call_order.append("close"))
        frame.refresh_callback = mock.Mock()
        frame.after_idle = mock.Mock(side_effect=lambda fn: call_order.append("schedule_refresh"))

        with mock.patch("view.smart_categorization_frame.messagebox"):
            SmartCategorizationFrame.show_completion_summary(frame)

        assert call_order == ["close", "schedule_refresh"], (
            "close_frame() (which shows the company screen) must run "
            "before refresh_callback is scheduled, not after")
        frame.after_idle.assert_called_once_with(frame.refresh_callback)

    def test_refresh_callback_not_called_synchronously(self):
        """refresh_callback must only ever run via after_idle, never as a
        direct synchronous call - calling it directly re-introduces the
        exact timing bug this fix targets."""
        frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
        frame.applied_count = 0
        frame.skipped_count = 0
        frame.close_frame = mock.Mock()
        frame.refresh_callback = mock.Mock()
        frame.after_idle = mock.Mock()

        with mock.patch("view.smart_categorization_frame.messagebox"):
            SmartCategorizationFrame.show_completion_summary(frame)

        frame.refresh_callback.assert_not_called()


@pytest.mark.unit
def test_manual_close_path_defers_column_reconfigure():
    """_return_to_company (nested inside
    _trigger_background_categorization_safe) is too deeply nested to
    invoke standalone without the full import pipeline, so this asserts
    the fix's call site directly, matching the precedent already used for
    similarly hard-to-isolate closures in this codebase."""
    source = inspect.getsource(ImportFrame._trigger_background_categorization_safe)
    assert "company_frame.after_idle(" in source
    assert "reconfigure_tree_columns" in source
