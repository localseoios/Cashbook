#!/usr/bin/env python3
"""
Create a complete distribution package with the standalone EXE
"""
import os
import shutil
import sys
from datetime import datetime

def create_exe_distribution():
    """Create a complete distribution package with the standalone EXE"""
    print("Creating EXE distribution package...")
    
    # Source and destination paths
    exe_source = os.path.join("setup_files", "dist", "Cashbook.exe")
    dist_dir = "exe_dist"
    
    # Check if EXE exists
    if not os.path.exists(exe_source):
        print(f"Error: EXE file not found at {exe_source}")
        return False
    
    # Create distribution directory
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
    os.makedirs(dist_dir)
    
    # Copy the EXE file
    exe_dest = os.path.join(dist_dir, "Cashbook.exe")
    shutil.copy2(exe_source, exe_dest)
    print(f"Copied EXE: {os.path.getsize(exe_dest) / (1024*1024):.1f} MB")
    
    # Create subdirectories for additional files
    subdirs = [
        "resources",
        "resources/icons", 
        "reports",
        "reports/cache",
        "sample_data"
    ]
    
    for subdir in subdirs:
        os.makedirs(os.path.join(dist_dir, subdir), exist_ok=True)
        print(f"Created directory: {subdir}")
    
    # Copy resources (these might be needed for some features)
    if os.path.exists("resources"):
        for item in os.listdir("resources"):
            src_path = os.path.join("resources", item)
            dst_path = os.path.join(dist_dir, "resources", item)
            
            if os.path.isfile(src_path):
                shutil.copy2(src_path, dst_path)
                print(f"Copied resource: {item}")
            elif os.path.isdir(src_path):
                if os.path.exists(dst_path):
                    shutil.rmtree(dst_path)
                shutil.copytree(src_path, dst_path)
                print(f"Copied resource directory: {item}")
    
    # Copy essential database files. Never ship users.db - it contains
    # real password hashes from whatever machine builds this
    # distribution. The app creates it automatically on first run.
    db_files = ["settings.db"]
    for db_file in db_files:
        if os.path.exists(db_file):
            shutil.copy2(db_file, os.path.join(dist_dir, db_file))
            print(f"Copied database: {db_file}")
    
    # Create sample data files
    sample_csv_content = '''Date,Description,Amount,Balance
2024-01-01,Opening Balance,1000.00,1000.00
2024-01-02,Grocery Store,-45.50,954.50
2024-01-03,Salary Deposit,2500.00,3454.50
2024-01-04,Electricity Bill,-120.00,3334.50
2024-01-05,ATM Withdrawal,-100.00,3234.50'''
    
    with open(os.path.join(dist_dir, "sample_data", "sample_bank_statement.csv"), "w") as f:
        f.write(sample_csv_content)
    print("Created sample bank statement CSV")
    
    # Create a comprehensive README
    readme_content = f"""Cashbook Software - Standalone Distribution
==========================================

🎉 COMPLETE STANDALONE APPLICATION - NO PYTHON REQUIRED! 🎉

This package contains a fully self-contained Cashbook application that runs
on any Windows computer without requiring Python or any other software.

WHAT'S INCLUDED:
===============
✅ Cashbook.exe - Complete standalone application ({os.path.getsize(exe_dest) / (1024*1024):.1f} MB)
✅ All Python runtime and dependencies bundled
✅ Complete accounting and financial management system
✅ Bank statement import with pre-configured templates
✅ Multi-currency support
✅ Financial reporting and visualization
✅ Invoice and bill management
✅ Budget tracking and analysis

QUICK START:
===========
1. Double-click "Cashbook.exe" to start the application
2. Login with: Username: admin, Password: admin
3. Start using all features immediately!

FEATURES INCLUDED:
=================
📊 Complete Accounting System
   - Chart of accounts management
   - Transaction recording and tracking
   - Multi-currency support
   - Financial reports and statements

🏦 Bank Statement Import
   - Pre-configured templates for major banks:
     * ANZ, ASB, Westpac, BNZ (New Zealand)
     * Generic CSV and QIF formats
   - Automatic transaction matching
   - Duplicate detection
   - Custom format configuration

📈 Financial Reporting
   - Profit & Loss statements
   - Balance sheets
   - Cash flow reports
   - Budget vs actual analysis
   - Visual charts and graphs

💼 Business Management
   - Invoice creation and management
   - Bill tracking and payment
   - Client and vendor management
   - Recurring transaction rules

🔧 Advanced Features
   - Split transactions
   - Bank reconciliation
   - Audit trails
   - Data export (PDF, CSV, Excel)
   - Email integration
   - Multi-company support

SYSTEM REQUIREMENTS:
===================
- Windows 7, 8, 10, or 11 (64-bit)
- 4 GB RAM minimum (8 GB recommended)
- 500 MB free disk space
- No additional software required!

GETTING STARTED:
===============
1. Run Cashbook.exe
2. Login with admin/admin
3. Create your first company
4. Set up your chart of accounts
5. Import bank statements or enter transactions manually
6. Generate reports and manage your finances!

SAMPLE DATA:
===========
- sample_data/sample_bank_statement.csv - Example bank statement for testing import

SUPPORT:
========
- All database tables are automatically created
- Bank format templates are pre-installed
- Default admin account: admin/admin
- Application data is stored in the same folder as the EXE

DISTRIBUTION:
============
This entire folder can be:
- Copied to any Windows computer
- Shared via USB drive, email, or network
- Installed on multiple computers
- Run from a network drive

No installation required - just run the EXE!

Build Information:
- Build Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Platform: Windows 64-bit
- Python Version: {sys.version.split()[0]}
- PyInstaller: Single-file executable
- Size: {os.path.getsize(exe_dest) / (1024*1024):.1f} MB

🚀 Ready to use immediately - no setup required!
"""
    
    with open(os.path.join(dist_dir, "README.txt"), "w", encoding='utf-8') as f:
        f.write(readme_content)
    print("Created comprehensive README")
    
    # Create a quick start guide
    quick_start = """QUICK START GUIDE
================

1. LAUNCH APPLICATION
   - Double-click "Cashbook.exe"
   - Wait for the application to load (first run may take 10-15 seconds)

2. LOGIN
   - Username: admin
   - Password: admin

3. CREATE YOUR FIRST COMPANY
   - Click "Create New Company"
   - Enter your company name
   - Set up basic information

4. IMPORT BANK STATEMENTS
   - Go to "Import" section
   - Select your bank from the template list
   - Choose your CSV file
   - Review and import transactions

5. GENERATE REPORTS
   - Go to "Reports" section
   - Select the report type you need
   - View, print, or export your reports

6. MANAGE INVOICES & BILLS
   - Use "Invoices" for customer billing
   - Use "Bills" for vendor payments
   - Track payments and due dates

That's it! You're ready to manage your finances professionally.

For detailed help, explore the application menus and features.
"""
    
    with open(os.path.join(dist_dir, "QUICK_START.txt"), "w", encoding='utf-8') as f:
        f.write(quick_start)
    print("Created quick start guide")
    
    # Create a simple launcher batch file (optional)
    launcher_content = '''@echo off
echo Starting Cashbook Application...
echo.
echo Please wait while the application loads...
echo (First run may take 10-15 seconds)
echo.
start "" "Cashbook.exe"
'''
    
    with open(os.path.join(dist_dir, "Launch_Cashbook.bat"), "w") as f:
        f.write(launcher_content)
    print("Created launcher batch file")
    
    # Display summary
    print(f"\n{'='*60}")
    print("EXE DISTRIBUTION PACKAGE CREATED SUCCESSFULLY!")
    print(f"{'='*60}")
    print(f"Location: {os.path.abspath(dist_dir)}")
    print(f"EXE Size: {os.path.getsize(exe_dest) / (1024*1024):.1f} MB")
    print(f"Total Files: {sum(len(files) for _, _, files in os.walk(dist_dir))}")
    
    print(f"\nFiles included:")
    for root, dirs, files in os.walk(dist_dir):
        level = root.replace(dist_dir, '').count(os.sep)
        indent = ' ' * 2 * level
        print(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 2 * (level + 1)
        for file in files:
            file_path = os.path.join(root, file)
            size = os.path.getsize(file_path)
            if size > 1024*1024:
                size_str = f"{size / (1024*1024):.1f} MB"
            elif size > 1024:
                size_str = f"{size / 1024:.1f} KB"
            else:
                size_str = f"{size} B"
            print(f"{subindent}{file} ({size_str})")
    
    print(f"\n🎉 READY FOR DISTRIBUTION!")
    print(f"📁 Copy the entire '{dist_dir}' folder to any Windows computer")
    print(f"🚀 Run 'Cashbook.exe' - no installation required!")
    print(f"👤 Login: admin / admin")
    
    return True

if __name__ == "__main__":
    if create_exe_distribution():
        print("\n✅ Distribution package created successfully!")
    else:
        print("\n❌ Failed to create distribution package!")
    
    print("\nPress Enter to continue...")
    input()
