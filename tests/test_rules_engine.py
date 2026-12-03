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

    def test_bad_existing_regex_does_not_block_other_rules(self, engine):
        engine.add_rule("Bad regex", "[", 1, is_regex=True, priority=10)
        engine.add_rule("Office rule", "office", 2, priority=1)

        assert engine.apply_rules("expense", description="Office paper") == 2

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


class TestCrossTypeGuard:
    """A rule matching an income transaction's description must never assign
    an Expense-type category (and vice versa for expense/Revenue) — this is
    the fix for a client-reported bug where all income transactions got
    coded to an expense category via an overly-broad description rule."""

    def test_income_transaction_not_coded_to_expense_category(self, company_db):
        cat = Category(company_db)
        expense_cat_id = cat.create_category("Office Expenses", "Expense")

        engine = RulesEngine(company_db)
        # A broad rule intended for expense payments, matching a generic word
        engine.add_rule("Payment catch-all", "Payment", expense_cat_id, priority=10)

        result = engine.apply_rules("income", description="Payment received from tenant")
        assert result is None

    @pytest.mark.parametrize("category_type", ["expense", "EXPENSE"])
    def test_income_skips_other_case_expense_categories(self, company_db, category_type):
        expense_id = Category(company_db).create_category("Office Expenses", category_type)
        engine = RulesEngine(company_db)
        engine.add_rule("Payment", "Payment", expense_id)

        assert engine.apply_rules("income", description="Payment received") is None

    def test_expense_transaction_not_coded_to_revenue_category(self, company_db):
        cat = Category(company_db)
        income_cat_id = cat.create_category("Rental Income", "Revenue")

        engine = RulesEngine(company_db)
        engine.add_rule("Payment catch-all", "Payment", income_cat_id, priority=10)

        result = engine.apply_rules("expense", description="Payment to office supplier")
        assert result is None

    @pytest.mark.parametrize("category_type", ["income", "Income", "revenue"])
    def test_expense_skips_income_categories_with_any_case(self, company_db, category_type):
        income_id = Category(company_db).create_category("Rental Income", category_type)
        engine = RulesEngine(company_db)
        engine.add_rule("Payment", "Payment", income_id)

        assert engine.apply_rules("expense", description="Payment to supplier") is None

    def test_matching_type_still_works(self, company_db):
        cat = Category(company_db)
        expense_cat_id = cat.create_category("Office Expenses", "Expense")

        engine = RulesEngine(company_db)
        engine.add_rule("Payment catch-all", "Payment", expense_cat_id, priority=10)

        result = engine.apply_rules("expense", description="Payment to office supplier")
        assert result == expense_cat_id

    def test_balance_sheet_category_unrestricted_for_either_type(self, company_db):
        cat = Category(company_db)
        loan_cat_id = cat.create_category("Loan Account", "Current Liability")

        engine = RulesEngine(company_db)
        engine.add_rule("Loan rule", "Loan", loan_cat_id, priority=10)

        # Loan proceeds received (income) and a loan repayment (expense) can
        # both legitimately be coded to a balance-sheet category.
        assert engine.apply_rules("income", description="Loan proceeds") == loan_cat_id
        assert engine.apply_rules("expense", description="Loan repayment") == loan_cat_id

    def test_lower_priority_rule_used_when_higher_priority_blocked(self, company_db):
        cat = Category(company_db)
        expense_cat_id = cat.create_category("Office Expenses", "Expense")
        income_cat_id = cat.create_category("Other Income", "Revenue")

        engine = RulesEngine(company_db)
        engine.add_rule("Broad expense rule", "Payment", expense_cat_id, priority=10)
        engine.add_rule("Fallback income rule", "Payment", income_cat_id, priority=1)

        # The higher-priority rule matches by description but is blocked by
        # the type guard, so the lower-priority rule should be used instead.
        result = engine.apply_rules("income", description="Payment received")
        assert result == income_cat_id
