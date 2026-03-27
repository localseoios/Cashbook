"""Tests for help content completeness and structure."""
import pytest
from utils.help_content import HelpContent


class TestHelpArticles:
    """Verify help content coverage and structure."""

    def test_all_categories_have_articles(self):
        """Every category must have at least one article."""
        for cat_id, cat_info in HelpContent.HELP_CATEGORIES.items():
            articles = [
                aid for aid, art in HelpContent.HELP_ARTICLES.items()
                if art.get("category") == cat_id
            ]
            assert len(articles) > 0, f"Category '{cat_id}' has no articles"

    def test_all_articles_have_required_fields(self):
        """Every article must have title, content, category, keywords."""
        required = {"title", "content", "category", "keywords"}
        for aid, art in HelpContent.HELP_ARTICLES.items():
            for field in required:
                assert field in art, f"Article '{aid}' missing field '{field}'"
                assert art[field], f"Article '{aid}' has empty '{field}'"

    def test_article_content_not_empty(self):
        """Article content must have meaningful text (>50 chars)."""
        for aid, art in HelpContent.HELP_ARTICLES.items():
            assert len(art["content"]) > 50, (
                f"Article '{aid}' content too short ({len(art['content'])} chars)"
            )

    def test_cross_references_are_valid(self):
        """All cross-referenced article IDs must exist."""
        all_ids = set(HelpContent.HELP_ARTICLES.keys())
        for aid, art in HelpContent.HELP_ARTICLES.items():
            for ref_id in art.get("related", []):
                assert ref_id in all_ids, (
                    f"Article '{aid}' references non-existent article '{ref_id}'"
                )

    def test_feature_areas_covered(self):
        """Major feature areas must have help documentation."""
        required_categories = [
            "transactions", "accounts", "categories", "reports",
            "import_export", "invoices", "settings",
        ]
        existing = set(HelpContent.HELP_CATEGORIES.keys())
        for cat in required_categories:
            assert cat in existing, f"Required category '{cat}' missing"

    def test_keyboard_shortcuts_not_empty(self):
        """Keyboard shortcuts must have entries."""
        assert len(HelpContent.KEYBOARD_SHORTCUTS) > 0
        for group, shortcuts in HelpContent.KEYBOARD_SHORTCUTS.items():
            assert len(shortcuts) > 0, f"Shortcut group '{group}' is empty"

    def test_guided_tour_has_steps(self):
        """Guided tour must have steps."""
        assert len(HelpContent.GUIDED_TOUR) >= 10

    def test_no_emoji_in_article_titles(self):
        """Article titles must not contain emoji characters."""
        import re
        emoji_pattern = re.compile(
            r'[\U0001F300-\U0001F9FF\u2600-\u27BF]'
        )
        for aid, art in HelpContent.HELP_ARTICLES.items():
            assert not emoji_pattern.search(art["title"]), (
                f"Article '{aid}' title contains emoji"
            )
