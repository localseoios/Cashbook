"""Regression test: on the very first company screen shown after app
launch, the transaction tree's column widths/stretch were configured
before the frame had its real, final width from the window's geometry
manager. ttk computes stretch-column space distribution against whatever
width is known at that moment, which can be smaller than the eventual
real width - leaving dead space to the right of the Balance column until
something else forces a recompute (e.g. reopening the screen, or the
existing post-import reconfigure_tree_columns() call).

Fix: _create_transaction_tree() now schedules reconfigure_tree_columns()
via after_idle() right after building the tree, so ttk recomputes stretch
distribution once this screen's real geometry has settled. Also fixed a
latent gap in reconfigure_tree_columns() itself: it never re-applied the
"gst" column/heading, so calling it more broadly (not just post-import)
would leave that one column's config out of sync.
"""
import inspect

import pytest

from view.company_frame import CompanyFrame


class _FakeTree:
    def __init__(self):
        self.columns = {}
        self.headings = {}

    def column(self, col, **kwargs):
        if kwargs:
            self.columns[col] = kwargs
        return self.columns.get(col, {})

    def heading(self, col, **kwargs):
        if kwargs:
            self.headings[col] = kwargs
        return self.headings.get(col, {})


@pytest.mark.unit
class TestReconfigureTreeColumnsIncludesGst:
    def test_gst_column_width_and_stretch_are_reapplied(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame.tree = _FakeTree()

        CompanyFrame.reconfigure_tree_columns(frame)

        assert frame.tree.columns["gst"]["stretch"] is False
        assert frame.tree.columns["gst"]["width"] == 125
        assert frame.tree.columns["gst_rate"]["width"] == 75

    def test_gst_heading_is_reapplied(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame.tree = _FakeTree()

        CompanyFrame.reconfigure_tree_columns(frame)

        assert frame.tree.headings["gst"]["text"] == "GST amount"
        assert frame.tree.headings["gst_rate"]["text"] == "GST %"


@pytest.mark.unit
def test_create_transaction_tree_defers_column_reconfigure_until_idle():
    """Static check that the deferred recompute is actually wired up -
    _create_transaction_tree() is too deeply coupled to model/DB setup to
    invoke standalone in a unit test, so this asserts the fix's call site
    directly rather than skipping coverage entirely."""
    source = inspect.getsource(CompanyFrame._create_transaction_tree)
    assert "self.after_idle(self.reconfigure_tree_columns)" in source
