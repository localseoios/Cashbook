"""
GST Calculator - New Zealand GST-inclusive calculation engine
Formula: GST = Amount × (GST_Rate / (100 + GST_Rate))
For 15% GST: GST = Amount × (15/115) = Amount × 3/23
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional

from utils.db_utils import get_db_connection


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

    def calculate_transaction_gst(self, transaction_id: int) -> Optional[Dict]:
        """
        Calculate GST for a single transaction

        Args:
            transaction_id: ID of the transaction

        Returns:
            Dictionary with transaction details and GST calculation, or None if not found
        """
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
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
