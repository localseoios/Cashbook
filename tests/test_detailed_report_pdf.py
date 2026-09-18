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
