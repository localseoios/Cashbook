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
        self.similarity_threshold = 0.6  # Minimum similarity score to consider a match
        self.exact_match_score = 1.0
        self.partial_match_score = 0.8
        self.pattern_match_score = 0.7
        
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
        """Calculate similarity score between two transactions"""
        
        # Initialize scores
        desc_score = 0.0
        type_score = 0.0
        amount_score = 0.0
        
        # Description similarity (weighted 50%)
        desc_score = self._calculate_text_similarity(desc1, desc2)
        
        # Type similarity (weighted 30%)
        type_score = self._calculate_text_similarity(type1, type2)
        
        # Amount similarity (weighted 20%)
        if amount1 > 0 and amount2 > 0:
            amount_diff = abs(amount1 - amount2) / max(amount1, amount2)
            amount_score = max(0, 1.0 - amount_diff)
        
        # Weighted final score
        final_score = (desc_score * 0.5) + (type_score * 0.3) + (amount_score * 0.2)
        
        return final_score
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text strings using multiple methods"""
        
        if not text1 or not text2:
            return 0.0
        
        text1_lower = text1.lower()
        text2_lower = text2.lower()
        
        # Exact match
        if text1_lower == text2_lower:
            return self.exact_match_score
        
        # Check for substring matches
        if text1_lower in text2_lower or text2_lower in text1_lower:
            return self.partial_match_score
        
        # Sequence matching for similar patterns
        sequence_score = SequenceMatcher(None, text1_lower, text2_lower).ratio()
        
        # Pattern-based matching (common prefixes, suffixes, keywords)
        pattern_score = self._calculate_pattern_similarity(text1_lower, text2_lower)
        
        # Return the highest score
        return max(sequence_score, pattern_score)
    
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
