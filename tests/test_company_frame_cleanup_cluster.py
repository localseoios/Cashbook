"""Regression tests for the view/company_frame.py cleanup cluster
(issue #434).

Four independent small fixes in the same file:
1. _resize_after_id (scheduled in on_window_resize) was never cancelled
   in _cancel_all_pending, unlike _search_after_id/_split_popup_after_id,
   so check_toolbar_layout could fire after the frame was destroyed.
2. The "find similar transactions" background-thread error handler used
   print() instead of logger, so failures never reached the log file.
3. _undo_category_application scheduled self.after(500, ...) directly
   instead of self._safe_after, so it wasn't cancelled on destroy.
4. handle_double_click was a fully-implemented method (routes to inline
   category edit or the full transaction editor) but the actual
   <Double-1> binding pointed to start_inline_edit instead, which only
   handles the category/type columns and silently no-ops on every other
   column - so double-clicking a date/description/amount cell did
   nothing at all.

CompanyFrame is a tkinter widget impractical to construct in full, so
these are exercised via __new__ bypass + minimal attributes, matching
this test suite's established pattern.
"""

import inspect
from unittest import mock

import pytest

from view.company_frame import CompanyFrame


@pytest.mark.unit
class TestResizeTimerCancellation:
    def test_cancel_all_pending_cancels_resize_timer(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame._pending_after_ids = []
        frame._search_after_id = None
        frame._split_popup_after_id = None
        frame._resize_after_id = "fake_after_id_123"
        frame.after_cancel = mock.Mock()

        CompanyFrame._cancel_all_pending(frame)

        frame.after_cancel.assert_any_call("fake_after_id_123")
        assert frame._resize_after_id is None


@pytest.mark.unit
class TestHandleDoubleClickWiring:
    def _make_frame(self, column):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame.tree = mock.Mock()
        frame.tree.identify_row.return_value = "item1"
        frame.tree.identify_column.return_value = column
        frame.start_inline_edit = mock.Mock()
        frame.edit_transaction = mock.Mock()
        return frame

    def test_category_column_routes_to_inline_edit(self):
        frame = self._make_frame("#4")
        event = mock.Mock(x=10, y=10)

        CompanyFrame.handle_double_click(frame, event)

        frame.start_inline_edit.assert_called_once_with(event)
        frame.edit_transaction.assert_not_called()

    def test_other_column_routes_to_full_editor(self):
        frame = self._make_frame("#5")
        event = mock.Mock(x=10, y=10)

        CompanyFrame.handle_double_click(frame, event)

        frame.edit_transaction.assert_called_once()
        frame.start_inline_edit.assert_not_called()

    def test_double_click_binding_uses_handle_double_click(self):
        """The actual wiring bug: <Double-1> must route through
        handle_double_click (which itself calls start_inline_edit for the
        category column and edit_transaction otherwise), not bind
        start_inline_edit directly - otherwise every other column's
        double-click silently did nothing. Asserts against the real
        source line since building the full widget tree to observe the
        live binding isn't practical here."""
        source = inspect.getsource(CompanyFrame)
        assert '"<Double-1>", self.handle_double_click)' in source
        assert '"<Double-1>", self.start_inline_edit)' not in source


@pytest.mark.unit
class TestFindSimilarErrorHandlerUsesLogger:
    def test_no_print_in_error_handler(self):
        source = inspect.getsource(CompanyFrame)
        assert 'print(f"Error finding similar transactions' not in source
        assert 'logger.error(f"Error finding similar transactions' in source


@pytest.mark.unit
class TestUndoCategoryApplicationUsesSafeAfter:
    def test_uses_safe_after_not_raw_after(self):
        source = inspect.getsource(CompanyFrame._undo_category_application)
        assert 'self._safe_after(500, self.load_transactions)' in source
        assert 'self.after(500, self.load_transactions)' not in source
