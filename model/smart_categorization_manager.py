"""
Smart Categorization Manager - Background categorization orchestrator
Manages similarity detection, notification, and auto-apply without blocking UI
"""

import threading
from datetime import datetime
from typing import Dict, List, Optional, Callable, Tuple
from collections import defaultdict

from utils.db_utils import get_db_connection
from model.similarity_engine import OptimizedSimilarityEngine
from model.rules_engine import RulesEngine
from utils.performance_logger import logger as perf_logger


class SimilarityGroup:
    """Represents a group of similar transactions"""

    def __init__(self, group_id: str, representative_transaction: Dict,
                 similar_transactions: List[Dict], similarity_scores: Dict[int, float]):
        """
        Create a similarity group.

        Args:
            group_id: Unique group identifier
            representative_transaction: The "main" transaction in the group
            similar_transactions: List of similar transactions
            similarity_scores: Map of transaction_id -> similarity_score
        """
        self.group_id = group_id
        self.representative = representative_transaction
        self.similar_transactions = similar_transactions
        self.similarity_scores = similarity_scores
        self.status = 'pending'  # pending, categorized, dismissed
        self.category_id = None
        self.created_at = datetime.now()

    def get_total_count(self) -> int:
        """Get total number of transactions in group"""
        return 1 + len(self.similar_transactions)

    def get_transaction_ids(self) -> List[int]:
        """Get all transaction IDs in group"""
        ids = [self.representative.get('id')]
        ids.extend([t.get('id') for t in self.similar_transactions])
        return [tid for tid in ids if tid is not None]


