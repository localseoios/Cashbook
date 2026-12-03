"""Regression tests for the Company Dashboard sort/type-edit fixes:

- #514: inline Type edit left Income/Expense/Balance columns stale on
  screen (narrow single-cell patch didn't account for the amount moving
  columns or every subsequent row's running balance changing).
- #515: descending sort on Income/Expense put zero-value rows at the
  TOP instead of the bottom (the tuple-reverse bug).
- #516: the Balance header should warn when sorted by anything but Date,
  since the running total is only meaningful in chronological order.
- #517: ID/Type/GST columns were not sortable at all.
- #518: sort indicator should be a compact arrow glyph, not " (ASC)"/
  " (DESC)" text.
"""
from unittest import mock

import pytest

from view.company_frame import CompanyFrame


class _FakeTree:
    """Minimal ttk.Treeview stand-in supporting what sort_column() and
    _update_sort_indicators() need."""

    def __init__(self, rows):
        # rows: list of value-tuples, id order matches insertion order
        self._rows = {str(i): list(values) for i, values in enumerate(rows)}
        self._order = [str(i) for i in range(len(rows))]
        self._tags = {k: () for k in self._rows}
        self._headings = {}

    def get_children(self):
        return list(self._order)

    def item(self, item_id, key=None, values=None, tags=None):
        if values is not None:
            self._rows[item_id] = list(values)
            return
        if tags is not None:
            self._tags[item_id] = tags
            return
        if key == "values":
            return tuple(self._rows[item_id])
        return {"values": tuple(self._rows[item_id]), "tags": self._tags[item_id]}

    def move(self, item_id, parent, index):
        self._order.remove(item_id)
        self._order.insert(index, item_id)

    def selection(self):
        return []

    def see(self, item_id):
        pass

    def heading(self, col, text=None, **kwargs):
        if text is not None:
            self._headings[col] = text
        return {"text": self._headings.get(col, "")}


def _make_frame(rows):
    frame = CompanyFrame.__new__(CompanyFrame)
    frame.tree = _FakeTree(rows)
    frame.sort_column_name = "date"
    frame.sort_reverse = False
    frame.status_var = mock.Mock()
    return frame


# columns: id, date, type, category, description, income, expense, GST %, GST amount, balance
def _row(id_, date, type_, category, desc, income, expense, gst_rate, balance, gst_amount="NZ$0.00"):
    return (id_, date, type_, category, desc, income, expense, gst_rate, gst_amount, balance)


@pytest.mark.unit
class TestSortZeroValuePlacement:
    def _rows(self):
        return [
            _row("1", "2025-01-01", "income", "Sales", "A", "100.00", "", "15%", "100.00"),
            _row("2", "2025-01-02", "expense", "Uncategorized", "B", "", "", "-", "100.00"),
            _row("3", "2025-01-03", "income", "Sales", "C", "500.00", "", "15%", "600.00"),
        ]

    def test_ascending_income_sort_puts_zero_at_bottom(self):
        frame = _make_frame(self._rows())
        frame.sort_reverse = False
        CompanyFrame.sort_column(frame, "income")

        ordered_ids = [frame.tree.item(i, "values")[0] for i in frame.tree.get_children()]
        assert ordered_ids[-1] == "2"  # the zero-income row is last

    def test_descending_income_sort_still_puts_zero_at_bottom(self):
        """This is the exact regression: before the fix, descending sort
        put the zero row FIRST, not last. Click the column twice, like a
        real user would, to reach descending (sort_column's own toggle
        logic resets sort_reverse to False on the first click of a new
        column, so presetting sort_reverse directly would be overridden)."""
        frame = _make_frame(self._rows())
        CompanyFrame.sort_column(frame, "income")  # 1st click: ascending
        CompanyFrame.sort_column(frame, "income")  # 2nd click: descending

        ordered_ids = [frame.tree.item(i, "values")[0] for i in frame.tree.get_children()]
        assert ordered_ids[-1] == "2", (
            f"Expected the zero-income row last in both directions, got order {ordered_ids}"
        )
        # And the real values are still in descending order among themselves
        assert ordered_ids[0] == "3"  # 500 > 100


