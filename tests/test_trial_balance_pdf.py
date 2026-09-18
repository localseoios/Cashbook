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


def _table_rows(elements):
    from reportlab.platypus import Table
    table = next(el for el in elements if isinstance(el, Table))
    return table._cellvalues


@pytest.mark.unit
class TestTrialBalancePdfNonPositiveRows(object):
    """Issue #448: the PDF builder only printed a Balance Sheet row when
    debit > 0 and only ever showed its debit column, so a credit-only
    category (e.g. loan proceeds with no repayment) vanished entirely even
    though it's folded into total_credits. GST/Bank Movement rows had the
    same '> 0' gate, dropping legitimate negative values."""

    def test_credit_only_balance_sheet_category_is_shown(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'income': [], 'expense': [],
            'balance_sheet': [
                {'category_name': 'Bank Loan', 'debit': 0, 'credit': 5000.0},
            ],
            'income_total': 0.0, 'expense_total': 0.0,
            'balance_sheet_total': 0.0, 'balance_sheet_credit_total': 5000.0,
            'total_debits': 5000.0, 'total_credits': 5000.0,
            'is_balanced': True,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_trial_balance(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        rows = _table_rows(elements)
        loan_row = next(r for r in rows if 'Bank Loan' in r[0])
        assert loan_row[2] == '5,000.00'
        total_row = next(r for r in rows if 'Balance Sheet Total' in r[0])
        assert total_row[2] == '5,000.00'

    def test_negative_bank_movement_row_is_shown(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'income': [], 'expense': [], 'balance_sheet': [],
            'income_total': 200.0, 'expense_total': 1000.0,
            'gst_on_sales': 0.0, 'gst_on_expenses': 0.0,
            'bank_movement': -800.0,
            'total_debits': 200.0, 'total_credits': 200.0,
            'is_balanced': True,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_trial_balance(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        rows = _table_rows(elements)
        movement_row = next(r for r in rows if 'Movement in Bank Balance' in r[0])
        assert movement_row[1] == '-800.00'


@pytest.mark.unit
class TestTrialBalancePdfCategoryNameFallback:
    """Issue #449: the PDF builder used item.get('category_name',
    'Uncategorized'), which only substitutes when the key is MISSING - not
    when it's present but None. The screen formatter's
    (item.get('category_name') or 'Uncategorized')[:30] catches both cases
    and also truncates long names; the PDF builder needs the same
    normalization or a None category_name literally prints "None"."""

    def test_none_category_name_falls_back_to_uncategorized(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'income': [{'category_name': None, 'net_income': 100.0}],
            'expense': [{'category_name': None, 'net_expense': 40.0}],
            'balance_sheet': [{'category_name': None, 'debit': 0, 'credit': 60.0}],
            'income_total': 100.0, 'expense_total': 40.0,
            'balance_sheet_total': 0.0, 'balance_sheet_credit_total': 60.0,
            'total_debits': 40.0, 'total_credits': 160.0,
            'is_balanced': False,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_trial_balance(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        rows = _table_rows(elements)
        cells = [cell for row in rows for cell in row]
        assert not any('None' in cell for cell in cells)
        assert sum('Uncategorized' in cell for cell in cells) == 3

    def test_long_category_name_is_truncated_to_30_chars(self, company_db):
        frame = _make_frame(company_db)
        long_name = "A" * 50
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'income': [{'category_name': long_name, 'net_income': 100.0}],
            'expense': [], 'balance_sheet': [],
            'income_total': 100.0, 'expense_total': 0.0,
            'total_debits': 100.0, 'total_credits': 100.0,
            'is_balanced': True,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_trial_balance(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        rows = _table_rows(elements)
        income_row = next(r for r in rows if 'A' * 30 in r[0])
        assert 'A' * 50 not in income_row[0]
