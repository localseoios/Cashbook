"""
Detailed Transaction Report
Multi-page transaction listing grouped by category with running balances
"""
from typing import Dict, List
from model.reports.base_report import IncomeExpenseReport


class DetailedTransactionReport(IncomeExpenseReport):
    """
    Detailed Report - Transaction listing by category
    Format matches: Detailed Report.pdf sample
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 account_id: int = None):
        super().__init__(
            db_path=db_path,
            report_name="Detailed Report",
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            description=f"Detailed transaction report for "
                        f"{date_from} to {date_to}"
        )

    def generate(self) -> Dict:
        """Generate Detailed Transaction Report"""
        if self.load_from_cache():
            return self.results

        # Query all transactions with GST
        transactions = self._query_all_transactions()

        # Group by type and category
        grouped = self._group_transactions(transactions)

        # Calculate running balances
        self._calculate_running_balances(grouped)

        self.results = {
            'grouped_transactions': grouped,
            'header': self.format_header(),
            'grand_totals': self._calculate_grand_totals(grouped)
        }

        self.save_to_cache()
        return self.results

    def get_export_rows(self) -> List[Dict]:
        """Flatten grouped_transactions (dict of type -> category -> list of
        transaction rows) into one transaction-per-row table for CSV/Excel.
        Neither 'grouped_transactions' nor 'grand_totals' is a top-level
        list, so the generic BaseReport guesser fell through to dumping the
        whole nested dict as a single garbled row."""
        if not self.results:
            return []

        rows = []
        grouped = self.results.get('grouped_transactions', {})
        for trans_type, categories in grouped.items():
            for category, transactions in categories.items():
                for trans in transactions:
                    rows.append({
                        'type': trans_type,
                        'category': category,
                        'date': trans.get('date', ''),
                        'description': trans.get('description', ''),
                        'gross_amount': trans.get('gross_amount', 0) or 0,
                        'gst_amount': trans.get('gst_amount', 0) or 0,
                        'net_amount': trans.get('net_amount', 0) or 0,
                        'balance': trans.get('balance', 0) or 0,
                    })
        return rows

    def _query_all_transactions(self) -> List[Dict]:
        """Query all transactions with GST information using db_manager.

        Applies the same TRANSFER_FILTER/BALANCE_SHEET_FILTER as
        query_income_by_category/query_expense_by_category so this
        report's income/expense totals reconcile with P&L and Trial
        Balance for the same period - without them, inter-account
        transfers and balance-sheet-categorized transactions (loan
        proceeds, asset purchases, etc.) were counted here as ordinary
        income/expense.
        """
        query = """
            SELECT
                v.date, v.description, v.type, v.category_name,
                v.gst_percentage, v.gross_amount, v.gst_amount, v.net_amount
            FROM v_transaction_gst v
            LEFT JOIN categories c ON v.category_id = c.id
            WHERE v.date >= ? AND v.date <= ?
        """ + self.TRANSFER_FILTER + self.BALANCE_SHEET_FILTER
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += " ORDER BY v.type, v.category_name, v.date LIMIT 50000"

        return self._db_manager.execute_query(query, tuple(params))

    def _group_transactions(self, transactions: List[Dict]) -> Dict:
        """Group transactions by type and category"""
        grouped = {'income': {}, 'expense': {}, 'balance_sheet': {}}

        for trans in transactions:
            trans_type = trans['type']
            category = trans['category_name'] or 'Uncategorized'

            if trans_type not in grouped:
                trans_type = 'balance_sheet'

            if category not in grouped[trans_type]:
                grouped[trans_type][category] = []

            grouped[trans_type][category].append(trans)

        return grouped

    def _calculate_running_balances(self, grouped: Dict):
        """Calculate running balances for each section"""
        for trans_type in grouped:
            balance = 0
            for category in grouped[trans_type]:
                for trans in grouped[trans_type][category]:
                    if trans['type'] == 'income':
                        balance += trans['net_amount'] or 0
                    elif trans['type'] == 'expense':
                        balance -= trans['net_amount'] or 0
                    trans['balance'] = balance

    def _calculate_grand_totals(self, grouped: Dict) -> Dict:
        """Calculate grand totals across all transactions"""
        total_income = 0
        total_expense = 0
        total_gst = 0

        for trans_type in grouped:
            for category in grouped[trans_type]:
                for trans in grouped[trans_type][category]:
                    net_amount = trans['net_amount'] or 0
                    gst_amount = trans['gst_amount'] or 0
                    if trans['type'] == 'income':
                        total_income += net_amount
                        total_gst += gst_amount
                    elif trans['type'] == 'expense':
                        total_expense += net_amount
                        total_gst -= gst_amount

        return {
            'total_income': total_income,
            'total_expense': total_expense,
            'total_gst': total_gst,
            'net_movement': total_income - total_expense
        }
