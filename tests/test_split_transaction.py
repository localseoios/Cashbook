import os
import unittest
import sqlite3
from datetime import datetime

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.split_transaction import SplitTransaction
from model.transaction import TransactionManager
from model.account import Account
from model.category import Category

class TestSplitTransaction(unittest.TestCase):
    """Test cases for the Split Transaction model"""

    def setUp(self):
        """Set up test environment"""
        self.db_path = os.path.abspath('tests/test_company.db')
        
        # Initialize models
        self.split_transaction = SplitTransaction(self.db_path)
        self.transaction_manager = TransactionManager(self.db_path)
        self.account = Account(self.db_path)
        self.category = Category(self.db_path)
        
        # Create test data
        self._setup_test_data()

    def tearDown(self):
        """Tear down test environment"""
        if os.path.exists(self.db_path):
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Clean up test data
            cursor.execute("DELETE FROM split_transaction_lines")
            cursor.execute("DELETE FROM split_transactions")
            cursor.execute("DELETE FROM transactions WHERE description LIKE 'Test Split%'")
            
            conn.commit()
            conn.close()

    def _setup_test_data(self):
        """Create test data for tests"""
        # Get or create test accounts
        cursor = sqlite3.connect(self.db_path).cursor()
        cursor.execute("SELECT id FROM accounts WHERE name = 'Test Checking'")
        result = cursor.fetchone()
        if result:
            self.account_id = result[0]
        else:
            self.account_id = self.account.create({
                'name': 'Test Checking',
                'type': 'checking',
                'balance': 1000.00,
                'is_active': 1
            })
        
        cursor.execute("SELECT id FROM accounts WHERE name = 'Test Savings'")
        result = cursor.fetchone()
        if result:
            self.second_account_id = result[0]
        else:
            self.second_account_id = self.account.create({
                'name': 'Test Savings',
                'type': 'savings',
                'balance': 500.00,
                'is_active': 1
            })
        
        # Get or create test categories
        cursor.execute("SELECT id FROM categories WHERE name = 'Food'")
        result = cursor.fetchone()
        if result:
            self.expense_category_id = result[0]
        else:
            cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ('Food', 'expense'))
            self.expense_category_id = cursor.lastrowid
        
        cursor.execute("SELECT id FROM categories WHERE name = 'Utilities'")
        result = cursor.fetchone()
        if result:
            self.second_category_id = result[0]
        else:
            cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ('Utilities', 'expense'))
            self.second_category_id = cursor.lastrowid
        
        cursor.execute("SELECT id FROM categories WHERE name = 'Entertainment'")
        result = cursor.fetchone()
        if result:
            self.third_category_id = result[0]
        else:
            cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ('Entertainment', 'expense'))
            self.third_category_id = cursor.lastrowid
        
        cursor.connection.commit()
        cursor.connection.close()
        
        # Create a parent transaction for split transaction tests
        self.parent_transaction_id = self.transaction_manager.add_transaction(
            date="2025-06-01",
            amount=150.00,
            description="Test Split Transaction Parent",
            category_id=self.expense_category_id,
            account_id=self.account_id,
            type_name="expense"
        )

    def test_create_split_transaction(self):
        """Test creating a split transaction"""
        # Create a split transaction
        split_data = {
            'parent_transaction_id': self.parent_transaction_id,
            'date': '2025-06-01',
            'description': 'Test Split Transaction',
            'total_amount': 150.00,
            'account_id': self.account_id,
            'type': 'expense',
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'created_by': 'test_user',
            'notes': 'Test split transaction notes'
        }
        
        split_id = self.split_transaction.create_split_transaction(split_data)
        self.assertIsNotNone(split_id)
        
        # Add split lines
        lines = [
            {
                'split_transaction_id': split_id,
                'category_id': self.expense_category_id,
                'amount': 50.00,
                'percentage': 33.33,
                'description': 'Food portion'
            },
            {
                'split_transaction_id': split_id,
                'category_id': self.second_category_id,
                'amount': 50.00,
                'percentage': 33.33,
                'description': 'Utilities portion'
            },
            {
                'split_transaction_id': split_id,
                'category_id': self.third_category_id,
                'amount': 50.00,
                'percentage': 33.34,
                'description': 'Entertainment portion'
            }
        ]
        
        for line in lines:
            line_id = self.split_transaction.add_split_line(line)
            self.assertIsNotNone(line_id)
        
        # Check the split transaction
        split = self.split_transaction.get_split_transaction(split_id)
        self.assertEqual(split['description'], 'Test Split Transaction')
        self.assertEqual(float(split['total_amount']), 150.00)
        
        # Check the split lines
        lines = self.split_transaction.get_split_lines(split_id)
        self.assertEqual(len(lines), 3)
        self.assertEqual(sum(float(line['amount']) for line in lines), 150.00)

    def test_update_split_transaction(self):
        """Test updating a split transaction"""
        # Create a split transaction
        split_data = {
            'parent_transaction_id': self.parent_transaction_id,
            'date': '2025-06-01',
            'description': 'Test Split Transaction for Update',
            'total_amount': 150.00,
            'account_id': self.account_id,
            'type': 'expense',
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'created_by': 'test_user',
            'notes': 'Test notes'
        }
        
        split_id = self.split_transaction.create_split_transaction(split_data)
        
        # Add split lines
        lines = [
            {
                'split_transaction_id': split_id,
                'category_id': self.expense_category_id,
                'amount': 75.00,
                'percentage': 50,
                'description': 'Food portion'
            },
            {
                'split_transaction_id': split_id,
                'category_id': self.second_category_id,
                'amount': 75.00,
                'percentage': 50,
                'description': 'Utilities portion'
            }
        ]
        
        for line in lines:
            self.split_transaction.add_split_line(line)
        
        # Update split transaction
        update_data = {
            'description': 'Updated Split Transaction',
            'total_amount': 200.00,
            'notes': 'Updated notes'
        }
        
        self.split_transaction.update_split_transaction(split_id, update_data)
        
        # Check if updated
        split = self.split_transaction.get_split_transaction(split_id)
        self.assertEqual(split['description'], 'Updated Split Transaction')
        self.assertEqual(float(split['total_amount']), 200.00)
        self.assertEqual(split['notes'], 'Updated notes')

    def test_delete_split_transaction(self):
        """Test deleting a split transaction"""
        # Create a split transaction
        split_data = {
            'parent_transaction_id': self.parent_transaction_id,
            'date': '2025-06-01',
            'description': 'Test Split Transaction for Deletion',
            'total_amount': 150.00,
            'account_id': self.account_id,
            'type': 'expense',
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'created_by': 'test_user',
            'notes': 'Test notes'
        }
        
        split_id = self.split_transaction.create_split_transaction(split_data)
        
        # Add split lines
        line_data = {
            'split_transaction_id': split_id,
            'category_id': self.expense_category_id,
            'amount': 150.00,
            'percentage': 100,
            'description': 'Full amount'
        }
        
        line_id = self.split_transaction.add_split_line(line_data)
        
        # Delete split transaction
        result = self.split_transaction.delete_split_transaction(split_id)
        self.assertTrue(result)
        
        # Check if deleted
        split = self.split_transaction.get_split_transaction(split_id)
        self.assertIsNone(split)
        
        # Check if lines are deleted (cascade)
        lines = self.split_transaction.get_split_lines(split_id)
        self.assertEqual(len(lines), 0)

    def test_get_all_split_transactions(self):
        """Test retrieving all split transactions"""
        # Create multiple split transactions
        for i in range(3):
            split_data = {
                'parent_transaction_id': self.parent_transaction_id,
                'date': f'2025-06-0{i+1}',
                'description': f'Test Split Transaction {i+1}',
                'total_amount': 100.00 * (i + 1),
                'account_id': self.account_id,
                'type': 'expense',
                'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'created_by': 'test_user',
                'notes': f'Test notes {i+1}'
            }
            
            split_id = self.split_transaction.create_split_transaction(split_data)
            
            # Add a split line
            line_data = {
                'split_transaction_id': split_id,
                'category_id': self.expense_category_id,
                'amount': 100.00 * (i + 1),
                'percentage': 100,
                'description': f'Full amount {i+1}'
            }
            
            self.split_transaction.add_split_line(line_data)
        
        # Get all split transactions
        splits = self.split_transaction.get_all_split_transactions()
        
        # Should have at least 3 split transactions from our test
        self.assertGreaterEqual(len(splits), 3)
        
        # Check details of the transactions we created
        split_descriptions = [split['description'] for split in splits]
        self.assertIn('Test Split Transaction 1', split_descriptions)
        self.assertIn('Test Split Transaction 2', split_descriptions)
        self.assertIn('Test Split Transaction 3', split_descriptions)

    def test_update_split_line(self):
        """Test updating a split line"""
        # Create a split transaction
        split_data = {
            'parent_transaction_id': self.parent_transaction_id,
            'date': '2025-06-01',
            'description': 'Test Split Transaction for Line Update',
            'total_amount': 150.00,
            'account_id': self.account_id,
            'type': 'expense',
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'created_by': 'test_user',
            'notes': 'Test notes'
        }
        
        split_id = self.split_transaction.create_split_transaction(split_data)
        
        # Add split line
        line_data = {
            'split_transaction_id': split_id,
            'category_id': self.expense_category_id,
            'amount': 150.00,
            'percentage': 100,
            'description': 'Full amount'
        }
        
        line_id = self.split_transaction.add_split_line(line_data)
        
        # Update split line
        update_data = {
            'category_id': self.second_category_id,
            'amount': 75.00,
            'percentage': 50,
            'description': 'Updated description'
        }
        
        self.split_transaction.update_split_line(line_id, update_data)
        
        # Check if updated
        lines = self.split_transaction.get_split_lines(split_id)
        self.assertEqual(len(lines), 1)
        line = lines[0]
        self.assertEqual(line['description'], 'Updated description')
        self.assertEqual(float(line['amount']), 75.00)
        self.assertEqual(float(line['percentage']), 50.00)
        self.assertEqual(line['category_id'], self.second_category_id)
    
    def test_delete_split_line(self):
        """Test deleting a split line"""
        # Create a split transaction
        split_data = {
            'parent_transaction_id': self.parent_transaction_id,
            'date': '2025-06-01',
            'description': 'Test Split Transaction for Line Deletion',
            'total_amount': 150.00,
            'account_id': self.account_id,
            'type': 'expense',
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'created_by': 'test_user',
            'notes': 'Test notes'
        }
        
        split_id = self.split_transaction.create_split_transaction(split_data)
        
        # Add multiple split lines
        line_ids = []
        for i in range(3):
            line_data = {
                'split_transaction_id': split_id,
                'category_id': getattr(self, f"{'expense' if i == 0 else ('second' if i == 1 else 'third')}_category_id"),
                'amount': 50.00,
                'percentage': 33.33,
                'description': f'Line {i+1}'
            }
            
            line_id = self.split_transaction.add_split_line(line_data)
            line_ids.append(line_id)
        
        # Check lines before deletion
        lines = self.split_transaction.get_split_lines(split_id)
        self.assertEqual(len(lines), 3)
        
        # Delete one line
        result = self.split_transaction.delete_split_line(line_ids[1])
        self.assertTrue(result)
        
        # Check remaining lines
        lines = self.split_transaction.get_split_lines(split_id)
        self.assertEqual(len(lines), 2)
        line_descriptions = [line['description'] for line in lines]
        self.assertIn('Line 1', line_descriptions)
        self.assertIn('Line 3', line_descriptions)
        self.assertNotIn('Line 2', line_descriptions)

if __name__ == '__main__':
    unittest.main()
