"""
GST Return Report - New Zealand IR372 format
Generates GST Return summary and detailed transaction listing
Matches official IR372 GST Return format exactly
"""
import sqlite3
from datetime import datetime
from typing import Dict, List
from model.report_framework import Report
from model.gst_manager import GSTManager


class GSTReturnReport(Report):
    """
    NZ-style GST Return Report (IR372 format)
    Generates boxes 5-15 and detailed transaction listing

    Format matches official IR372 GST Return:
    - Page 1: GST Return summary with all boxes
    - Page 2: Detailed transaction listing
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 return_period: str = "monthly", account_id: int = None):
        title = "GST Return"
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

    def _get_company_info(self) -> Dict:
        """Get company information from metadata"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("SELECT key, value FROM metadata")
            metadata = {row['key']: row['value'] for row in cursor.fetchall()}

            return {
                'company_name': metadata.get('company_name', 'Company Name'),
                'gst_number': metadata.get('company_trd_no', ''),
                'address': metadata.get('company_address', ''),
                'gst_basis': metadata.get('gst_basis', 'Payments')
            }
        except Exception:
            return {
                'company_name': 'Company Name',
                'gst_number': '',
                'address': '',
                'gst_basis': 'Payments'
            }
        finally:
            if conn:
                conn.close()

    def _get_account_display(self) -> str:
        """Get account display name"""
        if not self.account_id:
            return "*** ALL ***"

        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute(
                "SELECT account_number, name FROM accounts WHERE id = ?",
                (self.account_id,)
            )
            row = cursor.fetchone()
            if row and row['account_number']:
                return row['account_number']
            elif row:
                return row['name']
            return "*** ALL ***"
        except Exception:
            return "*** ALL ***"
        finally:
            if conn:
                conn.close()

    def _ensure_gst_view(self, conn):
        """Ensure v_transaction_gst view exists"""
        cursor = conn.cursor()
        cursor.execute("DROP VIEW IF EXISTS v_transaction_gst")
        cursor.execute("""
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
                COALESCE(c.gst_percentage, 0) as gst_percentage,
                CASE
                    WHEN COALESCE(c.gst_percentage, 0) > 0
                    THEN ROUND(t.amount * COALESCE(c.gst_percentage, 0)
                         / (100 + COALESCE(c.gst_percentage, 0)), 2)
                    ELSE 0
                END as gst_amount,
                CASE
                    WHEN COALESCE(c.gst_percentage, 0) > 0
                    THEN ROUND(t.amount * 100
                         / (100 + COALESCE(c.gst_percentage, 0)), 2)
                    ELSE t.amount
                END as net_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
        """)

    def generate(self) -> Dict:
        """Generate GST return report matching IR372 format"""
        if self.load_from_cache():
            return self.results

        conn = None
        try:
            # Get company info
            company_info = self._get_company_info()
            account_display = self._get_account_display()

            # Get period summary with NZ boxes
            summary = self.gst_manager.calculate_period_gst(
                self.date_from,
                self.date_to,
                self.account_id
            )

            # Get detailed transactions for Page 2
            conn = sqlite3.connect(self.db_path, timeout=30)

            # Ensure the GST view exists
            self._ensure_gst_view(conn)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Query for detailed report (Page 2 format)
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

            # Format for Page 2 detailed report
            # Columns: Date | Details | GST Rate | Income GST |
            #          Expense GST | Zero Rated Inc
            detailed_report_data = []
            totals = {
                'income_gst': 0.0,
                'expense_gst': 0.0,
                'zero_rated': 0.0
            }

            for row in details:
                trans_type = row['type']
                gst_amt = row['gst_amount'] or 0
                gst_rate = row['gst_percentage'] or 0
                gross = row['gross_amount'] or 0

                income_gst = gst_amt if trans_type == 'income' else 0.0
                expense_gst = gst_amt if trans_type == 'expense' else 0.0
                is_zero_rated = trans_type == 'income' and gst_rate == 0
                zero_rated = gross if is_zero_rated else 0.0

                detailed_report_data.append({
                    'date': row['date'],
                    'details': row['description'] or '',
                    'gst_rate': f"{gst_rate:.0f}%",
                    'income_gst': income_gst,
                    'expense_gst': expense_gst,
                    'zero_rated': zero_rated,
                    'category': row['category_name'] or 'Uncategorized'
                })

                totals['income_gst'] += income_gst
                totals['expense_gst'] += expense_gst
                totals['zero_rated'] += zero_rated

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

            self.results = {
                'company_info': company_info,
                'account_display': account_display,
                'summary': summary,
                'details': details,
                'detailed_report': detailed_report_data,
                'detailed_totals': totals,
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
        company = self.results.get('company_info', {})

        output = []
        output.append("=" * 80)
        output.append("GST RETURN")
        output.append(f"Company: {company.get('company_name', '')}")
        gst_num = company.get('gst_number')
        if gst_num:
            output.append(f"GST Registration Number: {gst_num}")
        # Format period dates as dd/mm/yyyy
        try:
            from datetime import datetime
            period_from = datetime.strptime(self.date_from, '%Y-%m-%d').strftime('%d/%m/%Y')
            period_to = datetime.strptime(self.date_to, '%Y-%m-%d').strftime('%d/%m/%Y')
        except Exception:
            period_from = self.date_from
            period_to = self.date_to
        output.append(f"Period: {period_from} to {period_to}")
        basis = company.get('gst_basis', 'Payments').upper()
        output.append(f"Basis: {basis} BASIS")
        output.append("=" * 80)
        output.append("")

        output.append("GOODS AND SERVICES TAX ON YOUR SALES AND INCOME")
        output.append("-" * 80)
        b5 = boxes.get('box_5', 0)
        output.append(f"Box 5:  Total sales and income (incl GST): ${b5:,.2f}")
        b6 = boxes.get('box_6', 0)
        output.append(f"Box 6:  Zero rated supplies: ${b6:,.2f}")
        b7 = boxes.get('box_7', 0)
        output.append(f"Box 7:  Subtract Box 6 from Box 5: ${b7:,.2f}")
        b8 = boxes.get('box_8', 0)
        output.append(f"Box 8:  GST on sales (Box 7 x 3/23): ${b8:,.2f}")
        b9 = boxes.get('box_9', 0)
        output.append(f"Box 9:  Adjustments: ${b9:,.2f}")
        b10 = boxes.get('box_10', 0)
        output.append(f"Box 10: Total GST collected: ${b10:,.2f}")
        output.append("")

        output.append("GOODS AND SERVICES TAX ON YOUR PURCHASES AND EXPENSES")
        output.append("-" * 80)
        b11 = boxes.get('box_11', 0)
        output.append(f"Box 11: Total purchases/expenses (incl GST): ${b11:,.2f}")
        b12 = boxes.get('box_12', 0)
        output.append(f"Box 12: GST on purchases (Box 11 x 3/23): ${b12:,.2f}")
        b13 = boxes.get('box_13', 0)
        output.append(f"Box 13: Credit adjustments: ${b13:,.2f}")
        b14 = boxes.get('box_14', 0)
        output.append(f"Box 14: Total GST credit: ${b14:,.2f}")
        output.append("")

        output.append("GST TO PAY")
        output.append("-" * 80)
        gst_amount = boxes.get('box_15', 0)
        gst_status = summary.get('gst_status', 'Nil')
        output.append(f"Box 15: {gst_status}: ${abs(gst_amount):.2f}")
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

            print("\nSummary:")
            summary = results['summary']['summary']
            print(f"  Total Transactions: {summary['total_transactions']}")
            print(f"  Income GST: ${summary['total_income_gst']:.2f}")
            print(f"  Expense GST: ${summary['total_expense_gst']:.2f}")
            status = summary['gst_status']
            net = abs(summary['net_gst'])
            print(f"  Net GST ({status}): ${net:.2f}")

            print("\nTest completed successfully!")
        else:
            print("No results generated")
    else:
        print(f"Database {db_path} not found. Skipping test.")
