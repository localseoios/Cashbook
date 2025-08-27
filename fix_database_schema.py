#!/usr/bin/env python3
"""
Fix Database Schema Script
Migrates existing databases from trd_no to ird_no for New Zealand compliance.
"""

import os
import sys
import sqlite3
from datetime import datetime

def fix_admin_database():
    """Fix the admin database schema"""
    db_path = 'users.db'
    
    if not os.path.exists(db_path):
        print(f"❌ Admin database not found: {db_path}")
        return False
    
    try:
        print(f"🔧 Fixing admin database: {db_path}")
        conn = sqlite3.connect(db_path, timeout=30)
        cursor = conn.cursor()
        
        # Check if companies table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='companies'")
        if not cursor.fetchone():
            print("❌ Companies table not found in admin database")
            conn.close()
            return False
        
        # Check current schema
        cursor.execute("PRAGMA table_info(companies)")
        columns = [row[1] for row in cursor.fetchall()]
        
        print(f"📋 Current columns: {', '.join(columns)}")
        
        if 'trd_no' in columns and 'ird_no' not in columns:
            print("🔄 Migrating trd_no → ird_no")
            
            # Add ird_no column
            cursor.execute("ALTER TABLE companies ADD COLUMN ird_no TEXT")
            
            # Copy data from trd_no to ird_no
            cursor.execute("UPDATE companies SET ird_no = trd_no")
            
            conn.commit()
            print("✅ Migration completed successfully")
            
        elif 'ird_no' in columns:
            print("✅ Database already has ird_no column")
            
        else:
            print("⚠️ Neither trd_no nor ird_no found, adding ird_no column")
            cursor.execute("ALTER TABLE companies ADD COLUMN ird_no TEXT")
            conn.commit()
            print("✅ Added ird_no column")
        
        # Verify the fix
        cursor.execute("PRAGMA table_info(companies)")
        columns = [row[1] for row in cursor.fetchall()]
        print(f"📋 Updated columns: {', '.join(columns)}")
        
        # Show sample data
        cursor.execute("SELECT name, ird_no FROM companies LIMIT 3")
        companies = cursor.fetchall()
        if companies:
            print("📊 Sample company data:")
            for name, ird_no in companies:
                print(f"   - {name}: IRD No = {ird_no or 'Not set'}")
        else:
            print("📊 No companies found in database")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error fixing admin database: {e}")
        return False

def test_company_loading():
    """Test if companies can be loaded after the fix"""
    try:
        print("\n🧪 Testing company loading...")
        
        # Add current directory to path
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        
        from model.database import Database
        
        db = Database()
        companies = db.get_all_companies()
        
        print(f"✅ Successfully loaded {len(companies)} companies")
        
        if companies:
            print("📋 Companies found:")
            for company in companies[:5]:  # Show first 5
                print(f"   - {company['name']}: IRD No = {company.get('ird_no', 'Not set')}")
            
            if len(companies) > 5:
                print(f"   ... and {len(companies) - 5} more companies")
        else:
            print("📊 No companies found")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing company loading: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_test_company():
    """Create a test company to verify everything works"""
    try:
        print("\n🧪 Creating test company...")
        
        from model.database import Database
        from model.company_registry import CompanyRegistry
        
        db = Database()
        company_registry = CompanyRegistry(db.users_db)
        
        # Create a test company
        test_name = f"Test Company {datetime.now().strftime('%H%M%S')}"
        test_db = f"test_company_{datetime.now().strftime('%H%M%S')}.db"
        
        company_id = company_registry.register_company(
            name=test_name,
            db_filename=test_db,
            ird_no="123-456-789",
            email="test@example.co.nz",
            phone="+64 9 123 4567",
            description="Test company for verification",
            currency_code="NZD"
        )
        
        print(f"✅ Created test company: {test_name} (ID: {company_id})")
        
        # Verify it can be loaded
        companies = db.get_all_companies()
        test_company = next((c for c in companies if c['name'] == test_name), None)
        
        if test_company:
            print(f"✅ Test company verified: IRD No = {test_company.get('ird_no')}")
            
            # Clean up test files
            try:
                if os.path.exists(test_db):
                    os.remove(test_db)
                    print(f"🧹 Cleaned up test database: {test_db}")
            except:
                pass
            
            return True
        else:
            print("❌ Test company not found after creation")
            return False
        
    except Exception as e:
        print(f"❌ Error creating test company: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function to fix database schema"""
    print("🔧 Database Schema Fix Tool")
    print("=" * 50)
    print("This tool will migrate your database from TRD No to IRD No")
    print("for New Zealand business compliance.\n")
    
    # Step 1: Fix admin database
    print("Step 1: Fixing admin database schema...")
    if not fix_admin_database():
        print("❌ Failed to fix admin database")
        return False
    
    # Step 2: Test company loading
    print("\nStep 2: Testing company loading...")
    if not test_company_loading():
        print("❌ Failed to load companies")
        return False
    
    # Step 3: Create test company
    print("\nStep 3: Creating test company...")
    if not create_test_company():
        print("❌ Failed to create test company")
        return False
    
    print("\n🎉 Database schema fix completed successfully!")
    print("=" * 50)
    print("✅ Your database now uses IRD No instead of TRD No")
    print("✅ Companies should now load correctly in the application")
    print("✅ New companies will use NZD as default currency")
    print("\n📋 You can now run the application normally.")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
