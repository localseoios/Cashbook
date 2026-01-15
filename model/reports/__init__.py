"""
Standard Reports Module
Registry and factory for all standard accounting reports
Refactored with improved architecture
"""

# Import base classes
from model.reports.base_report import (
    BaseReport, StandardReport, IncomeExpenseReport
)

# Import utilities
from model.reports.formatters import (
    ReportFormatter, GSTCalculator, REPORT_VERSION
)
from model.reports.db_manager import get_db_manager, ReportDatabaseManager
from model.reports.cache_manager import get_cache_manager, ReportCacheManager
from model.reports.async_generator import (
    AsyncReportGenerator, ReportStatus, ReportProgress,
    get_async_generator, generate_report_async
)

# Report registry will be populated as reports are implemented
__all__ = [
    'BaseReport',
    'StandardReport',
    'IncomeExpenseReport',
    'ReportFormatter',
    'GSTCalculator',
    'REPORT_VERSION',
    'get_db_manager',
    'ReportDatabaseManager',
    'get_cache_manager',
    'ReportCacheManager',
    'AsyncReportGenerator',
    'ReportStatus',
    'ReportProgress',
    'get_async_generator',
    'generate_report_async',
    'get_report_registry',
    'create_report'
]


def get_report_registry():
    """
    Get registry of all available standard reports
    Returns dict with report_id -> (report_class, display_name, category)
    """
    registry = {}

    # GST Report (already existing, keep as-is)
    try:
        from model.gst_report import GSTReturnReport
        registry['gst_return'] = {
            'class': GSTReturnReport,
            'name': 'GST Return Report',
            'category': 'essential',
            'description': 'NZ GST Return (IR372 format) with boxes 5-15'
        }
    except ImportError:
        pass

    # Profit & Loss Report
    try:
        from model.reports.profit_loss_report import ProfitLossReport
        registry['profit_loss'] = {
            'class': ProfitLossReport,
            'name': 'Profit & Loss Report',
            'category': 'essential',
            'description': 'Income vs Expenses with percentages and cash profit/loss'
        }
    except ImportError:
        pass

    # Trial Balance Report
    try:
        from model.reports.trial_balance_report import TrialBalanceReport
        registry['trial_balance'] = {
            'class': TrialBalanceReport,
            'name': 'Trial Balance',
            'category': 'essential',
            'description': 'Cash trial balance showing debits and credits'
        }
    except ImportError:
        pass

    # Detailed Transaction Report
    try:
        from model.reports.detailed_transaction_report import DetailedTransactionReport
        registry['detailed'] = {
            'class': DetailedTransactionReport,
            'name': 'Detailed Report',
            'category': 'essential',
            'description': 'Detailed transaction listing grouped by category'
        }
    except ImportError:
        pass

    # Audit Trial Report
    try:
        from model.reports.audit_trail_report import AuditTrailReport
        registry['audit_trail'] = {
            'class': AuditTrailReport,
            'name': 'Audit Trial',
            'category': 'essential',
            'description': 'Transaction report with running bank balance'
        }
    except ImportError:
        pass

    # Chart of Accounts Report
    try:
        from model.reports.chart_of_accounts_report import ChartOfAccountsReport
        registry['chart_of_accounts'] = {
            'class': ChartOfAccountsReport,
            'name': 'Chart of Accounts',
            'category': 'essential',
            'description': 'Category list with GST rates'
        }
    except ImportError:
        pass

    # Cash Flow Statement Report
    try:
        from model.reports.cash_flow_report import CashFlowReport
        registry['cash_flow'] = {
            'class': CashFlowReport,
            'name': 'Cash Flow Statement',
            'category': 'essential',
            'description': 'Cash inflows and outflows by activity type'
        }
    except ImportError:
        pass

    return registry


def create_report(report_id: str, db_path: str, **kwargs):
    """
    Factory function to create a report instance

    Args:
        report_id: Report identifier (e.g., 'profit_loss', 'gst_return')
        db_path: Path to database file
        **kwargs: Report-specific parameters (date_from, date_to, account_id, etc.)

    Returns:
        Report instance or None if report not found
    """
    registry = get_report_registry()

    if report_id not in registry:
        raise ValueError(f"Unknown report: {report_id}")

    report_class = registry[report_id]['class']
    return report_class(db_path, **kwargs)


def get_report_categories():
    """
    Get reports organized by category
    Returns dict with category -> list of reports
    """
    registry = get_report_registry()
    categories = {}

    for report_id, report_info in registry.items():
        category = report_info['category']
        if category not in categories:
            categories[category] = []

        categories[category].append({
            'id': report_id,
            'name': report_info['name'],
            'description': report_info['description']
        })

    return categories
