"""Regression test for Cash Flow PDF summary-block styling (issue #455).

_build_pdf_cash_flow computed summary_start = len(data) - 3 to mark the
3-row summary block (Net Increase/(Decrease) in Cash, Opening Cash
Balance, Closing Cash Balance) but never referenced it afterward -
"Opening Cash Balance" ended up with no distinguishing style at all,
suggesting an intended summary-section background/style was dropped
mid-development.
"""

import pytest
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Table

from view.reports_main_frame import ReportsMainFrame


def _make_frame(db_path):
    frame = ReportsMainFrame.__new__(ReportsMainFrame)
    frame.db_path = db_path
    frame.get_report_company_info = lambda: {}
    frame._format_currency = lambda amount, show_symbol=True: f"{amount:,.2f}"
    return frame


@pytest.mark.unit
class TestCashFlowPdfSummaryBlockStyling:
    def test_opening_and_closing_balance_rows_share_summary_background(self, company_db):
        frame = _make_frame(company_db)
        results = {
            'header': {'date_from': '2026-01-01', 'date_to': '2026-01-31'},
            'company_info': {},
            'opening_balance': 1000.0,
            'operating': {}, 'net_operating': 0.0,
            'investing': {}, 'net_investing': 0.0,
            'financing': {}, 'net_financing': 0.0,
            'total_net_cash_flow': 200.0,
            'closing_balance': 1200.0,
        }
        styles = getSampleStyleSheet()

        elements = frame._build_pdf_cash_flow(
            results, [], styles['Title'], styles['Heading2'], styles
        )

        table = next(el for el in elements if isinstance(el, Table))
        rows = table._cellvalues
        net_idx = next(i for i, r in enumerate(rows) if r[0] == 'Net Increase/(Decrease) in Cash')
        closing_idx = next(i for i, r in enumerate(rows) if r[0] == 'Closing Cash Balance')

        # BACKGROUND commands are stored separately in _bkgrndcmds, not
        # reflected in _cellStyles[...].background (which stays the
        # default 'white' regardless) - so this checks the actual applied
        # command range instead. The fix for #455's dropped summary_start
        # usage must add a BACKGROUND command spanning the full 3-row
        # summary block (from the "Net Increase" row through the final
        # "Closing Cash Balance" row).
        from reportlab.lib import colors
        expected_bg = colors.Color(0.95, 0.95, 0.95)
        matching = [
            cmd for cmd in table._bkgrndcmds
            if cmd[0] == 'BACKGROUND' and cmd[3] == expected_bg
            and cmd[1][1] == net_idx
        ]
        assert matching, f"No BACKGROUND command starting at row {net_idx}: {table._bkgrndcmds}"
        end_row = matching[0][2][1]
        assert end_row in (closing_idx, -1)
