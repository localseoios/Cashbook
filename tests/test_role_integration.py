"""
Unit Tests for Dynamic System & Custom Role Integration across Database and UI.
"""

import os
import pytest
import sqlite3
import tempfile

from model.database import Database
from model.rbac_schema import ensure_rbac_tables
from security.rbac_manager import RBACManager


@pytest.fixture
def temp_users_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    with sqlite3.connect(path) as conn:
        conn.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Client',
                salt TEXT
            )
        """)
        conn.commit()

    ensure_rbac_tables(path)
    yield path

    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


class TestRoleIntegration:
    def test_get_available_roles(self, temp_users_db):
        """Verify Database.get_available_roles returns Admin and User system roles."""
        db = Database(users_db=temp_users_db)
        roles = db.get_available_roles()
        assert "Admin" in roles
        assert "User" in roles

    def test_add_user_with_system_role_syncs_junction_table(self, temp_users_db):
        """Adding a user with 'User' role should sync user_roles table."""
        db = Database(users_db=temp_users_db)
        user_id = db.add_user("std_user", "Password123!", "User")
        assert user_id > 0

        # Check users table
        with sqlite3.connect(temp_users_db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
            assert cursor.fetchone()[0] == "User"

            # Check user_roles junction table
            cursor.execute("""
                SELECT r.name
                FROM roles r
                JOIN user_roles ur ON r.id = ur.role_id
                WHERE ur.user_id = ?
            """, (user_id,))
            mapped_role = cursor.fetchone()
            assert mapped_role is not None
            assert mapped_role[0] == "User"

        # Check effective permissions via RBACManager
        perms = RBACManager.get_effective_permissions(user_id, db_path=temp_users_db)
        assert "journal:post" in perms
        assert "transactions:create" in perms

    def test_update_user_role_syncs_junction_table(self, temp_users_db):
        """Updating user role from User to Admin syncs user_roles."""
        db = Database(users_db=temp_users_db)
        user_id = db.add_user("test_user", "Password123!", "User")

        # Update role to Admin
        db.update_user(user_id, "test_user", role="Admin")

        with sqlite3.connect(temp_users_db) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.name
                FROM roles r
                JOIN user_roles ur ON r.id = ur.role_id
                WHERE ur.user_id = ?
            """, (user_id,))
            mapped_role = cursor.fetchone()
            assert mapped_role[0] == "Admin"

        perms = RBACManager.get_effective_permissions(user_id, db_path=temp_users_db)
        assert "admin:users_manage" in perms
