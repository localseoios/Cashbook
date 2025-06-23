#!/usr/bin/env python3
"""
Script to organize the codebase by moving demo files, test files, and other development files
to appropriate directories
"""
import os
import shutil
import sys

def create_directories():
    """Create necessary directories for organization"""
    directories = [
        "demos",
        "development",
        "development/scripts",
        "development/temp_files"
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"Created directory: {directory}")

def move_demo_files():
    """Move demo files to demos directory"""
    demo_files = [
        "demo_bank_import.py",
        "demo_bank_reconciliation.py", 
        "demo_multi_currency.py",
        "demo_split_transactions.py"
    ]
    
    print("\nMoving demo files...")
    for file in demo_files:
        if os.path.exists(file):
            shutil.move(file, f"demos/{file}")
            print(f"Moved: {file} -> demos/{file}")

def move_development_files():
    """Move development and utility files"""
    dev_files = [
        "create_exe_distribution.py",
        "create_manual_dist.py", 
        "fix_databases.py",
        "migrate_all_companies.py",
        "migrate_databases.py",
        "verify_universal_features.py",
        "test_all_fixes.py",
        "test_settings_exclusion.py"
    ]
    
    print("\nMoving development files...")
    for file in dev_files:
        if os.path.exists(file):
            shutil.move(file, f"development/scripts/{file}")
            print(f"Moved: {file} -> development/scripts/{file}")

def move_temp_database_files():
    """Move temporary database files"""
    temp_db_files = [
        "test.db",
        "test_2.db", 
        "test_company.db",
        "test_reconciliation.db",
        "test_users.db",
        "local_seo.db",
        "bank.db"
    ]
    
    print("\nMoving temporary database files...")
    for file in temp_db_files:
        if os.path.exists(file):
            shutil.move(file, f"development/temp_files/{file}")
            print(f"Moved: {file} -> development/temp_files/{file}")

def create_readme_files():
    """Create README files for the new directories"""
    
    # Demos README
    demos_readme = """# Demo Scripts

This directory contains demonstration scripts that showcase various features of the Cashbook application.

## Available Demos

- `demo_bank_import.py` - Demonstrates bank statement import functionality with templates
- `demo_bank_reconciliation.py` - Shows electronic bank reconciliation features  
- `demo_multi_currency.py` - Multi-currency support demonstration
- `demo_split_transactions.py` - Split transaction functionality demo

## Running Demos

To run any demo, execute from the project root directory:

```bash
python demos/demo_bank_import.py
```

Note: Demos may create temporary files and databases for demonstration purposes.
"""
    
    with open("demos/README.md", "w") as f:
        f.write(demos_readme)
    print("Created: demos/README.md")
    
    # Development README
    dev_readme = """# Development Files

This directory contains development utilities, scripts, and temporary files.

## Scripts Directory

Contains utility scripts for development and maintenance:

- `create_exe_distribution.py` - Creates standalone EXE distribution package
- `create_manual_dist.py` - Creates manual Python distribution
- `fix_databases.py` - Database repair and initialization script
- `migrate_all_companies.py` - Company database migration utility
- `migrate_databases.py` - General database migration script
- `verify_universal_features.py` - Feature verification script
- `test_all_fixes.py` - Comprehensive testing script
- `test_settings_exclusion.py` - Settings testing utility

## Temp Files Directory

Contains temporary database files created during development and testing.
These files are safe to delete if not actively being used.

## Usage

Run scripts from the project root directory:

```bash
python development/scripts/script_name.py
```
"""
    
    with open("development/README.md", "w") as f:
        f.write(dev_readme)
    print("Created: development/README.md")

def update_gitignore():
    """Update .gitignore to include development temp files"""
    gitignore_additions = """
# Development temporary files
development/temp_files/*.db
development/temp_files/*.log

# Build artifacts
exe_dist/
dist/
setup_files/build/
setup_files/dist/

# Python cache
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
"""
    
    gitignore_path = ".gitignore"
    
    # Read existing .gitignore if it exists
    existing_content = ""
    if os.path.exists(gitignore_path):
        with open(gitignore_path, "r") as f:
            existing_content = f.read()
    
    # Check if our additions are already there
    if "development/temp_files" not in existing_content:
        with open(gitignore_path, "a") as f:
            f.write(gitignore_additions)
        print("Updated: .gitignore")
    else:
        print("Skipped: .gitignore already contains development entries")

def main():
    """Main organization function"""
    print("Organizing Cashbook Codebase")
    print("=" * 40)
    
    # Check if we're in the right directory
    if not os.path.exists('main.py'):
        print("❌ Error: Please run this script from the Cashbook application directory")
        print("   (The directory containing main.py)")
        return
    
    try:
        # Create directories
        create_directories()
        
        # Move files
        move_demo_files()
        move_development_files()
        move_temp_database_files()
        
        # Create documentation
        create_readme_files()
        
        # Update gitignore
        update_gitignore()
        
        print("\n" + "=" * 40)
        print("✅ Codebase organization completed successfully!")
        print("\nNew structure:")
        print("├── demos/                    # Demo scripts")
        print("├── development/              # Development files")
        print("│   ├── scripts/             # Utility scripts")
        print("│   └── temp_files/          # Temporary databases")
        print("├── tests/                   # Unit tests (existing)")
        print("├── model/                   # Application models")
        print("├── view/                    # UI components")
        print("├── controller/              # Controllers")
        print("├── utils/                   # Utilities")
        print("└── resources/               # Resources")
        
        print("\n📝 Key changes:")
        print("- Demo scripts moved to demos/ directory")
        print("- Development utilities moved to development/scripts/")
        print("- Temporary databases moved to development/temp_files/")
        print("- Added README files for documentation")
        print("- Updated .gitignore for better version control")
        
    except Exception as e:
        print(f"\n❌ Error during organization: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
    print("\nPress Enter to continue...")
    input()
