import logging
import os
import sqlite3
from datetime import datetime

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class DatabaseMigration:
    """Utility class for migrating and fixing database schemas"""

    @staticmethod
    def migrate_company_database(db_path):
        """Migrate a company database to the latest schema"""
        if not os.path.exists(db_path):
            logger.error(f"Database {db_path} does not exist")
            return False

        try:
            with get_db_connection(db_path) as (conn, cursor):
                # Enable foreign keys
                cursor.execute("PRAGMA foreign_keys = ON")

                # Check if accounts table exists
                cursor.execute("""
                    SELECT name FROM sqlite_master
                    WHERE type='table' AND name='accounts'
                """)

                if not cursor.fetchone():
                    logger.info(f"Creating accounts table in {db_path}")
                    DatabaseMigration._create_accounts_table(cursor)
                else:
                    logger.info(f"Updating accounts table structure in {db_path}")
                    DatabaseMigration._update_accounts_table(cursor)

                # Check and create other required tables
                DatabaseMigration._ensure_all_tables_exist(cursor)

                # Migrate import_hash for duplicate detection
                DatabaseMigration._migrate_import_hashes(cursor, db_path)

                # Update metadata
                DatabaseMigration._update_metadata(cursor, db_path)

                conn.commit()
                logger.info(f"Successfully migrated {db_path}")
                return True

        except sqlite3.Error as e:
            logger.error(f"Error migrating {db_path}: {e}")
            return False

    @staticmethod
    def _create_accounts_table(cursor):
        """Create the accounts table with full schema"""
        cursor.execute('''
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
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (parent_id) REFERENCES accounts (id)
            )
        ''')

    @staticmethod
    def _update_accounts_table(cursor):
        """Update existing accounts table with new columns"""
        # Get current table structure
        cursor.execute("PRAGMA table_info(accounts)")
        columns = [column[1] for column in cursor.fetchall()]

        # Add missing columns
        new_columns = [
            ('classification', 'TEXT'),
            ('account_number', 'TEXT'),
            ('parent_id', 'INTEGER'),
            ('is_active', 'BOOLEAN DEFAULT 1')
        ]

        for column_name, column_type in new_columns:
            if column_name not in columns:
                try:
                    cursor.execute(f"ALTER TABLE accounts ADD COLUMN {column_name} {column_type}")
                    logger.info(f"Added column {column_name} to accounts table")
                except sqlite3.Error as e:
                    logger.error(f"Error adding column {column_name}: {e}")

        # Update classification for existing accounts
        DatabaseMigration._update_account_classifications(cursor)

    @staticmethod
    def _update_account_classifications(cursor):
        """Update classification for existing accounts based on their type"""
        # Classification mapping
        type_to_classification = {
            # Assets
            'Cash': 'Asset',
            'Checking Account': 'Asset',
            'Savings Account': 'Asset',
            'Petty Cash': 'Asset',
            'Accounts Receivable': 'Asset',
            'Inventory': 'Asset',
            'Equipment': 'Asset',
            'Furniture': 'Asset',
            'Buildings': 'Asset',
            'Land': 'Asset',
            'Vehicles': 'Asset',

            # Liabilities
            'Accounts Payable': 'Liability',
            'Credit Card': 'Liability',
            'Loan': 'Liability',
            'Mortgage': 'Liability',
            'Accrued Expenses': 'Liability',
            'Sales Tax Payable': 'Liability',

            # Equity
            'Owner Equity': 'Equity',
            'Retained Earnings': 'Equity',
            'Capital': 'Equity',

            # Revenue
            'Sales Revenue': 'Revenue',
            'Service Revenue': 'Revenue',
            'Interest Income': 'Revenue',
            'Other Income': 'Revenue',

            # Expenses
            'Office Supplies': 'Expense',
            'Rent Expense': 'Expense',
            'Utilities Expense': 'Expense',
            'Insurance Expense': 'Expense',
            'Professional Fees': 'Expense',
            'Bank Charges': 'Expense',
            'Depreciation Expense': 'Expense',
            'Cost of Goods Sold': 'Expense',
            'Salaries Expense': 'Expense'
        }

        for account_type, classification in type_to_classification.items():
            cursor.execute('''
                UPDATE accounts
                SET classification = ?
                WHERE type = ? AND (classification IS NULL OR classification = '')
            ''', (classification, account_type))

    @staticmethod
    def _ensure_all_tables_exist(cursor):
        """Ensure all required tables exist"""

        # Categories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                gst_percentage REAL DEFAULT 0.0
            )
        ''')

        # Add gst_percentage column to existing categories table if it doesn't exist
        cursor.execute("PRAGMA table_info(categories)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'gst_percentage' not in columns:
            try:
                cursor.execute("ALTER TABLE categories ADD COLUMN gst_percentage REAL DEFAULT 0.0")
                logger.info("Added gst_percentage column to categories table")
            except sqlite3.Error as e:
                logger.error(f"Error adding gst_percentage column: {e}")

        # Transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                category_id INTEGER,
                account_id INTEGER,
                reconciled BOOLEAN NOT NULL DEFAULT 0,
                type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories (id),
                FOREIGN KEY (account_id) REFERENCES accounts (id)
            )
        ''')

        # Metadata table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')

        # Journal entries table (for advanced double-entry)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS journal_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_number TEXT UNIQUE NOT NULL,
                date TEXT NOT NULL,
                description TEXT NOT NULL,
                reference TEXT,
                total_debits REAL NOT NULL DEFAULT 0.0,
                total_credits REAL NOT NULL DEFAULT 0.0,
                is_balanced BOOLEAN NOT NULL DEFAULT 0,
                tags TEXT,
                created_by TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Journal lines table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS journal_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                journal_entry_id INTEGER NOT NULL,
                line_number INTEGER NOT NULL,
                account_id INTEGER NOT NULL,
                description TEXT,
                debit_amount REAL NOT NULL DEFAULT 0.0,
                credit_amount REAL NOT NULL DEFAULT 0.0,
                category_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (journal_entry_id) REFERENCES journal_entries (id) ON DELETE CASCADE,
                FOREIGN KEY (account_id) REFERENCES accounts (id),
                FOREIGN KEY (category_id) REFERENCES categories (id)
            )
        ''')

        # Add multi-currency support to transactions table
        DatabaseMigration._add_currency_columns_to_transactions(cursor)

        # Add bank import support tables
        DatabaseMigration._add_bank_import_tables(cursor)

        # Add bank import fields to transactions table
        DatabaseMigration._add_bank_import_fields_to_transactions(cursor)

        # Add bank reconciliation tables
        DatabaseMigration._add_bank_reconciliation_tables(cursor)

        # Add split transaction tables
        DatabaseMigration._add_split_transaction_tables(cursor)

    @staticmethod
    def _add_currency_columns_to_transactions(cursor):
        """Add currency support columns to transactions table"""
        try:
            # Check if currency columns exist, if not add them
            cursor.execute("PRAGMA table_info(transactions)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'currency_code' not in columns:
                cursor.execute("ALTER TABLE transactions ADD COLUMN currency_code TEXT DEFAULT 'USD'")

            if 'exchange_rate' not in columns:
                cursor.execute("ALTER TABLE transactions ADD COLUMN exchange_rate DECIMAL(15,6) DEFAULT 1.0")

            if 'base_amount' not in columns:
                cursor.execute("ALTER TABLE transactions ADD COLUMN base_amount DECIMAL(15,2)")

            # Update base_amount for existing transactions where it's NULL
            cursor.execute('''
                UPDATE transactions
                SET base_amount = amount
                WHERE base_amount IS NULL
            ''')

        except sqlite3.Error as e:
            logger.error(f"Error adding currency columns to transactions: {e}")

    @staticmethod
    def _migrate_import_hashes(cursor, db_path):
        """Migrate import_hash for duplicate detection"""
        try:
            # Check if import_hash column exists in transactions table
            cursor.execute("PRAGMA table_info(transactions)")
            columns = [column[1] for column in cursor.fetchall()]

            # Add import_hash column if it doesn't exist
            if 'import_hash' not in columns:
                logger.info(f"Adding import_hash column to transactions table in {db_path}")
                cursor.execute("ALTER TABLE transactions ADD COLUMN import_hash TEXT")

            # Count transactions without import_hash
            cursor.execute('''
                SELECT COUNT(*) FROM transactions
                WHERE import_hash IS NULL OR import_hash = ''
            ''')
            count_without_hash = cursor.fetchone()[0]

            if count_without_hash > 0:
                logger.info(f"Populating import_hash for {count_without_hash} transactions in {db_path}")

                # Get all transactions without import_hash
                cursor.execute('''
                    SELECT id, date, amount, description, account_id
                    FROM transactions
                    WHERE import_hash IS NULL OR import_hash = ''
                ''')

                transactions = cursor.fetchall()

                # Import DuplicateDetector to generate hashes
                from utils.duplicate_detector import DuplicateDetector
                detector = DuplicateDetector(db_path)

                # Update each transaction with import_hash
                updated_count = 0
                for trans_id, date, amount, description, account_id in transactions:
                    try:
                        import_hash = detector.generate_transaction_hash(
                            date,
                            amount,
                            description or '',
                            account_id
                        )

                        cursor.execute('''
                            UPDATE transactions
                            SET import_hash = ?
                            WHERE id = ?
                        ''', (import_hash, trans_id))

                        updated_count += 1

                        # Commit every 100 transactions to avoid long locks
                        if updated_count % 100 == 0:
                            cursor.connection.commit()

                    except Exception as e:
                        logger.error(f"Error updating import_hash for transaction {trans_id}: {e}")
                        continue

                logger.info(f"Successfully populated import_hash for {updated_count} transactions")
            else:
                logger.info(f"All transactions in {db_path} already have import_hash")

        except sqlite3.Error as e:
            logger.error(f"Error migrating import_hashes: {e}")

    @staticmethod
    def _update_metadata(cursor, db_path):
        """Update metadata table with required entries"""
        # Check if metadata entries exist
        cursor.execute("SELECT key FROM metadata WHERE key = 'created_date'")
        if not cursor.fetchone():
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "INSERT INTO metadata (key, value) VALUES (?, ?)",
                ("created_date", current_time)
            )

        # Add company name if missing
        cursor.execute("SELECT key FROM metadata WHERE key = 'company_name'")
        if not cursor.fetchone():
            # Extract company name from database filename
            company_name = os.path.basename(db_path).replace('.db', '').replace('_', ' ').title()
            cursor.execute(
                "INSERT INTO metadata (key, value) VALUES (?, ?)",
                ("company_name", company_name)
            )

    @staticmethod
    def migrate_all_company_databases():
        """Migrate all company databases in the current directory"""
        # Get all .db files except system databases
        excluded_files = ['users.db', 'settings.db']
        db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

        logger.info(f"Found {len(db_files)} company databases to migrate")

        success_count = 0
        for db_file in db_files:
            logger.info(f"Migrating {db_file}...")
            if DatabaseMigration.migrate_company_database(db_file):
                success_count += 1
            else:
                logger.error(f"Failed to migrate {db_file}")

        logger.info(f"Migration complete: {success_count}/{len(db_files)} databases migrated successfully")
        return success_count == len(db_files)

    @staticmethod
    def check_database_health(db_path):
        """Check the health of a database and return issues"""
        issues = []

        if not os.path.exists(db_path):
            issues.append(f"Database file {db_path} does not exist")
            return issues

        try:
            with get_db_connection(db_path) as (conn, cursor):
                # Check required tables
                required_tables = ['accounts', 'transactions', 'categories', 'metadata']
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                existing_tables = [row[0] for row in cursor.fetchall()]

                for table in required_tables:
                    if table not in existing_tables:
                        issues.append(f"Missing required table: {table}")

                # Check accounts table structure
                if 'accounts' in existing_tables:
                    cursor.execute("PRAGMA table_info(accounts)")
                    columns = [column[1] for column in cursor.fetchall()]

                    required_columns = ['id', 'name', 'type', 'currency', 'opening_balance', 'current_balance']
                    for column in required_columns:
                        if column not in columns:
                            issues.append(f"Missing required column in accounts table: {column}")

                # Check metadata
                if 'metadata' in existing_tables:
                    cursor.execute("SELECT key FROM metadata WHERE key IN ('created_date', 'company_name')")
                    metadata_keys = [row[0] for row in cursor.fetchall()]

                    if 'created_date' not in metadata_keys:
                        issues.append("Missing created_date in metadata")
                    if 'company_name' not in metadata_keys:
                        issues.append("Missing company_name in metadata")

        except sqlite3.Error as e:
            issues.append(f"Database error: {e}")

        return issues

    @staticmethod
    def _add_bank_import_tables(cursor):
        """Add bank import support tables"""
        try:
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

            # Create bank import sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bank_import_sessions (
                    id INTEGER PRIMARY KEY,
                    account_id INTEGER NOT NULL,
                    file_path TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    template_id INTEGER,
                    imported_count INTEGER DEFAULT 0,
                    duplicate_count INTEGER DEFAULT 0,
                    error_count INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'pending',
                    created_date TEXT NOT NULL,
                    completed_date TEXT,
                    notes TEXT,
                    FOREIGN KEY (account_id) REFERENCES accounts(id),
                    FOREIGN KEY (template_id) REFERENCES bank_format_templates(id)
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
        except sqlite3.Error as e:
            logger.error(f"Error adding bank import tables: {e}")

    @staticmethod
    def _add_bank_import_fields_to_transactions(cursor):
        """Add bank import fields to transactions table"""
        bank_import_fields = [
            'import_hash TEXT',
            'bank_reference TEXT',
            'import_source TEXT',
            'import_date TEXT'
        ]

        for field in bank_import_fields:
            try:
                cursor.execute(f"ALTER TABLE transactions ADD COLUMN {field}")
            except sqlite3.Error:
                # Column already exists
                pass

    @staticmethod
    def _add_bank_reconciliation_tables(cursor):
        """Add bank reconciliation tables"""
        try:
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
        except sqlite3.Error as e:
            logger.error(f"Error adding bank reconciliation tables: {e}")

    @staticmethod
    def _add_split_transaction_tables(cursor):
        """Add split transaction tables"""
        try:
            # Create split transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS split_transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    parent_transaction_id INTEGER,
                    date TEXT NOT NULL,
                    description TEXT NOT NULL,
                    total_amount REAL NOT NULL,
                    account_id INTEGER NOT NULL,
                    type TEXT NOT NULL,
                    created_date TEXT NOT NULL,
                    created_by TEXT,
                    notes TEXT,
                    FOREIGN KEY (parent_transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
                    FOREIGN KEY (account_id) REFERENCES accounts(id)
                )
            ''')

            # Create split transaction lines table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS split_transaction_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    split_transaction_id INTEGER NOT NULL,
                    category_id INTEGER,
                    account_id INTEGER,
                    amount REAL NOT NULL,
                    description TEXT,
                    percentage REAL,
                    line_order INTEGER DEFAULT 0,
                    FOREIGN KEY (split_transaction_id) REFERENCES split_transactions(id) ON DELETE CASCADE,
                    FOREIGN KEY (category_id) REFERENCES categories(id),
                    FOREIGN KEY (account_id) REFERENCES accounts(id)
                )
            ''')

            # Create indexes for better performance
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_split_transactions_parent
                ON split_transactions(parent_transaction_id)
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_split_transaction_lines_split
                ON split_transaction_lines(split_transaction_id)
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_split_transactions_date
                ON split_transactions(date)
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_split_transactions_account
                ON split_transactions(account_id)
            ''')

        except sqlite3.Error as e:
            logger.error(f"Error adding split transaction tables: {e}")

    @staticmethod
    def migrate_gst_system(db_path):
        """Migrate database to support GST calculation and reporting system"""
        try:
            with get_db_connection(db_path) as (conn, cursor):
                logger.info(f"Migrating GST system for {db_path}...")

                # 1. Verify categories.gst_percentage exists
                cursor.execute("PRAGMA table_info(categories)")
                columns = [column[1] for column in cursor.fetchall()]
                if 'gst_percentage' not in columns:
                    cursor.execute("ALTER TABLE categories ADD COLUMN gst_percentage REAL DEFAULT 0.0")
                    logger.info("  [OK] Added gst_percentage to categories")
                else:
                    logger.info("  [OK] gst_percentage column already exists in categories")

                # 2. Create gst_report_cache table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS gst_report_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        transaction_id INTEGER NOT NULL,
                        category_id INTEGER,
                        gst_percentage REAL NOT NULL DEFAULT 0.0,
                        transaction_amount REAL NOT NULL,
                        gst_amount REAL NOT NULL,
                        net_amount REAL NOT NULL,
                        calculation_date TEXT NOT NULL,
                        report_period TEXT,
                        FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
                        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
                    )
                """)
                logger.info("  [OK] Created gst_report_cache table")

                # 3. Create indexes
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_gst_cache_transaction "
                    "ON gst_report_cache(transaction_id)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_gst_cache_period "
                    "ON gst_report_cache(report_period)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_gst_cache_category "
                    "ON gst_report_cache(category_id)"
                )
                logger.info("  [OK] Created indexes")

                # 4. Create gst_rate_history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS gst_rate_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category_id INTEGER NOT NULL,
                        old_gst_percentage REAL NOT NULL,
                        new_gst_percentage REAL NOT NULL,
                        changed_by TEXT,
                        changed_date TEXT NOT NULL,
                        reason TEXT,
                        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
                    )
                """)
                logger.info("  [OK] Created gst_rate_history table")

                # 5. Create view
                cursor.execute("""
                    CREATE VIEW IF NOT EXISTS v_transaction_gst AS
                    SELECT
                        t.id AS transaction_id,
                        t.date,
                        t.description,
                        t.amount AS gross_amount,
                        t.type,
                        t.account_id,
                        c.id AS category_id,
                        c.name AS category_name,
                        c.type AS category_type,
                        COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
                        CASE
                            WHEN COALESCE(c.gst_percentage, 0.0) > 0
                            THEN ROUND(t.amount * (c.gst_percentage / (100.0 + c.gst_percentage)), 2)
                            ELSE 0.0
                        END AS gst_amount,
                        CASE
                            WHEN COALESCE(c.gst_percentage, 0.0) > 0
                            THEN ROUND(t.amount - (t.amount * (c.gst_percentage / (100.0 + c.gst_percentage))), 2)
                            ELSE t.amount
                        END AS net_amount
                    FROM transactions t
                    LEFT JOIN categories c ON t.category_id = c.id
                """)
                logger.info("  [OK] Created v_transaction_gst view")

                # 6. Create triggers
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_invalidate_gst_cache_transaction_update
                    AFTER UPDATE ON transactions
                    FOR EACH ROW
                    BEGIN
                        DELETE FROM gst_report_cache WHERE transaction_id = NEW.id;
                    END
                """)

                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_invalidate_gst_cache_transaction_delete
                    AFTER DELETE ON transactions
                    FOR EACH ROW
                    BEGIN
                        DELETE FROM gst_report_cache WHERE transaction_id = OLD.id;
                    END
                """)

                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS trg_invalidate_gst_cache_category_update
                    AFTER UPDATE OF gst_percentage ON categories
                    FOR EACH ROW
                    WHEN OLD.gst_percentage != NEW.gst_percentage
                    BEGIN
                        INSERT INTO gst_rate_history
                        (category_id, old_gst_percentage, new_gst_percentage, changed_date)
                        VALUES (NEW.id, OLD.gst_percentage, NEW.gst_percentage, datetime('now'));

                        DELETE FROM gst_report_cache WHERE category_id = NEW.id;
                    END
                """)
                logger.info("  [OK] Created triggers")

                conn.commit()
                logger.info(f"[SUCCESS] GST system migration completed successfully")
                return True

        except Exception as e:
            logger.error(f"[ERROR] Error migrating GST system: {e}")
            return False


def main():
    """Main function for running database migration"""
    print("Database Migration Utility")
    print("=" * 40)

    # Check all databases
    print("Checking database health...")
    excluded_files = ['users.db', 'settings.db']
    db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

    databases_with_issues = []
    for db_file in db_files:
        issues = DatabaseMigration.check_database_health(db_file)
        if issues:
            databases_with_issues.append((db_file, issues))
            print(f"\n❌ {db_file} has issues:")
            for issue in issues:
                print(f"   - {issue}")
        else:
            print(f"✅ {db_file} is healthy")

    if databases_with_issues:
        print(f"\nFound {len(databases_with_issues)} databases with issues")
        response = input("Do you want to migrate all databases? (y/n): ")

        if response.lower() == 'y':
            print("\nStarting migration...")
            if DatabaseMigration.migrate_all_company_databases():
                print("✅ All databases migrated successfully!")
            else:
                print("❌ Some databases failed to migrate")
        else:
            print("Migration cancelled")
    else:
        print("\n✅ All databases are healthy!")


if __name__ == "__main__":
    main()
