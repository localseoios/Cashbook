"""Regression test for Detailed Transaction Report PDF Total GST (issue #443).

_build_pdf_detailed()'s summary table only included Total Income/Total
Expense/Net Movement; the on-screen _format_detailed_report summary also
shows Total GST. A figure the user sees on screen silently disappeared
from the printed/exported version of the same report.
"""

import pytest
from reportlab.lib.styles import getSampleStyleSheet

from view.reports_main_frame import ReportsMainFrame


def _make_frame(db_path):
    frame = ReportsMainFrame.__new__(ReportsMainFrame)
    frame.db_path = db_path
    return frame


def _find_summary_table(elements):
    from reportlab.platypus import Table
    for el in reversed(elements):
        if isinstance(el, Table):
            return el._cellvalues
    return None


@pytest.mark.unit
class TestDetailedReportPdfSummary:
    def test_summary_includes_total_gst_row(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'grouped_transactions': {},
            'grand_totals': {
                'total_income': 1150.0,
                'total_expense': 230.0,
                'total_gst': 150.0,
                'net_movement': 920.0,
            },
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_detailed(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        summary_rows = _find_summary_table(elements)
        assert summary_rows is not None
        row_labels = [row[0] for row in summary_rows]
        assert "Total GST" in row_labels

        gst_row = summary_rows[row_labels.index("Total GST")]
        assert gst_row[1] == "150.00"


def _find_category_table(elements):
    from reportlab.platypus import Table
    for el in elements:
        if isinstance(el, Table):
            return el._cellvalues
    return None


@pytest.mark.unit
class TestDetailedReportPdfCategorySubtotalRounding:
    """Issue #450: the PDF category subtotal recomputed Gross as
    cat_total + cat_gst (sum of net + sum of gst), while the screen
    formatter sums each transaction's own gross_amount directly.
    net_amount/gst_amount/gross_amount are each independently rounded to
    2dp per-row by the v_transaction_gst SQL view rather than one derived
    from another, so summing net+gst can drift from summing gross_amount
    directly whenever a row's own net+gst doesn't exactly equal its gross."""

    def test_category_subtotal_gross_sums_gross_amount_not_net_plus_gst(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'grouped_transactions': {
                'income': {
                    'Sales': [
                        {'date': '2026-01-01', 'description': 'A',
                         'net_amount': 10.00, 'gst_amount': 0.00, 'gross_amount': 10.01},
                        {'date': '2026-01-02', 'description': 'B',
                         'net_amount': 10.00, 'gst_amount': 0.00, 'gross_amount': 10.01},
                    ],
                },
            },
            'grand_totals': {},
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_detailed(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        rows = _find_category_table(elements)
        subtotal_row = next(r for r in rows if r[0] == 'Subtotal')
        # Correct: sum of each row's own gross_amount (20.02), not
        # cat_total + cat_gst (20.00 - the pre-fix, drifted value).
        assert subtotal_row[4] == "20.02"


@pytest.mark.unit
class TestDetailedReportPdfNetMovementLabel:
    """Issue #454: the PDF summary showed the raw signed net_movement
    value labeled "Net Movement", while the screen formatter labels it
    "Net Profit"/"Net Loss" and displays abs(net_movement) - a negative
    PDF figure with no profit/loss label read ambiguously next to the
    labeled, absolute-value screen figure."""

    def test_negative_net_movement_shows_net_loss_label_and_abs_value(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'grouped_transactions': {},
            'grand_totals': {
                'total_income': 100.0,
                'total_expense': 300.0,
                'total_gst': 20.0,
                'net_movement': -200.0,
            },
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_detailed(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        summary_rows = _find_summary_table(elements)
        row_labels = [row[0] for row in summary_rows]
        assert "Net Loss" in row_labels
        assert "Net Movement" not in row_labels
        assert summary_rows[row_labels.index("Net Loss")][1] == "200.00"

    def test_positive_net_movement_shows_net_profit_label(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'grouped_transactions': {},
            'grand_totals': {
                'total_income': 300.0,
                'total_expense': 100.0,
                'total_gst': 20.0,
                'net_movement': 200.0,
            },
        }
        styles = getSampleStyleSheet()
        elements = frame._build_pdf_detailed(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        summary_rows = _find_summary_table(elements)
        row_labels = [row[0] for row in summary_rows]
        assert "Net Profit" in row_labels
        assert summary_rows[row_labels.index("Net Profit")][1] == "200.00"
