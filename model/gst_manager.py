"""
GST Manager - Manages GST calculations with intelligent caching
Provides NZ GST Return box calculations and period summaries
"""
from datetime import datetime
from typing import Dict, List, Optional
from model.gst_calculator import GSTCalculator
from utils.db_utils import get_db_connection


class GSTManager:
    """Manages GST calculations with intelligent caching"""

    _view_ensured = False

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.calculator = GSTCalculator(db_path)

    def _ensure_gst_view(self, conn):
        """Ensure v_transaction_gst view exists with split transaction support"""
        if GSTManager._view_ensured:
            return
        cursor = conn.cursor()
        # Ensure split tables exist (may not exist in older databases)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS split_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_transaction_id INTEGER,
                date TEXT NOT NULL,
                description TEXT NOT NULL,
                total_amount REAL NOT NULL,
                account_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                created_date TEXT NOT NULL,
                created_by TEXT,
                notes TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS split_transaction_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                split_transaction_id INTEGER NOT NULL,
                category_id INTEGER,
                account_id INTEGER,
                amount REAL NOT NULL,
                description TEXT,
                percentage REAL,
                line_order INTEGER DEFAULT 0
            )
        """)
        # Drop old view to rebuild with split transaction support
        cursor.execute("DROP VIEW IF EXISTS v_transaction_gst")
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS v_transaction_gst AS
            -- Regular (non-split) transactions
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
            WHERE t.description NOT LIKE '%(SPLIT)%'

            UNION ALL

            -- Split transaction lines (per-line GST calculation)
            SELECT
                st.parent_transaction_id as transaction_id,
                st.account_id,
                st.date,
                stl.description as description,
                stl.amount as gross_amount,
                st.type,
                stl.category_id,
                c.name as category_name,
                COALESCE(c.gst_percentage, 0) as gst_percentage,
                CASE
                    WHEN COALESCE(c.gst_percentage, 0) > 0
                    THEN ROUND(stl.amount * COALESCE(c.gst_percentage, 0)
                         / (100 + COALESCE(c.gst_percentage, 0)), 2)
                    ELSE 0
                END as gst_amount,
                CASE
                    WHEN COALESCE(c.gst_percentage, 0) > 0
                    THEN ROUND(stl.amount * 100
                         / (100 + COALESCE(c.gst_percentage, 0)), 2)
                    ELSE stl.amount
                END as net_amount
            FROM split_transaction_lines stl
            JOIN split_transactions st ON stl.split_transaction_id = st.id
            LEFT JOIN categories c ON stl.category_id = c.id
        """)
        GSTManager._view_ensured = True

    def calculate_transaction_gst(self, transaction_id: int,
                                 use_cache: bool = True) -> Optional[Dict]:
        """
        Calculate GST for a transaction with optional caching

        Args:
            transaction_id: ID of the transaction
            use_cache: Whether to use cached values (default: True)

        Returns:
            Dictionary with GST calculation or None if transaction not found
        """
        if use_cache:
            # Try cache first
            cached = self._get_from_cache(transaction_id)
            if cached:
                return cached

        # Calculate fresh
        result = self.calculator.calculate_transaction_gst(transaction_id)

        if result and use_cache:
            self._save_to_cache(result)

        return result

    def calculate_period_gst(self, date_from: str, date_to: str,
                            account_id: Optional[int] = None,
                            use_cache: bool = True) -> Dict:
        """
        Calculate GST summary for a period with NZ GST Return boxes

        Args:
            date_from: Start date (YYYY-MM-DD)
            date_to: End date (YYYY-MM-DD)
            account_id: Optional account ID filter
            use_cache: Whether to use cached values

        Returns:
            Dictionary with NZ GST Return boxes and detailed breakdown
        """
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            # Ensure the GST view exists
            self._ensure_gst_view(conn)

            # Build query
            query = """
                SELECT * FROM v_transaction_gst
                WHERE date >= ? AND date <= ?
            """
            params = [date_from, date_to]

            if account_id:
                query += " AND account_id = ?"
                params.append(account_id)

            cursor.execute(query, params)
            transactions = cursor.fetchall()

            # Aggregate GST
            income_gst = 0.0
            expense_gst = 0.0
            income_net = 0.0
            expense_net = 0.0
            income_gross = 0.0
            expense_gross = 0.0
            zero_rated_income = 0.0

            by_rate = {}
            by_category = {}

            for row in transactions:
                gst_amt = row['gst_amount']
                net_amt = row['net_amount']
                gross_amt = row['gross_amount']
                rate = row['gst_percentage']
                trans_type = row['type']
                cat_name = row['category_name'] or 'Uncategorized'

                # Aggregate by type
                if trans_type == 'income':
                    income_gst += gst_amt
                    income_net += net_amt
                    income_gross += gross_amt
                    if rate == 0:
                        zero_rated_income += gross_amt
                elif trans_type == 'expense':
                    expense_gst += gst_amt
                    expense_net += net_amt
                    expense_gross += gross_amt

                # Aggregate by rate
                rate_key = f"{rate}%"
                if rate_key not in by_rate:
                    by_rate[rate_key] = {
                        'rate': rate,
                        'income_gst': 0.0,
                        'expense_gst': 0.0,
                        'income_gross': 0.0,
                        'expense_gross': 0.0,
                        'count': 0
                    }

                if trans_type == 'income':
                    by_rate[rate_key]['income_gst'] += gst_amt
                    by_rate[rate_key]['income_gross'] += gross_amt
                elif trans_type == 'expense':
                    by_rate[rate_key]['expense_gst'] += gst_amt
                    by_rate[rate_key]['expense_gross'] += gross_amt

                by_rate[rate_key]['count'] += 1

                # Aggregate by category
                if cat_name not in by_category:
                    by_category[cat_name] = {
                        'category_name': cat_name,
                        'income_gst': 0.0,
                        'expense_gst': 0.0,
                        'income_gross': 0.0,
                        'expense_gross': 0.0,
                        'count': 0
                    }

                if trans_type == 'income':
                    by_category[cat_name]['income_gst'] += gst_amt
                    by_category[cat_name]['income_gross'] += gross_amt
                elif trans_type == 'expense':
                    by_category[cat_name]['expense_gst'] += gst_amt
                    by_category[cat_name]['expense_gross'] += gross_amt

                by_category[cat_name]['count'] += 1

            # NZ GST Return Boxes
            # Box 5: Total sales and income (including GST)
            box_5 = round(income_gross, 2)

            # Box 6: Zero rated supplies included in Box 5
            box_6 = round(zero_rated_income, 2)

            # Box 7: Subtract Box 6 from Box 5
            box_7 = round(box_5 - box_6, 2)

            # Box 8: Multiply the amount in Box 7 by 3 then divide by 23 (for 15% GST)
            # This is equivalent to income_gst for 15% GST
            # But we calculate from actual rates for flexibility
            box_8 = round(income_gst, 2)

            # Box 9: Adjustments from calculation sheet (default 0.00)
            box_9 = 0.00

            # Box 10: Add Box 8 and Box 9 - Total GST collected on sales
            box_10 = round(box_8 + box_9, 2)

            # Box 11: Total purchases and expenses (including GST)
            box_11 = round(expense_gross, 2)

            # Box 12: Multiply the amount in Box 11 by 3 then divide by 23
            # This is equivalent to expense_gst for 15% GST
            box_12 = round(expense_gst, 2)

            # Box 13: Credit adjustments from calculation sheet (default 0.00)
            box_13 = 0.00

            # Box 14: Add Box 12 and Box 13 - Total GST credit for purchases
            box_14 = round(box_12 + box_13, 2)

            # Box 15: Difference between Box 10 and Box 14 (GST to pay or refund)
            box_15 = round(box_10 - box_14, 2)

            return {
                'period': {'from': date_from, 'to': date_to},
                'boxes': {
                    'box_5': box_5,   # Total sales and income (including GST)
                    'box_6': box_6,   # Zero rated supplies
                    'box_7': box_7,   # Box 5 - Box 6
                    'box_8': box_8,   # GST on sales (3/23 formula)
                    'box_9': box_9,   # Adjustments
                    'box_10': box_10, # Total GST collected
                    'box_11': box_11, # Total purchases and expenses (including GST)
                    'box_12': box_12, # GST on purchases (3/23 formula)
                    'box_13': box_13, # Credit adjustments
                    'box_14': box_14, # Total GST credit
                    'box_15': box_15, # GST to pay (or refund if negative)
                },
                'by_gst_rate': list(by_rate.values()),
                'by_category': list(by_category.values()),
                'summary': {
                    'total_income_gst': round(income_gst, 2),
                    'total_expense_gst': round(expense_gst, 2),
                    'net_gst': box_15,
                    'total_transactions': len(transactions),
                    'gst_status': 'To Pay' if box_15 > 0 else ('Refund' if box_15 < 0 else 'Nil')
                }
            }

    def invalidate_transaction_cache(self, transaction_id: int):
        """
        Invalidate cache for a specific transaction

        Args:
            transaction_id: ID of the transaction
        """
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute(
                "DELETE FROM gst_report_cache WHERE transaction_id = ?",
                (transaction_id,)
            )
            conn.commit()

    def invalidate_category_cache(self, category_id: int):
        """
        Invalidate cache for all transactions in a category

        Args:
            category_id: ID of the category
        """
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute(
                "DELETE FROM gst_report_cache WHERE category_id = ?",
                (category_id,)
            )
            conn.commit()

    def clear_all_cache(self):
        """Clear all cached GST calculations"""
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute("DELETE FROM gst_report_cache")
            conn.commit()
            rows_deleted = cursor.rowcount
            return rows_deleted

    def _get_from_cache(self, transaction_id: int) -> Optional[Dict]:
        """
        Get cached GST calculation

        Args:
            transaction_id: ID of the transaction

        Returns:
            Cached calculation dictionary or None if not found
        """
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            cursor.execute("""
                SELECT * FROM gst_report_cache
                WHERE transaction_id = ?
                LIMIT 1
            """, (transaction_id,))

            row = cursor.fetchone()
            return dict(row) if row else None

    def _save_to_cache(self, gst_result: Dict):
        """
        Save GST calculation to cache

        Args:
            gst_result: Dictionary with GST calculation results
        """
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute("""
                INSERT OR REPLACE INTO gst_report_cache
                (transaction_id, category_id, gst_percentage, transaction_amount,
                 gst_amount, net_amount, calculation_date, report_period)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                gst_result['transaction_id'],
                gst_result.get('category_id'),
                gst_result['gst_percentage'],
                gst_result['gross_amount'],
                gst_result['gst_amount'],
                gst_result['net_amount'],
                datetime.now().isoformat(),
                gst_result.get('date', '')[:7]  # YYYY-MM
            ))

            conn.commit()

    def get_gst_rate_history(self, category_id: Optional[int] = None) -> List[Dict]:
        """
        Get GST rate change history

        Args:
            category_id: Optional category ID filter

        Returns:
            List of GST rate changes
        """
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            if category_id:
                cursor.execute("""
                    SELECT h.*, c.name as category_name
                    FROM gst_rate_history h
                    LEFT JOIN categories c ON h.category_id = c.id
                    WHERE h.category_id = ?
                    ORDER BY h.changed_date DESC
                """, (category_id,))
            else:
                cursor.execute("""
                    SELECT h.*, c.name as category_name
                    FROM gst_rate_history h
                    LEFT JOIN categories c ON h.category_id = c.id
                    ORDER BY h.changed_date DESC
                """)

            return [dict(row) for row in cursor.fetchall()]
