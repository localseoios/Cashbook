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


# Centralized similarity threshold — single source of truth
DEFAULT_SIMILARITY_THRESHOLD = 0.75


class SimilarityDetectionEngine:
    """
    Advanced similarity detection engine for transaction categorization.
    Combines exact, partial, and pattern-based matching with intelligent scoring.
    """

    def __init__(self, db_path):
        self.db_path = db_path
        self.similarity_threshold = DEFAULT_SIMILARITY_THRESHOLD
        self.exact_match_score = 1.0
        self.partial_match_score = 0.9  # Higher score for partial matches
        self.pattern_match_score = 0.8  # Higher score for pattern matches
        self.min_partial_length = 4  # Minimum length for partial matches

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

                if has_categories:
                    if target_id:
                        cursor.execute("""
                            SELECT t.*, c.name as category_name
                            FROM transactions t
                            LEFT JOIN categories c ON t.category_id = c.id
                            WHERE t.id != ?
                            ORDER BY t.date DESC
                        """, (target_id,))
                    else:
                        cursor.execute("""
                            SELECT t.*, c.name as category_name
                            FROM transactions t
                            LEFT JOIN categories c ON t.category_id = c.id
                            ORDER BY t.date DESC
                        """)
                else:
                    # Fallback for databases without categories table
                    if target_id:
                        cursor.execute("""
                            SELECT t.*, NULL as category_name
                            FROM transactions t
                            WHERE t.id != ?
                            ORDER BY t.date DESC
                        """, (target_id,))
                    else:
                        cursor.execute("""
                            SELECT t.*, NULL as category_name
                            FROM transactions t
                            ORDER BY t.date DESC
                        """)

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
        """Calculate similarity score between two transactions — description only matching"""

        # Clean and normalize text
        desc1_clean = self._clean_text(desc1)
        desc2_clean = self._clean_text(desc2)

        # If descriptions are too short, require exact match
        if len(desc1_clean) < 5 or len(desc2_clean) < 5:
            if desc1_clean != desc2_clean:
                return 0.0

        # Initialize scores
        desc_score = 0.0
        amount_score = 0.0

        # Description similarity (weighted 90%)
        desc_score = self._calculate_text_similarity_strict(desc1_clean, desc2_clean)

        # Amount similarity (weighted 10%)
        if amount1 > 0 and amount2 > 0:
            amount_diff = abs(amount1 - amount2) / max(amount1, amount2)
            # Only consider amounts similar if within 50% of each other
            if amount_diff <= 0.5:
                amount_score = max(0, 1.0 - amount_diff)
            else:
                amount_score = 0.0

        # Weighted final score
        final_score = (desc_score * 0.9) + (amount_score * 0.1)

        # Additional penalty for very different descriptions
        if desc_score < 0.5:
            final_score *= 0.5  # Reduce score significantly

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
        """Calculate similarity between two text strings with stricter matching"""

        if not text1 or not text2:
            return 0.0

        # Exact match gets highest score
        if text1 == text2:
            return self.exact_match_score

        # Check for meaningful substring matches (minimum length required)
        longer_text = text1 if len(text1) > len(text2) else text2
        shorter_text = text2 if len(text1) > len(text2) else text1

        # For partial matches, require minimum length and meaningful overlap
        if len(shorter_text) >= self.min_partial_length:
            if shorter_text in longer_text:
                # Calculate overlap percentage
                overlap_ratio = len(shorter_text) / len(longer_text)
                if overlap_ratio >= 0.3:  # At least 30% overlap
                    return self.partial_match_score

        # Check for common prefix/suffix patterns (like "VILLA FONTAINE")
        words1 = text1.split()
        words2 = text2.split()

        if len(words1) >= 2 and len(words2) >= 2:
            # Check if first two words match (common company/brand names)
            if words1[0] == words2[0] and words1[1] == words2[1]:
                return self.partial_match_score

        # Check for common meaningful words (not just any sequence match)
        common_words_score = self._calculate_meaningful_word_similarity(text1, text2)
        if common_words_score >= 0.5:  # More lenient for word similarity
            return self.pattern_match_score * common_words_score  # Scale by actual similarity

        # Use sequence matching for similar strings
        sequence_score = SequenceMatcher(None, text1, text2).ratio()
        if sequence_score >= 0.75:  # Reasonable threshold for sequence matching
            return sequence_score * self.pattern_match_score

        return 0.0  # No meaningful similarity found

    def _calculate_meaningful_word_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity based on meaningful words, not just any text"""

        # Extract meaningful words (3+ characters, not common words)
        stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'ltd', 'inc', 'co'}

        words1 = set(word for word in re.findall(r'\b\w{3,}\b', text1.lower()) if word not in stop_words)
        words2 = set(word for word in re.findall(r'\b\w{3,}\b', text2.lower()) if word not in stop_words)

        if not words1 or not words2:
            return 0.0

        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))

        if union == 0:
            return 0.0

        jaccard_score = intersection / union

        # Require at least one meaningful word in common
        if intersection == 0:
            return 0.0

        return jaccard_score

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

    def __init__(self, db_path):
        super().__init__(db_path)
        self.description_cache = {}  # Cache cleaned descriptions
        self.pattern_cache = {}  # Cache common patterns

    @log_performance("similarity_engine")
    def find_similar_transactions_optimized(self, target_transaction: Dict,
                                           limit: int = 10,
                                           max_candidates: int = 500) -> List[Dict]:
        """
        OPTIMIZED: Find similar transactions with pagination and filtering

        Args:
            target_transaction: Transaction to find similarities for
            limit: Maximum number of similar transactions to return
            max_candidates: Maximum transactions to load from DB (pagination)

        Returns:
            List of similar transactions with similarity scores
        """
        try:
            start_time = time.time()

            target_id = target_transaction.get('id')
            target_desc = str(target_transaction.get('description', '')).strip()
            target_amount = float(target_transaction.get('amount', 0))

            # Only load categorized transactions (learning examples)
            # and limit to recent transactions for better relevance
            query = """
                SELECT t.*, c.name as category_name
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.category_id IS NOT NULL
            """
            params = []

            if target_id:
                query += " AND t.id != ?"
                params.append(target_id)

            query += " ORDER BY t.date DESC LIMIT ?"
            params.append(max_candidates)

            perf_logger.db_logger.debug(
                f"Loading candidates: limit {max_candidates}"
            )

            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute(query, params)
                candidates = [dict(row) for row in cursor.fetchall()]

            perf_logger.performance_logger.info(
                f"Loaded {len(candidates)} candidate transactions in "
                f"{time.time() - start_time:.2f}s"
            )

            # OPTIMIZATION 3: Calculate similarities with caching
            calc_start = time.time()
            similar_transactions = []
            target_desc_clean = self._get_cached_clean_text(target_desc)

            for candidate in candidates:
                cand_desc = str(candidate.get('description', '')).strip()
                cand_desc_clean = self._get_cached_clean_text(cand_desc)

                # Quick rejection: if cleaned descriptions differ too much in length
                if abs(len(target_desc_clean) - len(cand_desc_clean)) > 50:
                    continue

                similarity_score = self._calculate_similarity(
                    target_desc, "", target_amount,
                    cand_desc,
                    "",
                    float(candidate.get('amount', 0))
                )

                if similarity_score >= self.similarity_threshold:
                    candidate['similarity_score'] = similarity_score
                    similar_transactions.append(candidate)

            perf_logger.performance_logger.info(
                f"Calculated {len(candidates)} similarities in "
                f"{time.time() - calc_start:.2f}s | "
                f"Found {len(similar_transactions)} matches"
            )

            # Sort and limit
            similar_transactions.sort(key=lambda x: x['similarity_score'], reverse=True)
            result = similar_transactions[:limit]

            total_time = time.time() - start_time
            perf_logger.performance_logger.info(
                f"find_similar_transactions_optimized completed in {total_time:.2f}s"
            )

            return result

        except Exception as e:
            perf_logger.log_error(e, context="find_similar_transactions_optimized")
            raise DatabaseError(f"Error finding similar transactions: {str(e)}")

    def _get_cached_clean_text(self, text: str) -> str:
        """Get cleaned text from cache or compute and cache it (LRU eviction)"""
        if text in self.description_cache:
            # Move to end (most recently used)
            self.description_cache[text] = self.description_cache.pop(text)
            return self.description_cache[text]

        cleaned = self._clean_text(text)
        self.description_cache[text] = cleaned

        # LRU eviction: remove oldest entries when cache exceeds limit
        while len(self.description_cache) > 1000:
            self.description_cache.pop(next(iter(self.description_cache)))

        return cleaned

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
        max_comparisons = len(transactions) * 100  # Limit total comparisons

        # OPTIMIZATION 1: Pre-sort by description length for better grouping
        sorted_transactions = sorted(
            enumerate(transactions),
            key=lambda x: len(str(x[1].get('description', '')))
        )

        for idx, (i, transaction) in enumerate(sorted_transactions):
            if i in processed:
                continue

            # Progress callback
            if progress_callback and idx % 10 == 0:
                progress_callback(idx, len(transactions))

            # Create new group
            group_key = f"group_{len(groups)}"
            group = [transaction]
            processed.add(i)

            target_desc = str(transaction.get('description', '')).strip()
            target_amount = float(transaction.get('amount', 0))

            # OPTIMIZATION 2: Only compare with next N transactions, not all
            comparison_window = min(100, len(sorted_transactions) - idx - 1)

            for offset in range(1, comparison_window + 1):
                if total_comparisons >= max_comparisons:
                    perf_logger.import_logger.warning(
                        f"Reached max comparisons limit ({max_comparisons})"
                    )
                    break

                j_idx = idx + offset
                if j_idx >= len(sorted_transactions):
                    break

                j, other_transaction = sorted_transactions[j_idx]
                if j in processed:
                    continue

                # Quick check: description length difference
                other_desc = str(other_transaction.get('description', '')).strip()
                if abs(len(target_desc) - len(other_desc)) > 50:
                    continue

                # Calculate similarity
                similarity = self._calculate_similarity(
                    target_desc, "", target_amount,
                    other_desc,
                    "",
                    float(other_transaction.get('amount', 0))
                )

                total_comparisons += 1

                if similarity >= self.similarity_threshold:
                    group.append(other_transaction)
                    processed.add(j)

                    # Limit group size
                    if len(group) >= max_group_size:
                        break

            # Only add groups with 2+ transactions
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

    @log_performance("similarity_engine")
    def batch_find_categories_optimized(self, uncategorized_transactions: List[Dict],
                                       batch_size: int = 50,
                                       progress_callback=None) -> Dict[int, Dict]:
        """
        OPTIMIZED: Find categories for batch of transactions efficiently

        Args:
            uncategorized_transactions: Transactions needing categories
            batch_size: Process this many at a time
            progress_callback: Progress updates

        Returns:
            Dict mapping transaction index to {category, confidence}
        """
        start_time = time.time()
        results = {}

        perf_logger.import_logger.info(
            f"Finding categories for {len(uncategorized_transactions)} transactions "
            f"in batches of {batch_size}"
        )

        # Load categorized examples once
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            cursor.execute("""
                SELECT t.*, c.name as category_name, c.id as category_id
                FROM transactions t
                JOIN categories c ON t.category_id = c.id
                WHERE t.category_id IS NOT NULL
                ORDER BY t.date DESC
                LIMIT 1000
            """)

            categorized_examples = [dict(row) for row in cursor.fetchall()]

        perf_logger.performance_logger.info(
            f"Loaded {len(categorized_examples)} categorized examples"
        )

        # Process in batches
        for batch_start in range(0, len(uncategorized_transactions), batch_size):
            batch_end = min(batch_start + batch_size, len(uncategorized_transactions))
            batch = uncategorized_transactions[batch_start:batch_end]

            perf_logger.import_logger.info(
                f"Processing batch {batch_start//batch_size + 1}: "
                f"transactions {batch_start}-{batch_end}"
            )

            for idx, transaction in enumerate(batch):
                global_idx = batch_start + idx

                # Find best matching category
                best_category = None
                best_confidence = 0.0

                trans_desc = str(transaction.get('description', '')).strip()
                trans_amount = float(transaction.get('amount', 0))

                # Find similar categorized transactions
                for example in categorized_examples:
                    similarity = self._calculate_similarity(
                        trans_desc, "", trans_amount,
                        str(example.get('description', '')).strip(),
                        "",
                        float(example.get('amount', 0))
                    )

                    if similarity > best_confidence:
                        best_confidence = similarity
                        best_category = {
                            'category_id': example.get('category_id'),
                            'category_name': example.get('category_name'),
                            'confidence': similarity
                        }

                if best_category and best_confidence >= self.similarity_threshold:
                    results[global_idx] = best_category

                # Progress callback
                if progress_callback and (idx + 1) % 10 == 0:
                    progress_callback(batch_end, len(uncategorized_transactions))

        duration = time.time() - start_time
        perf_logger.log_import_stage(
            "batch_categorization",
            "completed",
            uncategorized=len(uncategorized_transactions),
            found_categories=len(results),
            duration=f"{duration:.2f}s",
            throughput=f"{len(uncategorized_transactions)/duration:.1f} trans/sec"
        )

        return results


def get_optimized_engine(db_path):
    """Factory function to get optimized engine instance"""
    return OptimizedSimilarityEngine(db_path)
