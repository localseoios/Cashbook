"""
Unit Tests for RBAC Engine, SecurityContext, Decorators, and Security Audit Logging.
"""

import os
import pytest
import sqlite3
import tempfile

from model.rbac_schema import ensure_rbac_tables, ATOMIC_PERMISSIONS, SYSTEM_ROLES
from security.security_context import SecurityContext, UserSession, PermissionDeniedError, require_permission
from security.rbac_manager import RBACManager
from security.security_audit import log_security_event, get_recent_security_audits


@pytest.fixture
def temp_users_db():
    """Creates a temporary users.db with standard RBAC seed data."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    # Initialize users table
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
        conn.execute("INSERT INTO users (id, username, password, role) VALUES (1, 'admin_user', 'pass', 'Admin')")
        conn.execute("INSERT INTO users (id, username, password, role) VALUES (2, 'acct_user', 'pass', 'Client')")
        conn.execute("INSERT INTO users (id, username, password, role) VALUES (3, 'viewer_user', 'pass', 'Client')")
        conn.commit()

    ensure_rbac_tables(path)

    # Map roles
    with sqlite3.connect(path) as conn:
        acct_role_id = conn.execute("SELECT id FROM roles WHERE name = 'Accountant'").fetchone()[0]
        conn.execute("INSERT OR REPLACE INTO user_roles (user_id, role_id) VALUES (2, ?)", (acct_role_id,))

        viewer_role_id = conn.execute("SELECT id FROM roles WHERE name = 'Client Viewer'").fetchone()[0]
        conn.execute("INSERT OR REPLACE INTO user_roles (user_id, role_id) VALUES (3, ?)", (viewer_role_id,))
        conn.commit()

    yield path

    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


class TestRBACEngine:
    def test_schema_seeding(self, temp_users_db):
        """Verify atomic permissions and system roles are properly seeded."""
        with sqlite3.connect(temp_users_db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM permissions")
            perm_count = cursor.fetchone()[0]
            assert perm_count == len(ATOMIC_PERMISSIONS)

            cursor.execute("SELECT COUNT(*) FROM roles")
            role_count = cursor.fetchone()[0]
            assert role_count == len(SYSTEM_ROLES)

    def test_admin_permissions(self, temp_users_db):
        """Admin role should have all atomic permissions."""
        perms = RBACManager.get_effective_permissions(user_id=1, db_path=temp_users_db)
        assert 'transactions:delete' in perms
        assert 'admin:users_manage' in perms
        assert 'journal:post' in perms

        assert RBACManager.has_permission(1, 'transactions:delete', db_path=temp_users_db) is True

    def test_accountant_permissions(self, temp_users_db):
        """Accountant should have journal:post and transactions:create, but not admin:users_manage."""
        perms = RBACManager.get_effective_permissions(user_id=2, db_path=temp_users_db)
        assert 'journal:post' in perms
        assert 'transactions:create' in perms
        assert 'admin:users_manage' not in perms

    def test_client_viewer_permissions(self, temp_users_db):
        """Client Viewer should have read permissions, but no write permissions."""
        perms = RBACManager.get_effective_permissions(user_id=3, db_path=temp_users_db)
        assert 'transactions:read' in perms
        assert 'reports:view' in perms
        assert 'transactions:create' not in perms
        assert 'transactions:delete' not in perms

    def test_require_permission_decorator_allowed(self, temp_users_db):
        """Test decorator allowing execution when session has permission."""
        SecurityContext.set_current_session(user_id=2, username='acct_user', role='Client')

        @require_permission('transactions:create')
        def create_tx():
            return "SUCCESS"

        # Accountant user (id=2) has transactions:create permission
        # Override default db_path in RBACManager for testing
        old_has_perm = RBACManager.has_permission
        def mock_has_perm(user_id, permission_code, company_id=None):
            return old_has_perm(user_id, permission_code, company_id, db_path=temp_users_db)

        RBACManager.has_permission = mock_has_perm

        try:
            res = create_tx()
            assert res == "SUCCESS"
        finally:
            RBACManager.has_permission = old_has_perm
            SecurityContext.clear_session()

    def test_require_permission_decorator_denied(self, temp_users_db):
        """Test decorator raising PermissionDeniedError when session lacks capability."""
        SecurityContext.set_current_session(user_id=3, username='viewer_user', role='Client')

        @require_permission('transactions:delete')
        def delete_tx():
            return "SUCCESS"

        old_has_perm = RBACManager.has_permission
        def mock_has_perm(user_id, permission_code, company_id=None):
            return old_has_perm(user_id, permission_code, company_id, db_path=temp_users_db)

        old_has_perm = RBACManager.has_permission
        RBACManager.has_permission = mock_has_perm

        try:
            with pytest.raises(PermissionDeniedError) as exc_info:
                delete_tx()
            assert 'viewer_user' in str(exc_info.value)
            assert 'transactions:delete' in str(exc_info.value)
        finally:
            RBACManager.has_permission = old_has_perm
            SecurityContext.clear_session()

    def test_security_audit_logging(self, temp_users_db):
        """Test security audit logger capturing events."""
        log_security_event(
            user_id=3,
            username='viewer_user',
            action='delete_tx',
            resource='model.transaction',
            permission_checked='transactions:delete',
            granted=False,
            details='Testing denial audit',
            db_path=temp_users_db
        )

        logs = get_recent_security_audits(limit=10, db_path=temp_users_db)
        assert len(logs) > 0
        latest = logs[0]
        assert latest['username'] == 'viewer_user'
        assert latest['permission_checked'] == 'transactions:delete'
        assert latest['granted'] == 0
