#!/usr/bin/env python3
"""
Test script for the simplified company management.
Tests double-click to open companies directly without complex navigation.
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

def test_database_fix():
    """Test the database schema fix"""
    print("🔧 Testing database schema fix...")
    
    try:
        # Run the fix script
        exec(open('fix_database_schema.py').read())
        print("✅ Database fix completed")
        return True
    except Exception as e:
        print(f"❌ Database fix failed: {e}")
        return False

def test_simple_interface():
    """Test the simple company interface"""
    print("\n🧪 Testing Simple Company Interface...")
    
    try:
        from model.database import Database
        from view.simple_company_list import SimpleCompanyList
        
        # Create test window
        root = ttk.Window(themename="cosmo")
        root.title("Simple Company Management Test")
        root.geometry("900x600")
        
        # Create database
        db = Database()
        
        # Test callback function
        def on_company_open(company_data):
            """Test callback for company opening"""
            company_name = company_data['name']
            ird_no = company_data.get('ird_no', 'Not set')
            currency = company_data.get('currency_code', 'NZD')
            
            message = f"""Company Opening Test:
            
Company: {company_name}
IRD No: {ird_no}
Currency: {currency}
Transactions: {company_data['transaction_count']:,}
Status: {company_data['status']}

✅ Double-click functionality working!
✅ Company details available in list
✅ No complex navigation needed"""
            
            messagebox.showinfo("Company Opened", message)
        
        # Create main frame
        main_frame = ttk.Frame(root, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        ttk.Label(
            main_frame, 
            text="🧪 Simple Company Management Test", 
            font=("Segoe UI", 16, "bold")
        ).pack(pady=(0, 20))
        
        # Instructions
        instructions = """📋 Test Instructions:

1. ✅ Companies should load in the list below
2. ✅ List shows: Company Name, IRD No, Status, Transactions, Size, Currency
3. ✅ Double-click any company to "open" it
4. ✅ Search should work by company name or IRD number
5. ✅ Sorting should work (Name, Recent, Size, Transactions)
6. ✅ No "New" or "Details" buttons - simple interface
7. ✅ Status indicators: 🟢 Active, 🟡 Recent, ⚪ Inactive

Expected Behavior:
- Double-click opens company directly
- All company details visible in the list
- Fast, responsive interface
- No complex navigation"""
        
        ttk.Label(
            main_frame, 
            text=instructions, 
            font=("Segoe UI", 10),
            justify="left"
        ).pack(pady=(0, 20))
        
        # Create simple company list
        list_frame = ttk.LabelFrame(main_frame, text="Company List", padding=15)
        list_frame.pack(fill="both", expand=True)
        
        company_list = SimpleCompanyList(list_frame, db, on_company_open)
        
        print("✅ Simple interface test window created")
        print("📋 Test the following:")
        print("   1. Companies load in the list")
        print("   2. Double-click opens companies")
        print("   3. Search and sort work")
        print("   4. IRD No and Currency columns show")
        print("   5. No 'New' or 'Details' buttons")
        
        # Start the GUI
        root.mainloop()
        
        return True
        
    except Exception as e:
        print(f"❌ Interface test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print("🧪 Simple Company Management Test Suite")
    print("=" * 50)
    
    # Step 1: Test database fix
    print("Step 1: Testing database schema fix...")
    if not test_database_fix():
        print("❌ Database fix test failed")
        return False
    
    # Step 2: Test simple interface
    print("\nStep 2: Testing simple interface...")
    if not test_simple_interface():
        print("❌ Interface test failed")
        return False
    
    print("\n✅ All tests completed!")
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ Test cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
