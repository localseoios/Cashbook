#!/usr/bin/env python3
"""Tooltip management for the Cashbook help system."""

import logging
import os

from PIL import Image, ImageTk

from utils.tooltip_utils import SafeToolTip

logger = logging.getLogger(__name__)


class HelpTooltipManager:
    """Manages help-aware tooltips throughout the application."""

    def __init__(self):
        self.help_icon = None
        self.tooltips = {}

    def _ensure_icon(self):
        """Lazy-load the help icon (requires a Tk root to exist)."""
        if self.help_icon is not None:
            return
        try:
            import tkinter as tk
            if not tk._default_root:
                return
            icon_path = os.path.join("resources", "Help", "icons8-help-48.png")
            if os.path.exists(icon_path):
                image = Image.open(icon_path)
                image = image.resize((16, 16), Image.Resampling.LANCZOS)
                self.help_icon = ImageTk.PhotoImage(image)
        except Exception:
            pass

    def add_help_tooltip(self, widget, help_text: str, context: str = None):
        """Add a help tooltip to a widget with optional F1 context link."""
        try:
            widget_id = id(widget)
            if widget_id in self.tooltips:
                return

            tooltip_text = help_text
            if context:
                tooltip_text += f"\n\nPress F1 for detailed help about {context}"

            from model.application_settings import SettingsManager
            if not SettingsManager().should_show_tooltips():
                return

            tooltip = SafeToolTip(
                widget,
                text=tooltip_text,
                delay=750,
                wraplength=300,
                bootstyle="info",
            )
            self.tooltips[widget_id] = tooltip

            # Bind F1 for context help (once per widget)
            if context and not hasattr(widget, '_help_context_bound'):
                widget.bind("<F1>", lambda _e, ctx=context: self.show_context_help(ctx))
                widget._help_context_bound = True

        except Exception as e:
            logger.error("Error adding tooltip: %s", e)

    def add_button_help(self, button, help_text: str, context: str = None):
        """Add help tooltip specifically for buttons."""
        self.add_help_tooltip(button, help_text, context)

    def show_context_help(self, context: str):
        """Show context-sensitive help via the Help Center."""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id=context)
        except Exception:
            # Fall back to legacy dialog if HelpCenter unavailable
            try:
                from utils.help_dialogs import HelpDialog
                from utils.help_content import HelpContent
                articles = getattr(HelpContent, 'HELP_ARTICLES', {})
                article = articles.get(context)
                if article:
                    HelpDialog.show_context_help(context, article)
            except Exception as e:
                logger.error("Error showing context help: %s", e)

    def remove_tooltip(self, widget):
        """Remove tooltip from a widget and clean up bindings."""
        widget_id = id(widget)
        tip = self.tooltips.pop(widget_id, None)
        if tip:
            tip._cleanup()
