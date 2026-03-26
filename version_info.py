#!/usr/bin/env python3
"""
Centralized Version Information for Cashbook Application
Single source of truth for version, build date, authors, and copyright details
"""

import logging
import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Version Information
VERSION_MAJOR = 3
VERSION_MINOR = 55
VERSION_PATCH = 0
VERSION_BUILD = "20260312"  # YYYYMMDD format

# Build Information
BUILD_DATE = "March 12, 2026"
BUILD_TIME = "12:00:00 UTC"
BUILD_NUMBER = "2026.03.12.001"

# Application Information
APP_NAME = "Cashbook"
APP_TITLE = "Cashbook - Professional Financial Management"
APP_DESCRIPTION = "Complete financial management solution with cloud integration"
APP_COMPANY = "LocalSEO Development Team"

# Author Information
AUTHORS = [
    "Akash Hasendra (HMAHD)",
]
MAIN_AUTHOR = "Akash Hasendra"

# Copyright Information
COPYRIGHT_YEAR = "2026"
COPYRIGHT_HOLDER = "Cashbook Application"
COPYRIGHT_NOTICE = f"© {COPYRIGHT_YEAR} {COPYRIGHT_HOLDER}"

# License Information
LICENSE = "Proprietary"
LICENSE_NOTICE = "All rights reserved. This software is proprietary and confidential."

# Contact Information
SUPPORT_EMAIL = "support@cashbook.app"
WEBSITE = "https://cashbook.app"
DOCUMENTATION_URL = "https://docs.cashbook.app"

# Feature Information
FEATURES = [
    "Complete transaction management",
    "Multi-account support",
    "Advanced reporting",
    "Cloud integration (Dropbox, Google Drive, OneDrive, AWS S3)",
    "Import/Export capabilities",
    "Multi-currency support",
    "Comprehensive help system",
    "Guided tour for new users",
    "Keyboard shortcuts",
    "Context-sensitive help"
]

# System Requirements
MINIMUM_PYTHON_VERSION = "3.8"
RECOMMENDED_PYTHON_VERSION = "3.11"
SUPPORTED_PLATFORMS = ["Windows", "macOS", "Linux"]

# Database Information
DATABASE_VERSION = "1.2"
DATABASE_SCHEMA_VERSION = "20250627"


