"""
GST Return Report - New Zealand IR372 format
Generates GST Return summary and detailed transaction listing
"""
import sqlite3
from datetime import datetime
from typing import Dict, List
from model.report_framework import Report
from model.gst_manager import GSTManager


class GSTReturnReport(Report):
    """
    NZ-style GST Return Report (IR372 format)
    Generates boxes 5, 7, 8, 10, 11, 12, 14, 15 and detailed transaction listing
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 return_period: str = "monthly", account_id: int = None):
        title = f"GST Return Report"
        description = f"NZ GST Return for {date_from} to {date_to}"
        super().__init__(db_path, title, description)

        self.date_from = date_from
        self.date_to = date_to
        self.return_period = return_period
        self.account_id = account_id
        self.gst_manager = GSTManager(db_path)

        # Set parameters for caching
        self.set_parameter('date_from', date_from)
        self.set_parameter('date_to', date_to)
        self.set_parameter('return_period', return_period)
        if account_id:
            self.set_parameter('account_id', account_id)

    def generate(self) -> Dict:
        """Generate GST return report"""
        if self.load_from_cache():
            return self.results

        try:
            # Get period summary with NZ boxes
            summary = self.gst_manager.calculate_period_gst(
                self.date_from,
                self.date_to,
                self.account_id
            )

            # Get detailed transactions
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Build query for detailed transactions
            query = """
                SELECT
                    date, description, type, category_name,
                    gross_amount, gst_percentage, gst_amount, net_amount
                FROM v_transaction_gst
                WHERE date >= ? AND date <= ?
            """
            params = [self.date_from, self.date_to]

            if self.account_id:
                query += " AND account_id = ?"
                params.append(self.account_id)

            query += " ORDER BY date, type, category_name"

            cursor.execute(query, params)
            details = [dict(row) for row in cursor.fetchall()]

            # Get category breakdown
            cursor.execute("""
                SELECT
                    category_name,
                    type,
                    gst_percentage,
                    COUNT(*) as transaction_count,
                    SUM(gross_amount) as total_gross,
                    SUM(gst_amount) as total_gst,
                    SUM(net_amount) as total_net
                FROM v_transaction_gst
                WHERE date >= ? AND date <= ?
            """ + (" AND account_id = ?" if self.account_id else "") + """
                  AND category_name IS NOT NULL
                GROUP BY category_name, type, gst_percentage
                ORDER BY type, category_name
            """, params)

            by_category = [dict(row) for row in cursor.fetchall()]

            # Format detailed report data for display
            detailed_report_data = []
            for row in details:
                trans_type = row['type']
                gst_amt = row['gst_amount']

                detailed_report_data.append({
                    'date': row['date'],
                    'details': row['description'],
                    'gst_rate': f"{row['gst_percentage']:.0f}%",
                    'income_gst': gst_amt if trans_type == 'income' else 0.00,
                    'expense_gst': gst_amt if trans_type == 'expense' else 0.00,
                    'zero_rated': row['gross_amount'] if (trans_type == 'income' and row['gst_percentage'] == 0) else 0.00,
                    'category': row['category_name'] or 'Uncategorized'
                })

            self.results = {
                'summary': summary,
                'details': details,
                'detailed_report': detailed_report_data,
                'by_category': by_category,
                'report_generated': datetime.now().isoformat(),
                'period': {
                    'from': self.date_from,
                    'to': self.date_to,
                    'return_period': self.return_period
                }
            }

            self.save_to_cache()
            return self.results

        except Exception as e:
            print(f"Error generating GST report: {e}")
            return {}
        finally:
            if conn:
                conn.close()

    def get_summary_boxes(self) -> Dict:
        """Get NZ GST Return boxes"""
        if not self.results:
            self.generate()

        return self.results.get('summary', {}).get('boxes', {})

    def get_detailed_listing(self) -> List[Dict]:
        """Get detailed transaction listing for GST return"""
        if not self.results:
            self.generate()

        return self.results.get('detailed_report', [])

    def get_category_breakdown(self) -> List[Dict]:
        """Get GST breakdown by category"""
        if not self.results:
            self.generate()

        return self.results.get('by_category', [])

    def format_for_print(self) -> str:
        """Format report for printing (text output)"""
        if not self.results:
            self.generate()

        boxes = self.get_summary_boxes()
        summary = self.results.get('summary', {}).get('summary', {})

        output = []
        output.append("=" * 80)
        output.append("GST RETURN REPORT")
        output.append(f"Period: {self.date_from} to {self.date_to}")
        output.append("=" * 80)
        output.append("")

        output.append("GOODS AND SERVICES TAX ON YOUR SALES AND INCOME")
        output.append("-" * 80)
        output.append(f"Box 5:  Total sales and income (including GST): ${boxes.get('box_5', 0):.2f}")
        output.append(f"Box 6:  Zero rated supplies: ${boxes.get('box_6', 0):.2f}")
        output.append(f"Box 7:  Subtract Box 6 from Box 5: ${boxes.get('box_7', 0):.2f}")
        output.append(f"Box 8:  GST on sales (Box 7 x 3/23): ${boxes.get('box_8', 0):.2f}")
        output.append(f"Box 9:  Adjustments: ${boxes.get('box_9', 0):.2f}")
        output.append(f"Box 10: Total GST collected: ${boxes.get('box_10', 0):.2f}")
        output.append("")

        output.append("GOODS AND SERVICES TAX ON YOUR PURCHASES AND EXPENSES")
        output.append("-" * 80)
        output.append(f"Box 11: Total purchases and expenses (including GST): ${boxes.get('box_11', 0):.2f}")
        output.append(f"Box 12: GST on purchases (Box 11 x 3/23): ${boxes.get('box_12', 0):.2f}")
        output.append(f"Box 13: Credit adjustments: ${boxes.get('box_13', 0):.2f}")
        output.append(f"Box 14: Total GST credit: ${boxes.get('box_14', 0):.2f}")
        output.append("")

        output.append("GST TO PAY")
        output.append("-" * 80)
        gst_amount = boxes.get('box_15', 0)
        gst_status = summary.get('gst_status', 'Nil')
        output.append(f"Box 15: {gst_status}: ${abs(gst_amount):.2f}")
        output.append("")

        output.append("DETAILED TRANSACTION LISTING")
        output.append("-" * 80)
        output.append(f"{'Date':<12} {'Description':<30} {'GST%':<6} {'Income GST':>12} {'Expense GST':>12}")
        output.append("-" * 80)

        for row in self.get_detailed_listing():
            output.append(
                f"{row['date']:<12} "
                f"{row['details'][:30]:<30} "
                f"{row['gst_rate']:<6} "
                f"${row['income_gst']:>11.2f} "
                f"${row['expense_gst']:>11.2f}"
            )

        output.append("-" * 80)
        output.append(f"Total transactions: {summary.get('total_transactions', 0)}")
        output.append("")

        return "\n".join(output)


# Test function
if __name__ == "__main__":
    import os

    # Test with demo database
    db_path = "demo.db"

    if os.path.exists(db_path):
        print("Testing GST Return Report")
        print("=" * 80)

        # Generate report for September 2025
        report = GSTReturnReport(
            db_path=db_path,
            date_from="2025-09-01",
            date_to="2025-09-30",
            return_period="monthly"
        )

        results = report.generate()

        if results:
            print("\nGST Return Boxes:")
            boxes = results['summary']['boxes']
            for box_num in [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]:
                print(f"  Box {box_num}: ${boxes[f'box_{box_num}']:.2f}")

            print(f"\nSummary:")
            summary = results['summary']['summary']
            print(f"  Total Transactions: {summary['total_transactions']}")
            print(f"  Income GST: ${summary['total_income_gst']:.2f}")
            print(f"  Expense GST: ${summary['total_expense_gst']:.2f}")
            print(f"  Net GST ({summary['gst_status']}): ${abs(summary['net_gst']):.2f}")

            print("\nTest completed successfully!")
        else:
            print("No results generated")
    else:
        print(f"Database {db_path} not found. Skipping test.")
