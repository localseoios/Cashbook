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

from model.split_transaction import SplitTransaction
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


def _filtered_opening_balance_with_splits(cursor, split_model, from_date, account_id):
    """Mirrors the exact fixed logic in view/company_frame.py's
    filter_transactions() (#489): split-parent rows are excluded from the
    raw SUM entirely, and their true net income/expense impact is added
    separately from split_transaction_lines."""
    split_parent_ids = set(split_model.get_all_split_parent_ids())

    q = """SELECT COALESCE(SUM(CASE WHEN type='income' THEN amount
           WHEN type='expense' THEN -amount
           WHEN type='initial' THEN amount ELSE 0 END), 0)
           FROM transactions WHERE date < ?"""
    params = [from_date]
    if split_parent_ids:
        placeholders = ",".join("?" * len(split_parent_ids))
        q += f" AND id NOT IN ({placeholders})"
        params.extend(split_parent_ids)
    q += " AND account_id = ?"
    params.append(account_id)
    cursor.execute(q, params)
    opening_balance = cursor.fetchone()[0] or 0.0

    pre_range_parent_ids = []
    if split_parent_ids:
        placeholders = ",".join("?" * len(split_parent_ids))
        pq = (f"SELECT id FROM transactions WHERE date < ? "
              f"AND id IN ({placeholders}) AND account_id = ?")
        cursor.execute(pq, [from_date] + list(split_parent_ids) + [account_id])
        pre_range_parent_ids = [row[0] for row in cursor.fetchall()]

    if pre_range_parent_ids:
        splits_by_parent = split_model.get_splits_for_ids(pre_range_parent_ids)
        for splits in splits_by_parent.values():
            for split in splits:
                for line in split.get('lines', []):
                    line_amount = float(line.get('amount', 0))
                    if line.get('type', 'expense').lower() == 'income':
                        opening_balance += line_amount
                    else:
                        opening_balance -= line_amount
    return opening_balance


@pytest.mark.unit
class TestFilteredOpeningBalanceIncludesSplitNetImpact:
    """Issue #489: a split-parent transaction dated before from_date has
    its true net income/expense impact come from its split lines, not its
    own stored amount/type - distinct from #400 (which only fixed
    'initial'/'transfer' handling in this same query).

    Root cause: create_split_transaction()'s UPDATE for an existing parent
    transaction only sets `amount` (to the net line total), never `type`
    (model/split_transaction.py, the UPDATE right after line insertion).
    So when splitting an originally-'expense' transaction into lines whose
    net direction flips to income, the parent row ends up with the
    CORRECT magnitude but a STALE, wrong-signed type - e.g. a $100
    expense-typed transaction split into $60 income + $20 expense (net:
    +$40 income) becomes a row with amount=40, type still 'expense'."""

    def test_split_parent_uses_net_line_impact_not_stale_parent_type(self, company_db):
        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, "
                "current_balance, created_date) VALUES "
                "('Cheque Account', 'bank', 'NZD', 0.0, 0.0, '2025-01-01')"
            )
            account_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO categories (name, type) VALUES ('Office Expenses', 'expense')"
            )
            expense_cat = cursor.lastrowid
            cursor.execute(
                "INSERT INTO categories (name, type) VALUES ('Sales', 'income')"
            )
            income_cat = cursor.lastrowid
            cursor.execute(
                "INSERT INTO transactions (date, amount, description, account_id, "
                "reconciled, type) VALUES ('2025-02-01', 100.0, 'Mixed transaction', "
                "?, 1, 'expense')",
                (account_id,),
            )
            parent_id = cursor.lastrowid
            conn.commit()

        split_model = SplitTransaction(company_db)
        split_model.create_split_transaction(
            parent_transaction_id=parent_id,
            date="2025-02-01",
            description="Mixed transaction",
            total_amount=40.0,
            account_id=account_id,
            transaction_type="income",
            split_lines=[
                {"category_id": income_cat, "amount": 60.0, "type": "income"},
                {"category_id": expense_cat, "amount": 20.0, "type": "expense"},
            ],
        )

        # Confirm the root cause: the parent row's type is stale ('expense'),
        # even though the split's true net direction is income.
        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute("SELECT amount, type FROM transactions WHERE id = ?", (parent_id,))
            stale_amount, stale_type = cursor.fetchone()
        assert (stale_amount, stale_type) == (40.0, 'expense')

        with get_db_connection(company_db) as (conn, cursor):
            opening = _filtered_opening_balance_with_splits(
                cursor, split_model, "2025-03-01", account_id
            )

        # True net impact from lines: +60 (income) - 20 (expense) = +40.
        # The pre-fix query summed the parent's stale row instead:
        # type='expense', amount=40 -> -40 (wrong sign).
        assert opening == 40.0
