"""Backward-compatible re-export. Classes split into individual modules."""

from utils.help_content import HelpContent
from utils.help_tooltips import HelpTooltipManager
from utils.help_dialogs import HelpDialog
from utils.help_tour import GuidedTour
from utils.help_menu import HelpMenuManager

__all__ = ["HelpContent", "HelpTooltipManager", "HelpDialog", "GuidedTour", "HelpMenuManager"]

# Global help manager instance
help_manager = HelpTooltipManager()
