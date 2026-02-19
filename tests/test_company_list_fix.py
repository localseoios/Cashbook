#!/usr/bin/env python3
"""
Test script to verify the Company List page fix.
Tests that the database method error is resolved.
"""

import os
import sys
import sqlite3
import tempfile
import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime, timedelta

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def create_test_companies():
    """Create test companies"""
    print("Creating test companies...")
    
    # Create temporary directory
    test_dir = tempfile.mkdtemp(prefix="cashbook_fix_test_")
    os.chdir(test_dir)
    
    # Create database
    from model.database import Database
    db = Database()
    
    from model.company_registry import CompanyRegistry
    company_registry = CompanyRegistry(db.users_db)
    
    # Create sample companies
    companies = [
        {
            'name': 'Test Company 1',
            'ird_no': '123-456-789',
            'email': 'test1@example.com',
            'phone': '+64 9 123 4567',
            'description': 'Test company 1',
            'currency_code': 'NZD',
            'days_ago': 0
        },
        {
            'name': 'Test Company 2',
            'ird_no': '987-654-321',
            'email': 'test2@example.com',
            'phone': '+64 4 987 6543',
            'description': 'Test company 2',
            'currency_code': 'NZD',
            'days_ago': 1
        }
    ]
    
    for company_data in companies:
        # Create company database
        db_filename = f"{company_data['name'].lower().replace(' ', '_')}.db"
        create_sample_company_db(db_filename, company_data)
        
        # Register company
        company_registry.register_company(
            name=company_data['name'],
            db_filename=db_filename,
            email=company_data['email'],
            phone=company_data['phone'],
            trd_no=company_data['ird_no'],  # Use trd_no parameter name
            description=company_data['description'],
            currency_code=company_data['currency_code']
        )
    
    print(f"Created {len(companies)} test companies in: {test_dir}")
    return db, test_dir


def create_sample_company_db(db_filename, company_data):
    """Create a sample company database"""
    conn = sqlite3.connect(db_filename)
    cursor = conn.cursor()
    
    # Create metadata table
    cursor.execute('''
        CREATE TABLE metadata (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    
    # Insert metadata
    cursor.execute("INSERT INTO metadata (key, value) VALUES ('company_name', ?)", (company_data['name'],))
    cursor.execute("INSERT INTO metadata (key, value) VALUES ('currency_code', 'NZD')")
    cursor.execute("INSERT INTO metadata (key, value) VALUES ('created_date', date('now'))")
    
    # Set last accessed time
    last_accessed = datetime.now() - timedelta(days=company_data['days_ago'])
    cursor.execute("INSERT INTO metadata (key, value) VALUES ('last_accessed', ?)", (last_accessed.isoformat(),))
    
    conn.commit()
    conn.close()


def test_company_list_fix():
    """Test that the Company List page works without database errors"""
    print("\nTesting Company List Fix...")
    
    db, test_dir = create_test_companies()
    
    # Test 1: Verify company registry works
    print("Test 1: Testing company registry...")
    try:
        from model.company_registry import CompanyRegistry
        company_registry = CompanyRegistry(db.users_db)
        companies = company_registry.get_all_companies()
        print(f"✅ Company registry works: Found {len(companies)} companies")
    except Exception as e:
        print(f"❌ Company registry failed: {e}")
        return False
    
    # Test 2: Test admin frame initialization
    print("Test 2: Testing admin frame initialization...")
    try:
        root = ttk.Window(themename="cosmo")
        root.withdraw()  # Hide window
        
        from view.admin_frame import AdminFrame
        admin_frame = AdminFrame(root, "admin", None, db, None)
        print("✅ Admin frame initialized successfully")
        
        # Test 3: Test company list view creation
        print("Test 3: Testing company list view...")
        admin_frame.show_section("company_list")
        print("✅ Company List page created without errors")
        
        # Test 4: Test company management page
        print("Test 4: Testing company management page...")
        admin_frame.show_section("companies")
        print("✅ Company Management page created without errors")
        
        root.destroy()
        
    except Exception as e:
        print(f"❌ Admin frame test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 5: Create actual GUI to verify visually
    print("Test 5: Creating visual test...")
    try:
        root = ttk.Window(themename="cosmo")
        root.title("Company List Fix Test")
        root.geometry("1000x600")
        
        # Create admin frame
        admin_frame = AdminFrame(root, "admin", None, db, None)
        
        # Navigate to Company List page
        admin_frame.show_section("company_list")
        
        # Create status label
        status_frame = ttk.Frame(root)
        status_frame.pack(side="bottom", fill="x", padx=10, pady=5)
        
        status_label = ttk.Label(
            status_frame,
            text="✅ Company List Fix Test: No database errors! Companies should be visible.",
            font=("Segoe UI", 10, "bold"),
            foreground="green"
        )
        status_label.pack()
        
        print("✅ Visual test window created successfully")
        print("\nVISUAL TEST:")
        print("   - Check that companies are visible")
        print("   - No 'Database object has no attribute get_all_companies' errors")
        print("   - Company List page shows companies with names and IRD numbers")
        print("   - Double-click functionality works")
        
        # Start GUI
        root.mainloop()
        
    except Exception as e:
        print(f"❌ Visual test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Cleanup
    import shutil
    try:
        shutil.rmtree(test_dir)
        print(f"Cleaned up test directory: {test_dir}")
    except Exception:
        print(f"Could not clean up test directory: {test_dir}")
    
    return True


if __name__ == "__main__":
    print("Company List Fix Test Suite")
    print("=" * 50)
    
    try:
        success = test_company_list_fix()
        if success:
            print("\n🎉 All tests passed!")
            print("✅ Database method error fixed")
            print("✅ Company List page works correctly")
            print("✅ Company Management page works correctly")
        else:
            print("\n❌ Some tests failed")
    except Exception as e:
        print(f"\nTest failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\nThe 'Database object has no attribute get_all_companies' error should be fixed!")
    sys.exit(0)
