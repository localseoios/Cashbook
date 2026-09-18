"""
Cash Flow Statement Report
Shows cash inflows and outflows organized by activity type:
- Operating Activities (day-to-day business operations)
- Investing Activities (asset purchases, investments)
- Financing Activities (loans, capital contributions)
"""
import logging
from typing import Dict, List
from model.reports.base_report import StandardReport

logger = logging.getLogger(__name__)


class CashFlowReport(StandardReport):
    """
    Cash Flow Statement Report
    Shows cash movements organized by Operating, Investing, and Financing

    Structure:
    - Opening Cash Balance
    - Operating Activities (Income - Expenses)
    - Investing Activities (Asset/Investment transactions)
    - Financing Activities (Loan/Capital transactions)
    - Net Cash Flow
    - Closing Cash Balance
    """

    # Keywords to identify investing activities
    INVESTING_KEYWORDS = [
        'asset', 'equipment', 'vehicle', 'property', 'investment',
        'machinery', 'furniture', 'computer', 'plant', 'building',
        'land', 'depreciation', 'capital purchase'
    ]

    # Keywords to identify financing activities
    FINANCING_KEYWORDS = [
        'loan', 'capital', 'drawings', 'dividend', 'share',
        'mortgage', 'interest payment', 'debt', 'borrowing',
        'owner', 'equity', 'term loan', 'ird', 'tax payment'
    ]

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 account_id: int = None):
        super().__init__(
            db_path=db_path,
            report_name="Cash Flow Statement",
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            description=f"Cash Flow Statement for {date_from} to {date_to}"
        )

    def generate(self) -> Dict:
        """Generate Cash Flow Statement Report"""
        if self.load_from_cache():
            return self.results

        # Get company info for title
        company_info = self.get_company_info()

        # Get opening balance
        opening_balance = self._get_opening_balance()

        # Query all transactions
        all_transactions = self._query_all_transactions()

        # Classify transactions by activity type
        classified = self._classify_transactions(all_transactions)

        # Calculate totals for each section
        operating = self._calculate_operating_totals(classified['operating'])
        investing = self._calculate_activity_totals(classified['investing'])
        financing = self._calculate_activity_totals(classified['financing'])

        # Calculate net cash flow
        net_operating = operating['net_cash_flow']
        net_investing = investing['net_cash_flow']
        net_financing = financing['net_cash_flow']
        total_net_cash_flow = net_operating + net_investing + net_financing

        # Calculate closing balance
        closing_balance = opening_balance + total_net_cash_flow

        # Build title with GST number like other reports
        gst_number = company_info.get('trd_no', '')
        company_name = company_info.get('company_name', 'Company Name')
        if gst_number:
            title = f"{gst_number} {company_name} - Cash Flow Statement"
        else:
            title = f"{company_name} - Cash Flow Statement"

        self.results = {
            'company_info': company_info,
            'opening_balance': opening_balance,
            'operating': operating,
            'investing': investing,
            'financing': financing,
            'net_operating': net_operating,
            'net_investing': net_investing,
            'net_financing': net_financing,
            'total_net_cash_flow': total_net_cash_flow,
            'closing_balance': closing_balance,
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
        """Flat section/category/amount rows for CSV/Excel. The results
        dict has no top-level list at all (operating/investing/financing
        are category-total dicts), so the generic BaseReport guesser fell
        through to dumping the whole nested dict as one garbled row."""
        if not self.results:
            return []

        rows = [{'section': 'Opening Balance', 'category': '',
                'amount': self.results.get('opening_balance', 0)}]

        def add_category_totals(section_label, by_category):
            for category, amount in (by_category or {}).items():
                rows.append({'section': section_label, 'category': category,
                            'amount': amount})

        operating = self.results.get('operating', {}) or {}
        add_category_totals('Operating - Income', operating.get('income_by_category'))
        add_category_totals('Operating - Expense', operating.get('expense_by_category'))
        rows.append({'section': 'Operating - Net', 'category': '',
                    'amount': self.results.get('net_operating', 0)})

        investing = self.results.get('investing', {}) or {}
        add_category_totals('Investing - Inflow', investing.get('inflow_by_category'))
        add_category_totals('Investing - Outflow', investing.get('outflow_by_category'))
        rows.append({'section': 'Investing - Net', 'category': '',
                    'amount': self.results.get('net_investing', 0)})

        financing = self.results.get('financing', {}) or {}
        add_category_totals('Financing - Inflow', financing.get('inflow_by_category'))
        add_category_totals('Financing - Outflow', financing.get('outflow_by_category'))
        rows.append({'section': 'Financing - Net', 'category': '',
                    'amount': self.results.get('net_financing', 0)})

        rows.append({'section': 'Total Net Cash Flow', 'category': '',
                    'amount': self.results.get('total_net_cash_flow', 0)})
        rows.append({'section': 'Closing Balance', 'category': '',
                    'amount': self.results.get('closing_balance', 0)})
        return rows

    def _get_opening_balance(self) -> float:
        """Get account balance before period start"""
        try:
            if self.account_id is not None:
                query = """
                    SELECT a.opening_balance +
                           COALESCE(SUM(CASE
                               WHEN t.type = 'income' THEN t.amount
                               WHEN t.type = 'expense' THEN -t.amount
                               ELSE 0
                           END), 0) AS opening_balance
                    FROM accounts a
                    LEFT JOIN transactions t
                        ON t.account_id = a.id AND t.date < ?
                    WHERE a.id = ?
                """
                params = (self.date_from, self.account_id)
            else:
                # Sum per-account balances to avoid Cartesian product
                query = """
                    SELECT COALESCE(SUM(sub.bal), 0) AS opening_balance FROM (
                        SELECT a.opening_balance +
                               COALESCE(SUM(CASE
                                   WHEN t.type = 'income' THEN t.amount
                                   WHEN t.type = 'expense' THEN -t.amount
                                   ELSE 0
                               END), 0) AS bal
                        FROM accounts a
                        LEFT JOIN transactions t
                            ON t.account_id = a.id AND t.date < ?
                        GROUP BY a.id, a.opening_balance
                    ) sub
                """
                params = (self.date_from,)

            results = self._db_manager.execute_query(query, params)
            if results and results[0]['opening_balance']:
                return results[0]['opening_balance']
            return 0.0

        except Exception as e:
            logger.error(f"Error getting opening balance: {e}")
            return 0.0

    def _query_all_transactions(self) -> List[Dict]:
        """Query all transactions in the period via v_transaction_gst.

        Uses the GST view so split transactions are correctly represented
        as individual lines with per-line categories and amounts.
        """
        query = """
            SELECT
                v.transaction_id as id,
                v.date,
                v.description,
                v.gross_amount as amount,
                v.type,
                v.category_name,
                COALESCE(c.type, v.type) as category_type
            FROM v_transaction_gst v
            LEFT JOIN categories c ON v.category_id = c.id
            WHERE v.date >= ? AND v.date <= ?
        """
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        query += " ORDER BY v.date, v.transaction_id LIMIT 50000"

        return self._db_manager.execute_query(query, tuple(params))

    def _classify_transactions(self, transactions: List[Dict]) -> Dict:
        """Classify transactions into Operating, Investing, Financing"""
        classified = {
            'operating': {'income': [], 'expense': []},
            'investing': {'inflow': [], 'outflow': []},
            'financing': {'inflow': [], 'outflow': []}
        }

        for trans in transactions:
            category_name = (trans.get('category_name') or '').lower()
            description = (trans.get('description') or '').lower()
            trans_type = trans.get('type', '').lower()
            amount = trans.get('amount', 0) or 0

            # Inter-account transfers aren't real cash flow activity -
            # excluded the same way IncomeExpenseReport.TRANSFER_FILTER
            # excludes them from P&L/Trial Balance. Without this, a
            # transfer landed in Operating income/expense, only netting
            # to zero when "all accounts" was selected; for a single-
            # account view it inflated (or deflated) operating cash flow.
            if description.startswith('transfer (to ') or description.startswith('transfer (from '):
                continue

            # Check if investing activity
            is_investing = any(
                kw in category_name or kw in description
                for kw in self.INVESTING_KEYWORDS
            )

            # Check if financing activity
            is_financing = any(
                kw in category_name or kw in description
                for kw in self.FINANCING_KEYWORDS
            )

            if is_investing:
                if trans_type == 'income':
                    classified['investing']['inflow'].append(trans)
                else:
                    classified['investing']['outflow'].append(trans)
            elif is_financing:
                if trans_type == 'income':
                    classified['financing']['inflow'].append(trans)
                else:
                    classified['financing']['outflow'].append(trans)
            else:
                # Default to operating activities
                if trans_type == 'income':
                    classified['operating']['income'].append(trans)
                else:
                    classified['operating']['expense'].append(trans)

        return classified

    def _calculate_operating_totals(self, operating: Dict) -> Dict:
        """Calculate operating activities totals grouped by category"""
        # Group income by category
        income_by_category = {}
        for trans in operating['income']:
            cat = trans.get('category_name') or 'Other Income'
            if cat not in income_by_category:
                income_by_category[cat] = 0
            income_by_category[cat] += trans.get('amount', 0) or 0

        # Group expenses by category
        expense_by_category = {}
        for trans in operating['expense']:
            cat = trans.get('category_name') or 'Other Expense'
            if cat not in expense_by_category:
                expense_by_category[cat] = 0
            expense_by_category[cat] += trans.get('amount', 0) or 0

        total_income = sum(income_by_category.values())
        total_expense = sum(expense_by_category.values())
        net_cash_flow = total_income - total_expense

        return {
            'income_by_category': income_by_category,
            'expense_by_category': expense_by_category,
            'total_income': total_income,
            'total_expense': total_expense,
            'net_cash_flow': net_cash_flow
        }

    def _calculate_activity_totals(self, activity: Dict) -> Dict:
        """Calculate investing/financing activity totals"""
        # Group inflows by category
        inflow_by_category = {}
        for trans in activity['inflow']:
            cat = trans.get('category_name') or 'Other'
            if cat not in inflow_by_category:
                inflow_by_category[cat] = 0
            inflow_by_category[cat] += trans.get('amount', 0) or 0

        # Group outflows by category
        outflow_by_category = {}
        for trans in activity['outflow']:
            cat = trans.get('category_name') or 'Other'
            if cat not in outflow_by_category:
                outflow_by_category[cat] = 0
            outflow_by_category[cat] += trans.get('amount', 0) or 0

        total_inflow = sum(inflow_by_category.values())
        total_outflow = sum(outflow_by_category.values())
        net_cash_flow = total_inflow - total_outflow

        return {
            'inflow_by_category': inflow_by_category,
            'outflow_by_category': outflow_by_category,
            'total_inflow': total_inflow,
            'total_outflow': total_outflow,
            'net_cash_flow': net_cash_flow
        }
