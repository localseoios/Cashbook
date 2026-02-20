import logging
import sqlite3
import json
from datetime import datetime
from difflib import SequenceMatcher
from model.base_model import BaseModel

logger = logging.getLogger(__name__)


class BankReconciliationSession(BaseModel):
    """
    Enhanced Bank Reconciliation Model with professional accounting features:

    Features:
    - Cleared/Outstanding transaction tracking
    - Reconciliation adjustments (bank fees, interest, NSF, errors)
    - Opening balance verification
    - Outstanding items report
    - Per-transaction notes and documentation
    - Reconciliation locking for audit compliance
    - Variance analysis and reporting
    """

    # Status constants
    STATUS_PENDING = 'pending'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_LOCKED = 'locked'

    # Adjustment types
    ADJ_BANK_FEE = 'bank_fee'
    ADJ_INTEREST_EARNED = 'interest_earned'
    ADJ_INTEREST_PAID = 'interest_paid'
    ADJ_NSF_CHECK = 'nsf_check'
    ADJ_DEPOSIT_ERROR = 'deposit_error'
    ADJ_WITHDRAWAL_ERROR = 'withdrawal_error'
    ADJ_OTHER = 'other'

    # Transaction clearance status
    CLEAR_CLEARED = 'cleared'
    CLEAR_OUTSTANDING = 'outstanding'
    CLEAR_IN_TRANSIT = 'in_transit'

    def __init__(self, db_path, id=None, account_id=None, statement_date=None,
                 statement_balance=0.0, book_balance=0.0, difference=0.0,
                 status='pending', created_by=None, notes=None):
        super().__init__(db_path)
        self.id = id
        self.account_id = account_id
        self.statement_date = statement_date
        self.statement_balance = statement_balance
        self.book_balance = book_balance
        self.difference = difference
        self.status = status
        self.created_by = created_by
        self.notes = notes
        self._ensure_enhanced_tables()

    def table_name(self):
        return "bank_reconciliation_sessions"

    def fields(self):
        return ["id", "account_id", "statement_date", "statement_balance", "book_balance",
                "difference", "status", "created_date", "completed_date", "created_by", "notes",
                "opening_balance", "adjusted_book_balance", "is_locked", "locked_by", "locked_at"]

    def primary_key(self):
        return "id"

    def _ensure_enhanced_tables(self):
        """Create enhanced tables for professional reconciliation"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Reconciliation adjustments table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reconciliation_adjustments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reconciliation_session_id INTEGER NOT NULL,
                    adjustment_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount REAL NOT NULL,
                    date TEXT NOT NULL,
                    reference TEXT,
                    create_journal_entry BOOLEAN DEFAULT 0,
                    journal_entry_id INTEGER,
                    created_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (reconciliation_session_id)
                        REFERENCES bank_reconciliation_sessions (id) ON DELETE CASCADE,
                    FOREIGN KEY (journal_entry_id) REFERENCES journal_entries (id)
                )
            ''')

            # Transaction clearance tracking table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transaction_clearance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id INTEGER NOT NULL,
                    reconciliation_session_id INTEGER NOT NULL,
                    clearance_status TEXT NOT NULL DEFAULT 'outstanding',
                    cleared_date TEXT,
                    bank_reference TEXT,
                    notes TEXT,
                    cleared_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (transaction_id) REFERENCES transactions (id),
                    FOREIGN KEY (reconciliation_session_id)
                        REFERENCES bank_reconciliation_sessions (id) ON DELETE CASCADE,
                    UNIQUE (transaction_id, reconciliation_session_id)
                )
            ''')

            # Outstanding items history (for reporting)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS outstanding_items_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reconciliation_session_id INTEGER NOT NULL,
                    item_type TEXT NOT NULL,
                    transaction_id INTEGER,
                    date TEXT NOT NULL,
                    description TEXT,
                    amount REAL NOT NULL,
                    days_outstanding INTEGER DEFAULT 0,
                    resolution_status TEXT DEFAULT 'outstanding',
                    resolution_date TEXT,
                    resolution_notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (reconciliation_session_id)
                        REFERENCES bank_reconciliation_sessions (id) ON DELETE CASCADE,
                    FOREIGN KEY (transaction_id) REFERENCES transactions (id)
                )
            ''')

            # Reconciliation audit log
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reconciliation_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reconciliation_session_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    old_values TEXT,
                    new_values TEXT,
                    performed_by TEXT,
                    performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (reconciliation_session_id)
                        REFERENCES bank_reconciliation_sessions (id) ON DELETE CASCADE
                )
            ''')

            # Add new columns to existing tables
            self._add_column_if_not_exists(
                cursor, 'bank_reconciliation_sessions', 'opening_balance', 'REAL DEFAULT 0'
            )
            self._add_column_if_not_exists(
                cursor, 'bank_reconciliation_sessions', 'adjusted_book_balance', 'REAL DEFAULT 0'
            )
            self._add_column_if_not_exists(
                cursor, 'bank_reconciliation_sessions', 'is_locked', 'BOOLEAN DEFAULT 0'
            )
            self._add_column_if_not_exists(
                cursor, 'bank_reconciliation_sessions', 'locked_by', 'TEXT'
            )
            self._add_column_if_not_exists(
                cursor, 'bank_reconciliation_sessions', 'locked_at', 'TIMESTAMP'
            )
            self._add_column_if_not_exists(
                cursor, 'bank_reconciliation_sessions', 'last_reconciled_balance', 'REAL'
            )

            # Add clearance columns to transactions if not exists
            self._add_column_if_not_exists(
                cursor, 'transactions', 'clearance_status', "TEXT DEFAULT 'outstanding'"
            )
            self._add_column_if_not_exists(
                cursor, 'transactions', 'cleared_date', 'TEXT'
            )

            # Create indexes
            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_recon_adj_session ON reconciliation_adjustments (reconciliation_session_id)",
                "CREATE INDEX IF NOT EXISTS idx_tx_clearance_session ON transaction_clearance (reconciliation_session_id)",
                "CREATE INDEX IF NOT EXISTS idx_tx_clearance_tx ON transaction_clearance (transaction_id)",
                "CREATE INDEX IF NOT EXISTS idx_outstanding_session ON outstanding_items_history (reconciliation_session_id)",
                "CREATE INDEX IF NOT EXISTS idx_recon_audit_session ON reconciliation_audit_log (reconciliation_session_id)"
            ]
            for idx in indexes:
                try:
                    cursor.execute(idx)
                except Exception:
                    pass

            conn.commit()

        except sqlite3.Error as e:
            logger.warning(f"Error creating enhanced tables: {e}")
        finally:
            if conn:
                conn.close()

    def _add_column_if_not_exists(self, cursor, table, column, definition):
        """Helper to add column if it doesn't exist"""
        try:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [row[1] for row in cursor.fetchall()]
            if column not in columns:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        except Exception as e:
            logger.warning(f"Could not add column {column} to {table}: {e}")

    def create_reconciliation_session(self, account_id, statement_date, statement_balance, created_by=None):
        """Create a new bank reconciliation session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")
            
            # Calculate book balance for the statement date
            book_balance = self._calculate_book_balance(cursor, account_id, statement_date)
            difference = statement_balance - book_balance
            
            current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            cursor.execute('''
                INSERT INTO bank_reconciliation_sessions 
                (account_id, statement_date, statement_balance, book_balance, difference, 
                 status, created_date, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (account_id, statement_date, statement_balance, book_balance, difference,
                  'pending', current_date, created_by))
            
            session_id = cursor.lastrowid
            conn.commit()
            return session_id
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error creating reconciliation session: {str(e)}")
        finally:
            if conn:
                conn.close()

    def _calculate_book_balance(self, cursor, account_id, statement_date):
        """Calculate the book balance up to the statement date"""
        cursor.execute('''
            SELECT COALESCE(SUM(
                CASE 
                    WHEN type = 'income' THEN amount
                    WHEN type = 'expense' THEN -amount
                    ELSE 0
                END
            ), 0) as balance
            FROM transactions 
            WHERE account_id = ? AND date <= ?
        ''', (account_id, statement_date))
        
        result = cursor.fetchone()
        return result[0] if result else 0.0

    def get_reconciliation_session(self, session_id):
        """Get a specific reconciliation session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT rs.*, a.name as account_name
                FROM bank_reconciliation_sessions rs
                JOIN accounts a ON rs.account_id = a.id
                WHERE rs.id = ?
            ''', (session_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'id': row[0],
                    'account_id': row[1],
                    'statement_date': row[2],
                    'statement_balance': row[3],
                    'book_balance': row[4],
                    'difference': row[5],
                    'status': row[6],
                    'created_date': row[7],
                    'completed_date': row[8],
                    'created_by': row[9],
                    'notes': row[10],
                    'account_name': row[11]
                }
            return None
            
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving reconciliation session: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_all_reconciliation_sessions(self, account_id=None, status=None):
        """Get all reconciliation sessions with optional filtering"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            query = '''
                SELECT rs.*, a.name as account_name
                FROM bank_reconciliation_sessions rs
                JOIN accounts a ON rs.account_id = a.id
                WHERE 1=1
            '''
            params = []
            
            if account_id:
                query += " AND rs.account_id = ?"
                params.append(account_id)
            
            if status:
                query += " AND rs.status = ?"
                params.append(status)
            
            query += " ORDER BY rs.created_date DESC"
            
            cursor.execute(query, params)
            
            sessions = []
            for row in cursor.fetchall():
                session = {
                    'id': row[0],
                    'account_id': row[1],
                    'statement_date': row[2],
                    'statement_balance': row[3],
                    'book_balance': row[4],
                    'difference': row[5],
                    'status': row[6],
                    'created_date': row[7],
                    'completed_date': row[8],
                    'created_by': row[9],
                    'notes': row[10],
                    'account_name': row[11]
                }
                sessions.append(session)
            
            return sessions
            
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving reconciliation sessions: {str(e)}")
        finally:
            if conn:
                conn.close()

    def update_reconciliation_status(self, session_id, status, notes=None):
        """Update the status of a reconciliation session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            update_fields = ["status = ?"]
            params = [status]
            
            if status == 'completed':
                update_fields.append("completed_date = ?")
                params.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            
            if notes:
                update_fields.append("notes = ?")
                params.append(notes)
            
            params.append(session_id)
            
            cursor.execute(f'''
                UPDATE bank_reconciliation_sessions 
                SET {', '.join(update_fields)}
                WHERE id = ?
            ''', params)
            
            conn.commit()
            return cursor.rowcount > 0
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error updating reconciliation status: {str(e)}")
        finally:
            if conn:
                conn.close()

    def delete_reconciliation_session(self, session_id):
        """Delete a reconciliation session and all related data"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")
            
            # Delete related records first
            cursor.execute("DELETE FROM reconciliation_matches WHERE reconciliation_session_id = ?", (session_id,))
            cursor.execute("DELETE FROM bank_statement_transactions WHERE reconciliation_session_id = ?", (session_id,))
            cursor.execute("DELETE FROM bank_reconciliation_sessions WHERE id = ?", (session_id,))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error deleting reconciliation session: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_reconciliation_summary(self, session_id):
        """Get a summary of the reconciliation session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Get session details
            session = self.get_reconciliation_session(session_id)
            if not session:
                return None
            
            # Get bank statement transaction counts
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_bank_transactions,
                    COUNT(CASE WHEN match_status = 'matched' THEN 1 END) as matched_bank_transactions,
                    COUNT(CASE WHEN match_status = 'unmatched' THEN 1 END) as unmatched_bank_transactions
                FROM bank_statement_transactions 
                WHERE reconciliation_session_id = ?
            ''', (session_id,))
            
            bank_stats = cursor.fetchone()
            
            # Get book transaction counts for the period
            cursor.execute('''
                SELECT COUNT(*) as total_book_transactions
                FROM transactions 
                WHERE account_id = ? AND date <= ? AND reconciled = 0
            ''', (session['account_id'], session['statement_date']))
            
            book_stats = cursor.fetchone()
            
            # Get match statistics
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_matches,
                    AVG(match_confidence) as avg_confidence
                FROM reconciliation_matches 
                WHERE reconciliation_session_id = ?
            ''', (session_id,))
            
            match_stats = cursor.fetchone()
            
            summary = {
                'session': session,
                'bank_transactions': {
                    'total': bank_stats[0] if bank_stats else 0,
                    'matched': bank_stats[1] if bank_stats else 0,
                    'unmatched': bank_stats[2] if bank_stats else 0
                },
                'book_transactions': {
                    'total': book_stats[0] if book_stats else 0
                },
                'matches': {
                    'total': match_stats[0] if match_stats else 0,
                    'avg_confidence': match_stats[1] if match_stats else 0.0
                }
            }
            
            return summary

        except sqlite3.Error as e:
            raise Exception(f"Error getting reconciliation summary: {str(e)}")
        finally:
            if conn:
                conn.close()

    # ==================== ADJUSTMENT MANAGEMENT ====================

    def add_adjustment(self, session_id, adjustment_type, description, amount,
                       date=None, reference=None, create_journal=False, created_by=None):
        """
        Add a reconciliation adjustment (bank fee, interest, NSF, etc.)

        Args:
            session_id: Reconciliation session ID
            adjustment_type: Type from ADJ_* constants
            description: Description of the adjustment
            amount: Adjustment amount (positive for income, negative for expense)
            date: Adjustment date (defaults to statement date)
            reference: Optional reference number
            create_journal: Whether to create a journal entry
            created_by: User who created the adjustment

        Returns:
            int: Adjustment ID
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Verify session exists and is not locked
            session = self.get_reconciliation_session(session_id)
            if not session:
                raise ValueError(f"Session {session_id} not found")
            if session.get('is_locked'):
                raise ValueError("Cannot add adjustments to a locked reconciliation")

            if date is None:
                date = session['statement_date']

            cursor.execute('''
                INSERT INTO reconciliation_adjustments
                (reconciliation_session_id, adjustment_type, description, amount,
                 date, reference, create_journal_entry, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (session_id, adjustment_type, description, amount,
                  date, reference, create_journal, created_by, datetime.now()))

            adjustment_id = cursor.lastrowid

            # Update adjusted book balance
            self._recalculate_adjusted_balance(cursor, session_id)

            # Log the action
            self._log_audit(cursor, session_id, 'ADD_ADJUSTMENT',
                           f"Added {adjustment_type} adjustment: {description} = ${amount:.2f}",
                           performed_by=created_by)

            conn.commit()

            # Create journal entry if requested
            if create_journal:
                self._create_adjustment_journal_entry(
                    session_id, adjustment_id, adjustment_type,
                    description, amount, date, created_by
                )

            return adjustment_id

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error adding adjustment: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_adjustments(self, session_id):
        """Get all adjustments for a reconciliation session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, adjustment_type, description, amount, date,
                       reference, create_journal_entry, journal_entry_id,
                       created_by, created_at
                FROM reconciliation_adjustments
                WHERE reconciliation_session_id = ?
                ORDER BY date, created_at
            ''', (session_id,))

            adjustments = []
            for row in cursor.fetchall():
                adjustments.append({
                    'id': row[0],
                    'type': row[1],
                    'description': row[2],
                    'amount': row[3],
                    'date': row[4],
                    'reference': row[5],
                    'create_journal_entry': row[6],
                    'journal_entry_id': row[7],
                    'created_by': row[8],
                    'created_at': row[9]
                })

            return adjustments

        except sqlite3.Error as e:
            raise Exception(f"Error getting adjustments: {str(e)}")
        finally:
            if conn:
                conn.close()

    def delete_adjustment(self, adjustment_id, deleted_by=None):
        """Delete an adjustment"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Get adjustment info for logging
            cursor.execute('''
                SELECT reconciliation_session_id, description, amount
                FROM reconciliation_adjustments WHERE id = ?
            ''', (adjustment_id,))
            adj = cursor.fetchone()

            if not adj:
                raise ValueError(f"Adjustment {adjustment_id} not found")

            session_id = adj[0]

            # Verify session is not locked
            session = self.get_reconciliation_session(session_id)
            if session.get('is_locked'):
                raise ValueError("Cannot delete adjustments from a locked reconciliation")

            cursor.execute("DELETE FROM reconciliation_adjustments WHERE id = ?",
                          (adjustment_id,))

            # Recalculate adjusted balance
            self._recalculate_adjusted_balance(cursor, session_id)

            # Log the action
            self._log_audit(cursor, session_id, 'DELETE_ADJUSTMENT',
                           f"Deleted adjustment: {adj[1]} = ${adj[2]:.2f}",
                           performed_by=deleted_by)

            conn.commit()
            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error deleting adjustment: {str(e)}")
        finally:
            if conn:
                conn.close()

    def _recalculate_adjusted_balance(self, cursor, session_id):
        """Recalculate the adjusted book balance after adjustments"""
        # Get original book balance
        cursor.execute(
            "SELECT book_balance FROM bank_reconciliation_sessions WHERE id = ?",
            (session_id,)
        )
        result = cursor.fetchone()
        book_balance = result[0] if result else 0.0

        # Sum adjustments
        cursor.execute('''
            SELECT COALESCE(SUM(amount), 0)
            FROM reconciliation_adjustments
            WHERE reconciliation_session_id = ?
        ''', (session_id,))
        adjustments_total = cursor.fetchone()[0]

        adjusted_balance = book_balance + adjustments_total

        cursor.execute('''
            UPDATE bank_reconciliation_sessions
            SET adjusted_book_balance = ?
            WHERE id = ?
        ''', (adjusted_balance, session_id))

    # ==================== CLEARANCE TRACKING ====================

    def mark_transaction_cleared(self, transaction_id, session_id, cleared_date=None,
                                 bank_reference=None, notes=None, cleared_by=None):
        """Mark a book transaction as cleared (appeared on bank statement)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            if cleared_date is None:
                cleared_date = datetime.now().strftime("%Y-%m-%d")

            # Insert or update clearance record
            cursor.execute('''
                INSERT INTO transaction_clearance
                (transaction_id, reconciliation_session_id, clearance_status,
                 cleared_date, bank_reference, notes, cleared_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (transaction_id, reconciliation_session_id) DO UPDATE SET
                clearance_status = excluded.clearance_status,
                cleared_date = excluded.cleared_date,
                bank_reference = excluded.bank_reference,
                notes = excluded.notes,
                cleared_by = excluded.cleared_by,
                updated_at = excluded.updated_at
            ''', (transaction_id, session_id, self.CLEAR_CLEARED,
                  cleared_date, bank_reference, notes, cleared_by,
                  datetime.now(), datetime.now()))

            # Also update the main transaction table
            cursor.execute('''
                UPDATE transactions
                SET clearance_status = ?, cleared_date = ?, reconciled = 1
                WHERE id = ?
            ''', (self.CLEAR_CLEARED, cleared_date, transaction_id))

            conn.commit()
            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error marking transaction cleared: {str(e)}")
        finally:
            if conn:
                conn.close()

    def mark_transaction_outstanding(self, transaction_id, session_id, notes=None):
        """Mark a transaction as outstanding (not yet cleared)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO transaction_clearance
                (transaction_id, reconciliation_session_id, clearance_status, notes,
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (transaction_id, reconciliation_session_id) DO UPDATE SET
                clearance_status = excluded.clearance_status,
                cleared_date = NULL,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            ''', (transaction_id, session_id, self.CLEAR_OUTSTANDING, notes,
                  datetime.now(), datetime.now()))

            cursor.execute('''
                UPDATE transactions
                SET clearance_status = ?, cleared_date = NULL
                WHERE id = ?
            ''', (self.CLEAR_OUTSTANDING, transaction_id))

            conn.commit()
            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error marking transaction outstanding: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_outstanding_items(self, session_id=None, account_id=None, as_of_date=None):
        """
        Get outstanding (uncleared) transactions

        Returns items that haven't cleared the bank yet - useful for reconciliation
        and identifying aged items.
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            query = '''
                SELECT t.id, t.date, t.description, t.amount, t.type,
                       a.name as account_name, t.reference,
                       COALESCE(tc.clearance_status, 'outstanding') as status,
                       JULIANDAY(COALESCE(?, DATE('now'))) - JULIANDAY(t.date) as days_outstanding
                FROM transactions t
                JOIN accounts a ON t.account_id = a.id
                LEFT JOIN transaction_clearance tc ON t.id = tc.transaction_id
                WHERE (t.clearance_status IS NULL OR t.clearance_status = 'outstanding')
            '''
            params = [as_of_date]

            if account_id:
                query += " AND t.account_id = ?"
                params.append(account_id)

            if as_of_date:
                query += " AND t.date <= ?"
                params.append(as_of_date)

            query += " ORDER BY t.date, t.id"

            cursor.execute(query, params)

            outstanding = []
            for row in cursor.fetchall():
                item_type = 'Outstanding Check' if row[4] == 'expense' else 'Deposit in Transit'
                outstanding.append({
                    'id': row[0],
                    'date': row[1],
                    'description': row[2],
                    'amount': row[3],
                    'type': row[4],
                    'account_name': row[5],
                    'reference': row[6],
                    'status': row[7],
                    'days_outstanding': int(row[8]) if row[8] else 0,
                    'item_type': item_type
                })

            return outstanding

        except sqlite3.Error as e:
            raise Exception(f"Error getting outstanding items: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_cleared_items(self, session_id):
        """Get all cleared transactions for a session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT t.id, t.date, t.description, t.amount, t.type,
                       tc.cleared_date, tc.bank_reference, tc.notes
                FROM transactions t
                JOIN transaction_clearance tc ON t.id = tc.transaction_id
                WHERE tc.reconciliation_session_id = ?
                  AND tc.clearance_status = 'cleared'
                ORDER BY tc.cleared_date, t.date
            ''', (session_id,))

            items = []
            for row in cursor.fetchall():
                items.append({
                    'id': row[0],
                    'date': row[1],
                    'description': row[2],
                    'amount': row[3],
                    'type': row[4],
                    'cleared_date': row[5],
                    'bank_reference': row[6],
                    'notes': row[7]
                })

            return items

        except sqlite3.Error as e:
            raise Exception(f"Error getting cleared items: {str(e)}")
        finally:
            if conn:
                conn.close()

    # ==================== LOCKING & COMPLIANCE ====================

    def lock_reconciliation(self, session_id, locked_by=None):
        """Lock a completed reconciliation to prevent modifications"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Verify session is completed
            session = self.get_reconciliation_session(session_id)
            if not session:
                raise ValueError(f"Session {session_id} not found")
            if session['status'] != self.STATUS_COMPLETED:
                raise ValueError("Only completed reconciliations can be locked")

            cursor.execute('''
                UPDATE bank_reconciliation_sessions
                SET is_locked = 1, locked_by = ?, locked_at = ?, status = ?
                WHERE id = ?
            ''', (locked_by, datetime.now(), self.STATUS_LOCKED, session_id))

            self._log_audit(cursor, session_id, 'LOCK',
                           "Reconciliation locked for audit compliance",
                           performed_by=locked_by)

            conn.commit()
            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error locking reconciliation: {str(e)}")
        finally:
            if conn:
                conn.close()

    def unlock_reconciliation(self, session_id, unlocked_by=None, reason=None):
        """Unlock a reconciliation (requires audit reason)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            if not reason:
                raise ValueError("Reason required to unlock a reconciliation")

            cursor.execute('''
                UPDATE bank_reconciliation_sessions
                SET is_locked = 0, locked_by = NULL, locked_at = NULL, status = ?
                WHERE id = ?
            ''', (self.STATUS_COMPLETED, session_id))

            self._log_audit(cursor, session_id, 'UNLOCK',
                           f"Reconciliation unlocked. Reason: {reason}",
                           performed_by=unlocked_by)

            conn.commit()
            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error unlocking reconciliation: {str(e)}")
        finally:
            if conn:
                conn.close()

    # ==================== REPORTING ====================

    def generate_reconciliation_report(self, session_id):
        """
        Generate a formal bank reconciliation report

        Returns a comprehensive report structure for display/printing
        """
        try:
            session = self.get_reconciliation_session(session_id)
            if not session:
                raise ValueError(f"Session {session_id} not found")

            adjustments = self.get_adjustments(session_id)
            cleared = self.get_cleared_items(session_id)
            outstanding = self.get_outstanding_items(
                account_id=session['account_id'],
                as_of_date=session['statement_date']
            )

            # Separate outstanding by type
            outstanding_checks = [i for i in outstanding if i['type'] == 'expense']
            deposits_in_transit = [i for i in outstanding if i['type'] == 'income']

            # Calculate totals
            total_outstanding_checks = sum(i['amount'] for i in outstanding_checks)
            total_deposits_in_transit = sum(i['amount'] for i in deposits_in_transit)
            total_adjustments = sum(a['amount'] for a in adjustments)

            # Build reconciliation calculation
            bank_balance = session['statement_balance']
            add_deposits_in_transit = total_deposits_in_transit
            less_outstanding_checks = total_outstanding_checks
            adjusted_bank_balance = (
                bank_balance + add_deposits_in_transit - less_outstanding_checks
            )

            book_balance = session['book_balance']
            adjusted_book_balance = book_balance + total_adjustments

            difference = adjusted_bank_balance - adjusted_book_balance

            report = {
                'session': session,
                'report_date': datetime.now().strftime("%Y-%m-%d %H:%M"),
                'reconciliation': {
                    'bank_balance': bank_balance,
                    'deposits_in_transit': {
                        'items': deposits_in_transit,
                        'total': total_deposits_in_transit
                    },
                    'outstanding_checks': {
                        'items': outstanding_checks,
                        'total': total_outstanding_checks
                    },
                    'adjusted_bank_balance': adjusted_bank_balance,
                    'book_balance': book_balance,
                    'adjustments': {
                        'items': adjustments,
                        'total': total_adjustments
                    },
                    'adjusted_book_balance': adjusted_book_balance,
                    'difference': difference,
                    'is_reconciled': abs(difference) < 0.01
                },
                'cleared_items': cleared,
                'summary': {
                    'total_cleared': len(cleared),
                    'total_outstanding': len(outstanding),
                    'total_adjustments': len(adjustments)
                }
            }

            return report

        except Exception as e:
            raise Exception(f"Error generating report: {str(e)}")

    def get_outstanding_items_report(self, account_id, as_of_date=None):
        """Generate an outstanding items aging report"""
        outstanding = self.get_outstanding_items(
            account_id=account_id,
            as_of_date=as_of_date
        )

        # Group by age buckets
        buckets = {
            '0-30 days': [],
            '31-60 days': [],
            '61-90 days': [],
            'Over 90 days': []
        }

        for item in outstanding:
            days = item['days_outstanding']
            if days <= 30:
                buckets['0-30 days'].append(item)
            elif days <= 60:
                buckets['31-60 days'].append(item)
            elif days <= 90:
                buckets['61-90 days'].append(item)
            else:
                buckets['Over 90 days'].append(item)

        report = {
            'as_of_date': as_of_date or datetime.now().strftime("%Y-%m-%d"),
            'account_id': account_id,
            'buckets': {},
            'totals': {
                'outstanding_checks': 0,
                'deposits_in_transit': 0,
                'total_items': len(outstanding)
            }
        }

        for bucket_name, items in buckets.items():
            checks = [i for i in items if i['type'] == 'expense']
            deposits = [i for i in items if i['type'] == 'income']

            check_total = sum(i['amount'] for i in checks)
            deposit_total = sum(i['amount'] for i in deposits)

            report['buckets'][bucket_name] = {
                'items': items,
                'outstanding_checks': check_total,
                'deposits_in_transit': deposit_total,
                'count': len(items)
            }

            report['totals']['outstanding_checks'] += check_total
            report['totals']['deposits_in_transit'] += deposit_total

        return report

    # ==================== AUDIT LOGGING ====================

    def _log_audit(self, cursor, session_id, action, details,
                   old_values=None, new_values=None, performed_by=None):
        """Log an audit trail entry"""
        cursor.execute('''
            INSERT INTO reconciliation_audit_log
            (reconciliation_session_id, action, details, old_values, new_values,
             performed_by, performed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (session_id, action, details,
              json.dumps(old_values) if old_values else None,
              json.dumps(new_values) if new_values else None,
              performed_by, datetime.now()))

    def get_audit_log(self, session_id):
        """Get audit log for a reconciliation session"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, action, details, old_values, new_values,
                       performed_by, performed_at
                FROM reconciliation_audit_log
                WHERE reconciliation_session_id = ?
                ORDER BY performed_at DESC
            ''', (session_id,))

            logs = []
            for row in cursor.fetchall():
                logs.append({
                    'id': row[0],
                    'action': row[1],
                    'details': row[2],
                    'old_values': json.loads(row[3]) if row[3] else None,
                    'new_values': json.loads(row[4]) if row[4] else None,
                    'performed_by': row[5],
                    'performed_at': row[6]
                })

            return logs

        except sqlite3.Error as e:
            raise Exception(f"Error getting audit log: {str(e)}")
        finally:
            if conn:
                conn.close()

    # ==================== ENHANCED SESSION MANAGEMENT ====================

    def get_last_reconciled_balance(self, account_id):
        """Get the last successfully reconciled balance for an account"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT statement_balance, statement_date
                FROM bank_reconciliation_sessions
                WHERE account_id = ? AND status IN ('completed', 'locked')
                ORDER BY statement_date DESC
                LIMIT 1
            ''', (account_id,))

            result = cursor.fetchone()
            if result:
                return {
                    'balance': result[0],
                    'date': result[1]
                }
            return None

        except sqlite3.Error as e:
            raise Exception(f"Error getting last reconciled balance: {str(e)}")
        finally:
            if conn:
                conn.close()

    def verify_opening_balance(self, account_id, expected_opening_balance):
        """
        Verify that opening balance matches last reconciled balance.
        Returns discrepancy if any.
        """
        last_recon = self.get_last_reconciled_balance(account_id)

        if last_recon is None:
            # First reconciliation - nothing to verify
            return {
                'verified': True,
                'is_first_reconciliation': True,
                'message': 'First reconciliation for this account'
            }

        difference = expected_opening_balance - last_recon['balance']

        if abs(difference) < 0.01:
            return {
                'verified': True,
                'is_first_reconciliation': False,
                'last_reconciled_date': last_recon['date'],
                'last_reconciled_balance': last_recon['balance']
            }
        else:
            return {
                'verified': False,
                'is_first_reconciliation': False,
                'last_reconciled_date': last_recon['date'],
                'last_reconciled_balance': last_recon['balance'],
                'expected': expected_opening_balance,
                'difference': difference,
                'message': f"Opening balance (${expected_opening_balance:.2f}) doesn't match "
                          f"last reconciled balance (${last_recon['balance']:.2f})"
            }

    def _create_adjustment_journal_entry(self, session_id, adjustment_id,
                                         adj_type, description, amount, date, created_by):
        """Create a journal entry for a reconciliation adjustment"""
        try:
            from model.journal_entry import JournalEntry

            session = self.get_reconciliation_session(session_id)
            if not session:
                return None

            je = JournalEntry(self.db_path)

            # Determine accounts based on adjustment type
            # This would need to be configured per-company
            # For now, use generic approach
            lines = []

            # The implementation would depend on chart of accounts
            # Simplified example:
            if adj_type == self.ADJ_BANK_FEE:
                lines = [
                    {'account_id': session['account_id'], 'debit_amount': 0,
                     'credit_amount': abs(amount), 'description': description},
                    # Bank fee expense account would go here
                ]
            elif adj_type == self.ADJ_INTEREST_EARNED:
                lines = [
                    {'account_id': session['account_id'], 'debit_amount': amount,
                     'credit_amount': 0, 'description': description},
                    # Interest income account would go here
                ]

            if lines and len(lines) >= 2:
                entry_id = je.create_journal_entry(
                    date=date,
                    description=f"Bank Reconciliation Adjustment: {description}",
                    lines=lines,
                    reference=f"RECON-ADJ-{adjustment_id}",
                    created_by=created_by
                )

                # Link journal entry to adjustment
                conn = sqlite3.connect(self.db_path, timeout=30)
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE reconciliation_adjustments
                    SET journal_entry_id = ?
                    WHERE id = ?
                ''', (entry_id, adjustment_id))
                conn.commit()
                conn.close()

                return entry_id

            return None

        except Exception as e:
            logger.warning(f"Could not create journal entry: {e}")
            return None
