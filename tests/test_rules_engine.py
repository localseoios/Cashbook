"""Tests for model/rules_engine.py — Rule CRUD and pattern matching."""
import sqlite3
import pytest

from model.rules_engine import RulesEngine
from model.category import Category
from model.account import Account


@pytest.fixture
def engine(company_db):
    """Create a RulesEngine with supporting categories."""
    cat = Category(company_db)
    cat.create_category("Office", "expense")
    cat.create_category("Travel", "expense")
    cat.create_category("Food", "expense")

    acct = Account(company_db)
    acct.create_account("Bank", "Checking Account", "NZD")

    return RulesEngine(company_db)


class TestRuleCRUD:
    def test_add_rule(self, engine):
        rid = engine.add_rule(
            name="Office supplies",
            pattern="office",
            category_id=1,
        )
        assert isinstance(rid, int)
        assert rid > 0

    def test_get_rule(self, engine):
        rid = engine.add_rule("Travel", "uber", 2)
        rule = engine.get_rule(rid)
        assert rule is not None
        assert rule["pattern"] == "uber"
        assert rule["category_id"] == 2

    def test_get_all_rules(self, engine):
        engine.add_rule("R1", "pattern1", 1)
        engine.add_rule("R2", "pattern2", 2)
        rules = engine.get_all_rules()
        assert len(rules) >= 2

    def test_update_rule(self, engine):
        rid = engine.add_rule("Old", "old_pattern", 1)
        result = engine.update_rule(rid, "New", "new_pattern", 2, priority=10)
        assert result is True

        rule = engine.get_rule(rid)
        assert rule["name"] == "New"
        assert rule["pattern"] == "new_pattern"
        assert rule["category_id"] == 2

    def test_delete_rule(self, engine):
        rid = engine.add_rule("Temp", "temp", 1)
        result = engine.delete_rule(rid)
        assert result is True
        assert engine.get_rule(rid) is None


class TestPatternMatching:
    def test_substring_match_case_insensitive(self, engine):
        assert engine.test_rule("office", "OFFICE SUPPLIES LTD") is True

    def test_substring_no_match(self, engine):
        assert engine.test_rule("uber", "Amazon purchase") is False

    def test_case_sensitive_match(self, engine):
        assert engine.test_rule("Office", "Office Supplies", is_case_sensitive=True) is True
        assert engine.test_rule("Office", "office supplies", is_case_sensitive=True) is False

    def test_regex_match(self, engine):
        assert engine.test_rule(r"uber|lyft", "Uber trip downtown", is_regex=True) is True
        assert engine.test_rule(r"uber|lyft", "Taxi fare", is_regex=True) is False


class TestRuleApplication:
    def test_apply_rules_returns_category(self, engine):
        engine.add_rule("Office rule", "office", 1)
        result = engine.apply_rules("expense", description="Office paper purchase")
        assert result == 1

    def test_apply_rules_no_match(self, engine):
        engine.add_rule("Office rule", "office", 1)
        result = engine.apply_rules("expense", description="Grocery shopping")
        assert result is None

    def test_priority_ordering(self, engine):
        engine.add_rule("Low priority", "staples", 1, priority=1)
        engine.add_rule("High priority", "staples", 2, priority=10)
        result = engine.apply_rules("expense", description="Staples store")
        assert result == 2

    def test_apply_all_rules(self, engine, company_db):
        engine.add_rule("Food rule", "restaurant", 3)

        conn = sqlite3.connect(company_db)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO transactions (date, amount, description, account_id, type, reconciled) "
            "VALUES ('2024-01-01', 50, 'Restaurant dinner', 1, 'expense', 0)"
        )
        cur.execute(
            "INSERT INTO transactions (date, amount, description, account_id, type, reconciled) "
            "VALUES ('2024-01-02', 30, 'No match here', 1, 'expense', 0)"
        )
        conn.commit()
        conn.close()

        result = engine.apply_all_rules()
        assert result["updated"] >= 1
