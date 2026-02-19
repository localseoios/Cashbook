#!/usr/bin/env python3
"""
Test script for the new Company List page.
Tests the simple company list with name and IRD number display.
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
    """Create test companies with different access times"""
    print("Creating test companies...")
    
    # Create temporary directory
    test_dir = tempfile.mkdtemp(prefix="cashbook_company_list_test_")
    os.chdir(test_dir)
    
    # Create database
    from model.database import Database
    db = Database()
    
    from model.company_registry import CompanyRegistry
    company_registry = CompanyRegistry(db.users_db)
    
    # Create sample companies with different access times
    companies = [
        {
            'name': 'Auckland Tech Solutions',
            'ird_no': '123-456-789',
            'email': 'admin@aucklandtech.co.nz',
            'phone': '+64 9 123 4567',
            'description': 'Technology consulting and software development',
            'currency_code': 'NZD',
            'days_ago': 0  # Today (most recent)
        },
        {
            'name': 'Wellington Consulting Ltd',
            'ird_no': '987-654-321',
            'email': 'info@wellingtonconsulting.co.nz',
            'phone': '+64 4 987 6543',
            'description': 'Business consulting and strategy',
            'currency_code': 'NZD',
            'days_ago': 1  # Yesterday
        },
        {
            'name': 'Christchurch Manufacturing',
            'ird_no': '555-123-456',
            'email': 'contact@chch-manufacturing.co.nz',
            'phone': '+64 3 555 1234',
            'description': 'Manufacturing and production services',
            'currency_code': 'NZD',
            'days_ago': 7  # A week ago
        },
        {
            'name': 'Hamilton Services Co',
            'ird_no': '111-222-333',
            'email': 'hello@hamiltonservices.co.nz',
            'phone': '+64 7 111 2222',
            'description': 'Professional services and consulting',
            'currency_code': 'NZD',
            'days_ago': 30  # A month ago
        },
        {
            'name': 'Dunedin Retail Group',
            'ird_no': '444-555-666',
            'email': 'sales@dunedinretail.co.nz',
            'phone': '+64 3 444 5555',
            'description': 'Retail and e-commerce solutions',
            'currency_code': 'NZD',
            'days_ago': 3  # 3 days ago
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
            ird_no=company_data['ird_no'],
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
    
    # Set last accessed time based on days_ago
    last_accessed = datetime.now() - timedelta(days=company_data['days_ago'])
    cursor.execute("INSERT INTO metadata (key, value) VALUES ('last_accessed', ?)", (last_accessed.isoformat(),))
    
    conn.commit()
    conn.close()


def test_company_list_page():
    """Test the Company List page"""
    print("\nTesting Company List Page...")
    
    db, test_dir = create_test_companies()
    
    # Create test window
    root = ttk.Window(themename="cosmo")
    root.title("Company List Page Test")
    root.geometry("1200x800")
    
    # Create admin frame
    from view.admin_frame import AdminFrame
    admin_frame = AdminFrame(root, db, "admin", None, None)
    
    # Navigate to Company List page
    admin_frame.show_section("company_list")
    
    # Create instructions window
    instructions_window = tk.Toplevel(root)
    instructions_window.title("Test Instructions")
    instructions_window.geometry("600x500")
    instructions_window.attributes('-topmost', True)
    
    instructions_frame = ttk.Frame(instructions_window, padding=20)
    instructions_frame.pack(fill="both", expand=True)
    
    # Instructions
    instructions_text = """COMPANY LIST PAGE TEST

WHAT TO VERIFY:

1. NAVIGATION:
   ✓ "📋 Company List" appears in left navigation
   ✓ Clicking it shows the Company List page
   ✓ Page title shows "Company List"
   ✓ Subtitle shows "Quick access to all companies"

2. SIMPLE LIST DISPLAY:
   ✓ Shows company names in bold
   ✓ Shows IRD numbers on the right
   ✓ Clean, minimal design (no extra info)
   ✓ Professional card-based layout

3. SORTING BY RECENT ACCESS:
   ✓ Companies sorted by last access time
   ✓ Most recent at top
   ✓ Expected order:
     1. Auckland Tech Solutions (today)
     2. Wellington Consulting Ltd (yesterday)  
     3. Dunedin Retail Group (3 days ago)
     4. Christchurch Manufacturing (7 days ago)
     5. Hamilton Services Co (30 days ago)

4. DOUBLE-CLICK FUNCTIONALITY:
   ✓ Double-click any company
   ✓ Should open company dashboard
   ✓ Company moves to top of list
   ✓ List refreshes automatically

5. RESPONSIVE DESIGN:
   ✓ Clean, professional appearance
   ✓ Proper spacing and typography
   ✓ Hover effects on cards
   ✓ Scrollable when many companies
   ✓ Refresh button works

6. COMPARISON WITH COMPANY MANAGEMENT:
   ✓ Company Management: Full management features
   ✓ Company List: Simple list for quick access
   ✓ Both pages serve different purposes
   ✓ Both have double-click to open dashboard

SUCCESS CRITERIA:
   ✓ New navigation item appears
   ✓ Simple list shows name + IRD only
   ✓ Proper sorting by recent access
   ✓ Double-click opens dashboard
   ✓ Professional, clean design
   ✓ Responsive layout

TEST ACTIONS:
   1. Check left navigation for "Company List"
   2. Click to open Company List page
   3. Verify simple list display
   4. Check sorting order
   5. Double-click a company
   6. Verify it moves to top
   7. Test refresh button
"""
    
    instructions_label = tk.Text(instructions_frame, wrap="word", font=("Segoe UI", 9))
    instructions_label.insert("1.0", instructions_text)
    instructions_label.config(state="disabled")
    instructions_label.pack(fill="both", expand=True)
    
    print("Company List page test window created")
    print("Test Instructions:")
    print("   1. Check left navigation for 'Company List'")
    print("   2. Verify simple list display (name + IRD)")
    print("   3. Test sorting by recent access")
    print("   4. Double-click companies to test functionality")
    print("   5. Verify professional appearance")
    
    # Start the GUI
    root.mainloop()
    
    # Cleanup
    import shutil
    try:
        shutil.rmtree(test_dir)
        print(f"Cleaned up test directory: {test_dir}")
    except Exception:
        print(f"Could not clean up test directory: {test_dir}")


if __name__ == "__main__":
    print("Company List Page Test Suite")
    print("=" * 50)
    
    try:
        test_company_list_page()
        print("\nTest completed successfully!")
    except Exception as e:
        print(f"\nTest failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\nIf the Company List page appeared with simple list, the implementation is working!")
    sys.exit(0)
