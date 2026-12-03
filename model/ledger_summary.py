"""Totals for the transactions actually displayed in the ledger."""

from decimal import Decimal

from model.gst_calculator import GSTCalculator
from utils.db_utils import get_db_connection


def summarize_transactions(transactions, gst_rates, split_details=None):
    """Sum income, expenses and inclusive GST, counting split lines once.

    GST is a sum of GST amounts on both income and expense rows, not GST
    payable. Opening entries affect the ending balance, but not income.
    """
    split_details = split_details or {}
    income = Decimal("0")
    expenses = Decimal("0")
    gst = Decimal("0")
    opening = Decimal("0")

    for transaction in transactions:
        splits = split_details.get(transaction['id'])
        lines = [line for split in splits for line in split.get('lines', [])] if splits else []
        for entry in lines or [transaction]:
            amount = Decimal(str(entry.get('amount', 0) or 0))
            entry_type = (entry.get('type') or '').lower()
            if entry_type == 'income':
                income += amount
            elif entry_type == 'expense':
                expenses += amount
            elif entry_type == 'initial':
                opening += amount

            category_id = entry.get('category_id')
            if category_id and entry_type in ('income', 'expense'):
                rate = gst_rates.get(category_id, 0) or 0
                calculated = GSTCalculator.calculate_gst_inclusive(float(amount), rate)['gst_amount']
                gst += Decimal(str(calculated))

    return {
        'income': float(income),
        'expenses': float(expenses),
        'gst': float(gst),
        'ending_balance': float(income - expenses + opening),
    }


def company_ending_balance(db_path):
    """Aggregate the whole company without loading its transaction history."""
    from model.split_transaction import SplitTransaction

    SplitTransaction(db_path)  # Ensure split tables exist for older company files.
    with get_db_connection(db_path) as (_connection, cursor):
        cursor.execute('''
            SELECT COALESCE(SUM(CASE t.type
                WHEN 'income' THEN t.amount
                WHEN 'expense' THEN -t.amount
                WHEN 'initial' THEN t.amount
                ELSE 0 END), 0)
            FROM transactions t
            WHERE NOT EXISTS (
                SELECT 1 FROM split_transactions st WHERE st.parent_transaction_id = t.id
            )
        ''')
        unsplit = Decimal(str(cursor.fetchone()[0] or 0))
        cursor.execute('''
            SELECT COALESCE(SUM(CASE stl.type
                WHEN 'income' THEN stl.amount
                WHEN 'expense' THEN -stl.amount
                ELSE 0 END), 0)
            FROM split_transaction_lines stl
            JOIN split_transactions st ON st.id = stl.split_transaction_id
            JOIN transactions t ON t.id = st.parent_transaction_id
        ''')
        split = Decimal(str(cursor.fetchone()[0] or 0))
    return float(unsplit + split)
