"""Regression test for issue #525: SimpleSplitDialog's show_autocomplete/
hide_autocomplete overrides released and re-acquired the modal dialog
grab on every popup show/hide - including every keystroke that empties
the category field while backspacing to retype, which can cycle
grab_release()/grab_set() rapidly enough to strand keyboard focus.

Fix: hide_autocomplete() debounces the re-grab via after(), and
show_autocomplete() cancels a still-pending re-grab instead of releasing
an already-released grab again.
"""
from unittest import mock

import pytest

from view.simple_split_dialog import SimpleSplitDialog


def _make_dialog():
    dlg = SimpleSplitDialog.__new__(SimpleSplitDialog)
    dlg.dialog = mock.Mock()
    dlg.dialog.winfo_exists.return_value = True
    dlg.dialog.after.return_value = "after_id_1"
    return dlg


@pytest.mark.unit
class TestGrabDebounce:
    def test_hide_autocomplete_does_not_regrab_immediately(self):
        dlg = _make_dialog()
        with mock.patch.object(SimpleSplitDialog.__mro__[1], 'hide_autocomplete'):
            SimpleSplitDialog.hide_autocomplete(dlg)

        dlg.dialog.grab_set.assert_not_called()
        dlg.dialog.after.assert_called_once()

    def test_show_autocomplete_cancels_pending_regrab_instead_of_releasing_again(self):
        dlg = _make_dialog()
        dlg._regrab_after_id = "after_id_1"

        with mock.patch.object(SimpleSplitDialog.__mro__[1], 'show_autocomplete'):
            SimpleSplitDialog.show_autocomplete(dlg, [], mock.Mock())

        dlg.dialog.after_cancel.assert_called_once_with("after_id_1")
        dlg.dialog.grab_release.assert_not_called()
        assert dlg._regrab_after_id is None

    def test_show_autocomplete_releases_grab_when_no_pending_regrab(self):
        dlg = _make_dialog()
        dlg._regrab_after_id = None

        with mock.patch.object(SimpleSplitDialog.__mro__[1], 'show_autocomplete'):
            SimpleSplitDialog.show_autocomplete(dlg, [], mock.Mock())

        dlg.dialog.grab_release.assert_called_once()
        dlg.dialog.after_cancel.assert_not_called()

    def test_rapid_hide_show_cycle_only_touches_grab_once(self):
        """The core regression: an initial popup open (release), then a
        quick clear-and-retype (hide, then show again) must not call
        grab_set() at all, and must not call grab_release() a second
        time - the pending re-grab from the hide is simply cancelled."""
        dlg = _make_dialog()
        with mock.patch.object(SimpleSplitDialog.__mro__[1], 'hide_autocomplete'), \
             mock.patch.object(SimpleSplitDialog.__mro__[1], 'show_autocomplete'):
            SimpleSplitDialog.show_autocomplete(dlg, [], mock.Mock())  # popup opens
            SimpleSplitDialog.hide_autocomplete(dlg)   # field went empty
            SimpleSplitDialog.show_autocomplete(dlg, [], mock.Mock())  # typed again

        dlg.dialog.grab_set.assert_not_called()
        dlg.dialog.grab_release.assert_called_once()  # only the original release
