"""Backward-compatible re-export. Classes split into individual modules."""

from utils.help_content import HelpContent
from utils.help_tooltips import HelpTooltipManager
from utils.help_dialogs import HelpDialog, HelpCenter
from utils.help_tour import GuidedTour
from utils.help_menu import HelpMenuManager
from utils.help_search import HelpSearchEngine
from utils.help_faq import (
    FAQ_ENTRIES,
    TROUBLESHOOTING_GUIDES,
    get_faq_topics,
    get_faq_entries,
    get_troubleshooting_guides,
    get_troubleshooting_guide,
)
from utils.help_getting_started import (
    GETTING_STARTED_GUIDE,
    get_getting_started_sections,
    get_getting_started_content,
)

__all__ = [
    "HelpContent",
    "HelpTooltipManager",
    "HelpDialog",
    "HelpCenter",
    "GuidedTour",
    "HelpMenuManager",
    "HelpSearchEngine",
    "FAQ_ENTRIES",
    "TROUBLESHOOTING_GUIDES",
    "get_faq_topics",
    "get_faq_entries",
    "get_troubleshooting_guides",
    "get_troubleshooting_guide",
    "GETTING_STARTED_GUIDE",
    "get_getting_started_sections",
    "get_getting_started_content",
]

# Global help manager instance
help_manager = HelpTooltipManager()
