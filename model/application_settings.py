import json
import logging
import os
import sqlite3
from datetime import datetime

from model.base_model import BaseModel
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class ApplicationSettings(BaseModel):
    """Model for managing application-wide settings and preferences"""

    def __init__(self, db_path):
        super().__init__(db_path)
        self._table_name = "application_settings"
        self._create_tables()

    def table_name(self):
        return self._table_name

    def fields(self):
        return [
            'id', 'setting_key', 'setting_value', 'setting_type', 'category',
            'description', 'default_value', 'created_at', 'updated_at'
        ]

    def primary_key(self):
        return 'id'

    def _create_tables(self):
        """Create application settings tables"""
        # Create main settings table
        settings_query = '''
        CREATE TABLE IF NOT EXISTS application_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            setting_key TEXT UNIQUE NOT NULL,
            setting_value TEXT,
            setting_type TEXT NOT NULL DEFAULT 'string',
            category TEXT NOT NULL DEFAULT 'general',
            description TEXT,
            default_value TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''
        self.execute_query(settings_query)

        # Create user preferences table
        user_preferences_query = '''
        CREATE TABLE IF NOT EXISTS user_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            preference_key TEXT NOT NULL,
            preference_value TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, preference_key)
        )
        '''
        self.execute_query(user_preferences_query)

        # Create backup settings table
        backup_settings_query = '''
        CREATE TABLE IF NOT EXISTS backup_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            backup_enabled BOOLEAN DEFAULT 1,
            backup_frequency TEXT DEFAULT 'daily',
            backup_location TEXT,
            auto_backup_count INTEGER DEFAULT 7,
            last_backup_date TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''
        self.execute_query(backup_settings_query)

        # Initialize default settings
        self._initialize_default_settings()

    def _initialize_default_settings(self):
        """Initialize default application settings"""
        default_settings = [
            # Appearance Settings
            ('theme', 'litera', 'string', 'appearance', 'Application theme', 'litera'),
            ('font_family', 'Segoe UI', 'string', 'appearance', 'Default font family', 'Segoe UI'),
            ('font_size', '10', 'integer', 'appearance', 'Default font size', '10'),
            ('window_width', '1200', 'integer', 'appearance', 'Default window width', '1200'),
            ('window_height', '800', 'integer', 'appearance', 'Default window height', '800'),
            ('maximize_on_startup', 'false', 'boolean', 'appearance', 'Maximize window on startup', 'false'),
            ('toolbar_style', 'icons', 'string', 'appearance', 'Toolbar button style (icons or text)', 'icons'),

            # Regional Settings
            ('date_format', '%d/%m/%Y', 'string', 'regional', 'Date display format', '%d/%m/%Y'),
            ('time_format', '%H:%M:%S', 'string', 'regional', 'Time display format', '%H:%M:%S'),
            ('currency_symbol', '$', 'string', 'regional', 'Default currency symbol', '$'),
            ('currency_position', 'before', 'string', 'regional', 'Currency symbol position', 'before'),
            ('decimal_places', '2', 'integer', 'regional', 'Decimal places for currency', '2'),
            ('thousands_separator', ',', 'string', 'regional', 'Thousands separator', ','),
            ('decimal_separator', '.', 'string', 'regional', 'Decimal separator', '.'),
            ('language', 'en', 'string', 'regional', 'Application language', 'en'),
            ('base_currency', 'NZD', 'string', 'regional', 'Base currency for reporting', 'NZD'),
            ('auto_update_rates', 'true', 'boolean', 'regional', 'Auto-update exchange rates', 'true'),

            # Behavior Settings
            ('auto_save', 'true', 'boolean', 'behavior', 'Auto-save forms', 'true'),
            ('confirm_delete', 'true', 'boolean', 'behavior', 'Confirm before deleting', 'true'),
            ('show_tooltips', 'true', 'boolean', 'behavior', 'Show tooltips', 'true'),
            ('remember_window_position', 'true', 'boolean', 'behavior', 'Remember window position', 'true'),
            ('startup_company', '', 'string', 'behavior', 'Default company to open', ''),
            ('recent_files_count', '10', 'integer', 'behavior', 'Number of recent files to remember', '10'),

            # Data Settings
            ('default_account_type', 'Checking Account', 'string', 'data', 'Default account type', 'Checking Account'),
            ('default_transaction_type', 'Expense', 'string', 'data', 'Default transaction type', 'Expense'),
            ('fiscal_year_start', '01-01', 'string', 'data', 'Fiscal year start (MM-DD)', '01-01'),
            ('enable_categories', 'true', 'boolean', 'data', 'Enable transaction categories', 'true'),
            ('enable_projects', 'true', 'boolean', 'data', 'Enable project tracking', 'true'),

            # Security Settings
            ('session_timeout', '30', 'integer', 'security', 'Session timeout in minutes', '30'),
            ('password_min_length', '6', 'integer', 'security', 'Minimum password length', '6'),
            ('require_password_change', 'false', 'boolean', 'security', 'Require periodic password change', 'false'),
            ('enable_audit_log', 'true', 'boolean', 'security', 'Enable audit logging', 'true'),

            # Backup Settings
            ('backup_enabled', 'true', 'boolean', 'backup', 'Enable automatic backups', 'true'),
            ('backup_frequency', 'daily', 'string', 'backup', 'Backup frequency', 'daily'),
            ('backup_location', './backups', 'string', 'backup', 'Backup location', './backups'),
            ('backup_retention_days', '30', 'integer', 'backup', 'Backup retention in days', '30'),

            # Company Management Settings
            ('company_deletion_grace_period', '30', 'integer', 'company', 'Company deletion grace period in days', '30'),
        ]

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                for setting_key, default_value, setting_type, category, description, _ in default_settings:
                    # Check if setting already exists
                    cursor.execute('SELECT id FROM application_settings WHERE setting_key = ?', (setting_key,))
                    if not cursor.fetchone():
                        cursor.execute('''
                            INSERT INTO application_settings
                            (setting_key, setting_value, setting_type, category, description, default_value)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (setting_key, default_value, setting_type, category, description, default_value))

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error initializing default settings: {e}")

    def get_setting(self, setting_key, default_value=None):
        """Get a specific setting value"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT setting_value, setting_type FROM application_settings
                    WHERE setting_key = ?
                ''', (setting_key,))

                result = cursor.fetchone()

            if result:
                value, setting_type = result
                return self._convert_setting_value(value, setting_type)

            return default_value

        except sqlite3.Error as e:
            logger.error(f"Error getting setting {setting_key}: {e}")
            return default_value

    def set_setting(self, setting_key, setting_value, setting_type='string'):
        """Set a specific setting value"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Convert value to string for storage
                value_str = str(setting_value)

                cursor.execute('''
                    INSERT OR REPLACE INTO application_settings
                    (setting_key, setting_value, setting_type, updated_at)
                    VALUES (?, ?, ?, ?)
                ''', (setting_key, value_str, setting_type, datetime.now()))

                conn.commit()
            return True

        except sqlite3.Error as e:
            logger.error(f"Error setting {setting_key}: {e}")
            return False

    def get_settings_by_category(self, category):
        """Get all settings for a specific category"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT setting_key, setting_value, setting_type, description, default_value
                    FROM application_settings
                    WHERE category = ?
                    ORDER BY setting_key
                ''', (category,))

                settings = {}
                for row in cursor.fetchall():
                    key, value, setting_type, description, default_value = row
                    settings[key] = {
                        'value': self._convert_setting_value(value, setting_type),
                        'type': setting_type,
                        'description': description,
                        'default': self._convert_setting_value(default_value, setting_type)
                    }

            return settings

        except sqlite3.Error as e:
            logger.error(f"Error getting settings for category {category}: {e}")
            return {}

    def get_all_settings(self):
        """Get all application settings grouped by category"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT category, setting_key, setting_value, setting_type, description, default_value
                    FROM application_settings
                    ORDER BY category, setting_key
                ''')

                settings = {}
                for row in cursor.fetchall():
                    category, key, value, setting_type, description, default_value = row

                    if category not in settings:
                        settings[category] = {}

                    settings[category][key] = {
                        'value': self._convert_setting_value(value, setting_type),
                        'type': setting_type,
                        'description': description,
                        'default': self._convert_setting_value(default_value, setting_type)
                    }

            return settings

        except sqlite3.Error as e:
            logger.error(f"Error getting all settings: {e}")
            return {}

    def reset_to_defaults(self, category=None):
        """Reset settings to default values"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                if category:
                    cursor.execute('''
                        UPDATE application_settings
                        SET setting_value = default_value, updated_at = ?
                        WHERE category = ?
                    ''', (datetime.now(), category))
                else:
                    cursor.execute('''
                        UPDATE application_settings
                        SET setting_value = default_value, updated_at = ?
                    ''', (datetime.now(),))

                conn.commit()
            return True

        except sqlite3.Error as e:
            logger.error(f"Error resetting settings: {e}")
            return False

    def export_settings(self, file_path):
        """Export settings to a JSON file"""
        try:
            settings = self.get_all_settings()

            # Convert to exportable format
            export_data = {
                'export_date': datetime.now().isoformat(),
                'settings': settings
            }

            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

            return True

        except Exception as e:
            logger.error(f"Error exporting settings: {e}")
            return False

    def import_settings(self, file_path):
        """Import settings from a JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)

            settings = import_data.get('settings', {})

            for category, category_settings in settings.items():
                for key, setting_info in category_settings.items():
                    self.set_setting(key, setting_info['value'], setting_info['type'])

            return True

        except Exception as e:
            logger.error(f"Error importing settings: {e}")
            return False

    def _convert_setting_value(self, value, setting_type):
        """Convert string value to appropriate type"""
        if value is None:
            return None

        try:
            if setting_type == 'boolean':
                return value.lower() in ('true', '1', 'yes', 'on')
            elif setting_type == 'integer':
                return int(value)
            elif setting_type == 'float':
                return float(value)
            elif setting_type == 'json':
                return json.loads(value)
            else:  # string
                return str(value)
        except (ValueError, json.JSONDecodeError):
            return value

    def get_available_themes(self):
        """Get list of available themes"""
        return [
            'litera', 'cosmo', 'flatly', 'journal', 'lumen', 'minty',
            'pulse', 'sandstone', 'united', 'yeti', 'morph', 'simplex',
            'cerculean', 'solar', 'superhero', 'darkly', 'cyborg', 'vapor'
        ]

    def get_available_languages(self):
        """Get list of available languages"""
        return {
            'en': 'English',
            'es': 'Español',
            'fr': 'Français',
            'de': 'Deutsch',
            'it': 'Italiano',
            'pt': 'Português',
            'zh': '中文',
            'ja': '日本語'
        }

    def get_date_formats(self):
        """Get list of available date formats"""
        return {
            '%Y-%m-%d': '2025-01-28 (ISO)',
            '%d/%m/%Y': '28/01/2025 (DD/MM/YYYY)',
            '%m/%d/%Y': '01/28/2025 (MM/DD/YYYY)',
            '%d-%m-%Y': '28-01-2025 (DD-MM-YYYY)',
            '%B %d, %Y': 'January 28, 2025',
            '%d %B %Y': '28 January 2025'
        }


