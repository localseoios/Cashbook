#!/usr/bin/env python3
"""
Quick test script to debug import functionality
"""

import os
import sys
sys.path.append('.')

from model.transaction import TransactionManager
from model.account import Account

def test_import_functionality():
    """Test the import functionality with a sample transaction"""
    
    # Use a test database
    db_path = "test_company.db"
    
    try:
        # Create account manager and transaction manager
        account_manager = Account(db_path)
        transaction_manager = TransactionManager(db_path)
        
        # Get or create default account
        accounts = account_manager.get_all_accounts()
        if accounts:
            account_id = accounts[0]['id']
            print(f"Using existing account: {accounts[0]['name']} (ID: {account_id})")
        else:
            account_id = account_manager.create_account(
                name="Test Account",
                account_type="checking",
                currency="USD",
                opening_balance=0.0,
                description="Test account for import"
            )
            print(f"Created test account with ID: {account_id}")
        
        # Test adding a transaction with correct parameters
        transaction_id = transaction_manager.add_transaction(
            date="2024-01-15",
            amount=45.67,
            account_id=account_id,
            description="Test Grocery Store Purchase",
            category_id=None,
            type_name="expense"
        )
        
        print(f"Successfully added transaction with ID: {transaction_id}")
        
        # Test adding an income transaction
        transaction_id2 = transaction_manager.add_transaction(
            date="2024-01-16",
            amount=2500.00,
            account_id=account_id,
            description="Test Salary Deposit",
            category_id=None,
            type_name="income"
        )
        
        print(f"Successfully added income transaction with ID: {transaction_id2}")
        
        # Get all transactions to verify
        transactions = transaction_manager.get_transactions()
        print(f"\nTotal transactions in database: {len(transactions)}")
        
        for trans in transactions[-2:]:  # Show last 2 transactions
            print(f"  ID: {trans['id']}, Date: {trans['date']}, Amount: {trans['amount']}, Type: {trans['type']}, Description: {trans['description']}")
        
        return True
        
    except Exception as e:
        print(f"Error testing import functionality: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Testing import functionality...")
    success = test_import_functionality()
    print(f"\nTest {'PASSED' if success else 'FAILED'}")
