"""
GST Return Report - New Zealand IR372 format
Generates GST Return summary and detailed transaction listing
Matches official IR372 GST Return format exactly
"""
import logging
from datetime import datetime
from typing import Dict, List
from model.reports.base_report import BaseReport
from model.gst_manager import GSTManager, GST_ELIGIBILITY_SQL
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class GSTReturnReport(BaseReport):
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
        # The eligibility change must not reuse a GST report cached with
        # the old balance-sheet/zero-GST inclusion rules.
        self.set_parameter('eligibility_version', 2)
        if account_id is not None:
            self.set_parameter('account_id', account_id)

    def generate(self) -> Dict:
        """Generate GST return report matching IR372 format"""
        if self.load_from_cache():
            return self.results

        try:
            # Get period summary with NZ boxes
            summary = self.gst_manager.calculate_period_gst(
                self.date_from,
                self.date_to,
                self.account_id
            )

            # Single connection for company info, account display, and detailed transactions
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Ensure the GST view exists
                self.gst_manager._ensure_gst_view(conn)

                # Get company info (reuse connection)
                cursor.execute("SELECT key, value FROM metadata")
                metadata = {row['key']: row['value'] for row in cursor.fetchall()}
                company_info = {
                    'company_name': metadata.get('company_name', 'Company Name'),
                    'gst_number': metadata.get('company_trd_no', ''),
                    'address': metadata.get('company_address', ''),
                    'gst_basis': metadata.get('gst_basis', 'Payments')
                }

                # Get account display (reuse connection)
                account_display = "*** ALL ***"
                if self.account_id is not None:
                    cursor.execute(
                        "SELECT account_number, name FROM accounts WHERE id = ?",
                        (self.account_id,))
                    acct_row = cursor.fetchone()
                    if acct_row and acct_row['account_number']:
                        account_display = acct_row['account_number']
                    elif acct_row:
                        account_display = acct_row['name']

                # Query for detailed report (Page 2 format)
                # Join categories to get raw gst_percentage for zero-rated classification
                query = """
                    SELECT
                        v.date, v.description, v.type, v.category_name,
                        v.gross_amount, v.gst_percentage, v.gst_amount, v.net_amount,
                        c.gst_percentage as raw_gst_percentage
                    FROM v_transaction_gst v
                    LEFT JOIN categories c ON v.category_id = c.id
                    WHERE v.date >= ? AND v.date <= ?
                      AND v.description NOT LIKE 'Transfer (to %'
                      AND v.description NOT LIKE 'Transfer (from %'
                """ + GST_ELIGIBILITY_SQL
                params = [self.date_from, self.date_to]

                if self.account_id is not None:
                    query += " AND v.account_id = ?"
                    params.append(self.account_id)

                query += " ORDER BY v.date, v.type, v.category_name LIMIT 50000"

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
                    # Only truly zero-rated if category explicitly has gst_percentage=0
                    # (not NULL which means uncategorized/exempt)
                    raw_gst = row.get('raw_gst_percentage')
                    is_zero_rated = (trans_type == 'income' and gst_rate == 0
                                     and raw_gst == 0)
                    zero_rated = gross if is_zero_rated else 0.0

                    detailed_report_data.append({
                        'date': row['date'],
                        'details': row['description'] or '',
                        'gst_rate': f"{gst_rate:.0f}%",
                        'income_gst': income_gst,
                        'expense_gst': expense_gst,
                        'zero_rated': zero_rated,
                        'category': row['category_name'] or 'Uncategorized',
                        'gross_amount': gross,
                        'net_amount': row.get('net_amount') or 0,
                    })

                    totals['income_gst'] += income_gst
                    totals['expense_gst'] += expense_gst
                    totals['zero_rated'] += zero_rated

                # Get category breakdown
                cursor.execute("""
                    SELECT
                        COALESCE(v.category_name, 'Uncategorized') as category_name,
                        v.type,
                        v.gst_percentage,
                        COUNT(*) as transaction_count,
                        SUM(v.gross_amount) as total_gross,
                        SUM(v.gst_amount) as total_gst,
                        SUM(v.net_amount) as total_net
                    FROM v_transaction_gst v
                    LEFT JOIN categories c ON v.category_id = c.id
                    WHERE v.date >= ? AND v.date <= ?
                      AND v.description NOT LIKE 'Transfer (to %'
                      AND v.description NOT LIKE 'Transfer (from %'
                """ + GST_ELIGIBILITY_SQL + (" AND v.account_id = ?" if self.account_id is not None else "") + """
                    GROUP BY COALESCE(v.category_name, 'Uncategorized'), v.type, v.gst_percentage
                    ORDER BY v.type, COALESCE(v.category_name, 'Uncategorized')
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
            logger.error(f"Error generating GST report: {e}")
            import traceback
            logger.error(traceback.format_exc())
            # Return error info so the UI can display it
            return {'error': str(e)}

    def get_export_rows(self):
        """CSV/Excel export needs a flat row list, but self.results is a
        dict of nested sections (summary/details/detailed_report/...).
        Export the same Page 2 "detailed listing" rows the PDF shows, since
        that's the one flat, self-contained table in the results.
        """
        if isinstance(self.results, dict):
            return self.results.get('detailed_report') or []
        return super().get_export_rows()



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
