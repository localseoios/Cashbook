"""Regression test for ReportFormatter.format_percentage rounding (issue #430).

format_percentage(value, decimals=0) used int(value), which truncates
toward zero instead of rounding - e.g. 49.9% displayed as "49%" instead
of the correct "50%". Callers passing already-rounded percentages with
the default decimals=0 would be off by one from the true value whenever
the fractional part was >= 0.5.
"""

import pytest

from model.reports.formatters import ReportFormatter


@pytest.mark.unit
class TestFormatPercentageRounding:
    def test_rounds_up_at_half_instead_of_truncating(self):
        assert ReportFormatter.format_percentage(49.9) == "50%"

    def test_rounds_down_below_half(self):
        assert ReportFormatter.format_percentage(49.4) == "49%"

    def test_exact_integer_unaffected(self):
        assert ReportFormatter.format_percentage(50.0) == "50%"

    def test_decimals_argument_still_uses_fixed_point_formatting(self):
        assert ReportFormatter.format_percentage(49.9, decimals=1) == "49.9%"
