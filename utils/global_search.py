"""
Global Search System for Cashbook Application
Provides comprehensive search across all data types with intelligent ranking and filtering
"""
import logging
import sqlite3
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import json

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class SearchResult:
    """Represents a single search result with metadata"""
    
    def __init__(self, result_type: str, item_id: str, title: str, description: str, 
                 relevance_score: float, data: Dict[str, Any], table_name: str = None):
        self.result_type = result_type  # 'transaction', 'client', 'account', etc.
        self.item_id = item_id
        self.title = title
        self.description = description
        self.relevance_score = relevance_score
        self.data = data  # Full data dictionary
        self.table_name = table_name
        self.matched_fields = []  # Fields that matched the search
        
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'result_type': self.result_type,
            'item_id': self.item_id,
            'title': self.title,
            'description': self.description,
            'relevance_score': self.relevance_score,
            'data': self.data,
            'table_name': self.table_name,
            'matched_fields': self.matched_fields
        }


class GlobalSearchManager:
    """
    Comprehensive global search manager for the Cashbook application
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.search_history = []
        self.max_history_items = 50
        
        # Search configuration
        self.search_types = {
            'transactions': {
                'table': 'transactions',
                'fields': ['description', 'amount', 'date', 'category_name', 'account_name'],
                'title_field': 'description',
                'description_template': '{date} - ${amount:.2f} ({category_name})'
            },
            'clients': {
                'table': 'clients',
                'fields': ['name', 'company_name', 'email', 'phone', 'address'],
                'title_field': 'name',
                'description_template': '{company_name} - {email}'
            },
            'accounts': {
                'table': 'accounts',
                'fields': ['name', 'type', 'currency', 'description'],
                'title_field': 'name',
                'description_template': '{type} Account - {currency}'
            },
            'categories': {
                'table': 'categories',
                'fields': ['name', 'type'],
                'title_field': 'name',
                'description_template': '{type} Category'
            },
            'invoices': {
                'table': 'invoices',
                'fields': ['invoice_number', 'client_name', 'description', 'amount'],
                'title_field': 'invoice_number',
                'description_template': '{client_name} - ${amount:.2f}'
            },
            'bills': {
                'table': 'bills',
                'fields': ['payee', 'description', 'amount', 'due_date'],
                'title_field': 'payee',
                'description_template': '${amount:.2f} due {due_date}'
            }
        }
    
    def search(self, query: str, search_types: List[str] = None, limit: int = 50, 
               min_relevance: float = 0.1) -> List[SearchResult]:
        """
        Perform global search across specified data types
        
        Args:
            query: Search query string
            search_types: List of data types to search (None for all)
            limit: Maximum number of results
            min_relevance: Minimum relevance score to include
            
        Returns:
            List of SearchResult objects sorted by relevance
        """
        if not query or len(query.strip()) < 2:
            return []
        
        query = query.strip().lower()
        
        # Add to search history
        self._add_to_history(query)
        
        # Determine which types to search
        if search_types is None:
            search_types = list(self.search_types.keys())
        
        all_results = []
        
        # Search each data type
        for search_type in search_types:
            if search_type in self.search_types:
                results = self._search_data_type(query, search_type)
                all_results.extend(results)
        
        # Filter by minimum relevance
        filtered_results = [r for r in all_results if r.relevance_score >= min_relevance]
        
        # Sort by relevance score (descending)
        filtered_results.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # Apply limit
        return filtered_results[:limit]
    
    def _search_data_type(self, query: str, search_type: str) -> List[SearchResult]:
        """Search within a specific data type"""
        config = self.search_types[search_type]
        results = []
        
        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Build search query
                table = config['table']
                fields = config['fields']

                # Create WHERE clause for text search
                where_conditions = []
                params = []

                for field in fields:
                    where_conditions.append(f"{field} LIKE ?")
                    params.append(f"%{query}%")

                where_clause = " OR ".join(where_conditions)

                # Execute search query with LIMIT to prevent unbounded results
                sql = f"SELECT * FROM {table} WHERE {where_clause} LIMIT 10000"
                cursor.execute(sql, params)
                rows = cursor.fetchall()

                # Process results
                for row in rows:
                    row_dict = dict(row)
                    relevance_score = self._calculate_relevance(query, row_dict, fields)

                    # Create title and description
                    title = str(row_dict.get(config['title_field'], 'Unknown'))
                    description = self._format_description(row_dict, config['description_template'])

                    # Create search result
                    result = SearchResult(
                        result_type=search_type,
                        item_id=str(row_dict.get('id', '')),
                        title=title,
                        description=description,
                        relevance_score=relevance_score,
                        data=row_dict,
                        table_name=table
                    )

                    # Find matched fields
                    result.matched_fields = self._find_matched_fields(query, row_dict, fields)

                    results.append(result)

        except sqlite3.Error as e:
            logger.error(f"Database error in search: {e}")
        
        return results
    
    def _calculate_relevance(self, query: str, row_data: Dict, fields: List[str]) -> float:
        """Calculate relevance score for a search result"""
        max_score = 0.0
        query_words = query.lower().split()
        
        for field in fields:
            field_value = str(row_data.get(field, '')).lower()
            field_score = 0.0
            
            # Exact match gets highest score
            if query in field_value:
                field_score = 1.0
            else:
                # Word-based matching
                word_matches = 0
                for word in query_words:
                    if word in field_value:
                        word_matches += 1
                
                if query_words:
                    field_score = word_matches / len(query_words) * 0.8
            
            # Boost score for title fields
            if field in ['name', 'description', 'invoice_number']:
                field_score *= 1.2
            
            max_score = max(max_score, field_score)
        
        return min(max_score, 1.0)  # Cap at 1.0
    
    def _format_description(self, row_data: Dict, template: str) -> str:
        """Format description using template"""
        try:
            return template.format(**row_data)
        except (KeyError, ValueError):
            # Fallback to basic description
            return f"ID: {row_data.get('id', 'Unknown')}"
    
    def _find_matched_fields(self, query: str, row_data: Dict, fields: List[str]) -> List[str]:
        """Find which fields matched the search query"""
        matched = []
        query_lower = query.lower()
        
        for field in fields:
            field_value = str(row_data.get(field, '')).lower()
            if query_lower in field_value:
                matched.append(field)
        
        return matched
    
    def _add_to_history(self, query: str):
        """Add search query to history"""
        # Remove if already exists
        if query in self.search_history:
            self.search_history.remove(query)
        
        # Add to beginning
        self.search_history.insert(0, query)
        
        # Trim to max size
        if len(self.search_history) > self.max_history_items:
            self.search_history = self.search_history[:self.max_history_items]
    
    def get_search_history(self) -> List[str]:
        """Get recent search history"""
        return self.search_history.copy()
    
    def clear_search_history(self):
        """Clear search history"""
        self.search_history.clear()
    
    def search_suggestions(self, partial_query: str, limit: int = 10) -> List[str]:
        """Get search suggestions based on partial query and history"""
        if not partial_query:
            return self.search_history[:limit]
        
        partial_lower = partial_query.lower()
        suggestions = []
        
        # Find matching history items
        for item in self.search_history:
            if partial_lower in item.lower():
                suggestions.append(item)
                if len(suggestions) >= limit:
                    break
        
        return suggestions
    
    def advanced_search(self, criteria: Dict[str, Any]) -> List[SearchResult]:
        """
        Perform advanced search with multiple criteria

        Args:
            criteria: Dictionary with search criteria like:
                {
                    'query': 'search text',
                    'types': ['transactions', 'clients'],
                    'date_from': '2024-01-01',
                    'date_to': '2024-12-31',
                    'amount_min': 100.0,
                    'amount_max': 1000.0,
                    'category': 'Office Supplies',
                    'account': 'Business Checking'
                }
        """
        # Get search parameters
        query = criteria.get('query', '').strip().lower()
        search_types = criteria.get('types', list(self.search_types.keys()))
        limit = criteria.get('max_results', 100)
        min_relevance = criteria.get('min_relevance', 0.1)

        # Add to search history if there's a query
        if query:
            self._add_to_history(query)

        all_results = []

        # Search each data type with advanced criteria
        for search_type in search_types:
            if search_type in self.search_types:
                results = self._advanced_search_data_type(query, search_type, criteria)
                all_results.extend(results)

        # Filter by minimum relevance
        filtered_results = [r for r in all_results if r.relevance_score >= min_relevance]

        # Sort results
        sort_by = criteria.get('sort_by', 'relevance')
        sort_order = criteria.get('sort_order', 'desc')

        if sort_by == 'relevance':
            filtered_results.sort(key=lambda x: x.relevance_score, reverse=(sort_order == 'desc'))
        elif sort_by == 'date':
            filtered_results.sort(
                key=lambda x: x.data.get('date', ''),
                reverse=(sort_order == 'desc')
            )
        elif sort_by == 'amount':
            filtered_results.sort(
                key=lambda x: float(x.data.get('amount', 0)),
                reverse=(sort_order == 'desc')
            )
        elif sort_by == 'name':
            filtered_results.sort(
                key=lambda x: x.title.lower(),
                reverse=(sort_order == 'desc')
            )
        elif sort_by == 'type':
            filtered_results.sort(
                key=lambda x: x.result_type,
                reverse=(sort_order == 'desc')
            )

        # Apply limit
        return filtered_results[:limit]

    def _advanced_search_data_type(self, query: str, search_type: str, criteria: Dict[str, Any]) -> List[SearchResult]:
        """Advanced search within a specific data type with additional criteria"""
        config = self.search_types[search_type]
        results = []

        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Build advanced search query
                table = config['table']
                fields = config['fields']

                # Validate table name against known tables BEFORE building query
                VALID_TABLES = {'transactions', 'clients', 'accounts', 'categories',
                               'invoices', 'bills', 'journal_entries'}
                if table not in VALID_TABLES:
                    return results

                # Start building WHERE clause
                where_conditions = []
                params = []

                # Text search conditions
                if query:
                    text_conditions = []
                    case_sensitive = criteria.get('case_sensitive', False)
                    whole_words = criteria.get('whole_words', False)
                    regex_search = criteria.get('regex_search', False)

                    for field in fields:
                        if regex_search:
                            # Use REGEXP if supported (SQLite with regex extension)
                            text_conditions.append(f"{field} REGEXP ?")
                            params.append(query if case_sensitive else f"(?i){query}")
                        elif whole_words:
                            # Word boundary search
                            pattern = f"\\b{query}\\b" if case_sensitive else f"(?i)\\b{query}\\b"
                            text_conditions.append(f"{field} LIKE ?")
                            params.append(f"%{query}%")
                        else:
                            # Standard LIKE search
                            if case_sensitive:
                                text_conditions.append(f"{field} LIKE ? COLLATE BINARY")
                            else:
                                text_conditions.append(f"{field} LIKE ?")
                            params.append(f"%{query}%")

                    if text_conditions:
                        where_conditions.append(f"({' OR '.join(text_conditions)})")

                # Amount range conditions (for financial data)
                if search_type in ['transactions', 'invoices', 'bills']:
                    amount_min = criteria.get('amount_min')
                    amount_max = criteria.get('amount_max')

                    if amount_min is not None:
                        where_conditions.append("amount >= ?")
                        params.append(amount_min)

                    if amount_max is not None:
                        where_conditions.append("amount <= ?")
                        params.append(amount_max)

                # Date range conditions
                date_from = criteria.get('date_from')
                date_to = criteria.get('date_to')
                date_field = criteria.get('date_field', 'date')

                # Validate date_field against allowed column names
                ALLOWED_DATE_FIELDS = {'date', 'created_date', 'due_date', 'created_at', 'updated_at', 'statement_date', 'cleared_date', 'payment_date'}
                if date_field not in ALLOWED_DATE_FIELDS:
                    date_field = 'date'

                if date_from:
                    where_conditions.append(f"{date_field} >= ?")
                    params.append(date_from)

                if date_to:
                    where_conditions.append(f"{date_field} <= ?")
                    params.append(date_to)

                # Category filter (for transactions)
                if search_type == 'transactions' and criteria.get('category'):
                    where_conditions.append("category_name = ?")
                    params.append(criteria['category'])

                # Account filter (for transactions)
                if search_type == 'transactions' and criteria.get('account'):
                    where_conditions.append("account_name = ?")
                    params.append(criteria['account'])

                # Transaction type filter
                if search_type == 'transactions' and criteria.get('transaction_type'):
                    where_conditions.append("type = ?")
                    params.append(criteria['transaction_type'])

                # Reconciliation status filter
                if search_type == 'transactions' and 'reconciled' in criteria:
                    where_conditions.append("reconciled = ?")
                    params.append(1 if criteria['reconciled'] else 0)

                # Field-specific searches (validate field names as safe SQL identifiers)
                field_searches = criteria.get('field_searches', {})
                for field, value in field_searches.items():
                    if field in fields and re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', field):
                        where_conditions.append(f"{field} LIKE ?")
                        params.append(f"%{value}%")

                # Build final query with LIMIT to prevent unbounded results
                if where_conditions:
                    where_clause = " AND ".join(where_conditions)
                    sql = f"SELECT * FROM {table} WHERE {where_clause} LIMIT 10000"
                else:
                    sql = f"SELECT * FROM {table} LIMIT 10000"

                # Execute search query
                cursor.execute(sql, params)
                rows = cursor.fetchall()

                # Process results
                for row in rows:
                    row_dict = dict(row)

                    # Calculate relevance score
                    if query:
                        relevance_score = self._calculate_relevance(query, row_dict, fields)
                    else:
                        relevance_score = 1.0  # No text search, all results are equally relevant

                    # Boost relevance for exact matches in specific criteria
                    if criteria.get('category') and row_dict.get('category_name') == criteria['category']:
                        relevance_score *= 1.2

                    if criteria.get('account') and row_dict.get('account_name') == criteria['account']:
                        relevance_score *= 1.2

                    # Create title and description
                    title = str(row_dict.get(config['title_field'], 'Unknown'))
                    description = self._format_description(row_dict, config['description_template'])

                    # Create search result
                    result = SearchResult(
                        result_type=search_type,
                        item_id=str(row_dict.get('id', '')),
                        title=title,
                        description=description,
                        relevance_score=min(relevance_score, 1.0),  # Cap at 1.0
                        data=row_dict,
                        table_name=table
                    )

                    # Find matched fields
                    if query:
                        result.matched_fields = self._find_matched_fields(query, row_dict, fields)

                    results.append(result)

        except sqlite3.Error as e:
            logger.error(f"Database error in advanced search: {e}")

        return results


class SearchHistoryManager:
    """Manages persistent search history storage"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_history_table()
    
    def _ensure_history_table(self):
        """Ensure search history table exists"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS search_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        query TEXT NOT NULL,
                        search_type TEXT,
                        result_count INTEGER,
                        timestamp TEXT NOT NULL,
                        user_id TEXT
                    )
                ''')

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error creating search history table: {e}")
    
    def save_search(self, query: str, search_type: str = None,
                   result_count: int = 0, user_id: str = None):
        """Save a search to history"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    INSERT INTO search_history (query, search_type, result_count, timestamp, user_id)
                    VALUES (?, ?, ?, ?, ?)
                ''', (query, search_type, result_count, datetime.now().isoformat(), user_id))

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error saving search history: {e}")
    
    def get_recent_searches(self, limit: int = 20, user_id: str = None) -> List[Dict]:
        """Get recent searches"""
        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                if user_id:
                    cursor.execute('''
                        SELECT * FROM search_history
                        WHERE user_id = ? OR user_id IS NULL
                        ORDER BY timestamp DESC
                        LIMIT ?
                    ''', (user_id, limit))
                else:
                    cursor.execute('''
                        SELECT * FROM search_history
                        ORDER BY timestamp DESC
                        LIMIT ?
                    ''', (limit,))

                return [dict(row) for row in cursor.fetchall()]

        except sqlite3.Error as e:
            logger.error(f"Error getting search history: {e}")
            return []
