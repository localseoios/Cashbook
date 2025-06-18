import os
import unittest
import sqlite3
from datetime import datetime

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.transaction import TransactionManager
from model.account import Account

class TestTransactionManagerReconciliation(unittest.TestCase):
    """Test cases for the reconciliation features of TransactionManager"""

    def setUp(self):
        """Set up test environment"""
        self.db_path = ":memory:"  # Use in-memory database for tests
        
        # Initialize connection and create tables
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
        # Create accounts table
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            opening_balance REAL NOT NULL DEFAULT 0,
            current_balance REAL NOT NULL DEFAULT 0,
            description TEXT,
            created_date TEXT NOT NULL,
            classification TEXT,
            account_number TEXT,
            parent_id INTEGER,
            is_active BOOLEAN DEFAULT 1
        )
        ''')
        
        # Create transactions table
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL,
            category_id INTEGER,
            account_id INTEGER NOT NULL,
            reconciled INTEGER DEFAULT 0,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (account_id) REFERENCES accounts (id),
            FOREIGN KEY (category_id) REFERENCES categories (id)
        )
        ''')
        
        # Create categories table
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL
        )
        ''')
        
        # Insert test account
        self.cursor.execute(
            "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) VALUES (?, ?, ?, ?, ?, ?)",
            ("Test Checking", "checking", "USD", 1000.0, 1000.0, datetime.now().strftime("%Y-%m-%d"))
        )
        self.account_id = self.cursor.lastrowid
        
        # Insert test category
        self.cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ("Test Category", "expense"))
        self.category_id = self.cursor.lastrowid
        
        self.conn.commit()
        
        # Initialize models
        self.transaction_manager = TransactionManager(self.db_path)
        
    def tearDown(self):
        """Tear down test environment"""
        self.conn.close()

    def test_transaction_methods(self):
        """Test transaction management methods"""
        # Add a transaction
        transaction_id = self.transaction_manager.add_transaction(
            date=datetime.now().strftime("%Y-%m-%d"),
            amount=100.0,
            account_id=self.account_id,
            description="Test Transaction",
            category_id=self.category_id,
            type_name="expense"
        )
        
        self.assertIsNotNone(transaction_id)
        
        # Mark as reconciled
        result = self.transaction_manager.mark_as_reconciled(transaction_id)
        self.assertTrue(result)
        
        # Verify the transaction is marked as reconciled
        self.cursor.execute("SELECT reconciled FROM transactions WHERE id = ?", (transaction_id,))
        reconciled = self.cursor.fetchone()[0]
        self.assertEqual(reconciled, 1)
        
        # Get unreconciled transactions (should not include our transaction)
        transactions = self.transaction_manager.get_unreconciled_transactions(self.account_id)
        transaction_ids = [t['id'] for t in transactions]
        self.assertNotIn(transaction_id, transaction_ids)

    def test_mark_as_reconciled(self):
        """Test marking a transaction as reconciled"""
        # Add a transaction
        transaction_id = self.transaction_manager.add_transaction(
            date=datetime.now().strftime("%Y-%m-%d"),
            amount=50.0,
            account_id=self.account_id,
            description="Test Reconciliation",
            category_id=self.category_id,
            type_name="expense"
        )
        
        # Mark as reconciled
        result = self.transaction_manager.mark_as_reconciled(transaction_id)
        self.assertTrue(result)
        
        # Verify the transaction is marked as reconciled
        self.cursor.execute("SELECT reconciled FROM transactions WHERE id = ?", (transaction_id,))
        reconciled = self.cursor.fetchone()[0]
        self.assertEqual(reconciled, 1)

    def test_mark_as_unreconciled(self):
        """Test marking a transaction as unreconciled"""
        # Add a transaction and mark as reconciled
        transaction_id = self.transaction_manager.add_transaction(
            date=datetime.now().strftime("%Y-%m-%d"),
            amount=75.0,
            account_id=self.account_id,
            description="Test Unreconciliation",
            category_id=self.category_id,
            type_name="expense"
        )
        
        self.transaction_manager.mark_as_reconciled(transaction_id)
        
        # Mark as unreconciled
        result = self.transaction_manager.mark_as_unreconciled(transaction_id)
        self.assertTrue(result)
        
        # Verify the transaction is marked as unreconciled
        self.cursor.execute("SELECT reconciled FROM transactions WHERE id = ?", (transaction_id,))
        reconciled = self.cursor.fetchone()[0]
        self.assertEqual(reconciled, 0)

    def test_transaction_rollback(self):
        """Test transaction rollback"""
        # Original balance
        original_balance = 1000.0
        
        # Add a transaction that will be rolled back
        try:
            # Begin an explicit transaction
            self.conn.execute("BEGIN TRANSACTION")
            
            # Add a transaction (successfully)
            transaction_id = self.transaction_manager.add_transaction(
                date=datetime.now().strftime("%Y-%m-%d"),
                amount=200.0,
                account_id=self.account_id,
                description="Transaction to Rollback",
                category_id=self.category_id,
                type_name="expense"
            )
            
            # Update account balance (normally done by add_transaction, but simulating here)
            self.cursor.execute(
                "UPDATE accounts SET current_balance = current_balance - ? WHERE id = ?",
                (200.0, self.account_id)
            )
            
            # Force an error to trigger rollback
            self.cursor.execute("INSERT INTO non_existent_table VALUES (1)")
            
            # Commit (should not happen due to error above)
            self.conn.commit()
            
        except sqlite3.Error:
            # Rollback on error
            self.conn.rollback()
        
        # Check account balance - should be the original value due to rollback
        self.cursor.execute("SELECT current_balance FROM accounts WHERE id = ?", (self.account_id,))
        current_balance = self.cursor.fetchone()[0]
        self.assertEqual(current_balance, original_balance)
        
        # Check if transaction exists - should not exist due to rollback
        self.cursor.execute("SELECT COUNT(*) FROM transactions WHERE description = ?", ("Transaction to Rollback",))
        count = self.cursor.fetchone()[0]
        self.assertEqual(count, 0)


if __name__ == '__main__':
    unittest.main()
