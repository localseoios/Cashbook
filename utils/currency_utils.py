"""
Currency Utilities for UI Components
Provides easy-to-use currency formatting functions for UI elements
"""

from typing import Optional
from model.currency_manager import currency_service


class CurrencyFormatter:
    """Utility class for formatting currency in UI components"""
    
    @staticmethod
    def format_amount(amount: float, company_db_path: str = None, show_symbol: bool = True) -> str:
        """
        Format amount with appropriate currency
        
        Args:
            amount: The amount to format
            company_db_path: Path to company database (if None, uses USD)
            show_symbol: Whether to show currency symbol
            
        Returns:
            Formatted currency string
        """
        if company_db_path:
            return currency_service.format_company_amount(amount, company_db_path, show_symbol)
        else:
            # Fallback to USD formatting
            if show_symbol:
                return f"${amount:,.2f}"
            else:
                return f"{amount:,.2f}"
    
    @staticmethod
    def get_currency_symbol(company_db_path: str = None) -> str:
        """
        Get currency symbol for a company
        
        Args:
            company_db_path: Path to company database
            
        Returns:
            Currency symbol
        """
        if company_db_path:
            return currency_service.get_company_currency_symbol(company_db_path)
        else:
            return "$"  # Default to USD
    
    @staticmethod
    def get_currency_code(company_db_path: str = None) -> str:
        """
        Get currency code for a company
        
        Args:
            company_db_path: Path to company database
            
        Returns:
            Currency code (e.g., 'USD', 'EUR')
        """
        if company_db_path:
            return currency_service.get_company_currency(company_db_path)
        else:
            return "USD"  # Default to USD


class CurrencyAwareWidget:
    """Mixin class for widgets that need currency awareness"""
    
    def __init__(self, company_db_path: str = None):
        self.company_db_path = company_db_path
        self.currency_formatter = CurrencyFormatter()
    
    def format_amount(self, amount: float, show_symbol: bool = True) -> str:
        """Format amount using company currency"""
        return self.currency_formatter.format_amount(amount, self.company_db_path, show_symbol)
    
    def get_currency_symbol(self) -> str:
        """Get currency symbol for this widget's company"""
        return self.currency_formatter.get_currency_symbol(self.company_db_path)
    
    def get_currency_code(self) -> str:
        """Get currency code for this widget's company"""
        return self.currency_formatter.get_currency_code(self.company_db_path)
    

def format_currency(amount: float, company_db_path: str = None, show_symbol: bool = True) -> str:
    """
    Convenience function for formatting currency
    
    Args:
        amount: The amount to format
        company_db_path: Path to company database
        show_symbol: Whether to show currency symbol
        
    Returns:
        Formatted currency string
    """
    return CurrencyFormatter.format_amount(amount, company_db_path, show_symbol)


def get_currency_symbol(company_db_path: str = None) -> str:
    """
    Convenience function for getting currency symbol
    
    Args:
        company_db_path: Path to company database
        
    Returns:
        Currency symbol
    """
    return CurrencyFormatter.get_currency_symbol(company_db_path)


def get_currency_code(company_db_path: str = None) -> str:
    """
    Convenience function for getting currency code
    
    Args:
        company_db_path: Path to company database
        
    Returns:
        Currency code
    """
    return CurrencyFormatter.get_currency_code(company_db_path)


# Currency validation functions
def validate_amount(amount_str: str) -> tuple[bool, float]:
    """
    Validate and parse amount string
    
    Args:
        amount_str: String representation of amount
        
    Returns:
        Tuple of (is_valid, parsed_amount)
    """
    try:
        # Remove common currency symbols and whitespace
        cleaned = amount_str.replace('$', '').replace('€', '').replace('£', '').replace('¥', '').replace(',', '').strip()
        amount = float(cleaned)
        return True, amount
    except (ValueError, TypeError):
        return False, 0.0


def format_amount_input(amount_str: str, company_db_path: str = None) -> str:
    """
    Format amount input for display in entry fields
    
    Args:
        amount_str: Raw amount string
        company_db_path: Path to company database
        
    Returns:
        Formatted amount string without currency symbol
    """
    is_valid, amount = validate_amount(amount_str)
    if is_valid:
        return format_currency(amount, company_db_path, show_symbol=False)
    else:
        return amount_str  # Return original if invalid


# Export commonly used functions
__all__ = [
    'CurrencyFormatter',
    'CurrencyAwareWidget',
    'format_currency',
    'get_currency_symbol',
    'get_currency_code',
    'validate_amount',
    'format_amount_input',
]
