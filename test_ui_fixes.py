#!/usr/bin/env python3
"""
Test script to verify UI fixes and category functionality
"""

import os
import sys
import tkinter as tk
from tkinter import messagebox

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ttkbootstrap as ttk
from model.database import Database
from model.company_category import CompanyCategory


def test_category_dialog():
    """Test the category management dialog"""
    print("Testing category management dialog...")
    
    # Initialize database
    db = Database()
    
    # Create a simple test window
    root = ttk.Window(themename="litera")
    root.title("Category Management Test")
    root.geometry("800x600")
    
    try:
        # Import and create category management frame
        from view.company_category_management_frame import CompanyCategoryManagementFrame
        
        category_frame = CompanyCategoryManagementFrame(
            root,
            db.users_db,
            lambda: root.destroy()
        )
        category_frame.pack(fill="both", expand=True)
        
        print("✓ Category management frame created successfully")
        
        # Show the window
        root.mainloop()
        
    except Exception as e:
        print(f"✗ Error creating category management frame: {str(e)}")
        root.destroy()


def test_company_creation_dialog():
    """Test the enhanced company creation dialog"""
    print("Testing company creation dialog...")
    
    # Initialize database
    db = Database()
    
    # Create a simple test window
    root = ttk.Window(themename="litera")
    root.title("Company Creation Test")
    root.geometry("400x300")
    
    try:
        # Import and create company wizard dialog
        from view.admin_frame import CompanyWizardDialog
        
        def test_dialog():
            dialog = CompanyWizardDialog(root, db)
            dialog.show()
            
            if dialog.result:
                messagebox.showinfo("Success", "Company created successfully!")
            else:
                messagebox.showinfo("Info", "Company creation cancelled")
        
        # Create test button
        test_btn = ttk.Button(root, text="Test Company Creation Dialog", 
                             command=test_dialog, bootstyle="primary")
        test_btn.pack(pady=50)
        
        print("✓ Company creation dialog test setup complete")
        
        # Show the window
        root.mainloop()
        
    except Exception as e:
        print(f"✗ Error setting up company creation dialog test: {str(e)}")
        root.destroy()


def main():
    """Run UI tests"""
    print("=== UI Fixes Test ===\n")
    
    choice = input("Choose test:\n1. Category Management Dialog\n2. Company Creation Dialog\n3. Exit\nEnter choice (1-3): ")
    
    if choice == "1":
        test_category_dialog()
    elif choice == "2":
        test_company_creation_dialog()
    elif choice == "3":
        print("Exiting...")
    else:
        print("Invalid choice")


if __name__ == "__main__":
    main()
