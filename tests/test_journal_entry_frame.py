"""Regression test for the journal entry account field (issue #409).

The account combobox on each journal entry line had no state="readonly",
so a user could type arbitrary free text into it. validate_form() only
checked `if not account: continue` (never checked membership in
self.account_map), so a line with bogus account text was counted toward
valid_lines/debit_total/credit_total and the balance check passed - but
_get_lines_data() then silently dropped that same line, since it does
check membership. The entry actually saved could end up unbalanced or
with fewer than 2 lines despite the form reporting successful validation.
"""

import tkinter.ttk as ttk

import pytest

from model.account import Account
from view.journal_entry_frame import JournalEntryFrame


def _find_account_combo(line_frame):
    for widget in line_frame.winfo_children():
        if isinstance(widget, ttk.Combobox):
            return widget
    return None


@pytest.mark.ui
class TestJournalEntryAccountFieldIsReadonly:
    def test_account_combobox_is_readonly(self, tk_root, company_db):
        account_model = Account(company_db)
        account_model.create_account(
            name="Cash", account_type="Asset", currency="USD",
            opening_balance=0.0, classification="Asset",
        )

        frame = JournalEntryFrame(tk_root, "Test Co", company_db, lambda: None)

        assert frame.entry_lines, "Expected at least one entry line to be created"
        for line in frame.entry_lines:
            combo = _find_account_combo(line["frame"])
            assert combo is not None, "Expected an account Combobox on the line"
            assert str(combo.cget("state")) == "readonly"
