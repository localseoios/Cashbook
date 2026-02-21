"""
Currency Management System for Cashbook Application
Handles currency operations, formatting, and database management
"""

import os
import sqlite3
import json
from typing import Dict, List, Optional, Tuple
from decimal import Decimal


class CurrencyManager:
    """Manages currency operations and database interactions"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            try:
                from utils.app_initialization import get_data_path
                db_path = get_data_path("settings.db")
            except ImportError:
                db_path = "settings.db"
        self.db_path = db_path
        self._migrate_from_admin_settings_db()
        self.init_currency_database()
        self.load_default_currencies()

    def _migrate_from_admin_settings_db(self):
        """One-time migration: copy currencies from admin_settings.db into settings.db"""
        try:
            from utils.app_initialization import get_data_path
            old_db = get_data_path("admin_settings.db")
        except ImportError:
            old_db = "admin_settings.db"

        if not os.path.exists(old_db):
            return

        try:
            # Check if settings.db already has currencies
            conn = sqlite3.connect(self.db_path, timeout=10)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='currencies'")
            has_table = cursor.fetchone()
            if has_table:
                cursor.execute("SELECT COUNT(*) FROM currencies")
                if cursor.fetchone()[0] > 0:
                    conn.close()
                    return  # Already migrated
            conn.close()

            # Copy currencies from old DB
            old_conn = sqlite3.connect(old_db, timeout=10)
            old_cursor = old_conn.cursor()
            old_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='currencies'")
            if not old_cursor.fetchone():
                old_conn.close()
                return

            old_cursor.execute("SELECT * FROM currencies")
            rows = old_cursor.fetchall()
            old_cursor.execute("PRAGMA table_info(currencies)")
            columns = [col[1] for col in old_cursor.fetchall()]
            old_conn.close()

            if rows:
                # Ensure table exists in settings.db
                self.init_currency_database()
                conn = sqlite3.connect(self.db_path, timeout=10)
                cursor = conn.cursor()
                placeholders = ','.join(['?'] * len(columns))
                col_names = ','.join(columns)
                for row in rows:
                    try:
                        cursor.execute(f"INSERT OR IGNORE INTO currencies ({col_names}) VALUES ({placeholders})", row)
                    except sqlite3.Error:
                        pass
                conn.commit()
                conn.close()
                print(f"Migrated {len(rows)} currencies from admin_settings.db to settings.db")

        except Exception as e:
            print(f"Currency migration note: {e}")
    
    def init_currency_database(self):
        """Initialize currency management tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create currencies table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS currencies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                decimal_places INTEGER DEFAULT 2,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create currency exchange rates table (for future use)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS currency_exchange_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_currency_code TEXT NOT NULL,
                to_currency_code TEXT NOT NULL,
                rate DECIMAL(15,6) NOT NULL,
                date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (from_currency_code) REFERENCES currencies(code),
                FOREIGN KEY (to_currency_code) REFERENCES currencies(code),
                UNIQUE(from_currency_code, to_currency_code, date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def load_default_currencies(self):
        """Load default currencies if none exist"""
        if not self.get_all_currencies():
            default_currencies = [
                ('USD', 'US Dollar', '$', 2),
                ('EUR', 'Euro', '€', 2),
                ('GBP', 'British Pound', '£', 2),
                ('JPY', 'Japanese Yen', '¥', 0),
                ('CAD', 'Canadian Dollar', 'C$', 2),
                ('AUD', 'Australian Dollar', 'A$', 2),
                ('CHF', 'Swiss Franc', 'CHF', 2),
                ('CNY', 'Chinese Yuan', '¥', 2),
                ('INR', 'Indian Rupee', '₹', 2),
                ('LKR', 'Sri Lankan Rupee', 'Rs', 2),
                ('SGD', 'Singapore Dollar', 'S$', 2),
                ('HKD', 'Hong Kong Dollar', 'HK$', 2),
                ('NZD', 'New Zealand Dollar', 'NZ$', 2),
                ('SEK', 'Swedish Krona', 'kr', 2),
                ('NOK', 'Norwegian Krone', 'kr', 2),
                ('DKK', 'Danish Krone', 'kr', 2),
                ('PLN', 'Polish Zloty', 'zł', 2),
                ('CZK', 'Czech Koruna', 'Kč', 2),
                ('HUF', 'Hungarian Forint', 'Ft', 0),
                ('RUB', 'Russian Ruble', '₽', 2),
                ('BRL', 'Brazilian Real', 'R$', 2),
                ('MXN', 'Mexican Peso', '$', 2),
                ('ZAR', 'South African Rand', 'R', 2),
                ('KRW', 'South Korean Won', '₩', 0),
                ('THB', 'Thai Baht', '฿', 2),
                ('MYR', 'Malaysian Ringgit', 'RM', 2),
                ('IDR', 'Indonesian Rupiah', 'Rp', 0),
                ('PHP', 'Philippine Peso', '₱', 2),
                ('VND', 'Vietnamese Dong', '₫', 0),
                ('TRY', 'Turkish Lira', '₺', 2),
                ('AED', 'UAE Dirham', 'د.إ', 2),
                ('SAR', 'Saudi Riyal', '﷼', 2),
                ('EGP', 'Egyptian Pound', '£', 2),
                ('ILS', 'Israeli Shekel', '₪', 2),
                ('QAR', 'Qatari Riyal', '﷼', 2),
                ('KWD', 'Kuwaiti Dinar', 'د.ك', 3),
                ('BHD', 'Bahraini Dinar', '.د.ب', 3),
                ('OMR', 'Omani Rial', '﷼', 3),
                ('JOD', 'Jordanian Dinar', 'د.ا', 3),
                ('LBP', 'Lebanese Pound', '£', 2)
            ]
            
            for code, name, symbol, decimal_places in default_currencies:
                self.add_currency(code, name, symbol, decimal_places)
    
    def add_currency(self, code: str, name: str, symbol: str, decimal_places: int = 2) -> bool:
        """Add a new currency"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO currencies (code, name, symbol, decimal_places)
                VALUES (?, ?, ?, ?)
            ''', (code.upper(), name, symbol, decimal_places))
            
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False  # Currency already exists
        except Exception as e:
            print(f"Error adding currency: {e}")
            return False
    
    def update_currency(self, currency_id: int, code: str, name: str, symbol: str, decimal_places: int) -> bool:
        """Update an existing currency"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE currencies 
                SET code = ?, name = ?, symbol = ?, decimal_places = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (code.upper(), name, symbol, decimal_places, currency_id))
            
            conn.commit()
            conn.close()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating currency: {e}")
            return False
    
    def delete_currency(self, currency_id: int) -> bool:
        """Delete a currency (soft delete by setting is_active = 0)"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE currencies 
                SET is_active = 0, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (currency_id,))
            
            conn.commit()
            conn.close()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Error deleting currency: {e}")
            return False
    
    def get_all_currencies(self, active_only: bool = True) -> List[Dict]:
        """Get all currencies"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = '''
                SELECT id, code, name, symbol, decimal_places, is_active, created_at, updated_at
                FROM currencies
            '''
            
            if active_only:
                query += ' WHERE is_active = 1'
            
            query += ' ORDER BY code'
            
            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'id': row[0],
                    'code': row[1],
                    'name': row[2],
                    'symbol': row[3],
                    'decimal_places': row[4],
                    'is_active': bool(row[5]),
                    'created_at': row[6],
                    'updated_at': row[7]
                }
                for row in rows
            ]
        except Exception as e:
            print(f"Error getting currencies: {e}")
            return []
    
    def get_currency_by_code(self, code: str) -> Optional[Dict]:
        """Get currency by code"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, code, name, symbol, decimal_places, is_active, created_at, updated_at
                FROM currencies
                WHERE code = ? AND is_active = 1
            ''', (code.upper(),))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'id': row[0],
                    'code': row[1],
                    'name': row[2],
                    'symbol': row[3],
                    'decimal_places': row[4],
                    'is_active': bool(row[5]),
                    'created_at': row[6],
                    'updated_at': row[7]
                }
            return None
        except Exception as e:
            print(f"Error getting currency by code: {e}")
            return None
    
    def get_currency_by_id(self, currency_id: int) -> Optional[Dict]:
        """Get currency by ID"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, code, name, symbol, decimal_places, is_active, created_at, updated_at
                FROM currencies
                WHERE id = ?
            ''', (currency_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'id': row[0],
                    'code': row[1],
                    'name': row[2],
                    'symbol': row[3],
                    'decimal_places': row[4],
                    'is_active': bool(row[5]),
                    'created_at': row[6],
                    'updated_at': row[7]
                }
            return None
        except Exception as e:
            print(f"Error getting currency by ID: {e}")
            return None
    
    def format_amount(self, amount: float, currency_code: str = 'USD', show_symbol: bool = True) -> str:
        """Format amount with currency symbol and proper decimal places"""
        try:
            currency = self.get_currency_by_code(currency_code)
            if not currency:
                currency = self.get_currency_by_code('NZD')  # Fallback to NZD
            
            decimal_places = currency['decimal_places']
            symbol = currency['symbol']
            
            # Format the amount with proper decimal places
            if decimal_places == 0:
                formatted_amount = f"{amount:,.0f}"
            else:
                formatted_amount = f"{amount:,.{decimal_places}f}"
            
            if show_symbol:
                return f"{symbol} {formatted_amount}"
            else:
                return formatted_amount
                
        except Exception as e:
            print(f"Error formatting amount: {e}")
            return f"${amount:,.2f}"  # Fallback formatting
    
    def get_currency_choices(self) -> List[Tuple[str, str]]:
        """Get currency choices for dropdowns (code, display_name)"""
        currencies = self.get_all_currencies()
        return [(curr['code'], f"{curr['code']} - {curr['name']} ({curr['symbol']})") for curr in currencies]


class CurrencyService:
    """Service class for currency operations throughout the application"""
    
    def __init__(self):
        self.currency_manager = CurrencyManager()
        self._company_currencies = {}  # Cache for company currencies
    
    def get_company_currency(self, company_db_path: str) -> str:
        """Get the currency code for a specific company"""
        if company_db_path in self._company_currencies:
            return self._company_currencies[company_db_path]
        
        try:
            conn = sqlite3.connect(company_db_path)
            cursor = conn.cursor()
            
            # Check if currency_code exists in metadata table
            cursor.execute("SELECT value FROM metadata WHERE key = 'currency_code' LIMIT 1")
            result = cursor.fetchone()
            if result:
                currency_code = result[0]
            else:
                # Set default currency if not found
                currency_code = 'NZD'
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES ('currency_code', ?)", (currency_code,))
                conn.commit()
            
            conn.close()
            
            # Cache the result
            self._company_currencies[company_db_path] = currency_code
            return currency_code
            
        except Exception as e:
            print(f"Error getting company currency: {e}")
            return 'NZD'  # Default fallback
    
    def set_company_currency(self, company_db_path: str, currency_code: str) -> bool:
        """Set the currency for a specific company

        Uses proper connection handling with timeout and immediate transaction
        to avoid database lock issues in concurrent scenarios.
        """
        conn = None
        try:
            # Use timeout to wait for locks and enable WAL mode for better concurrency
            conn = sqlite3.connect(company_db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            cursor = conn.cursor()

            # Update or insert currency setting in metadata table
            cursor.execute('''
                INSERT OR REPLACE INTO metadata (key, value)
                VALUES ('currency_code', ?)
            ''', (currency_code,))

            conn.commit()

            # Update cache
            self._company_currencies[company_db_path] = currency_code
            return True

        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower():
                print(f"Database locked while setting currency, will retry on next access: {e}")
                # Still update cache so it's used for display
                self._company_currencies[company_db_path] = currency_code
                return False
            print(f"Error setting company currency: {e}")
            return False
        except Exception as e:
            print(f"Error setting company currency: {e}")
            return False
        finally:
            if conn:
                conn.close()
    
    def format_company_amount(self, amount: float, company_db_path: str, show_symbol: bool = True) -> str:
        """Format amount using company's currency"""
        currency_code = self.get_company_currency(company_db_path)
        return self.currency_manager.format_amount(amount, currency_code, show_symbol)
    
    def get_company_currency_symbol(self, company_db_path: str) -> str:
        """Get currency symbol for a company"""
        currency_code = self.get_company_currency(company_db_path)
        currency = self.currency_manager.get_currency_by_code(currency_code)
        return currency['symbol'] if currency else '$'
    
    def clear_cache(self):
        """Clear the currency cache"""
        self._company_currencies.clear()


# Global currency service instance
currency_service = CurrencyService()
