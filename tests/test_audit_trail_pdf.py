"""Regression test for Audit Trail PDF Grand Totals (issue #444).

_format_audit_trail (screen) shows income GST/Net on the Grand Totals row
and expense GST/Net (parenthesized) on a separate second row - two
distinct figures preserved. _build_pdf_audit_trail instead netted them
into one figure (income_gst - expense_gst, income_net - expense_net), so
the GST Amt/Net Amt columns disagreed between the screen preview and the
PDF/print view of the same report run.
"""

import pytest
from reportlab.lib.styles import getSampleStyleSheet

from view.reports_main_frame import ReportsMainFrame


def _make_frame(db_path):
    frame = ReportsMainFrame.__new__(ReportsMainFrame)
    frame.db_path = db_path
    return frame


def _table_rows(elements):
    from reportlab.platypus import Table
    for el in elements:
        if isinstance(el, Table):
            return el._cellvalues
    return None


@pytest.mark.unit
class TestAuditTrailPdfGrandTotals:
    def test_income_and_expense_gst_net_shown_separately_not_netted(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'company_info': {},
            'transactions': [],
            'totals': {
                'total_income': 1150.0,
                'total_expense': 230.0,
                'income_gst': 150.0,
                'expense_gst': 30.0,
                'income_net': 1000.0,
                'expense_net': 200.0,
            },
            'ending_balance': 920.0,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_audit_trail(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        rows = _table_rows(elements)
        grand_totals_row = next(r for r in rows if r[0] == 'Grand Totals')
        expense_row = rows[rows.index(grand_totals_row) + 1]

        # GST Amt / Net Amt columns (indices 7, 8): income figures on the
        # Grand Totals row, not a netted 150-30=120 figure.
        assert grand_totals_row[7] == "150.00"
        assert grand_totals_row[8] == "1,000.00"
        # Expense figures on the row below, parenthesized - not merged in.
        assert expense_row[7] == "(30.00)"
        assert expense_row[8] == "(200.00)"


@pytest.mark.unit
class TestAuditTrailPdfPageFooter:
    """Issue #451: the PDF audit trail's own footer Paragraph hardcoded
    "Page 1 of 1" regardless of how many pages the report actually spans.
    Every PDF report (including this one) is built via the shared
    doc.build(elements, canvasmaker=NumberedCanvas) call in
    export_report_to_pdf, and NumberedCanvas already draws an accurate
    "page/total" label on every physical page - so this inline Paragraph
    was both redundant and wrong on any multi-page report."""

    def test_no_hardcoded_page_count_paragraph(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'company_info': {},
            'transactions': [],
            'totals': {
                'total_income': 1150.0, 'total_expense': 230.0,
                'income_gst': 150.0, 'expense_gst': 30.0,
                'income_net': 1000.0, 'expense_net': 200.0,
            },
            'ending_balance': 920.0,
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_audit_trail(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        texts = [el.text for el in elements if hasattr(el, 'text')]
        assert not any("Page 1 of 1" in t for t in texts)
