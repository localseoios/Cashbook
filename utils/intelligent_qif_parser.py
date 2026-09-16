"""
Intelligent QIF Parser that analyzes file structure and learns patterns
"""

import logging
import re
import json
from datetime import datetime

logger = logging.getLogger(__name__)
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict, Counter
from utils.db_utils import get_db_connection
from utils.error_handling import CashbookError


class QIFPatternAnalyzer:
    """Analyzes QIF files to detect field patterns and transaction types"""
    
    def __init__(self):
        self.transaction_type_patterns = [
            'POS', 'DD', 'AP', 'BP', 'FEE', 'FT', 'DC', 'DEP', 'CHK', 'ATM', 
            'TFR', 'INT', 'DIV', 'VISA', 'DEBIT', 'CREDIT', 'ACH', 'WIRE',
            'PURCHASE', 'PAYMENT', 'WITHDRAWAL', 'DEPOSIT', 'TRANSFER'
        ]
        
        self.date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # MM/DD/YYYY or DD/MM/YYYY
            r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',    # YYYY/MM/DD
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2}',    # MM/DD/YY
        ]
        
        self.amount_patterns = [
            r'^-?\d+\.\d{2}$',     # -123.45
            r'^-?\d+,\d{3}\.\d{2}$',  # -1,234.56
            r'^-?\d+$',            # -123
        ]

    def analyze_qif_structure(self, file_path: str) -> Dict[str, Any]:
        """Analyze QIF file structure and detect patterns"""
        
        analysis = {
            'field_usage': defaultdict(int),
            'field_patterns': defaultdict(list),
            'transaction_type_locations': defaultdict(int),
            'date_field_candidates': [],
            'amount_field_candidates': [],
            'description_field_candidates': [],
            'sample_transactions': [],
            'total_transactions': 0
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read()
        except Exception:
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    content = file.read()
            except Exception as e:
                raise CashbookError(f"Could not read QIF file: {e}")
        
        # Split into transactions
        transactions = content.split('^')
        sample_size = min(10, len(transactions) - 1)  # Analyze first 10 transactions
        
        for i, transaction in enumerate(transactions[:sample_size]):
            if not transaction.strip():
                continue
                
            lines = transaction.strip().split('\n')
            transaction_data = {}
            
            for line in lines:
                if not line.strip() or line.startswith('!'):
                    continue
                    
                field_code = line[0] if line else ''
                field_value = line[1:].strip() if len(line) > 1 else ''
                
                if field_code and field_value:
                    analysis['field_usage'][field_code] += 1
                    analysis['field_patterns'][field_code].append(field_value)
                    transaction_data[field_code] = field_value
                    
                    # Check for transaction types in any field
                    self._check_transaction_types(field_code, field_value, analysis)
                    
                    # Check for date patterns
                    if self._is_date_like(field_value):
                        if field_code not in analysis['date_field_candidates']:
                            analysis['date_field_candidates'].append(field_code)
                    
                    # Check for amount patterns
                    if self._is_amount_like(field_value):
                        if field_code not in analysis['amount_field_candidates']:
                            analysis['amount_field_candidates'].append(field_code)
                    
                    # Check for description patterns
                    if self._is_description_like(field_value):
                        if field_code not in analysis['description_field_candidates']:
                            analysis['description_field_candidates'].append(field_code)
            
            if transaction_data:
                analysis['sample_transactions'].append(transaction_data)
                analysis['total_transactions'] += 1
        
        # Rank field candidates by confidence
        analysis['date_field_candidates'] = self._rank_date_fields(analysis)
        analysis['amount_field_candidates'] = self._rank_amount_fields(analysis)
        analysis['description_field_candidates'] = self._rank_description_fields(analysis)
        
        return analysis

    def _check_transaction_types(self, field_code: str, field_value: str, analysis: Dict):
        """Check if field contains transaction type patterns"""
        value_upper = field_value.upper()
        
        # Direct match
        for pattern in self.transaction_type_patterns:
            if pattern in value_upper:
                analysis['transaction_type_locations'][field_code] += 1
                break
        
        # Pattern with prefixes (NPOS, LPOS, etc.)
        for pattern in self.transaction_type_patterns:
            if re.search(rf'\b[A-Z]?{pattern}\b', value_upper):
                analysis['transaction_type_locations'][field_code] += 1
                break

    def _is_date_like(self, value: str) -> bool:
        """Check if value looks like a date"""
        for pattern in self.date_patterns:
            if re.match(pattern, value):
                return True
        return False

    def _is_amount_like(self, value: str) -> bool:
        """Check if value looks like an amount"""
        for pattern in self.amount_patterns:
            if re.match(pattern, value):
                return True
        return False

    def _is_description_like(self, value: str) -> bool:
        """Check if value looks like a description"""
        # Descriptions are usually longer text with spaces
        return (len(value) > 5 and 
                ' ' in value and 
                not self._is_date_like(value) and 
                not self._is_amount_like(value))

    def _rank_date_fields(self, analysis: Dict) -> List[str]:
        """Rank date field candidates by confidence"""
        candidates = analysis['date_field_candidates']
        # Standard QIF date field is 'D', prioritize it
        if 'D' in candidates:
            return ['D'] + [c for c in candidates if c != 'D']
        return candidates

    def _rank_amount_fields(self, analysis: Dict) -> List[str]:
        """Rank amount field candidates by confidence"""
        candidates = analysis['amount_field_candidates']
        # Standard QIF amount field is 'T', prioritize it
        if 'T' in candidates:
            return ['T'] + [c for c in candidates if c != 'T']
        return candidates

    def _rank_description_fields(self, analysis: Dict) -> List[str]:
        """Rank description field candidates by confidence"""
        candidates = analysis['description_field_candidates']
        # Standard QIF fields: P=Payee, M=Memo, prioritize them
        priority_order = ['P', 'M']
        ranked = []
        for field in priority_order:
            if field in candidates:
                ranked.append(field)
        ranked.extend([c for c in candidates if c not in priority_order])
        return ranked


class QIFPatternLearner:
    """Learns and stores successful QIF parsing patterns"""

    def __init__(self, db_path: str = None):
        # Use global patterns database in application root
        if db_path is None:
            import os
            app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.db_path = os.path.join(app_root, "data", "qif_patterns.db")
            # Ensure data directory exists
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        else:
            self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize pattern learning database"""
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS qif_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_hash TEXT UNIQUE,
                    field_mapping TEXT,
                    transaction_type_field TEXT,
                    success_count INTEGER DEFAULT 1,
                    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    file_signature TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.commit()

    def save_pattern(self, analysis: Dict, field_mapping: Dict):
        """Save a successful parsing pattern"""
        pattern_hash = self._generate_pattern_hash(analysis)
        
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute('''
                INSERT OR REPLACE INTO qif_patterns
                (pattern_hash, field_mapping, transaction_type_field, success_count, last_used, file_signature)
                VALUES (?, ?, ?,
                        COALESCE((SELECT success_count + 1 FROM qif_patterns WHERE pattern_hash = ?), 1),
                        ?, ?)
            ''', (
                pattern_hash,
                json.dumps(field_mapping),
                field_mapping.get('transaction_type_field', ''),
                pattern_hash,
                datetime.now().isoformat(),
                self._generate_file_signature(analysis)
            ))

            conn.commit()

    def find_matching_pattern(self, analysis: Dict) -> Optional[Dict]:
        """Find a matching learned pattern"""
        file_signature = self._generate_file_signature(analysis)
        
        with get_db_connection(self.db_path) as (conn, cursor):
            # First try exact file signature match
            cursor.execute('''
                SELECT field_mapping, transaction_type_field
                FROM qif_patterns
                WHERE file_signature = ?
                ORDER BY success_count DESC, last_used DESC
                LIMIT 1
            ''', (file_signature,))

            result = cursor.fetchone()
            if result:
                return {
                    'field_mapping': json.loads(result[0]),
                    'transaction_type_field': result[1]
                }

            # Try similar patterns based on field usage
            pattern_hash = self._generate_pattern_hash(analysis)
            cursor.execute('''
                SELECT field_mapping, transaction_type_field
                FROM qif_patterns
                WHERE pattern_hash = ?
                ORDER BY success_count DESC, last_used DESC
                LIMIT 1
            ''', (pattern_hash,))

            result = cursor.fetchone()

            if result:
                return {
                    'field_mapping': json.loads(result[0]),
                    'transaction_type_field': result[1]
                }

            return None

    def _generate_pattern_hash(self, analysis: Dict) -> str:
        """Generate a hash representing the field usage pattern"""
        field_usage = analysis.get('field_usage', {})
        # Sort fields by usage frequency to create consistent hash
        sorted_fields = sorted(field_usage.items(), key=lambda x: x[1], reverse=True)
        pattern_str = '|'.join([f"{field}:{count}" for field, count in sorted_fields])
        return str(hash(pattern_str))

    def _generate_file_signature(self, analysis: Dict) -> str:
        """Generate a signature representing the file structure"""
        signature_parts = []
        
        # Field usage pattern
        field_usage = analysis.get('field_usage', {})
        signature_parts.append('fields:' + ','.join(sorted(field_usage.keys())))
        
        # Transaction type locations
        type_locations = analysis.get('transaction_type_locations', {})
        if type_locations:
            signature_parts.append('types:' + ','.join(sorted(type_locations.keys())))
        
        return '|'.join(signature_parts)


class IntelligentQIFParser:
    """Main intelligent QIF parser that combines analysis and learning"""
    
    def __init__(self, learning_db_path: str = "qif_patterns.db"):
        self.analyzer = QIFPatternAnalyzer()
        self.learner = QIFPatternLearner(learning_db_path)

    def parse_qif_file(self, file_path: str) -> Tuple[List[Dict], Dict]:
        """Parse QIF file using intelligent pattern detection"""
        
        # Step 1: Analyze file structure
        analysis = self.analyzer.analyze_qif_structure(file_path)
        
        # Step 2: Try to find learned pattern
        learned_pattern = self.learner.find_matching_pattern(analysis)
        
        # Step 3: Determine field mapping
        if learned_pattern:
            field_mapping = learned_pattern['field_mapping']
            logger.info(f"Using learned pattern for QIF parsing")
        else:
            field_mapping = self._create_field_mapping(analysis)
            logger.info(f"Creating new field mapping for QIF parsing")
        
        # Step 4: Parse transactions using field mapping
        transactions = self._parse_with_mapping(file_path, field_mapping)
        
        # Step 5: Save successful pattern for future use
        if transactions:
            self.learner.save_pattern(analysis, field_mapping)
        
        return transactions, field_mapping

    def _create_field_mapping(self, analysis: Dict) -> Dict:
        """Create field mapping based on analysis"""
        mapping = {
            'date_field': analysis['date_field_candidates'][0] if analysis['date_field_candidates'] else 'D',
            'amount_field': analysis['amount_field_candidates'][0] if analysis['amount_field_candidates'] else 'T',
            'description_fields': analysis['description_field_candidates'][:2],  # Top 2 candidates
            'transaction_type_field': '',
            'reference_field': 'N'  # Default
        }
        
        # Determine transaction type field
        type_locations = analysis.get('transaction_type_locations', {})
        if type_locations:
            # Use field with most transaction type matches
            mapping['transaction_type_field'] = max(type_locations.items(), key=lambda x: x[1])[0]
        
        return mapping

    def _parse_with_mapping(self, file_path: str, field_mapping: Dict) -> List[Dict]:
        """Parse QIF file using the determined field mapping"""
        transactions = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read()
        except Exception:
            with open(file_path, 'r', encoding='latin-1') as file:
                content = file.read()
        
        transaction_blocks = content.split('^')
        
        for block in transaction_blocks:
            if not block.strip():
                continue
                
            lines = block.strip().split('\n')
            transaction = {}
            
            for line in lines:
                if not line.strip() or line.startswith('!'):
                    continue
                    
                field_code = line[0] if line else ''
                field_value = line[1:].strip() if len(line) > 1 else ''
                
                if not field_code or not field_value:
                    continue
                
                # Map fields based on learned/detected mapping
                if field_code == field_mapping['date_field']:
                    transaction['date'] = self._parse_date(field_value)
                elif field_code == field_mapping['amount_field']:
                    transaction['amount'] = self._parse_amount(field_value)
                elif field_code in field_mapping['description_fields']:
                    if 'description_parts' not in transaction:
                        transaction['description_parts'] = []
                    transaction['description_parts'].append(field_value)
                elif field_code == field_mapping['transaction_type_field']:
                    transaction['type'] = self._extract_transaction_type(field_value)
                elif field_code == field_mapping.get('reference_field', 'N'):
                    # Check if this is actually a transaction type
                    extracted_type = self._extract_transaction_type(field_value)
                    if extracted_type:
                        transaction['type'] = extracted_type
                    else:
                        transaction['reference'] = field_value
            
            # Build final description
            if 'description_parts' in transaction:
                transaction['description'] = ' | '.join(transaction['description_parts'])
                del transaction['description_parts']
            
            # Ensure we have required fields
            if 'date' in transaction and 'amount' in transaction:
                # Set income/expense type based on amount
                amount = transaction['amount']
                transaction['income_expense_type'] = 'income' if amount > 0 else 'expense'
                transaction['original_amount'] = amount
                transaction['amount'] = abs(amount)
                
                # Default type if not found
                if 'type' not in transaction:
                    transaction['type'] = transaction['income_expense_type']
                
                transactions.append(transaction)
        
        return transactions

    def _parse_date(self, date_str: str) -> str:
        """Parse date string to standard format"""
        # Try different date formats. DD/MM first to match the rest of the
        # app (NZ/international locale) — see view/import_frame.py and
        # utils/bank_reconciliation_manager.py, which both prioritize it.
        formats = ['%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%d/%m/%y', '%m/%d/%y']
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        return date_str  # Return as-is if can't parse

    def _parse_amount(self, amount_str: str) -> float:
        """Parse amount string to float"""
        # Remove commas and convert
        clean_amount = amount_str.replace(',', '')
        try:
            return float(clean_amount)
        except ValueError:
            return 0.0

    def _extract_transaction_type(self, value: str) -> Optional[str]:
        """Extract transaction type from field value"""
        value_upper = value.upper()
        
        # Check for direct matches
        for pattern in self.analyzer.transaction_type_patterns:
            if pattern == value_upper:
                return pattern
            # Check with prefix (NPOS -> POS)
            if value_upper.startswith('N') and value_upper[1:] == pattern:
                return pattern
            if value_upper.startswith('L') and value_upper[1:] == pattern:
                return pattern
            # Check if pattern is contained in value
            if pattern in value_upper:
                return pattern
        
        return None
