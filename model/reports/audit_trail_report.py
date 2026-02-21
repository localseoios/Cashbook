"""
Audit Trial Report (Transaction Report)
Chronological transaction listing with running bank balance
Matches reference PDF format with all columns
"""
import logging
from typing import Dict, List
from model.reports.base_report import StandardReport

logger = logging.getLogger(__name__)


class AuditTrailReport(StandardReport):
    """
    Transaction Report / Audit Trial
    Format matches reference Transaction Report PDF sample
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
        """Generate Audit Trial Report matching reference format"""
        if self.load_from_cache():
            return self.results

        # Get company info for title
        company_info = self.get_company_info()

        # Get opening balance
        opening_balance = self._get_opening_balance()

        # Query all transactions chronologically with full details
        transactions = self._query_transactions_chronological()

        # Calculate running bank balance
        self._calculate_bank_balances(transactions, opening_balance)

        # Calculate totals
        totals = self._calculate_totals(transactions)

        # Build title with GST number like reference
        gst_number = company_info.get('trd_no', '')
        company_name = company_info.get('company_name', 'Company Name')
        if gst_number:
            title = f"{gst_number} {company_name} - Transaction Report"
        else:
            title = f"{company_name} - Transaction Report"

        self.results = {
            'company_info': company_info,
            'opening_balance': opening_balance,
            'transactions': transactions,
            'totals': totals,
            'ending_balance': totals['ending_balance'],
            'date_from': self.date_from,
            'date_to': self.date_to,
            'header': {
                'title': title,
                'account': self.get_account_number(),
                'date_from': self.date_from,
                'date_to': self.date_to
            }
        }

        self.save_to_cache()
        return self.results

    def _get_opening_balance(self) -> float:
        """Get account balance before period start using db_manager"""
        try:
            if self.account_id:
                query = """
                    SELECT a.opening_balance +
                           COALESCE(SUM(CASE
                               WHEN t.type = 'income' THEN t.amount
                               WHEN t.type = 'expense' THEN -t.amount
                               ELSE 0
                           END), 0) AS opening_balance
                    FROM accounts a
                    LEFT JOIN transactions t
                        ON t.account_id = a.id AND t.date < ?
                    WHERE a.id = ?
                """
                params = (self.date_from, self.account_id)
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
                    LEFT JOIN transactions t
                        ON t.account_id = a.id AND t.date < ?
                """
                params = (self.date_from,)

            results = self._db_manager.execute_query(query, params)
            if results and results[0]['opening_balance']:
                return results[0]['opening_balance']
            return 0.0

        except Exception as e:
            logger.error(f"Error getting opening balance: {e}")
            return 0.0

    def _query_transactions_chronological(self) -> List[Dict]:
        """Query transactions in chronological order with all details"""
        # Ensure GST view exists
        self._ensure_gst_view()

        query = """
            SELECT
                t.id,
                t.date,
                COALESCE(t.bank_reference, '') as ref,
                c.name as category_name,
                t.description as notes,
                t.type,
                t.amount as gross_amount,
                CASE WHEN t.type = 'income' THEN t.amount ELSE 0 END as income,
                CASE WHEN t.type = 'expense'
                    THEN t.amount ELSE 0 END as expense,
                COALESCE(c.gst_percentage, 15) as gst_rate,
                COALESCE(v.gst_amount, 0) as gst_amount,
                COALESCE(v.net_amount, t.amount) as net_amount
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

        return self._db_manager.execute_query(query, tuple(params))

    def _ensure_gst_view(self):
        """Ensure v_transaction_gst view exists"""
        query = """
            CREATE VIEW IF NOT EXISTS v_transaction_gst AS
            SELECT
                t.id as transaction_id,
                t.account_id,
                t.date,
                t.description,
                t.amount as gross_amount,
                t.type,
                t.category_id,
                c.name as category_name,
                COALESCE(c.gst_percentage, 15) as gst_percentage,
                CASE
                    WHEN COALESCE(c.gst_percentage, 15) > 0
                    THEN ROUND(t.amount * COALESCE(c.gst_percentage, 15)
                         / (100 + COALESCE(c.gst_percentage, 15)), 2)
                    ELSE 0
                END as gst_amount,
                CASE
                    WHEN COALESCE(c.gst_percentage, 15) > 0
                    THEN ROUND(t.amount * 100
                         / (100 + COALESCE(c.gst_percentage, 15)), 2)
                    ELSE t.amount
                END as net_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
        """
        try:
            self._db_manager.execute_query(query)
        except Exception:
            pass  # View may already exist

    def _calculate_bank_balances(self, transactions: List[Dict],
                                 opening_balance: float):
        """Calculate running bank balance for each transaction"""
        balance = opening_balance

        for trans in transactions:
            # Add income, subtract expense
            balance += trans['income'] or 0
            balance -= trans['expense'] or 0
            trans['bank_balance'] = balance

    def _calculate_totals(self, transactions: List[Dict]) -> Dict:
        """Calculate totals for income, expense, GST, net amounts"""
        total_income = sum(t['income'] or 0 for t in transactions)
        total_expense = sum(t['expense'] or 0 for t in transactions)

        # GST totals - separate for income and expense
        income_gst = sum(
            t['gst_amount'] or 0 for t in transactions
            if t['type'] == 'income'
        )
        expense_gst = sum(
            t['gst_amount'] or 0 for t in transactions
            if t['type'] == 'expense'
        )
        total_gst = income_gst - expense_gst  # Net GST

        # Net amounts (excluding GST)
        income_net = sum(
            t['net_amount'] or 0 for t in transactions
            if t['type'] == 'income'
        )
        expense_net = sum(
            t['net_amount'] or 0 for t in transactions
            if t['type'] == 'expense'
        )

        ending_balance = (transactions[-1]['bank_balance']
                          if transactions else 0)

        return {
            'total_income': total_income,
            'total_expense': total_expense,
            'income_gst': income_gst,
            'expense_gst': expense_gst,
            'total_gst': total_gst,
            'income_net': income_net,
            'expense_net': expense_net,
            'net_movement': total_income - total_expense,
            'ending_balance': ending_balance
        }
