import logging
import sqlite3
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError, ValidationError

logger = logging.getLogger(__name__)


class RecurringJournalEntry:
    """Model for managing recurring journal entry schedules"""

    # Recurring frequency constants
    FREQ_DAILY = 'daily'
    FREQ_WEEKLY = 'weekly'
    FREQ_MONTHLY = 'monthly'
    FREQ_QUARTERLY = 'quarterly'
    FREQ_YEARLY = 'yearly'

    def __init__(self, db_path):
        self.db_path = db_path
        self._create_tables()

    def _create_tables(self):
        """Create recurring entry tables if they don't exist"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Create recurring entries table
                cursor.execute('''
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
                ''')

                # Create recurring entry lines table (for entries without template)
                cursor.execute('''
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
                ''')

                # Create indexes
                try:
                    cursor.execute(
                        "CREATE INDEX IF NOT EXISTS idx_recurring_lines_recurring_id "
                        "ON recurring_journal_lines (recurring_id)"
                    )
                except Exception as e:
                    logger.debug(f"Suppressed: {e}")

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error creating recurring entry tables: {e}")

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
        from model.journal_entry import JournalEntry

        try:
            reference = f"REC-{recurring_id}"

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

                # Idempotency check: the entry for this run may already
                # exist if a previous run crashed after creating it but
                # before advancing the schedule below (two separate
                # writes, not one atomic transaction - create_journal_entry
                # opens its own connection). Without this, a retry would
                # create a second entry for the same recurring_id/date.
                cursor.execute('''
                    SELECT id FROM journal_entries
                    WHERE reference = ? AND date = ?
                ''', (reference, next_run_date))
                existing = cursor.fetchone()

                # Get lines
                cursor.execute('''
                    SELECT account_id, description, debit_amount, credit_amount, category_id
                    FROM recurring_journal_lines WHERE recurring_id = ?
                    ORDER BY line_number
                ''', (recurring_id,))

                lines = [{'account_id': r[0], 'description': r[1], 'debit_amount': r[2],
                          'credit_amount': r[3], 'category_id': r[4]} for r in cursor.fetchall()]

            if existing:
                entry_id = existing[0]
                logger.warning(
                    "Recurring entry %s already created journal entry %s for %s "
                    "(schedule wasn't advanced last run) - reusing it instead of "
                    "creating a duplicate.", recurring_id, entry_id, next_run_date
                )
            else:
                # Create the entry using JournalEntry
                je = JournalEntry(self.db_path)
                entry_id = je.create_journal_entry(
                    date=next_run_date,
                    description=f"{description} (Recurring: {name})",
                    lines=lines,
                    reference=reference,
                    status=JournalEntry.STATUS_POSTED if auto_post else JournalEntry.STATUS_DRAFT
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
