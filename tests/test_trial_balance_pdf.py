"""Regression test for Trial Balance PDF balance status (issue #442).

_build_pdf_trial_balance() stopped after the Grand Total row and returned -
it never rendered the "Balance Status" (BALANCED / OUT OF BALANCE) section
that the on-screen _format_trial_balance shows. Anyone printing or
exporting the Trial Balance never saw whether the books actually balance,
even though the screen preview shows it.

ReportsMainFrame.__init__ builds a full tkinter widget tree, which isn't
needed to test this PDF-building method - constructed via __new__ instead
so the real bound methods (_format_date, get_report_company_info,
_build_pdf_report_header) work without running __init__.
"""

import pytest
from reportlab.lib.styles import getSampleStyleSheet

from view.reports_main_frame import ReportsMainFrame


def _make_frame(db_path):
    frame = ReportsMainFrame.__new__(ReportsMainFrame)
    frame.db_path = db_path
    return frame


def _paragraph_texts(elements):
    return [el.text for el in elements if hasattr(el, "text")]


@pytest.mark.unit
class TestTrialBalancePdfBalanceStatus:
    def test_balanced_books_show_balanced_status(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'income': [], 'expense': [], 'balance_sheet': [],
            'income_total': 1000.0, 'expense_total': 0.0,
            'total_debits': 1000.0, 'total_credits': 1000.0,
            'is_balanced': True,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_trial_balance(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        texts = _paragraph_texts(elements)
        assert any("Balance Status: BALANCED" in t for t in texts)
        assert not any("OUT OF BALANCE" in t for t in texts)

    def test_unbalanced_books_show_out_of_balance_with_diff(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'income': [], 'expense': [], 'balance_sheet': [],
            'income_total': 1000.0, 'expense_total': 0.0,
            'total_debits': 1000.0, 'total_credits': 700.0,
            'is_balanced': False,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_trial_balance(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        texts = _paragraph_texts(elements)
        assert any("OUT OF BALANCE by 300.00" in t for t in texts)
