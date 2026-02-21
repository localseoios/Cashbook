"""
Admin Panel Icon Manager
Provides consistent, cross-platform icons for the admin dashboard
Uses PNG icons where available, with text-based fallbacks
"""
import logging
import os
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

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
        'dashboard': '\u25a6',       # Square with fill
        'users': '\u263a',           # Smiley face
        'company': '\u2302',         # House
        'list': '\u2630',            # Trigram/menu
        'settings': '\u2699',        # Gear
        'backup': '\u25cf',          # Filled circle
        'help': '?',                 # Question mark
        'logout': '\u2192',          # Right arrow

        # Action icons
        'add': '+',                  # Plus sign
        'edit': '\u270e',            # Pencil
        'delete': '\u2715',          # X mark
        'refresh': '\u21bb',         # Clockwise arrow
        'search': '\u2315',          # Search/telephone recorder
        'save': '\u2713',            # Checkmark
        'cancel': '\u2715',          # X mark
        'export': '\u2197',          # Arrow up-right
        'import': '\u2199',          # Arrow down-left
        'chart': '\u2587',           # Block element
        'report': '\u2630',          # Trigram
        'lock': '\u2716',            # Heavy X
        'clean': '\u2718',           # Heavy X mark
        'optimize': '\u2699',        # Gear (same as settings)
        'vacuum': '\u2261',          # Triple bar
        'repair': '\u2692',          # Hammer and wrench
        'folder': '\u25a1',          # Square (folder)
        'restore': '\u21b6',         # Undo arrow

        # Status icons
        'success': '\u2713',         # Checkmark
        'warning': '!',              # Exclamation
        'error': '\u2715',           # X mark
        'info': 'i',                 # Info
        'online': '\u25cf',          # Filled circle
        'offline': '\u25cb',         # Empty circle
        'active': '\u25cf',          # Filled circle (green)
        'inactive': '\u25cb',        # Empty circle
        'new': '\u2605',             # Star
        'recent': '\u25cf',          # Filled circle (yellow)
        'old': '\u25cf',             # Filled circle (red)

        # Navigation/pagination icons
        'first': '\u23ee',           # Previous track
        'prev': '\u25c0',            # Left triangle
        'next': '\u25b6',            # Right triangle
        'last': '\u23ed',            # Next track
        'loading': '\u231b',         # Hourglass

        # Stats/data icons
        'size': '\u25a0',            # Filled square (storage)
        'transactions': '\u2261',    # Triple bar (list)
        'currency': '\u00a4',        # Currency sign
        'clock': '\u231a',           # Watch/clock
        'lightning': '\u26a1',       # High voltage (active)

        # Document icons
        'clipboard': '\u2630',       # Trigram
        'book': '\u2261',            # Triple bar
        'email': '\u2709',           # Envelope
        'bug': '\u2022',             # Bullet
        'lightbulb': '\u263c',       # Sun (idea)
        'logs': '\u2261',            # Triple bar

        # Cloud icons
        'cloud': '\u2601',           # Cloud
        'sync': '\u21bb',            # Clockwise arrow (refresh)
        'testing': '\u231b',         # Hourglass
    }

    # Icon to PNG file mapping (relative to resources folder)
    PNG_ICONS = {
        # Admin panel icons (from resources/admin/)
        'dashboard': 'admin/dashboard.png',
        'users': 'admin/users.png',
        'company': 'admin/company.png',
        'settings': 'admin/settings.png',
        'backup': 'admin/backup.png',
        'help': 'admin/help.png',
        'add': 'admin/add.png',
        'edit': 'admin/edit.png',
        'delete': 'admin/delete.png',
        'search': 'admin/search.png',
        'save': 'admin/save.png',
        'refresh': 'admin/refresh.png',
        'export': 'admin/export.png',
        'import': 'admin/import.png',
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
            logger.error(f"Error loading icon {icon_name}: {e}")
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

    def get_button_icon(
        self, icon_name: str
    ) -> Optional['ImageTk.PhotoImage']:
        """
        Get a PNG icon sized for buttons (16x16)

        Args:
            icon_name: Name of the icon

        Returns:
            PhotoImage or None if not available
        """
        return self.get_icon(icon_name, 'button')

    def get_card_icon(
        self, icon_name: str
    ) -> Optional['ImageTk.PhotoImage']:
        """
        Get a PNG icon sized for cards (24x24)

        Args:
            icon_name: Name of the icon

        Returns:
            PhotoImage or None if not available
        """
        return self.get_icon(icon_name, 'card')


# Singleton instance
_icon_manager = None


def get_icon_manager() -> AdminIconManager:
    """Get the singleton icon manager instance"""
    global _icon_manager
    if _icon_manager is None:
        _icon_manager = AdminIconManager()
    return _icon_manager
