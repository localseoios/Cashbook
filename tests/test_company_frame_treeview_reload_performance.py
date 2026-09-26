"""Regression test: the transaction table's reload paths
(load_transactions, load_transactions_optimized, and the filter reload)
cleared the tree with `for item in self.tree.get_children(): self.tree.
delete(item)` - one Tcl round-trip per row - instead of a single bulk
`self.tree.delete(*children)` call, which Treeview.delete() supports
natively. The selection-restore step compounded this: it rebuilt
`[str(sid) for sid in selected_ids]` inside the per-row loop, making
restore O(rows * selected_ids) instead of O(rows). Neither behavior
changed - same rows end up deleted, same selection restored - only the
number of Tcl calls and redundant list rebuilds.

Uses inspect.getsource() rather than constructing a real CompanyFrame:
this codebase's test suite already avoids building full ttkbootstrap
widget trees for behavior that's checkable from source, to sidestep a
known, order-dependent ttkbootstrap Style-singleton flakiness in the
full run (see test_company_frame_dashboard_removal.py's _FakeGroup).
"""
import inspect

from view.company_frame import CompanyFrame


def _no_per_item_delete_loop(source):
    # The anti-pattern was calling .delete(item) once per row; the
    # selection-restore loop legitimately still iterates get_children().
    return "self.tree.delete(item)" not in source


def test_load_transactions_optimized_uses_bulk_delete():
    source = inspect.getsource(CompanyFrame.load_transactions_optimized)
    assert _no_per_item_delete_loop(source)
    assert "self.tree.delete(*children)" in source


def test_load_transactions_uses_bulk_delete():
    source = inspect.getsource(CompanyFrame.load_transactions)
    assert _no_per_item_delete_loop(source)
    assert "self.tree.delete(*children)" in source


def test_selection_restore_is_not_quadratic():
    for method in (CompanyFrame.load_transactions_optimized, CompanyFrame.load_transactions):
        source = inspect.getsource(method)
        # The old bug: this comprehension was rebuilt on every tree row.
        assert "in [str(sid) for sid in selected_ids]" not in source


def test_refresh_after_import_does_not_clear_twice():
    """load_transactions() already clears the tree; refresh_transactions_
    after_import() used to clear it again first, for no effect other than
    extra Tcl calls on every post-import refresh."""
    source = inspect.getsource(CompanyFrame.refresh_transactions_after_import)
    assert "self.tree.delete(item)" not in source
    assert "self.load_transactions()" in source
