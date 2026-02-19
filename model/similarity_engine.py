import re
import sqlite3
from difflib import SequenceMatcher
from collections import defaultdict
from typing import List, Dict, Tuple, Optional


class SimilarityDetectionEngine:
    """
    Advanced similarity detection engine for transaction categorization.
    Combines exact, partial, and pattern-based matching with intelligent scoring.
    """
    
    def __init__(self, db_path):
        self.db_path = db_path
        self.similarity_threshold = 0.75  # Balanced threshold for precise but not too strict matching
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
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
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
            conn.close()
            
            # Calculate similarity scores
            similar_transactions = []
            target_desc = str(target_transaction.get('description', '')).strip()
            target_type = str(target_transaction.get('type', '')).strip()
            target_amount = float(target_transaction.get('amount', 0))
            
            for transaction in all_transactions:
                similarity_score = self._calculate_similarity(
                    target_desc, target_type, target_amount,
                    str(transaction.get('description', '')).strip(),
                    str(transaction.get('type', '')).strip(),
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
            raise Exception(f"Error finding similar transactions: {str(e)}")
    
    def _calculate_similarity(self, desc1: str, type1: str, amount1: float,
                            desc2: str, type2: str, amount2: float) -> float:
        """Calculate similarity score between two transactions with stricter matching"""

        # CRITICAL: Transactions of different types must NOT be grouped together
        # e.g., income "Visa" and expense "Visa" are completely different transactions
        type1_clean = self._clean_text(type1)
        type2_clean = self._clean_text(type2)
        if type1_clean and type2_clean and type1_clean != type2_clean:
            return 0.0

        # Clean and normalize text
        desc1_clean = self._clean_text(desc1)
        desc2_clean = self._clean_text(desc2)

        # If descriptions are too short, require exact match
        if len(desc1_clean) < 5 or len(desc2_clean) < 5:
            if desc1_clean != desc2_clean:
                return 0.0

        # Initialize scores
        desc_score = 0.0
        type_score = 0.0
        amount_score = 0.0

        # Description similarity (weighted 70% - more important)
        desc_score = self._calculate_text_similarity_strict(desc1_clean, desc2_clean)

        # Type similarity (weighted 20%)
        type_score = self._calculate_text_similarity_strict(type1_clean, type2_clean)

        # Amount similarity (weighted 10% - less important)
        if amount1 > 0 and amount2 > 0:
            amount_diff = abs(amount1 - amount2) / max(amount1, amount2)
            # Only consider amounts similar if within 50% of each other
            if amount_diff <= 0.5:
                amount_score = max(0, 1.0 - amount_diff)
            else:
                amount_score = 0.0

        # Weighted final score with stricter requirements
        final_score = (desc_score * 0.7) + (type_score * 0.2) + (amount_score * 0.1)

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
        import re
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
        import re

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
    
    def _calculate_pattern_similarity(self, text1: str, text2: str) -> float:
        """Calculate pattern-based similarity"""
        
        # Extract meaningful words (remove common words)
        common_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        
        words1 = set(re.findall(r'\b\w+\b', text1.lower())) - common_words
        words2 = set(re.findall(r'\b\w+\b', text2.lower())) - common_words
        
        if not words1 or not words2:
            return 0.0
        
        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        if union == 0:
            return 0.0
        
        jaccard_score = intersection / union
        
        # Check for common patterns (prefixes, suffixes)
        pattern_bonus = 0.0
        
        # Common prefix check
        for i in range(min(len(text1), len(text2))):
            if text1[i] != text2[i]:
                break
            if i >= 3:  # At least 4 character prefix
                pattern_bonus += 0.1
                break
        
        # Common suffix check
        for i in range(1, min(len(text1), len(text2)) + 1):
            if text1[-i] != text2[-i]:
                break
            if i >= 3:  # At least 4 character suffix
                pattern_bonus += 0.1
                break
        
        return min(1.0, jaccard_score + pattern_bonus)
    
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
                    str(transaction.get('type', '')),
                    float(transaction.get('amount', 0)),
                    str(other_transaction.get('description', '')),
                    str(other_transaction.get('type', '')),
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
        
        # Extract common patterns from descriptions
        descriptions = [str(t.get('description', '')) for t in transactions]
        types = [str(t.get('type', '')) for t in transactions]
        
        # Find common substrings in descriptions
        common_desc_patterns = self._find_common_patterns(descriptions)
        common_type_patterns = self._find_common_patterns(types)
        
        # Create pattern suggestions
        for pattern in common_desc_patterns:
            if len(pattern) >= 3:  # Minimum pattern length
                patterns.append({
                    'pattern': pattern,
                    'field': 'description',
                    'confidence': len([d for d in descriptions if pattern.lower() in d.lower()]) / len(descriptions),
                    'matches': len([d for d in descriptions if pattern.lower() in d.lower()])
                })
        
        for pattern in common_type_patterns:
            if len(pattern) >= 2:  # Minimum pattern length for types
                patterns.append({
                    'pattern': pattern,
                    'field': 'type',
                    'confidence': len([t for t in types if pattern.lower() in t.lower()]) / len(types),
                    'matches': len([t for t in types if pattern.lower() in t.lower()])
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
