import logging
import sqlite3
import threading
from datetime import datetime

from model.base_model import BaseModel
from security.security_context import require_permission
from utils.db_utils import get_db_connection, recalculate_account_balance

logger = logging.getLogger(__name__)


class Account(BaseModel):
    """
    Class for handling account operations
    Represents financial accounts in the cashbook system with proper accounting classifications
    """

    # Cache flag: tracks which db_paths have had columns checked
    _columns_checked = set()
    _columns_lock = threading.Lock()

    # Account Classifications (Standard Accounting Categories)
    CLASSIFICATION_ASSET = "Asset"
    CLASSIFICATION_LIABILITY = "Liability"
    CLASSIFICATION_EQUITY = "Equity"
    CLASSIFICATION_REVENUE = "Revenue"
    CLASSIFICATION_EXPENSE = "Expense"

    # Account Types by Classification
    ASSET_TYPES = {
        "Current Assets": ["Cash", "Checking Account", "Savings Account", "Petty Cash", "Accounts Receivable", "Inventory", "Prepaid Expenses"],
        "Fixed Assets": ["Equipment", "Furniture", "Buildings", "Land", "Vehicles", "Accumulated Depreciation"]
    }

    LIABILITY_TYPES = {
        "Current Liabilities": ["Accounts Payable", "Accrued Expenses", "Short-term Loans", "Credit Cards", "Sales Tax Payable"],
        "Long-term Liabilities": ["Long-term Loans", "Mortgages", "Bonds Payable"]
    }

    EQUITY_TYPES = {
        "Owner's Equity": ["Owner's Capital", "Retained Earnings", "Owner's Drawings"]
    }

    REVENUE_TYPES = {
        "Operating Revenue": ["Sales Revenue", "Service Revenue", "Interest Income", "Rental Income"],
        "Other Revenue": ["Gain on Sale of Assets", "Miscellaneous Income"]
    }

    EXPENSE_TYPES = {
        "Operating Expenses": ["Cost of Goods Sold", "Salaries Expense", "Rent Expense", "Utilities Expense", "Office Supplies", "Insurance Expense"],
        "Administrative Expenses": ["Professional Fees", "Bank Charges", "Depreciation Expense"],
        "Other Expenses": ["Interest Expense", "Loss on Sale of Assets"]
    }

    def __init__(self, db_path, id=None, name=None, type=None, currency=None, opening_balance=0.0, current_balance=0.0,
                 classification=None, account_number=None, parent_id=None, is_active=True):
        super().__init__(db_path)
        self.id = id
        self.name = name
        self.type = type
        self.currency = currency
        self.opening_balance = opening_balance
        self.current_balance = current_balance
        self.classification = classification
        self.account_number = account_number
        self.parent_id = parent_id
        self.is_active = is_active

    def table_name(self):
        return "accounts"

    def fields(self):
        return ["id", "name", "type", "currency", "opening_balance", "current_balance", "description", "created_date",
                "classification", "account_number", "parent_id", "is_active", "opening_balance_date"]

    def primary_key(self):
        return "id"

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if amount > self.current_balance:
            raise ValueError("Insufficient funds")
        self.current_balance -= amount

    def __str__(self):
        return f"Account({self.name}, {self.type}, Balance: {self.current_balance} {self.currency})"

    @classmethod
    def get_all_classifications(cls):
        """Get all account classifications"""
        return [
            cls.CLASSIFICATION_ASSET,
            cls.CLASSIFICATION_LIABILITY,
            cls.CLASSIFICATION_EQUITY,
            cls.CLASSIFICATION_REVENUE,
            cls.CLASSIFICATION_EXPENSE
        ]

    @classmethod
    def get_types_for_classification(cls, classification):
        """Get account types for a specific classification"""
        if classification == cls.CLASSIFICATION_ASSET:
            return cls.ASSET_TYPES
        elif classification == cls.CLASSIFICATION_LIABILITY:
            return cls.LIABILITY_TYPES
        elif classification == cls.CLASSIFICATION_EQUITY:
            return cls.EQUITY_TYPES
        elif classification == cls.CLASSIFICATION_REVENUE:
            return cls.REVENUE_TYPES
        elif classification == cls.CLASSIFICATION_EXPENSE:
            return cls.EXPENSE_TYPES
        else:
            return {}

    @classmethod
    def get_classification_for_type(cls, account_type):
        """Get the classification for a specific account type"""
        all_types = {
            **{t: cls.CLASSIFICATION_ASSET for subcat in cls.ASSET_TYPES.values() for t in subcat},
            **{t: cls.CLASSIFICATION_LIABILITY for subcat in cls.LIABILITY_TYPES.values() for t in subcat},
            **{t: cls.CLASSIFICATION_EQUITY for subcat in cls.EQUITY_TYPES.values() for t in subcat},
            **{t: cls.CLASSIFICATION_REVENUE for subcat in cls.REVENUE_TYPES.values() for t in subcat},
            **{t: cls.CLASSIFICATION_EXPENSE for subcat in cls.EXPENSE_TYPES.values() for t in subcat}
        }

        # Handle backward compatibility with old account types
        legacy_mappings = {
            "Checking": cls.CLASSIFICATION_ASSET,
            "Savings": cls.CLASSIFICATION_ASSET,
            "Cash": cls.CLASSIFICATION_ASSET,
            "Investment": cls.CLASSIFICATION_ASSET,
            "Credit Card": cls.CLASSIFICATION_LIABILITY,
            "Other": cls.CLASSIFICATION_ASSET  # Default to asset for "Other"
        }

        # First try the new comprehensive mapping, then fall back to legacy
        return all_types.get(account_type) or legacy_mappings.get(account_type, cls.CLASSIFICATION_ASSET)

    def get_normal_balance_side(self):
        """Get the normal balance side for this account (debit or credit)"""
        if self.classification in [self.CLASSIFICATION_ASSET, self.CLASSIFICATION_EXPENSE]:
            return "debit"
        elif self.classification in [self.CLASSIFICATION_LIABILITY, self.CLASSIFICATION_EQUITY, self.CLASSIFICATION_REVENUE]:
            return "credit"
        else:
            return "debit"  # Default to debit

    def _ensure_new_columns_exist(self, cursor):
        """Ensure new columns exist in the accounts table for backward compatibility"""
        if self.db_path in Account._columns_checked:
            return  # Fast path — no lock needed
        with Account._columns_lock:
            if self.db_path in Account._columns_checked:
                return  # Double-check under lock
            self._do_ensure_columns(cursor)  # DDL runs under lock only on first call per db_path

    def _do_ensure_columns(self, cursor):
        """Actually perform column migration (called under lock)"""
        try:
            # Check if new columns exist, if not add them
            cursor.execute("PRAGMA table_info(accounts)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'classification' not in columns:
                cursor.execute("ALTER TABLE accounts ADD COLUMN classification TEXT")

            if 'account_number' not in columns:
                cursor.execute("ALTER TABLE accounts ADD COLUMN account_number TEXT")

            if 'parent_id' not in columns:
                cursor.execute("ALTER TABLE accounts ADD COLUMN parent_id INTEGER")

            if 'is_active' not in columns:
                cursor.execute("ALTER TABLE accounts ADD COLUMN is_active BOOLEAN DEFAULT 1")

            if 'opening_balance_date' not in columns:
                # NULL identifies an older account whose opening balance is
                # still represented by its existing 'initial' ledger row.
                cursor.execute("ALTER TABLE accounts ADD COLUMN opening_balance_date TEXT")

            # Update existing accounts with classifications if they don't have them
            cursor.execute("SELECT id, type, classification FROM accounts WHERE classification IS NULL OR classification = ''")
            accounts_to_update = cursor.fetchall()

            for account_id, account_type, classification in accounts_to_update:
                if not classification:
                    new_classification = self.get_classification_for_type(account_type)
                    if new_classification:
                        cursor.execute("UPDATE accounts SET classification = ? WHERE id = ?", (new_classification, account_id))

            Account._columns_checked.add(self.db_path)

        except sqlite3.Error as e:
            logger.warning(f"Error adding columns: {e}")
            # Continue anyway - the columns might already exist

    @require_permission('accounts:manage')
    def create_account(self, name, account_type, currency, opening_balance=0.0, description="",
                      classification=None, account_number=None, parent_id=None,
                      opening_balance_date=None):
        """Create a new account in the database"""
        from datetime import date
        import math

        opening_balance = float(opening_balance)
        if not math.isfinite(opening_balance):
            raise ValueError('Opening balance must be a finite number')
        opening_balance_date = opening_balance_date or date.today().isoformat()
        try:
            date.fromisoformat(opening_balance_date)
        except (TypeError, ValueError) as exc:
            raise ValueError('Opening balance date must be a valid YYYY-MM-DD date') from exc
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Enable foreign keys

                # First, check if new columns exist and add them if they don't
                self._ensure_new_columns_exist(cursor)

                current_date = datetime.now().strftime("%Y-%m-%d")

                # Auto-determine classification if not provided
                if not classification:
                    classification = self.get_classification_for_type(account_type)

                # Insert the account
                cursor.execute('''
                    INSERT INTO accounts
                    (name, type, currency, opening_balance, current_balance, description, created_date,
                     classification, account_number, parent_id, is_active, opening_balance_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (name, account_type, currency, opening_balance, opening_balance, description, current_date,
                      classification, account_number, parent_id, True, opening_balance_date))

                account_id = cursor.lastrowid

                conn.commit()
                return account_id

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_account(self, account_id):
        """Get account details by ID"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # First, check if new columns exist and add them if they don't
                self._ensure_new_columns_exist(cursor)

                cursor.execute('''
                    SELECT id, name, type, currency, opening_balance,
                           current_balance, description, created_date,
                           classification, account_number, parent_id, is_active, opening_balance_date
                    FROM accounts WHERE id = ?
                ''', (account_id,))

                account = cursor.fetchone()

                if account:
                    legacy_date = None
                    if account[12] is None:
                        cursor.execute('''SELECT date FROM transactions
                                          WHERE account_id = ? AND type = 'initial'
                                            AND description = 'Opening Balance'
                                          ORDER BY id LIMIT 1''', (account_id,))
                        row = cursor.fetchone()
                        legacy_date = row[0] if row else None
                    return {
                        'id': account[0],
                        'name': account[1],
                        'type': account[2],
                        'currency': account[3],
                        'opening_balance': account[4],
                        'current_balance': account[5],
                        'description': account[6],
                        'created_date': account[7],
                        'classification': account[8],
                        'account_number': account[9],
                        'parent_id': account[10],
                        'is_active': account[11],
                        'opening_balance_date': account[12],
                        'legacy_opening_date': legacy_date
                    }
                return None

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_all_accounts(self):
        """Get all accounts"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # First, check if new columns exist and add them if they don't
                self._ensure_new_columns_exist(cursor)

                cursor.execute('''
                    SELECT id, name, type, currency, opening_balance,
                           current_balance, description, created_date,
                           classification, account_number, parent_id, is_active, opening_balance_date
                    FROM accounts
                    ORDER BY account_number, name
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
                        'created_date': row[7],
                        'classification': row[8],
                        'account_number': row[9],
                        'parent_id': row[10],
                        'is_active': row[11],
                        'opening_balance_date': row[12]
                    })

                return accounts

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    @require_permission('accounts:manage')
    def update_account(self, account_id, name=None, account_type=None,
                      currency=None, description=None, classification=None,
                      account_number=None, opening_balance=None,
                      opening_balance_date=None):
        """Update account details"""
        from datetime import date
        import math
        if opening_balance is not None:
            opening_balance = float(opening_balance)
            if not math.isfinite(opening_balance):
                raise ValueError('Opening balance must be a finite number')
        if opening_balance_date is not None:
            try:
                date.fromisoformat(opening_balance_date)
            except (TypeError, ValueError) as exc:
                raise ValueError('Opening balance date must be a valid YYYY-MM-DD date') from exc
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                self._ensure_new_columns_exist(cursor)
                # Get current account data
                cursor.execute('''
                    SELECT name, type, currency, description, classification,
                           account_number, opening_balance, opening_balance_date, created_date
                    FROM accounts WHERE id = ?
                ''', (account_id,))

                current = cursor.fetchone()
                if not current:
                    raise ValueError(f"Account with ID {account_id} not found")

                # Use current values if new ones are not provided
                name = name if name is not None else current[0]
                account_type = account_type if account_type is not None else current[1]
                currency = currency if currency is not None else current[2]
                description = description if description is not None else current[3]
                classification = classification if classification is not None else current[4]
                account_number = account_number if account_number is not None else current[5]
                balance_changed = opening_balance is not None and opening_balance != current[6]
                opening_balance = opening_balance if opening_balance is not None else current[6]
                stored_date = current[7]
                if stored_date is None and (balance_changed or opening_balance_date is not None):
                    cursor.execute('''SELECT id, date FROM transactions
                                      WHERE account_id = ? AND type = 'initial'
                                        AND description = 'Opening Balance' ''', (account_id,))
                    legacy_rows = cursor.fetchall()
                    if len(legacy_rows) > 1:
                        raise ValueError('Multiple opening entries found; review them before editing this balance')
                    if legacy_rows:
                        cursor.execute('''UPDATE transactions SET amount = ?, date = ? WHERE id = ?''',
                                       (opening_balance, opening_balance_date or legacy_rows[0][1],
                                        legacy_rows[0][0]))
                    else:
                        # No old row to preserve: represent this account's
                        # opening on its chosen date from now on.
                        stored_date = opening_balance_date or current[8][:10]
                elif stored_date is not None:
                    stored_date = opening_balance_date or stored_date

                # Update the account
                cursor.execute('''
                    UPDATE accounts
                    SET name = ?, type = ?, currency = ?, description = ?,
                        classification = ?, account_number = ?,
                        opening_balance = ?, opening_balance_date = ?
                    WHERE id = ?
                ''', (name, account_type, currency, description, classification,
                      account_number, opening_balance, stored_date, account_id))

                if balance_changed:
                    recalculate_account_balance(cursor, account_id)

                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    @require_permission('accounts:manage')
    def delete_account(self, account_id, cascade=True):
        """Delete an account and optionally cascade delete all associated transactions

        Args:
            account_id: ID of the account to delete
            cascade: If True, delete all associated transactions. If False, fail if transactions exist.

        Returns:
            dict: {'success': True, 'transactions_deleted': count} or raises ValueError
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Check if there are transactions for this account
                cursor.execute("SELECT COUNT(*) FROM transactions WHERE account_id = ?", (account_id,))
                transaction_count = cursor.fetchone()[0]

                if transaction_count > 0:
                    if not cascade:
                        raise ValueError("Cannot delete account with existing transactions")

                    # Cascade delete: Delete all transactions for this account
                    cursor.execute("DELETE FROM transactions WHERE account_id = ?", (account_id,))
                    logger.info(f"Deleted {transaction_count} transactions associated with account {account_id}")

                # Delete the account
                cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))

                conn.commit()
                return {
                    'success': True,
                    'transactions_deleted': transaction_count
                }

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def update_balance(self, account_id, new_amount):
        """Update account current balance (should be called after transactions change)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Update the account balance
                cursor.execute('''
                    UPDATE accounts SET current_balance = ?
                    WHERE id = ?
                ''', (new_amount, account_id))

                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def recalculate_balance(self, account_id):
        """Recalculate account balance based on all transactions"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                new_balance = recalculate_account_balance(cursor, account_id)
                conn.commit()
                return new_balance

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def set_default_account(self, account_id):
        """Set an account as the default account for this company"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # First, verify the account exists
                cursor.execute("SELECT id FROM accounts WHERE id = ?", (account_id,))
                if not cursor.fetchone():
                    raise ValueError(f"Account with ID {account_id} does not exist")

                # Create metadata table if it doesn't exist
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS company_metadata (
                        key TEXT PRIMARY KEY,
                        value TEXT,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                # Set the default account
                cursor.execute('''
                    INSERT OR REPLACE INTO company_metadata (key, value, updated_at)
                    VALUES ('default_account_id', ?, ?)
                ''', (str(account_id), datetime.now()))

                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Database error setting default account: {e}")
            raise

    def get_default_account(self):
        """Get the default account ID for this company"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Check if metadata table exists
                cursor.execute('''
                    SELECT name FROM sqlite_master
                    WHERE type='table' AND name='company_metadata'
                ''')

                if not cursor.fetchone():
                    return None

                # Get the default account ID
                cursor.execute('''
                    SELECT value FROM company_metadata
                    WHERE key = 'default_account_id'
                ''')

                result = cursor.fetchone()
                if result:
                    return int(result[0])
                return None

        except (sqlite3.Error, ValueError) as e:
            logger.error(f"Error getting default account: {e}")
            return None

    def clear_default_account(self):
        """Clear the default account setting"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    DELETE FROM company_metadata
                    WHERE key = 'default_account_id'
                ''')

                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Error clearing default account: {e}")
            return False
