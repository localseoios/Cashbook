"""
Unified Report Formatters
Single source of truth for all report formatting functions
"""
from datetime import datetime
from typing import Union, Optional
from model.application_settings import SettingsManager


# Report version for cache invalidation
REPORT_VERSION = "3.0"


class ReportFormatter:
    """
    Centralized formatting utilities for all reports.
    Ensures consistency between preview and export.
    """

    @staticmethod
    def format_currency(amount: Union[int, float],
                        show_brackets: bool = True,
                        include_symbol: bool = False) -> str:
        """
        Format amount as currency.

        Args:
            amount: The amount to format
            show_brackets: If True, show negative numbers in brackets
            include_symbol: If True, prefix with $

        Returns:
            Formatted currency string

        Examples:
            16,789.85
            (610.24) for negative when show_brackets=True
            -610.24 for negative when show_brackets=False
            $16,789.85 when include_symbol=True
        """
        if amount is None:
            amount = 0

        prefix = "$" if include_symbol else ""

        if amount < 0 and show_brackets:
            return f"{prefix}({abs(amount):,.2f})"
        elif amount < 0:
            return f"-{prefix}{abs(amount):,.2f}"
        return f"{prefix}{amount:,.2f}"

    @staticmethod
    def format_percentage(value: Union[int, float],
                          decimals: int = 0) -> str:
        """
        Format as percentage.

        Args:
            value: The percentage value
            decimals: Number of decimal places

        Returns:
            Formatted percentage string (e.g., "43%", "15.5%")
        """
        if value is None:
            value = 0

        if decimals == 0:
            return f"{int(value)}%"
        return f"{value:.{decimals}f}%"

    @staticmethod
    def format_date(date_str: str, output_format: str = "%d/%m/%Y") -> str:
        """
        Format date string.

        Args:
            date_str: Input date (YYYY-MM-DD or DD/MM/YYYY)
            output_format: Desired output format

        Returns:
            Formatted date string (default: DD/MM/YYYY)
        """
        if not date_str:
            return ""

        # Already in correct format
        if '/' in date_str and output_format == "%d/%m/%Y":
            return date_str

        try:
            # Try parsing YYYY-MM-DD
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            return date_obj.strftime(output_format)
        except ValueError:
            try:
                # Try parsing DD/MM/YYYY
                date_obj = datetime.strptime(date_str, '%d/%m/%Y')
                return date_obj.strftime(output_format)
            except ValueError:
                return date_str

    @staticmethod
    def format_date_short(date_str: str) -> str:
        """
        Format date with short year (DD/MM/YY).

        Args:
            date_str: Input date string

        Returns:
            Short format date (e.g., "19/09/25")
        """
        return ReportFormatter.format_date(date_str, "%d/%m/%y")

    @staticmethod
    def format_gst_rate(gst_percentage: Union[int, float]) -> str:
        """
        Format GST rate as percentage.

        Args:
            gst_percentage: GST rate

        Returns:
            Formatted GST rate (e.g., "15%", "0%")
        """
        if gst_percentage is None:
            gst_percentage = 0
        return f"{int(gst_percentage)}%"

    @staticmethod
    def format_header(company_name: str, report_name: str,
                      account: str, date_from: str, date_to: str) -> dict:
        """
        Generate standard report header.

        Returns:
            Dict with header components
        """
        return {
            'title': f"{company_name} - {report_name}",
            'account': account,
            'date_from': ReportFormatter.format_date(date_from),
            'date_to': ReportFormatter.format_date(date_to),
            'period': f"{ReportFormatter.format_date(date_from)} to {ReportFormatter.format_date(date_to)}"
        }

    @staticmethod
    def format_footer(page_num: int = 1, total_pages: int = 1) -> dict:
        """
        Generate standard report footer.

        Returns:
            Dict with footer components
        """
        return {
            'page_text': f"Page {page_num} of {total_pages}",
            'printed_text': f"Printed: {SettingsManager().format_date(datetime.now())}",
            'printed_datetime': f"{SettingsManager().format_date(datetime.now())} {datetime.now().strftime('%H:%M')}"
        }

    @staticmethod
    def truncate_text(text: str, max_length: int,
                      suffix: str = "...") -> str:
        """
        Truncate text to maximum length.

        Args:
            text: Text to truncate
            max_length: Maximum length
            suffix: Suffix to add if truncated

        Returns:
            Truncated text
        """
        if not text:
            return ""

        if len(text) <= max_length:
            return text

        return text[:max_length - len(suffix)] + suffix

    @staticmethod
    def format_number(value: Union[int, float],
                      decimals: int = 2,
                      thousands_sep: bool = True) -> str:
        """
        Format a number with optional thousands separator.

        Args:
            value: Number to format
            decimals: Decimal places
            thousands_sep: Include thousands separator

        Returns:
            Formatted number string
        """
        if value is None:
            value = 0

        if thousands_sep:
            return f"{value:,.{decimals}f}"
        return f"{value:.{decimals}f}"


