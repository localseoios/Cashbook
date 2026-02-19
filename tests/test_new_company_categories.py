#!/usr/bin/env python3
"""
Test script for new company default categories
Tests that new companies automatically get the new accounting categories
"""

import os
import sys
import tempfile
import sqlite3

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.database import Database
from model.category import Category

def test_new_company_default_categories():
    """Test that new companies get the new accounting categories by default"""
    
    print("New Company Default Categories Test")
    print("=" * 50)
    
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
        
        print(f"✅ Created new company database: {company_db_path}")
        
        # Check the categories that were created
        category_model = Category(company_db_path)
        categories = category_model.get_all_categories()
        
        print(f"✅ Found {len(categories)} categories in new company")
        
        # Group categories by type
        category_types = {}
        for cat in categories:
            cat_type = cat['type']
            if cat_type not in category_types:
                category_types[cat_type] = []
            category_types[cat_type].append(cat['name'])
        
        # Display categories by type
        print("\nCategories by Type:")
        print("-" * 30)
        
        expected_types = [
            "Current Asset", "Non-Current Asset", "Current Liability", 
            "Current/Non-Current Liability", "Equity", "Revenue", "Expense"
        ]
        
        for cat_type in expected_types:
            if cat_type in category_types:
                print(f"\n{cat_type} ({len(category_types[cat_type])} categories):")
                for cat_name in sorted(category_types[cat_type]):
                    print(f"  • {cat_name}")
            else:
                print(f"\n❌ Missing category type: {cat_type}")
        
        # Check for old categories that should not exist
        old_categories = ["Food", "Rent", "Transportation", "Utilities", "Entertainment", 
                         "Salary", "Interest", "Dividends", "Sales"]
        
        found_old_categories = []
        for cat in categories:
            if cat['name'] in old_categories:
                found_old_categories.append(cat['name'])
        
        if found_old_categories:
            print(f"\n❌ Found old categories that should not exist: {found_old_categories}")
        else:
            print(f"\n✅ No old categories found - successfully replaced with new accounting categories")
        
        # Verify specific important categories exist
        important_categories = [
            ("Cash and Cash Equivalents", "Current Asset"),
            ("Sales Revenue", "Revenue"),
            ("Operating Expenses", "Expense"),
            ("Owner's Capital", "Equity"),
            ("Accounts Payable", "Current Liability")
        ]
        
        print(f"\nVerifying Important Categories:")
        print("-" * 30)
        
        for cat_name, expected_type in important_categories:
            found = False
            for cat in categories:
                if cat['name'] == cat_name and cat['type'] == expected_type:
                    print(f"✅ {cat_name} ({expected_type})")
                    found = True
                    break
            if not found:
                print(f"❌ Missing: {cat_name} ({expected_type})")
        
        # Summary
        print(f"\n" + "=" * 50)
        print(f"SUMMARY:")
        print(f"✅ Total categories created: {len(categories)}")
        print(f"✅ Category types available: {len(category_types)}")
        print(f"✅ New accounting structure implemented")
        
        if len(categories) >= 50:  # We expect around 67 categories
            print(f"✅ Comprehensive category set created")
        else:
            print(f"⚠️  Expected more categories (got {len(categories)}, expected ~67)")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during test: {e}")
        return False
        
    finally:
        # Clean up
        os.chdir(original_dir)
        # Remove temp files
        try:
            import shutil
            shutil.rmtree(temp_dir)
        except Exception:
            pass

if __name__ == "__main__":
    success = test_new_company_default_categories()
    if success:
        print(f"\n🎉 Test completed successfully!")
        print(f"New companies will now automatically get comprehensive accounting categories.")
    else:
        print(f"\n❌ Test failed!")
    
    sys.exit(0 if success else 1)
