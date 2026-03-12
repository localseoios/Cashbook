import logging
import threading
import time
from typing import Dict, List, Optional, Callable
from model.similarity_engine_optimized import OptimizedSimilarityEngine
from model.rules_engine import RulesEngine
from model.category import Category
from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError, BusinessLogicError

logger = logging.getLogger(__name__)


class AutoCategorizationService:
    """
    Background service for automatic transaction categorization.
    Detects similar transactions and triggers user-friendly categorization suggestions.
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.similarity_engine = OptimizedSimilarityEngine(db_path)
        self.rules_engine = RulesEngine(db_path)
        self.category_model = Category(db_path)
        
        # Configuration — require exact description match
        self.min_similar_transactions = 2  # Minimum similar transactions to trigger suggestion
        self.auto_apply_threshold = 0.98   # Auto-apply only for near-exact description match
        self.min_similarity_for_suggestion = 0.95  # Only suggest when descriptions nearly identical
        self.suggestion_callbacks = []     # Callbacks for UI notifications
        
        # State
        self.is_enabled = True
        self.processing_queue = []
        self.processing_lock = threading.Lock()
        
    def register_suggestion_callback(self, callback: Callable):
        """Register a callback function for categorization suggestions"""
        self.suggestion_callbacks.append(callback)
    
    def enable_service(self, enabled: bool = True):
        """Enable or disable the auto-categorization service"""
        self.is_enabled = enabled
    
    def process_new_transaction(self, transaction_id: int, transaction_data: Dict = None):
        """
        Process a newly added transaction for auto-categorization.
        
        Args:
            transaction_id: ID of the new transaction
            transaction_data: Optional transaction data to avoid database lookup
        """
        if not self.is_enabled:
            return
        
        try:
            # Get transaction data if not provided
            if not transaction_data:
                transaction_data = self._get_transaction_by_id(transaction_id)
                if not transaction_data:
                    return
            
            # Skip if already categorized
            if transaction_data.get('category_id'):
                return
            
            # Try existing rules first
            category_id = self._apply_existing_rules(transaction_data)
            if category_id:
                self._update_transaction_category(transaction_id, category_id)
                return
            
            # Find similar transactions with stricter filtering
            similar_transactions = self.similarity_engine.find_similar_transactions(
                transaction_data, limit=10  # Reduced limit for better quality
            )

            # Filter out transactions with low similarity scores
            high_quality_similar = [
                t for t in similar_transactions
                if t.get('similarity_score', 0) >= self.min_similarity_for_suggestion
            ]

            # Only proceed if we have enough high-quality matches (at least 2)
            if len(high_quality_similar) >= 2:  # Explicitly require at least 2 matches
                scores = [f"{t.get('similarity_score', 0):.2f}" for t in high_quality_similar[:3]]
                logger.debug(f"Found {len(high_quality_similar)} high-quality similar transactions (scores: {scores})")
                self._handle_similar_transactions(transaction_data, high_quality_similar)
            else:
                logger.debug(f"Not enough high-quality similar transactions found. Found {len(similar_transactions)} total, {len(high_quality_similar)} high-quality (need at least 2)")
                
        except Exception as e:
            logger.error(f"Error in auto-categorization: {str(e)}")
    
    def process_imported_transactions(self, transaction_ids: List[int], progress_callback: Optional[Callable] = None):
        """
        Process multiple imported transactions for batch auto-categorization.

        Args:
            transaction_ids: List of transaction IDs to process
            progress_callback: Optional callback(current, total) for progress updates
        """
        if not self.is_enabled:
            return

        try:
            # Batch-fetch all transactions in a single query instead of N+1
            transactions = self._get_transactions_by_ids(transaction_ids)
            transactions = [t for t in transactions if not t.get('category_id')]

            if progress_callback:
                progress_callback(len(transaction_ids), len(transaction_ids) * 5)

            if not transactions:
                return

            # Create progress wrapper for grouping (remaining 80% of work)
            def grouping_progress(current, total):
                if progress_callback:
                    # Map grouping progress to 20-100% of total progress
                    offset = len(transaction_ids)  # 20% already done
                    remaining_work = len(transaction_ids) * 4  # 80% remaining
                    progress = offset + int((current / total) * remaining_work)
                    progress_callback(progress, len(transaction_ids) * 5)

            # Group similar transactions using OPTIMIZED method with progress reporting
            groups = self.similarity_engine.group_similar_transactions_optimized(
                transactions,
                progress_callback=grouping_progress
            )

            # Process each group (require at least min_similar_transactions + 1 for target)
            min_group_size = self.min_similar_transactions + 1  # Target + minimum similar
            total_groups = len(groups)
            valid_groups = 0
            skipped_groups = 0

            logger.info(f"=== SMART CATEGORIZATION ANALYSIS ===")
            logger.info(f"Total groups found: {total_groups}")
            logger.info(f"Minimum group size required: {min_group_size} (1 target + {self.min_similar_transactions} similar)")
            logger.info(f"Similarity threshold: {self.min_similarity_for_suggestion}")

            for group_key, group_transactions in groups.items():
                group_size = len(group_transactions)
                logger.debug(f"Group '{group_key}': {group_size} transactions")

                if group_size >= min_group_size:  # 1 target + at least min_similar_transactions
                    # Use the first transaction as representative (target)
                    representative = group_transactions[0]
                    similar_in_group = group_transactions[1:]  # Other similar transactions

                    # Double-check we have at least min_similar_transactions
                    if len(similar_in_group) >= self.min_similar_transactions:
                        logger.debug(f"  Valid group - triggering suggestion dialog")
                        valid_groups += 1
                        self._handle_similar_transactions(representative, similar_in_group)
                    else:
                        logger.debug(f"  Skipped: only {len(similar_in_group)} similar transaction(s), need {self.min_similar_transactions}")
                        skipped_groups += 1
                else:
                    logger.debug(f"  Skipped: only {group_size} total transactions (need {min_group_size}+)")
                    skipped_groups += 1

            logger.info(f"=== RESULTS ===")
            logger.info(f"Valid groups (showing dialogs): {valid_groups}")
            logger.info(f"Skipped groups: {skipped_groups}")
            logger.info(f"================")

            # Report completion
            if progress_callback:
                progress_callback(len(transaction_ids) * 5, len(transaction_ids) * 5)

        except Exception as e:
            logger.error(f"Error in batch auto-categorization: {str(e)}")
    
    def _apply_existing_rules(self, transaction_data: Dict, cached_rules=None) -> Optional[int]:
        """Apply existing rules to a transaction.
        Pass cached_rules for batch operations to avoid re-fetching per transaction."""
        try:
            transaction_type = str(transaction_data.get('type', ''))
            description = str(transaction_data.get('description', ''))
            amount = transaction_data.get('amount', 0)

            return self.rules_engine.apply_rules(transaction_type, description, amount,
                                                  cached_rules=cached_rules)

        except Exception:
            return None
    
    def _handle_similar_transactions(self, target_transaction: Dict, similar_transactions: List[Dict]):
        """Handle similar transactions found for a target transaction"""

        # CRITICAL VALIDATION: Ensure we have at least min_similar_transactions
        # (not counting the target transaction itself)
        if len(similar_transactions) < self.min_similar_transactions:
            logger.debug(f"VALIDATION FAILED: Only {len(similar_transactions)} similar transaction(s), need at least {self.min_similar_transactions}")
            return

        logger.debug(f"VALIDATION PASSED: {len(similar_transactions)} similar transactions found")
        logger.debug(f"   Target: {target_transaction.get('description', 'Unknown')}")
        for i, trans in enumerate(similar_transactions[:3], 1):  # Show first 3
            score = trans.get('similarity_score', 0)
            logger.debug(f"   Similar {i}: {trans.get('description', 'Unknown')} (similarity: {score:.2f})")

        # Check if we should auto-apply based on high similarity
        high_similarity_transactions = [
            t for t in similar_transactions
            if t.get('similarity_score', 0) >= self.auto_apply_threshold
        ]

        # Check if similar transactions have consistent categories
        categorized_similar = [t for t in similar_transactions if t.get('category_id')]
        
        if categorized_similar:
            # Find the most common category
            category_counts = {}
            for transaction in categorized_similar:
                cat_id = transaction['category_id']
                category_counts[cat_id] = category_counts.get(cat_id, 0) + 1
            
            # Get the most frequent category
            most_common_category = max(category_counts.items(), key=lambda x: x[1])
            category_id, count = most_common_category
            
            # Auto-apply if high confidence
            confidence = count / len(categorized_similar)
            if confidence >= 0.8 and len(high_similarity_transactions) >= 2:
                # Auto-apply the category
                target_id = target_transaction.get('id')
                if target_id:
                    self._update_transaction_category(target_id, category_id)
                    # Pass similar_transactions to avoid redundant full-table scan
                    self._create_auto_rule(target_transaction, category_id, similar_transactions)
                return
        
        # Trigger suggestion dialog for user input
        self._trigger_categorization_suggestion(target_transaction, similar_transactions)
    
    def _trigger_categorization_suggestion(self, target_transaction: Dict, similar_transactions: List[Dict]):
        """Trigger categorization suggestion dialog"""

        # PERFORMANCE FIX: Don't recalculate similarities - they should already exist!
        # Only calculate if genuinely missing (which should never happen)
        missing_count = 0
        for transaction in similar_transactions:
            if 'similarity_score' not in transaction:
                missing_count += 1
                # This should never happen - log as warning
                similarity = self.similarity_engine._calculate_similarity(
                    target_transaction.get('description', ''),
                    "",
                    target_transaction.get('amount', 0),
                    transaction.get('description', ''),
                    "",
                    transaction.get('amount', 0)
                )
                transaction['similarity_score'] = similarity
                logger.warning(f"Had to recalculate similarity for {transaction.get('description', 'Unknown')}: {similarity:.3f}")

        if missing_count > 0:
            logger.warning(f"{missing_count} transactions were missing similarity scores - this indicates a bug in similarity detection")

        suggestion_data = {
            'target_transaction': target_transaction,
            'similar_transactions': similar_transactions,
            'suggested_patterns': self.similarity_engine.suggest_category_patterns(
                [target_transaction] + similar_transactions
            ),
            'available_categories': self._get_available_categories()
        }

        # Notify all registered callbacks
        for callback in self.suggestion_callbacks:
            try:
                callback(suggestion_data)
            except Exception as e:
                logger.error(f"Error in suggestion callback: {str(e)}")
    
    def apply_categorization_choice(self, target_transaction_id: int, category_id: int, 
                                  similar_transaction_ids: List[int], create_rule: bool = True,
                                  rule_pattern: str = None):
        """
        Apply user's categorization choice to transactions and optionally create a rule.
        
        Args:
            target_transaction_id: ID of the target transaction
            category_id: Selected category ID
            similar_transaction_ids: IDs of similar transactions to categorize
            create_rule: Whether to create an automatic rule
            rule_pattern: Custom pattern for the rule (if None, auto-generate)
        """
        try:
            # Update target transaction
            self._update_transaction_category(target_transaction_id, category_id)
            
            # Update similar transactions
            for tid in similar_transaction_ids:
                self._update_transaction_category(tid, category_id)
            
            # Create automatic rule if requested
            if create_rule:
                target_transaction = self._get_transaction_by_id(target_transaction_id)
                if target_transaction:
                    if rule_pattern:
                        rule_id = self._create_custom_rule(rule_pattern, category_id)
                    else:
                        rule_id = self._create_enhanced_auto_rule(target_transaction, category_id)

                    if rule_id:
                        logger.info(f"Successfully created automatic rule ID {rule_id} for future similar transactions")
                    else:
                        logger.warning("Failed to create automatic rule - future imports may require manual categorization")

            logger.info(f"Applied categorization: {len(similar_transaction_ids) + 1} transactions updated, rule created: {create_rule}")

        except Exception as e:
            raise BusinessLogicError(f"Error applying categorization choice: {str(e)}")

    def _create_enhanced_auto_rule(self, transaction_data: Dict, category_id: int):
        """
        Create an enhanced automatic rule that will be properly saved and applied to future imports.
        Returns the rule ID if successful, None if failed.
        """
        try:
            description = str(transaction_data.get('description', '')).strip()
            transaction_type = str(transaction_data.get('type', '')).strip()

            if not description:
                logger.warning("No description available for rule creation")
                return None

            # Create rules based on description only
            rules_created = []

            # Rule: Based on description keywords
            if description and len(description) >= 5:
                try:
                    # Extract meaningful keywords from description
                    keywords = self._extract_keywords(description)
                    if keywords:
                        # Use the most significant keyword
                        main_keyword = keywords[0]

                        # Check for existing exact or covering rule before creating
                        if not self._rule_exists(main_keyword):
                            rule_name = f"Auto-Rule: {main_keyword}"
                            rule_id = self.rules_engine.add_rule(
                                name=rule_name,
                                pattern=main_keyword,
                                category_id=category_id,
                                is_regex=False,
                                is_case_sensitive=False,
                                priority=5  # Medium priority for description-based rules
                            )
                            if rule_id:
                                rules_created.append(rule_id)
                                logger.info(f"Created description-based rule: '{main_keyword}' -> category {category_id}")
                        else:
                            logger.info(f"Rule already exists for pattern: '{main_keyword}'")
                except Exception as e:
                    logger.error(f"Failed to create description-based rule: {e}")

            # Return the first successful rule ID
            return rules_created[0] if rules_created else None

        except Exception as e:
            logger.error(f"Error creating enhanced auto rule: {e}")
            return None

    def _extract_keywords(self, description: str) -> List[str]:
        """Extract meaningful keywords from transaction description"""
        try:
            # Clean and normalize description
            desc = description.upper().strip()

            # Remove common noise words
            noise_words = {'THE', 'AND', 'OR', 'AT', 'TO', 'FROM', 'FOR', 'WITH', 'BY', 'IN', 'ON', 'OF'}

            # Split into words and filter
            words = [word.strip() for word in desc.split() if len(word.strip()) >= 3]
            keywords = [word for word in words if word not in noise_words]

            # Sort by length (longer words are usually more specific)
            keywords.sort(key=len, reverse=True)

            return keywords[:3]  # Return top 3 keywords

        except Exception:
            return []

    def _create_auto_rule(self, transaction_data: Dict, category_id: int,
                          similar_transactions: List[Dict] = None):
        """Create an intelligent automatic rule based on transaction data.
        Accepts pre-computed similar_transactions to avoid redundant full-table scan."""
        try:
            description = str(transaction_data.get('description', '')).strip()
            transaction_type = str(transaction_data.get('type', '')).strip()

            # Use pre-computed similar transactions if available, otherwise fetch
            if similar_transactions is None:
                similar_transactions = self.similarity_engine.find_similar_transactions(
                    transaction_data, limit=10
                )

            # Add the target transaction to the analysis
            all_transactions = [transaction_data] + similar_transactions

            # Generate intelligent patterns
            patterns = self._generate_intelligent_patterns(all_transactions)

            if not patterns:
                # Fallback to simple pattern creation
                patterns = self._generate_simple_patterns(transaction_data)

            # Create the best pattern as a rule
            if patterns:
                best_pattern = patterns[0]  # Patterns are sorted by quality

                # Check if similar rule already exists
                if not self._rule_exists(best_pattern['pattern']):
                    self.rules_engine.add_rule(
                        name=best_pattern['name'],
                        pattern=best_pattern['pattern'],
                        category_id=category_id,
                        is_regex=best_pattern.get('is_regex', False),
                        is_case_sensitive=best_pattern.get('is_case_sensitive', False),
                        priority=best_pattern.get('priority', 5)
                    )

        except Exception as e:
            logger.error(f"Error creating auto rule: {str(e)}")

    def _generate_intelligent_patterns(self, transactions: List[Dict]) -> List[Dict]:
        """Generate intelligent patterns from multiple transactions"""
        patterns = []

        if len(transactions) < 2:
            return patterns

        # Extract text data
        descriptions = [str(t.get('description', '')) for t in transactions]

        # Generate patterns for descriptions only
        desc_patterns = self._extract_common_patterns(descriptions, 'description')
        patterns.extend(desc_patterns)

        # Sort patterns by quality score
        patterns.sort(key=lambda x: x['quality_score'], reverse=True)

        return patterns[:3]  # Return top 3 patterns

    def _extract_common_patterns(self, texts: List[str], field_type: str) -> List[Dict]:
        """Extract common patterns from text data"""
        patterns = []

        if not texts or len(texts) < 2:
            return patterns

        # Remove empty texts
        texts = [t.strip() for t in texts if t.strip()]
        if len(texts) < 2:
            return patterns

        # Find exact matches
        exact_matches = self._find_exact_matches(texts)
        for match in exact_matches:
            patterns.append({
                'pattern': match,
                'name': f"Auto: {match[:30]}",
                'field_type': field_type,
                'quality_score': 0.9,
                'is_regex': False,
                'is_case_sensitive': False,
                'priority': 7
            })

        # Find prefix patterns (use wildcard mode, not regex)
        prefix_patterns = self._find_prefix_patterns(texts)
        for pattern in prefix_patterns:
            if len(pattern) >= 4:  # Minimum meaningful prefix
                patterns.append({
                    'pattern': f"{pattern}*",
                    'name': f"Auto: {pattern}*",
                    'field_type': field_type,
                    'quality_score': 0.8,
                    'is_regex': False,  # Use wildcard matching, not regex
                    'is_case_sensitive': False,
                    'priority': 6
                })

        # Find keyword patterns
        keyword_patterns = self._find_keyword_patterns(texts)
        for pattern in keyword_patterns:
            patterns.append({
                'pattern': f".*{pattern}.*",
                'name': f"Auto: Contains '{pattern}'",
                'field_type': field_type,
                'quality_score': 0.7,
                'is_regex': True,
                'is_case_sensitive': False,
                'priority': 5
            })

        return patterns

    def _find_exact_matches(self, texts: List[str]) -> List[str]:
        """Find exact matches across all texts"""
        if not texts:
            return []

        # Count occurrences of each text
        text_counts = {}
        for text in texts:
            text_lower = text.lower()
            text_counts[text_lower] = text_counts.get(text_lower, 0) + 1

        # Return texts that appear more than once
        matches = []
        for text, count in text_counts.items():
            if count > 1 and len(text) >= 3:
                # Return the original case version
                for original in texts:
                    if original.lower() == text:
                        matches.append(original)
                        break

        return matches

    def _find_prefix_patterns(self, texts: List[str]) -> List[str]:
        """Find common prefixes in texts"""
        if len(texts) < 2:
            return []

        prefixes = []

        # Compare each pair of texts
        for i, text1 in enumerate(texts):
            for text2 in texts[i+1:]:
                # Find common prefix
                prefix = ""
                for j in range(min(len(text1), len(text2))):
                    if text1[j].lower() == text2[j].lower():
                        prefix += text1[j]
                    else:
                        break

                # Add meaningful prefixes
                if len(prefix) >= 4 and prefix.strip():
                    prefixes.append(prefix.strip())

        # Return unique prefixes
        return list(set(prefixes))

    def _find_keyword_patterns(self, texts: List[str]) -> List[str]:
        """Find common keywords in texts"""
        import re

        # Extract words from all texts
        all_words = []
        for text in texts:
            words = re.findall(r'\b\w+\b', text.lower())
            all_words.extend(words)

        # Count word occurrences
        word_counts = {}
        for word in all_words:
            if len(word) >= 3:  # Minimum word length
                word_counts[word] = word_counts.get(word, 0) + 1

        # Find words that appear in multiple texts
        keywords = []
        for word, count in word_counts.items():
            if count > 1 and word not in ['the', 'and', 'or', 'but', 'for', 'with', 'from']:
                keywords.append(word)

        return keywords[:5]  # Return top 5 keywords

    def _generate_simple_patterns(self, transaction_data: Dict) -> List[Dict]:
        """Generate simple patterns as fallback"""
        patterns = []

        description = str(transaction_data.get('description', '')).strip()

        # Description-based pattern
        if description and len(description) >= 5:
            words = description.split()
            if len(words) >= 2:
                pattern = ' '.join(words[:min(3, len(words))])
                patterns.append({
                    'pattern': pattern,
                    'name': f"Auto: {pattern[:30]}",
                    'field_type': 'description',
                    'quality_score': 0.5,
                    'is_regex': False,
                    'is_case_sensitive': False,
                    'priority': 4
                })

        return patterns

    def _rule_exists(self, pattern: str) -> bool:
        """Check if a similar rule already exists"""
        try:
            existing_rules = self.rules_engine.get_all_rules()
            pattern_lower = pattern.lower()

            for rule in existing_rules:
                existing_pattern = rule['pattern'].lower()

                # Check for exact match
                if existing_pattern == pattern_lower:
                    return True

                # Check for very similar patterns
                if self._patterns_are_similar(existing_pattern, pattern_lower):
                    return True

            return False

        except Exception:
            return False

    def _patterns_are_similar(self, pattern1: str, pattern2: str) -> bool:
        """Check if two patterns are very similar"""
        from difflib import SequenceMatcher

        # Calculate similarity
        similarity = SequenceMatcher(None, pattern1, pattern2).ratio()

        # Consider patterns similar if they're 90% alike
        return similarity >= 0.9
    
    def _create_custom_rule(self, pattern: str, category_id: int):
        """Create a custom rule with specified pattern"""
        try:
            rule_name = f"Custom: {pattern[:30]}"
            
            self.rules_engine.add_rule(
                name=rule_name,
                pattern=pattern,
                category_id=category_id,
                is_regex=False,
                is_case_sensitive=False,
                priority=7  # Higher priority for user-created rules
            )
            
        except Exception as e:
            logger.error(f"Error creating custom rule: {str(e)}")
    
    def _get_transactions_by_ids(self, transaction_ids: List[int]) -> List[Dict]:
        """Batch-fetch transactions by IDs in a single query"""
        if not transaction_ids:
            return []
        try:
            results = []
            # Process in chunks of 500 to avoid SQLite variable limit
            chunk_size = 500
            for i in range(0, len(transaction_ids), chunk_size):
                chunk = transaction_ids[i:i + chunk_size]
                placeholders = ','.join('?' * len(chunk))
                with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                    cursor.execute(f"""
                        SELECT t.*, c.name as category_name
                        FROM transactions t
                        LEFT JOIN categories c ON t.category_id = c.id
                        WHERE t.id IN ({placeholders})
                    """, chunk)
                    results.extend(dict(row) for row in cursor.fetchall())
            return results
        except Exception:
            return []

    def _get_transaction_by_id(self, transaction_id: int) -> Optional[Dict]:
        """Get transaction data by ID"""
        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute("""
                    SELECT t.*, c.name as category_name
                    FROM transactions t
                    LEFT JOIN categories c ON t.category_id = c.id
                    WHERE t.id = ?
                """, (transaction_id,))

                result = cursor.fetchone()

            return dict(result) if result else None

        except Exception:
            return None
    
    def _update_transaction_category(self, transaction_id: int, category_id: int):
        """Update transaction category"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute(
                    "UPDATE transactions SET category_id = ? WHERE id = ?",
                    (category_id, transaction_id)
                )
                conn.commit()

        except Exception as e:
            logger.error(f"Error updating transaction category: {str(e)}")
    
    def _get_available_categories(self) -> List[Dict]:
        """Get all available categories"""
        try:
            return self.category_model.get_all_categories()
        except Exception:
            return []
    
    def get_statistics(self) -> Dict:
        """Get auto-categorization statistics"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Count auto-generated rules
                cursor.execute("SELECT COUNT(*) FROM import_rules WHERE name LIKE 'Auto:%'")
                auto_rules_count = cursor.fetchone()[0]

                # Count categorized transactions
                cursor.execute("SELECT COUNT(*) FROM transactions WHERE category_id IS NOT NULL")
                categorized_count = cursor.fetchone()[0]

                # Count total transactions
                cursor.execute("SELECT COUNT(*) FROM transactions")
                total_count = cursor.fetchone()[0]

            return {
                'auto_rules_count': auto_rules_count,
                'categorized_transactions': categorized_count,
                'total_transactions': total_count,
                'categorization_rate': (categorized_count / total_count * 100) if total_count > 0 else 0
            }

        except Exception:
            return {
                'auto_rules_count': 0,
                'categorized_transactions': 0,
                'total_transactions': 0,
                'categorization_rate': 0
            }
