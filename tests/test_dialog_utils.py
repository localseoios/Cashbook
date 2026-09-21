"""Regression tests for issue #499: create_modal_dialog() didn't clamp the
requested width/height to the usable screen size, so a dialog taller/wider
than the display could be placed with a negative x/y - pushing content
(often the button row, since it's pinned to the bottom) off-screen.
"""
import tkinter as tk

import pytest

from utils.dialog_utils import create_modal_dialog, ensure_dialog_fits_content


@pytest.mark.ui
def test_normal_sized_dialog_is_unaffected(tk_root):
    """A dialog well within the screen shouldn't be resized or repositioned."""
    dialog = create_modal_dialog(tk_root, "Test", 400, 300)
    try:
        dialog.update_idletasks()
        assert dialog.winfo_width() == 400
        assert dialog.winfo_height() == 300
        assert dialog.winfo_x() >= 0
        assert dialog.winfo_y() >= 0
    finally:
        dialog.destroy()


@pytest.mark.ui
def test_oversized_dialog_is_clamped_to_screen(tk_root):
    """A dialog requested larger than the screen must be clamped, not
    placed with negative x/y."""
    sw = tk_root.winfo_screenwidth()
    sh = tk_root.winfo_screenheight()

    dialog = create_modal_dialog(tk_root, "Test", sw * 3, sh * 3)
    try:
        dialog.update_idletasks()
        assert dialog.winfo_width() <= int(sw * 0.9)
        assert dialog.winfo_height() <= int(sh * 0.9)
        assert dialog.winfo_x() >= 0
        assert dialog.winfo_y() >= 0
    finally:
        dialog.destroy()


@pytest.mark.ui
def test_dialog_taller_than_screen_keeps_button_row_reachable(tk_root):
    """Regression for the exact reported symptom: a dialog height close to
    or above the usable screen height must not push y negative."""
    sh = tk_root.winfo_screenheight()

    dialog = create_modal_dialog(tk_root, "Test", 600, sh + 200)
    try:
        dialog.update_idletasks()
        assert dialog.winfo_y() >= 0
        assert dialog.winfo_height() <= int(sh * 0.9)
    finally:
        dialog.destroy()


@pytest.mark.ui
def test_grab_is_deferred_until_after_caller_builds_content(tk_root):
    """Regression: create_modal_dialog() used to call grab_set() on the
    empty window before the caller adds any content. On macOS, grabbing
    input before widgets exist and have been painted is a known Tk timing
    bug - widgets the caller adds afterward (typically a button row, built
    last) can end up painted with a background but no visible text until
    the user interacts with the window. The grab must not be active the
    instant create_modal_dialog() returns, only once the event loop has
    had a chance to run (i.e. after the caller's own widget-creation code
    has finished)."""
    dialog = create_modal_dialog(tk_root, "Test", 400, 300)
    try:
        # Simulate the caller building its content synchronously, exactly
        # as every real dialog's create_form() does before wait_window().
        import tkinter as tk
        tk.Button(dialog, text="Cancel").pack()

        assert dialog.grab_current() is not dialog, (
            "grab_set() must not fire before the caller has built the "
            "dialog's content")

        # Let the event loop process the deferred after_idle callback.
        dialog.update()

        assert dialog.grab_current() is dialog
    finally:
        dialog.grab_release()
        dialog.destroy()


@pytest.mark.ui
class TestEnsureDialogFitsContent:
    """Regression: a dialog with a hand-estimated fixed height (e.g.
    CompanyWizardDialog's Create New Company form) could be shorter than
    its actual content on some systems, silently clipping the bottom of
    the window - most visibly, a button row losing its label text since
    it's vertically centered in the clipped-off part. This is what
    ensure_dialog_fits_content() fixes: measure the real required height
    after content is built and grow the window if it falls short.
    """

    def test_grows_the_dialog_when_content_needs_more_height(self, tk_root):
        dialog = create_modal_dialog(tk_root, "Test", 300, 100)
        try:
            # Content far taller than the requested 100px height.
            for _ in range(20):
                tk.Label(dialog, text="row", height=1).pack()
            dialog.update_idletasks()

            ensure_dialog_fits_content(dialog)

            assert dialog.winfo_height() >= dialog.winfo_reqheight()
            assert dialog.winfo_height() > 100
        finally:
            dialog.destroy()

    def test_leaves_dialog_unchanged_when_content_already_fits(self, tk_root):
        dialog = create_modal_dialog(tk_root, "Test", 300, 400)
        try:
            tk.Label(dialog, text="one row").pack()
            dialog.update_idletasks()
            height_before = dialog.winfo_height()

            ensure_dialog_fits_content(dialog)

            assert dialog.winfo_height() == height_before
        finally:
            dialog.destroy()

    def test_clamps_growth_to_the_screen_height(self, tk_root):
        dialog = create_modal_dialog(tk_root, "Test", 300, 50)
        try:
            screen_height = dialog.winfo_screenheight()
            # A single widget taller than the whole screen.
            tk.Frame(dialog, height=screen_height * 2, width=10).pack()
            dialog.update_idletasks()

            ensure_dialog_fits_content(dialog)

            assert dialog.winfo_height() <= int(screen_height * 0.9)
        finally:
            dialog.destroy()
