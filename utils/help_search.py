"""
Help Search Engine - In-memory search for help content
Provides real-time filtering and ranking of help articles by title, content, and keywords.
"""
import logging
import re

logger = logging.getLogger(__name__)


class HelpSearchEngine:
    """
    Simple in-memory search engine for help articles.
    Indexes titles, content, and keywords for fast substring matching.
    """

    def __init__(self):
        self._articles = {}
        self._index_built = False

    def index_articles(self, articles):
        """
        Index a collection of help articles for searching.

        Args:
            articles: dict of article_id -> article dict with keys:
                      title, content, keywords, category
        """
        self._articles = articles
        self._index_built = True
        logger.debug("Indexed %d help articles for search", len(articles))

    def search(self, query, max_results=20):
        """
        Search articles by query string.

        Returns list of (article_id, article, score, matches) sorted by relevance.
        Score: title match = 10, keyword match = 5, content match = 1.
        """
        if not query or not query.strip():
            return []

        query = query.strip().lower()
        terms = query.split()
        results = []

        for article_id, article in self._articles.items():
            score = 0
            matches = []
            title = article.get("title", "").lower()
            content = article.get("content", "").lower()
            keywords = [k.lower() for k in article.get("keywords", [])]

            for term in terms:
                if term in title:
                    score += 10
                    matches.append(("title", term))
                for kw in keywords:
                    if term in kw:
                        score += 5
                        matches.append(("keyword", term))
                        break
                if term in content:
                    score += 1
                    matches.append(("content", term))

            if score > 0:
                results.append((article_id, article, score, matches))

        results.sort(key=lambda x: x[2], reverse=True)
        return results[:max_results]

    def get_article(self, article_id):
        """Get a single article by ID."""
        return self._articles.get(article_id)

    def get_all_articles(self):
        """Get all indexed articles."""
        return self._articles

    def highlight_terms(self, text, query):
        """
        Find positions of query terms in text for highlighting.

        Returns list of (start, end) tuples.
        """
        if not query or not text:
            return []

        positions = []
        terms = query.lower().split()
        text_lower = text.lower()

        for term in terms:
            start = 0
            while True:
                pos = text_lower.find(term, start)
                if pos == -1:
                    break
                positions.append((pos, pos + len(term)))
                start = pos + 1

        positions.sort(key=lambda x: x[0])
        return positions
