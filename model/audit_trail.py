import logging
import sqlite3
from datetime import datetime
from model.base_model import BaseModel
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class AuditTrail(BaseModel):
    """Model for managing audit trail and transaction tagging"""

    def __init__(self, db_path):
        super().__init__(db_path)
        self._table_name = "audit_trail"
        self._create_tables()

    def table_name(self):
        return self._table_name

    def fields(self):
        return [
            'id', 'table_name', 'record_id', 'action', 'old_values', 'new_values',
            'user_id', 'timestamp', 'ip_address', 'session_id', 'tags'
        ]

    def primary_key(self):
        return 'id'

    def _create_tables(self):
        """Create audit trail and transaction tags tables"""
        # Create audit trail table
        audit_trail_query = '''
        CREATE TABLE IF NOT EXISTS audit_trail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_name TEXT NOT NULL,
            record_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            old_values TEXT,
            new_values TEXT,
            user_id TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address TEXT,
            session_id TEXT,
            tags TEXT,
            description TEXT
        )
        '''
        self.execute_query(audit_trail_query)

        # Create transaction tags table
        transaction_tags_query = '''
        CREATE TABLE IF NOT EXISTS transaction_tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id INTEGER,
            journal_entry_id INTEGER,
            tag_name TEXT NOT NULL,
            tag_value TEXT,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (transaction_id) REFERENCES transactions (id) ON DELETE CASCADE,
            FOREIGN KEY (journal_entry_id) REFERENCES journal_entries (id) ON DELETE CASCADE
        )
        '''
        self.execute_query(transaction_tags_query)

        # Create indexes for better performance
        index_queries = [
            'CREATE INDEX IF NOT EXISTS idx_audit_trail_table_record ON audit_trail (table_name, record_id)',
            'CREATE INDEX IF NOT EXISTS idx_audit_trail_timestamp ON audit_trail (timestamp)',
            'CREATE INDEX IF NOT EXISTS idx_transaction_tags_transaction ON transaction_tags (transaction_id)',
            'CREATE INDEX IF NOT EXISTS idx_transaction_tags_journal ON transaction_tags (journal_entry_id)',
            'CREATE INDEX IF NOT EXISTS idx_transaction_tags_name ON transaction_tags (tag_name)'
        ]
        
        for query in index_queries:
            self.execute_query(query)

    def log_action(self, table_name, record_id, action, old_values=None, new_values=None, 
                   user_id=None, description=None, tags=None):
        """
        Log an action to the audit trail
        
        Args:
            table_name (str): Name of the table affected
            record_id (int): ID of the record affected
            action (str): Action performed (INSERT, UPDATE, DELETE)
            old_values (dict): Old values before change
            new_values (dict): New values after change
            user_id (str): User who performed the action
            description (str): Description of the action
            tags (str): Comma-separated tags
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Convert dictionaries to JSON strings
                old_values_json = str(old_values) if old_values else None
                new_values_json = str(new_values) if new_values else None

                cursor.execute('''
                    INSERT INTO audit_trail
                    (table_name, record_id, action, old_values, new_values,
                     user_id, timestamp, description, tags)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (table_name, record_id, action, old_values_json, new_values_json,
                      user_id, datetime.now(), description, tags))

                conn.commit()
                return cursor.lastrowid

        except sqlite3.Error as e:
            logger.error(f"Error logging audit action: {e}")
            return None

    def get_audit_trail(self, table_name=None, record_id=None, start_date=None, end_date=None,
                       user_id=None, action=None, limit=100):
        """
        Get audit trail records with optional filtering
        
        Args:
            table_name (str): Filter by table name
            record_id (int): Filter by record ID
            start_date (str): Start date for filtering (YYYY-MM-DD)
            end_date (str): End date for filtering (YYYY-MM-DD)
            user_id (str): Filter by user ID
            action (str): Filter by action type
            limit (int): Maximum number of records to return
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                query = '''
                    SELECT id, table_name, record_id, action, old_values, new_values,
                           user_id, timestamp, description, tags
                    FROM audit_trail
                    WHERE 1=1
                '''
                params = []

                if table_name:
                    query += " AND table_name = ?"
                    params.append(table_name)

                if record_id:
                    query += " AND record_id = ?"
                    params.append(record_id)

                if start_date:
                    query += " AND DATE(timestamp) >= ?"
                    params.append(start_date)

                if end_date:
                    query += " AND DATE(timestamp) <= ?"
                    params.append(end_date)

                if user_id:
                    query += " AND user_id = ?"
                    params.append(user_id)

                if action:
                    query += " AND action = ?"
                    params.append(action)

                query += " ORDER BY timestamp DESC LIMIT ?"
                params.append(limit)

                cursor.execute(query, params)

                audit_records = []
                for row in cursor.fetchall():
                    audit_records.append({
                        'id': row[0],
                        'table_name': row[1],
                        'record_id': row[2],
                        'action': row[3],
                        'old_values': row[4],
                        'new_values': row[5],
                        'user_id': row[6],
                        'timestamp': row[7],
                        'description': row[8],
                        'tags': row[9]
                    })

                return audit_records

        except sqlite3.Error as e:
            logger.error(f"Error getting audit trail: {e}")
            return []
