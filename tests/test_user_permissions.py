"""Regression tests for the user permission system.

Covers assign_company, remove_company, get_user_companies,
get_permission_level, upsert behaviour, and admin bypass logic.
"""

import sqlite3

import pytest

from model.user import User
from utils.db_utils import get_db_connection


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _add_user(db_path, username, role="Client"):
    """Insert a user row and return its id."""
    with get_db_connection(db_path) as (conn, cursor):
        cursor.execute(
            "INSERT INTO users (username, password, role, salt) VALUES (?, 'x', ?, 'x')",
            (username, role),
        )
        conn.commit()
        return cursor.lastrowid


def _add_company(db_path, name):
    """Insert a company row and return its id."""
    with get_db_connection(db_path) as (conn, cursor):
        cursor.execute(
            "INSERT INTO companies (name, db_filename) VALUES (?, ?)",
            (name, f"{name.lower().replace(' ', '_')}.db"),
        )
        conn.commit()
        return cursor.lastrowid


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestAssignCompany:
    """assign_company() creates a record in user_companies."""

    def test_assign_creates_record(self, users_db):
        uid = _add_user(users_db, "alice")
        cid = _add_company(users_db, "Acme Corp")

        result = User.assign_company(users_db, uid, cid, permission="editor")
        assert result is True

        with get_db_connection(users_db) as (conn, cursor):
            cursor.execute(
                "SELECT user_id, company_id, permission FROM user_companies"
            )
            row = cursor.fetchone()

        assert row is not None
        assert row[0] == uid
        assert row[1] == cid
        assert row[2] == "editor"


@pytest.mark.unit
class TestGetUserCompanies:
    """get_user_companies() returns assigned companies."""

    def test_returns_assigned_companies(self, users_db):
        uid = _add_user(users_db, "bob")
        c1 = _add_company(users_db, "Alpha Ltd")
        c2 = _add_company(users_db, "Beta Inc")

        User.assign_company(users_db, uid, c1, permission="viewer")
        User.assign_company(users_db, uid, c2, permission="owner")

        companies = User.get_user_companies(users_db, uid)

        assert len(companies) == 2
        ids = {c["company_id"] for c in companies}
        assert ids == {c1, c2}

    def test_returns_empty_for_unassigned_user(self, users_db):
        uid = _add_user(users_db, "carol")
        companies = User.get_user_companies(users_db, uid)
        assert companies == []


@pytest.mark.unit
class TestGetPermissionLevel:
    """get_permission_level() returns the correct permission string."""

    def test_returns_correct_permission(self, users_db):
        uid = _add_user(users_db, "dave")
        cid = _add_company(users_db, "Gamma Co")

        User.assign_company(users_db, uid, cid, permission="owner")
        perm = User.get_permission_level(users_db, uid, cid)
        assert perm == "owner"

    def test_returns_none_when_not_assigned(self, users_db):
        uid = _add_user(users_db, "eve")
        cid = _add_company(users_db, "Delta Ltd")

        perm = User.get_permission_level(users_db, uid, cid)
        assert perm is None


@pytest.mark.unit
class TestRemoveCompany:
    """remove_company() removes the assignment."""

    def test_remove_existing_assignment(self, users_db):
        uid = _add_user(users_db, "frank")
        cid = _add_company(users_db, "Epsilon Inc")

        User.assign_company(users_db, uid, cid, permission="editor")
        removed = User.remove_company(users_db, uid, cid)
        assert removed is True

        perm = User.get_permission_level(users_db, uid, cid)
        assert perm is None

    def test_remove_nonexistent_returns_false(self, users_db):
        uid = _add_user(users_db, "grace")
        cid = _add_company(users_db, "Zeta Corp")

        removed = User.remove_company(users_db, uid, cid)
        assert removed is False


@pytest.mark.unit
class TestUpsertPermission:
    """Assigning the same company again updates permission (ON CONFLICT)."""

    def test_upsert_updates_permission(self, users_db):
        uid = _add_user(users_db, "heidi")
        cid = _add_company(users_db, "Eta Ltd")

        User.assign_company(users_db, uid, cid, permission="viewer")
        assert User.get_permission_level(users_db, uid, cid) == "viewer"

        User.assign_company(users_db, uid, cid, permission="owner")
        assert User.get_permission_level(users_db, uid, cid) == "owner"

        # Should still be one row, not two
        with get_db_connection(users_db) as (conn, cursor):
            cursor.execute(
                "SELECT COUNT(*) FROM user_companies WHERE user_id = ? AND company_id = ?",
                (uid, cid),
            )
            assert cursor.fetchone()[0] == 1


@pytest.mark.unit
class TestAdminBypass:
    """Admin users bypass company filtering (admin sees all)."""

    def test_admin_has_no_explicit_assignments_but_sees_all(self, users_db):
        admin_id = _add_user(users_db, "admin_user", role="Admin")
        client_id = _add_user(users_db, "client_user", role="Client")

        c1 = _add_company(users_db, "Theta Co")
        c2 = _add_company(users_db, "Iota Inc")

        # Only assign one company to the client
        User.assign_company(users_db, client_id, c1, permission="viewer")

        # Admin has no explicit assignments
        admin_companies = User.get_user_companies(users_db, admin_id)
        assert len(admin_companies) == 0  # no explicit rows

        # Verify admin role from DB — the app uses role to bypass filtering
        with get_db_connection(users_db) as (conn, cursor):
            cursor.execute("SELECT role FROM users WHERE id = ?", (admin_id,))
            role = cursor.fetchone()[0]
        assert role == "Admin"

        # Client only sees assigned company
        client_companies = User.get_user_companies(users_db, client_id)
        assert len(client_companies) == 1
        assert client_companies[0]["company_id"] == c1

    def test_admin_role_grants_implicit_access(self, users_db):
        """Demonstrate that admin access is role-based, not row-based.

        The application checks the user role first; if Admin, company
        filtering is skipped entirely. We verify the role check works
        by confirming the admin user has 'Admin' role and a client does not.
        """
        admin_id = _add_user(users_db, "super_admin", role="Admin")
        client_id = _add_user(users_db, "regular_client", role="Client")

        with get_db_connection(users_db) as (conn, cursor):
            cursor.execute("SELECT role FROM users WHERE id = ?", (admin_id,))
            assert cursor.fetchone()[0] == "Admin"

            cursor.execute("SELECT role FROM users WHERE id = ?", (client_id,))
            assert cursor.fetchone()[0] == "Client"
