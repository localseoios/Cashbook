"""Regression tests for issue #499: create_modal_dialog() didn't clamp the
requested width/height to the usable screen size, so a dialog taller/wider
than the display could be placed with a negative x/y - pushing content
(often the button row, since it's pinned to the bottom) off-screen.
"""
import pytest

from utils.dialog_utils import create_modal_dialog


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
