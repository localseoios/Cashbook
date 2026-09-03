"""
Application initialization utilities for ensuring proper setup of databases and resources
"""
import logging
import os
import sys
import sqlite3
from datetime import datetime

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)

def get_resource_path(relative_path):
    """Get absolute path to bundled resource, works for dev and for PyInstaller.
    Use this for read-only assets bundled into the EXE (icons, templates, etc).
    """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


def get_app_directory():
    """Get the directory where the application lives (writable).
    For frozen EXE: the directory containing the EXE.
    For development: the current working directory.
    Use this for databases, logs, user-created files.
    """
    if getattr(sys, 'frozen', False):
        # Frozen EXE — use the directory containing the executable
        return os.path.dirname(sys.executable)
    return os.path.abspath(".")


def get_data_path(relative_path):
    """Get absolute path for a writable data file (databases, logs, etc).
    Resolves relative to the EXE directory in frozen mode, or CWD in dev mode.
    """
    return os.path.join(get_app_directory(), relative_path)

def ensure_database_tables(db_path):
    """Ensure all required tables exist in the database"""
    try:
        with get_db_connection(db_path) as (conn, cursor):
            # Enable foreign keys

            # Create bank_format_templates table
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
                    created_date TEXT NOT NULL
                )
            ''')

            # Create categories table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL
                )
            ''')

            # Create transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY,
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

            # Create bank_import_sessions table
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

            # Create bank_statement_imports table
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

            conn.commit()
            return True

    except sqlite3.Error as e:
        logger.error(f"Error ensuring database tables: {e}")
        return False

def initialize_default_bank_templates(db_path):
    """Initialize default bank format templates"""
    try:
        with get_db_connection(db_path) as (conn, cursor):
            # Check if templates already exist
            cursor.execute("SELECT COUNT(*) FROM bank_format_templates")
            if cursor.fetchone()[0] > 0:
                return True  # Templates already exist

            default_templates = [
                {
                    'name': 'ANZ CSV Standard',
                    'bank_name': 'ANZ',
                    'file_type': 'CSV',
                    'field_mapping': '{"date": 0, "description": 1, "amount": 2, "balance": 3}',
                    'date_format': '%d/%m/%Y',
                    'delimiter': ',',
                    'has_header': 1,
                    'skip_lines': 0
                },
                {
                    'name': 'ASB CSV Standard',
                    'bank_name': 'ASB',
                    'file_type': 'CSV',
                    'field_mapping': '{"date": 0, "description": 1, "amount": 2, "type": 3, "balance": 4}',
                    'date_format': '%d/%m/%Y',
                    'delimiter': ',',
                    'has_header': 1,
                    'skip_lines': 1
                },
                {
                    'name': 'Westpac CSV Standard',
                    'bank_name': 'Westpac',
                    'file_type': 'CSV',
                    'field_mapping': '{"date": 0, "description": 1, "debit": 2, "credit": 3, "balance": 4}',
                    'date_format': '%d/%m/%Y',
                    'delimiter': ',',
                    'has_header': 1,
                    'skip_lines': 0
                },
                {
                    'name': 'BNZ CSV Standard',
                    'bank_name': 'BNZ',
                    'file_type': 'CSV',
                    'field_mapping': '{"date": 0, "description": 1, "amount": 2, "balance": 3, "reference": 4}',
                    'date_format': '%d/%m/%Y',
                    'delimiter': ',',
                    'has_header': 1,
                    'skip_lines': 0
                }
            ]

            current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            for template in default_templates:
                cursor.execute('''
                    INSERT INTO bank_format_templates
                    (name, bank_name, file_type, field_mapping, date_format, delimiter,
                     has_header, skip_lines, created_date, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (template['name'], template['bank_name'], template['file_type'],
                      template['field_mapping'], template['date_format'], template['delimiter'],
                      template['has_header'], template['skip_lines'], current_date, 1))

            conn.commit()
            return True

    except sqlite3.Error as e:
        logger.error(f"Error initializing default bank templates: {e}")
        return False

def safely_set_locale():
    """Safely configure LC_TIME/LC_ALL locale with fallbacks to avoid crashes."""
    import locale
    for loc in ("", "en_US.UTF-8", "en_US", "C"):
        try:
            locale.setlocale(locale.LC_TIME, loc)
            logger.info(f"Locale set successfully: '{loc}'")
            return loc
        except (locale.Error, ValueError) as e:
            logger.debug(f"Locale '{loc}' not supported: {e}")
    return "C"


def initialize_application():
    """Initialize the application with all required setup"""
    logger.info("Initializing Cashbook application...")

    # Set locale safely
    safely_set_locale()

    # Ensure users database exists and has required tables
    users_db = "users.db"
    if ensure_database_tables(users_db):
        logger.info("Users database initialized successfully")
    else:
        logger.warning("Warning: Failed to initialize users database")

    # Ensure settings database exists
    settings_db = "settings.db"
    if ensure_database_tables(settings_db):
        logger.info("Settings database initialized successfully")
        # Initialize default bank templates in settings database
        if initialize_default_bank_templates(settings_db):
            logger.info("Default bank templates initialized successfully")
    else:
        logger.warning("Warning: Failed to initialize settings database")

    logger.info("Application initialization complete")
    return True
