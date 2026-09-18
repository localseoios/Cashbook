"""Regression test for the journal entry account field (issue #409).

The account combobox on each journal entry line had no state="readonly",
so a user could type arbitrary free text into it. validate_form() only
checked `if not account: continue` (never checked membership in
self.account_map), so a line with bogus account text was counted toward
valid_lines/debit_total/credit_total and the balance check passed - but
_get_lines_data() then silently dropped that same line, since it does
check membership. The entry actually saved could end up unbalanced or
with fewer than 2 lines despite the form reporting successful validation.

Exercises add_journal_line() directly via a minimally-constructed instance
(bypassing __init__/create_widgets(), which also builds an unrelated
ttkbootstrap round-toggle Checkbutton elsewhere in the form - a widget
style ttkbootstrap has trouble rebuilding cleanly across the repeated
Tk-root create/destroy cycles multiple test files produce; add_journal_line
itself doesn't touch that widget at all).
"""

import tkinter as tk
import tkinter.ttk as ttk

import pytest

from view.journal_entry_frame import JournalEntryFrame


def _find_account_combo(line_frame):
    for widget in line_frame.winfo_children():
        if isinstance(widget, ttk.Combobox):
            return widget
    return None


def _make_bare_frame(tk_root):
    frame = JournalEntryFrame.__new__(JournalEntryFrame)
    frame.next_line_id = 1
    frame.entry_lines = []
    frame.account_display_list = ["1000 - Cash"]
    frame.category_names = ["None"]
    frame.lines_container = ttk.Frame(tk_root)
    frame.canvas = tk.Canvas(tk_root)
    # update_totals() (wired via trace_add on debit/credit vars) needs these.
    frame.currency_symbol = "$"
    frame.debit_total_var = tk.StringVar()
    frame.credit_total_var = tk.StringVar()
    frame.difference_var = tk.StringVar()
    frame.status_var = tk.StringVar()
    frame.balance_indicator = ttk.Label(tk_root)
    return frame


@pytest.mark.ui
class TestJournalEntryAccountFieldIsReadonly:
    def test_account_combobox_is_readonly(self, tk_root):
        frame = _make_bare_frame(tk_root)
        frame.add_journal_line()

        assert frame.entry_lines, "Expected add_journal_line() to create a line"
        combo = _find_account_combo(frame.entry_lines[0]["frame"])
        assert combo is not None, "Expected an account Combobox on the line"
        assert str(combo.cget("state")) == "readonly"


@pytest.mark.ui
class TestDebitCreditMutualExclusion:
    """Regression for #410: _handle_debit_credit_exclusion was a no-op
    despite being wired via trace_add on both debit and credit vars to
    enforce "only debit or credit, not both" - entering a value in one
    field never cleared the other, so users only found out they'd
    entered both at save time via the validation error."""

    def test_entering_debit_clears_existing_credit(self, tk_root):
        frame = _make_bare_frame(tk_root)
        frame.add_journal_line()
        line = frame.entry_lines[0]

        line["credit_var"].set("50.00")
        line["debit_var"].set("100.00")

        assert line["debit_var"].get() == "100.00"
        assert line["credit_var"].get() == ""

    def test_entering_credit_clears_existing_debit(self, tk_root):
        frame = _make_bare_frame(tk_root)
        frame.add_journal_line()
        line = frame.entry_lines[0]

        line["debit_var"].set("100.00")
        line["credit_var"].set("50.00")

        assert line["credit_var"].get() == "50.00"
        assert line["debit_var"].get() == ""
