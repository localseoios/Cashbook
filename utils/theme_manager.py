"""
Centralized Theme Manager for Cashbook Application

Provides consistent colors, fonts, and styling constants across all views.
Import and use these constants instead of hardcoding hex values and font tuples.
"""

import platform
from tkinter import ttk as _ttk


# =============================================================================
# COLOR PALETTE
# =============================================================================

class Colors:
    """Centralized color definitions for the application."""

    # --- Primary Palette ---
    PRIMARY = "#3498db"          # Primary accent blue
    PRIMARY_DARK = "#2980b9"     # Darker blue for hover/active states
    PRIMARY_LIGHT = "#e6f2ff"    # Light blue for selections/highlights
    SECONDARY = "#2c3e50"        # Dark navy for headings

    # --- Semantic Colors ---
    SUCCESS = "#27ae60"          # Green - income, success states
    SUCCESS_DARK = "#006400"     # Dark green for text on light green bg
    SUCCESS_LIGHT = "#e8f5e9"    # Light green background
    SUCCESS_ROW = "#f0fff0"      # Very light green for income rows

    DANGER = "#e74c3c"           # Red - expenses, errors, danger
    DANGER_DARK = "#8b0000"      # Dark red for text on light red bg
    DANGER_LIGHT = "#fde8e8"     # Light red background
    DANGER_ROW = "#fff5f5"       # Very light red for expense rows

    WARNING = "#f39c12"          # Yellow/Orange - warnings
    WARNING_LIGHT = "#fff3cd"    # Light warning background

    INFO = "#17a2b8"             # Teal - info states
    INFO_LIGHT = "#d1ecf1"       # Light info background

    # --- Text Colors ---
    TEXT_PRIMARY = "#333333"      # Main text
    TEXT_SECONDARY = "#666666"    # Secondary/muted text
    TEXT_MUTED = "#6b7280"        # Gray labels, hints
    TEXT_DARK = "#374151"         # Dark gray text
    TEXT_DISABLED = "#999999"     # Disabled state

    # --- Background Colors ---
    BG_WHITE = "#ffffff"          # White background
    BG_LIGHT = "#f8f9fa"          # Light gray background (cards, panels)
    BG_SUBTLE = "#f0f0f0"         # Subtle gray (alternating rows, borders)
    BG_ELEVATED = "#e9ecef"       # Elevated surfaces
    BG_DARK = "#343a40"           # Dark background

    # --- Border Colors ---
    BORDER = "#dee2e6"            # Default border
    BORDER_LIGHT = "#e0e0e0"      # Light border
    BORDER_DARK = "#adb5bd"       # Dark border

    # --- Status/Tag Colors ---
    SPLIT_BG = "#e3f2fd"          # Light blue for split transactions
    SELECTED_BG = "#e6f2ff"       # Selection highlight
    RECONCILED = "#28a745"        # Green checkmark
    PENDING = "#ffc107"           # Yellow pending

    # --- Accent Colors ---
    PURPLE = "#7c3aed"            # Purple accent
    PURPLE_LIGHT = "#ede9fe"      # Light purple
    ORANGE = "#F57C00"            # Orange accent


# =============================================================================
# FONT DEFINITIONS
# =============================================================================

def _font_family():
    """Get the primary font family based on platform."""
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    elif system == "Darwin":
        return "Helvetica"
    else:
        return "Arial"


class Fonts:
    """Centralized font definitions for the application."""

    FAMILY = _font_family()
    MONO = "Consolas" if platform.system() == "Windows" else "Monaco"

    # --- Heading Fonts ---
    H1 = (FAMILY, 24, "bold")        # Main page titles
    H2 = (FAMILY, 18, "bold")        # Section headers
    H3 = (FAMILY, 16, "bold")        # Subsection headers
    H4 = (FAMILY, 14, "bold")        # Card titles, major labels
    H5 = (FAMILY, 12, "bold")        # Secondary headers

    # --- Body Fonts ---
    TITLE = (FAMILY, 14, "bold")     # Dialog/card titles
    SUBTITLE = (FAMILY, 11, "bold")  # Section subtitles, form labels
    BODY = (FAMILY, 10)              # Standard UI text
    BODY_BOLD = (FAMILY, 10, "bold") # Emphasized body text
    BODY_LARGE = (FAMILY, 11)        # Form labels, important text
    SMALL = (FAMILY, 9)              # Small text, descriptions
    CAPTION = (FAMILY, 8)            # Extra small, hints, footer

    # --- Special Fonts ---
    BUTTON = (FAMILY, 10, "bold")    # Button text
    HEADING = (FAMILY, 10, "bold")   # Table headings
    MONO_BODY = (MONO, 10)           # Code/monospace text
    MONO_SMALL = (MONO, 9)           # Small monospace


# =============================================================================
# TREEVIEW TAG CONFIGURATIONS
# =============================================================================

class TreeviewTags:
    """Standard tag configurations for treeview widgets."""

    @staticmethod
    def get_transaction_tags():
        """Get tag configurations for transaction treeview styling."""
        return {
            "income": {"background": Colors.SUCCESS_ROW, "foreground": Colors.SUCCESS_DARK},
            "expense": {"background": Colors.DANGER_ROW, "foreground": Colors.DANGER_DARK},
            "income_alt": {"background": Colors.BG_WHITE, "foreground": Colors.SUCCESS_DARK},
            "expense_alt": {"background": Colors.BG_SUBTLE, "foreground": Colors.DANGER_DARK},
            "categorized": {},
            "uncategorized": {"foreground": Colors.TEXT_MUTED},
            "split": {"background": Colors.SPLIT_BG},
            "selected": {"background": Colors.SELECTED_BG},
        }


# =============================================================================
# STYLE HELPERS
# =============================================================================

class Styles:
    """Common style configurations for widgets."""

    # Button padding
    BUTTON_PADDING = (10, 5)
    DIALOG_PADDING = 20
    SECTION_PADDING = 10

    # Standard widget sizes
    ENTRY_WIDTH = 50
    COMBOBOX_WIDTH = 30

    # Card/panel styling
    CARD_BG = Colors.BG_WHITE
    CARD_BORDER = Colors.BORDER_LIGHT
    CARD_RADIUS = 8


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
