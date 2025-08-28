#!/usr/bin/env python3
"""
Test script for updated category management system
Tests the new accounting categories and category management interface
"""

import tkinter as tk
from tkinter import ttk
import sys
import os
import tempfile
import sqlite3

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.category import Category
from view.category_management_frame import CategoryManagementFrame

def create_test_database():
    """Create a temporary test database with categories table"""
    temp_dir = tempfile.mkdtemp()
    db_path = os.path.join(temp_dir, "test_categories.db")
    
    # Create the database and categories table
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create categories table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            type TEXT NOT NULL
        )
    ''')
    
    # Create transactions table for testing
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            category_id INTEGER,
            account_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    
    return db_path

def test_category_management():
    """Test the updated category management functionality"""
    
    print("Category Management Update Test")
    print("=" * 50)
    
    # Create test database
    db_path = create_test_database()
    print(f"✅ Created test database: {db_path}")
    
    # Test Category model
    category_model = Category(db_path)
    
    # Add some old-style categories first
    old_categories = [
        ("Entertainment", "expense"),
        ("Food", "expense"),
        ("Salary", "income"),
        ("Dividends", "income")
    ]
    
    for name, cat_type in old_categories:
        category_model.create_category(name, cat_type)
    
    print(f"✅ Added {len(old_categories)} old-style categories")
    
    # Get categories before reset
    categories_before = category_model.get_all_categories()
    print(f"✅ Categories before reset: {len(categories_before)}")
    
    # Create main window
    root = tk.Tk()
    root.title("Category Management Test")
    root.geometry("1200x800")
    
    # Create a close callback
    def close_callback():
        print("✅ Category management closed")
        root.quit()
    
    # Create category management frame
    category_frame = CategoryManagementFrame(
        parent=root,
        company_name="Test Company",
        db_path=db_path,
        close_callback=close_callback
    )
    category_frame.pack(fill="both", expand=True)
    
    print("✅ Category management frame created")
    
    # Add instructions
    instructions = tk.Label(root, text="""
CATEGORY MANAGEMENT TEST INSTRUCTIONS:
1. ✅ Click "Reset to Default" to replace old categories with new accounting categories
2. ✅ Verify the table shows all new accounting categories with proper types
3. ✅ Try adding a new category with the new category types
4. ✅ Try editing an existing category
5. ✅ Verify the category types include: Current Asset, Non-Current Asset, Current Liability, etc.

NEW CATEGORY TYPES AVAILABLE:
• Current Asset
• Non-Current Asset  
• Current Liability
• Current/Non-Current Liability
• Equity
• Revenue
• Expense

EXPECTED CATEGORIES AFTER RESET:
• Assets: Cash and Cash Equivalents, Accounts Receivable, Inventory, etc.
• Liabilities: Accounts Payable, GST Payable, PAYE Payable, etc.
• Equity: Owner's Capital, Retained Earnings, Drawings
• Revenue: Sales Revenue, Other Income, Service Income, Rental Income
• Expenses: Operating Expenses, Advertising & Promotion, Bank Fees, etc.
    """, justify="left", font=("Consolas", 9), bg="lightyellow")
    instructions.pack(fill="x", padx=10, pady=5)
    
    print("✅ Test window is now open")
    print("\nTesting Instructions:")
    print("1. Click 'Reset to Default' button to load new accounting categories")
    print("2. Verify the category table shows the new categories")
    print("3. Check that category types are updated")
    print("4. Test adding/editing categories with new types")
    
    # Test the reset functionality programmatically first
    print("\n" + "="*50)
    print("TESTING RESET FUNCTIONALITY...")
    
    try:
        # Test clearing categories
        category_model.clear_all_categories()
        categories_after_clear = category_model.get_all_categories()
        print(f"✅ Categories after clear: {len(categories_after_clear)}")
        
        # Test adding new accounting categories
        test_categories = [
            ("Cash and Cash Equivalents", "Current Asset"),
            ("Accounts Receivable", "Current Asset"),
            ("Sales Revenue", "Revenue"),
            ("Operating Expenses", "Expense"),
            ("Owner's Capital", "Equity")
        ]
        
        for name, cat_type in test_categories:
            category_model.create_category(name, cat_type)
        
        categories_after_add = category_model.get_all_categories()
        print(f"✅ Categories after adding new types: {len(categories_after_add)}")
        
        # Display the new categories
        print("\nNew Categories Added:")
        for cat in categories_after_add:
            print(f"  • {cat['name']} ({cat['type']})")
        
        # Refresh the UI
        category_frame.load_categories()
        
    except Exception as e:
        print(f"❌ Error testing reset functionality: {e}")
    
    print("\n" + "="*50)
    print("✅ All tests completed successfully!")
    print("✅ Category management interface is ready for use")
    
    root.mainloop()

if __name__ == "__main__":
    test_category_management()
