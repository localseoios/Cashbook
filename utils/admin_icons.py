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

    TEXT_ICONS = {
        'dashboard': '[D]',
        'users': '[U]',
        'company': '[C]',
        'list': '[=]',
        'settings': '[S]',
        'backup': '[B]',
        'help': '?',
        'logout': '->',

        'add': '+',
        'edit': '[E]',
        'delete': 'X',
        'refresh': '[R]',
        'search': '[?]',
        'save': '[ok]',
        'cancel': 'X',
        'export': '[^]',
        'import': '[v]',
        'chart': '#',
        'report': '[=]',
        'lock': '[L]',
        'clean': '[CL]',
        'optimize': '[O]',
        'vacuum': '[V]',
        'repair': '[RP]',
        'folder': '[F]',
        'restore': '[<]',

        'success': 'OK',
        'warning': '!',
        'error': 'X',
        'info': 'i',
        'online': '(o)',
        'offline': '( )',
        'active': '(o)',
        'inactive': '( )',
        'new': '[*]',
        'recent': '(o)',
        'old': '(o)',

        'first': '|<',
        'prev': '<',
        'next': '>',
        'last': '>|',
        'loading': '[...]',

        'size': '[#]',
        'transactions': '[=]',
        'currency': '$',
        'clock': '[T]',
        'lightning': '[!]',

        'clipboard': '[=]',
        'book': '[=]',
        'email': '[@]',
        'bug': '[b]',
        'lightbulb': '[i]',
        'logs': '[=]',

        'cloud': '[~]',
        'sync': '[R]',
        'testing': '[...]',

        'eye_open': 'Show',
        'eye_closed': 'Hide',
        'document': 'Doc',
        'link': '->',
        'keyboard': 'Key',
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
        'eye': 'admin/eye.png',
        'hidden': 'admin/hidden.png',
        'user': 'admin/user.png',
        'companies': 'admin/companies.png',
        'system': 'admin/system.png',
        'backup_icon': 'admin/backup_icon.png',
    }

    def __init__(self):
        self._icon_cache: Dict[str, 'ImageTk.PhotoImage'] = {}
        self._resources_path = self._find_resources_path()

    def _find_resources_path(self) -> str:
        """Find the resources folder path (works in dev and PyInstaller EXE)."""
        try:
            from utils.app_initialization import get_resource_path
            path = get_resource_path('resources')
            if os.path.exists(path):
                return path
        except ImportError:
            pass

        # Fallback for dev environment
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
            logger.debug(f"Could not load image: {icon_path}")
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
        return self.TEXT_ICONS.get(icon_name, '[ ]')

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
            'good': ('(o)', '#28a745'),
            'online': ('(o)', '#28a745'),
            'warning': ('(!)', '#ffc107'),
            'error': ('(x)', '#dc3545'),
            'offline': ('( )', '#6c757d'),
        }
        return status_map.get(status, ('(o)', '#6c757d'))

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
