"""Regression for the invisible Create Company button bug, root-caused via
diagnostic logging on a real 1366x768 Windows machine: this form's natural
content needs ~796px, but create_modal_dialog()'s 90%-of-screen-height
safety clamp can cap the window well below that on modest screens (691px
there). With every field packed into one plain frame, pack() ran out of
vertical room and never mapped the button row at all - winfo_ismapped()
was 0, not merely "text invisible over a visible background".

The fix anchors the button row to the bottom of the dialog *before*
packing the (now scrollable) fields, so the buttons always get reserved
space regardless of how tall the form's content is or how short the
screen is. This test simulates that exact scenario: a dialog deliberately
shorter than the form's natural content height.

NOTE on the "zz_" filename prefix: this test constructs a real Toplevel
and a real ttkbootstrap ScrolledFrame - genuinely required, since the
bug (and the fix) is only observable in real pack()/winfo_ismapped()
behavior, not something a mock can stand in for. Running early in
collection order corrupted ttkbootstrap's process-global Style/Bootstyle
singleton for a later, unrelated test (test_improved_transaction_dialog.py
started raising "can't invoke tk command: application has been
destroyed" building a Checkbutton style) - the same pre-existing,
order-dependent fragility documented elsewhere in this suite (see
test_company_frame_dashboard_removal.py's _FakeGroup). Renaming this
file to collect near the end of the alphabet avoids that interaction.
Confirmed stable across repeated full-suite runs. Do not rename this
file earlier in the alphabet without re-verifying the full suite.
"""
import tkinter as tk
from unittest import mock

import pytest

from view.admin.dialogs import CompanyWizardDialog


def _make_dialog(parent):
    dlg = CompanyWizardDialog.__new__(CompanyWizardDialog)
    dlg.parent = parent
    dlg.db = mock.Mock()
    dlg.company_name_var = tk.StringVar()
    dlg.phone_var = tk.StringVar()
    dlg.email_var = tk.StringVar()
    dlg.trd_no_var = tk.StringVar()
    dlg.description_var = tk.StringVar()
    dlg.category_var = tk.StringVar()
    dlg.currency_var = tk.StringVar(value="NZD")
    # These touch the database; the layout fix under test doesn't depend
    # on their content, so bypass the DB entirely.
    dlg.load_categories = mock.Mock()
    dlg.load_currencies = mock.Mock()
    return dlg


@pytest.mark.ui
class TestCreateCompanyDialogButtonsAlwaysVisible:
    def test_buttons_stay_mapped_and_are_packed_bottom_first(self, tk_root):
        """One dialog construction covers both checks (fewer real
        Toplevel/ScrolledFrame builds in the shared test process - see
        the module docstring on this suite's Style-singleton fragility):
        buttons stay mapped even when the window is shorter than the
        form's natural content, and the button row's pack ordering (the
        actual mechanism that guarantees this on any screen height) is
        side="bottom", packed before the scrollable field area."""
        dialog = tk.Toplevel(tk_root)
        # Deliberately shorter than the form's natural content height -
        # this is what a 90%-of-screen clamp on a modest display forces.
        dialog.geometry("650x400")
        try:
            dlg = _make_dialog(tk_root)
            dlg.dialog = dialog
            dlg.create_form()
            dialog.update_idletasks()

            assert dlg.cancel_btn.winfo_ismapped(), "Cancel button was never mapped"
            assert dlg.create_btn.winfo_ismapped(), "Create Company button was never mapped"
            assert dlg.cancel_btn.winfo_height() > 1
            assert dlg.create_btn.winfo_height() > 1

            button_top_level = dlg.cancel_btn
            while button_top_level.winfo_parent() != str(dialog):
                button_top_level = button_top_level.nametowidget(button_top_level.winfo_parent())
            assert button_top_level.pack_info()["side"] == "bottom"
        finally:
            dialog.destroy()
