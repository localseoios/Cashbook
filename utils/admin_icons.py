"""
Admin Panel Icon Manager
Provides consistent, cross-platform icons for the admin dashboard
Uses PNG icons where available, with text-based fallbacks
"""
import os
from typing import Dict, Optional, Tuple

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class AdminIconManager:
    """
    Manages icons for the admin panel with support for:
    - PNG icons from resources folder
    - Text-based fallback symbols
    - Consistent sizing across the application
    """

    # Icon size configurations
    ICON_SIZES = {
        'nav': (20, 20),
        'button': (16, 16),
        'card': (24, 24),
        'large': (32, 32),
        'status': (12, 12),
    }

    # Text-based icon symbols (cross-platform compatible)
    TEXT_ICONS = {
        # Navigation icons
        'dashboard': '\u25a6',
        'users': '\u263a',
        'company': '\u2302',
        'list': '\u2630',
        'settings': '\u2699',
        'backup': '\u25cf',
        'help': '?',
        'logout': '\u2192',

        # Action icons
        'add': '+',
        'edit': '\u270e',
        'delete': '\u2715',
        'refresh': '\u21bb',
        'search': '\u2315',
        'save': '\u2713',
        'cancel': '\u2715',
        'export': '\u2197',
        'import': '\u2199',
        'chart': '\u2587',
        'report': '\u2630',
        'lock': '\u2716',
        'clean': '\u2718',

        # Status icons
        'success': '\u2713',
        'warning': '!',
        'error': '\u2715',
        'info': 'i',
        'online': '\u25cf',
        'offline': '\u25cb',
    }

    # Icon to PNG file mapping (relative to resources folder)
    PNG_ICONS = {
        'dashboard': 'Data Management/icons8-dashboard-48.png',
        'categories': 'Data Management/icons8-categories-48.png',
        'account': 'Data Management/icons8-bank-account-48.png',
        'chart': 'Analysis/icons8-chart-48.png',
        'report': 'Analysis/icons8-report-48.png',
        'help': 'Help/icons8-help-48.png',
        'add': 'Transaction/icons8-add-48.png',
        'edit': 'Transaction/icons8-edit-48.png',
        'delete': 'Transaction/icons8-delete-48.png',
        'import': 'Import Export/icons8-import-48.png',
        'export': 'Import Export/icons8-export-48.png',
        'search': 'icons/icons8-search-48.png',
        'filter': 'icons/icons8-filter-48.png',
    }

    def __init__(self):
        self._icon_cache: Dict[str, 'ImageTk.PhotoImage'] = {}
        self._resources_path = self._find_resources_path()

    def _find_resources_path(self) -> str:
        """Find the resources folder path"""
        possible_paths = [
            os.path.join(
                os.path.dirname(os.path.dirname(__file__)), 'resources'
            ),
            os.path.join(os.path.abspath('.'), 'resources'),
            'resources',
        ]

        for path in possible_paths:
            if os.path.exists(path):
                return path

        return 'resources'

    def get_icon(
        self, icon_name: str, size: str = 'nav'
    ) -> Optional['ImageTk.PhotoImage']:
        """
        Get a PNG icon if available

        Args:
            icon_name: Name of the icon (e.g., 'dashboard', 'users')
            size: Size category ('nav', 'button', 'card', 'large', 'status')

        Returns:
            PhotoImage or None if not available
        """
        if not PIL_AVAILABLE:
            return None

        cache_key = f"{icon_name}_{size}"
        if cache_key in self._icon_cache:
            return self._icon_cache[cache_key]

        if icon_name not in self.PNG_ICONS:
            return None

        icon_path = os.path.join(
            self._resources_path, self.PNG_ICONS[icon_name]
        )
        if not os.path.exists(icon_path):
            return None

        try:
            target_size = self.ICON_SIZES.get(size, (20, 20))
            image = Image.open(icon_path)
            image = image.resize(target_size, Image.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            self._icon_cache[cache_key] = photo
            return photo
        except Exception as e:
            print(f"Error loading icon {icon_name}: {e}")
            return None

    def get_text_icon(self, icon_name: str) -> str:
        """
        Get a text-based icon symbol

        Args:
            icon_name: Name of the icon

        Returns:
            Unicode symbol string
        """
        # Default to empty square
        return self.TEXT_ICONS.get(icon_name, '\u25a1')

    def get_nav_text(self, icon_name: str, label: str) -> str:
        """
        Get navigation button text with icon prefix

        Args:
            icon_name: Name of the icon
            label: Text label for the button

        Returns:
            Formatted text with icon prefix
        """
        icon = self.get_text_icon(icon_name)
        return f"  {icon}   {label}"

    def get_status_indicator(self, status: str) -> Tuple[str, str]:
        """
        Get status indicator symbol and color

        Args:
            status: Status type ('good', 'warning', 'error', 'online')

        Returns:
            Tuple of (symbol, color_name)
        """
        status_map = {
            'good': ('\u25cf', '#28a745'),
            'online': ('\u25cf', '#28a745'),
            'warning': ('\u25cf', '#ffc107'),
            'error': ('\u25cf', '#dc3545'),
            'offline': ('\u25cb', '#6c757d'),
        }
        return status_map.get(status, ('\u25cf', '#6c757d'))


# Singleton instance
_icon_manager = None


def get_icon_manager() -> AdminIconManager:
    """Get the singleton icon manager instance"""
    global _icon_manager
    if _icon_manager is None:
        _icon_manager = AdminIconManager()
    return _icon_manager
