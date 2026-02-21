"""
Shared tooltip utility.

Provides a single helper that respects the user's tooltip preference.
"""
from ttkbootstrap.tooltip import ToolTip
from model.application_settings import SettingsManager


def add_tooltip(widget, text):
    """Add a tooltip to a widget if tooltips are enabled in settings."""
    if SettingsManager().should_show_tooltips():
        ToolTip(widget, text=text)
