"""Tests for model/category.py — Category CRUD and GST handling."""
import sqlite3
import pytest

from model.category import Category


class TestCategoryCreate:
    def test_create_expense_category(self, category_model):
        cid = category_model.create_category("Office Supplies", "expense", gst_percentage=15.0)
        assert isinstance(cid, int)
        assert cid > 0

    def test_create_income_category(self, category_model):
        cid = category_model.create_category("Sales Revenue", "income")
        cat = category_model.get_category(cid)
        assert cat is not None
        assert cat["name"] == "Sales Revenue"
        assert cat["type"] == "income"

    def test_create_category_default_gst_zero(self, category_model):
        cid = category_model.create_category("Misc", "expense")
        cat = category_model.get_category(cid)
        assert cat["gst_percentage"] == 0.0


class TestCategoryRetrieve:
    def test_get_all_categories(self, category_model):
        category_model.create_category("Rent", "expense")
        category_model.create_category("Wages", "income")
        category_model.create_category("Insurance", "expense")

        all_cats = category_model.get_all_categories()
        assert len(all_cats) >= 3

    def test_get_all_by_type(self, category_model):
        category_model.create_category("TestExpense1", "expense")
        category_model.create_category("TestIncome1", "income")
        category_model.create_category("TestExpense2", "expense")

        expenses = category_model.get_all_categories(category_type="expense")
        expense_names = [c["name"] for c in expenses]
        assert "TestExpense1" in expense_names
        assert "TestExpense2" in expense_names
        assert all(c["type"] == "expense" for c in expenses)

    def test_get_nonexistent_category(self, category_model):
        result = category_model.get_category(9999)
        assert result is None


class TestCategoryUpdate:
    def test_update_name(self, category_model):
        cid = category_model.create_category("Old Name", "expense")
        result = category_model.update_category(cid, name="New Name")
        assert result is True
        cat = category_model.get_category(cid)
        assert cat["name"] == "New Name"

    def test_update_gst(self, category_model):
        cid = category_model.create_category("Supplies", "expense", gst_percentage=0.0)
        category_model.update_gst_percentage(cid, 15.0)
        cat = category_model.get_category(cid)
        assert abs(cat["gst_percentage"] - 15.0) < 0.01


class TestCategoryDelete:
    def test_delete_unused_category(self, category_model):
        cid = category_model.create_category("Unused", "expense")
        result = category_model.delete_category(cid)
        assert result is True
        assert category_model.get_category(cid) is None

    def test_delete_used_category_fails(self, company_db):
        cat = Category(company_db)
        cid = cat.create_category("Used", "expense")

        conn = sqlite3.connect(company_db)
        cur = conn.cursor()
        cur.execute("SELECT id FROM accounts LIMIT 1")
        row = cur.fetchone()
        if not row:
            cur.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) "
                "VALUES ('Bank', 'checking', 'NZD', 0, 0, '2024-01-01')"
            )
            acct_id = cur.lastrowid
        else:
            acct_id = row[0]

        cur.execute(
            "INSERT INTO transactions (date, amount, description, category_id, account_id, type, reconciled) "
            "VALUES ('2024-01-01', 100, 'Test', ?, ?, 'expense', 0)",
            (cid, acct_id),
        )
        conn.commit()
        conn.close()

        # Category delete should fail (returns False or raises ValueError)
        try:
            result = cat.delete_category(cid)
            assert result is False
        except ValueError:
            pass  # Also acceptable — means deletion was blocked

    def test_category_usage_count(self, company_db):
        cat = Category(company_db)
        cid = cat.create_category("Tracked", "expense")

        conn = sqlite3.connect(company_db)
        cur = conn.cursor()
        cur.execute("SELECT id FROM accounts LIMIT 1")
        row = cur.fetchone()
        if not row:
            cur.execute(
                "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) "
                "VALUES ('Bank', 'checking', 'NZD', 0, 0, '2024-01-01')"
            )
            acct_id = cur.lastrowid
        else:
            acct_id = row[0]

        for _ in range(3):
            cur.execute(
                "INSERT INTO transactions (date, amount, description, category_id, account_id, type, reconciled) "
                "VALUES ('2024-01-01', 50, 'Item', ?, ?, 'expense', 0)",
                (cid, acct_id),
            )
        conn.commit()
        conn.close()

        assert cat.get_category_usage(cid) == 3
