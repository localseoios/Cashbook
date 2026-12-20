import hashlib
import logging
import os
import secrets
import sqlite3
import time

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, users_db: str = None):
        # Resolve database path relative to the application directory
        # so it works correctly both in development and frozen EXE mode
        if users_db:
            self.users_db = users_db
        else:
            try:
                from utils.app_initialization import get_data_path
                self.users_db = get_data_path("users.db")
            except ImportError:
                self.users_db = "users.db"
        self.init_users_db()

    def init_users_db(self):
        """Initialize the users database if it doesn't exist"""
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                # Enable foreign keys

                # Set busy timeout to 10 seconds

                # Create users table if it doesn't exist
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL
                )
                ''')

                # Ensure salt column exists for password hashing
                cursor.execute("PRAGMA table_info(users)")
                columns = [col[1] for col in cursor.fetchall()]
                if 'salt' not in columns:
                    cursor.execute("ALTER TABLE users ADD COLUMN salt TEXT")

            # Ensure all RBAC tables (roles, permissions, role_permissions, user_roles, user_company_permissions, security_audit_log) exist
            try:
                from model.rbac_schema import ensure_rbac_tables
                ensure_rbac_tables(self.users_db)
            except Exception as e:
                logger.error(f"Error ensuring RBAC tables: {e}")

            with get_db_connection(self.users_db) as (conn, cursor):
                # Create company_categories table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS company_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    color TEXT DEFAULT '#3498db',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                ''')

                # Create companies table for tracking company metadata
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    db_filename TEXT NOT NULL,
                    address TEXT,
                    phone TEXT,
                    email TEXT,
                    trd_no TEXT,
                    description TEXT,
                    category_id INTEGER,
                    currency_code TEXT DEFAULT 'NZD',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES company_categories(id)
                )
                ''')

                # Add default admin if no users exist
                cursor.execute("SELECT COUNT(*) FROM users")
                if cursor.fetchone()[0] == 0:
                    # Create default admin with password 'admin'
                    hashed_password, salt = self._hash_password("admin")
                    cursor.execute(
                        "INSERT INTO users (username, password, role, salt) VALUES (?, ?, ?, ?)",
                        ("admin", hashed_password, "Admin", salt)
                    )

                # Add default company categories if none exist
                cursor.execute("SELECT COUNT(*) FROM company_categories")
                if cursor.fetchone()[0] == 0:
                    default_categories = [
                        ("General", "General business companies", "#3498db"),
                        ("Retail", "Retail and commerce businesses", "#e74c3c"),
                        ("Manufacturing", "Manufacturing and production companies", "#f39c12"),
                        ("Services", "Service-based businesses", "#2ecc71"),
                        ("Technology", "Technology and software companies", "#9b59b6"),
                        ("Healthcare", "Healthcare and medical services", "#1abc9c"),
                        ("Education", "Educational institutions", "#34495e"),
                        ("Non-Profit", "Non-profit organizations", "#95a5a6")
                    ]

                    for name, description, color in default_categories:
                        cursor.execute(
                            "INSERT INTO company_categories (name, description, color) VALUES (?, ?, ?)",
                            (name, description, color)
                        )

                # Create user_companies junction table for company-level permissions
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    company_id INTEGER NOT NULL,
                    permission TEXT DEFAULT 'viewer',
                    assigned_by INTEGER,
                    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, company_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
                )
                ''')

                # Add created_by column to companies table (idempotent)
                try:
                    cursor.execute("ALTER TABLE companies ADD COLUMN created_by INTEGER")
                except sqlite3.OperationalError:
                    pass  # Column already exists

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    @staticmethod
    def _hash_password(password, salt=None):
        """Hash password with PBKDF2-HMAC-SHA256 and a random salt"""
        if salt is None:
            salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
        return hashed, salt

    @staticmethod
    def _verify_password(password, stored_hash, salt=None):
        """Verify password against stored hash, supporting both legacy SHA-256 and new PBKDF2"""
        if salt:
            # New PBKDF2 format
            hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
            return hashed == stored_hash
        else:
            # Legacy SHA-256 format (no salt)
            legacy_hash = hashlib.sha256(password.encode()).hexdigest()
            return legacy_hash == stored_hash

    @staticmethod
    def _sanitize_company_name(company_name):
        """Sanitize company name for safe use as a filename"""
        import re
        safe_name = re.sub(r'[^a-z0-9_]', '', company_name.lower().replace(' ', '_'))
        if not safe_name:
            raise ValueError("Company name must contain at least one alphanumeric character")
        return safe_name

    def init_company_db(self, company_name):
        """Create a new company database with all required tables"""
        db_path = f"{self._sanitize_company_name(company_name)}.db"

        # Check if database already exists
        if os.path.exists(db_path):
            return db_path

        try:
            with get_db_connection(db_path) as (conn, cursor):
                # Enable foreign keys

                # Set busy timeout to 10 seconds

                # Create accounts table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    opening_balance REAL NOT NULL,
                    current_balance REAL NOT NULL,
                    description TEXT,
                    created_date TEXT NOT NULL,
                    opening_balance_date TEXT
                )
                ''')

                # Create categories table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    gst_percentage REAL DEFAULT 0.0
                )
                ''')

                # Create transactions table with foreign keys
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    description TEXT,
                    category_id INTEGER,
                    account_id INTEGER NOT NULL,
                    reconciled INTEGER DEFAULT 0,
                    type TEXT NOT NULL,
                    import_hash TEXT,
                    bank_reference TEXT,
                    import_source TEXT,
                    import_date TEXT,
                    FOREIGN KEY (category_id) REFERENCES categories(id),
                    FOREIGN KEY (account_id) REFERENCES accounts(id)
                )
                ''')

                # Create indexes on transactions table for query performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_account_id ON transactions(account_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_category_id ON transactions(category_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_reconciled ON transactions(reconciled)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_import_hash ON transactions(import_hash)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_date_account ON transactions(date, account_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_date_category ON transactions(date, category_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_date_type_account ON transactions(date, type, account_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_categories_id_type_gst ON categories(id, type, gst_percentage)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_import_hash_account ON transactions(import_hash, account_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_description ON transactions(description)')

                # Create bank format templates table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS bank_format_templates (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    bank_name TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    field_mapping TEXT NOT NULL,
                    date_format TEXT,
                    delimiter TEXT,
                    has_header INTEGER DEFAULT 1,
                    skip_lines INTEGER DEFAULT 0,
                    created_date TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1
                )
                ''')

                # Create bank statement imports table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS bank_statement_imports (
                    id INTEGER PRIMARY KEY,
                    filename TEXT NOT NULL,
                    account_id INTEGER NOT NULL,
                    import_date TEXT NOT NULL,
                    total_transactions INTEGER DEFAULT 0,
                    successful_imports INTEGER DEFAULT 0,
                    duplicates_found INTEGER DEFAULT 0,
                    errors_count INTEGER DEFAULT 0,
                    template_id INTEGER,
                    status TEXT DEFAULT 'completed',
                    FOREIGN KEY (account_id) REFERENCES accounts(id),
                    FOREIGN KEY (template_id) REFERENCES bank_format_templates(id)
                )
                ''')

                # Create bank reconciliation sessions table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS bank_reconciliation_sessions (
                    id INTEGER PRIMARY KEY,
                    account_id INTEGER NOT NULL,
                    statement_date TEXT NOT NULL,
                    statement_balance REAL NOT NULL,
                    book_balance REAL NOT NULL,
                    difference REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_date TEXT NOT NULL,
                    completed_date TEXT,
                    created_by TEXT,
                    notes TEXT,
                    FOREIGN KEY (account_id) REFERENCES accounts(id)
                )
                ''')

                # Create bank statement transactions table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS bank_statement_transactions (
                    id INTEGER PRIMARY KEY,
                    reconciliation_session_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount REAL NOT NULL,
                    reference TEXT,
                    transaction_type TEXT,
                    matched_transaction_id INTEGER,
                    match_confidence REAL DEFAULT 0.0,
                    match_status TEXT DEFAULT 'unmatched',
                    created_date TEXT NOT NULL,
                    FOREIGN KEY (reconciliation_session_id) REFERENCES bank_reconciliation_sessions(id),
                    FOREIGN KEY (matched_transaction_id) REFERENCES transactions(id)
                )
                ''')

                # Create reconciliation matches table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS reconciliation_matches (
                    id INTEGER PRIMARY KEY,
                    reconciliation_session_id INTEGER NOT NULL,
                    bank_statement_transaction_id INTEGER NOT NULL,
                    book_transaction_id INTEGER NOT NULL,
                    match_type TEXT NOT NULL,
                    match_confidence REAL NOT NULL,
                    match_date TEXT NOT NULL,
                    matched_by TEXT,
                    notes TEXT,
                    FOREIGN KEY (reconciliation_session_id) REFERENCES bank_reconciliation_sessions(id),
                    FOREIGN KEY (bank_statement_transaction_id) REFERENCES bank_statement_transactions(id),
                    FOREIGN KEY (book_transaction_id) REFERENCES transactions(id)
                )
                ''')

                # Create bills table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS bills (
                    id INTEGER PRIMARY KEY,
                    payee TEXT NOT NULL,
                    amount REAL NOT NULL,
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    category_id INTEGER,
                    account_id INTEGER,
                    recurring INTEGER DEFAULT 0,
                    recurrence_pattern TEXT,
                    description TEXT,
                    FOREIGN KEY (category_id) REFERENCES categories(id),
                    FOREIGN KEY (account_id) REFERENCES accounts(id)
                )
                ''')

                # Create clients table for invoices
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    company_name TEXT,
                    email TEXT,
                    phone TEXT,
                    address TEXT,
                    city TEXT,
                    state TEXT,
                    zip_code TEXT,
                    country TEXT,
                    tax_id TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                ''')

                # Create invoices table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS invoices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_number TEXT NOT NULL UNIQUE,
                    client_id INTEGER NOT NULL,
                    issue_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    subtotal REAL NOT NULL,
                    tax_amount REAL NOT NULL,
                    total_amount REAL NOT NULL,
                    notes TEXT,
                    terms TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (client_id) REFERENCES clients (id)
                )
                ''')

                # Create invoice_items table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS invoice_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_id INTEGER NOT NULL,
                    description TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    unit_price REAL NOT NULL,
                    tax_rate REAL NOT NULL,
                    amount REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (invoice_id) REFERENCES invoices (id) ON DELETE CASCADE
                )
                ''')

                # Create invoice_settings table for storing next invoice number
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS invoice_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    setting_name TEXT NOT NULL UNIQUE,
                    setting_value TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                ''')

                # Initialize next_invoice_number if it doesn't exist
                cursor.execute('''
                INSERT OR IGNORE INTO invoice_settings (setting_name, setting_value)
                VALUES ('next_invoice_number', '1001')
                ''')

                # Create invoice_templates table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS invoice_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    company_name TEXT NOT NULL,
                    company_address TEXT,
                    company_phone TEXT,
                    company_email TEXT,
                    company_website TEXT,
                    company_tax_id TEXT,
                    logo_path TEXT,
                    primary_color TEXT DEFAULT '#3498db',
                    secondary_color TEXT DEFAULT '#2c3e50',
                    font_family TEXT DEFAULT 'Helvetica',
                    show_payment_info BOOLEAN DEFAULT 1,
                    payment_info TEXT,
                    footer_text TEXT,
                    is_default BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                ''')

                # Create default template if none exists
                cursor.execute('''
                SELECT COUNT(*) FROM invoice_templates
                ''')
                if cursor.fetchone()[0] == 0:
                    cursor.execute('''
                    INSERT INTO invoice_templates (
                        name, description, company_name, company_address,
                        company_phone, company_email, company_website,
                        company_tax_id, primary_color, secondary_color,
                        font_family, show_payment_info, payment_info,
                        footer_text, is_default, created_at, updated_at
                    ) VALUES (
                        'Default Template', 'Default invoice template',
                        'Your Company Name', '123 Business St, City, State, ZIP',
                        '(555) 555-5555', 'contact@yourcompany.com', 'www.yourcompany.com',
                        'TAX-ID-12345', '#3498db', '#2c3e50',
                        'Helvetica', 1, 'Please make payment within 30 days.',
                        'Thank you for your business!', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                    )
                    ''')

                # Create metadata table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
                ''')

                # Add creation timestamp
                current_time = time.strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute(
                    "INSERT INTO metadata (key, value) VALUES (?, ?)",
                    ("created_date", current_time)
                )

                # Add company name
                cursor.execute(
                    "INSERT INTO metadata (key, value) VALUES (?, ?)",
                    ("company_name", company_name)
                )

                # Create default accounting categories
                default_categories = [
                    # Assets
                    ("Cash and Cash Equivalents", "Current Asset"),
                    ("Accounts Receivable", "Current Asset"),
                    ("Inventory", "Current Asset"),
                    ("Prepaid Expenses", "Current Asset"),
                    ("Fixed Assets", "Non-Current Asset"),
                    ("Intangible Assets", "Non-Current Asset"),
                    ("Withholding tax paid", "Current Asset"),

                    # Liabilities
                    ("Accounts Payable", "Current Liability"),
                    ("GST Payable", "Current Liability"),
                    ("PAYE Payable", "Current Liability"),
                    ("Loans and Debts", "Current/Non-Current Liability"),
                    ("Inter Bank Transfers", "Current Liability"),

                    # Equity
                    ("Owner's Capital", "Equity"),
                    ("Retained Earnings", "Equity"),
                    ("Drawings", "Equity"),

                    # Revenue
                    ("Sales Revenue", "Revenue"),
                    ("Other Income", "Revenue"),
                    ("Service Income", "Revenue"),
                    ("Rental Income", "Revenue"),

                    # Expenses
                    ("Operating Expenses", "Expense"),
                    ("Advertising & Promotion", "Expense"),
                    ("Bank Fees", "Expense"),
                    ("Cleaning & Up Keep", "Expense"),
                    ("Custom GST", "Expense"),
                    ("Depreciation", "Expense"),
                    ("Entertainment", "Expense"),
                    ("Equipment Lease & Rental", "Expense"),
                    ("Freight & Courier", "Expense"),
                    ("Home Office", "Expense"),
                    ("Insurance", "Expense"),
                    ("Interest Expense", "Expense"),
                    ("Legal expenses", "Expense"),
                    ("Light, Power, Heating", "Expense"),
                    ("Low Value Assets", "Expense"),
                    ("Merchant Fees", "Expense"),
                    ("Motor Vehicle Expenses", "Expense"),
                    ("Office Expenses", "Expense"),
                    ("Printing & Stationery", "Expense"),
                    ("Professional Fees", "Expense"),
                    ("Rent & Rates", "Expense"),
                    ("Repairs and Maintenance", "Expense"),
                    ("Salaries", "Expense"),
                    ("Software Cost", "Expense"),
                    ("Sub Contractors", "Expense"),
                    ("Subscriptions", "Expense"),
                    ("Telephone & Internet", "Expense"),
                    ("Towing Expenses", "Expense"),
                    ("Travel - International", "Expense"),
                    ("Travel - National", "Expense"),
                ]

                for name, category_type in default_categories:
                    cursor.execute("INSERT INTO categories (name, type, gst_percentage) VALUES (?, ?, ?)",
                                  (name, category_type, 0.0))

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

        # Run migration to ensure all latest features are added
        try:
            from utils.database_migration import DatabaseMigration
            logger.info(f"Running migration for new company: {company_name}")
            DatabaseMigration.migrate_company_database(db_path)
        except ImportError:
            logger.warning("Database migration not available")
        except Exception as e:
            logger.warning(f"Migration failed for new company: {e}")

        return db_path

    def authenticate_user(self, username, password):
        """Authenticate a user and return (role, user_id) tuple if successful, else (None, None)"""
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                cursor.execute(
                    "SELECT id, password, role, salt FROM users WHERE username = ?",
                    (username,)
                )

                result = cursor.fetchone()

                if result:
                    user_id, stored_hash, role, salt = result
                    if self._verify_password(password, stored_hash, salt):
                        # Migrate legacy SHA-256 hash to PBKDF2 on successful login
                        if not salt:
                            new_hash, new_salt = self._hash_password(password)
                            cursor.execute(
                                "UPDATE users SET password = ?, salt = ? WHERE id = ?",
                                (new_hash, new_salt, user_id)
                            )
                            conn.commit()
                        return role, user_id
                return None, None

        except sqlite3.Error as e:
            logger.error(f"Authentication error: {e}")
            return None, None

    def get_all_users(self):
        """Get all users from the database"""
        try:
            with get_db_connection(self.users_db, row_factory=True) as (conn, cursor):
                # Set busy timeout

                cursor.execute("SELECT id, username, role FROM users ORDER BY username")

                users = [dict(row) for row in cursor.fetchall()]
                return users

        except sqlite3.Error as e:
            logger.error(f"Error getting users: {e}")
            return []

    def get_available_roles(self):
        """Get all available system and custom roles from the RBAC roles table."""
        try:
            from model.rbac_schema import ensure_rbac_tables
            ensure_rbac_tables(self.users_db)

            with get_db_connection(self.users_db, row_factory=True) as (conn, cursor):
                cursor.execute("SELECT name FROM roles ORDER BY id")
                roles = [row['name'] for row in cursor.fetchall()]
                if roles:
                    return roles
        except Exception as e:
            logger.error(f"Error fetching roles from DB: {e}")

        return ["Admin", "User"]

    def _sync_user_roles(self, cursor, user_id: int, role_name: str):
        """Synchronize user_roles junction table for a user and role name."""
        try:
            from model.rbac_schema import ensure_rbac_tables
            ensure_rbac_tables(self.users_db)

            cursor.execute("SELECT id FROM roles WHERE LOWER(name) = LOWER(?)", (role_name,))
            row = cursor.fetchone()
            if row:
                role_id = row[0]
                cursor.execute("INSERT OR REPLACE INTO user_roles (user_id, role_id) VALUES (?, ?)", (user_id, role_id))
        except Exception as e:
            logger.error(f"Error syncing user_roles: {e}")

    def add_user(self, username, password, role):
        """Add a new user to the database and sync RBAC roles"""
        if not username or not password or not role:
            raise ValueError("Username, password, and role are required")

        avail_roles = self.get_available_roles()
        # Case-insensitive match check
        matched_role = next((r for r in avail_roles if r.lower() == role.lower()), None)
        if not matched_role:
            # Fallback legacy alias mapping
            if role.lower() in ['user', 'client', 'client viewer']:
                matched_role = 'User'
            elif role.lower() == 'admin':
                matched_role = 'Admin'
            else:
                raise ValueError(f"Unknown role '{role}'. Available roles: {', '.join(avail_roles)}")

        hashed_password, salt = self._hash_password(password)

        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                # Check if username already exists
                cursor.execute("SELECT COUNT(*) FROM users WHERE username = ?", (username,))
                if cursor.fetchone()[0] > 0:
                    raise ValueError(f"Username '{username}' already exists")

                # Insert new user
                cursor.execute(
                    "INSERT INTO users (username, password, role, salt) VALUES (?, ?, ?, ?)",
                    (username, hashed_password, matched_role, salt)
                )
                user_id = cursor.lastrowid

                # Sync user_roles junction table
                self._sync_user_roles(cursor, user_id, matched_role)

                conn.commit()
                return user_id

        except sqlite3.Error as e:
            logger.error(f"Error adding user: {e}")
            raise

    def update_user(self, user_id, username, password=None, role=None):
        """Update a user in the database"""
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                # Set busy timeout

                # Check if user exists
                cursor.execute("SELECT username, role FROM users WHERE id = ?", (user_id,))
                result = cursor.fetchone()
                if not result:
                    raise ValueError(f"User with ID {user_id} not found")

                current_username, current_role = result

                # Check if new username already exists (if changing username)
                if username != current_username:
                    cursor.execute("SELECT COUNT(*) FROM users WHERE username = ? AND id != ?", (username, user_id))
                    if cursor.fetchone()[0] > 0:
                        raise ValueError(f"Username '{username}' already exists")

                # Check if this would remove the last admin
                if role and role != current_role and current_role == "Admin" and role != "Admin":
                    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Admin' AND id != ?", (user_id,))
                    if cursor.fetchone()[0] == 0:
                        raise ValueError("Cannot change the last admin user to a client")

                # Build update query based on provided parameters
                update_fields = []
                params = []

                if username:
                    update_fields.append("username = ?")
                    params.append(username)

                if password:
                    hashed_password, salt = self._hash_password(password)
                    update_fields.append("password = ?")
                    params.append(hashed_password)
                    update_fields.append("salt = ?")
                    params.append(salt)

                if role:
                    update_fields.append("role = ?")
                    params.append(role)
                    self._sync_user_roles(cursor, user_id, role)

                if not update_fields:
                    return False  # Nothing to update

                # Add user_id to params
                params.append(user_id)

                # Update the user
                cursor.execute(
                    f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?",
                    params
                )

                conn.commit()
                return cursor.rowcount > 0

        except sqlite3.Error as e:
            logger.error(f"Error updating user: {e}")
            raise

    def get_user_count(self):
        """Get total number of users"""
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                cursor.execute("SELECT COUNT(*) FROM users")
                result = cursor.fetchone()
                return result[0] if result else 0
        except sqlite3.Error:
            return 0

    def get_admin_count(self):
        """Get number of admin users"""
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Admin'")
                result = cursor.fetchone()
                return result[0] if result else 0
        except sqlite3.Error:
            return 0

    def reset_user_password(self, user_id, new_password):
        """Reset a user's password"""
        hashed_password, salt = self._hash_password(new_password)
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                cursor.execute("UPDATE users SET password = ?, salt = ? WHERE id = ?",
                              (hashed_password, salt, user_id))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error resetting password: {e}")
            raise

    def get_company_db_path(self, company_name):
        """Get the database path for a company"""
        from model.company_registry import CompanyRegistry
        company = CompanyRegistry(self.users_db).get_company_by_name(company_name)
        if not company:
            raise ValueError(f"Company '{company_name}' not found")
        db_path = company['db_filename']

        # Check if database exists
        if not os.path.exists(db_path):
            raise ValueError(f"Company database for '{company_name}' not found")

        return db_path

    def delete_user(self, user_id):
        """Delete a user from the database"""
        try:
            with get_db_connection(self.users_db) as (conn, cursor):
                # Set busy timeout

                # Check if user exists
                cursor.execute("SELECT username FROM users WHERE id = ?", (user_id,))
                user = cursor.fetchone()
                if not user:
                    raise ValueError(f"User with ID {user_id} not found")

                # Prevent deleting the last admin user
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Admin'")
                admin_count = cursor.fetchone()[0]

                cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
                user_role = cursor.fetchone()[0]

                if admin_count <= 1 and user_role == "Admin":
                    raise ValueError("Cannot delete the last admin user")

                # Delete the user
                cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))

                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Error deleting user: {e}")
            raise


def initialize_database():
    with get_db_connection("cashbook.db") as (conn, cursor):
        # Create accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                currency TEXT NOT NULL,
                opening_balance REAL NOT NULL,
                current_balance REAL NOT NULL
            )
        ''')

        # Create transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                category_id INTEGER,
                account_id INTEGER,
                reconciled BOOLEAN NOT NULL DEFAULT 0,
                FOREIGN KEY (category_id) REFERENCES categories (id),
                FOREIGN KEY (account_id) REFERENCES accounts (id)
            )
        ''')

        # Create categories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL
            )
        ''')

        # Create bills table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                payee TEXT NOT NULL,
                amount REAL NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL
            )
        ''')

        conn.commit()

if __name__ == "__main__":
    initialize_database()
