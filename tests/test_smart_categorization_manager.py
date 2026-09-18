"""Tests for model/smart_categorization_manager.py's cross-type safety guard.

Regression coverage for a client-reported bug: a background "smart
categorization" scan silently bulk-recategorized transactions by exact
description match with no regard for income vs expense type, so an income
transaction sharing a description with several miscoded expense transactions
got silently coded to an Expense-type category (e.g. "Office Expenses").
"""
import sqlite3

import pytest

from model.category import Category
from model.smart_categorization_manager import SmartCategorizationManager, SimilarityGroup


def _insert_transaction(db_path, description, amount, txn_type, category_id=None):
    conn = sqlite3.connect(db_path)
    cursor = conn.execute(
        "INSERT INTO transactions (date, description, amount, type, account_id, category_id, reconciled) "
        "VALUES ('2026-01-01', ?, ?, ?, 1, ?, 0)",
        (description, amount, txn_type, category_id),
    )
    txn_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return txn_id


def _get_category_id(db_path, txn_id):
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT category_id FROM transactions WHERE id = ?", (txn_id,)).fetchone()
    conn.close()
    return row[0] if row else None


@pytest.mark.unit
class TestBulkUpdateCrossTypeGuard:
    def test_expense_category_not_applied_to_income_transaction(self, company_db):
        cat = Category(company_db)
        expense_cat_id = cat.create_category("Office Expenses", "Expense")

        income_txn_id = _insert_transaction(company_db, "DIRECT CREDIT", 1000.0, "income")

        mgr = SmartCategorizationManager(company_db)
        updated = mgr._bulk_update_categories([income_txn_id], expense_cat_id)

        assert updated == 0
        assert _get_category_id(company_db, income_txn_id) is None

    def test_revenue_category_not_applied_to_expense_transaction(self, company_db):
        cat = Category(company_db)
        income_cat_id = cat.create_category("Rental Income", "Revenue")

        expense_txn_id = _insert_transaction(company_db, "DIRECT DEBIT", 50.0, "expense")

        mgr = SmartCategorizationManager(company_db)
        updated = mgr._bulk_update_categories([expense_txn_id], income_cat_id)

        assert updated == 0
        assert _get_category_id(company_db, expense_txn_id) is None

    def test_matching_type_still_applies(self, company_db):
        cat = Category(company_db)
        expense_cat_id = cat.create_category("Office Expenses", "Expense")
        expense_txn_id = _insert_transaction(company_db, "Stationery", 20.0, "expense")

        mgr = SmartCategorizationManager(company_db)
        updated = mgr._bulk_update_categories([expense_txn_id], expense_cat_id)

        assert updated == 1
        assert _get_category_id(company_db, expense_txn_id) == expense_cat_id

    def test_balance_sheet_category_applies_to_either_type(self, company_db):
        cat = Category(company_db)
        loan_cat_id = cat.create_category("Loan Account", "Current Liability")
        income_txn_id = _insert_transaction(company_db, "Loan proceeds", 5000.0, "income")
        expense_txn_id = _insert_transaction(company_db, "Loan repayment", 200.0, "expense")

        mgr = SmartCategorizationManager(company_db)
        updated = mgr._bulk_update_categories([income_txn_id, expense_txn_id], loan_cat_id)

        assert updated == 2
        assert _get_category_id(company_db, income_txn_id) == loan_cat_id
        assert _get_category_id(company_db, expense_txn_id) == loan_cat_id


@pytest.mark.unit
class TestAutoCategorizeExactMatchesCrossType:
    def test_income_transaction_not_coded_from_expense_majority(self, company_db):
        """Several expense transactions sharing a description are already
        (mis)coded to an Expense category; a new income transaction with the
        same description must NOT inherit that category."""
        cat = Category(company_db)
        expense_cat_id = cat.create_category("Office Expenses", "Expense")

        for _ in range(5):
            _insert_transaction(company_db, "DIRECT CREDIT", 50.0, "expense", expense_cat_id)

        income_txn_id = _insert_transaction(company_db, "DIRECT CREDIT", 1000.0, "income")

        mgr = SmartCategorizationManager(company_db)
        group = SimilarityGroup(
            group_id="g1",
            representative_transaction={"id": income_txn_id, "description": "DIRECT CREDIT", "type": "income"},
            similar_transactions=[],
            similarity_scores={},
        )

        remaining, auto_count = mgr.auto_categorize_exact_matches([group])

        assert auto_count == 0
        assert len(remaining) == 1
        assert _get_category_id(company_db, income_txn_id) is None

    def test_income_transaction_coded_from_its_own_type_majority(self, company_db):
        """When the same description has an established majority category
        for the SAME transaction type, that categorization should still work."""
        cat = Category(company_db)
        income_cat_id = cat.create_category("Rental Income", "Revenue")
        expense_cat_id = cat.create_category("Office Expenses", "Expense")

        for _ in range(5):
            _insert_transaction(company_db, "DIRECT CREDIT", 50.0, "expense", expense_cat_id)
        for _ in range(3):
            _insert_transaction(company_db, "DIRECT CREDIT", 1000.0, "income", income_cat_id)

        new_income_txn_id = _insert_transaction(company_db, "DIRECT CREDIT", 1200.0, "income")

        mgr = SmartCategorizationManager(company_db)
        group = SimilarityGroup(
            group_id="g1",
            representative_transaction={"id": new_income_txn_id, "description": "DIRECT CREDIT", "type": "income"},
            similar_transactions=[],
            similarity_scores={},
        )

        remaining, auto_count = mgr.auto_categorize_exact_matches([group])

        assert auto_count == 1
        assert _get_category_id(company_db, new_income_txn_id) == income_cat_id
