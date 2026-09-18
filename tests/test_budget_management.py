"""Tests for the BudgetManagement model."""

import sqlite3

import pytest

from model.budget_management import BudgetManagement
from model.category import Category


def _insert_transaction(db_path, category_id, amount, txn_type, date="2026-02-01"):
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO transactions (date, description, amount, type, account_id, category_id, reconciled) "
        "VALUES (?, 'Test', ?, ?, 1, ?, 0)",
        (date, amount, txn_type, category_id),
    )
    conn.commit()
    conn.close()


@pytest.mark.unit
class TestCreateBudget:
    """Tests for creating budget entries."""

    def test_create_budget_returns_id(self, company_db):
        bm = BudgetManagement(company_db)
        budget_id = bm.create_budget(
            budget_name="Q1 Budget",
            budget_year=2026,
            budget_period="Q1",
            category="Expense",
            budgeted_amount=5000.00,
            description="First quarter expenses",
            created_by="admin",
        )
        assert budget_id is not None
        assert isinstance(budget_id, int)

    def test_create_multiple_budgets_unique_ids(self, company_db):
        bm = BudgetManagement(company_db)
        id1 = bm.create_budget("Budget A", 2026, "Q1", "Expense", 1000.00)
        id2 = bm.create_budget("Budget B", 2026, "Q1", "Revenue", 2000.00)
        assert id1 != id2


@pytest.mark.unit
class TestGetBudgetByPeriod:
    """Tests for retrieving budgets by period."""

    def test_get_budget_by_period_returns_created_entries(self, company_db):
        bm = BudgetManagement(company_db)
        bm.create_budget("Q1 Budget", 2026, "Q1", "Expense", 5000.00)
        bm.create_budget("Q1 Revenue", 2026, "Q1", "Revenue", 8000.00)

        results = bm.get_budget_by_period(2026, "Q1")
        assert len(results) == 2
        categories = {r["category"] for r in results}
        assert categories == {"Expense", "Revenue"}

    def test_get_budget_by_period_empty_when_none_exist(self, company_db):
        bm = BudgetManagement(company_db)
        results = bm.get_budget_by_period(2026, "Q4")
        assert results == []

    def test_get_budget_by_period_excludes_other_periods(self, company_db):
        bm = BudgetManagement(company_db)
        bm.create_budget("Q1 Budget", 2026, "Q1", "Expense", 5000.00)
        bm.create_budget("Q2 Budget", 2026, "Q2", "Expense", 6000.00)

        results = bm.get_budget_by_period(2026, "Q1")
        assert len(results) == 1
        assert results[0]["budget_period"] == "Q1"


@pytest.mark.unit
class TestGetBudgetSummaryByCategory:
    """Tests for budget summary grouped by category."""

    def test_summary_groups_by_category(self, company_db):
        bm = BudgetManagement(company_db)
        bm.create_budget("Rent", 2026, "Q1", "Expense", 3000.00)
        bm.create_budget("Utilities", 2026, "Q1", "Expense", 500.00)
        bm.create_budget("Sales", 2026, "Q1", "Revenue", 10000.00)

        summary = bm.get_budget_summary_by_category(2026, "Q1")
        assert len(summary) == 2

        by_cat = {s["category"]: s for s in summary}
        assert by_cat["Expense"]["total_budget"] == 3500.00
        assert by_cat["Expense"]["item_count"] == 2
        assert by_cat["Revenue"]["total_budget"] == 10000.00


@pytest.mark.unit
class TestUpdateBudget:
    """Tests for updating budget entries."""

    def test_update_budget_amount(self, company_db):
        bm = BudgetManagement(company_db)
        budget_id = bm.create_budget("Q1 Budget", 2026, "Q1", "Expense", 5000.00)

        result = bm.update_budget(budget_id, 7500.00, "Updated amount")
        assert result is True

        budgets = bm.get_budget_by_period(2026, "Q1")
        assert budgets[0]["budgeted_amount"] == 7500.00
        assert budgets[0]["description"] == "Updated amount"

    def test_update_nonexistent_budget_returns_false(self, company_db):
        bm = BudgetManagement(company_db)
        result = bm.update_budget(99999, 1000.00)
        assert result is False


@pytest.mark.unit
class TestDeleteBudget:
    """Tests for soft-deleting budget entries."""

    def test_delete_budget_soft_deletes(self, company_db):
        bm = BudgetManagement(company_db)
        budget_id = bm.create_budget("Q1 Budget", 2026, "Q1", "Expense", 5000.00)

        result = bm.delete_budget(budget_id)
        assert result is True

        # Soft-deleted entries should not appear in queries
        budgets = bm.get_budget_by_period(2026, "Q1")
        assert len(budgets) == 0

    def test_delete_nonexistent_budget_returns_false(self, company_db):
        bm = BudgetManagement(company_db)
        result = bm.delete_budget(99999)
        assert result is False


