"""
Unit Tests for RBAC UI components, Dialogs, and Security Audit Viewer.
"""

import os
import pytest
import sqlite3
import tempfile

from model.rbac_schema import ensure_rbac_tables
from security.rbac_manager import RBACManager
from security.security_audit import log_security_event, get_recent_security_audits


@pytest.fixture
def temp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    with sqlite3.connect(path) as conn:
        conn.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Client'
            )
        """)
        conn.execute("INSERT INTO users (id, username, password, role) VALUES (1, 'admin', 'pass', 'Admin')")
        conn.execute("INSERT INTO users (id, username, password, role) VALUES (2, 'john_doe', 'pass', 'Client')")
        conn.commit()

    ensure_rbac_tables(path)
    yield path

    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


class TestRBACUIIntegration:
    def test_custom_role_creation_and_matrix_save(self, temp_db):
        """Test creating custom role and saving permissions to database."""
        with sqlite3.connect(temp_db) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO roles (name, is_system_role, description) VALUES ('Tax Accountant', 0, 'Custom role')")
            role_id = cursor.lastrowid

            cursor.execute("SELECT id FROM permissions WHERE code = 'reports:view'")
            perm_id = cursor.fetchone()[0]

            cursor.execute("INSERT INTO role_permissions (role_id, permission_id) VALUES (?, ?)", (role_id, perm_id))
            conn.commit()

            cursor.execute("SELECT COUNT(*) FROM role_permissions WHERE role_id = ?", (role_id,))
            assert cursor.fetchone()[0] == 1

    def test_audit_log_query_for_ui(self, temp_db):
        """Test querying audit logs formatted for UI treeview."""
        log_security_event(
            user_id=2,
            username='john_doe',
            action='delete_tx',
            resource='transactions',
            permission_checked='transactions:delete',
            granted=False,
            details='Denied in test',
            db_path=temp_db
        )

        logs = get_recent_security_audits(limit=50, db_path=temp_db)
        assert len(logs) == 1
        assert logs[0]['username'] == 'john_doe'
        assert logs[0]['permission_checked'] == 'transactions:delete'
        assert logs[0]['granted'] == 0
