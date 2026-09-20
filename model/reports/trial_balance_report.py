"""
Trial Balance Report
Matches PDF sample format: Cash Trial Balance with debits and credits
"""
from typing import Dict, List
from model.reports.base_report import IncomeExpenseReport


class TrialBalanceReport(IncomeExpenseReport):
    """
    Cash Trial Balance Report
    Format matches: Trial Balance.pdf sample

    Shows debits and credits that must balance
    """

    def __init__(self, db_path: str, date_from: str, date_to: str,
                 account_id: int = None):
        super().__init__(
            db_path=db_path,
            report_name="Cash Trial Balance",
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            description=f"Cash Trial Balance for {date_from} to {date_to}"
        )

    def generate(self) -> Dict:
        """Generate Trial Balance Report matching reference format"""
        if self.load_from_cache():
            return self.results

        # Get company info for title
        company_info = self.get_company_info()

        # Income (Credits) - net amounts
        income_data = self.query_income_by_category()

        # Expenses (Debits) - net amounts
        expense_data = self.query_expense_by_category()

        # Balance Sheet items (non-income/expense categories)
        balance_sheet_data = self._query_balance_sheet_items()

        # Calculate totals
        income_total = sum(row['net_income'] or 0 for row in income_data)
        expense_total = sum(row['net_expense'] or 0 for row in expense_data)

        # GST calculations from gross amounts
        gst_on_sales = sum(row['gst_amount'] or 0 for row in income_data)
        gst_on_expenses = sum(row['gst_amount'] or 0 for row in expense_data)

        # Balance sheet totals. 'debit' = cash paid OUT against a balance
        # sheet category (asset purchase, loan repayment, drawings - a real
        # accounting debit to that account); 'credit' = cash received IN
        # against one (loan proceeds, capital injection - a real credit).
        balance_sheet_debits = sum(
            item['debit'] or 0 for item in balance_sheet_data
        )
        balance_sheet_credits = sum(
            item['credit'] or 0 for item in balance_sheet_data
        )

        # Bank movement: total net cash flow for the period across EVERY
        # category (P&L and balance sheet alike), transfers excluded. This
        # must cover the same universe of transactions as the income/expense/
        # balance-sheet totals above, or the balance check below is either
        # tautological (misses real data problems) or spuriously unbalanced.
        bank_movement = self._calculate_bank_movement()

        # Grand totals for balancing. This holds as an algebraic identity
        # whenever every transaction is captured in exactly one of income,
        # expense, or balance-sheet-debit/credit above:
        #   bank_movement == (income_total + gst_on_sales + balance_sheet_credits)
        #                  - (expense_total + gst_on_expenses + balance_sheet_debits)
        # so total_debits - total_credits is zero unless a transaction fell
        # through the categorization (e.g. an unrecognized category type) -
        # which is exactly the data problem this check exists to catch.
        total_debits = (expense_total + balance_sheet_debits +
                        gst_on_expenses + bank_movement)
        total_credits = income_total + gst_on_sales + balance_sheet_credits

        is_balanced = abs(total_debits - total_credits) < 0.01

        # Build header with GST number prefix like reference
        gst_number = company_info.get('trd_no', '')
        company_name = company_info.get('company_name', 'Company Name')
        if gst_number:
            title = f"{gst_number} {company_name} - Cash Trial Balance"
        else:
            title = f"{company_name} - Cash Trial Balance"

        self.results = {
            'company_info': company_info,
            'income': income_data,
            'income_total': income_total,
            'expense': expense_data,
            'expense_total': expense_total,
            'balance_sheet': balance_sheet_data,
            'balance_sheet_total': balance_sheet_debits,
            'balance_sheet_credit_total': balance_sheet_credits,
            'gst_on_sales': gst_on_sales,
            'gst_on_expenses': gst_on_expenses,
            'bank_movement': bank_movement,
            'total_debits': total_debits,
            'total_credits': total_credits,
            'is_balanced': is_balanced,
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
        """Flat rows for CSV/Excel: every income/expense/balance-sheet
        category line, plus the summary totals the screen shows - the
        generic P&L-shape guess in BaseReport silently dropped both."""
        if not self.results:
            return []

        rows = []
        for item in self.results.get('income', []):
            rows.append({
                'section': 'Income', 'category': item.get('category_name', ''),
                'debit': 0, 'credit': item.get('net_income', 0) or 0,
            })
        for item in self.results.get('expense', []):
            rows.append({
                'section': 'Expense', 'category': item.get('category_name', ''),
                'debit': item.get('net_expense', 0) or 0, 'credit': 0,
            })
        for item in self.results.get('balance_sheet', []):
            rows.append({
                'section': 'Balance Sheet', 'category': item.get('category_name', ''),
                'debit': item.get('debit', 0) or 0, 'credit': item.get('credit', 0) or 0,
            })

        # Bank Movement is added straight into total_debits (see generate()),
        # positive or negative - a net cash increase is a debit (asset
        # increase), same as any other debit-normal balance. Splitting it
        # across debit/credit by sign (as this used to) put positive
        # movement in the credit column, which doesn't match total_debits'
        # formula and breaks visual reconciliation against the Total row.
        summary = [
            ('GST on Sales', 0, self.results.get('gst_on_sales', 0)),
            ('GST on Expenses', self.results.get('gst_on_expenses', 0), 0),
            ('Bank Movement', self.results.get('bank_movement', 0), 0),
            ('Total', self.results.get('total_debits', 0), self.results.get('total_credits', 0)),
            ('Balanced', 'Yes' if self.results.get('is_balanced') else 'No', ''),
        ]
        for category, debit, credit in summary:
            rows.append({'section': 'Summary', 'category': category,
                        'debit': debit, 'credit': credit})

        return rows

    def _query_balance_sheet_items(self) -> List[Dict]:
        """Query balance sheet transactions using db_manager.

        transactions.amount is always non-negative (direction comes from
        transactions.type), so 'debit'/'credit' are split by type, not by
        amount sign: an 'expense'-type transaction against a balance sheet
        category is cash paid OUT (a real debit - asset purchase, loan
        repayment, drawings); an 'income'-type transaction against one is
        cash received IN (a real credit - loan proceeds, capital injection).
        """
        placeholders = ", ".join("?" * len(self.BALANCE_SHEET_TYPES))
        query = f"""
            SELECT
                c.name AS category_name,
                SUM(CASE WHEN t.type = 'expense' THEN t.amount ELSE 0 END) AS debit,
                SUM(CASE WHEN t.type = 'income' THEN t.amount ELSE 0 END) AS credit
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE c.type IN ({placeholders})
              AND t.date >= ? AND t.date <= ?
        """
        params = list(self.BALANCE_SHEET_TYPES) + [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND t.account_id = ?"
            params.append(self.account_id)

        query += " GROUP BY c.name ORDER BY c.name"

        return self._db_manager.execute_query(query, tuple(params))

    def _calculate_bank_movement(self) -> float:
        """Calculate net bank movement for the period via v_transaction_gst.

        Uses the GST view so split lines are correctly handled per-line type.
        Intentionally covers the SAME universe of transactions as
        income_total + expense_total + balance_sheet_debits/credits combined
        (everything except inter-account transfers) so the is_balanced check
        in generate() is a real identity, not a tautology restricted to one
        subset of transactions.
        """
        query = """
            SELECT SUM(CASE
                WHEN v.type = 'income' THEN v.gross_amount
                WHEN v.type = 'expense' THEN -v.gross_amount
                ELSE 0
            END) AS movement
            FROM v_transaction_gst v
            WHERE v.date >= ? AND v.date <= ?
        """ + self.TRANSFER_FILTER
        params = [self.date_from, self.date_to]

        if self.account_id is not None:
            query += " AND v.account_id = ?"
            params.append(self.account_id)

        results = self._db_manager.execute_query(query, tuple(params))
        if results and results[0]['movement']:
            return results[0]['movement']
        return 0.0
