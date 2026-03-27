"""Tests for FAQ and troubleshooting content structure."""
import pytest
from utils.help_faq import (
    FAQ_ENTRIES, TROUBLESHOOTING_GUIDES,
    get_faq_topics, get_faq_entries,
    get_troubleshooting_guides, get_troubleshooting_guide,
)


class TestFAQContent:
    """Verify FAQ entries are complete and well-structured."""

    def test_faq_has_minimum_topics(self):
        """FAQ must cover at least 5 topics."""
        topics = get_faq_topics()
        assert len(topics) >= 5, f"Only {len(topics)} FAQ topics"

    def test_faq_has_minimum_total_entries(self):
        """FAQ must have at least 20 questions total."""
        all_entries = get_faq_entries()
        assert len(all_entries) >= 20, f"Only {len(all_entries)} FAQ entries"

    def test_faq_entries_have_required_fields(self):
        """Every FAQ entry must have question and answer."""
        for topic, entries in FAQ_ENTRIES.items():
            for i, entry in enumerate(entries):
                assert "question" in entry, (
                    f"FAQ topic '{topic}' entry {i} missing 'question'"
                )
                assert "answer" in entry, (
                    f"FAQ topic '{topic}' entry {i} missing 'answer'"
                )
                assert len(entry["question"]) > 10, (
                    f"FAQ topic '{topic}' entry {i} question too short"
                )
                assert len(entry["answer"]) > 20, (
                    f"FAQ topic '{topic}' entry {i} answer too short"
                )

    def test_faq_filter_by_topic(self):
        """Filtering by topic should return only that topic's entries."""
        topics = get_faq_topics()
        if topics:
            first_topic = topics[0]
            entries = get_faq_entries(first_topic)
            assert len(entries) > 0
            assert len(entries) <= len(get_faq_entries())


class TestTroubleshootingContent:
    """Verify troubleshooting guides are complete."""

    def test_has_minimum_guides(self):
        """Must have at least 10 troubleshooting guides."""
        guides = get_troubleshooting_guides()
        assert len(guides) >= 10, f"Only {len(guides)} troubleshooting guides"

    def test_guides_have_required_fields(self):
        """Every guide must have title, symptoms, and steps."""
        for gid, guide in TROUBLESHOOTING_GUIDES.items():
            assert "title" in guide, f"Guide '{gid}' missing 'title'"
            assert "symptoms" in guide, f"Guide '{gid}' missing 'symptoms'"
            assert "steps" in guide, f"Guide '{gid}' missing 'steps'"
            assert len(guide["steps"]) >= 3, (
                f"Guide '{gid}' has too few steps ({len(guide['steps'])})"
            )

    def test_guide_lookup_by_id(self):
        """Should retrieve guide by ID."""
        guide = get_troubleshooting_guide("csv_import_failure")
        assert guide is not None
        assert "CSV" in guide["title"]

    def test_nonexistent_guide_returns_none(self):
        """Looking up nonexistent guide should return None."""
        assert get_troubleshooting_guide("nonexistent_xyz") is None