# GST Calculation utilities
class GSTCalculator:
    """GST calculation utilities"""

    @staticmethod
    def calculate_gst_from_gross(gross_amount: float,
                                  gst_percentage: float) -> float:
        """
        Calculate GST amount from GST-inclusive gross amount.

        Formula: GST = Gross × (GST% / (100 + GST%))

        Args:
            gross_amount: GST-inclusive amount
            gst_percentage: GST rate (e.g., 15 for 15%)

        Returns:
            GST amount (rounded to 2 decimal places)
        """
        if gst_percentage <= 0:
            return 0.0

        from decimal import Decimal, ROUND_HALF_UP
        amt = Decimal(str(gross_amount))
        rate = Decimal(str(gst_percentage))
        gst = amt * (rate / (Decimal('100') + rate))
        return float(gst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

    @staticmethod
    def calculate_net_from_gross(gross_amount: float,
                                  gst_percentage: float) -> float:
        """
        Calculate net amount from GST-inclusive gross amount.

        Formula: Net = Gross - GST

        Args:
            gross_amount: GST-inclusive amount
            gst_percentage: GST rate

        Returns:
            Net amount (rounded to 2 decimal places)
        """
        from decimal import Decimal, ROUND_HALF_UP
        gst = GSTCalculator.calculate_gst_from_gross(gross_amount, gst_percentage)
        net = Decimal(str(gross_amount)) - Decimal(str(gst))
        return float(net.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

    @staticmethod
    def calculate_gross_from_net(net_amount: float,
                                  gst_percentage: float) -> float:
        """
        Calculate GST-inclusive gross from net amount.

        Formula: Gross = Net × (1 + GST%/100)

        Args:
            net_amount: GST-exclusive amount
            gst_percentage: GST rate

        Returns:
            Gross amount (rounded to 2 decimal places)
        """
        if gst_percentage <= 0:
            return net_amount

        net = Decimal(str(net_amount))
        rate = Decimal(str(gst_percentage))
        gross = net * (Decimal('1') + rate / Decimal('100'))
        return float(gross.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

    @staticmethod
    def calculate_gst_from_net(net_amount: float,
                                gst_percentage: float) -> float:
        """
        Calculate GST amount from net amount.

        Formula: GST = Net × (GST%/100)

        Args:
            net_amount: GST-exclusive amount
            gst_percentage: GST rate

        Returns:
            GST amount (rounded to 2 decimal places)
        """
        if gst_percentage <= 0:
            return 0.0

        net = Decimal(str(net_amount))
        rate = Decimal(str(gst_percentage))
        gst = net * (rate / Decimal('100'))
        return float(gst.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


# Convenience functions for backward compatibility
def format_currency(amount, show_brackets=True, include_symbol=False):
    return ReportFormatter.format_currency(amount, show_brackets, include_symbol)


def format_percentage(value, decimals=0):
    return ReportFormatter.format_percentage(value, decimals)


def format_date(date_str, output_format="%d/%m/%Y"):
    return ReportFormatter.format_date(date_str, output_format)


def format_gst_rate(gst_percentage):
    return ReportFormatter.format_gst_rate(gst_percentage)
