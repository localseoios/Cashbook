import os
import unittest
import sqlite3

from model.account import Account
from model.database import Database


class TestAccount(unittest.TestCase):
    """Test cases for the Account model"""
    
    def setUp(self):
        """Set up test database and account model"""
        # Create a test database
        self.db = Database()
        self.db_path = self.db.init_company_db("Test Company")
        
        # Create account model
        self.account_model = Account(self.db_path)
    
    def tearDown(self):
        """Clean up test database"""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
    
    def test_create_account(self):
        """Test creating a new account"""
        # Create a test account
        account_id = self.account_model.create_account(
            name="Test Checking",
            account_type="Checking",
            currency="USD",
            opening_balance=1000.0,
            description="Test account"
        )
        
        # Verify account was created
        self.assertIsNotNone(account_id)
        self.assertGreater(account_id, 0)
        
        # Verify account exists in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accounts WHERE id = ?", (account_id,))
        account = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(account)
        self.assertEqual(account[1], "Test Checking")
        self.assertEqual(account[2], "Checking")
        self.assertEqual(account[3], "USD")
        self.assertEqual(account[4], 1000.0)  # opening_balance
        self.assertEqual(account[5], 1000.0)  # current_balance
        self.assertEqual(account[6], "Test account")  # description
    
    def test_get_account(self):
        """Test retrieving an account by ID"""
        # Create a test account
        account_id = self.account_model.create_account(
            name="Test Savings",
            account_type="Savings",
            currency="EUR",
            opening_balance=500.0
        )
        
        # Get the account
        account = self.account_model.get_account(account_id)
        
        # Verify account data
        self.assertIsNotNone(account)
        self.assertEqual(account["id"], account_id)
        self.assertEqual(account["name"], "Test Savings")
        self.assertEqual(account["type"], "Savings")
        self.assertEqual(account["currency"], "EUR")
        self.assertEqual(account["opening_balance"], 500.0)
        self.assertEqual(account["current_balance"], 500.0)
    
    def test_get_all_accounts(self):
        """Test retrieving all accounts"""
        # Create test accounts
        self.account_model.create_account(
            name="Checking Account",
            account_type="Checking",
            currency="USD",
            opening_balance=1000.0
        )
        
        self.account_model.create_account(
            name="Savings Account",
            account_type="Savings",
            currency="EUR",
            opening_balance=2000.0
        )
        
        self.account_model.create_account(
            name="Credit Card",
            account_type="Credit Card",
            currency="USD",
            opening_balance=-500.0
        )
        
        # Get all accounts
        accounts = self.account_model.get_all_accounts()
        
        # Verify accounts were returned
        self.assertEqual(len(accounts), 3)
        
        # Verify account data
        account_names = [account["name"] for account in accounts]
        self.assertIn("Checking Account", account_names)
        self.assertIn("Savings Account", account_names)
        self.assertIn("Credit Card", account_names)
    
    def test_update_account(self):
        """Test updating an account"""
        # Create a test account
        account_id = self.account_model.create_account(
            name="Old Name",
            account_type="Checking",
            currency="USD",
            opening_balance=1000.0
        )
        
        # Update the account
        result = self.account_model.update_account(
            account_id=account_id,
            name="New Name",
            account_type="Savings",
            currency="EUR",
            description="Updated description"
        )
        
        # Verify update was successful
        self.assertTrue(result)
        
        # Get the updated account
        account = self.account_model.get_account(account_id)
        
        # Verify account data was updated
        self.assertEqual(account["name"], "New Name")
        self.assertEqual(account["type"], "Savings")
        self.assertEqual(account["currency"], "EUR")
        self.assertEqual(account["description"], "Updated description")
        
        # Opening balance should not change
        self.assertEqual(account["opening_balance"], 1000.0)
    
    def test_delete_account(self):
        """Test deleting an account"""
        # Create a test account
        account_id = self.account_model.create_account(
            name="Account to Delete",
            account_type="Checking",
            currency="USD"
        )
        
        # Delete the account
        result = self.account_model.delete_account(account_id)
        
        # Verify deletion was successful
        self.assertTrue(result)
        
        # Verify account no longer exists
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM accounts WHERE id = ?", (account_id,))
        count = cursor.fetchone()[0]
        conn.close()
        
        self.assertEqual(count, 0)
    
    def test_delete_account_with_transactions(self):
        """Test deleting an account that has transactions"""
        # Create a test account
        account_id = self.account_model.create_account(
            name="Account with Transactions",
            account_type="Checking",
            currency="USD",
            opening_balance=1000.0
        )
        
        # Add a transaction to the account (opening balance transaction is automatically created)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (date, amount, description, account_id, type) VALUES (?, ?, ?, ?, ?)",
            ("2025-01-01", 100.0, "Test Transaction", account_id, "income")
        )
        conn.commit()
        conn.close()
        
        # Try to delete the account
        with self.assertRaises(ValueError):
            self.account_model.delete_account(account_id)
        
        # Verify account still exists
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM accounts WHERE id = ?", (account_id,))
        count = cursor.fetchone()[0]
        conn.close()
        
        self.assertEqual(count, 1)
    
    def test_recalculate_balance(self):
        """Test recalculating account balance"""
        # Create a test account
        account_id = self.account_model.create_account(
            name="Balance Test Account",
            account_type="Checking",
            currency="USD",
            opening_balance=1000.0
        )
        
        # Add transactions
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Add income transaction
        cursor.execute(
            "INSERT INTO transactions (date, amount, description, account_id, type) VALUES (?, ?, ?, ?, ?)",
            ("2025-01-01", 500.0, "Income", account_id, "income")
        )
        
        # Add expense transaction
        cursor.execute(
            "INSERT INTO transactions (date, amount, description, account_id, type) VALUES (?, ?, ?, ?, ?)",
            ("2025-01-02", 200.0, "Expense", account_id, "expense")
        )
        
        conn.commit()
        conn.close()
        
        # Recalculate balance
        self.account_model.recalculate_balance(account_id)
        
        # Get the account
        account = self.account_model.get_account(account_id)
        
        # Verify balance was recalculated correctly
        # Opening balance (1000) + Income (500) - Expense (200) = 1300
        self.assertEqual(account["current_balance"], 1300.0)


if __name__ == "__main__":
    unittest.main()