@pytest.mark.unit
class TestNewlySortableColumns:
    def _rows(self):
        return [
            _row("3", "2025-01-01", "Expense", "A", "x", "", "10.00", "-", "0.00"),
            _row("1", "2025-01-02", "Income", "B", "y", "20.00", "", "0%", "20.00"),
            _row("2", "2025-01-03", "Expense", "C", "z", "", "5.00", "15%", "15.00"),
        ]

    def test_sort_by_id_is_now_supported(self):
        frame = _make_frame(self._rows())
        CompanyFrame.sort_column(frame, "id")
        ordered_ids = [frame.tree.item(i, "values")[0] for i in frame.tree.get_children()]
        assert ordered_ids == ["1", "2", "3"]

    def test_sort_by_type_is_now_supported(self):
        frame = _make_frame(self._rows())
        CompanyFrame.sort_column(frame, "type")
        ordered_types = [frame.tree.item(i, "values")[2] for i in frame.tree.get_children()]
        assert ordered_types == sorted(ordered_types, key=str.lower)

    def test_sort_by_gst_rate_puts_dash_and_zero_percent_last(self):
        frame = _make_frame(self._rows())
        CompanyFrame.sort_column(frame, "gst_rate")
        ordered_gst = [frame.tree.item(i, "values")[7] for i in frame.tree.get_children()]
        assert ordered_gst[0] == "15%"
        assert ordered_gst[-1] in ("-", "0%")

    def test_sort_by_gst_amount_uses_currency_value(self):
        frame = _make_frame([
            _row("1", "2025-01-01", "Expense", "A", "x", "", "10", "15%", "-10", "NZ$1.30"),
            _row("2", "2025-01-02", "Expense", "B", "y", "", "100", "15%", "-110", "NZ$13.04"),
        ])
        CompanyFrame.sort_column(frame, "gst")
        assert [frame.tree.item(i, "values")[0] for i in frame.tree.get_children()] == ["1", "2"]


@pytest.mark.unit
class TestSortIndicatorText:
    def test_balance_header_warns_when_sorted_by_non_date_column(self):
        frame = _make_frame([_row("1", "2025-01-01", "Income", "A", "x", "10.00", "", "0%", "10.00")])
        frame.sort_column_name = "category"
        frame.sort_reverse = False
        CompanyFrame._update_sort_indicators(frame)
        assert "⚠" in frame.tree.heading("balance")["text"]

    def test_balance_header_is_clean_when_sorted_by_date(self):
        frame = _make_frame([_row("1", "2025-01-01", "Income", "A", "x", "10.00", "", "0%", "10.00")])
        frame.sort_column_name = "date"
        CompanyFrame._update_sort_indicators(frame)
        assert frame.tree.heading("balance")["text"] == "Balance"

    def test_sort_indicator_uses_compact_glyph_not_text_suffix(self):
        frame = _make_frame([_row("1", "2025-01-01", "Income", "A", "x", "10.00", "", "0%", "10.00")])
        frame.sort_column_name = "description"
        frame.sort_reverse = False
        CompanyFrame._update_sort_indicators(frame)
        header_text = frame.tree.heading("description")["text"]
        assert "(ASC)" not in header_text
        assert "▲" in header_text or "▼" in header_text


@pytest.mark.unit
class TestInlineTypeEditRefreshesFully:
    def test_type_update_triggers_full_refresh_not_single_cell_patch(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame.transaction_manager = mock.Mock()
        frame.status_var = mock.Mock()
        frame.editing_item = "1"
        frame._filter_cache_key = "stale"
        frame._filter_cache_data = "stale"
        frame.filter_transactions = mock.Mock()
        frame.update_summary = mock.Mock()

        CompanyFrame._update_type_efficiently(frame, transaction_id=1, new_value="income",
                                               values=("1", "2025-01-01", "expense", "A", "x", "", "10.00", "0%", "10.00"))

        frame.transaction_manager.update_transaction_type.assert_called_once_with(1, "income")
        frame.filter_transactions.assert_called_once()
        frame.update_summary.assert_called_once()
        assert frame._filter_cache_key is None
        assert frame._filter_cache_data is None
