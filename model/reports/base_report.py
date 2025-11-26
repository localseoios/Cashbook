"""
Base Report Classes with Standard Formatting
Provides common formatting utilities for all standard reports
"""
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from model.report_framework import Report


class StandardReport(Report):
    """
    Base class for all standard reports with PDF-matching formatting
    Provides common utilities for headers, footers, and number formatting
    """

    def __init__(self, db_path: str, report_name: str, date_from: str,
                 date_to: str, account_id: Optional[int] = None,
                 description: str = ""):
        super().__init__(db_path, report_name, description)
        self.date_from = date_from
        self.date_to = date_to
        self.account_id = account_id

        # Set parameters for caching
        self.set_parameter('date_from', date_from)
        self.set_parameter('date_to', date_to)
        if account_id:
            self.set_parameter('account_id', account_id)

    def _get_connection(self):
        """Get a database connection with proper settings"""
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout = 10000")
        cursor.execute("PRAGMA foreign_keys = ON")

        # Ensure GST view exists
        self._ensure_gst_view_exists(cursor)

        return conn, cursor

    def _ensure_gst_view_exists(self, cursor):
        """Ensure v_transaction_gst view exists"""
        try:
            # Check if view exists
            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='view' AND name='v_transaction_gst'
            """)

            if not cursor.fetchone():
                # Create the view
                cursor.execute("""
                    CREATE VIEW IF NOT EXISTS v_transaction_gst AS
                    SELECT
                        t.id AS transaction_id,
                        t.date,
                        t.description,
                        t.amount AS gross_amount,
                        t.type,
                        t.account_id,
                        c.id AS category_id,
                        c.name AS category_name,
                        c.type AS category_type,
                        COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
                        CASE
                            WHEN COALESCE(c.gst_percentage, 0.0) > 0
                            THEN ROUND(t.amount * (c.gst_percentage / (100.0 + c.gst_percentage)), 2)
                            ELSE 0.0
                        END AS gst_amount,
                        CASE
                            WHEN COALESCE(c.gst_percentage, 0.0) > 0
                            THEN ROUND(t.amount - (t.amount * (c.gst_percentage / (100.0 + c.gst_percentage))), 2)
                            ELSE t.amount
                        END AS net_amount
                    FROM transactions t
                    LEFT JOIN categories c ON t.category_id = c.id
                """)
                cursor.connection.commit()
        except sqlite3.Error:
            # View already exists or other error, continue
            pass

    def get_company_name(self) -> str:
        """Get company name from database metadata"""
        try:
            conn, cursor = self._get_connection()
            cursor.execute("SELECT value FROM metadata WHERE key = 'company_name' LIMIT 1")
            row = cursor.fetchone()
            conn.close()

            if row:
                return row['value']
            return "Company Name"
        except Exception:
            return "Company Name"

    def get_company_info(self) -> Dict:
        """Get complete company information"""
        try:
            conn, cursor = self._get_connection()
            cursor.execute("SELECT key, value FROM metadata")
            metadata = {row['key']: row['value'] for row in cursor.fetchall()}
            conn.close()

            return {
                'company_name': metadata.get('company_name', 'Company Name'),
                'address': metadata.get('address', ''),
                'phone': metadata.get('phone', ''),
                'email': metadata.get('email', ''),
                'trd_no': metadata.get('trd_no', '')
            }
        except Exception:
            return {'company_name': 'Company Name'}

    def get_account_name(self) -> str:
        """Get account name or return '*** ALL ***' for all accounts"""
        if not self.account_id:
            return "*** ALL ***"

        try:
            conn, cursor = self._get_connection()
            cursor.execute("SELECT name FROM accounts WHERE id = ?", (self.account_id,))
            row = cursor.fetchone()
            conn.close()

            if row:
                return row['name']
            return "*** ALL ***"
        except Exception:
            return "*** ALL ***"

    def get_account_number(self) -> str:
        """Get account number or return '*** ALL ***' for all accounts"""
        if not self.account_id:
            return "*** ALL ***"

        try:
            conn, cursor = self._get_connection()
            cursor.execute("SELECT account_number FROM accounts WHERE id = ?", (self.account_id,))
            row = cursor.fetchone()
            conn.close()

            if row and row['account_number']:
                return row['account_number']
            return "*** ALL ***"
        except Exception:
            return "*** ALL ***"

    def format_header(self) -> Dict:
        """
        Standard header format matching PDF samples
        Returns dict with header components
        """
        company_name = self.get_company_name()
        account_display = self.get_account_number()

        return {
            'title': f"{company_name} - {self.report_name}",
            'account': account_display,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'account_label': "Account:"
        }

    def format_footer(self, page_num: int, total_pages: int) -> Dict:
        """
        Standard footer format matching PDF samples
        Returns dict with footer components
        """
        return {
            'page_text': f"Page {page_num} of {total_pages}",
            'printed_text': f"Printed {datetime.now().strftime('%d/%m/%Y')}"
        }

    def format_currency(self, amount: float) -> str:
        """
        Format as currency matching PDF samples
        Examples: 16,789.85 or (610.24) for negative
        """
        if amount < 0:
            return f"({abs(amount):,.2f})"
        return f"{amount:,.2f}"

    def format_percentage(self, value: float) -> str:
        """
        Format as percentage matching PDF samples
        Example: 43%
        """
        return f"{int(value)}%"

    def format_date(self, date_str: str) -> str:
        """
        Format date from YYYY-MM-DD to DD/MM/YYYY
        """
        try:
            if '/' in date_str:
                return date_str

            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            return date_obj.strftime('%d/%m/%Y')
        except Exception:
            return date_str

    def format_date_short(self, date_str: str) -> str:
        """
        Format date from YYYY-MM-DD to DD/MM/YY (short year)
        Example: 19/09/25
        """
        try:
            if '/' in date_str:
                # Already formatted, convert to short year
                parts = date_str.split('/')
                if len(parts) == 3 and len(parts[2]) == 4:
                    return f"{parts[0]}/{parts[1]}/{parts[2][2:]}"
                return date_str

            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            return date_obj.strftime('%d/%m/%y')
        except Exception:
            return date_str

    def format_gst_rate(self, gst_percentage: float) -> str:
        """
        Format GST rate as percentage
        Examples: 15%, 0%
        """
        return f"{int(gst_percentage)}%"

    def calculate_running_balance(self, transactions: List[Dict],
                                  initial_balance: float = 0.0) -> List[Dict]:
        """
        Add running balance to transaction list
        """
        balance = initial_balance

        for transaction in transactions:
            # Add income
            if transaction.get('net_income'):
                balance += transaction['net_income']
            # Subtract expense
            if transaction.get('net_expense'):
                balance -= transaction['net_expense']

            transaction['balance'] = balance

        return transactions

    def group_by_category(self, transactions: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Group transactions by category
        Returns dict with category names as keys
        """
        grouped = {}

        for transaction in transactions:
            category = transaction.get('category_name', 'Uncategorized')
            if category not in grouped:
                grouped[category] = []
            grouped[category].append(transaction)

        return grouped

    def calculate_subtotal(self, transactions: List[Dict],
                          field: str) -> float:
        """
        Calculate subtotal for a specific field in transaction list
        """
        return sum(t.get(field, 0.0) for t in transactions)

    def get_gst_on_amount(self, amount: float, gst_percentage: float) -> float:
        """
        Calculate GST amount from gross amount (GST-inclusive)
        Formula: GST = Amount × (GST% / (100 + GST%))
        """
        if gst_percentage <= 0:
            return 0.0

        gst_amount = amount * (gst_percentage / (100 + gst_percentage))
        return round(gst_amount, 2)

    def get_net_amount(self, gross_amount: float, gst_amount: float) -> float:
        """
        Calculate net amount (excluding GST)
        Formula: Net = Gross - GST
        """
        return round(gross_amount - gst_amount, 2)


