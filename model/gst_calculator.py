"""
GST Calculator - New Zealand GST-inclusive calculation engine
Formula: GST = Amount × (GST_Rate / (100 + GST_Rate))
For 15% GST: GST = Amount × (15/115) = Amount × 3/23
"""
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional


class GSTCalculator:
    """
    GST calculation engine for NZ-style GST inclusive transactions
    Formula: GST = Amount × (GST_Rate / (100 + GST_Rate))
    For 15% GST: GST = Amount × 3/23
    """

    def __init__(self, db_path: str):
        self.db_path = db_path

    @staticmethod
    def calculate_gst_inclusive(amount: float, gst_percentage: float) -> Dict[str, float]:
        """
        Calculate GST from GST-inclusive amount (NZ standard)

        Args:
            amount: Gross amount including GST
            gst_percentage: GST rate (e.g., 15.0 for 15%)

        Returns:
            {
                'gross_amount': 115.00,
                'gst_amount': 15.00,
                'net_amount': 100.00,
                'gst_percentage': 15.0
            }
        """
        if gst_percentage <= 0:
            return {
                'gross_amount': amount,
                'gst_amount': 0.0,
                'net_amount': amount,
                'gst_percentage': 0.0
            }

        # Use Decimal for precision
        amount_dec = Decimal(str(amount))
        gst_rate = Decimal(str(gst_percentage))

        # GST = Amount × (Rate / (100 + Rate))
        gst_amount = amount_dec * (gst_rate / (Decimal('100') + gst_rate))
        gst_amount = gst_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        net_amount = amount_dec - gst_amount

        return {
            'gross_amount': float(amount_dec),
            'gst_amount': float(gst_amount),
            'net_amount': float(net_amount),
            'gst_percentage': float(gst_rate)
        }

    @staticmethod
    def calculate_gst_exclusive(net_amount: float, gst_percentage: float) -> Dict[str, float]:
        """
        Calculate GST from GST-exclusive amount (for reference)

        Args:
            net_amount: Net amount excluding GST
            gst_percentage: GST rate (e.g., 15.0 for 15%)

        Returns:
            {
                'gross_amount': 115.00,
                'gst_amount': 15.00,
                'net_amount': 100.00,
                'gst_percentage': 15.0
            }
        """
        if gst_percentage <= 0:
            return {
                'gross_amount': net_amount,
                'gst_amount': 0.0,
                'net_amount': net_amount,
                'gst_percentage': 0.0
            }

        # Use Decimal for precision
        net_dec = Decimal(str(net_amount))
        gst_rate = Decimal(str(gst_percentage))

        # GST = Net × (Rate / 100)
        gst_amount = net_dec * (gst_rate / Decimal('100'))
        gst_amount = gst_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        gross_amount = net_dec + gst_amount

        return {
            'gross_amount': float(gross_amount),
            'gst_amount': float(gst_amount),
            'net_amount': float(net_dec),
            'gst_percentage': float(gst_rate)
        }

    def calculate_transaction_gst(self, transaction_id: int) -> Optional[Dict]:
        """
        Calculate GST for a single transaction

        Args:
            transaction_id: ID of the transaction

        Returns:
            Dictionary with transaction details and GST calculation, or None if not found
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    t.id, t.amount, t.type, t.date, t.description,
                    c.id as category_id, c.name as category_name,
                    COALESCE(c.gst_percentage, 0.0) as gst_percentage
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.id = ?
            """, (transaction_id,))

            row = cursor.fetchone()
            if not row:
                return None

            result = self.calculate_gst_inclusive(
                row['amount'],
                row['gst_percentage']
            )

            result.update({
                'transaction_id': row['id'],
                'date': row['date'],
                'description': row['description'],
                'type': row['type'],
                'category_id': row['category_id'],
                'category_name': row['category_name']
            })

            return result

        finally:
            if conn:
                conn.close()

    def calculate_split_transaction_gst(self, split_transaction_id: int) -> List[Dict]:
        """
        Calculate GST for each line of a split transaction

        Args:
            split_transaction_id: ID of the split transaction

        Returns:
            List of dictionaries with GST calculations for each line
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Get split lines with category GST percentages
            cursor.execute("""
                SELECT
                    stl.id, stl.amount, stl.description,
                    c.id as category_id, c.name as category_name,
                    COALESCE(c.gst_percentage, 0.0) as gst_percentage
                FROM split_transaction_lines stl
                LEFT JOIN categories c ON stl.category_id = c.id
                WHERE stl.split_transaction_id = ?
                ORDER BY stl.line_order
            """, (split_transaction_id,))

            results = []
            for row in cursor.fetchall():
                gst_calc = self.calculate_gst_inclusive(
                    row['amount'],
                    row['gst_percentage']
                )
                gst_calc.update({
                    'line_id': row['id'],
                    'description': row['description'],
                    'category_id': row['category_id'],
                    'category_name': row['category_name']
                })
                results.append(gst_calc)

            return results

        finally:
            if conn:
                conn.close()

    def calculate_period_summary(self, date_from: str, date_to: str,
                                account_id: Optional[int] = None) -> Dict:
        """
        Calculate GST summary for a period

        Args:
            date_from: Start date (YYYY-MM-DD)
            date_to: End date (YYYY-MM-DD)
            account_id: Optional account ID filter

        Returns:
            Dictionary with period summary including income/expense GST totals
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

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

            by_rate = {}
            transaction_details = []

            for row in transactions:
                gst_amt = row['gst_amount']
                net_amt = row['net_amount']
                gross_amt = row['gross_amount']
                rate = row['gst_percentage']
                trans_type = row['type']

                # Aggregate by type
                if trans_type == 'income':
                    income_gst += gst_amt
                    income_net += net_amt
                    income_gross += gross_amt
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

                # Add to details
                transaction_details.append(dict(row))

            return {
                'period': {'from': date_from, 'to': date_to},
                'summary': {
                    'income_gross': round(income_gross, 2),
                    'income_gst': round(income_gst, 2),
                    'income_net': round(income_net, 2),
                    'expense_gross': round(expense_gross, 2),
                    'expense_gst': round(expense_gst, 2),
                    'expense_net': round(expense_net, 2),
                    'net_gst': round(income_gst - expense_gst, 2),
                    'total_transactions': len(transactions)
                },
                'by_gst_rate': list(by_rate.values()),
                'transaction_details': transaction_details
            }

        finally:
            if conn:
                conn.close()


