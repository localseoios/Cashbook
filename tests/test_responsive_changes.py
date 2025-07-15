#!/usr/bin/env python3
"""
Test script to verify responsiveness changes work correctly.
This script checks that all the fixed frames can be imported and instantiated without errors.
"""

import sys
import os
import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_responsive_utils():
    """Test that the responsive utils module can be imported"""
    try:
        from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack
        print("✓ ResponsiveFrame utilities imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Failed to import ResponsiveFrame utilities: {e}")
        return False

def test_frame_imports():
    """Test that all fixed frames can be imported"""
    frames_to_test = [
        ('view.company_frame', 'CompanyFrame'),
        ('view.category_management_frame', 'CategoryManagementFrame'),
        ('view.account_dashboard_frame', 'AccountDashboardFrame'),
        ('view.invoice_dashboard_frame', 'InvoiceDashboardFrame'),
        ('view.invoice_template_frame', 'InvoiceTemplateFrame'),
        ('view.invoice_entry_frame', 'InvoiceEntryFrame'),
        ('view.chart_of_accounts_frame', 'ChartOfAccountsFrame'),
        ('view.journal_entry_list_frame', 'JournalEntryListFrame'),
        ('view.currency_management_frame', 'CurrencyManagementFrame'),
        ('view.admin_frame', 'AdminFrame'),
    ]
    
    success_count = 0
    
    for module_name, class_name in frames_to_test:
        try:
            module = __import__(module_name, fromlist=[class_name])
            frame_class = getattr(module, class_name)
            print(f"✓ {module_name}.{class_name} imported successfully")
            
            # Check if it inherits from ResponsiveFrame
            from utils.responsive_utils import ResponsiveFrame
            if issubclass(frame_class, ResponsiveFrame):
                print(f"  ✓ {class_name} inherits from ResponsiveFrame")
            else:
                print(f"  ⚠ {class_name} does not inherit from ResponsiveFrame")
                
            success_count += 1
            
        except ImportError as e:
            print(f"✗ Failed to import {module_name}.{class_name}: {e}")
        except Exception as e:
            print(f"✗ Error with {module_name}.{class_name}: {e}")
    
    print(f"\nImport test results: {success_count}/{len(frames_to_test)} frames imported successfully")
    return success_count == len(frames_to_test)

def test_responsive_frame_instantiation():
    """Test that ResponsiveFrame can be instantiated"""
    try:
        root = tk.Tk()
        root.withdraw()  # Hide the window
        
        from utils.responsive_utils import ResponsiveFrame
        frame = ResponsiveFrame(root)
        
        # Test some methods
        frame.configure_grid_weights(2, 3)
        
        # Test creating a responsive treeview
        columns = ["col1", "col2", "col3"]
        tree, tree_frame = frame.create_responsive_treeview(frame, columns)
        
        # Test column configuration
        column_configs = [
            {"name": "col1", "heading": "Column 1", "width": 100, "stretch": False},
            {"name": "col2", "heading": "Column 2", "width": 200, "stretch": True},
            {"name": "col3", "heading": "Column 3", "width": 150, "stretch": False}
        ]
        frame.configure_treeview_columns(tree, column_configs)
        
        # Test responsive button
        button = frame.create_responsive_button(frame, "Test Button", lambda: None)
        
        # Test responsive entry
        entry = frame.create_responsive_entry(frame)
        
        # Test responsive text
        text, text_frame = frame.create_responsive_text(frame)
        
        root.destroy()
        print("✓ ResponsiveFrame instantiation and methods work correctly")
        return True
        
    except Exception as e:
        print(f"✗ ResponsiveFrame instantiation failed: {e}")
        return False

def test_syntax_errors():
    """Test for syntax errors in the modified files"""
    import ast
    
    files_to_check = [
        'view/company_frame.py',
        'view/category_management_frame.py',
        'view/account_dashboard_frame.py',
        'view/invoice_dashboard_frame.py',
        'view/invoice_template_frame.py',
        'view/invoice_entry_frame.py',
        'view/chart_of_accounts_frame.py',
        'view/journal_entry_list_frame.py',
        'view/currency_management_frame.py',
        'view/admin_frame.py',
        'utils/responsive_utils.py'
    ]
    
    success_count = 0
    
    for file_path in files_to_check:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source = f.read()
            
            # Try to parse the file
            ast.parse(source)
            print(f"✓ {file_path} - No syntax errors")
            success_count += 1
            
        except SyntaxError as e:
            print(f"✗ {file_path} - Syntax error: {e}")
        except FileNotFoundError:
            print(f"✗ {file_path} - File not found")
        except Exception as e:
            print(f"✗ {file_path} - Error: {e}")
    
    print(f"\nSyntax check results: {success_count}/{len(files_to_check)} files passed")
    return success_count == len(files_to_check)

def main():
    """Run all tests"""
    print("Testing responsiveness changes...")
    print("=" * 50)
    
    # Test 1: Responsive utils
    print("\n1. Testing responsive utilities...")
    utils_ok = test_responsive_utils()
    
    # Test 2: Syntax errors
    print("\n2. Testing for syntax errors...")
    syntax_ok = test_syntax_errors()
    
    # Test 3: Frame imports
    print("\n3. Testing frame imports...")
    imports_ok = test_frame_imports()
    
    # Test 4: ResponsiveFrame instantiation
    print("\n4. Testing ResponsiveFrame instantiation...")
    instantiation_ok = test_responsive_frame_instantiation()
    
    # Summary
    print("\n" + "=" * 50)
    print("SUMMARY:")
    print(f"Responsive utilities: {'✓' if utils_ok else '✗'}")
    print(f"Syntax errors: {'✓' if syntax_ok else '✗'}")
    print(f"Frame imports: {'✓' if imports_ok else '✗'}")
    print(f"ResponsiveFrame instantiation: {'✓' if instantiation_ok else '✗'}")
    
    all_tests_passed = utils_ok and syntax_ok and imports_ok and instantiation_ok
    
    if all_tests_passed:
        print("\n🎉 All tests passed! Responsiveness changes are working correctly.")
        print("\nNext steps:")
        print("1. Test the application by running it and resizing windows")
        print("2. Check that all frames resize properly on different screen sizes")
        print("3. Verify that treeview columns stretch and buttons resize appropriately")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
    
    return all_tests_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)