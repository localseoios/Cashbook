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

import pytest

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_responsive_utils():
    """Test that the responsive utils module can be imported"""
    from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack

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

    from utils.responsive_utils import ResponsiveFrame

    for module_name, class_name in frames_to_test:
        module = __import__(module_name, fromlist=[class_name])
        frame_class = getattr(module, class_name)
        assert frame_class is not None, f"Failed to import {module_name}.{class_name}"

def test_responsive_frame_instantiation():
    """Test that ResponsiveFrame can be instantiated"""
    root = tk.Tk()
    root.withdraw()  # Hide the window

    try:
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

    finally:
        root.destroy()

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

    for file_path in files_to_check:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()

        # Try to parse the file - will raise SyntaxError on failure
        ast.parse(source)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