class VersionInfo:
    """Version information utility class"""

    @staticmethod
    def get_version_string() -> str:
        """Get formatted version string"""
        return f"{VERSION_MAJOR}.{VERSION_MINOR}.{VERSION_PATCH}"

    @staticmethod
    def get_full_version_string() -> str:
        """Get full version string with build"""
        return f"{VERSION_MAJOR}.{VERSION_MINOR}.{VERSION_PATCH}.{VERSION_BUILD}"

    @staticmethod
    def get_version_tuple() -> tuple:
        """Get version as tuple"""
        return (VERSION_MAJOR, VERSION_MINOR, VERSION_PATCH)

    @staticmethod
    def get_build_info() -> Dict[str, str]:
        """Get build information"""
        return {
            "version": VersionInfo.get_version_string(),
            "full_version": VersionInfo.get_full_version_string(),
            "build_date": BUILD_DATE,
            "build_time": BUILD_TIME,
            "build_number": BUILD_NUMBER
        }

    @staticmethod
    def get_app_info() -> Dict[str, str]:
        """Get application information"""
        return {
            "name": APP_NAME,
            "title": APP_TITLE,
            "description": APP_DESCRIPTION,
            "company": APP_COMPANY,
            "version": VersionInfo.get_version_string(),
            "copyright": COPYRIGHT_NOTICE
        }

    @staticmethod
    def get_author_info() -> Dict[str, Any]:
        """Get author information"""
        return {
            "main_author": MAIN_AUTHOR,
            "authors": AUTHORS,
            "copyright_year": COPYRIGHT_YEAR,
            "copyright_holder": COPYRIGHT_HOLDER,
            "copyright_notice": COPYRIGHT_NOTICE
        }

    @staticmethod
    def get_contact_info() -> Dict[str, str]:
        """Get contact information"""
        return {
            "support_email": SUPPORT_EMAIL,
            "website": WEBSITE,
            "documentation": DOCUMENTATION_URL
        }

    @staticmethod
    def get_system_info() -> Dict[str, Any]:
        """Get system requirements"""
        return {
            "minimum_python": MINIMUM_PYTHON_VERSION,
            "recommended_python": RECOMMENDED_PYTHON_VERSION,
            "platforms": SUPPORTED_PLATFORMS,
            "database_version": DATABASE_VERSION,
            "database_schema": DATABASE_SCHEMA_VERSION
        }

    @staticmethod
    def get_features() -> list:
        """Get feature list"""
        return FEATURES.copy()

    @staticmethod
    def get_about_text() -> str:
        """Get formatted about text"""
        return f"""
{APP_TITLE}

Version: {VersionInfo.get_version_string()}
Build Date: {BUILD_DATE}
Build Number: {BUILD_NUMBER}

{APP_DESCRIPTION}

Features:
{chr(10).join(f'• {feature}' for feature in FEATURES)}

{COPYRIGHT_NOTICE}
{LICENSE_NOTICE}

Contact: {SUPPORT_EMAIL}
Website: {WEBSITE}

Developed with ❤️ for better financial management.
        """.strip()

    @staticmethod
    def get_short_about_text() -> str:
        """Get short about text for dialogs"""
        return f"""
🏦 {APP_TITLE}

Version: {VersionInfo.get_version_string()}
Build Date: {BUILD_DATE}

{APP_DESCRIPTION}

Key Features:
• Complete transaction management
• Multi-account support
• Advanced reporting
• Cloud integration
• Import/Export capabilities

{COPYRIGHT_NOTICE}

Developed with ❤️ for better financial management.
        """.strip()

    @staticmethod
    def get_window_title(subtitle: str = None) -> str:
        """Get formatted window title"""
        if subtitle:
            return f"{APP_NAME} v{VersionInfo.get_version_string()} - {subtitle}"
        return f"{APP_NAME} v{VersionInfo.get_version_string()}"

    @staticmethod
    def get_status_bar_text() -> str:
        """Get status bar version text"""
        return f"{APP_NAME} v{VersionInfo.get_version_string()} | {COPYRIGHT_NOTICE}"

    @staticmethod
    def is_version_newer(other_version: str) -> bool:
        """Check if current version is newer than other version"""
        try:
            other_parts = [int(x) for x in other_version.split('.')]
            current_parts = [VERSION_MAJOR, VERSION_MINOR, VERSION_PATCH]

            for i in range(min(len(current_parts), len(other_parts))):
                if current_parts[i] > other_parts[i]:
                    return True
                elif current_parts[i] < other_parts[i]:
                    return False

            return len(current_parts) > len(other_parts)
        except Exception as e:
            logger.debug(f"Suppressed: {e}")
            return False

    @staticmethod
    def get_export_metadata() -> Dict[str, str]:
        """Get metadata for export files"""
        return {
            "application": APP_NAME,
            "version": VersionInfo.get_version_string(),
            "build_date": BUILD_DATE,
            "export_date": datetime.datetime.now().isoformat(),
            "format_version": "1.0"
        }


# Convenience functions for backward compatibility
def get_version():
    """Get version string"""
    return VersionInfo.get_version_string()


def get_build_date():
    """Get build date"""
    return BUILD_DATE


def get_copyright():
    """Get copyright notice"""
    return COPYRIGHT_NOTICE


def get_app_name():
    """Get application name"""
    return APP_NAME


# Version validation
if __name__ == "__main__":
    print("Cashbook Version Information")
    print("=" * 40)
    print(f"Version: {VersionInfo.get_version_string()}")
    print(f"Full Version: {VersionInfo.get_full_version_string()}")
    print(f"Build Date: {BUILD_DATE}")
    print(f"Build Number: {BUILD_NUMBER}")
    print(f"Copyright: {COPYRIGHT_NOTICE}")
    print("\nFeatures:")
    for feature in FEATURES:
        print(f"  • {feature}")