class IncomeExpenseReport(StandardReport):
    """
    Base class for reports that deal with income and expenses
    (Profit & Loss, Detailed Report, etc.)
    """

    def query_income_by_category(self) -> List[Dict]:
        """Query income transactions grouped by category"""
        conn, cursor = self._get_connection()

        query = """
            SELECT
                c.name AS category_name,
                COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
                SUM(v.net_amount) AS net_income,
                SUM(v.gst_amount) AS gst_amount,
                SUM(v.gross_amount) AS gross_income,
                COUNT(*) AS transaction_count
            FROM v_transaction_gst v
            LEFT JOIN categories c ON v.category_id = c.id
            WHERE v.type = 'income'
              AND v.date >= ? AND v.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += " GROUP BY c.name, c.gst_percentage ORDER BY c.name"

        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return results

    def query_expense_by_category(self) -> List[Dict]:
        """Query expense transactions grouped by category"""
        conn, cursor = self._get_connection()

        query = """
            SELECT
                c.name AS category_name,
                COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
                SUM(v.net_amount) AS net_expense,
                SUM(v.gst_amount) AS gst_amount,
                SUM(v.gross_amount) AS gross_expense,
                COUNT(*) AS transaction_count
            FROM v_transaction_gst v
            LEFT JOIN categories c ON v.category_id = c.id
            WHERE v.type = 'expense'
              AND v.date >= ? AND v.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += " GROUP BY c.name, c.gst_percentage ORDER BY c.name"

        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return results

    def query_balance_sheet_transactions(self) -> List[Dict]:
        """Query balance sheet transactions (not income/expense)"""
        conn, cursor = self._get_connection()

        query = """
            SELECT
                c.name AS category_name,
                c.type AS category_type,
                SUM(t.amount) AS amount,
                COUNT(*) AS transaction_count
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type NOT IN ('income', 'expense')
              AND t.date >= ? AND t.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id:
            query += " AND t.account_id = ?"
            params.append(self.account_id)

        query += " GROUP BY c.name, c.type ORDER BY c.name"

        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return results