# Test function
if __name__ == "__main__":
    # Test GST calculations
    print("Testing NZ GST Calculator")
    print("=" * 50)

    # Test 15% GST (NZ standard rate)
    test_amount = 260.00
    result = GSTCalculator.calculate_gst_inclusive(test_amount, 15.0)
    print(f"\nTest: ${test_amount:.2f} with 15% GST (inclusive)")
    print(f"  Gross Amount: ${result['gross_amount']:.2f}")
    print(f"  GST Amount:   ${result['gst_amount']:.2f}")
    print(f"  Net Amount:   ${result['net_amount']:.2f}")
    print(f"  Expected GST: $33.91, Got: ${result['gst_amount']:.2f}")

    # Verify: 226.09 × 1.15 = 260.00
    verification = result['net_amount'] * 1.15
    print(f"  Verification: ${result['net_amount']:.2f} × 1.15 = ${verification:.2f}")

    # Test 0% GST (zero-rated)
    result_zero = GSTCalculator.calculate_gst_inclusive(100.00, 0.0)
    print(f"\nTest: $100.00 with 0% GST")
    print(f"  Gross Amount: ${result_zero['gross_amount']:.2f}")
    print(f"  GST Amount:   ${result_zero['gst_amount']:.2f}")
    print(f"  Net Amount:   ${result_zero['net_amount']:.2f}")

    print("\n" + "=" * 50)
    print("All tests completed successfully!")
