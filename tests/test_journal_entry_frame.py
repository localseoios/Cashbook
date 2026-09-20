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

from datetime import datetime
from unittest import mock

import tkinter as tk
import tkinter.ttk as ttk

import pytest

from model.account import Account
from model.category import Category
from model.journal_entry import JournalEntry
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


class _StubDatePicker:
    def get_date(self):
        return datetime.now()


def _make_editable_frame(tk_root, db_path, edit_entry_id):
    """A JournalEntryFrame in 'edit' mode with just enough real state
    for _save_form_changes()/_update_entry()/_post_entry() to run,
    without the full ttkbootstrap-heavy __init__/create_widgets()."""
    frame = JournalEntryFrame.__new__(JournalEntryFrame)
    frame.db_path = db_path
    frame.edit_entry_id = edit_entry_id
    frame.journal_entry_model = JournalEntry(db_path)
    frame.account_model = Account(db_path)
    frame.category_model = Category(db_path)
    frame.currency_symbol = "$"
    frame._load_accounts()
    frame._load_categories()
    frame.date_picker = _StubDatePicker()
    frame.description_var = tk.StringVar(value="Test Entry")
    frame.reference_var = tk.StringVar(value="")
    frame.memo_var = tk.StringVar(value="")
    frame.status_var = tk.StringVar()
    frame.status_badge = ttk.Label(tk_root)
    frame.entry_lines = []
    return frame


def _add_line(frame, account_display, debit=0.0, credit=0.0):
    frame.entry_lines.append({
        "account_var": tk.StringVar(value=account_display),
        "debit_var": tk.StringVar(value=f"{debit:.2f}" if debit else ""),
        "credit_var": tk.StringVar(value=f"{credit:.2f}" if credit else ""),
        "category_var": tk.StringVar(value="None"),
        "description_var": tk.StringVar(value=""),
    })


@pytest.mark.ui
class TestPostEntrySavesFormFirst:
    """Regression for #411: _post_entry() posted self.edit_entry_id
    straight from the database without saving in-progress form edits
    first - editing lines then clicking Post Entry (instead of Update
    Entry first) posted the old saved data and silently discarded the
    user's edits."""

    def test_post_entry_saves_edited_amounts_before_posting(self, tk_root, company_db):
        account_model = Account(company_db)
        cash_id = account_model.create_account(
            name="Cash", account_type="Asset", currency="USD",
            opening_balance=0.0, classification="Asset",
        )
        revenue_id = account_model.create_account(
            name="Revenue", account_type="Revenue", currency="USD",
            opening_balance=0.0, classification="Revenue",
        )

        je = JournalEntry(company_db)
        entry_id = je.create_journal_entry(
            date="2026-01-01",
            description="Original entry",
            lines=[
                {"account_id": cash_id, "debit_amount": 100.0, "credit_amount": 0.0},
                {"account_id": revenue_id, "debit_amount": 0.0, "credit_amount": 100.0},
            ],
            status=JournalEntry.STATUS_DRAFT,
        )

        frame = _make_editable_frame(tk_root, company_db, entry_id)
        cash_display = next(d for d in frame.account_display_list if "Cash" in d)
        revenue_display = next(d for d in frame.account_display_list if "Revenue" in d)
        # User edits the amount from 100 to 250 in the form, then clicks
        # Post Entry directly (not Update Entry first).
        _add_line(frame, cash_display, debit=250.0)
        _add_line(frame, revenue_display, credit=250.0)

        with mock.patch("view.journal_entry_frame.messagebox.showinfo"):
            frame._post_entry()

        posted = je.get_journal_entry(entry_id)
        assert posted["status"] == JournalEntry.STATUS_POSTED
        assert posted["total_debits"] == 250.0
        assert posted["total_credits"] == 250.0

    def test_post_entry_aborts_if_edited_form_is_unbalanced(self, tk_root, company_db):
        """Posting must not silently post the old data when the current
        form fails validation - it must fail loudly instead."""
        account_model = Account(company_db)
        cash_id = account_model.create_account(
            name="Cash", account_type="Asset", currency="USD",
            opening_balance=0.0, classification="Asset",
        )
        revenue_id = account_model.create_account(
            name="Revenue", account_type="Revenue", currency="USD",
            opening_balance=0.0, classification="Revenue",
        )

        je = JournalEntry(company_db)
        entry_id = je.create_journal_entry(
            date="2026-01-01",
            description="Original entry",
            lines=[
                {"account_id": cash_id, "debit_amount": 100.0, "credit_amount": 0.0},
                {"account_id": revenue_id, "debit_amount": 0.0, "credit_amount": 100.0},
            ],
            status=JournalEntry.STATUS_DRAFT,
        )

        frame = _make_editable_frame(tk_root, company_db, entry_id)
        cash_display = next(d for d in frame.account_display_list if "Cash" in d)
        revenue_display = next(d for d in frame.account_display_list if "Revenue" in d)
        # Edited into an unbalanced state.
        _add_line(frame, cash_display, debit=250.0)
        _add_line(frame, revenue_display, credit=100.0)

        with mock.patch("view.journal_entry_frame.messagebox.showerror"):
            frame._post_entry()

        still_draft = je.get_journal_entry(entry_id)
        assert still_draft["status"] == JournalEntry.STATUS_DRAFT
        assert still_draft["total_debits"] == 100.0
