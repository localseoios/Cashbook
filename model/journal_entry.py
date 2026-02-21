import logging
import sqlite3
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from model.base_model import BaseModel
from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError, ValidationError, BusinessLogicError

logger = logging.getLogger(__name__)


class JournalEntry(BaseModel):
    """Model for managing journal entries with multiple transaction lines

    Enhanced features:
    - Edit existing entries
    - Draft/Posted status workflow
    - Journal entry templates
    - Recurring entries
    - Reversal entries
    - Copy/duplicate entries
    """

    # Entry status constants
    STATUS_DRAFT = 'draft'
    STATUS_POSTED = 'posted'
    STATUS_REVERSED = 'reversed'

    # Recurring frequency constants
    FREQ_DAILY = 'daily'
    FREQ_WEEKLY = 'weekly'
    FREQ_MONTHLY = 'monthly'
    FREQ_QUARTERLY = 'quarterly'
    FREQ_YEARLY = 'yearly'

    def __init__(self, db_path):
        super().__init__(db_path)
        self._table_name = "journal_entries"
        self._create_tables()

    def table_name(self):
        return self._table_name

    def fields(self):
        return [
            'id', 'entry_number', 'date', 'description', 'reference',
            'total_debits', 'total_credits', 'is_balanced', 'status',
            'is_reversing', 'reversed_entry_id', 'source_template_id',
            'memo', 'created_by', 'approved_by', 'approved_at',
            'tags', 'created_at', 'updated_at'
        ]

    def primary_key(self):
        return 'id'

    def _create_tables(self):
        """Create journal entries, journal lines, templates, and recurring tables"""
        # Create journal entries table with enhanced fields
        journal_entries_query = '''
        CREATE TABLE IF NOT EXISTS journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_number TEXT UNIQUE NOT NULL,
            date TEXT NOT NULL,
            description TEXT NOT NULL,
            reference TEXT,
            total_debits REAL NOT NULL DEFAULT 0.0,
            total_credits REAL NOT NULL DEFAULT 0.0,
            is_balanced BOOLEAN NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'posted',
            is_reversing BOOLEAN DEFAULT 0,
            reversed_entry_id INTEGER,
            source_template_id INTEGER,
            memo TEXT,
            created_by TEXT,
            approved_by TEXT,
            approved_at TIMESTAMP,
            tags TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (reversed_entry_id) REFERENCES journal_entries (id),
            FOREIGN KEY (source_template_id) REFERENCES journal_entry_templates (id)
        )
        '''
        self.execute_query(journal_entries_query)

        # Create journal lines table with enhanced fields
        journal_lines_query = '''
        CREATE TABLE IF NOT EXISTS journal_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            journal_entry_id INTEGER NOT NULL,
            line_number INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            description TEXT,
            memo TEXT,
            debit_amount REAL DEFAULT 0.0,
            credit_amount REAL DEFAULT 0.0,
            category_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (journal_entry_id) REFERENCES journal_entries (id) ON DELETE CASCADE,
            FOREIGN KEY (account_id) REFERENCES accounts (id),
            FOREIGN KEY (category_id) REFERENCES categories (id)
        )
        '''
        self.execute_query(journal_lines_query)

        # Create journal entry templates table
        templates_query = '''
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
        '''
        self.execute_query(templates_query)

        # Create template lines table
        template_lines_query = '''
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
        '''
        self.execute_query(template_lines_query)

        # Create recurring entries table
        recurring_query = '''
        CREATE TABLE IF NOT EXISTS recurring_journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            template_id INTEGER,
            description TEXT NOT NULL,
            frequency TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            next_run_date TEXT,
            last_run_date TEXT,
            total_runs INTEGER DEFAULT 0,
            max_runs INTEGER,
            is_active BOOLEAN DEFAULT 1,
            auto_post BOOLEAN DEFAULT 0,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (template_id) REFERENCES journal_entry_templates (id)
        )
        '''
        self.execute_query(recurring_query)

        # Create recurring entry lines table (for entries without template)
        recurring_lines_query = '''
        CREATE TABLE IF NOT EXISTS recurring_journal_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recurring_id INTEGER NOT NULL,
            line_number INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            description TEXT,
            debit_amount REAL DEFAULT 0.0,
            credit_amount REAL DEFAULT 0.0,
            category_id INTEGER,
            FOREIGN KEY (recurring_id) REFERENCES recurring_journal_entries (id) ON DELETE CASCADE,
            FOREIGN KEY (account_id) REFERENCES accounts (id),
            FOREIGN KEY (category_id) REFERENCES categories (id)
        )
        '''
        self.execute_query(recurring_lines_query)

        # Create indexes for better performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_journal_lines_entry_id ON journal_lines (journal_entry_id)",
            "CREATE INDEX IF NOT EXISTS idx_journal_entries_date ON journal_entries (date)",
            "CREATE INDEX IF NOT EXISTS idx_journal_entries_status ON journal_entries (status)",
            "CREATE INDEX IF NOT EXISTS idx_template_lines_template_id ON journal_template_lines (template_id)",
            "CREATE INDEX IF NOT EXISTS idx_recurring_lines_recurring_id ON recurring_journal_lines (recurring_id)"
        ]
        for idx_query in indexes:
            try:
                self.execute_query(idx_query)
            except Exception:
                pass  # Index may already exist

        # Add new columns to existing tables if they don't exist
        self._add_column_if_not_exists('journal_entries', 'status', "TEXT DEFAULT 'posted'")
        self._add_column_if_not_exists('journal_entries', 'is_reversing', "BOOLEAN DEFAULT 0")
        self._add_column_if_not_exists('journal_entries', 'reversed_entry_id', "INTEGER")
        self._add_column_if_not_exists('journal_entries', 'source_template_id', "INTEGER")
        self._add_column_if_not_exists('journal_entries', 'memo', "TEXT")
        self._add_column_if_not_exists('journal_entries', 'approved_by', "TEXT")
        self._add_column_if_not_exists('journal_entries', 'approved_at', "TIMESTAMP")
        self._add_column_if_not_exists('journal_lines', 'memo', "TEXT")

    def _add_column_if_not_exists(self, table, column, definition):
        """Add a column to a table if it doesn't exist"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute(f"PRAGMA table_info({table})")
                columns = [row[1] for row in cursor.fetchall()]
                if column not in columns:
                    cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
                    conn.commit()
        except Exception as e:
            logger.warning(f"Could not add column {column} to {table}: {e}")

    def generate_entry_number(self):
        """Generate a unique journal entry number"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get the current year
                current_year = datetime.now().year

                # Find the highest entry number for this year
                cursor.execute('''
                    SELECT entry_number FROM journal_entries
                    WHERE entry_number LIKE ?
                    ORDER BY entry_number DESC
                    LIMIT 1
                ''', (f"JE{current_year}%",))

                result = cursor.fetchone()

                if result:
                    # Extract the sequence number and increment
                    last_number = result[0]
                    sequence = int(last_number.split('-')[1]) + 1
                else:
                    # First entry of the year
                    sequence = 1

                return f"JE{current_year}-{sequence:04d}"

        except sqlite3.Error as e:
            logger.error(f"Error generating entry number: {e}")
            # Fallback to timestamp-based number
            return f"JE{datetime.now().strftime('%Y%m%d%H%M%S')}"

    def create_journal_entry(self, date, description, lines, reference="", tags="", created_by=""):
        """
        Create a new journal entry with multiple lines

        Args:
            date (str): Entry date in YYYY-MM-DD format
            description (str): Entry description
            lines (list): List of dictionaries with line details
                Each line should have: account_id, description, debit_amount, credit_amount, category_id
            reference (str): Optional reference number
            tags (str): Optional tags for categorization
            created_by (str): User who created the entry

        Returns:
            int: Journal entry ID if successful, None otherwise
        """
        if not lines:
            raise ValueError("Journal entry must have at least one line")

        # Validate that debits equal credits
        total_debits = sum(line.get('debit_amount', 0.0) for line in lines)
        total_credits = sum(line.get('credit_amount', 0.0) for line in lines)

        if abs(total_debits - total_credits) > 0.01:  # Allow for small rounding differences
            raise ValueError(f"Debits ({total_debits:.2f}) must equal credits ({total_credits:.2f})")

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Generate entry number
                entry_number = self.generate_entry_number()

                # Insert journal entry
                cursor.execute('''
                    INSERT INTO journal_entries
                    (entry_number, date, description, reference, total_debits, total_credits,
                     is_balanced, created_by, tags, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (entry_number, date, description, reference, total_debits, total_credits,
                      True, created_by, tags, datetime.now(), datetime.now()))

                journal_entry_id = cursor.lastrowid

                # Insert journal lines
                for i, line in enumerate(lines, 1):
                    cursor.execute('''
                        INSERT INTO journal_lines
                        (journal_entry_id, line_number, account_id, description,
                         debit_amount, credit_amount, category_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (journal_entry_id, i, line['account_id'], line.get('description', ''),
                          line.get('debit_amount', 0.0), line.get('credit_amount', 0.0),
                          line.get('category_id')))

                    # Update account balance based on the line
                    self._update_account_balance_for_line(cursor, line)

                conn.commit()

                # Log the creation in audit trail
                try:
                    from model.audit_trail import AuditTrail
                    audit = AuditTrail(self.db_path)
                    audit.log_action(
                        table_name="journal_entries",
                        record_id=journal_entry_id,
                        action="INSERT",
                        new_values={
                            "entry_number": entry_number,
                            "date": date,
                            "description": description,
                            "total_debits": total_debits,
                            "total_credits": total_credits
                        },
                        user_id=created_by,
                        description=f"Created journal entry {entry_number}",
                        tags=tags
                    )
                except Exception as e:
                    logger.warning(f"Failed to log audit trail: {e}")

                return journal_entry_id

        except sqlite3.Error as e:
            raise DatabaseError(f"Error creating journal entry: {str(e)}")

    def _update_account_balance_for_line(self, cursor, line):
        """Update account balance based on journal line"""
        account_id = line['account_id']
        debit_amount = line.get('debit_amount', 0.0)
        credit_amount = line.get('credit_amount', 0.0)

        # Get account classification to determine how to apply the amounts
        cursor.execute("SELECT classification FROM accounts WHERE id = ?", (account_id,))
        result = cursor.fetchone()

        if result:
            classification = result[0]

            # Calculate the net effect on the account balance
            if classification in ['Asset', 'Expense']:
                # Debit accounts: debits increase balance, credits decrease balance
                net_change = debit_amount - credit_amount
            else:
                # Credit accounts (Liability, Equity, Revenue): credits increase balance, debits decrease balance
                net_change = credit_amount - debit_amount

            # Update the account balance
            cursor.execute('''
                UPDATE accounts
                SET current_balance = current_balance + ?
                WHERE id = ?
            ''', (net_change, account_id))

    def get_journal_entry(self, entry_id):
        """Get a journal entry with all its lines"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get journal entry
                cursor.execute('''
                    SELECT id, entry_number, date, description, reference,
                           total_debits, total_credits, is_balanced, created_by,
                           tags, created_at, updated_at
                    FROM journal_entries
                    WHERE id = ?
                ''', (entry_id,))

                entry_row = cursor.fetchone()
                if not entry_row:
                    return None

                entry = {
                    'id': entry_row[0],
                    'entry_number': entry_row[1],
                    'date': entry_row[2],
                    'description': entry_row[3],
                    'reference': entry_row[4],
                    'total_debits': entry_row[5],
                    'total_credits': entry_row[6],
                    'is_balanced': entry_row[7],
                    'created_by': entry_row[8],
                    'tags': entry_row[9],
                    'created_at': entry_row[10],
                    'updated_at': entry_row[11]
                }

                # Get journal lines
                cursor.execute('''
                    SELECT jl.id, jl.line_number, jl.account_id, a.name as account_name,
                           jl.description, jl.debit_amount, jl.credit_amount,
                           jl.category_id, c.name as category_name
                    FROM journal_lines jl
                    LEFT JOIN accounts a ON jl.account_id = a.id
                    LEFT JOIN categories c ON jl.category_id = c.id
                    WHERE jl.journal_entry_id = ?
                    ORDER BY jl.line_number
                ''', (entry_id,))

                lines = []
                for line_row in cursor.fetchall():
                    lines.append({
                        'id': line_row[0],
                        'line_number': line_row[1],
                        'account_id': line_row[2],
                        'account_name': line_row[3],
                        'description': line_row[4],
                        'debit_amount': line_row[5],
                        'credit_amount': line_row[6],
                        'category_id': line_row[7],
                        'category_name': line_row[8]
                    })

                entry['lines'] = lines
                return entry

        except sqlite3.Error as e:
            logger.error(f"Error getting journal entry: {e}")
            return None

    def get_all_journal_entries(self, start_date=None, end_date=None, tags=None):
        """Get all journal entries with optional filtering"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                query = '''
                    SELECT id, entry_number, date, description, reference,
                           total_debits, total_credits, is_balanced, created_by,
                           tags, created_at, updated_at, status
                    FROM journal_entries
                    WHERE 1=1
                '''
                params = []

                if start_date:
                    query += " AND date >= ?"
                    params.append(start_date)

                if end_date:
                    query += " AND date <= ?"
                    params.append(end_date)

                if tags:
                    query += " AND tags LIKE ?"
                    params.append(f"%{tags}%")

                query += " ORDER BY date DESC, entry_number DESC"

                cursor.execute(query, params)

                entries = []
                for row in cursor.fetchall():
                    entries.append({
                        'id': row[0],
                        'entry_number': row[1],
                        'date': row[2],
                        'description': row[3],
                        'reference': row[4],
                        'total_debits': row[5],
                        'total_credits': row[6],
                        'is_balanced': row[7],
                        'created_by': row[8],
                        'tags': row[9],
                        'created_at': row[10],
                        'updated_at': row[11],
                        'status': row[12] if len(row) > 12 else 'posted'
                    })

                return entries

        except sqlite3.Error as e:
            logger.error(f"Error getting journal entries: {e}")
            return []

    def validate_journal_entry(self, entry_id):
        """Validate that a journal entry is properly balanced"""
        entry = self.get_journal_entry(entry_id)
        if not entry:
            return False, "Journal entry not found"

        total_debits = sum(line['debit_amount'] for line in entry['lines'])
        total_credits = sum(line['credit_amount'] for line in entry['lines'])

        if abs(total_debits - total_credits) > 0.01:
            return False, f"Entry is not balanced: Debits {total_debits:.2f} != Credits {total_credits:.2f}"

        return True, "Entry is balanced"

    def delete_journal_entry(self, entry_id):
        """Delete a journal entry and reverse its effects on account balances"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get the journal entry to reverse its effects
                entry = self.get_journal_entry(entry_id)
                if not entry:
                    return False

                # Reverse the effects on account balances
                for line in entry['lines']:
                    # Reverse the balance change
                    self._reverse_account_balance_for_line(cursor, line)

                # Delete journal lines first (due to foreign key constraint)
                cursor.execute("DELETE FROM journal_lines WHERE journal_entry_id = ?", (entry_id,))

                # Delete journal entry
                cursor.execute("DELETE FROM journal_entries WHERE id = ?", (entry_id,))

                conn.commit()

                # Log the deletion in audit trail
                try:
                    from model.audit_trail import AuditTrail
                    audit = AuditTrail(self.db_path)
                    audit.log_action(
                        table_name="journal_entries",
                        record_id=entry_id,
                        action="DELETE",
                        old_values={
                            "entry_number": entry['entry_number'],
                            "date": entry['date'],
                            "description": entry['description'],
                            "total_debits": entry['total_debits'],
                            "total_credits": entry['total_credits']
                        },
                        description=f"Deleted journal entry {entry['entry_number']}"
                    )
                except Exception as e:
                    logger.warning(f"Failed to log audit trail: {e}")

                return True

        except sqlite3.Error as e:
            logger.error(f"Error deleting journal entry: {e}")
            return False

    def _reverse_account_balance_for_line(self, cursor, line):
        """Reverse the account balance change for a journal line"""
        account_id = line['account_id']
        debit_amount = line.get('debit_amount', 0.0)
        credit_amount = line.get('credit_amount', 0.0)

        # Get account classification
        cursor.execute("SELECT classification FROM accounts WHERE id = ?", (account_id,))
        result = cursor.fetchone()

        if result:
            classification = result[0]

            # Calculate the reverse of the net effect
            if classification in ['Asset', 'Expense']:
                # Reverse: debits decrease balance, credits increase balance
                net_change = credit_amount - debit_amount
            else:
                # Reverse: credits decrease balance, debits increase balance
                net_change = debit_amount - credit_amount

            # Update the account balance
            cursor.execute('''
                UPDATE accounts
                SET current_balance = current_balance + ?
                WHERE id = ?
            ''', (net_change, account_id))

    # ==================== EDIT FUNCTIONALITY ====================

    def update_journal_entry(self, entry_id, date=None, description=None, lines=None,
                            reference=None, tags=None, memo=None, status=None):
        """
        Update an existing journal entry

        Args:
            entry_id (int): ID of the entry to update
            date (str): New date (optional)
            description (str): New description (optional)
            lines (list): New lines data (optional) - if provided, replaces all lines
            reference (str): New reference (optional)
            tags (str): New tags (optional)
            memo (str): New memo (optional)
            status (str): New status (optional)

        Returns:
            bool: True if successful
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get current entry
                current_entry = self.get_journal_entry(entry_id)
                if not current_entry:
                    raise ValueError(f"Journal entry {entry_id} not found")

                # Check if entry is posted - warn but allow edit
                if current_entry.get('status') == self.STATUS_POSTED:
                    # Log that a posted entry is being edited
                    logger.warning(f"Editing posted journal entry {current_entry['entry_number']}")

                # If lines are being updated, validate and process
                if lines is not None:
                    if not lines:
                        raise ValueError("Journal entry must have at least one line")

                    # Calculate new totals
                    total_debits = sum(line.get('debit_amount', 0.0) for line in lines)
                    total_credits = sum(line.get('credit_amount', 0.0) for line in lines)

                    if abs(total_debits - total_credits) > 0.01:
                        raise ValueError(f"Debits ({total_debits:.2f}) must equal credits ({total_credits:.2f})")

                    # Reverse old line effects on account balances
                    for old_line in current_entry['lines']:
                        self._reverse_account_balance_for_line(cursor, old_line)

                    # Delete old lines
                    cursor.execute("DELETE FROM journal_lines WHERE journal_entry_id = ?", (entry_id,))

                    # Insert new lines
                    for i, line in enumerate(lines, 1):
                        cursor.execute('''
                            INSERT INTO journal_lines
                            (journal_entry_id, line_number, account_id, description, memo,
                             debit_amount, credit_amount, category_id)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (entry_id, i, line['account_id'], line.get('description', ''),
                              line.get('memo', ''), line.get('debit_amount', 0.0),
                              line.get('credit_amount', 0.0), line.get('category_id')))

                        # Apply new line effects
                        self._update_account_balance_for_line(cursor, line)

                    # Update entry totals
                    cursor.execute('''
                        UPDATE journal_entries
                        SET total_debits = ?, total_credits = ?, is_balanced = 1, updated_at = ?
                        WHERE id = ?
                    ''', (total_debits, total_credits, datetime.now(), entry_id))

                # Update other fields if provided
                updates = []
                params = []

                if date is not None:
                    updates.append("date = ?")
                    params.append(date)
                if description is not None:
                    updates.append("description = ?")
                    params.append(description)
                if reference is not None:
                    updates.append("reference = ?")
                    params.append(reference)
                if tags is not None:
                    updates.append("tags = ?")
                    params.append(tags)
                if memo is not None:
                    updates.append("memo = ?")
                    params.append(memo)
                if status is not None:
                    updates.append("status = ?")
                    params.append(status)

                if updates:
                    updates.append("updated_at = ?")
                    params.append(datetime.now())
                    params.append(entry_id)

                    cursor.execute(f'''
                        UPDATE journal_entries
                        SET {", ".join(updates)}
                        WHERE id = ?
                    ''', params)

                conn.commit()

                # Log the update in audit trail
                try:
                    from model.audit_trail import AuditTrail
                    audit = AuditTrail(self.db_path)
                    audit.log_action(
                        table_name="journal_entries",
                        record_id=entry_id,
                        action="UPDATE",
                        old_values={"entry_number": current_entry['entry_number']},
                        new_values={"date": date, "description": description},
                        description=f"Updated journal entry {current_entry['entry_number']}"
                    )
                except Exception as e:
                    logger.warning(f"Failed to log audit trail: {e}")

                return True

        except sqlite3.Error as e:
            raise DatabaseError(f"Error updating journal entry: {str(e)}")

    # ==================== DUPLICATE/COPY FUNCTIONALITY ====================

    def duplicate_journal_entry(self, entry_id, new_date=None, as_draft=True):
        """
        Create a copy of an existing journal entry

        Args:
            entry_id (int): ID of the entry to duplicate
            new_date (str): Date for the new entry (default: today)
            as_draft (bool): Create as draft (default: True)

        Returns:
            int: New journal entry ID
        """
        # Get the original entry
        original = self.get_journal_entry(entry_id)
        if not original:
            raise ValueError(f"Journal entry {entry_id} not found")

        # Prepare new entry date
        if new_date is None:
            new_date = datetime.now().strftime("%Y-%m-%d")

        # Prepare lines for new entry
        new_lines = []
        for line in original['lines']:
            new_lines.append({
                'account_id': line['account_id'],
                'description': line.get('description', ''),
                'debit_amount': line.get('debit_amount', 0.0),
                'credit_amount': line.get('credit_amount', 0.0),
                'category_id': line.get('category_id')
            })

        # Create the duplicate
        status = self.STATUS_DRAFT if as_draft else self.STATUS_POSTED

        return self.create_journal_entry(
            date=new_date,
            description=f"Copy of: {original['description']}",
            lines=new_lines,
            reference=original.get('reference', ''),
            tags=original.get('tags', ''),
            created_by=original.get('created_by', ''),
            status=status
        )

    # ==================== REVERSAL ENTRY FUNCTIONALITY ====================

    def create_reversal_entry(self, entry_id, reversal_date=None, description=None):
        """
        Create a reversal entry that reverses all debits/credits of the original

        Args:
            entry_id (int): ID of the entry to reverse
            reversal_date (str): Date for the reversal (default: today)
            description (str): Custom description (default: auto-generated)

        Returns:
            int: New reversal entry ID
        """
        # Get the original entry
        original = self.get_journal_entry(entry_id)
        if not original:
            raise ValueError(f"Journal entry {entry_id} not found")

        # Check if already reversed
        if original.get('status') == self.STATUS_REVERSED:
            raise ValueError(f"Journal entry {original['entry_number']} is already reversed")

        # Prepare reversal date
        if reversal_date is None:
            reversal_date = datetime.now().strftime("%Y-%m-%d")

        # Prepare description
        if description is None:
            description = f"Reversal of {original['entry_number']}: {original['description']}"

        # Create reversed lines (swap debit/credit)
        reversal_lines = []
        for line in original['lines']:
            reversal_lines.append({
                'account_id': line['account_id'],
                'description': f"Reversal: {line.get('description', '')}",
                'debit_amount': line.get('credit_amount', 0.0),  # Swap
                'credit_amount': line.get('debit_amount', 0.0),  # Swap
                'category_id': line.get('category_id')
            })

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Create the reversal entry
                entry_number = self.generate_entry_number()

                cursor.execute('''
                    INSERT INTO journal_entries
                    (entry_number, date, description, reference, total_debits, total_credits,
                     is_balanced, status, is_reversing, reversed_entry_id, created_by, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (entry_number, reversal_date, description, f"REV-{original['entry_number']}",
                      original['total_credits'], original['total_debits'],  # Swapped
                      True, self.STATUS_POSTED, True, entry_id,
                      original.get('created_by', ''), datetime.now(), datetime.now()))

                reversal_id = cursor.lastrowid

                # Insert reversal lines
                for i, line in enumerate(reversal_lines, 1):
                    cursor.execute('''
                        INSERT INTO journal_lines
                        (journal_entry_id, line_number, account_id, description,
                         debit_amount, credit_amount, category_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (reversal_id, i, line['account_id'], line.get('description', ''),
                          line.get('debit_amount', 0.0), line.get('credit_amount', 0.0),
                          line.get('category_id')))

                    # Update account balance
                    self._update_account_balance_for_line(cursor, line)

                # Mark original entry as reversed
                cursor.execute('''
                    UPDATE journal_entries SET status = ?, updated_at = ? WHERE id = ?
                ''', (self.STATUS_REVERSED, datetime.now(), entry_id))

                conn.commit()

                # Log the reversal
                try:
                    from model.audit_trail import AuditTrail
                    audit = AuditTrail(self.db_path)
                    audit.log_action(
                        table_name="journal_entries",
                        record_id=reversal_id,
                        action="INSERT",
                        new_values={"type": "reversal", "original_entry": original['entry_number']},
                        description=f"Created reversal entry {entry_number} for {original['entry_number']}"
                    )
                except Exception as e:
                    logger.warning(f"Failed to log audit trail: {e}")

                return reversal_id

        except sqlite3.Error as e:
            raise DatabaseError(f"Error creating reversal entry: {str(e)}")

    # ==================== STATUS MANAGEMENT ====================

    def post_entry(self, entry_id, approved_by=None):
        """Post a draft entry (change status from draft to posted)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Verify entry exists and is a draft
                cursor.execute("SELECT status, entry_number FROM journal_entries WHERE id = ?", (entry_id,))
                result = cursor.fetchone()

                if not result:
                    raise ValueError(f"Journal entry {entry_id} not found")

                if result[0] != self.STATUS_DRAFT:
                    raise ValueError(f"Entry {result[1]} is not a draft (status: {result[0]})")

                # Update status
                cursor.execute('''
                    UPDATE journal_entries
                    SET status = ?, approved_by = ?, approved_at = ?, updated_at = ?
                    WHERE id = ?
                ''', (self.STATUS_POSTED, approved_by, datetime.now(), datetime.now(), entry_id))

                conn.commit()
                return True

        except sqlite3.Error as e:
            raise DatabaseError(f"Error posting journal entry: {str(e)}")

    def unpost_entry(self, entry_id):
        """Unpost an entry (change status from posted to draft)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Verify entry exists and is posted
                cursor.execute("SELECT status, entry_number FROM journal_entries WHERE id = ?", (entry_id,))
                result = cursor.fetchone()

                if not result:
                    raise ValueError(f"Journal entry {entry_id} not found")

                if result[0] != self.STATUS_POSTED:
                    raise ValueError(f"Entry {result[1]} is not posted (status: {result[0]})")

                # Update status
                cursor.execute('''
                    UPDATE journal_entries
                    SET status = ?, approved_by = NULL, approved_at = NULL, updated_at = ?
                    WHERE id = ?
                ''', (self.STATUS_DRAFT, datetime.now(), entry_id))

                conn.commit()
                return True

        except sqlite3.Error as e:
            raise DatabaseError(f"Error unposting journal entry: {str(e)}")

    # ==================== TEMPLATE MANAGEMENT ====================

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

        # Create the entry
        entry_id = self.create_journal_entry(
            date=date,
            description=description,
            lines=lines,
            reference=reference,
            status=self.STATUS_DRAFT if as_draft else self.STATUS_POSTED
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
        entry = self.get_journal_entry(entry_id)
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

    # ==================== RECURRING ENTRIES ====================

    def create_recurring_entry(self, name, description, lines, frequency, start_date,
                              end_date=None, max_runs=None, auto_post=False, created_by=""):
        """
        Create a recurring journal entry schedule

        Args:
            name (str): Name for the recurring entry
            description (str): Entry description
            lines (list): Journal lines
            frequency (str): 'daily', 'weekly', 'monthly', 'quarterly', 'yearly'
            start_date (str): Start date YYYY-MM-DD
            end_date (str): Optional end date
            max_runs (int): Optional maximum number of runs
            auto_post (bool): Auto-post entries or create as drafts
            created_by (str): User who created the schedule

        Returns:
            int: Recurring entry ID
        """
        if frequency not in [self.FREQ_DAILY, self.FREQ_WEEKLY, self.FREQ_MONTHLY,
                            self.FREQ_QUARTERLY, self.FREQ_YEARLY]:
            raise ValueError(f"Invalid frequency: {frequency}")

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Insert recurring entry
                cursor.execute('''
                    INSERT INTO recurring_journal_entries
                    (name, description, frequency, start_date, end_date, next_run_date,
                     max_runs, is_active, auto_post, created_by, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (name, description, frequency, start_date, end_date, start_date,
                      max_runs, True, auto_post, created_by, datetime.now()))

                recurring_id = cursor.lastrowid

                # Insert recurring lines
                for i, line in enumerate(lines, 1):
                    cursor.execute('''
                        INSERT INTO recurring_journal_lines
                        (recurring_id, line_number, account_id, description,
                         debit_amount, credit_amount, category_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (recurring_id, i, line['account_id'], line.get('description', ''),
                          line.get('debit_amount', 0.0), line.get('credit_amount', 0.0),
                          line.get('category_id')))

                conn.commit()
                return recurring_id

        except sqlite3.Error as e:
            raise DatabaseError(f"Error creating recurring entry: {str(e)}")

    def get_due_recurring_entries(self, as_of_date=None):
        """Get all recurring entries that are due to run"""
        if as_of_date is None:
            as_of_date = datetime.now().strftime("%Y-%m-%d")

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT id, name, description, frequency, next_run_date, auto_post
                    FROM recurring_journal_entries
                    WHERE is_active = 1
                      AND next_run_date <= ?
                      AND (end_date IS NULL OR end_date >= ?)
                      AND (max_runs IS NULL OR total_runs < max_runs)
                ''', (as_of_date, as_of_date))

                return [{'id': r[0], 'name': r[1], 'description': r[2],
                        'frequency': r[3], 'next_run_date': r[4], 'auto_post': r[5]}
                       for r in cursor.fetchall()]

        except sqlite3.Error as e:
            logger.error(f"Error getting due recurring entries: {e}")
            return []

    def process_recurring_entry(self, recurring_id):
        """Process a single recurring entry - create the journal entry and update schedule"""
        try:
            # First connection: read recurring entry details
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get recurring entry details
                cursor.execute('''
                    SELECT name, description, frequency, next_run_date, auto_post
                    FROM recurring_journal_entries WHERE id = ?
                ''', (recurring_id,))
                rec = cursor.fetchone()

                if not rec:
                    raise ValueError(f"Recurring entry {recurring_id} not found")

                name, description, frequency, next_run_date, auto_post = rec

                # Get lines
                cursor.execute('''
                    SELECT account_id, description, debit_amount, credit_amount, category_id
                    FROM recurring_journal_lines WHERE recurring_id = ?
                    ORDER BY line_number
                ''', (recurring_id,))

                lines = [{'account_id': r[0], 'description': r[1], 'debit_amount': r[2],
                         'credit_amount': r[3], 'category_id': r[4]} for r in cursor.fetchall()]

            # Create the entry
            entry_id = self.create_journal_entry(
                date=next_run_date,
                description=f"{description} (Recurring: {name})",
                lines=lines,
                reference=f"REC-{recurring_id}",
                status=self.STATUS_POSTED if auto_post else self.STATUS_DRAFT
            )

            # Calculate next run date
            next_date = datetime.strptime(next_run_date, "%Y-%m-%d")
            if frequency == self.FREQ_DAILY:
                next_date += timedelta(days=1)
            elif frequency == self.FREQ_WEEKLY:
                next_date += timedelta(weeks=1)
            elif frequency == self.FREQ_MONTHLY:
                next_date += relativedelta(months=1)
            elif frequency == self.FREQ_QUARTERLY:
                next_date += relativedelta(months=3)
            elif frequency == self.FREQ_YEARLY:
                next_date += relativedelta(years=1)

            # Second connection: update recurring entry
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    UPDATE recurring_journal_entries
                    SET next_run_date = ?, last_run_date = ?, total_runs = total_runs + 1
                    WHERE id = ?
                ''', (next_date.strftime("%Y-%m-%d"), next_run_date, recurring_id))
                conn.commit()

            return entry_id

        except Exception as e:
            raise DatabaseError(f"Error processing recurring entry: {str(e)}")

    def process_all_due_recurring_entries(self):
        """Process all recurring entries that are due"""
        due_entries = self.get_due_recurring_entries()
        results = []

        for rec in due_entries:
            try:
                entry_id = self.process_recurring_entry(rec['id'])
                results.append({'recurring_id': rec['id'], 'entry_id': entry_id, 'success': True})
            except Exception as e:
                results.append({'recurring_id': rec['id'], 'error': str(e), 'success': False})

        return results
