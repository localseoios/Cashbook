"""
Shared dialog creation utilities.

Provides helpers to eliminate boilerplate when creating modal Toplevel dialogs.
"""
import tkinter as tk


def create_modal_dialog(parent, title, width, height, *, resizable=False):
    """Create a screen-centered modal Toplevel dialog.

    Parameters
    ----------
    parent : widget
        Parent window (used for ``transient``).
    title : str
        Dialog window title.
    width, height : int
        Requested dialog dimensions.
    resizable : bool or tuple[bool, bool]
        Whether the dialog can be resized. Pass ``True`` for both axes,
        ``False`` for neither, or a ``(horiz, vert)`` tuple.

    Returns
    -------
    tk.Toplevel
        The configured dialog (not yet populated with content).
    """
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.transient(parent)

    if isinstance(resizable, tuple):
        dialog.resizable(*resizable)
    else:
        dialog.resizable(resizable, resizable)

    # Center on screen
    dialog.update_idletasks()
    sw = dialog.winfo_screenwidth()
    sh = dialog.winfo_screenheight()

    # Clamp the requested size to a safe fraction of the screen so a dialog
    # taller/wider than the display (or a display shorter than the dialog,
    # e.g. a laptop at 1366x768 with a tall dialog) can't be placed with a
    # negative x/y - which pushes content, including the button row, off
    # the visible screen entirely.
    width = min(width, int(sw * 0.9))
    height = min(height, int(sh * 0.9))

    x = max((sw - width) // 2, 0)
    y = max((sh - height) // 2, 0)
    dialog.geometry(f"{width}x{height}+{x}+{y}")

    def _close():
        parent.focus_set()
        dialog.destroy()

    dialog.protocol("WM_DELETE_WINDOW", _close)
    dialog.bind("<Escape>", lambda e: _close())

    # Defer the input grab until after the caller finishes building the
    # dialog's content (labels, entries, buttons, ...), which runs
    # synchronously right after this function returns. Grabbing
    # immediately on an empty window is a known macOS/Tk timing issue:
    # widgets added afterward - notably a button row, always built last -
    # can end up with their background painted but no initial text-paint
    # pass scheduled, appearing as a blank colored rectangle until the
    # user interacts with the window. By the time this fires, the caller's
    # widget-creation code has already run, so the grab no longer races
    # against the dialog's own content.
    dialog.after_idle(dialog.grab_set)

    return dialog
