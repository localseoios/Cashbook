"""
Font Helper Utilities for Cashbook Application

This module provides helper functions to easily create fonts with
consistent fallback behavior throughout the application.
"""

from typing import Tuple
from .font_manager import get_font_manager


class FontHelper:
    """Helper class for creating consistent fonts throughout the application."""

    @staticmethod
    def get_segoe_ui_font(size: int = 10, weight: str = 'normal', slant: str = 'roman') -> Tuple[str, int, str]:
        """Get Segoe UI font tuple with fallback."""
        return get_font_manager().get_font_tuple('Segoe UI', size, weight, slant)
