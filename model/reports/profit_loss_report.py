"""
Profit & Loss Report
Matches PDF sample format exactly
Shows income vs expenses by category with percentages and cash profit/loss
"""
from typing import Dict, List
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
        income_total = sum(row['net_income'] for row in income_data)
        income_gst_total = sum(row['gst_amount'] for row in income_data)

        expense_total = sum(row['net_expense'] for row in expense_data)
        expense_gst_total = sum(row['gst_amount'] for row in expense_data)

        # Calculate percentages for income categories (% of total income)
        for row in income_data:
            if income_total > 0:
                row['percentage'] = (row['net_income'] / income_total) * 100
            else:
                row['percentage'] = 0

        # Calculate percentages for expense categories (% of total expenses)
        for row in expense_data:
            if expense_total > 0:
                row['percentage'] = (row['net_expense'] / expense_total) * 100
            else:
                row['percentage'] = 0

        # Calculate grand totals and cash profit/loss
        grand_total_income = income_total
        grand_total_expense = expense_total
        grand_total_gst = income_gst_total + expense_gst_total  # Note: expense GST is negative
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

    def format_for_display(self) -> List[Dict]:
        """
        Format report data for UI display
        Returns list of rows matching PDF table structure
        """
        if not self.results:
            self.generate()

        rows = []

        # Header row
        header = {
            'category': 'Category',
            'percentage': '%',
            'nett_income': 'Nett Income',
            'nett_expense': 'Nett Expense',
            'gst_amount': 'GST Amount',
            'is_header': True
        }
        rows.append(header)

        # Income section
        income_section = {'category': 'Income', 'is_section_header': True}
        rows.append(income_section)

        for item in self.results['income']:
            rows.append({
                'category': f"  {item['category_name']}",
                'percentage': self.format_percentage(item['percentage']) if item['percentage'] > 0 else '',
                'nett_income': self.format_currency(item['net_income']),
                'nett_expense': '',
                'gst_amount': self.format_currency(item['gst_amount']),
                'is_data': True
            })

        # Income Total
        rows.append({
            'category': '  Income Total',
            'percentage': '',
            'nett_income': self.format_currency(self.results['income_total']),
            'nett_expense': '',
            'gst_amount': self.format_currency(self.results['income_gst_total']),
            'is_total': True
        })

        # Blank row
        rows.append({'category': '', 'is_blank': True})

        # Expense section
        expense_section = {'category': 'Expense', 'is_section_header': True}
        rows.append(expense_section)

        for item in self.results['expense']:
            rows.append({
                'category': f"  {item['category_name']}",
                'percentage': self.format_percentage(item['percentage']) if item['percentage'] > 0 else '',
                'nett_income': '',
                'nett_expense': self.format_currency(item['net_expense']),
                'gst_amount': self.format_currency(-item['gst_amount']),  # Negative for display
                'is_data': True
            })

        # Expense Total
        rows.append({
            'category': '  Expense Total',
            'percentage': '',
            'nett_income': '',
            'nett_expense': self.format_currency(self.results['expense_total']),
            'gst_amount': self.format_currency(-self.results['expense_gst_total']),
            'is_total': True
        })

        # Blank row
        rows.append({'category': '', 'is_blank': True})

        # Grand Total
        rows.append({
            'category': 'Grand Total:',
            'percentage': '',
            'nett_income': self.format_currency(self.results['grand_total_income']),
            'nett_expense': self.format_currency(self.results['grand_total_expense']),
            'gst_amount': self.format_currency(self.results['grand_total_gst']),
            'is_grand_total': True
        })

        # Blank row
        rows.append({'category': '', 'is_blank': True})

        # Cash Profit/Loss
        profit_loss_label = 'CASH PROFIT / (LOSS):'
        rows.append({
            'category': profit_loss_label,
            'percentage': '',
            'nett_income': self.format_currency(self.results['cash_profit_loss']),
            'nett_expense': '',
            'gst_amount': '',
            'is_profit_loss': True
        })

        return rows

    def get_summary(self) -> Dict:
        """Get summary statistics"""
        if not self.results:
            self.generate()

        return {
            'total_income': self.results['income_total'],
            'total_expense': self.results['expense_total'],
            'cash_profit_loss': self.results['cash_profit_loss'],
            'profit_margin': (self.results['cash_profit_loss'] / self.results['income_total'] * 100)
                             if self.results['income_total'] > 0 else 0,
            'income_category_count': len(self.results['income']),
            'expense_category_count': len(self.results['expense'])
        }


# Test function
if __name__ == "__main__":
    import os

    # Test with demo database
    db_path = "demo.db"

    if os.path.exists(db_path):
        print("Testing Profit & Loss Report")
        print("=" * 80)

        report = ProfitLossReport(
            db_path=db_path,
            date_from="2025-09-01",
            date_to="2025-09-30"
        )

        results = report.generate()

        if results:
            print(f"\n{report.format_header()['title']}")
            print(f"Account: {report.format_header()['account']}")
            print(f"From: {report.date_from} To: {report.date_to}")
            print("=" * 80)

            print("\nIncome:")
            for item in results['income']:
                print(f"  {item['category_name']:<30} {report.format_currency(item['net_income']):>12}")
            print(f"  {'Income Total':<30} {report.format_currency(results['income_total']):>12}")

            print("\nExpense:")
            for item in results['expense']:
                pct = report.format_percentage(item['percentage'])
                print(f"  {item['category_name']:<30} {pct:>5} {report.format_currency(item['net_expense']):>12}")
            print(f"  {'Expense Total':<30} {'':>5} {report.format_currency(results['expense_total']):>12}")

            print(f"\nCash Profit/(Loss): {report.format_currency(results['cash_profit_loss'])}")

            # Test summary
            summary = report.get_summary()
            print(f"\nProfit Margin: {summary['profit_margin']:.1f}%")

            print("\nTest completed successfully!")
        else:
            print("No results generated")
    else:
        print(f"Database {db_path} not found. Skipping test.")
