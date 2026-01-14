"""
Chart of Accounts Report (Category List)
Simple list of all categories with their GST rates
"""
from typing import Dict, List
from model.reports.base_report import StandardReport


class ChartOfAccountsReport(StandardReport):
    """
    Chart of Accounts Report (Category List)
    Format matches: Chart of Accounts.pdf sample
    """

    def __init__(self, db_path: str, **kwargs):
        # This report doesn't need date range, but we accept for consistency
        super().__init__(
            db_path=db_path,
            report_name="Category List",
            date_from=kwargs.get('date_from', ''),
            date_to=kwargs.get('date_to', ''),
            account_id=None,
            description="List of all categories with GST rates"
        )

    def generate(self) -> Dict:
        """Generate Chart of Accounts Report"""
        if self.load_from_cache():
            return self.results

        # Query all categories
        categories = self._query_all_categories()

        # Group by type
        grouped = self._group_by_type(categories)

        self.results = {
            'income': grouped.get('income', []),
            'expense': grouped.get('expense', []),
            'balance_sheet': grouped.get('balance_sheet', []),
            'company_name': self.get_company_name()
        }

        self.save_to_cache()
        return self.results

    def _query_all_categories(self) -> List[Dict]:
        """Query all categories with their GST rates using db_manager"""
        query = """
            SELECT
                id, name, type,
                COALESCE(gst_percentage, 0.0) as gst_percentage
            FROM categories
            ORDER BY type, name
        """
        return self._db_manager.execute_query(query)

    def _group_by_type(self, categories: List[Dict]) -> Dict:
        """Group categories by type"""
        grouped = {'income': [], 'expense': [], 'balance_sheet': []}

        for category in categories:
            cat_type = category['type']
            if cat_type in ['income', 'expense']:
                grouped[cat_type].append(category)
            else:
                grouped['balance_sheet'].append(category)

        return grouped
