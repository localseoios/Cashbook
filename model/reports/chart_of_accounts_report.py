"""
Chart of Accounts Report (Category List)
Comprehensive category listing with codes, GST rates, and usage statistics
"""
from typing import Dict, List
from model.reports.base_report import StandardReport


class ChartOfAccountsReport(StandardReport):
    """
    Chart of Accounts Report (Category List)
    Shows all categories with account codes, GST rates, and transaction stats

    Features:
    - Account codes (auto-generated based on type)
    - GST percentage for each category
    - Transaction count per category
    - Total amount per category (for date range if provided)
    - Active/Inactive status based on usage
    """

    # Account code ranges by type
    ACCOUNT_CODE_RANGES = {
        'income': 4000,      # 4000-4999 for Income
        'expense': 5000,     # 5000-5999 for Expenses
        'asset': 1000,       # 1000-1999 for Assets
        'liability': 2000,   # 2000-2999 for Liabilities
        'equity': 3000,      # 3000-3999 for Equity
    }

    def __init__(self, db_path: str, **kwargs):
        # Accept date range for transaction statistics
        super().__init__(
            db_path=db_path,
            report_name="Chart of Accounts",
            date_from=kwargs.get('date_from', ''),
            date_to=kwargs.get('date_to', ''),
            account_id=kwargs.get('account_id'),
            description="Chart of Accounts with GST rates and usage statistics"
        )

    def generate(self) -> Dict:
        """Generate Chart of Accounts Report with statistics"""
        if self.load_from_cache():
            return self.results

        # Get company info for title
        company_info = self.get_company_info()

        # Query all categories with statistics
        categories = self._query_categories_with_stats()

        # Assign account codes
        self._assign_account_codes(categories)

        # Group by type
        grouped = self._group_by_type(categories)

        # Calculate totals per section
        income_stats = self._calculate_section_stats(grouped.get('income', []))
        expense_stats = self._calculate_section_stats(grouped.get('expense', []))
        bs_stats = self._calculate_section_stats(
            grouped.get('balance_sheet', [])
        )

        # Build title with GST number like other reports
        gst_number = company_info.get('trd_no', '')
        company_name = company_info.get('company_name', 'Company Name')
        if gst_number:
            title = f"{gst_number} {company_name} - Chart of Accounts"
        else:
            title = f"{company_name} - Chart of Accounts"

        self.results = {
            'company_info': company_info,
            'income': grouped.get('income', []),
            'expense': grouped.get('expense', []),
            'balance_sheet': grouped.get('balance_sheet', []),
            'income_stats': income_stats,
            'expense_stats': expense_stats,
            'balance_sheet_stats': bs_stats,
            'total_categories': len(categories),
            'date_from': self.date_from,
            'date_to': self.date_to,
            'header': {
                'title': title,
                'account': self.get_account_number(),
                'date_from': self.date_from,
                'date_to': self.date_to
            }
        }

        self.save_to_cache()
        return self.results

    def get_export_rows(self) -> List[Dict]:
        """Flat category rows for CSV/Excel, income+expense+balance_sheet
        combined - the generic P&L-shape guess in BaseReport only ever
        picked up income+expense and silently dropped balance_sheet."""
        if not self.results:
            return []
        return (self.results.get('income', []) +
                self.results.get('expense', []) +
                self.results.get('balance_sheet', []))

    def _query_categories_with_stats(self) -> List[Dict]:
        """Query all categories with transaction statistics.

        Uses a UNION of regular transactions and split_transaction_lines
        so that split line categories are counted correctly.
        """
        date_filter_t = ""
        date_filter_st = ""
        params = []
        params_split = []

        if self.date_from and self.date_to:
            date_filter_t = "AND t.date >= ? AND t.date <= ?"
            date_filter_st = "AND st.date >= ? AND st.date <= ?"
            params = [self.date_from, self.date_to]
            params_split = [self.date_from, self.date_to]

        account_filter_t = ""
        account_filter_st = ""
        if self.account_id is not None:
            account_filter_t = "AND t.account_id = ?"
            account_filter_st = "AND st.account_id = ?"
            params.append(self.account_id)
            params_split.append(self.account_id)

        all_params = params + params_split

        query = f"""
            SELECT
                c.id,
                c.name,
                c.type,
                COALESCE(c.gst_percentage, 0.0) as gst_percentage,
                COALESCE(txn.txn_count, 0) as transaction_count,
                COALESCE(txn.total_amount, 0) as total_amount,
                CASE
                    WHEN COALESCE(txn.txn_count, 0) > 0 THEN 'Active'
                    ELSE 'Inactive'
                END as status
            FROM categories c
            LEFT JOIN (
                SELECT category_id,
                       COUNT(*) as txn_count,
                       SUM(amount) as total_amount
                FROM (
                    SELECT t.category_id, t.amount
                    FROM transactions t
                    LEFT JOIN split_transactions sp ON t.id = sp.parent_transaction_id
                    WHERE sp.id IS NULL
                        {date_filter_t} {account_filter_t}
                    UNION ALL
                    SELECT stl.category_id, stl.amount
                    FROM split_transaction_lines stl
                    JOIN split_transactions st ON stl.split_transaction_id = st.id
                    WHERE 1=1 {date_filter_st} {account_filter_st}
                )
                GROUP BY category_id
            ) txn ON c.id = txn.category_id
            GROUP BY c.id, c.name, c.type, c.gst_percentage
            ORDER BY c.type, c.name
        """

        return self._db_manager.execute_query(query, tuple(all_params))

    def _assign_account_codes(self, categories: List[Dict]):
        """Assign account codes based on category type and order"""
        type_counters = {
            'income': 0,
            'expense': 0,
            'asset': 0,
            'liability': 0,
            'equity': 0,
        }

        for cat in categories:
            cat_type = cat['type'].lower() if cat['type'] else 'expense'

            # Map to account code range
            if cat_type in self.ACCOUNT_CODE_RANGES:
                base_code = self.ACCOUNT_CODE_RANGES[cat_type]
            else:
                # Default to expense for unknown types
                base_code = self.ACCOUNT_CODE_RANGES.get('expense', 5000)
                cat_type = 'expense'

            # Increment counter and assign code
            type_counters[cat_type] = type_counters.get(cat_type, 0) + 1
            cat['account_code'] = base_code + type_counters[cat_type]

    def _group_by_type(self, categories: List[Dict]) -> Dict:
        """Group categories by type"""
        grouped = {'income': [], 'expense': [], 'balance_sheet': []}

        for category in categories:
            cat_type = (category['type'] or '').lower()
            if cat_type == 'income':
                grouped['income'].append(category)
            elif cat_type == 'expense':
                grouped['expense'].append(category)
            else:
                grouped['balance_sheet'].append(category)

        return grouped

    def _calculate_section_stats(self, categories: List[Dict]) -> Dict:
        """Calculate statistics for a section"""
        total_count = sum(c.get('transaction_count', 0) or 0 for c in categories)
        total_amount = sum(c.get('total_amount', 0) or 0 for c in categories)
        active_count = sum(
            1 for c in categories if c.get('status') == 'Active'
        )

        return {
            'category_count': len(categories),
            'active_count': active_count,
            'inactive_count': len(categories) - active_count,
            'transaction_count': total_count,
            'total_amount': total_amount
        }
