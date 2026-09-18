"""Regression test for GST Return Box 8/12 rate handling (issue #415).

Box 8 (and Box 12) was computed by applying a hardcoded 3/23 (15%)
formula to the whole gross total, even though categories.gst_percentage
is a free-form 0-100 field and calculate_period_gst already computes
accurate per-transaction GST (income_gst/expense_gst). Any category using
a non-15%/non-zero rate made Box 8/10/12/14/15 wrong while
summary.total_income_gst stayed correct - an internally inconsistent
return.
"""

import pytest

from model.gst_manager import GSTManager
from utils.db_utils import get_db_connection, ensure_gst_view


def _seed_account(cursor, account_id=1, name="Cheque Account"):
    cursor.execute(
        "INSERT OR REPLACE INTO accounts "
        "(id, name, type, currency, opening_balance, current_balance, "
        "created_date) "
        "VALUES (?, ?, 'bank', 'NZD', 0.0, 0.0, '2025-01-01')",
        (account_id, name),
    )
    return account_id


def _seed_category(cursor, category_id, name, gst_percentage, cat_type="income"):
    cursor.execute(
        "INSERT OR REPLACE INTO categories (id, name, type, gst_percentage) "
        "VALUES (?, ?, ?, ?)",
        (category_id, name, cat_type, gst_percentage),
    )
    return category_id


def _seed_transaction(cursor, *, account_id, category_id, amount, date,
                      description="Test", trans_type="income"):
    cursor.execute(
        "INSERT INTO transactions "
        "(account_id, category_id, amount, date, description, type) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (account_id, category_id, amount, date, description, trans_type),
    )


@pytest.mark.unit
class TestGSTBoxRateHandling:
    def test_non_15_percent_rate_produces_correct_box_8(self, company_db):
        """A category taxed at 10% (not the standard 15%) must use its
        real rate for Box 8, not a flat 3/23 applied to the gross total."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            acct = _seed_account(cursor)
            cat = _seed_category(cursor, 1, "Imports", 10.0)
            # 1100 gross at 10% GST = 100 GST, 1000 net
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=1100.0, date="2025-09-05",
                              trans_type="income")
            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        gst = GSTManager(company_db)
        result = gst.calculate_period_gst("2025-09-01", "2025-09-30")

        assert result["boxes"]["box_8"] == 100.0
        # The old 3/23-of-gross formula would have given 1100*3/23 = 143.48.
        assert result["boxes"]["box_8"] != round(1100.0 * 3 / 23, 2)

    def test_15_percent_rate_still_correct(self, company_db):
        """The standard 15% rate must keep working exactly as before."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            acct = _seed_account(cursor)
            cat = _seed_category(cursor, 1, "Sales", 15.0)
            # 1150 gross at 15% GST = 150 GST
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=1150.0, date="2025-09-05",
                              trans_type="income")
            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        gst = GSTManager(company_db)
        result = gst.calculate_period_gst("2025-09-01", "2025-09-30")

        assert result["boxes"]["box_8"] == 150.0

    def test_box_12_uses_real_expense_rate(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            acct = _seed_account(cursor)
            cat = _seed_category(cursor, 1, "Imported Goods", 10.0, cat_type="expense")
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=1100.0, date="2025-09-06",
                              trans_type="expense")
            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        gst = GSTManager(company_db)
        result = gst.calculate_period_gst("2025-09-01", "2025-09-30")

        assert result["boxes"]["box_12"] == 100.0

    def test_box_8_matches_summary_total_income_gst(self, company_db):
        """The box total and the summary total must agree - the original
        bug's failure scenario was these two disagreeing for non-15% rates."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            acct = _seed_account(cursor)
            cat = _seed_category(cursor, 1, "Imports", 10.0)
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=1100.0, date="2025-09-05",
                              trans_type="income")
            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        gst = GSTManager(company_db)
        result = gst.calculate_period_gst("2025-09-01", "2025-09-30")

        assert result["boxes"]["box_8"] == result["summary"]["total_income_gst"]
