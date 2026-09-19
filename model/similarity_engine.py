"""
Similarity Detection Engine for transaction categorization.

Contains both the base engine and the performance-optimized variant.
"""

import re
import time
from difflib import SequenceMatcher
from collections import defaultdict
from typing import List, Dict, Tuple, Optional

from utils.db_utils import get_db_connection
from utils.performance_logger import logger as perf_logger, log_performance
from utils.error_handling import DatabaseError


# Centralized similarity threshold — only exact description matches qualify
DEFAULT_SIMILARITY_THRESHOLD = 0.98


class SimilarityDetectionEngine:
    """
    Advanced similarity detection engine for transaction categorization.
    Combines exact, partial, and pattern-based matching with intelligent scoring.
    """

    def __init__(self, db_path):
        self.db_path = db_path
        self.similarity_threshold = DEFAULT_SIMILARITY_THRESHOLD
        self.exact_match_score = 1.0

    def find_similar_transactions(self, target_transaction: Dict, limit: int = 10) -> List[Dict]:
        """
        Find transactions similar to the target transaction.

        Args:
            target_transaction: Transaction to find similarities for
            limit: Maximum number of similar transactions to return

        Returns:
            List of similar transactions with similarity scores
        """
        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Get all transactions except the target (if it has an ID)
                target_id = target_transaction.get('id')

                # Check if categories table exists
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='categories'")
                has_categories = cursor.fetchone() is not None

                # Limit candidates to most recent 2000 to prevent memory issues
                max_candidates = 2000

                if has_categories:
                    if target_id:
                        cursor.execute("""
                            SELECT t.*, c.name as category_name
                            FROM transactions t
                            LEFT JOIN categories c ON t.category_id = c.id
                            WHERE t.id != ?
                            ORDER BY t.date DESC
                            LIMIT ?
                        """, (target_id, max_candidates))
                    else:
                        cursor.execute("""
                            SELECT t.*, c.name as category_name
                            FROM transactions t
                            LEFT JOIN categories c ON t.category_id = c.id
                            ORDER BY t.date DESC
                            LIMIT ?
                        """, (max_candidates,))
                else:
                    # Fallback for databases without categories table
                    if target_id:
                        cursor.execute("""
                            SELECT t.*, NULL as category_name
                            FROM transactions t
                            WHERE t.id != ?
                            ORDER BY t.date DESC
                            LIMIT ?
                        """, (target_id, max_candidates))
                    else:
                        cursor.execute("""
                            SELECT t.*, NULL as category_name
                            FROM transactions t
                            ORDER BY t.date DESC
                            LIMIT ?
                        """, (max_candidates,))

                all_transactions = [dict(row) for row in cursor.fetchall()]

            # Calculate similarity scores
            similar_transactions = []
            target_desc = str(target_transaction.get('description', '')).strip()
            target_amount = float(target_transaction.get('amount', 0))

            for transaction in all_transactions:
                similarity_score = self._calculate_similarity(
                    target_desc, "", target_amount,
                    str(transaction.get('description', '')).strip(),
                    "",
                    float(transaction.get('amount', 0))
                )

                if similarity_score >= self.similarity_threshold:
                    transaction_dict = dict(transaction)
                    transaction_dict['similarity_score'] = similarity_score
                    similar_transactions.append(transaction_dict)

            # Sort by similarity score (highest first) and limit results
            similar_transactions.sort(key=lambda x: x['similarity_score'], reverse=True)
            return similar_transactions[:limit]

        except Exception as e:
            raise DatabaseError(f"Error finding similar transactions: {str(e)}")

    def _calculate_similarity(self, desc1: str, type1: str, amount1: float,
                            desc2: str, type2: str, amount2: float) -> float:
        """Calculate similarity score between two transactions — 100% description matching only.
        Type and amount parameters are kept for API compatibility but are not used."""

        # Clean and normalize text
        desc1_clean = self._clean_text(desc1)
        desc2_clean = self._clean_text(desc2)

        # If descriptions are too short, require exact match
        if len(desc1_clean) < 5 or len(desc2_clean) < 5:
            if desc1_clean != desc2_clean:
                return 0.0

        # 100% description-based scoring — no amount or type influence
        final_score = self._calculate_text_similarity_strict(desc1_clean, desc2_clean)

        # Penalty for weak description matches
        if final_score < 0.5:
            final_score *= 0.5

        return final_score

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text for comparison"""
        if not text:
            return ""

        # Convert to lowercase and strip whitespace
        cleaned = text.lower().strip()

        # Remove extra spaces
        cleaned = re.sub(r'\s+', ' ', cleaned)

        return cleaned

    def _calculate_text_similarity_strict(self, text1: str, text2: str) -> float:
        """Calculate similarity — only exact or near-exact description matches.

        Client requirement: smart categorization must match 100% on
        note/description.  We allow only exact match (after normalisation)
        or a very high SequenceMatcher ratio (>= 0.95) to tolerate trivial
        typos / trailing whitespace that _clean_text already handles.
        """
        if not text1 or not text2:
            return 0.0

        # Exact match after normalisation
        if text1 == text2:
            return self.exact_match_score  # 1.0

        # Near-exact: tolerate tiny differences (e.g. "Pak n Save" vs "Pak N Save")
        ratio = SequenceMatcher(None, text1, text2).ratio()
        if ratio >= 0.95:
            return ratio  # 0.95-0.99

        return 0.0  # No match — descriptions are different

    def group_similar_transactions(self, transactions: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Group transactions by similarity.

        Args:
            transactions: List of transactions to group

        Returns:
            Dictionary with group keys and lists of similar transactions
        """
        groups = defaultdict(list)
        processed = set()

        for i, transaction in enumerate(transactions):
            if i in processed:
                continue

            # Create a new group
            group_key = f"group_{len(groups)}"
            group = [transaction]
            processed.add(i)

            # Find similar transactions for this group
            for j, other_transaction in enumerate(transactions[i+1:], i+1):
                if j in processed:
                    continue

                similarity = self._calculate_similarity(
                    str(transaction.get('description', '')),
                    "",
                    float(transaction.get('amount', 0)),
                    str(other_transaction.get('description', '')),
                    "",
                    float(other_transaction.get('amount', 0))
                )

                if similarity >= self.similarity_threshold:
                    group.append(other_transaction)
                    processed.add(j)

            # Only add groups with more than one transaction
            if len(group) > 1:
                groups[group_key] = group

        return dict(groups)

    def suggest_category_patterns(self, transactions: List[Dict]) -> List[Dict]:
        """
        Suggest categorization patterns based on similar transactions.

        Args:
            transactions: List of similar transactions

        Returns:
            List of suggested patterns with confidence scores
        """
        if not transactions:
            return []

        patterns = []

        # Extract common patterns from descriptions only
        descriptions = [str(t.get('description', '')) for t in transactions]

        # Find common substrings in descriptions
        common_desc_patterns = self._find_common_patterns(descriptions)

        # Create pattern suggestions
        for pattern in common_desc_patterns:
            if len(pattern) >= 3:  # Minimum pattern length
                patterns.append({
                    'pattern': pattern,
                    'field': 'description',
                    'confidence': len([d for d in descriptions if pattern.lower() in d.lower()]) / len(descriptions),
                    'matches': len([d for d in descriptions if pattern.lower() in d.lower()])
                })

        # Sort by confidence and matches
        patterns.sort(key=lambda x: (x['confidence'], x['matches']), reverse=True)

        return patterns[:5]  # Return top 5 patterns

    def _find_common_patterns(self, texts: List[str]) -> List[str]:
        """Find common patterns in a list of texts"""
        if not texts:
            return []

        patterns = set()

        # Find common substrings
        for i, text1 in enumerate(texts):
            for j, text2 in enumerate(texts[i+1:], i+1):
                # Find longest common substrings
                matcher = SequenceMatcher(None, text1.lower(), text2.lower())
                for match in matcher.get_matching_blocks():
                    if match.size >= 3:  # Minimum length
                        pattern = text1[match.a:match.a + match.size].strip()
                        if pattern and not pattern.isspace():
                            patterns.add(pattern)

        return list(patterns)


