"""
Profit & Loss Report
Matches PDF sample format exactly
Shows income vs expenses by category with percentages and cash profit/loss
"""
from typing import Dict
from model.reports.base_report import IncomeExpenseReport


class ProfitLossReport(IncomeExpenseReport):
    """
    Profit and Loss Report (Income Statement)
    Format matches: Profit and Loss Report.pdf sample

    Structure:
    - Income section with categories
    - Expense section with categories and percentages
    - Grand Total row
    - Cash Profit/(Loss) calculation
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 account_id: int = None):
        super().__init__(
            db_path=db_path,
            report_name="Profit And Loss Report",
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            description=f"Profit & Loss Report for {date_from} to {date_to}"
        )

    def generate(self) -> Dict:
        """Generate Profit & Loss Report matching PDF sample"""
        if self.load_from_cache():
            return self.results

        # Query income by category
        income_data = self.query_income_by_category()

        # Query expenses by category
        expense_data = self.query_expense_by_category()

        # Calculate totals
        income_total = sum(row['net_income'] or 0 for row in income_data)
        income_gst_total = sum(row['gst_amount'] or 0 for row in income_data)

        expense_total = sum(row['net_expense'] or 0 for row in expense_data)
        expense_gst_total = sum(row['gst_amount'] or 0 for row in expense_data)

        # Calculate percentages for income categories
        for row in income_data:
            net = row.get('net_income') or 0
            if income_total > 0 and net:
                row['percentage'] = round((net / income_total) * 100, 2)
            else:
                row['percentage'] = 0

        # Calculate percentages for expense categories
        for row in expense_data:
            net = row.get('net_expense') or 0
            if expense_total > 0 and net:
                row['percentage'] = round((net / expense_total) * 100, 2)
            else:
                row['percentage'] = 0

        # Calculate grand totals and cash profit/loss
        grand_total_income = income_total
        grand_total_expense = expense_total
        grand_total_gst = income_gst_total + expense_gst_total
        cash_profit_loss = income_total - expense_total

        self.results = {
            'income': income_data,
            'income_total': income_total,
            'income_gst_total': income_gst_total,
            'expense': expense_data,
            'expense_total': expense_total,
            'expense_gst_total': expense_gst_total,
            'grand_total_income': grand_total_income,
            'grand_total_expense': grand_total_expense,
            'grand_total_gst': grand_total_gst,
            'cash_profit_loss': cash_profit_loss,
            'header': self.format_header(),
            'date_from': self.date_from,
            'date_to': self.date_to
        }

        self.save_to_cache()
        return self.results