@pytest.mark.unit
class TestCopyBudgetToNewPeriod:
    """Tests for copying budgets between periods."""

    def test_copy_budget_without_adjustment(self, company_db):
        bm = BudgetManagement(company_db)
        bm.create_budget("Rent", 2026, "Q1", "Expense", 3000.00)
        bm.create_budget("Sales", 2026, "Q1", "Revenue", 10000.00)

        copied = bm.copy_budget_to_new_period(2026, "Q1", 2026, "Q2")
        assert copied == 2

        q2 = bm.get_budget_by_period(2026, "Q2")
        assert len(q2) == 2

    def test_copy_budget_with_percentage_adjustment(self, company_db):
        bm = BudgetManagement(company_db)
        bm.create_budget("Rent", 2026, "Q1", "Expense", 1000.00)

        bm.copy_budget_to_new_period(2026, "Q1", 2026, "Q2", adjustment_percentage=10.0)

        q2 = bm.get_budget_by_period(2026, "Q2")
        assert len(q2) == 1
        assert q2[0]["budgeted_amount"] == pytest.approx(1100.00)


@pytest.mark.unit
class TestBudgetTemplates:
    """Tests for budget template save/load."""

    def test_save_and_list_template(self, company_db):
        bm = BudgetManagement(company_db)
        template_data = [
            {"category": "Expense", "budgeted_amount": 5000.00, "account_id": None},
            {"category": "Revenue", "budgeted_amount": 8000.00, "account_id": None},
        ]
        tid = bm.save_budget_template("Standard", template_data, description="Default template")
        assert tid is not None

        templates = bm.get_budget_templates()
        assert len(templates) == 1
        assert templates[0]["template_name"] == "Standard"

    def test_create_budget_from_template(self, company_db):
        bm = BudgetManagement(company_db)
        template_data = [
            {"category": "Expense", "budgeted_amount": 2000.00},
            {"category": "Revenue", "budgeted_amount": 5000.00},
        ]
        tid = bm.save_budget_template("Starter", template_data)

        result = bm.create_budget_from_template(tid, 2026, "Q3", "Q3 From Template")
        assert result is True

        budgets = bm.get_budget_by_period(2026, "Q3")
        assert len(budgets) == 2


@pytest.mark.unit
class TestBudgetVsActual:
    """Tests for budget vs actual comparison."""

    def test_budget_vs_actual_returns_comparison_data(self, company_db):
        bm = BudgetManagement(company_db)
        bm.create_budget("Expenses", 2026, "Q1", "Expense", 5000.00)
        bm.create_budget("Revenue", 2026, "Q1", "Revenue", 10000.00)

        # No journal entries exist so actuals should be zero
        comparison = bm.get_budget_vs_actual_data(2026, "Q1", "2026-01-01", "2026-03-31")
        assert len(comparison) == 2

        by_cat = {c["category"]: c for c in comparison}
        assert by_cat["Expense"]["budget_amount"] == 5000.00
        assert by_cat["Expense"]["actual_amount"] == 0.0
        assert by_cat["Expense"]["variance"] == pytest.approx(-5000.00)

    def test_actuals_sourced_from_ordinary_transactions(self, company_db):
        """Regression for #403: a company that never uses the manual
        journal-entry feature (the vast majority of users, who just enter
        transactions directly) must still get real actual_amount figures,
        not a permanent 0 vs. every budget line."""
        cat = Category(company_db)
        office_id = cat.create_category("Office Expenses", "Expense")
        sales_id = cat.create_category("Sales", "Revenue")

        _insert_transaction(company_db, office_id, 1200.00, "expense")
        _insert_transaction(company_db, sales_id, 3000.00, "income")

        bm = BudgetManagement(company_db)
        bm.create_budget("Expenses", 2026, "Q1", "Expense", 5000.00)
        bm.create_budget("Revenue", 2026, "Q1", "Revenue", 10000.00)

        comparison = bm.get_budget_vs_actual_data(2026, "Q1", "2026-01-01", "2026-03-31")
        by_cat = {c["category"]: c for c in comparison}

        assert by_cat["Expense"]["actual_amount"] == 1200.00
        assert by_cat["Revenue"]["actual_amount"] == 3000.00

    def test_transaction_and_journal_entry_actuals_are_additive(self, company_db):
        """Both data sources represent real, separate financial events and
        must be summed together, not one replacing the other."""
        from model.journal_entry import JournalEntry
        from model.account import Account

        cat = Category(company_db)
        office_id = cat.create_category("Office Expenses", "Expense")
        _insert_transaction(company_db, office_id, 500.00, "expense")

        acct = Account(company_db)
        expense_acct = acct.create_account(
            name="Office Supplies", account_type="Expense", currency="USD",
            opening_balance=0.0, classification="Expense",
        )
        cash_acct = acct.create_account(
            name="Cash", account_type="Asset", currency="USD",
            opening_balance=0.0, classification="Asset",
        )
        je = JournalEntry(company_db)
        je.create_journal_entry(
            date="2026-02-15",
            description="Manual adjustment",
            lines=[
                {"account_id": expense_acct, "debit_amount": 300.00, "credit_amount": 0.0},
                {"account_id": cash_acct, "debit_amount": 0.0, "credit_amount": 300.00},
            ],
        )

        bm = BudgetManagement(company_db)
        bm.create_budget("Expenses", 2026, "Q1", "Expense", 5000.00)

        comparison = bm.get_budget_vs_actual_data(2026, "Q1", "2026-01-01", "2026-03-31")
        by_cat = {c["category"]: c for c in comparison}

        assert by_cat["Expense"]["actual_amount"] == 800.00