class OptimizedSimilarityEngine(SimilarityDetectionEngine):
    """
    Performance-optimized similarity detection with:
    - Pagination to limit memory usage
    - Pre-filtering to reduce comparisons
    - Batch processing
    - Caching of common patterns
    """

    @log_performance("similarity_engine")
    def group_similar_transactions_optimized(self, transactions: List[Dict],
                                            max_group_size: int = 50,
                                            progress_callback=None) -> Dict[str, List[Dict]]:
        """
        OPTIMIZED: Group transactions by similarity with reduced complexity

        Args:
            transactions: List of transactions to group
            max_group_size: Maximum transactions per group
            progress_callback: Callback for progress updates (current, total)

        Returns:
            Dictionary with group keys and lists of similar transactions
        """
        start_time = time.time()
        perf_logger.import_logger.info(f"Grouping {len(transactions)} transactions")

        groups = defaultdict(list)
        processed = set()
        total_comparisons = 0

        # OPTIMIZATION 1: Hash-based pre-grouping for exact description matches (O(n))
        # This catches the most common case without any SequenceMatcher calls
        desc_groups = defaultdict(list)
        for i, transaction in enumerate(transactions):
            desc_clean = self._clean_text(str(transaction.get('description', '')))
            desc_groups[desc_clean].append((i, transaction))

        # Process exact-match groups first
        for members in desc_groups.values():
            if len(members) >= 2:
                group_key = f"group_{len(groups)}"
                group = []
                for i, transaction in members:
                    if i not in processed:
                        group.append(transaction)
                        processed.add(i)
                        if len(group) >= max_group_size:
                            break
                if len(group) >= 2:
                    groups[group_key] = group

        # OPTIMIZATION 2: Near-match grouping for remaining unprocessed transactions
        remaining = [(i, t) for i, t in enumerate(transactions) if i not in processed]
        max_comparisons = len(remaining) * 100

        # Sort remaining by description length for better windowing
        remaining.sort(key=lambda x: len(str(x[1].get('description', ''))))

        for idx, (i, transaction) in enumerate(remaining):
            if i in processed:
                continue

            if progress_callback and idx % 10 == 0:
                progress_callback(len(processed) + idx, len(transactions))

            group_key = f"group_{len(groups)}"
            group = [transaction]
            processed.add(i)

            target_desc = str(transaction.get('description', '')).strip()
            target_amount = float(transaction.get('amount', 0))

            comparison_window = min(100, len(remaining) - idx - 1)

            for offset in range(1, comparison_window + 1):
                if total_comparisons >= max_comparisons:
                    break

                j_idx = idx + offset
                if j_idx >= len(remaining):
                    break

                j, other_transaction = remaining[j_idx]
                if j in processed:
                    continue

                other_desc = str(other_transaction.get('description', '')).strip()
                if abs(len(target_desc) - len(other_desc)) > 50:
                    continue

                similarity = self._calculate_similarity(
                    target_desc, "", target_amount,
                    other_desc, "",
                    float(other_transaction.get('amount', 0))
                )
                total_comparisons += 1

                if similarity >= self.similarity_threshold:
                    group.append(other_transaction)
                    processed.add(j)
                    if len(group) >= max_group_size:
                        break

            if len(group) >= 2:
                groups[group_key] = group

        duration = time.time() - start_time

        perf_logger.log_import_stage(
            "similarity_grouping",
            "completed",
            transactions=len(transactions),
            groups=len(groups),
            comparisons=total_comparisons,
            duration=f"{duration:.2f}s",
            throughput=f"{total_comparisons/duration:.0f} comparisons/sec"
        )

        return dict(groups)
