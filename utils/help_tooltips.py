#!/usr/bin/env python3
"""Tooltip management for the Cashbook help system."""

import logging
import os

from PIL import Image, ImageTk
from ttkbootstrap.tooltip import ToolTip

from utils.help_content import HelpContent

logger = logging.getLogger(__name__)


class HelpTooltipManager:
    """Manages tooltips throughout the application"""

    def __init__(self):
        self.help_icon = None
        self.tooltips = {}
        self.load_help_icon()

    def load_help_icon(self):
        """Load the help icon for tooltips"""
        try:
            # Check if we have a root window before creating images
            import tkinter as tk
            if not tk._default_root:
                # No root window yet, skip icon loading
                return

            icon_path = os.path.join("resources", "Help", "icons8-help-48.png")
            if os.path.exists(icon_path):
                image = Image.open(icon_path)
                image = image.resize((16, 16), Image.Resampling.LANCZOS)
                self.help_icon = ImageTk.PhotoImage(image)
        except Exception as e:
            # Silently skip icon loading if there's an issue
            pass

    def add_help_tooltip(self, widget, help_text: str, context: str = None):
        """Add a help tooltip to a widget"""
        try:
            # Check if widget already has tooltip to prevent duplicates
            widget_id = id(widget)
            if widget_id in self.tooltips:
                return

            # Create enhanced tooltip with help icon
            tooltip_text = f"\U0001f4a1 {help_text}"
            if context:
                tooltip_text += f"\n\n\U0001f517 Press F1 for detailed help about {context}"

            tooltip = ToolTip(
                widget,
                text=tooltip_text,
                delay=750,  # Slightly longer delay to reduce lag
                wraplength=300,
                bootstyle="info"
            )

            self.tooltips[widget_id] = tooltip

            # Add context help binding (only once)
            if context and not hasattr(widget, '_help_context_bound'):
                widget.bind("<F1>", lambda e: self.show_context_help(context))
                widget._help_context_bound = True

        except Exception as e:
            logger.error(f"Error adding tooltip: {e}")

    def add_button_help(self, button, help_text: str, context: str = None):
        """Add help tooltip specifically for buttons"""
        self.add_help_tooltip(button, help_text, context)

        # Add visual help indicator for important buttons
        if self.help_icon and hasattr(button, 'configure'):
            try:
                # Store original text
                original_text = button.cget('text')
                # Add help indicator to button text
                if not original_text.endswith(' ?'):
                    button.configure(text=f"{original_text}")
            except Exception:
                pass

    def show_context_help(self, context: str):
        """Show context-sensitive help dialog"""
        from utils.help_dialogs import HelpDialog
        help_content = HelpContent.CONTEXT_HELP.get(context)
        if help_content:
            HelpDialog.show_context_help(context, help_content)

    def remove_tooltip(self, widget):
        """Remove tooltip from a widget"""
        widget_id = id(widget)
        if widget_id in self.tooltips:
            del self.tooltips[widget_id]
