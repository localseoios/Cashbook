"""
Help FAQ & Troubleshooting - Frequently asked questions and diagnostic guides
Provides organized FAQ entries and step-by-step troubleshooting for common issues.
"""
import logging

logger = logging.getLogger(__name__)


# FAQ entries organized by topic
FAQ_ENTRIES = {}

# Troubleshooting guides
TROUBLESHOOTING_GUIDES = {}


def get_faq_topics():
    """Get list of FAQ topic names in display order."""
    return list(FAQ_ENTRIES.keys())


def get_faq_entries(topic=None):
    """
    Get FAQ entries, optionally filtered by topic.

    Returns list of dicts with: question, answer, related_article
    """
    if topic:
        return FAQ_ENTRIES.get(topic, [])
    all_entries = []
    for entries in FAQ_ENTRIES.values():
        all_entries.extend(entries)
    return all_entries


def get_troubleshooting_guides():
    """Get all troubleshooting guides."""
    return TROUBLESHOOTING_GUIDES


def get_troubleshooting_guide(guide_id):
    """Get a specific troubleshooting guide by ID."""
    return TROUBLESHOOTING_GUIDES.get(guide_id)