class SettingsManager:
    """Singleton class to manage application settings throughout the app"""

    _instance = None
    _settings_model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SettingsManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if self._settings_model is None:
            try:
                from utils.app_initialization import get_data_path
                db_path = get_data_path("settings.db")
            except ImportError:
                db_path = "settings.db"
            self._settings_model = ApplicationSettings(db_path)

    def get(self, key, default=None):
        """Get a setting value"""
        return self._settings_model.get_setting(key, default)

    def set(self, key, value, setting_type='string'):
        """Set a setting value"""
        return self._settings_model.set_setting(key, value, setting_type)

    def get_theme(self):
        """Get current theme"""
        return self.get('theme', 'litera')

    def get_font_family(self):
        """Get current font family"""
        return self.get('font_family', 'Segoe UI')

    def get_font_size(self):
        """Get current font size"""
        return self.get('font_size', 10)

    # Map human-readable date format labels to strftime patterns
    _DATE_FORMAT_MAP = {
        'DD/MM/YYYY': '%d/%m/%Y',
        'MM/DD/YYYY': '%m/%d/%Y',
        'YYYY-MM-DD': '%Y-%m-%d',
        'DD-MM-YYYY': '%d-%m-%Y',
    }

    def get_date_format(self):
        """Get current date format as a strftime pattern"""
        raw = self.get('date_format', '%d/%m/%Y')
        # If it's a human-readable label, convert to strftime
        return self._DATE_FORMAT_MAP.get(raw, raw)

    def get_currency_symbol(self):
        """Get current currency symbol"""
        return self.get('currency_symbol', '$')

    def get_decimal_places(self):
        """Get number of decimal places for currency"""
        return self.get('decimal_places', 2)

    def format_currency(self, amount):
        """Format amount as currency using current settings"""
        symbol = self.get_currency_symbol()
        places = self.get_decimal_places()
        position = self.get('currency_position', 'before')

        formatted_amount = f"{amount:,.{places}f}"

        if position == 'before':
            return f"{symbol}{formatted_amount}"
        else:
            return f"{formatted_amount}{symbol}"

    def format_date(self, date_obj):
        """Format date using current date format setting"""
        date_format = self.get_date_format()
        return date_obj.strftime(date_format)

    def should_auto_save(self):
        """Check if auto-save is enabled"""
        return self.get('auto_save', True)

    def should_confirm_delete(self):
        """Check if delete confirmation is enabled"""
        return self.get('confirm_delete', True)

    def should_show_tooltips(self):
        """Check if tooltips should be shown"""
        return self.get('show_tooltips', True)

    def get_window_size(self):
        """Get default window size"""
        width = self.get('window_width', 1200)
        height = self.get('window_height', 800)
        return width, height

    def should_maximize_on_startup(self):
        """Check if window should be maximized on startup"""
        return self.get('maximize_on_startup', False)

    def get_toolbar_style(self):
        """Get toolbar button style (icons or text)"""
        return self.get('toolbar_style', 'icons')

    def get_default_currency(self):
        """Get default currency code for new companies"""
        return self.get('base_currency', 'NZD')

    def get_session_timeout(self):
        """Get session timeout in minutes (integer).
        Handles both integer values and human-readable strings like '30 minutes', '1 hour'.
        """
        raw = self.get('session_timeout', 30)
        if isinstance(raw, int):
            return raw
        # Parse human-readable strings
        raw_str = str(raw).strip().lower()
        try:
            return int(raw_str)
        except ValueError:
            pass
        if 'hour' in raw_str:
            try:
                return int(raw_str.split()[0]) * 60
            except (ValueError, IndexError):
                return 60
        if 'minute' in raw_str:
            try:
                return int(raw_str.split()[0])
            except (ValueError, IndexError):
                return 30
        return 30

    def get_password_min_length(self):
        """Get minimum password length"""
        return self.get('password_min_length', 6)

    def is_audit_log_enabled(self):
        """Check if audit logging is enabled"""
        return self.get('enable_audit_log', True)

    def get_fiscal_year_start(self):
        """Get fiscal year start as MM-DD string"""
        return self.get('fiscal_year_start', '04-01')

    def get_financial_year_start_month(self):
        """Get financial year start month (1=Jan, 4=Apr NZ/AU, 7=Jul AU alternate)."""
        fy_str = self.get_fiscal_year_start()
        try:
            return int(fy_str.split('-')[0])
        except (ValueError, IndexError):
            return 4

    def get_financial_year_dates(self, target_date=None):
        """Return (date_from, date_to) strings for the Financial Year containing target_date."""
        if target_date is None:
            target_date = datetime.now().date()
        elif isinstance(target_date, datetime):
            target_date = target_date.date()

        start_month = self.get_financial_year_start_month()
        year = target_date.year

        if target_date.month < start_month:
            fy_start_year = year - 1
        else:
            fy_start_year = year

        fy_end_year = fy_start_year + 1
        start_dt = datetime(fy_start_year, start_month, 1)

        # End of FY is day before start of next FY
        if start_month == 1:
            end_dt = datetime(fy_start_year, 12, 31)
        else:
            end_month = start_month - 1
            # Last day of end_month in fy_end_year
            import calendar
            last_day = calendar.monthrange(fy_end_year, end_month)[1]
            end_dt = datetime(fy_end_year, end_month, last_day)

        return start_dt.strftime('%Y-%m-%d'), end_dt.strftime('%Y-%m-%d')

    def get_default_account_type(self):
        """Get default account type for new accounts"""
        return self.get('default_account_type', 'Checking Account')

    def get_default_transaction_type(self):
        """Get default transaction type"""
        return self.get('default_transaction_type', 'Expense')

    def get_window_geometry(self):
        """Get saved window geometry string (e.g. '1200x800+100+50')"""
        return self.get('window_geometry', None)

    def save_window_geometry(self, geometry_string):
        """Save window geometry string for restoration on next launch"""
        return self.set('window_geometry', geometry_string, 'string')

    def get_backup_settings(self):
        """Get backup settings"""
        return {
            'enabled': self.get('backup_enabled', True),
            'frequency': self.get('backup_frequency', 'daily'),
            'location': self.get('backup_location', './backups'),
            'retention_days': self.get('backup_retention_days', 30)
        }
