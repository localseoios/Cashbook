"""Regression test for the "Sort A - Z" context menu command (issue #422).

sort_transactions() (bound to "Sort A - Z") was documented to sort
transactions alphabetically by description, but just called
load_transactions() (the default date sort) and claimed "sorted by
date" - clicking the menu item silently did nothing different from the
default view.

Uses a lightweight fake tree instead of a real tkinter/ttkbootstrap
Treeview: constructing a real one here destabilizes later ttkbootstrap
widget creation in other UI test files within the same process (observed
"Duplicate element Combobox.downarrow" TclError - ttkbootstrap's Style
registers Tk elements once per interpreter and doesn't expect a bare
tkinter.ttk.Treeview from a different test to be created in between).
sort_column()'s actual sort logic only calls a handful of Treeview
methods (get_children/item/move/heading/see), all easy to fake.
"""

import pytest

from view.company_frame import CompanyFrame


class _FakeTree:
    """Just enough of ttk.Treeview's interface for sort_column() to run."""

    def __init__(self):
        self._rows = {}  # item_id -> values tuple
        self._order = []  # item_id in current order
        self._next_id = 0
        self._tags = {}
        self.headings = {}

    def insert_row(self, values):
        item_id = f"I{self._next_id}"
        self._next_id += 1
        self._rows[item_id] = values
        self._order.append(item_id)
        return item_id

    def get_children(self):
        return list(self._order)

    def item(self, item_id, key=None, **kwargs):
        if "tags" in kwargs:
            self._tags[item_id] = kwargs["tags"]
            return
        if key == "values":
            return self._rows[item_id]
        return self._rows[item_id]

    def move(self, item_id, parent, index):
        self._order.remove(item_id)
        self._order.insert(index, item_id)

    def heading(self, column, text=None, **kwargs):
        if text is not None:
            self.headings[column] = text

    def selection(self):
        return ()

    def see(self, item_id):
        pass


def _make_frame_with_tree():
    frame = CompanyFrame.__new__(CompanyFrame)
    frame.tree = _FakeTree()
    frame.sort_column_name = None
    frame.sort_reverse = False

    class _StatusVar:
        def set(self, value):
            self.value = value

    frame.status_var = _StatusVar()
    return frame


def _insert_row(frame, row_id, description):
    frame.tree.insert_row((
        row_id, "2026-01-01", "expense", "Uncategorized", description,
        "", "50.00", "", "0.00",
    ))


@pytest.mark.unit
class TestSortAtoZ:
    def test_sort_transactions_orders_by_description_ascending(self):
        frame = _make_frame_with_tree()
        _insert_row(frame, 1, "Zebra Supplies")
        _insert_row(frame, 2, "Apple Store")
        _insert_row(frame, 3, "Mango Cafe")

        frame.sort_transactions()

        ordered_descriptions = [
            frame.tree.item(item, "values")[4]
            for item in frame.tree.get_children()
        ]
        assert ordered_descriptions == ["Apple Store", "Mango Cafe", "Zebra Supplies"]

    def test_sort_transactions_forces_ascending_even_if_already_descending(self):
        frame = _make_frame_with_tree()
        _insert_row(frame, 1, "Zebra Supplies")
        _insert_row(frame, 2, "Apple Store")

        # Simulate the description column already being sorted descending
        # (e.g. from a prior header click) - "Sort A-Z" must still force
        # ascending, not toggle back to descending.
        frame.sort_column_name = "description"
        frame.sort_reverse = True

        frame.sort_transactions()

        ordered_descriptions = [
            frame.tree.item(item, "values")[4]
            for item in frame.tree.get_children()
        ]
        assert ordered_descriptions == ["Apple Store", "Zebra Supplies"]
        assert frame.sort_reverse is False
