"""Tests for help search functionality."""
import pytest
from utils.help_search import HelpSearchEngine
from utils.help_content import HelpContent


@pytest.fixture
def search_engine():
    """Create and index a search engine."""
    engine = HelpSearchEngine()
    engine.index_articles(HelpContent.HELP_ARTICLES)
    return engine


class TestHelpSearch:
    """Verify search returns relevant results."""

    def test_search_by_title(self, search_engine):
        """Search should find articles by title keywords."""
        results = search_engine.search("transaction")
        assert len(results) > 0
        titles = [r[1]["title"] for r in results]
        assert any("transaction" in t.lower() for t in titles)

    def test_search_by_keyword(self, search_engine):
        """Search should find articles by keywords."""
        results = search_engine.search("import CSV")
        assert len(results) > 0

    def test_empty_query_returns_nothing(self, search_engine):
        """Empty search query should return no results."""
        assert search_engine.search("") == []
        assert search_engine.search("   ") == []

    def test_no_match_returns_empty(self, search_engine):
        """Query with no matches should return empty list."""
        results = search_engine.search("xyznonexistent123")
        assert results == []

    def test_results_are_ranked(self, search_engine):
        """Results should be sorted by relevance score (descending)."""
        results = search_engine.search("account")
        if len(results) > 1:
            scores = [r[2] for r in results]
            assert scores == sorted(scores, reverse=True)

    def test_highlight_terms(self, search_engine):
        """Highlight should find term positions in text."""
        positions = search_engine.highlight_terms(
            "Hello world, hello again", "hello"
        )
        assert len(positions) == 2
        assert positions[0] == (0, 5)
        assert positions[1] == (13, 18)

    def test_max_results_limit(self, search_engine):
        """Search should respect max_results parameter."""
        results = search_engine.search("the", max_results=3)
        assert len(results) <= 3

    def test_get_article_by_id(self, search_engine):
        """Should retrieve article by ID."""
        article = search_engine.get_article("transactions_overview")
        assert article is not None
        assert "title" in article
