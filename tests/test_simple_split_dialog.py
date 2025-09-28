#!/usr/bin/env python3
"""
Test script for the new simplified split transaction dialog
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from view.simple_split_dialog import SimpleSplitDialog


def test_split_dialog():
    """Test the simplified split dialog"""
    
    # Create a test database path (use existing test company)
    test_db_path = "tests/test_company.db"
    
    if not os.path.exists(test_db_path):
        print("Test database not found. Please run the application first to create test data.")
        return
    
    # Create root window
    root = tk.Tk()
    root.title("Split Dialog Test")
    root.geometry("300x200")
    
    # Sample transaction data for testing
    sample_transaction = {
        'id': 1,
        'date': '2025-09-08',
        'amount': 245.67,
        'description': 'Office Supply Store Purchase',
        'category_name': 'Office Supplies',
        'account_id': 1,
        'type': 'expense'
    }
    
    def open_split_dialog():
        """Open the split dialog for testing"""
        try:
            dialog = SimpleSplitDialog(
                parent=root,
                db_path=test_db_path,
                transaction_data=sample_transaction,
                callback=lambda: print("Split transaction saved!")
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open split dialog: {str(e)}")
    
    def open_new_split_dialog():
        """Open the split dialog for new transaction"""
        try:
            dialog = SimpleSplitDialog(
                parent=root,
                db_path=test_db_path,
                transaction_data=None,
                callback=lambda: print("New split transaction saved!")
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open new split dialog: {str(e)}")
    
    # Create test buttons
    frame = tk.Frame(root, padx=20, pady=20)
    frame.pack(fill="both", expand=True)
    
    tk.Label(frame, text="Split Transaction Dialog Test", font=("Arial", 14, "bold")).pack(pady=10)
    
    tk.Button(frame, text="Split Existing Transaction", 
              command=open_split_dialog, 
              bg="lightblue", 
              width=25).pack(pady=5)
    
    tk.Button(frame, text="Create New Split Transaction", 
              command=open_new_split_dialog, 
              bg="lightgreen", 
              width=25).pack(pady=5)
    
    tk.Button(frame, text="Exit", 
              command=root.quit, 
              bg="lightcoral", 
              width=25).pack(pady=10)
    
    print("Split Dialog Test Started")
    print("Click the buttons to test the split transaction functionality")
    print("The dialog should match the reference image layout")
    
    root.mainloop()


if __name__ == "__main__":
    test_split_dialog()
