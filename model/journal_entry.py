import logging
import sqlite3
from datetime import datetime

from model.base_model import BaseModel
from utils.db_utils import get_db_connection, add_column_if_not_exists
from utils.error_handling import DatabaseError, ValidationError, BusinessLogicError

logger = logging.getLogger(__name__)


class JournalEntry(BaseModel):
    """Model for managing journal entries with multiple transaction lines

    Core features:
    - CRUD operations for journal entries and lines
    - Edit existing entries
    - Draft/Posted status workflow
    - Reversal entries
    - Copy/duplicate entries

    Template and recurring functionality has been extracted to:
    - JournalEntryTemplate (model.journal_entry_templates)
    - RecurringJournalEntry (model.journal_entry_recurring)
    """

    # Entry status constants
    STATUS_DRAFT = 'draft'
    STATUS_POSTED = 'posted'
    STATUS_REVERSED = 'reversed'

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
        """Create journal entries and journal lines tables"""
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

        # Create indexes for better performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_journal_lines_entry_id ON journal_lines (journal_entry_id)",
            "CREATE INDEX IF NOT EXISTS idx_journal_entries_date ON journal_entries (date)",
            "CREATE INDEX IF NOT EXISTS idx_journal_entries_status ON journal_entries (status)",
        ]
        for idx_query in indexes:
            try:
                self.execute_query(idx_query)
            except Exception:
                pass  # Index may already exist

        # Add new columns to existing tables if they don't exist
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                add_column_if_not_exists(cursor, 'journal_entries', 'status', "TEXT DEFAULT 'posted'")
                add_column_if_not_exists(cursor, 'journal_entries', 'is_reversing', "BOOLEAN DEFAULT 0")
                add_column_if_not_exists(cursor, 'journal_entries', 'reversed_entry_id', "INTEGER")
                add_column_if_not_exists(cursor, 'journal_entries', 'source_template_id', "INTEGER")
                add_column_if_not_exists(cursor, 'journal_entries', 'memo', "TEXT")
                add_column_if_not_exists(cursor, 'journal_entries', 'approved_by', "TEXT")
                add_column_if_not_exists(cursor, 'journal_entries', 'approved_at', "TIMESTAMP")
                add_column_if_not_exists(cursor, 'journal_lines', 'memo', "TEXT")
                conn.commit()
        except Exception as e:
            logger.warning(f"Could not add columns during migration: {e}")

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

    def create_journal_entry(self, date, description, lines, reference="", tags="", created_by="", status=None):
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
            status (str): Entry status (STATUS_DRAFT or STATUS_POSTED). Defaults
                to STATUS_POSTED so existing callers that never passed a status
                keep their current behavior unchanged.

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

        if status is None:
            status = self.STATUS_POSTED

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Generate entry number
                entry_number = self.generate_entry_number()

                # Insert journal entry
                cursor.execute('''
                    INSERT INTO journal_entries
                    (entry_number, date, description, reference, total_debits, total_credits,
                     is_balanced, created_by, tags, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (entry_number, date, description, reference, total_debits, total_credits,
                      True, created_by, tags, status, datetime.now(), datetime.now()))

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
                           tags, created_at, updated_at, status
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
                    'updated_at': entry_row[11],
                    'status': entry_row[12] if len(entry_row) > 12 else 'posted'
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

        new_entry_id = self.create_journal_entry(
            date=new_date,
            description=f"Copy of: {original['description']}",
            lines=new_lines,
            reference=original.get('reference', ''),
            tags=original.get('tags', ''),
            created_by=original.get('created_by', ''),
            status=self.STATUS_DRAFT if as_draft else self.STATUS_POSTED,
        )

        return new_entry_id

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

    # --- Delegation to JournalEntryTemplate for backward compatibility ---

    def _get_template_manager(self):
        if not hasattr(self, '_template_mgr'):
            from model.journal_entry_templates import JournalEntryTemplate
            self._template_mgr = JournalEntryTemplate(self.db_path)
        return self._template_mgr

    def create_template(self, *args, **kwargs):
        return self._get_template_manager().create_template(*args, **kwargs)

    def get_template(self, *args, **kwargs):
        return self._get_template_manager().get_template(*args, **kwargs)

    def get_all_templates(self, *args, **kwargs):
        return self._get_template_manager().get_all_templates(*args, **kwargs)

    def create_entry_from_template(self, *args, **kwargs):
        return self._get_template_manager().create_entry_from_template(*args, **kwargs)

    def save_entry_as_template(self, *args, **kwargs):
        return self._get_template_manager().save_entry_as_template(*args, **kwargs)

    # --- Delegation to RecurringJournalEntry for backward compatibility ---

    def _get_recurring_manager(self):
        if not hasattr(self, '_recurring_mgr'):
            from model.journal_entry_recurring import RecurringJournalEntry
            self._recurring_mgr = RecurringJournalEntry(self.db_path)
        return self._recurring_mgr

    def create_recurring_entry(self, *args, **kwargs):
        return self._get_recurring_manager().create_recurring_entry(*args, **kwargs)

    def get_due_recurring_entries(self, *args, **kwargs):
        return self._get_recurring_manager().get_due_recurring_entries(*args, **kwargs)

    def process_recurring_entry(self, *args, **kwargs):
        return self._get_recurring_manager().process_recurring_entry(*args, **kwargs)

    def process_all_due_recurring_entries(self, *args, **kwargs):
        return self._get_recurring_manager().process_all_due_recurring_entries(*args, **kwargs)


# Backward-compatible re-exports
from model.journal_entry_templates import JournalEntryTemplate  # noqa: E402, F401
from model.journal_entry_recurring import RecurringJournalEntry  # noqa: E402, F401
