"""
Getting Started Guide - Quick start content for new users
Provides step-by-step guide for first-time setup and basic workflows.
"""
import logging

logger = logging.getLogger(__name__)


# Getting started guide content - populated in content tasks
GETTING_STARTED_GUIDE = {}


def get_getting_started_sections():
    """Get ordered list of getting started section IDs."""
    return list(GETTING_STARTED_GUIDE.keys())


def get_getting_started_content(section_id=None):
    """
    Get getting started guide content.

    Args:
        section_id: Optional specific section to retrieve.
                    If None, returns all sections.
    """
    if section_id:
        return GETTING_STARTED_GUIDE.get(section_id)
    return GETTING_STARTED_GUIDE
