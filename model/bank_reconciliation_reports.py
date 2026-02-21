import logging
import sqlite3
import json
from datetime import datetime
from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError, BusinessLogicError

logger = logging.getLogger(__name__)


class ReconciliationReport:
    """
    Generates reconciliation reports and provides audit log access.

    Handles formal reconciliation reports, outstanding items aging reports,
    reconciliation summaries, and audit log retrieval.
    """

    def __init__(self, db_path):
        self.db_path = db_path

    def _get_session(self, session_id):
        """Get a reconciliation session by ID"""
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

    def _get_adjustments(self, session_id):
        """Get all adjustments for a reconciliation session"""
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

    def _get_cleared_items(self, session_id):
        """Get all cleared transactions for a session"""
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

    def _get_outstanding_items(self, account_id=None, as_of_date=None):
        """Get outstanding (uncleared) transactions"""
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

    def generate_reconciliation_report(self, session_id):
        """
        Generate a formal bank reconciliation report

        Returns a comprehensive report structure for display/printing
        """
        try:
            session = self._get_session(session_id)
            if not session:
                raise ValueError(f"Session {session_id} not found")

            adjustments = self._get_adjustments(session_id)
            cleared = self._get_cleared_items(session_id)
            outstanding = self._get_outstanding_items(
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
            raise BusinessLogicError(f"Error generating report: {str(e)}")

    def get_outstanding_items_report(self, account_id, as_of_date=None):
        """Generate an outstanding items aging report"""
        outstanding = self._get_outstanding_items(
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

    def get_reconciliation_summary(self, session_id):
        """Get a summary of the reconciliation session"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

                # Get session details
                session = self._get_session(session_id)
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
            raise DatabaseError(f"Error getting reconciliation summary: {str(e)}")

    def get_audit_log(self, session_id):
        """Get audit log for a reconciliation session"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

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
            raise DatabaseError(f"Error getting audit log: {str(e)}")
