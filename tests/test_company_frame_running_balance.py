"""Regression tests for the running-balance fix in view/company_frame.py
(issue #400).

populate_tree_with_transactions() and the date-filtered opening-balance
query only applied 'income'/'expense' transactions to the running balance,
silently ignoring 'initial' (the opening-balance ledger row every account
with a non-zero starting balance gets - model/account.py create_account)
and 'transfer'. Every call site seeds the running balance at 0 (never
passes the account's real opening_balance), so the running balance was
short by exactly the opening balance amount for any such account.

CompanyFrame itself is a tkinter widget that's impractical to unit test in
isolation, so these tests verify the underlying arithmetic and the exact
SQL query the fix uses, matching utils.db_utils.recalculate_account_balance
(the authoritative balance calculation) so the ledger's running balance
always reconciles with the account's real current_balance:
'initial' contributes its own amount once; 'transfer' contributes zero.
"""

import pytest

from utils.db_utils import get_db_connection, recalculate_account_balance


def _seed_account_with_opening_balance(cursor, opening_balance=500.0):
    cursor.execute(
        "INSERT INTO accounts "
        "(name, type, currency, opening_balance, current_balance, "
        "created_date) VALUES (?, 'bank', 'NZD', ?, ?, '2025-01-01')",
        ("Cheque Account", opening_balance, opening_balance),
    )
    account_id = cursor.lastrowid
    cursor.execute(
        "INSERT INTO transactions "
        "(date, amount, description, account_id, reconciled, type) "
        "VALUES ('2025-01-01', ?, 'Opening Balance', ?, 1, 'initial')",
        (opening_balance, account_id),
    )
    return account_id


def _filtered_opening_balance_query(cursor, from_date, account_id):
    """The exact fixed query from view/company_frame.py's filter_transactions."""
    q = """SELECT COALESCE(SUM(CASE WHEN type='income' THEN amount
           WHEN type='expense' THEN -amount
           WHEN type='initial' THEN amount ELSE 0 END), 0)
           FROM transactions WHERE date < ? AND account_id = ?"""
    cursor.execute(q, (from_date, account_id))
    return cursor.fetchone()[0] or 0.0


@pytest.mark.unit
class TestRunningBalanceIncludesOpeningBalance:
    def test_filtered_opening_balance_includes_initial_row(self, company_db):
        with get_db_connection(company_db, row_factory=False) as (conn, cursor):
            account_id = _seed_account_with_opening_balance(cursor, 500.0)
            cursor.execute(
                "INSERT INTO transactions "
                "(date, amount, description, account_id, reconciled, type) "
                "VALUES ('2025-02-01', 100.0, 'Sale', ?, 1, 'income')",
                (account_id,),
            )
            conn.commit()

            opening = _filtered_opening_balance_query(cursor, "2025-03-01", account_id)

        # 500 (initial) + 100 (income before the filter date) = 600
        assert opening == 600.0

    def test_filtered_opening_balance_ignores_transfer(self, company_db):
        """'transfer' contributes zero, matching recalculate_account_balance."""
        with get_db_connection(company_db, row_factory=False) as (conn, cursor):
            account_id = _seed_account_with_opening_balance(cursor, 500.0)
            cursor.execute(
                "INSERT INTO transactions "
                "(date, amount, description, account_id, reconciled, type) "
                "VALUES ('2025-02-01', 250.0, 'Manual transfer', ?, 1, 'transfer')",
                (account_id,),
            )
            conn.commit()

            opening = _filtered_opening_balance_query(cursor, "2025-03-01", account_id)

        assert opening == 500.0

    def test_reconciles_with_recalculate_account_balance(self, company_db):
        """The running-balance formula (initial + income - expense) must
        land on exactly the same figure as the authoritative account
        balance calculation, or the ledger and the account list disagree."""
        with get_db_connection(company_db, row_factory=False) as (conn, cursor):
            account_id = _seed_account_with_opening_balance(cursor, 500.0)
            cursor.execute(
                "INSERT INTO transactions "
                "(date, amount, description, account_id, reconciled, type) "
                "VALUES ('2025-02-01', 200.0, 'Sale', ?, 1, 'income')",
                (account_id,),
            )
            cursor.execute(
                "INSERT INTO transactions "
                "(date, amount, description, account_id, reconciled, type) "
                "VALUES ('2025-02-05', 75.0, 'Supplies', ?, 1, 'expense')",
                (account_id,),
            )
            conn.commit()

            true_balance = recalculate_account_balance(cursor, account_id)
            conn.commit()

            # Running-balance loop's own formula, starting at 0 like every
            # real call site in company_frame.py does.
            cursor.execute(
                "SELECT type, amount FROM transactions WHERE account_id = ? "
                "ORDER BY date ASC", (account_id,)
            )
            running_balance = 0.0
            for txn_type, amount in cursor.fetchall():
                if txn_type in ('income', 'initial'):
                    running_balance += amount
                elif txn_type == 'expense':
                    running_balance -= amount

        assert running_balance == true_balance == 625.0
