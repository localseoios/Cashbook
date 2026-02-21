import logging
import sqlite3
import json
from datetime import datetime
from model.base_model import BaseModel
from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError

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
            with get_db_connection(self.db_path) as (conn, cursor):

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
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error creating reconciliation session: {str(e)}")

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
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error retrieving reconciliation session: {str(e)}")

    def get_all_reconciliation_sessions(self, account_id=None, status=None):
        """Get all reconciliation sessions with optional filtering"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error retrieving reconciliation sessions: {str(e)}")

    def update_reconciliation_status(self, session_id, status, notes=None):
        """Update the status of a reconciliation session"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error updating reconciliation status: {str(e)}")

    def delete_reconciliation_session(self, session_id):
        """Delete a reconciliation session and all related data"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

                # Enable foreign keys
                cursor.execute("PRAGMA foreign_keys = ON")

                # Delete related records first
                cursor.execute("DELETE FROM reconciliation_matches WHERE reconciliation_session_id = ?", (session_id,))
                cursor.execute("DELETE FROM bank_statement_transactions WHERE reconciliation_session_id = ?", (session_id,))
                cursor.execute("DELETE FROM bank_reconciliation_sessions WHERE id = ?", (session_id,))

                conn.commit()
                return cursor.rowcount > 0

        except sqlite3.Error as e:
            raise DatabaseError(f"Error deleting reconciliation session: {str(e)}")

    # ==================== CLEARANCE TRACKING ====================

    def mark_transaction_cleared(self, transaction_id, session_id, cleared_date=None,
                                 bank_reference=None, notes=None, cleared_by=None):
        """Mark a book transaction as cleared (appeared on bank statement)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error marking transaction cleared: {str(e)}")

    def mark_transaction_outstanding(self, transaction_id, session_id, notes=None):
        """Mark a transaction as outstanding (not yet cleared)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error marking transaction outstanding: {str(e)}")

    def get_outstanding_items(self, session_id=None, account_id=None, as_of_date=None):
        """
        Get outstanding (uncleared) transactions

        Returns items that haven't cleared the bank yet - useful for reconciliation
        and identifying aged items.
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error getting outstanding items: {str(e)}")

    def get_cleared_items(self, session_id):
        """Get all cleared transactions for a session"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error getting cleared items: {str(e)}")

    # ==================== LOCKING & COMPLIANCE ====================

    def lock_reconciliation(self, session_id, locked_by=None):
        """Lock a completed reconciliation to prevent modifications"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error locking reconciliation: {str(e)}")

    def unlock_reconciliation(self, session_id, unlocked_by=None, reason=None):
        """Unlock a reconciliation (requires audit reason)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error unlocking reconciliation: {str(e)}")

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

    # ==================== ENHANCED SESSION MANAGEMENT ====================

    def get_last_reconciled_balance(self, account_id):
        """Get the last successfully reconciled balance for an account"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error getting last reconciled balance: {str(e)}")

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

    # ==================== DELEGATED METHODS ====================
    # These methods delegate to the extracted classes for backward compatibility.

    def add_adjustment(self, session_id, adjustment_type, description, amount,
                       date=None, reference=None, create_journal=False, created_by=None):
        """Delegate to ReconciliationAdjustment"""
        adj = ReconciliationAdjustment(self.db_path)
        return adj.add_adjustment(session_id, adjustment_type, description, amount,
                                  date, reference, create_journal, created_by)

    def get_adjustments(self, session_id):
        """Delegate to ReconciliationAdjustment"""
        adj = ReconciliationAdjustment(self.db_path)
        return adj.get_adjustments(session_id)

    def delete_adjustment(self, adjustment_id, deleted_by=None):
        """Delegate to ReconciliationAdjustment"""
        adj = ReconciliationAdjustment(self.db_path)
        return adj.delete_adjustment(adjustment_id, deleted_by)

    def get_reconciliation_summary(self, session_id):
        """Delegate to ReconciliationReport"""
        rpt = ReconciliationReport(self.db_path)
        return rpt.get_reconciliation_summary(session_id)

    def generate_reconciliation_report(self, session_id):
        """Delegate to ReconciliationReport"""
        rpt = ReconciliationReport(self.db_path)
        return rpt.generate_reconciliation_report(session_id)

    def get_outstanding_items_report(self, account_id, as_of_date=None):
        """Delegate to ReconciliationReport"""
        rpt = ReconciliationReport(self.db_path)
        return rpt.get_outstanding_items_report(account_id, as_of_date)

    def get_audit_log(self, session_id):
        """Delegate to ReconciliationReport"""
        rpt = ReconciliationReport(self.db_path)
        return rpt.get_audit_log(session_id)


# Backward-compatible re-exports
from model.bank_reconciliation_adjustments import ReconciliationAdjustment  # noqa: E402
from model.bank_reconciliation_reports import ReconciliationReport  # noqa: E402
