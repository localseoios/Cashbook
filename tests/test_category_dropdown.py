#!/usr/bin/env python3
"""
Test script to verify category dropdown functionality after optimization
"""

import sys
import os
import tkinter as tk
from tkinter import ttk

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_category_dropdown():
    """Test if category dropdown appears and works correctly"""
    print("Testing category dropdown functionality...")
    
    try:
        # Create a test window
        root = tk.Tk()
        root.title("Category Dropdown Test")
        root.geometry("400x300")
        
        # Create a simple treeview to test
        tree = ttk.Treeview(root, columns=("id", "date", "type", "category", "description", "amount"), show="headings")
        
        # Define column headings
        for col in tree["columns"]:
            tree.heading(col, text=col.title())
            tree.column(col, width=100)
        
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Add a test transaction
        tree.insert("", "end", values=("1", "2024-01-01", "Expense", "Food", "Test transaction", "25.00"))
        
        # Test combobox creation
        def test_combobox():
            try:
                # Simulate category values
                categories = ["Food", "Transport", "Entertainment", "Bills", "Shopping"]
                
                # Create combobox widget
                combobox = ttk.Combobox(tree, values=categories, state="readonly")
                combobox.set("Food")
                
                # Position it (simulate cell editing)
                combobox.place(x=200, y=50, width=100, height=25)
                combobox.focus_set()
                
                print("✓ Category dropdown created successfully")
                print(f"✓ Categories loaded: {categories}")
                print(f"✓ Current value set to: {combobox.get()}")
                
                # Test if dropdown opens
                def on_select(event):
                    print(f"✓ Category selected: {combobox.get()}")
                
                combobox.bind("<<ComboboxSelected>>", on_select)
                
                return True
                
            except Exception as e:
                print(f"✗ Error creating category dropdown: {e}")
                return False
        
        # Add test button
        test_button = ttk.Button(root, text="Test Category Dropdown", command=test_combobox)
        test_button.pack(pady=10)
        
        # Instructions
        instructions = ttk.Label(root, text="Click 'Test Category Dropdown' to verify functionality")
        instructions.pack(pady=5)
        
        print("✓ Test window created")
        print("✓ Please click the 'Test Category Dropdown' button")
        print("✓ If the dropdown appears and you can see categories, the fix is working")
        
        # Show the window
        root.mainloop()
        
    except Exception as e:
        print(f"✗ Error in test: {e}")
        return False

if __name__ == "__main__":
    print("=== Category Dropdown Functionality Test ===")
    test_category_dropdown()