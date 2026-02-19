#!/usr/bin/env python3
"""
Test script to verify the improved transaction dialog layout and button visibility.
"""

import os
import sys
import sqlite3
import tempfile
import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.transaction import TransactionManager
from view.improved_transaction_dialog import ImprovedTransactionDialog


def create_test_database():
    """Create a test database with basic structure"""
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            currency TEXT DEFAULT 'USD',
            opening_balance REAL DEFAULT 0,
            current_balance REAL DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            category_id INTEGER,
            account_id INTEGER NOT NULL,
            reconciled INTEGER DEFAULT 0,
            type TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
    ''')
    
    # Insert test data
    categories = [
        (1, 'Travel', 'expense'),
        (2, 'Food', 'expense'),
        (3, 'Salary', 'income'),
    ]
    cursor.executemany('INSERT INTO categories (id, name, type) VALUES (?, ?, ?)', categories)
    
    accounts = [
        (1, 'Main Checking', 'checking', 'USD', 1000.0, 1000.0),
        (2, 'Savings Account', 'savings', 'USD', 5000.0, 5000.0),
    ]
    cursor.executemany('INSERT INTO accounts (id, name, type, currency, opening_balance, current_balance) VALUES (?, ?, ?, ?, ?, ?)', accounts)
    
    conn.commit()
    conn.close()
    
    return db_path


def test_dialog_layout():
    """Test the dialog layout and button visibility"""
    print("🧪 Testing Transaction Dialog Layout...")
    
    # Create test database
    db_path = create_test_database()
    
    try:
        # Create root window
        root = ttk.Window(themename="cosmo")
        root.title("Dialog Layout Test")
        root.geometry("400x300")
        
        # Create transaction manager
        transaction_manager = TransactionManager(db_path)
        
        # Create test button
        def show_add_dialog():
            dialog = ImprovedTransactionDialog(
                parent=root,
                transaction_manager=transaction_manager,
                mode="add"
            )
            result = dialog.show()
            if result:
                print(f"Dialog result: {result}")
            else:
                print("Dialog was cancelled")
        
        def show_edit_dialog():
            # Create a sample transaction for editing
            transaction_data = {
                'id': 1,
                'date': '2024-01-15',
                'amount': 47.50,
                'description': 'Test Transaction',
                'type': 'expense',
                'account_id': 1,
                'category_id': 1,
                'reconciled': 0
            }
            
            dialog = ImprovedTransactionDialog(
                parent=root,
                transaction_manager=transaction_manager,
                mode="edit",
                transaction_data=transaction_data
            )
            result = dialog.show()
            if result:
                print(f"Edit dialog result: {result}")
            else:
                print("Edit dialog was cancelled")
        
        # Create test interface
        main_frame = ttk.Frame(root, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        ttk.Label(main_frame, text="Transaction Dialog Layout Test", font=("Segoe UI", 14, "bold")).pack(pady=(0, 20))
        
        ttk.Button(
            main_frame, 
            text="🧪 Test Add Transaction Dialog", 
            command=show_add_dialog,
            bootstyle=SUCCESS,
            width=30
        ).pack(pady=10)
        
        ttk.Button(
            main_frame, 
            text="🧪 Test Edit Transaction Dialog", 
            command=show_edit_dialog,
            bootstyle=PRIMARY,
            width=30
        ).pack(pady=10)
        
        ttk.Label(
            main_frame, 
            text="Click the buttons above to test the dialog layout.\nCheck that Save/Cancel buttons are visible at the bottom.",
            font=("Segoe UI", 10),
            justify="center"
        ).pack(pady=20)
        
        # Instructions
        instructions = """
Instructions for Testing:
1. Click 'Test Add Transaction Dialog'
2. Verify all fields are visible
3. Scroll down to check Save/Cancel buttons are visible
4. Test with different window sizes
5. Check that dialog is properly sized and centered

Expected Layout:
- Dialog size: 650x700
- All form fields visible
- Save/Cancel buttons at bottom
- Proper spacing and padding
        """
        
        ttk.Label(
            main_frame, 
            text=instructions,
            font=("Segoe UI", 9),
            justify="left",
            foreground="gray"
        ).pack(pady=10)
        
        print("✅ Test window created successfully!")
        print("📋 Instructions:")
        print("   1. Click 'Test Add Transaction Dialog' to test the add dialog")
        print("   2. Click 'Test Edit Transaction Dialog' to test the edit dialog")
        print("   3. Verify that Save/Cancel buttons are visible at the bottom")
        print("   4. Check that all fields fit properly in the dialog")
        print("   5. Close the test window when done")
        
        # Start the GUI
        root.mainloop()
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        try:
            os.unlink(db_path)
        except Exception:
            pass


if __name__ == "__main__":
    print("🧪 Transaction Dialog Layout Test")
    print("=" * 50)
    
    success = test_dialog_layout()
    
    if success:
        print("\n✅ Layout test completed!")
        print("📋 If buttons were visible and layout looked good, the fix is working!")
    else:
        print("\n❌ Layout test failed!")
        print("📋 Check the error messages above for details.")
    
    sys.exit(0 if success else 1)
