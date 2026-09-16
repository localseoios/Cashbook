import logging
import sqlite3
import json
from datetime import datetime
from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError

logger = logging.getLogger(__name__)


class ReconciliationAdjustment:
    """
    Manages reconciliation adjustments (bank fees, interest, NSF checks, errors).

    Handles the reconciliation_adjustments table and provides methods for
    adding, retrieving, deleting adjustments and recalculating balances.
    """

    # Adjustment types
    ADJ_BANK_FEE = 'bank_fee'
    ADJ_INTEREST_EARNED = 'interest_earned'
    ADJ_INTEREST_PAID = 'interest_paid'
    ADJ_NSF_CHECK = 'nsf_check'
    ADJ_DEPOSIT_ERROR = 'deposit_error'
    ADJ_WITHDRAWAL_ERROR = 'withdrawal_error'
    ADJ_OTHER = 'other'

    def __init__(self, db_path):
        self.db_path = db_path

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

    def _get_session(self, session_id):
        """Get a reconciliation session by ID"""
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            cursor.execute('''
                SELECT rs.id, rs.account_id, rs.statement_date,
                       rs.statement_balance, rs.book_balance, rs.difference,
                       rs.status, rs.created_date, rs.completed_date,
                       rs.created_by, rs.notes, a.name as account_name
                FROM bank_reconciliation_sessions rs
                JOIN accounts a ON rs.account_id = a.id
                WHERE rs.id = ?
            ''', (session_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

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
            with get_db_connection(self.db_path) as (conn, cursor):

                # Verify session exists and is not locked
                session = self._get_session(session_id)
                if not session:
                    raise ValueError(f"Session {session_id} not found")
                if session.get('status') == 'completed':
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
            raise DatabaseError(f"Error adding adjustment: {str(e)}")

    def get_adjustments(self, session_id):
        """Get all adjustments for a reconciliation session"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error getting adjustments: {str(e)}")

    def delete_adjustment(self, adjustment_id, deleted_by=None):
        """Delete an adjustment"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
                session = self._get_session(session_id)
                if session.get('status') == 'completed':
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
            raise DatabaseError(f"Error deleting adjustment: {str(e)}")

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

    def _create_adjustment_journal_entry(self, session_id, adjustment_id,
                                         adj_type, description, amount, date, created_by):
        """Create a journal entry for a reconciliation adjustment"""
        try:
            from model.journal_entry import JournalEntry

            session = self._get_session(session_id)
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

            if len(lines) < 2:
                logger.warning(
                    "Reconciliation adjustment %s (%s): offset account not configured, "
                    "journal entry will not be created",
                    adjustment_id, adj_type,
                )
                return None

            if lines:
                entry_id = je.create_journal_entry(
                    date=date,
                    description=f"Bank Reconciliation Adjustment: {description}",
                    lines=lines,
                    reference=f"RECON-ADJ-{adjustment_id}",
                    created_by=created_by
                )

                # Link journal entry to adjustment
                with get_db_connection(self.db_path) as (conn, cursor):
                    cursor.execute('''
                        UPDATE reconciliation_adjustments
                        SET journal_entry_id = ?
                        WHERE id = ?
                    ''', (entry_id, adjustment_id))
                    conn.commit()

                return entry_id

            return None

        except Exception as e:
            logger.warning(f"Could not create journal entry: {e}")
            return None
