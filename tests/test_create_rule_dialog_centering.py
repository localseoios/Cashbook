"""Regression test: show_create_rule_dialog() (the "Create Rule from
Reference" context-menu action on the Company Dashboard's transaction
table) hand-rolled its own tk.Toplevel() + .geometry("500x500") with no
x/y offset, instead of using the shared create_modal_dialog() utility
every other dialog in the app uses. A geometry string with no offset
leaves window placement entirely up to the window manager, which
typically lands it in a corner instead of centered on screen.
"""
from unittest import mock

import pytest

from view.company_frame import CompanyFrame


@pytest.mark.ui
class TestCreateRuleDialogCentering:
    @mock.patch("view.company_frame.create_modal_dialog")
    def test_uses_shared_centering_utility_not_a_manual_toplevel(self, mock_create_modal, tk_root):
        # create_modal_dialog is the very first thing show_create_rule_dialog
        # does, so aborting right after it's called (already recorded by the
        # mock at that point) proves this fix without needing the rest of
        # that method's own, unrelated widget construction to actually run -
        # some of it would be the first-ever use of a given ttkbootstrap
        # widget/style combo in the whole test suite, which risks the same
        # pre-existing "style master already destroyed" fragility deep into
        # a full suite run (see the smart-categorization placeholder test,
        # fixed the same way for the same underlying reason).
        mock_create_modal.side_effect = RuntimeError("stop-after-create-modal-dialog")

        with pytest.raises(RuntimeError, match="stop-after-create-modal-dialog"):
            CompanyFrame.show_create_rule_dialog(tk_root, "Some Pattern", "Category", "Description")

        mock_create_modal.assert_called_once_with(
            tk_root, "Create Transaction Rule", 500, 500)
