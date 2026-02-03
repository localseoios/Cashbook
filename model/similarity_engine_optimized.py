"""
Optimized Similarity Engine
Performance-optimized version for handling large transaction batches
"""

import re
import sqlite3
import time
from collections import defaultdict
from difflib import SequenceMatcher
from typing import List, Dict, Tuple

from model.similarity_engine import SimilarityDetectionEngine
from utils.performance_logger import logger, log_performance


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
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            target_id = target_transaction.get('id')
            target_desc = str(target_transaction.get('description', '')).strip()
            target_amount = float(target_transaction.get('amount', 0))

            # OPTIMIZATION 1: Pre-filter by amount range (±50%)
            amount_min = target_amount * 0.5 if target_amount > 0 else 0
            amount_max = target_amount * 1.5 if target_amount > 0 else float('inf')

            # OPTIMIZATION 2: Only load categorized transactions (learning examples)
            # and limit to recent transactions for better relevance
            query = """
                SELECT t.*, c.name as category_name
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.category_id IS NOT NULL
                AND t.amount BETWEEN ? AND ?
            """
            params = [amount_min, amount_max]

            if target_id:
                query += " AND t.id != ?"
                params.append(target_id)

            query += " ORDER BY t.date DESC LIMIT ?"
            params.append(max_candidates)

            logger.db_logger.debug(
                f"Loading candidates: amount range {amount_min:.2f} to {amount_max:.2f}, "
                f"limit {max_candidates}"
            )

            cursor.execute(query, params)
            candidates = [dict(row) for row in cursor.fetchall()]
            conn.close()

            logger.performance_logger.info(
                f"Loaded {len(candidates)} candidate transactions in "
                f"{time.time() - start_time:.2f}s"
            )

            # OPTIMIZATION 3: Calculate similarities with caching
            calc_start = time.time()
            similar_transactions = []
            target_desc_clean = self._get_cached_clean_text(target_desc)
            target_type = str(target_transaction.get('type', '')).strip()

            for candidate in candidates:
                cand_desc = str(candidate.get('description', '')).strip()
                cand_desc_clean = self._get_cached_clean_text(cand_desc)

                # Quick rejection: if cleaned descriptions differ too much in length
                if abs(len(target_desc_clean) - len(cand_desc_clean)) > 20:
                    continue

                similarity_score = self._calculate_similarity(
                    target_desc, target_type, target_amount,
                    cand_desc,
                    str(candidate.get('type', '')).strip(),
                    float(candidate.get('amount', 0))
                )

                if similarity_score >= self.similarity_threshold:
                    candidate['similarity_score'] = similarity_score
                    similar_transactions.append(candidate)

            logger.performance_logger.info(
                f"Calculated {len(candidates)} similarities in "
                f"{time.time() - calc_start:.2f}s | "
                f"Found {len(similar_transactions)} matches"
            )

            # Sort and limit
            similar_transactions.sort(key=lambda x: x['similarity_score'], reverse=True)
            result = similar_transactions[:limit]

            total_time = time.time() - start_time
            logger.performance_logger.info(
                f"find_similar_transactions_optimized completed in {total_time:.2f}s"
            )

            return result

        except Exception as e:
            logger.log_error(e, context="find_similar_transactions_optimized")
            raise Exception(f"Error finding similar transactions: {str(e)}")

    def _get_cached_clean_text(self, text: str) -> str:
        """Get cleaned text from cache or compute and cache it"""
        if text not in self.description_cache:
            self.description_cache[text] = self._clean_text(text)

            # Limit cache size
            if len(self.description_cache) > 1000:
                # Remove oldest half of cache
                keys_to_remove = list(self.description_cache.keys())[:500]
                for key in keys_to_remove:
                    del self.description_cache[key]

        return self.description_cache[text]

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
        logger.import_logger.info(f"Grouping {len(transactions)} transactions")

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
            target_type = str(transaction.get('type', '')).strip()
            target_amount = float(transaction.get('amount', 0))

            # OPTIMIZATION 2: Only compare with next N transactions, not all
            comparison_window = min(100, len(sorted_transactions) - idx - 1)

            for offset in range(1, comparison_window + 1):
                if total_comparisons >= max_comparisons:
                    logger.import_logger.warning(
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
                if abs(len(target_desc) - len(other_desc)) > 20:
                    continue

                # Calculate similarity
                similarity = self._calculate_similarity(
                    target_desc, target_type, target_amount,
                    other_desc,
                    str(other_transaction.get('type', '')).strip(),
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

        logger.log_import_stage(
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

        logger.import_logger.info(
            f"Finding categories for {len(uncategorized_transactions)} transactions "
            f"in batches of {batch_size}"
        )

        # Load categorized examples once
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT t.*, c.name as category_name, c.id as category_id
            FROM transactions t
            JOIN categories c ON t.category_id = c.id
            WHERE t.category_id IS NOT NULL
            ORDER BY t.date DESC
            LIMIT 1000
        """)

        categorized_examples = [dict(row) for row in cursor.fetchall()]
        conn.close()

        logger.performance_logger.info(
            f"Loaded {len(categorized_examples)} categorized examples"
        )

        # Process in batches
        for batch_start in range(0, len(uncategorized_transactions), batch_size):
            batch_end = min(batch_start + batch_size, len(uncategorized_transactions))
            batch = uncategorized_transactions[batch_start:batch_end]

            logger.import_logger.info(
                f"Processing batch {batch_start//batch_size + 1}: "
                f"transactions {batch_start}-{batch_end}"
            )

            for idx, transaction in enumerate(batch):
                global_idx = batch_start + idx

                # Find best matching category
                best_category = None
                best_confidence = 0.0

                trans_desc = str(transaction.get('description', '')).strip()
                trans_type = str(transaction.get('type', '')).strip()
                trans_amount = float(transaction.get('amount', 0))

                # Find similar categorized transactions
                for example in categorized_examples:
                    similarity = self._calculate_similarity(
                        trans_desc, trans_type, trans_amount,
                        str(example.get('description', '')).strip(),
                        str(example.get('type', '')).strip(),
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
        logger.log_import_stage(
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
