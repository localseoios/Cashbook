"""
Shared tooltip utility with lifecycle management.

Wraps ttkbootstrap's ToolTip to fix the orphaned-tooltip bug: when a widget
is destroyed without a <Leave> event (e.g., view switch, frame disposal),
the tooltip Toplevel window stays on screen forever.  SafeToolTip binds
<Destroy> on the host widget so the tooltip is always cleaned up.
"""
import logging
import tkinter as tk

from ttkbootstrap.tooltip import ToolTip

from model.application_settings import SettingsManager

logger = logging.getLogger(__name__)

# Global registry: widget id -> SafeToolTip instance
_active_tooltips: dict = {}


class SafeToolTip(ToolTip):
    """ToolTip subclass that auto-destroys when its widget is destroyed."""

    def __init__(self, widget, **kwargs):
        # Remove any existing tooltip on this widget first
        _remove_existing(widget)

        super().__init__(widget, **kwargs)

        # Track in global registry
        _active_tooltips[id(widget)] = self

        # Bind <Destroy> so the tooltip is cleaned up when the widget dies.
        # Use a unique binding tag to avoid clobbering other <Destroy> handlers.
        self._destroy_binding = widget.bind(
            "<Destroy>", self._on_widget_destroy, add="+"
        )

    def _on_widget_destroy(self, event=None):
        """Called when the host widget is destroyed."""
        # Only react if *our* widget is the one being destroyed
        # (child widgets also fire <Destroy> on the parent)
        if event and event.widget is not self.widget:
            return
        self._cleanup()

    def _cleanup(self):
        """Unconditionally tear down the tooltip."""
        try:
            self.unschedule()
        except Exception:
            pass
        try:
            self.hide_tip()
        except Exception:
            pass
        # Remove from registry
        wid = id(self.widget)
        _active_tooltips.pop(wid, None)

    def hide_tip(self, *_):
        """Override to guard against already-destroyed toplevel."""
        if self.toplevel:
            try:
                self.toplevel.destroy()
            except tk.TclError:
                pass
            self.toplevel = None

    def leave(self, event=None):
        """Override to guard against widget-already-destroyed."""
        try:
            self.unschedule()
            self.hide_tip()
        except tk.TclError:
            pass

    def show_tip(self, *_):
        """Override to guard against widget-already-destroyed."""
        try:
            if not self.widget.winfo_exists():
                self._cleanup()
                return
        except tk.TclError:
            self._cleanup()
            return
        super().show_tip(*_)


def _remove_existing(widget):
    """Remove a previous SafeToolTip from a widget, if any."""
    wid = id(widget)
    existing = _active_tooltips.pop(wid, None)
    if existing:
        existing._cleanup()


def add_tooltip(widget, text):
    """Add a tooltip to a widget if tooltips are enabled in settings."""
    if SettingsManager().should_show_tooltips():
        SafeToolTip(widget, text=text)


def cleanup_all_tooltips():
    """Destroy every tracked tooltip.  Call during view switches or shutdown."""
    for tip in list(_active_tooltips.values()):
        tip._cleanup()
    _active_tooltips.clear()


def cleanup_orphaned_tooltips():
    """Find and destroy tooltips whose widgets no longer exist."""
    orphaned = []
    for wid, tip in list(_active_tooltips.items()):
        try:
            if not tip.widget.winfo_exists():
                orphaned.append(wid)
        except (tk.TclError, AttributeError):
            orphaned.append(wid)
    for wid in orphaned:
        tip = _active_tooltips.pop(wid, None)
        if tip:
            tip._cleanup()
