"""
Centralized Theme Manager for Cashbook Application

Provides theme-aware color detection used across views that need to
adapt to the current ttkbootstrap light/dark theme.
"""

from tkinter import ttk as _ttk


# =============================================================================
# THEME DETECTION
# =============================================================================

# All ttkbootstrap dark themes (substring match handles variants like 'darkly')
_DARK_THEME_KEYWORDS = ('dark', 'cyborg', 'solar', 'superhero', 'vapor', 'night')


def is_dark_theme():
    """Check if the current ttkbootstrap theme is a dark theme."""
    try:
        theme = _ttk.Style().theme_use().lower()
        return any(kw in theme for kw in _DARK_THEME_KEYWORDS)
    except Exception:
        return False


def get_theme_colors():
    """Return a dict of theme-aware UI colors for the current theme."""
    if is_dark_theme():
        return {
            'primary': '#2E7D32',
            'surface': '#2b3035',
            'card': '#343a40',
            'border': '#495057',
            'text': '#e9ecef',
            'text_secondary': '#adb5bd',
            'text_muted': '#8a9199',
            'canvas_bg': '#212529',
            'text_bg': '#2b3035',
            'popup_bg': '#2b2b2b',
            'popup_fg': '#e0e0e0',
            'sel_bg': '#0078d4',
            'sel_fg': '#ffffff',
        }
    return {
        'primary': '#2E7D32',
        'surface': '#FAFAFA',
        'card': '#FFFFFF',
        'border': '#E0E0E0',
        'text': '#1A1A1A',
        'text_secondary': '#424242',
        'text_muted': '#666666',
        'canvas_bg': '#FAFAFA',
        'text_bg': '#f8f9fa',
        'popup_bg': '#ffffff',
        'popup_fg': '#1a1a1a',
        'sel_bg': '#0078d4',
        'sel_fg': '#ffffff',
    }
