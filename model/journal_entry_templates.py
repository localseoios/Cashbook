import logging
import sqlite3
from datetime import datetime

from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError, ValidationError

logger = logging.getLogger(__name__)


class JournalEntryTemplate:
    """Model for managing journal entry templates"""

    def __init__(self, db_path):
        self.db_path = db_path
        self._create_tables()

    def _create_tables(self):
        """Create template-related tables if they don't exist"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Create journal entry templates table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS journal_entry_templates (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT UNIQUE NOT NULL,
                        description TEXT,
                        default_description TEXT,
                        is_active BOOLEAN DEFAULT 1,
                        usage_count INTEGER DEFAULT 0,
                        created_by TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                # Create template lines table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS journal_template_lines (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        template_id INTEGER NOT NULL,
                        line_number INTEGER NOT NULL,
                        account_id INTEGER NOT NULL,
                        description TEXT,
                        debit_amount REAL DEFAULT 0.0,
                        credit_amount REAL DEFAULT 0.0,
                        is_debit_variable BOOLEAN DEFAULT 0,
                        is_credit_variable BOOLEAN DEFAULT 0,
                        category_id INTEGER,
                        FOREIGN KEY (template_id) REFERENCES journal_entry_templates (id) ON DELETE CASCADE,
                        FOREIGN KEY (account_id) REFERENCES accounts (id),
                        FOREIGN KEY (category_id) REFERENCES categories (id)
                    )
                ''')

                # Create indexes
                try:
                    cursor.execute(
                        "CREATE INDEX IF NOT EXISTS idx_template_lines_template_id "
                        "ON journal_template_lines (template_id)"
                    )
                except Exception:
                    pass

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error creating template tables: {e}")

    def create_template(self, name, description, lines, default_description="", created_by=""):
        """
        Create a journal entry template

        Args:
            name (str): Template name (unique)
            description (str): Template description
            lines (list): Template lines with account_id, description, amounts, variable flags
            default_description (str): Default entry description when using template
            created_by (str): User who created the template

        Returns:
            int: Template ID
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Insert template
                cursor.execute('''
                    INSERT INTO journal_entry_templates
                    (name, description, default_description, created_by, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (name, description, default_description, created_by, datetime.now(), datetime.now()))

                template_id = cursor.lastrowid

                # Insert template lines
                for i, line in enumerate(lines, 1):
                    cursor.execute('''
                        INSERT INTO journal_template_lines
                        (template_id, line_number, account_id, description,
                         debit_amount, credit_amount, is_debit_variable, is_credit_variable, category_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (template_id, i, line['account_id'], line.get('description', ''),
                          line.get('debit_amount', 0.0), line.get('credit_amount', 0.0),
                          line.get('is_debit_variable', False), line.get('is_credit_variable', False),
                          line.get('category_id')))

                conn.commit()
                return template_id

        except sqlite3.IntegrityError:
            raise ValueError(f"Template with name '{name}' already exists")
        except sqlite3.Error as e:
            raise DatabaseError(f"Error creating template: {str(e)}")

    def get_template(self, template_id):
        """Get a template with all its lines"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT id, name, description, default_description, is_active,
                           usage_count, created_by, created_at
                    FROM journal_entry_templates
                    WHERE id = ?
                ''', (template_id,))

                row = cursor.fetchone()
                if not row:
                    return None

                template = {
                    'id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'default_description': row[3],
                    'is_active': row[4],
                    'usage_count': row[5],
                    'created_by': row[6],
                    'created_at': row[7]
                }

                # Get template lines
                cursor.execute('''
                    SELECT tl.id, tl.line_number, tl.account_id, a.name as account_name,
                           a.account_number, tl.description, tl.debit_amount, tl.credit_amount,
                           tl.is_debit_variable, tl.is_credit_variable, tl.category_id
                    FROM journal_template_lines tl
                    LEFT JOIN accounts a ON tl.account_id = a.id
                    WHERE tl.template_id = ?
                    ORDER BY tl.line_number
                ''', (template_id,))

                template['lines'] = []
                for line_row in cursor.fetchall():
                    template['lines'].append({
                        'id': line_row[0],
                        'line_number': line_row[1],
                        'account_id': line_row[2],
                        'account_name': line_row[3],
                        'account_number': line_row[4],
                        'description': line_row[5],
                        'debit_amount': line_row[6],
                        'credit_amount': line_row[7],
                        'is_debit_variable': line_row[8],
                        'is_credit_variable': line_row[9],
                        'category_id': line_row[10]
                    })

                return template

        except sqlite3.Error as e:
            logger.error(f"Error getting template: {e}")
            return None

    def get_all_templates(self, active_only=True):
        """Get all templates"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                query = '''
                    SELECT id, name, description, default_description, is_active, usage_count
                    FROM journal_entry_templates
                '''
                if active_only:
                    query += " WHERE is_active = 1"
                query += " ORDER BY usage_count DESC, name"

                cursor.execute(query)

                templates = []
                for row in cursor.fetchall():
                    templates.append({
                        'id': row[0],
                        'name': row[1],
                        'description': row[2],
                        'default_description': row[3],
                        'is_active': row[4],
                        'usage_count': row[5]
                    })

                return templates

        except sqlite3.Error as e:
            logger.error(f"Error getting templates: {e}")
            return []

    def create_entry_from_template(self, template_id, date, variable_amounts=None,
                                   description=None, reference="", as_draft=False):
        """
        Create a journal entry from a template

        Args:
            template_id (int): Template ID to use
            date (str): Entry date
            variable_amounts (dict): Dict of {line_number: amount} for variable lines
            description (str): Custom description (uses template default if not provided)
            reference (str): Reference number
            as_draft (bool): Create as draft

        Returns:
            int: New entry ID
        """
        from model.journal_entry import JournalEntry

        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")

        variable_amounts = variable_amounts or {}

        # Build lines from template
        lines = []
        for tl in template['lines']:
            line = {
                'account_id': tl['account_id'],
                'description': tl.get('description', ''),
                'category_id': tl.get('category_id'),
                'debit_amount': 0.0,
                'credit_amount': 0.0
            }

            # Handle variable amounts
            if tl.get('is_debit_variable') and tl['line_number'] in variable_amounts:
                line['debit_amount'] = float(variable_amounts[tl['line_number']])
            else:
                line['debit_amount'] = tl.get('debit_amount', 0.0)

            if tl.get('is_credit_variable') and tl['line_number'] in variable_amounts:
                line['credit_amount'] = float(variable_amounts[tl['line_number']])
            else:
                line['credit_amount'] = tl.get('credit_amount', 0.0)

            lines.append(line)

        # Use template default description if not provided
        if description is None:
            description = template.get('default_description') or template['name']

        # Create the entry using JournalEntry
        je = JournalEntry(self.db_path)
        entry_id = je.create_journal_entry(
            date=date,
            description=description,
            lines=lines,
            reference=reference,
            status=JournalEntry.STATUS_DRAFT if as_draft else JournalEntry.STATUS_POSTED
        )

        # Update template usage count
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    UPDATE journal_entry_templates
                    SET usage_count = usage_count + 1, updated_at = ?
                    WHERE id = ?
                ''', (datetime.now(), template_id))

                # Also link the entry to the template
                cursor.execute('''
                    UPDATE journal_entries SET source_template_id = ? WHERE id = ?
                ''', (template_id, entry_id))

                conn.commit()
        except Exception:
            pass  # Non-critical update

        return entry_id

    def save_entry_as_template(self, entry_id, template_name, template_description=""):
        """Save an existing journal entry as a template"""
        from model.journal_entry import JournalEntry

        je = JournalEntry(self.db_path)
        entry = je.get_journal_entry(entry_id)
        if not entry:
            raise ValueError(f"Journal entry {entry_id} not found")

        lines = []
        for line in entry['lines']:
            lines.append({
                'account_id': line['account_id'],
                'description': line.get('description', ''),
                'debit_amount': line.get('debit_amount', 0.0),
                'credit_amount': line.get('credit_amount', 0.0),
                'category_id': line.get('category_id'),
                'is_debit_variable': False,
                'is_credit_variable': False
            })

        return self.create_template(
            name=template_name,
            description=template_description,
            lines=lines,
            default_description=entry['description'],
            created_by=entry.get('created_by', '')
        )
