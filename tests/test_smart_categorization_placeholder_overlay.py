"""Regression test: the "Type to search categories..." placeholder overlay
sat at a fixed x-offset with only relheight set (no relwidth), covering just
a left-anchored strip of the entry. That left part of the entry's own
border/focus-ring exposed on the right (not covered by the placeholder) but
not on the left visually looked like the placeholder was misaligned with
and colliding with the entry's border, instead of reading as native
placeholder text. Fix: the placeholder now covers the entry's full area
(relwidth=1.0, relheight=1.0 from x=0, y=0), with left inset handled by the
label's own `padding` instead of a guessed x-offset into the entry.

The placeholder logic was extracted into its own
_setup_category_placeholder() method (previously inline in create_widgets())
specifically so it's testable against just an Entry, without needing to
build the whole frame's Progressbar/Checkbutton/etc tree - constructing
those elsewhere in create_widgets() is the first real use of several
ttkbootstrap widget types anywhere in this test suite, which triggers a
one-time lazy style bootstrap against a process-global Style singleton
that, deep into a full suite run, may already be bound to some other,
unrelated test's already-destroyed root. That's a pre-existing
ttkbootstrap/test-suite fragility unrelated to this fix.
"""
import tkinter as tk

import pytest

from view.smart_categorization_frame import SmartCategorizationFrame


def _make_frame_with_placeholder(tk_root):
    frame = SmartCategorizationFrame.__new__(SmartCategorizationFrame)
    frame.category_var = tk.StringVar(master=tk_root)
    frame.category_combo = tk.Entry(tk_root)
    frame.category_combo.pack()
    SmartCategorizationFrame._setup_category_placeholder(frame)
    return frame


@pytest.mark.ui
def test_placeholder_covers_entrys_full_area(tk_root):
    frame = _make_frame_with_placeholder(tk_root)
    try:
        info = frame._category_placeholder.place_info()
        assert float(info["relwidth"]) == 1.0
        assert float(info["relheight"]) == 1.0
        assert int(info["x"]) == 0
        assert int(info["y"]) == 0
    finally:
        frame.category_combo.destroy()


@pytest.mark.ui
def test_placeholder_still_covers_full_area_after_being_cleared(tk_root):
    """Typing then clearing the field must restore the same full-coverage
    geometry, not the old left-anchored strip."""
    frame = _make_frame_with_placeholder(tk_root)
    try:
        frame.category_var.set("Bank Fees")
        assert not frame._category_placeholder.winfo_ismapped()

        frame.category_var.set("")
        info = frame._category_placeholder.place_info()
        assert float(info["relwidth"]) == 1.0
        assert float(info["relheight"]) == 1.0
    finally:
        frame.category_combo.destroy()
