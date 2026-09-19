"""Regression test for GST Return PDF category breakdown (issue #453).

_format_gst_return (screen) renders a full category/type/count/gross/
GST/net breakdown table sourced from results['by_category'], but
_build_pdf_gst_return never read or rendered it at all - silently
dropped from the PDF, which only showed box summaries + transactions
grouped by GST type.
"""

import pytest
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Table

from view.reports_main_frame import ReportsMainFrame


def _make_frame():
    return ReportsMainFrame.__new__(ReportsMainFrame)


def _base_results(by_category):
    return {
        'summary': {'boxes': {}},
        'period': {'from': '2026-01-01', 'to': '2026-01-31'},
        'company_info': {'company_name': 'Test Co', 'gst_number': 'GST-123'},
        'detailed_report': [],
        'detailed_totals': {},
        'by_category': by_category,
    }


@pytest.mark.unit
class TestGstReturnPdfCategoryBreakdown:
    def test_category_breakdown_table_is_rendered(self):
        frame = _make_frame()
        results = _base_results([
            {'category_name': 'Sales', 'type': 'income',
             'transaction_count': 3, 'total_gross': 1150.0,
             'total_gst': 150.0, 'total_net': 1000.0},
            {'category_name': 'Office Expenses', 'type': 'expense',
             'transaction_count': 2, 'total_gross': 230.0,
             'total_gst': 30.0, 'total_net': 200.0},
        ])
        styles = getSampleStyleSheet()

        elements = frame._build_pdf_gst_return(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        texts = [el.text for el in elements if hasattr(el, 'text')]
        assert any('GST Breakdown by Category' in t for t in texts)

        tables = [el for el in elements if isinstance(el, Table)]
        cat_table = next(
            t for t in tables
            if t._cellvalues[0] == ['Category', 'Type', 'Count', 'Gross', 'GST', 'Net']
        )
        rows = cat_table._cellvalues
        assert ['Sales', 'income', '3', '1,150.00', '150.00', '1,000.00'] in rows
        assert ['Office Expenses', 'expense', '2', '230.00', '30.00', '200.00'] in rows

    def test_no_category_breakdown_section_when_empty(self):
        frame = _make_frame()
        results = _base_results([])
        styles = getSampleStyleSheet()

        elements = frame._build_pdf_gst_return(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        texts = [el.text for el in elements if hasattr(el, 'text')]
        assert not any('GST Breakdown by Category' in t for t in texts)
