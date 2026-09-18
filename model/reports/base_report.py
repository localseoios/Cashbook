"""
Base Report Classes with Standard Formatting
Provides common formatting utilities for all standard reports
Refactored with improved architecture
"""
import os
from typing import Dict, List, Optional, Generator
from abc import ABC, abstractmethod

from model.reports.db_manager import get_db_manager
from model.reports.cache_manager import get_cache_manager, ReportCacheManager
from model.reports.formatters import (
    ReportFormatter, GSTCalculator,
    format_currency, format_date, format_percentage, format_gst_rate
)


class BaseReport(ABC):
    """
    Abstract base class for all reports.

    Features:
    - Database connection management via context manager
    - Smart caching with version and data-hash invalidation
    - Unified formatting utilities
    - Support for large dataset pagination
    """

    # Class-level configuration
    CHUNK_SIZE = 1000  # For paginated queries

    def __init__(self, db_path: str, report_name: str, description: str = ""):
        """
        Initialize base report.

        Args:
            db_path: Path to SQLite database
            report_name: Display name for the report
            description: Optional description
        """
        self.db_path = db_path
        self.report_name = report_name
        self.description = description
        self.parameters = {}
        self.results = None
        self.created_at = None

        # Initialize managers
        self._db_manager = get_db_manager(db_path)
        cache_dir = os.path.join(os.path.dirname(db_path), "reports", "cache")
        self._cache_manager = (get_cache_manager(cache_dir) or
                               ReportCacheManager(cache_dir))

    def set_parameter(self, name: str, value) -> None:
        """Set a report parameter"""
        self.parameters[name] = value

    def get_parameter(self, name: str, default=None):
        """Get a report parameter"""
        return self.parameters.get(name, default)

    @abstractmethod
    def generate(self) -> Dict:
        """Generate the report - must be implemented by subclasses"""
        pass

    def get_results(self) -> Optional[Dict]:
        """Get the report results"""
        return self.results

    def _get_cache_key(self) -> str:
        """Generate cache key including data hash"""
        data_hash = self._get_data_hash()
        return self._cache_manager.get_cache_key(
            self.report_name,
            self.parameters,
            data_hash
        )

    def _get_data_hash(self) -> Optional[str]:
        """
        Get hash of underlying data for cache invalidation.
        Override in subclasses if needed.
        """
        date_from = self.parameters.get('date_from')
        date_to = self.parameters.get('date_to')
        account_id = self.parameters.get('account_id')

        if date_from and date_to:
            return self._db_manager.get_data_hash(
                date_from, date_to, account_id
            )
        return None

    def save_to_cache(self) -> bool:
        """Save report results to cache"""
        if not self.results:
            return False

        cache_key = self._get_cache_key()
        return self._cache_manager.save(
            cache_key,
            self.report_name,
            self.parameters,
            self.results,
            self._get_data_hash()
        )

    def load_from_cache(self) -> bool:
        """Load report results from cache"""
        cache_key = self._get_cache_key()
        current_hash = self._get_data_hash()

        results = self._cache_manager.get_results(cache_key, current_hash)
        if results:
            self.results = results
            return True
        return False

    def clear_cache(self) -> bool:
        """Clear cache for this report"""
        cache_key = self._get_cache_key()
        return self._cache_manager.delete(cache_key)

    # Formatting methods (delegate to ReportFormatter)
    def format_currency(self, amount: float) -> str:
        return format_currency(amount)

    def format_percentage(self, value: float) -> str:
        return format_percentage(value)

    def format_date(self, date_str: str) -> str:
        return format_date(date_str)

    def format_gst_rate(self, gst_percentage: float) -> str:
        return format_gst_rate(gst_percentage)

    def export_to_csv(self, file_path: str) -> bool:
        """Export report results to CSV."""
        if not self.results:
            return False
        try:
            import csv
            import logging
            _log = logging.getLogger(__name__)

            data = self.results
            # Handle dict results (e.g., {'sections': [...], 'summary': {...}})
            if isinstance(data, dict):
                # P&L special case: combine income and expense with type column
                if 'income' in data and 'expense' in data:
                    combined = []
                    for item in (data.get('income') or []):
                        row = dict(item) if isinstance(item, dict) else {'value': item}
                        row['type'] = 'income'
                        combined.append(row)
                    for item in (data.get('expense') or []):
                        row = dict(item) if isinstance(item, dict) else {'value': item}
                        row['type'] = 'expense'
                        combined.append(row)
                    if combined:
                        data = combined
                    else:
                        data = self.results

                # Try to find a list of rows in common keys
                if isinstance(data, dict):
                    for key in ('transactions', 'items', 'rows', 'data', 'sections',
                                'income', 'expense', 'categories', 'accounts'):
                        if key in data and isinstance(data[key], list):
                            data = data[key]
                            break
                    else:
                        # Fallback: try to build a flat table from any list values
                        for key, val in data.items():
                            if isinstance(val, list) and len(val) > 0:
                                data = val
                                break
                        else:
                            # Flatten dict to single-row CSV
                            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                                writer = csv.writer(f)
                                writer.writerow(data.keys())
                                writer.writerow(data.values())
                            return True

            if isinstance(data, list) and len(data) > 0:
                if isinstance(data[0], dict):
                    headers = list(data[0].keys())
                    with open(file_path, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.DictWriter(f, fieldnames=headers)
                        writer.writeheader()
                        writer.writerows(data)
                    return True
            return False
        except Exception as e:
            import logging
            logging.getLogger(__name__).exception("CSV export failed")
            return False

    def export_to_excel(self, file_path: str) -> bool:
        """Export report results to Excel."""
        if not self.results:
            return False
        try:
            import pandas as pd

            data = self.results
            # Handle dict results
            if isinstance(data, dict):
                # P&L special case: combine income and expense with type column
                if 'income' in data and 'expense' in data:
                    combined = []
                    for item in (data.get('income') or []):
                        row = dict(item) if isinstance(item, dict) else {'value': item}
                        row['type'] = 'income'
                        combined.append(row)
                    for item in (data.get('expense') or []):
                        row = dict(item) if isinstance(item, dict) else {'value': item}
                        row['type'] = 'expense'
                        combined.append(row)
                    if combined:
                        data = combined
                    else:
                        data = self.results

                if isinstance(data, dict):
                    for key in ('transactions', 'items', 'rows', 'data', 'sections',
                                'income', 'expense', 'categories', 'accounts'):
                        if key in data and isinstance(data[key], list):
                            data = data[key]
                            break
                    else:
                        # Fallback: try to build a flat table from any list values
                        for key, val in data.items():
                            if isinstance(val, list) and len(val) > 0:
                                data = val
                                break
                        else:
                            df = pd.DataFrame([data])
                            df.to_excel(file_path, index=False)
                            return True

            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
                return True
            return False
        except ImportError:
            import logging
            logging.getLogger(__name__).error("pandas/openpyxl not installed for Excel export")
            return False
        except Exception as e:
            import logging
            logging.getLogger(__name__).exception("Excel export failed")
            return False


class StandardReport(BaseReport):
    """
    Base class for all standard reports with date range and account filtering.
    """

    def __init__(self, db_path: str, report_name: str, date_from: str,
                 date_to: str, account_id: Optional[int] = None,
                 description: str = ""):
        super().__init__(db_path, report_name, description)

        # Validate and normalize date range
        if date_from and date_to and date_from > date_to:
            date_from, date_to = date_to, date_from

        self.date_from = date_from or ''
        self.date_to = date_to or ''
        self.account_id = account_id

        # Set parameters for caching
        self.set_parameter('date_from', date_from)
        self.set_parameter('date_to', date_to)
        if account_id is not None:
            self.set_parameter('account_id', account_id)

    def get_company_name(self) -> str:
        """Get company name from database metadata"""
        try:
            query = """SELECT value FROM metadata
                       WHERE key = 'company_name' LIMIT 1"""
            results = self._db_manager.execute_query(query)
            if results:
                return results[0]['value']
            return "Company Name"
        except Exception:
            return "Company Name"

    def get_company_info(self) -> Dict:
        """Get complete company information"""
        try:
            query = "SELECT key, value FROM metadata"
            results = self._db_manager.execute_query(query)
            metadata = {row['key']: row['value'] for row in results}

            return {
                'company_name': metadata.get('company_name', 'Company Name'),
                'address': metadata.get('address', ''),
                'phone': metadata.get('phone', ''),
                'email': metadata.get('email', ''),
                'trd_no': metadata.get('trd_no', '')
            }
        except Exception:
            return {'company_name': 'Company Name'}

    def get_account_name(self) -> str:
        """Get account name or return '*** ALL ***' for all accounts"""
        if self.account_id is None:
            return "*** ALL ***"

        try:
            query = "SELECT name FROM accounts WHERE id = ?"
            results = self._db_manager.execute_query(query, (self.account_id,))
            if results:
                return results[0]['name']
            return "*** ALL ***"
        except Exception:
            return "*** ALL ***"

    def get_account_number(self) -> str:
        """Get account number or return '*** ALL ***' for all accounts"""
        if self.account_id is None:
            return "*** ALL ***"

        try:
            query = "SELECT account_number FROM accounts WHERE id = ?"
            results = self._db_manager.execute_query(query, (self.account_id,))
            if results and results[0]['account_number']:
                return results[0]['account_number']
            return "*** ALL ***"
        except Exception:
            return "*** ALL ***"

    def format_header(self) -> Dict:
        """Generate standard header matching PDF samples"""
        company_name = self.get_company_name()
        account_display = self.get_account_number()

        return ReportFormatter.format_header(
            company_name, self.report_name,
            account_display, self.date_from, self.date_to
        )

    def format_footer(self, page_num: int = 1, total_pages: int = 1) -> Dict:
        """Generate standard footer matching PDF samples"""
        return ReportFormatter.format_footer(page_num, total_pages)

    def get_transaction_count(self) -> int:
        """Get count of transactions for the report period"""
        return self._db_manager.get_transaction_count(
            self.date_from, self.date_to, self.account_id
        )


class IncomeExpenseReport(StandardReport):
    """
    Base class for reports that deal with income and expenses.
    (Profit & Loss, Detailed Report, Trial Balance, etc.)
    """

    # Exclude inter-account transfers from income/expense reports
    TRANSFER_FILTER = (" AND v.description NOT LIKE 'Transfer (to %'"
                       " AND v.description NOT LIKE 'Transfer (from %'")

    # Real categories.type values for non-P&L (balance sheet) categories, as
    # set by the category type dropdown (view/category_management_frame.py).
    # 'Asset'/'Liability' alone never occur - only the qualified forms do.
    BALANCE_SHEET_TYPES = (
        'Equity', 'Current Asset', 'Non-Current Asset',
        'Current Liability', 'Current/Non-Current Liability',
    )

    # Exclude balance sheet category types from P&L reports
    BALANCE_SHEET_FILTER = (
        " AND COALESCE(c.type, '') NOT IN "
        "('" + "', '".join(BALANCE_SHEET_TYPES) + "')"
    )

    def query_income_by_category(self) -> List[Dict]:
        """Query income transactions grouped by category"""
        query = """
            SELECT
                COALESCE(c.name, v.category_name, 'Uncategorized') AS category_name,
                COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
                SUM(v.net_amount) AS net_income,
                SUM(v.gst_amount) AS gst_amount,
                SUM(v.gross_amount) AS gross_income,
                COUNT(*) AS transaction_count
            FROM v_transaction_gst v
            LEFT JOIN categories c ON v.category_id = c.id
            WHERE v.type = 'income'
              AND v.date >= ? AND v.date <= ?
        """ + self.TRANSFER_FILTER + self.BALANCE_SHEET_FILTER
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += (
            " GROUP BY COALESCE(c.name, v.category_name, 'Uncategorized'),"
            " COALESCE(c.gst_percentage, 0.0)"
            " ORDER BY COALESCE(c.name, v.category_name, 'Uncategorized')"
        )

        return self._db_manager.execute_query(query, tuple(params))

    def query_expense_by_category(self) -> List[Dict]:
        """Query expense transactions grouped by category"""
        query = """
            SELECT
                COALESCE(c.name, v.category_name, 'Uncategorized') AS category_name,
                COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
                SUM(v.net_amount) AS net_expense,
                SUM(v.gst_amount) AS gst_amount,
                SUM(v.gross_amount) AS gross_expense,
                COUNT(*) AS transaction_count
            FROM v_transaction_gst v
            LEFT JOIN categories c ON v.category_id = c.id
            WHERE v.type = 'expense'
              AND v.date >= ? AND v.date <= ?
        """ + self.TRANSFER_FILTER + self.BALANCE_SHEET_FILTER
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += (
            " GROUP BY COALESCE(c.name, v.category_name, 'Uncategorized'),"
            " COALESCE(c.gst_percentage, 0.0)"
            " ORDER BY COALESCE(c.name, v.category_name, 'Uncategorized')"
        )

        return self._db_manager.execute_query(query, tuple(params))

    def query_balance_sheet_transactions(self) -> List[Dict]:
        """Query balance sheet transactions (not income/expense)"""
        query = """
            SELECT
                c.name AS category_name,
                c.type AS category_type,
                SUM(t.amount) AS amount,
                COUNT(*) AS transaction_count
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type NOT IN ('income', 'expense')
              AND t.date >= ? AND t.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND t.account_id = ?"
            params.append(self.account_id)

        query += " GROUP BY c.name, c.type ORDER BY c.name"

        return self._db_manager.execute_query(query, tuple(params))

    def query_all_transactions_chunked(self, chunk_size: int = None
                                       ) -> Generator[List[Dict], None, None]:
        """
        Query all transactions in chunks for memory efficiency.

        Yields:
            Lists of transaction dicts (chunk_size at a time)
        """
        if chunk_size is None:
            chunk_size = self.CHUNK_SIZE

        query = """
            SELECT
                v.date, v.description, v.type, v.category_name,
                v.gst_percentage, v.gross_amount, v.gst_amount, v.net_amount,
                v.account_id
            FROM v_transaction_gst v
            WHERE v.date >= ? AND v.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += " ORDER BY v.type, v.category_name, v.date"

        yield from self._db_manager.execute_chunked(
            query, tuple(params), chunk_size
        )

    def calculate_running_balance(self, transactions: List[Dict],
                                  initial_balance: float = 0.0) -> List[Dict]:
        """Add running balance to transaction list"""
        balance = initial_balance

        for transaction in transactions:
            if transaction.get('net_income'):
                balance += transaction['net_income']
            if transaction.get('net_expense'):
                balance -= transaction['net_expense']
            transaction['balance'] = balance

        return transactions

    def group_by_category(self,
                          transactions: List[Dict]) -> Dict[str, List[Dict]]:
        """Group transactions by category"""
        grouped = {}

        for transaction in transactions:
            category = transaction.get('category_name', 'Uncategorized')
            category = category or 'Uncategorized'
            if category not in grouped:
                grouped[category] = []
            grouped[category].append(transaction)

        return grouped

    def calculate_subtotal(self,
                           transactions: List[Dict], field: str) -> float:
        """Calculate subtotal for a specific field"""
        return sum(t.get(field, 0.0) or 0.0 for t in transactions)

    # GST calculations (delegate to GSTCalculator)
    def get_gst_on_amount(self, amount: float, gst_percentage: float) -> float:
        return GSTCalculator.calculate_gst_from_gross(amount, gst_percentage)

    def get_net_amount(self, gross_amount: float, gst_amount: float) -> float:
        return round(gross_amount - gst_amount, 2)
