"""Regression test for issue #520: CompanyFrame.determine_layout_mode()
always returned "normal" regardless of the width argument, making the
already-built apply_compact_layout()/apply_minimal_layout() fallbacks
permanently unreachable - on a narrow window, all 5 toolbar groups get
squeezed into one row with no fallback ever kicking in.
"""
import pytest

from view.company_frame import CompanyFrame


@pytest.mark.unit
class TestDetermineLayoutMode:
    def _frame(self):
        return CompanyFrame.__new__(CompanyFrame)

    def test_wide_window_uses_normal_layout(self):
        frame = self._frame()
        assert frame.determine_layout_mode(1600) == "normal"

    def test_medium_window_uses_compact_layout(self):
        frame = self._frame()
        assert frame.determine_layout_mode(900) == "compact"

    def test_narrow_window_uses_minimal_layout(self):
        frame = self._frame()
        assert frame.determine_layout_mode(500) == "minimal"

    def test_layout_mode_actually_depends_on_width(self):
        """The core regression: the function must not return a constant."""
        frame = self._frame()
        modes = {frame.determine_layout_mode(w) for w in (400, 900, 1600)}
        assert len(modes) > 1, "determine_layout_mode ignores its width argument"
