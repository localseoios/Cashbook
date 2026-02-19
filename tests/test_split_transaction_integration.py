#!/usr/bin/env python3
"""
Integration tests for the enhanced split transaction system
Tests all functionality including UI, data model, and validation
"""

import unittest
import tempfile
import os
import sqlite3
from datetime import datetime, date

# Import the models and views
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.split_transaction import SplitTransaction
from model.category import Category
from model.account import Account
from model.transaction_manager import TransactionManager


class TestSplitTransactionIntegration(unittest.TestCase):
    """Comprehensive integration tests for split transaction system"""
    
    def setUp(self):
        """Set up test database and models"""
        self.test_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.test_db.close()
        self.db_path = self.test_db.name
        
        # Initialize models
        self.split_model = SplitTransaction(self.db_path)
        self.category_model = Category(self.db_path)
        self.account_model = Account(self.db_path)
        self.transaction_manager = TransactionManager(self.db_path)
        
        # Create test data
        self._create_test_data()
    
    def tearDown(self):
        """Clean up test database"""
        try:
            os.unlink(self.db_path)
        except Exception:
            pass
    
    def _create_test_data(self):
        """Create test categories and accounts"""
        # Create test categories
        self.food_cat_id = self.category_model.create_category("Food", "expense")
        self.transport_cat_id = self.category_model.create_category("Transport", "expense")
        self.salary_cat_id = self.category_model.create_category("Salary", "income")
        
        # Create test account
        self.account_id = self.account_model.create_account("Test Account", "checking", 1000.0)
    
    def test_split_transaction_creation(self):
        """Test creating a split transaction"""
        split_lines = [
            {'category_id': self.food_cat_id, 'amount': 50.0, 'description': 'Groceries'},
            {'category_id': self.transport_cat_id, 'amount': 30.0, 'description': 'Gas'}
        ]
        
        split_id = self.split_model.create_split_transaction(
            parent_transaction_id=None,
            date=date.today().strftime('%Y-%m-%d'),
            description="Test Split Transaction",
            total_amount=80.0,
            account_id=self.account_id,
            transaction_type="expense",
            split_lines=split_lines,
            created_by="test_user"
        )
        
        self.assertIsNotNone(split_id)
        self.assertIsInstance(split_id, int)
    
    def test_split_transaction_validation(self):
        """Test split transaction validation"""
        # Test unbalanced split
        split_lines = [
            {'category_id': self.food_cat_id, 'amount': 50.0, 'description': 'Groceries'},
            {'category_id': self.transport_cat_id, 'amount': 20.0, 'description': 'Gas'}  # Total 70, but total_amount is 80
        ]
        
        with self.assertRaises(ValueError):
            self.split_model.create_split_transaction(
                parent_transaction_id=None,
                date=date.today().strftime('%Y-%m-%d'),
                description="Unbalanced Split",
                total_amount=80.0,
                account_id=self.account_id,
                transaction_type="expense",
                split_lines=split_lines
            )
    
    def test_split_transaction_retrieval(self):
        """Test retrieving split transactions"""
        # Create a split transaction first
        split_lines = [
            {'category_id': self.food_cat_id, 'amount': 40.0, 'description': 'Lunch'},
            {'category_id': self.transport_cat_id, 'amount': 10.0, 'description': 'Bus fare'}
        ]
        
        split_id = self.split_model.create_split_transaction(
            parent_transaction_id=None,
            date=date.today().strftime('%Y-%m-%d'),
            description="Retrieval Test",
            total_amount=50.0,
            account_id=self.account_id,
            transaction_type="expense",
            split_lines=split_lines
        )
        
        # Retrieve the split transaction
        retrieved_split = self.split_model.get_split_transaction(split_id)
        
        self.assertIsNotNone(retrieved_split)
        self.assertEqual(retrieved_split['total_amount'], 50.0)
        self.assertEqual(len(retrieved_split['lines']), 2)
    
    def test_split_transaction_update(self):
        """Test updating split transactions"""
        # Create initial split
        split_lines = [
            {'category_id': self.food_cat_id, 'amount': 60.0, 'description': 'Dinner'},
            {'category_id': self.transport_cat_id, 'amount': 40.0, 'description': 'Taxi'}
        ]
        
        split_id = self.split_model.create_split_transaction(
            parent_transaction_id=None,
            date=date.today().strftime('%Y-%m-%d'),
            description="Update Test",
            total_amount=100.0,
            account_id=self.account_id,
            transaction_type="expense",
            split_lines=split_lines
        )
        
        # Update the split
        updated_lines = [
            {'category_id': self.food_cat_id, 'amount': 70.0, 'description': 'Updated Dinner'},
            {'category_id': self.transport_cat_id, 'amount': 30.0, 'description': 'Updated Taxi'}
        ]
        
        success = self.split_model.update_split_transaction(
            split_id,
            date.today().strftime('%Y-%m-%d'),
            "Updated Split Transaction",
            100.0,
            updated_lines
        )
        
        self.assertTrue(success)
        
        # Verify update
        updated_split = self.split_model.get_split_transaction(split_id)
        self.assertEqual(updated_split['description'], "Updated Split Transaction")
        self.assertEqual(updated_split['lines'][0]['description'], 'Updated Dinner')
    
    def test_data_consistency(self):
        """Test data consistency across operations"""
        # Create multiple split transactions
        for i in range(5):
            split_lines = [
                {'category_id': self.food_cat_id, 'amount': 25.0, 'description': f'Food {i}'},
                {'category_id': self.transport_cat_id, 'amount': 15.0, 'description': f'Transport {i}'}
            ]
            
            self.split_model.create_split_transaction(
                parent_transaction_id=None,
                date=date.today().strftime('%Y-%m-%d'),
                description=f"Consistency Test {i}",
                total_amount=40.0,
                account_id=self.account_id,
                transaction_type="expense",
                split_lines=split_lines
            )
        
        # Verify all splits were created
        all_splits = self.split_model.get_all_split_transactions()
        self.assertEqual(len(all_splits), 5)
        
        # Verify data integrity
        for split in all_splits:
            self.assertEqual(split['total_amount'], 40.0)
            self.assertEqual(len(split.get('lines', [])), 2)


def run_integration_tests():
    """Run all integration tests"""
    print("🧪 Running Split Transaction Integration Tests...")
    print("=" * 60)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestSplitTransactionIntegration)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ All integration tests passed!")
    else:
        print("❌ Some tests failed!")
        print(f"Failures: {len(result.failures)}")
        print(f"Errors: {len(result.errors)}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    run_integration_tests()
