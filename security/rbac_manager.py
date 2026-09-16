"""
RBAC Manager - Central Evaluation Engine for Permissions & Company Grants.
"""

import logging
from typing import Optional, Set, List, Dict, Any
from utils.db_utils import get_db_connection
from model.rbac_schema import ensure_rbac_tables

logger = logging.getLogger(__name__)


class RBACManager:
    """Evaluates user atomic permissions, roles, and company-scoped grants."""

    _schema_ensured: bool = False

    @classmethod
    def _ensure_tables(cls, db_path: str):
        if not cls._schema_ensured:
            ensure_rbac_tables(db_path)
            cls._schema_ensured = True

    @classmethod
    def get_effective_permissions(
        cls, user_id: Optional[int], company_id: Optional[int] = None, db_path: str = "users.db"
    ) -> Set[str]:
        """
        Calculates and returns the compiled set of atomic permission codes for a user.
        Combines global assigned roles + company-scoped permission overrides.
        """
        if user_id is None:
            return set()

        cls._ensure_tables(db_path)
        permissions: Set[str] = set()

        try:
            with get_db_connection(db_path, row_factory=True) as (conn, cursor):
                # 1. Check if user is system Admin
                cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
                user_row = cursor.fetchone()
                if user_row and user_row['role'] == 'Admin':
                    # Admin possesses all permissions
                    cursor.execute("SELECT code FROM permissions")
                    return {row['code'] for row in cursor.fetchall()}

                # 2. Check for an explicit per-company assignment (user_companies).
                # This takes precedence over the blanket global role grant below —
                # otherwise a company-scoped "viewer" assignment can never actually
                # restrict a user who already holds write permissions via their
                # global role, which is the whole point of assigning it.
                company_level = None
                if company_id is not None:
                    cursor.execute("""
                        SELECT permission FROM user_companies
                        WHERE user_id = ? AND company_id = ?
                    """, (user_id, company_id))
                    uc_row = cursor.fetchone()
                    if uc_row:
                        company_level = (uc_row['permission'] or 'viewer').lower()

                if company_level is None:
                    # No explicit per-company assignment for this company —
                    # fall back to permissions inherited from assigned global
                    # roles (user_roles -> roles -> role_permissions).
                    query = """
                        SELECT p.code
                        FROM permissions p
                        JOIN role_permissions rp ON p.id = rp.permission_id
                        JOIN user_roles ur ON rp.role_id = ur.role_id
                        WHERE ur.user_id = ?
                    """
                    cursor.execute(query, (user_id,))
                    for row in cursor.fetchall():
                        permissions.add(row['code'])
                elif company_level == 'owner':
                    permissions.update({
                        'company:read', 'company:manage', 'company:share',
                        'transactions:read', 'transactions:create', 'transactions:update', 'transactions:delete', 'transactions:import',
                        'accounts:read', 'accounts:manage', 'categories:read', 'categories:manage',
                        'journal:read', 'journal:post', 'journal:delete',
                        'reconciliation:read', 'reconciliation:perform', 'reconciliation:approve',
                        'bills:manage', 'invoices:manage', 'reports:view', 'reports:export'
                    })
                elif company_level == 'editor':
                    permissions.update({
                        'company:read',
                        'transactions:read', 'transactions:create', 'transactions:update', 'transactions:import',
                        'accounts:read', 'categories:read',
                        'journal:read', 'journal:post',
                        'reconciliation:read', 'reconciliation:perform',
                        'bills:manage', 'invoices:manage', 'reports:view'
                    })
                elif company_level == 'viewer':
                    permissions.update({
                        'company:read', 'transactions:read', 'accounts:read',
                        'categories:read', 'reports:view'
                    })

                # 3. Fetch granular company-scoped override grants
                if company_id is not None:
                    cursor.execute("""
                        SELECT permission_code FROM user_company_permissions
                        WHERE user_id = ? AND company_id = ?
                    """, (user_id, company_id))
                    for row in cursor.fetchall():
                        permissions.add(row['permission_code'])

                return permissions

        except Exception as e:
            logger.error(f"Error compiling effective permissions for user {user_id}: {e}")
            return set()

    @classmethod
    def has_permission(
        cls, user_id: Optional[int], permission_code: str, company_id: Optional[int] = None, db_path: str = "users.db"
    ) -> bool:
        """
        Evaluates whether a user has a specific atomic permission code.
        """
        if user_id is None:
            return False

        effective = cls.get_effective_permissions(user_id, company_id, db_path)
        return permission_code in effective

    @classmethod
    def grant_company_permission(
        cls, user_id: int, company_id: int, permission_code: str, granted_by: Optional[int] = None, db_path: str = "users.db"
    ) -> bool:
        """Grants a specific atomic permission to a user for a specific company."""
        cls._ensure_tables(db_path)
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute("""
                    INSERT OR REPLACE INTO user_company_permissions
                    (user_id, company_id, permission_code, granted_by)
                    VALUES (?, ?, ?, ?)
                """, (user_id, company_id, permission_code, granted_by))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Error granting permission {permission_code}: {e}")
            return False

    @classmethod
    def revoke_company_permission(
        cls, user_id: int, company_id: int, permission_code: str, db_path: str = "users.db"
    ) -> bool:
        """Revokes a specific atomic permission from a user for a company."""
        cls._ensure_tables(db_path)
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute("""
                    DELETE FROM user_company_permissions
                    WHERE user_id = ? AND company_id = ? AND permission_code = ?
                """, (user_id, company_id, permission_code))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Error revoking permission {permission_code}: {e}")
            return False
