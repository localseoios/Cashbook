#!/usr/bin/env python3
"""
Test script for new company default categories
Tests that new companies automatically get the new accounting categories
"""

import os
import sys
import tempfile
import sqlite3

import pytest

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.database import Database
from model.category import Category

def test_new_company_default_categories():
    """Test that new companies get the new accounting categories by default"""
    # Create a temporary directory for testing
    temp_dir = tempfile.mkdtemp()
    original_dir = os.getcwd()

    try:
        # Change to temp directory
        os.chdir(temp_dir)

        # Initialize database system
        db = Database()

        # Create a new company database
        company_name = "Test Accounting Company"
        company_db_path = db.init_company_db(company_name)

        # Check the categories that were created
        category_model = Category(company_db_path)
        categories = category_model.get_all_categories()

        assert len(categories) > 0, "No categories were created for new company"

        # Group categories by type
        category_types = {}
        for cat in categories:
            cat_type = cat['type']
            if cat_type not in category_types:
                category_types[cat_type] = []
            category_types[cat_type].append(cat['name'])

        # Check for old categories that should not exist
        old_categories = ["Food", "Rent", "Transportation", "Utilities", "Entertainment",
                         "Salary", "Interest", "Dividends", "Sales"]

        found_old_categories = []
        for cat in categories:
            if cat['name'] in old_categories:
                found_old_categories.append(cat['name'])

        assert len(found_old_categories) == 0, f"Found old categories that should not exist: {found_old_categories}"

        # Verify specific important categories exist
        important_categories = [
            ("Cash and Cash Equivalents", "Current Asset"),
            ("Sales Revenue", "Revenue"),
            ("Operating Expenses", "Expense"),
            ("Owner's Capital", "Equity"),
            ("Accounts Payable", "Current Liability")
        ]

        for cat_name, expected_type in important_categories:
            found = any(
                cat['name'] == cat_name and cat['type'] == expected_type
                for cat in categories
            )
            assert found, f"Missing important category: {cat_name} ({expected_type})"

        # We expect around 67 categories
        assert len(categories) >= 50, f"Expected at least 50 categories, got {len(categories)}"

    finally:
        # Clean up
        os.chdir(original_dir)
        try:
            import shutil
            shutil.rmtree(temp_dir)
        except Exception:
            pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
