import os
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

# Import modules to test
from main import CashbookApp
from model.database import Database


class TestController(unittest.TestCase):
    def setUp(self):
        # Create a root window for testing
        self.root = tk.Tk()

        # Create a test database
        self.db = Database()
        self.db.users_db = "test_users.db"
        self.db.init_users_db()

        # Create the app
        self.app = CashbookApp(self.root)
        self.app.db = self.db  # Use our test database

    def tearDown(self):
        # Destroy the root window
        self.root.destroy()

        # Clean up test databases
        if os.path.exists("test_users.db"):
            os.remove("test_users.db")

    @patch('tkinter.messagebox.showerror')
    def test_login_invalid_credentials(self, mock_showerror):
        """Test login with invalid credentials"""
        # Set invalid credentials
        self.app.username_var.set("invalid")
        self.app.password_var.set("invalid")

        # Call the login method
        self.app.login()

        # Check that an error message was shown
        mock_showerror.assert_called_once_with("Login Failed", "Invalid username or password")

        # Check that the current user is still None
        self.assertIsNone(self.app.current_user)

    def test_login_valid_credentials(self):
        """Test login with valid credentials"""
        # Add a test user
        self.db.add_user("testuser", "testpass", "Client")

        # Set valid credentials
        self.app.username_var.set("testuser")
        self.app.password_var.set("testpass")

        # Mock the show_client_dashboard method
        self.app.show_client_dashboard = MagicMock()

        # Call the login method
        self.app.login()

        # Check that the current user is set
        self.assertEqual(self.app.current_user, "testuser")

        # Check that the show_client_dashboard method was called
        self.app.show_client_dashboard.assert_called_once()

    def test_logout(self):
        """Test the logout method"""
        # Set a current user
        self.app.current_user = "testuser"

        # Mock the show_login method
        self.app.show_login = MagicMock()

        # Call the logout method
        self.app.logout()

        # Check that the current user is None
        self.assertIsNone(self.app.current_user)

        # Check that the show_login method was called
        self.app.show_login.assert_called_once()

    @patch('tkinter.simpledialog.askstring')
    def test_create_company(self, mock_askstring):
        """Test the create_company method"""
        # Set a mock return value for the askstring dialog
        mock_askstring.return_value = "Test Company"

        # Mock the open_company method
        self.app.open_company = MagicMock()

        # Call the create_company method
        self.app.create_company()

        # Check that the askstring dialog was shown
        mock_askstring.assert_called_once()

        # Check that the open_company method was called with the company name
        self.app.open_company.assert_called_once_with("Test Company")

        # Check that the company database was created
        self.assertTrue(os.path.exists("test_company.db"))

        # Clean up the company database
        if os.path.exists("test_company.db"):
            os.remove("test_company.db")

    @patch('tkinter.simpledialog.askstring')
    def test_create_company_cancelled(self, mock_askstring):
        """Test cancelling the create_company operation"""
        # Set a mock return value for the askstring dialog
        mock_askstring.return_value = None

        # Mock the open_company method
        self.app.open_company = MagicMock()

        # Call the create_company method
        self.app.create_company()

        # Check that the askstring dialog was shown
        mock_askstring.assert_called_once()

        # Check that the open_company method was not called
        self.app.open_company.assert_not_called()

    def test_close_company(self):
        """Test the close_company method"""
        # Set a current company
        self.app.current_company = "Test Company"
        self.app.transaction_manager = MagicMock()

        # Mock the show_client_dashboard method
        self.app.show_client_dashboard = MagicMock()

        # Call the close_company method
        self.app.close_company()

        # Check that the current company is None
        self.assertIsNone(self.app.current_company)

        # Check that the transaction manager is None
        self.assertIsNone(self.app.transaction_manager)

        # Check that the show_client_dashboard method was called
        self.app.show_client_dashboard.assert_called_once()


if __name__ == '__main__':
    unittest.main()