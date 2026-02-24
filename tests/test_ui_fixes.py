#!/usr/bin/env python3
"""
Test script to verify UI fixes and category functionality
"""

import os
import sys
import tkinter as tk

import pytest

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_category_management_frame_import():
    """Test the category management frame can be imported"""
    from view.company_category_management_frame import CompanyCategoryManagementFrame
    assert CompanyCategoryManagementFrame is not None


def test_company_wizard_dialog_import():
    """Test the company wizard dialog can be imported"""
    from view.admin_frame import CompanyWizardDialog
    assert CompanyWizardDialog is not None


def test_database_initialization():
    """Test that Database can be initialized"""
    from model.database import Database
    db = Database()
    assert db is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
