"""Regression test for Profit & Loss PDF Expense Total bolding (issue #452).

_build_pdf_profit_loss bolded row index
len(income_items)+len(expense_items)+6, which is always the blank
separator row AFTER "Expense Total", not the Expense Total row itself
(actual index is len(income_items)+len(expense_items)+5). The Income
Total row two lines above uses the correct +2 formula for comparison.
No numbers are wrong - just the Expense Total row silently renders
non-bold in the PDF while the screen version renders it bold.
"""

import pytest
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Table

from view.reports_main_frame import ReportsMainFrame


def _make_frame(db_path):
    frame = ReportsMainFrame.__new__(ReportsMainFrame)
    frame.db_path = db_path
    return frame


def _table(elements):
    return next(el for el in elements if isinstance(el, Table))


@pytest.mark.unit
class TestProfitLossPdfExpenseTotalBold:
    def test_expense_total_row_is_bold(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'date_from': '2026-01-01', 'date_to': '2026-01-31',
            'income': [
                {'category_name': 'Sales', 'percentage': 100.0,
                 'net_income': 1000.0, 'gst_amount': 100.0},
            ],
            'expense': [
                {'category_name': 'Office', 'percentage': 50.0,
                 'net_expense': 100.0, 'gst_amount': 10.0},
                {'category_name': 'Travel', 'percentage': 50.0,
                 'net_expense': 100.0, 'gst_amount': 10.0},
            ],
            'income_total': 1000.0, 'income_gst_total': 100.0,
            'expense_total': 200.0, 'expense_gst_total': 20.0,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_profit_loss(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        table = _table(elements)
        rows = table._cellvalues
        expense_total_index = next(
            i for i, r in enumerate(rows) if r[0] == '  Expense Total'
        )
        # Sanity: the row immediately after Expense Total is the blank
        # separator - the row the pre-fix off-by-one bolded instead.
        assert rows[expense_total_index + 1] == ['', '', '', '', '']

        assert table._cellStyles[expense_total_index][0].fontname == 'Helvetica-Bold'
        assert table._cellStyles[expense_total_index + 1][0].fontname != 'Helvetica-Bold'
