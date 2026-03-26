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
    dialog.grab_set()

    if isinstance(resizable, tuple):
        dialog.resizable(*resizable)
    else:
        dialog.resizable(resizable, resizable)

    # Center on screen
    dialog.update_idletasks()
    sw = dialog.winfo_screenwidth()
    sh = dialog.winfo_screenheight()
    x = (sw - width) // 2
    y = (sh - height) // 2
    dialog.geometry(f"{width}x{height}+{x}+{y}")

    def _close():
        parent.focus_set()
        dialog.destroy()

    dialog.protocol("WM_DELETE_WINDOW", _close)
    dialog.bind("<Escape>", lambda e: _close())

    return dialog
