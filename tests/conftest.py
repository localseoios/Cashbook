"""Shared pytest fixtures for Cashbook tests.

Provides reusable fixtures for database setup/teardown, model instances,
tkinter root windows, and settings managers. Existing unittest-based tests
continue to work unchanged — these fixtures are for new pytest-style tests
and can be gradually adopted.
"""

import locale
import os
import sys
import tempfile

import pytest

# Ensure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# ttkbootstrap.dialogs.dialogs calls locale.setlocale(LC_TIME, "") at import
# time to read the environment's default locale; on a system without that
# locale installed (common in minimal CI/sandbox images) this raises
# locale.Error and breaks collection for every test that imports any
# view.* module touching ttkbootstrap - unrelated to the code under test.
# Fall back to the always-available 'C' locale instead of crashing.
_original_setlocale = locale.setlocale


def _setlocale_with_fallback(category, loc=None):
    try:
        return _original_setlocale(category, loc)
    except locale.Error:
        return _original_setlocale(category, 'C')


locale.setlocale = _setlocale_with_fallback

from model.database import Database
from security.security_context import SecurityContext

# Most model-layer tests call @require_permission-guarded methods (add_transaction,
# create_account, etc.) directly, with no authenticated SecurityContext session.
# Production code denies that by default; explicitly opt the whole test suite
# into the "system" bypass instead of requiring every test/fixture to log in.
SecurityContext.enable_system_mode()


# ---------------------------------------------------------------------------
# Session-scoped artifact cleanup
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True, scope="session")
def cleanup_db_artifacts():
    """Clean up .db-wal and .db-shm artifacts after test session."""
    yield
    # Post-session cleanup: remove WAL/SHM files from project root and tests/
    for search_dir in [os.path.dirname(__file__), os.path.join(os.path.dirname(__file__), "..")]:
        if not os.path.isdir(search_dir):
            continue
        for f in os.listdir(search_dir):
            if f.endswith(("-wal", "-shm")) and ".db" in f:
                path = os.path.join(search_dir, f)
                try:
                    os.remove(path)
                except OSError:
                    pass


# ---------------------------------------------------------------------------
# Pytest markers registration
# ---------------------------------------------------------------------------

def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no external dependencies)")
    config.addinivalue_line("markers", "integration: Integration tests (may use real DB)")
    config.addinivalue_line("markers", "ui: UI tests requiring tkinter root window")


# ---------------------------------------------------------------------------
# Database fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def company_db(tmp_path):
    """Create a temporary company database with all tables initialized.

    Yields the path to the database file. The file is automatically
    cleaned up after the test.
    """
    db = Database()
    # Use tmp_path so the DB is isolated per-test and auto-cleaned
    db_path = str(tmp_path / "test_company.db")
    # init_company_db creates at cwd; we call with a temp name then move
    temp_name = f"_pytest_company_{os.getpid()}"
    created_path = db.init_company_db(temp_name)
    # Move to tmp_path for proper isolation
    if created_path and os.path.exists(created_path):
        os.replace(created_path, db_path)
    yield db_path
    # Cleanup WAL/SHM files if present
    for suffix in ("", "-wal", "-shm"):
        path = db_path + suffix
        if os.path.exists(path):
            os.remove(path)


@pytest.fixture
def users_db(tmp_path):
    """Create a temporary users database.

    Yields the path to the database file.
    """
    db = Database()
    original_users_db = getattr(db, "users_db", "users.db")
    db_path = str(tmp_path / "test_users.db")
    db.users_db = db_path
    db.init_users_db()
    yield db_path
    db.users_db = original_users_db
    for suffix in ("", "-wal", "-shm"):
        path = db_path + suffix
        if os.path.exists(path):
            os.remove(path)


# ---------------------------------------------------------------------------
# Model fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def account_model(company_db):
    """Provide an Account model instance connected to a test database."""
    from model.account import Account
    return Account(company_db)


@pytest.fixture
def category_model(company_db):
    """Provide a Category model instance connected to a test database."""
    from model.category import Category
    return Category(company_db)


@pytest.fixture
def transaction_manager(company_db):
    """Provide a TransactionManager instance connected to a test database."""
    from model.transaction import TransactionManager
    return TransactionManager(company_db)


# ---------------------------------------------------------------------------
# Settings fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def settings_manager():
    """Provide a SettingsManager instance.

    Resets the singleton after the test to avoid leaking state.
    """
    from model.application_settings import SettingsManager
    from utils.singleton import Singleton
    sm = SettingsManager()
    yield sm
    # Reset singleton so other tests get a fresh instance
    Singleton._instances.pop(SettingsManager, None)


# ---------------------------------------------------------------------------
# UI fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tk_root():
    """Create and destroy a Tk root window for UI tests.

    Tests using this fixture should be marked with @pytest.mark.ui.
    """
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()  # Hide the window during tests
    yield root
    root.destroy()
