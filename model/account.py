import sqlite3
from datetime import datetime


class Account:
    """
    Class for handling account operations
    Represents financial accounts in the cashbook system
    """
    def __init__(self, id, name, type, currency, opening_balance, current_balance):
        self.id = id
        self.name = name
        self.type = type
        self.currency = currency
        self.opening_balance = opening_balance
        self.current_balance = current_balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self.current_balance += amount

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if amount > self.current_balance:
            raise ValueError("Insufficient funds")
        self.current_balance -= amount

    def __str__(self):
        return f"Account({self.name}, {self.type}, Balance: {self.current_balance} {self.currency})"

    def create_account(self, name, account_type, currency, opening_balance=0.0, description=""):
        """Create a new account in the database"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")
            
            current_date = datetime.now().strftime("%Y-%m-%d")
            
            # Insert the account
            cursor.execute('''
                INSERT INTO accounts 
                (name, type, currency, opening_balance, current_balance, description, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (name, account_type, currency, opening_balance, opening_balance, description, current_date))
            
            account_id = cursor.lastrowid
            
            # If opening balance is not zero, create an initial transaction
            if opening_balance != 0:
                cursor.execute('''
                    INSERT INTO transactions 
                    (date, amount, description, category_id, account_id, reconciled, type)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (current_date, opening_balance, "Opening Balance", 
                      None, account_id, 1, "initial"))
            
            conn.commit()
            return account_id
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def get_account(self, account_id):
        """Get account details by ID"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, name, type, currency, opening_balance, 
                       current_balance, description, created_date
                FROM accounts WHERE id = ?
            ''', (account_id,))
            
            account = cursor.fetchone()
            
            if account:
                return {
                    'id': account[0],
                    'name': account[1],
                    'type': account[2],
                    'currency': account[3],
                    'opening_balance': account[4],
                    'current_balance': account[5],
                    'description': account[6],
                    'created_date': account[7]
                }
            return None
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def get_all_accounts(self):
        """Get all accounts"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, name, type, currency, opening_balance, 
                       current_balance, description, created_date
                FROM accounts
                ORDER BY name
            ''')
            
            accounts = []
            for row in cursor.fetchall():
                accounts.append({
                    'id': row[0],
                    'name': row[1],
                    'type': row[2],
                    'currency': row[3],
                    'opening_balance': row[4],
                    'current_balance': row[5],
                    'description': row[6],
                    'created_date': row[7]
                })
            
            return accounts
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def update_account(self, account_id, name=None, account_type=None, 
                      currency=None, description=None):
        """Update account details"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Get current account data
            cursor.execute('''
                SELECT name, type, currency, description FROM accounts WHERE id = ?
            ''', (account_id,))
            
            current = cursor.fetchone()
            if not current:
                raise ValueError(f"Account with ID {account_id} not found")
            
            # Use current values if new ones are not provided
            name = name if name is not None else current[0]
            account_type = account_type if account_type is not None else current[1]
            currency = currency if currency is not None else current[2]
            description = description if description is not None else current[3]
            
            # Update the account
            cursor.execute('''
                UPDATE accounts 
                SET name = ?, type = ?, currency = ?, description = ?
                WHERE id = ?
            ''', (name, account_type, currency, description, account_id))
            
            conn.commit()
            return True
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def delete_account(self, account_id):
        """Delete an account (only if it has no transactions)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Check if there are transactions for this account
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE account_id = ?", (account_id,))
            count = cursor.fetchone()[0]
            
            if count > 0:
                raise ValueError("Cannot delete account with existing transactions")
            
            # Delete the account
            cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
            
            conn.commit()
            return True
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def update_balance(self, account_id, new_amount):
        """Update account current balance (should be called after transactions change)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Update the account balance
            cursor.execute('''
                UPDATE accounts SET current_balance = ?
                WHERE id = ?
            ''', (new_amount, account_id))
            
            conn.commit()
            return True
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def recalculate_balance(self, account_id):
        """Recalculate account balance based on all transactions"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            # Get opening balance
            cursor.execute("SELECT opening_balance FROM accounts WHERE id = ?", (account_id,))
            opening_balance = cursor.fetchone()[0]
            
            # Sum all transactions
            cursor.execute('''
                SELECT SUM(CASE WHEN type = 'expense' THEN -amount ELSE amount END)
                FROM transactions 
                WHERE account_id = ? AND type != 'initial'
            ''', (account_id,))
            
            transaction_sum = cursor.fetchone()[0] or 0
            
            # Calculate new balance
            new_balance = opening_balance + transaction_sum
            
            # Update account
            cursor.execute('''
                UPDATE accounts SET current_balance = ?
                WHERE id = ?
            ''', (new_balance, account_id))
            
            conn.commit()
            return new_balance
            
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()