class SmartCategorizationManager:
    """
    Orchestrates background smart categorization.

    Key responsibilities:
    - Scan for similar transaction groups in background
    - Manage pending categorization notifications
    - Auto-apply categories when user manually categorizes
    - Track categorization state
    """

    def __init__(self, db_path: str):
        """
        Initialize smart categorization manager.

        Args:
            db_path: Path to company database
        """
        self.db_path = db_path
        self.similarity_engine = OptimizedSimilarityEngine(db_path)
        self.rules_engine = RulesEngine(db_path)

        # In-memory storage for pending groups (protected by lock)
        self._groups_lock = threading.Lock()
        self.pending_groups: Dict[str, SimilarityGroup] = {}
        self.transaction_to_group: Dict[int, str] = {}  # Map transaction_id -> group_id

        # Configuration
        self.min_similar_transactions = 2
        self.similarity_threshold = 0.98  # Require near-exact description match for grouping

        perf_logger.import_logger.info("SmartCategorizationManager initialized")

    def scan_for_similar_groups(self,
                                transaction_ids: List[int],
                                progress_callback: Optional[Callable[[int, int], None]] = None
                                ) -> Tuple[List[SimilarityGroup], Dict[str, int]]:
        """
        Scan transactions for similarity groups.

        Args:
            transaction_ids: List of transaction IDs to scan
            progress_callback: Optional callback(current, total) for progress updates

        Returns:
            Tuple of (list of similarity groups, stats dict)
        """
        perf_logger.import_logger.info(f"Scanning {len(transaction_ids)} transactions for similar groups...")

        try:
            # Get transaction data
            transactions = self._get_transactions_by_ids(transaction_ids)

            if not transactions:
                perf_logger.import_logger.warning("No transactions found for scanning")
                return ([], {'total_scanned': 0, 'groups_found': 0})

            # Filter to uncategorized transactions only
            uncategorized = [t for t in transactions if not t.get('category_id') or t.get('category_id') == 1]

            if not uncategorized:
                perf_logger.import_logger.info("All transactions already categorized, skipping scan")
                return ([], {'total_scanned': len(transactions), 'groups_found': 0})

            perf_logger.import_logger.info(f"Analyzing {len(uncategorized)} uncategorized transactions...")

            # === FIX: Validate input - ensure all are dicts ===
            if uncategorized and not isinstance(uncategorized[0], dict):
                perf_logger.import_logger.error(f"Expected list of transaction dicts, got list of {type(uncategorized[0]).__name__}")
                perf_logger.import_logger.error(f"Sample: {uncategorized[:3]}")
                return ([], {
                    'groups_found': 0,
                    'total_transactions_in_groups': 0,
                    'scan_time': 0
                })

            # Build similarity matrix (optimized - only for uncategorized)
            # Note: group_similar_transactions expects list of transaction dicts, not IDs
            similarity_groups_dict = self.similarity_engine.group_similar_transactions(
                uncategorized
            )

            # === FIX: group_similar_transactions returns Dict[str, List[Dict]], not List[List[Dict]] ===
            # Convert dict values to list of groups
            similarity_groups_raw = list(similarity_groups_dict.values()) if isinstance(similarity_groups_dict, dict) else []

            perf_logger.import_logger.info(f"Found {len(similarity_groups_raw)} raw similarity groups")

            # Convert to SimilarityGroup objects
            groups_found = []
            group_counter = 0

            for group_transactions in similarity_groups_raw:
                if len(group_transactions) < (self.min_similar_transactions + 1):
                    continue  # Skip groups that are too small

                # === FIX: Validate that group_transactions contains dicts ===
                # Filter out any non-dict items
                valid_transactions = [t for t in group_transactions if isinstance(t, dict) and 'id' in t]

                if len(valid_transactions) < (self.min_similar_transactions + 1):
                    perf_logger.import_logger.warning(f"Skipping group with invalid transactions. Expected dicts, got: {[type(t).__name__ for t in group_transactions[:3]]}")
                    continue

                # First transaction is representative
                representative = valid_transactions[0]
                similar = valid_transactions[1:]

                # Calculate similarity scores (approximate - could enhance later)
                similarity_scores = {}
                for t in similar:
                    # Use stored similarity score if available, otherwise default to 0.85
                    score = t.get('_similarity_score', self.similarity_threshold)
                    similarity_scores[t.get('id')] = score

                # Create group
                group_counter += 1
                group_id = f"group_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{group_counter}"

                group = SimilarityGroup(
                    group_id=group_id,
                    representative_transaction=representative,
                    similar_transactions=similar,
                    similarity_scores=similarity_scores
                )

                groups_found.append(group)

                # Store in pending groups (thread-safe)
                with self._groups_lock:
                    self.pending_groups[group_id] = group
                    for tid in group.get_transaction_ids():
                        self.transaction_to_group[tid] = group_id

                # Progress callback
                if progress_callback:
                    progress_callback(group_counter, len(similarity_groups_raw))

            stats = {
                'total_scanned': len(transaction_ids),
                'uncategorized': len(uncategorized),
                'groups_found': len(groups_found),
                'total_transactions_in_groups': sum(g.get_total_count() for g in groups_found)
            }

            perf_logger.import_logger.info(
                f"Scan complete: Found {len(groups_found)} groups with "
                f"{stats['total_transactions_in_groups']} transactions"
            )

            return (groups_found, stats)

        except Exception as e:
            perf_logger.log_error(e, context="SmartCategorizationManager.scan_for_similar_groups")
            return ([], {'error': str(e)})

    def auto_categorize_exact_matches(self, groups: List[SimilarityGroup]) -> Tuple[List[SimilarityGroup], int]:
        """Auto-categorize groups whose description exactly matches already-categorized transactions.

        Looks up all categorized transactions in the database and builds a
        description->category_id map. For each group, if the representative
        description matches exactly (case-insensitive, trimmed), the entire
        group is silently assigned that category.

        Args:
            groups: List of SimilarityGroup objects from scan_for_similar_groups

        Returns:
            Tuple of (remaining groups that need manual review, count of auto-categorized transactions)
        """
        if not groups:
            return ([], 0)

        try:
            # Build lookup: (cleaned_description, transaction_type) -> category_id, from
            # existing categorized transactions. Partitioned by type (not just
            # description) so an income and an expense transaction that happen to
            # share a description (e.g. a generic bank descriptor) are evaluated
            # independently — otherwise whichever type has more historical
            # transactions for that description would silently win the category
            # for the other type too, which is how income transactions have
            # ended up miscoded to an expense category in the past.
            desc_to_category = {}
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute("""
                    SELECT desc_clean, txn_type, category_id FROM (
                        SELECT LOWER(TRIM(description)) as desc_clean, type as txn_type, category_id,
                               COUNT(*) as cnt,
                               ROW_NUMBER() OVER (
                                   PARTITION BY LOWER(TRIM(description)), type
                                   ORDER BY COUNT(*) DESC
                               ) as rn
                        FROM transactions
                        WHERE category_id IS NOT NULL AND category_id != 1
                          AND description IS NOT NULL AND TRIM(description) != ''
                        GROUP BY desc_clean, txn_type, category_id
                    ) WHERE rn = 1
                """)
                for row in cursor.fetchall():
                    desc_to_category[(row['desc_clean'], row['txn_type'])] = row['category_id']

            if not desc_to_category:
                perf_logger.import_logger.info("No categorized transactions found for auto-matching")
                return (groups, 0)

            remaining = []
            auto_count = 0

            for group in groups:
                rep_desc = group.representative.get('description', '').strip().lower()
                rep_type = group.representative.get('type', '')
                matched_category = desc_to_category.get((rep_desc, rep_type))

                if matched_category:
                    # Auto-apply category to all transactions in this group
                    transaction_ids = group.get_transaction_ids()
                    updated = self._bulk_update_categories(transaction_ids, matched_category)
                    auto_count += updated
                    group.status = 'categorized'
                    group.category_id = matched_category
                    perf_logger.import_logger.info(
                        f"Auto-categorized {updated} transactions: '{rep_desc[:40]}' -> category {matched_category}"
                    )
                else:
                    remaining.append(group)

            perf_logger.import_logger.info(
                f"Auto-categorization: {auto_count} transactions categorized, "
                f"{len(remaining)} groups remaining for manual review"
            )
            return (remaining, auto_count)

        except Exception as e:
            perf_logger.log_error(e, context="auto_categorize_exact_matches")
            return (groups, 0)

    def find_similar_to_transaction(self, transaction_id: int) -> Optional[SimilarityGroup]:
        """
        Find if a transaction belongs to a similarity group.

        Args:
            transaction_id: Transaction ID to check

        Returns:
            SimilarityGroup if found, None otherwise
        """
        with self._groups_lock:
            group_id = self.transaction_to_group.get(transaction_id)
            if group_id:
                return self.pending_groups.get(group_id)
        return None

    def apply_category_to_group(self,
                                group_id: str,
                                category_id: int,
                                exclude_transaction_ids: Optional[List[int]] = None
                                ) -> int:
        """
        Apply category to all transactions in a group.

        Args:
            group_id: Group ID
            category_id: Category ID to apply
            exclude_transaction_ids: Transaction IDs to exclude from update

        Returns:
            Number of transactions updated
        """
        with self._groups_lock:
            group = self.pending_groups.get(group_id)
            if not group:
                perf_logger.import_logger.warning(f"Group {group_id} not found")
                return 0

            exclude_ids = set(exclude_transaction_ids or [])
            transaction_ids = [tid for tid in group.get_transaction_ids() if tid not in exclude_ids]

        if not transaction_ids:
            return 0

        try:
            # Update all transactions in database (outside lock — I/O)
            count = self._bulk_update_categories(transaction_ids, category_id)

            # Update group status
            with self._groups_lock:
                group.status = 'categorized'
                group.category_id = category_id

            perf_logger.import_logger.info(
                f"Applied category {category_id} to {count} transactions in group {group_id}"
            )

            return count

        except Exception as e:
            perf_logger.log_error(e, context=f"apply_category_to_group({group_id})")
            return 0

    def apply_category_to_similar(self,
                                  source_transaction_id: int,
                                  category_id: int
                                  ) -> int:
        """
        When user manually categorizes a transaction, auto-apply to similar ones.

        Args:
            source_transaction_id: The transaction user just categorized
            category_id: The category they selected

        Returns:
            Number of similar transactions auto-categorized
        """
        # Find group
        group = self.find_similar_to_transaction(source_transaction_id)
        if not group:
            return 0

        # Apply to all EXCEPT the source (already categorized)
        count = self.apply_category_to_group(
            group.group_id,
            category_id,
            exclude_transaction_ids=[source_transaction_id]
        )

        return count

    def get_pending_groups(self) -> List[SimilarityGroup]:
        """Get all pending (not yet categorized) similarity groups"""
        with self._groups_lock:
            return [g for g in self.pending_groups.values() if g.status == 'pending']

    def get_group_by_id(self, group_id: str) -> Optional[SimilarityGroup]:
        """Get group by ID"""
        with self._groups_lock:
            return self.pending_groups.get(group_id)

    def dismiss_group(self, group_id: str):
        """Mark a group as dismissed (user chose not to categorize)"""
        with self._groups_lock:
            group = self.pending_groups.get(group_id)
            if group:
                group.status = 'dismissed'
        perf_logger.import_logger.info(f"Group {group_id} dismissed")

    def clear_pending_groups(self):
        """Clear all pending groups (e.g., after user reviews all)"""
        with self._groups_lock:
            self.pending_groups.clear()
            self.transaction_to_group.clear()
        perf_logger.import_logger.info("All pending groups cleared")

    def _get_transactions_by_ids(self, transaction_ids: List[int]) -> List[Dict]:
        """Fetch transactions from database by IDs"""
        if not transaction_ids:
            return []

        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Build placeholders for IN clause
                placeholders = ','.join('?' * len(transaction_ids))

                query = f"""
                    SELECT
                        t.*,
                        c.name as category_name
                    FROM transactions t
                    LEFT JOIN categories c ON t.category_id = c.id
                    WHERE t.id IN ({placeholders})
                    ORDER BY t.date DESC
                """

                cursor.execute(query, transaction_ids)
                rows = cursor.fetchall()

                transactions = []
                for row in rows:
                    transactions.append(dict(row))

                return transactions

        except Exception as e:
            perf_logger.log_error(e, context="_get_transactions_by_ids")
            return []

    def _bulk_update_categories(self, transaction_ids: List[int], category_id: int) -> int:
        """Bulk update transaction categories in chunks to avoid SQLite variable limits.

        Refuses to assign a category whose accounting type is incompatible with
        a transaction's type — specifically, an Expense-type category is never
        applied to an income transaction and a Revenue-type category is never
        applied to an expense transaction. This is the safety net against
        auto-categorization silently miscoding income transactions to an
        expense category (or vice versa) when a rule or exact-description
        match points at the wrong category. Balance-sheet category types
        (Asset/Liability/Equity) are unrestricted since they're legitimately
        used by both income and expense transactions (loan proceeds, drawings,
        transfers, etc).
        """
        if not transaction_ids:
            return 0

        CHUNK_SIZE = 500
        total_count = 0

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("SELECT type FROM categories WHERE id = ?", (category_id,))
                cat_row = cursor.fetchone()
                target_category_type = cat_row[0] if cat_row else None

                type_guard = ""
                if target_category_type == 'Expense':
                    type_guard = " AND type != 'income'"
                elif target_category_type == 'Revenue':
                    type_guard = " AND type != 'expense'"

                for i in range(0, len(transaction_ids), CHUNK_SIZE):
                    chunk = transaction_ids[i:i + CHUNK_SIZE]
                    placeholders = ','.join('?' * len(chunk))
                    cursor.execute(
                        f"UPDATE transactions SET category_id = ? WHERE id IN ({placeholders}){type_guard}",
                        [category_id] + chunk
                    )
                    total_count += cursor.rowcount

                conn.commit()

            return total_count

        except Exception as e:
            perf_logger.log_error(e, context="_bulk_update_categories")
            return 0


# Global instance management
_manager_instances: Dict[str, SmartCategorizationManager] = {}
_instance_lock = threading.Lock()


def get_smart_categorization_manager(db_path: str) -> SmartCategorizationManager:
    """
    Get smart categorization manager instance for a database.

    Args:
        db_path: Path to company database

    Returns:
        SmartCategorizationManager instance
    """
    with _instance_lock:
        if db_path not in _manager_instances:
            _manager_instances[db_path] = SmartCategorizationManager(db_path)
        return _manager_instances[db_path]


def cleanup_manager(db_path: str):
    """Remove manager instance for a database (call on company switch/close)"""
    with _instance_lock:
        instance = _manager_instances.pop(db_path, None)
    # Call clear outside _instance_lock to avoid ABBA deadlock with _groups_lock
    if instance:
        instance.clear_pending_groups()


def cleanup_all_managers():
    """Remove all manager instances (call on application exit)"""
    with _instance_lock:
        instances = list(_manager_instances.values())
        _manager_instances.clear()
    # Call clear outside _instance_lock to avoid ABBA deadlock with _groups_lock
    for instance in instances:
        instance.clear_pending_groups()
