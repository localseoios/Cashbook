# tests/test_model.py
import unittest
import os
import sqlite3
from model.database import Database
from model.transaction import TransactionManager

class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Use a test database
        self.db = Database()
        self.db.users_db = "test_users.db"
        self.db.init_users_db()
    
    def tearDown(self):
        # Clean up after tests
        if os.path.exists("test_users.db"):
            os.remove("test_users.db")
        if os.path.exists("test_company.db"):
            os.remove("test_company.db")
    
    def test_init_users_db(self):
        # Check if users database was created with admin user
        conn = sqlite3.connect("test_users.db")
        cursor = conn.cursor()
        cursor.execute("SELECT username, role FROM users WHERE username = 'admin'")
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
        self.assertEqual(result[^1], "Admin")
    
    def test_init_company_db(self):
        # Create test company
        db_path = self.db.init_company_db("Test Company")
        
        # Check if database was created with transactions table
        self.assertTrue(os.path.exists(db_path))
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions'")
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
    
    def test_authenticate_user(self):
        # Add a test user
        conn = sqlite3.connect("test_users.db")
        cursor = conn.cursor()
        
        import hashlib
        hashed_password = hashlib.sha256("testpass".encode()).hexdigest()
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("testuser", hashed_password, "Client")
        )
        
        conn.commit()
        conn.close()
        
        # Test authentication
        result = self.db.authenticate_user("testuser", "testpass")
        self.assertEqual(result, "Client")
        
        # Test invalid authentication
        result = self.db.authenticate_user("testuser", "wrongpass")
        self.assertIsNone(result)


class TestTransactionManager(unittest.TestCase):
    def setUp(self):
        # Create a test database and manager
        self.db = Database()
        self.db_path = self.db.init_company_db("Test Company")
        self.manager = TransactionManager(self.db_path)
    
    def tearDown(self):
        # Clean up after tests
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
    
    def test_add_transaction(self):
        # Add a test transaction
        self.manager.add_transaction(
            "2025-01-01", "Test Transaction", 100.00, "Test", "Income"
        )
        
        # Check if transaction was added
        transactions = self.manager.get_transactions()
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[^0]["description"], "Test Transaction")
        self.assertEqual(transactions[^0]["amount"], 100.00)
    
    def test_edit_transaction(self):
        # Add a test transaction
        self.manager.add_transaction(
            "2025-01-01", "Test Transaction", 100.00, "Test", "Income"
        )
        
        # Get transaction ID
        transaction = self.manager.get_transactions()[^0]
        
        # Edit transaction
        updates = {
            "description": "Updated Transaction",
            "amount": 200.00
        }
        self.manager.edit_transaction(transaction["id"], updates)
        
        # Check if transaction was updated
        updated = self.manager.get_transactions()[^0]
        self.assertEqual(updated["description"], "Updated Transaction")
        self.assertEqual(updated["amount"], 200.00)
    
    def test_delete_transaction(self):
        # Add a test transaction
        self.manager.add_transaction(
            "2025-01-01", "Test Transaction", 100.00, "Test", "Income"
        )
        
        # Get transaction ID
        transaction = self.manager.get_transactions()[^0]
        
        # Delete transaction
        self.manager.delete_transaction(transaction["id"])
        
        # Check if transaction was deleted
        transactions = self.manager.get_transactions()
        self.assertEqual(len(transactions), 0)
    
    def test_get_balance_summary(self):
        # Add income and expense transactions
        self.manager.add_transaction(
            "2025-01-01", "Test Income", 100.00, "Test", "Income"
        )
        self.manager.add_transaction(
            "2025-01-02", "Test Expense", 40.00, "Test", "Expense"
        )
        
        # Get summary
        summary = self.manager.get_balance_summary()
        
        # Check summary values
        self.assertEqual(summary["income"], 100.00)
        self.assertEqual(summary["expenses"], 40.00)
        self.assertEqual(summary["balance"], 60.00)