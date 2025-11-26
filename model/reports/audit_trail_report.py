"""
Audit Trail Report (Transaction Report)
Chronological transaction listing with running bank balance
"""
from typing import Dict, List
from model.reports.base_report import StandardReport


class AuditTrailReport(StandardReport):
    """
    Transaction Report / Audit Trail
    Format matches: Audit Trial.pdf (Transaction Report.pdf) sample
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 account_id: int = None):
        super().__init__(
            db_path=db_path,
            report_name="Transaction Report",
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            description=f"Transaction report for {date_from} to {date_to}"
        )

    def generate(self) -> Dict:
        """Generate Audit Trail Report"""
        if self.load_from_cache():
            return self.results

        # Get opening balance
        opening_balance = self._get_opening_balance()

        # Query all transactions chronologically
        transactions = self._query_transactions_chronological()

        # Calculate running bank balance
        self._calculate_bank_balances(transactions, opening_balance)

        # Calculate totals
        totals = self._calculate_totals(transactions)

        self.results = {
            'opening_balance': opening_balance,
            'transactions': transactions,
            'totals': totals,
            'ending_balance': totals['ending_balance'],
            'header': self.format_header()
        }

        self.save_to_cache()
        return self.results

    def _get_opening_balance(self) -> float:
        """Get account balance before period start"""
        conn = None
        try:
            conn, cursor = self._get_connection()

            if self.account_id:
                query = """
                    SELECT a.opening_balance +
                           COALESCE(SUM(CASE
                               WHEN t.type = 'income' THEN t.amount
                               WHEN t.type = 'expense' THEN -t.amount
                               ELSE 0
                           END), 0) AS opening_balance
                    FROM accounts a
                    LEFT JOIN transactions t ON t.account_id = a.id AND t.date < ?
                    WHERE a.id = ?
                """
                cursor.execute(query, (self.date_from, self.account_id))
            else:
                # For all accounts, sum opening balances
                query = """
                    SELECT SUM(a.opening_balance) +
                           COALESCE(SUM(CASE
                               WHEN t.type = 'income' THEN t.amount
                               WHEN t.type = 'expense' THEN -t.amount
                               ELSE 0
                           END), 0) AS opening_balance
                    FROM accounts a
                    LEFT JOIN transactions t ON t.account_id = a.id AND t.date < ?
                """
                cursor.execute(query, (self.date_from,))

            row = cursor.fetchone()
            return row['opening_balance'] if row and row['opening_balance'] else 0.0

        except Exception as e:
            print(f"Error getting opening balance: {e}")
            return 0.0
        finally:
            if conn:
                conn.close()

    def _query_transactions_chronological(self) -> List[Dict]:
        """Query transactions in chronological order"""
        conn, cursor = self._get_connection()

        query = """
            SELECT
                t.date, t.description as reference,
                c.name as category_name,
                t.description as notes,
                CASE WHEN t.type = 'income' THEN t.amount ELSE 0 END as income,
                CASE WHEN t.type = 'expense' THEN t.amount ELSE 0 END as expense,
                COALESCE(c.gst_percentage, 0) as gst_rate,
                v.gst_amount,
                v.net_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN v_transaction_gst v ON v.transaction_id = t.id
            WHERE t.date >= ? AND t.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id:
            query += " AND t.account_id = ?"
            params.append(self.account_id)

        query += " ORDER BY t.date, t.id"

        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return results

    def _calculate_bank_balances(self, transactions: List[Dict], opening_balance: float):
        """Calculate running bank balance for each transaction"""
        balance = opening_balance

        for trans in transactions:
            # Add income, subtract expense
            balance += trans['income']
            balance -= trans['expense']
            trans['bank_balance'] = balance

    def _calculate_totals(self, transactions: List[Dict]) -> Dict:
        """Calculate total income, expense, GST"""
        total_income = sum(t['income'] for t in transactions)
        total_expense = sum(t['expense'] for t in transactions)
        total_gst = sum(t['gst_amount'] for t in transactions)

        ending_balance = transactions[-1]['bank_balance'] if transactions else 0

        return {
            'total_income': total_income,
            'total_expense': total_expense,
            'total_gst': total_gst,
            'net_movement': total_income - total_expense,
            'ending_balance': ending_balance
        }
