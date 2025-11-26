"""
Trial Balance Report
Matches PDF sample format: Cash Trial Balance with debits and credits
"""
from typing import Dict, List
from model.reports.base_report import IncomeExpenseReport


class TrialBalanceReport(IncomeExpenseReport):
    """
    Cash Trial Balance Report
    Format matches: Trial Balance.pdf sample

    Shows debits and credits that must balance
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 account_id: int = None):
        super().__init__(
            db_path=db_path,
            report_name="Cash Trial Balance",
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            description=f"Cash Trial Balance for {date_from} to {date_to}"
        )

    def generate(self) -> Dict:
        """Generate Trial Balance Report"""
        if self.load_from_cache():
            return self.results

        # Income (Credits)
        income_data = self.query_income_by_category()

        # Expenses (Debits)
        expense_data = self.query_expense_by_category()

        # Balance Sheet items
        balance_sheet_data = self._query_balance_sheet_items()

        # GST calculations
        gst_on_sales = sum(row['gst_amount'] for row in income_data)
        gst_on_expenses = sum(row['gst_amount'] for row in expense_data)

        # Bank movement
        bank_movement = self._calculate_bank_movement()

        # Calculate totals
        income_total = sum(row['net_income'] for row in income_data)
        expense_total = sum(row['net_expense'] for row in expense_data)
        balance_sheet_debits = sum(item['debit'] for item in balance_sheet_data)
        balance_sheet_credits = sum(item['credit'] for item in balance_sheet_data)

        total_debits = expense_total + balance_sheet_debits + gst_on_expenses + bank_movement
        total_credits = income_total + balance_sheet_credits + gst_on_sales

        is_balanced = abs(total_debits - total_credits) < 0.01

        self.results = {
            'income': income_data,
            'income_total': income_total,
            'expense': expense_data,
            'expense_total': expense_total,
            'balance_sheet': balance_sheet_data,
            'balance_sheet_total_debits': balance_sheet_debits,
            'balance_sheet_total_credits': balance_sheet_credits,
            'gst_on_sales': gst_on_sales,
            'gst_on_expenses': gst_on_expenses,
            'bank_movement': bank_movement,
            'total_debits': total_debits,
            'total_credits': total_credits,
            'is_balanced': is_balanced,
            'header': self.format_header()
        }

        self.save_to_cache()
        return self.results

    def _query_balance_sheet_items(self) -> List[Dict]:
        """Query balance sheet transactions"""
        conn, cursor = self._get_connection()

        query = """
            SELECT
                c.name AS category_name,
                SUM(CASE WHEN t.amount > 0 THEN t.amount ELSE 0 END) AS debit,
                SUM(CASE WHEN t.amount < 0 THEN ABS(t.amount) ELSE 0 END) AS credit
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE c.type NOT IN ('income', 'expense')
              AND t.date >= ? AND t.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id:
            query += " AND t.account_id = ?"
            params.append(self.account_id)

        query += " GROUP BY c.name ORDER BY c.name"

        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return results

    def _calculate_bank_movement(self) -> float:
        """Calculate net bank movement for the period"""
        conn, cursor = self._get_connection()

        query = """
            SELECT SUM(CASE
                WHEN t.type = 'income' THEN t.amount
                WHEN t.type = 'expense' THEN -t.amount
                ELSE 0
            END) AS movement
            FROM transactions t
            WHERE t.date >= ? AND t.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id:
            query += " AND t.account_id = ?"
            params.append(self.account_id)

        cursor.execute(query, params)
        row = cursor.fetchone()
        conn.close()

        return row['movement'] if row and row['movement'] else 0.0
