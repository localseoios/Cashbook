"""
Font Helper Utilities for Cashbook Application

This module provides helper functions to easily create fonts with
consistent fallback behavior throughout the application.
"""

from typing import Tuple, Union
from tkinter import font as tkFont
from .font_manager import get_font_manager

class FontHelper:
    """Helper class for creating consistent fonts throughout the application."""
    
    @staticmethod
    def get_segoe_ui_font(size: int = 10, weight: str = 'normal', slant: str = 'roman') -> Tuple[str, int, str]:
        """Get Segoe UI font tuple with fallback."""
        return get_font_manager().get_font_tuple('Segoe UI', size, weight, slant)
    
    @staticmethod
    def get_arial_font(size: int = 10, weight: str = 'normal', slant: str = 'roman') -> Tuple[str, int, str]:
        """Get Arial font tuple with fallback."""
        return get_font_manager().get_font_tuple('Arial', size, weight, slant)
    
    @staticmethod
    def get_consolas_font(size: int = 10, weight: str = 'normal', slant: str = 'roman') -> Tuple[str, int, str]:
        """Get Consolas font tuple with fallback."""
        return get_font_manager().get_font_tuple('Consolas', size, weight, slant)
    
    @staticmethod
    def get_helvetica_font(size: int = 10, weight: str = 'normal', slant: str = 'roman') -> Tuple[str, int, str]:
        """Get Helvetica font tuple with fallback."""
        return get_font_manager().get_font_tuple('Helvetica', size, weight, slant)
    
    @staticmethod
    def create_font_object(family: str, size: int, weight: str = 'normal', slant: str = 'roman') -> tkFont.Font:
        """Create a tkinter Font object with fallback."""
        return get_font_manager().create_font(family, size, weight, slant)
    
    @staticmethod
    def get_standard_fonts() -> dict:
        """Get standard font configurations used throughout the application."""
        return {
            # Headers and titles
            'main_title': FontHelper.get_segoe_ui_font(20, 'bold'),
            'page_title': FontHelper.get_segoe_ui_font(18, 'bold'),
            'section_header': FontHelper.get_segoe_ui_font(16, 'bold'),
            'subsection_header': FontHelper.get_segoe_ui_font(14, 'bold'),
            
            # Body text
            'form_label': FontHelper.get_segoe_ui_font(11),
            'form_input': FontHelper.get_segoe_ui_font(11),
            'button_text': FontHelper.get_segoe_ui_font(10),
            'body_text': FontHelper.get_segoe_ui_font(10),
            
            # Data display
            'data_label': FontHelper.get_segoe_ui_font(12, 'bold'),
            'data_value': FontHelper.get_segoe_ui_font(12),
            'table_header': FontHelper.get_segoe_ui_font(10, 'bold'),
            'table_data': FontHelper.get_segoe_ui_font(9),
            
            # Special cases
            'small_text': FontHelper.get_segoe_ui_font(9),
            'help_text': FontHelper.get_segoe_ui_font(8),
            'code_text': FontHelper.get_consolas_font(9),
            'monospace': FontHelper.get_consolas_font(10),
            
            # Large display
            'large_emoji': FontHelper.get_segoe_ui_font(48),
            'large_number': FontHelper.get_segoe_ui_font(24, 'bold'),
        }
    
    @staticmethod
    def parse_font_string(font_string: str) -> Tuple[str, int, str]:
        """
        Parse a font string like 'Segoe UI 11 bold' into components.
        
        Args:
            font_string: Font string in format 'family size weight'
            
        Returns:
            Tuple of (family, size, weight)
        """
        parts = font_string.split()
        if len(parts) < 2:
            return FontHelper.get_segoe_ui_font()
        
        # Extract family name (may contain spaces)
        family = parts[0]
        size_str = parts[1]
        weight = 'normal'
        
        # Handle multi-word font names
        if not size_str.isdigit():
            for i, part in enumerate(parts[1:], 1):
                if part.isdigit():
                    family = ' '.join(parts[:i])
                    size_str = part
                    if i + 1 < len(parts):
                        weight = parts[i + 1]
                    break
        elif len(parts) > 2:
            weight = parts[2]
        
        try:
            size = int(size_str)
        except ValueError:
            size = 10
        
        return get_font_manager().get_font_tuple(family, size, weight)
    
    @staticmethod
    def convert_old_font_tuple(font_tuple: Union[Tuple, str]) -> Tuple[str, int, str]:
        """
        Convert old-style font tuples to use embedded fonts.
        
        Args:
            font_tuple: Old font tuple or string
            
        Returns:
            New font tuple with embedded font fallback
        """
        if isinstance(font_tuple, str):
            return FontHelper.parse_font_string(font_tuple)
        
        if isinstance(font_tuple, tuple):
            if len(font_tuple) == 2:
                family, size = font_tuple
                return get_font_manager().get_font_tuple(family, size)
            elif len(font_tuple) == 3:
                family, size, weight = font_tuple
                return get_font_manager().get_font_tuple(family, size, weight)
        
        # Fallback
        return FontHelper.get_segoe_ui_font()

# Convenience functions for common font operations
def font_tuple(family: str, size: int = 10, weight: str = 'normal', slant: str = 'roman') -> Tuple[str, int, str]:
    """Create a font tuple with embedded font fallback."""
    return FontHelper().get_font_manager().get_font_tuple(family, size, weight, slant)

def segoe_ui(size: int = 10, weight: str = 'normal') -> Tuple[str, int, str]:
    """Quick Segoe UI font tuple."""
    return FontHelper.get_segoe_ui_font(size, weight)

def arial(size: int = 10, weight: str = 'normal') -> Tuple[str, int, str]:
    """Quick Arial font tuple."""
    return FontHelper.get_arial_font(size, weight)

def consolas(size: int = 10, weight: str = 'normal') -> Tuple[str, int, str]:
    """Quick Consolas font tuple."""
    return FontHelper.get_consolas_font(size, weight)