"""
NIST-compliant RBAC Database Schema & Initial Seed Data.

Provides atomic permission definitions, system roles, junction tables, and
idempotent database migration routines for users.db.
"""

import logging
import sqlite3
from typing import Dict, List, Set
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Atomic Permission Definitions (NIST Standard)
# ---------------------------------------------------------------------------

ATOMIC_PERMISSIONS = [
    # Company Scoped
    ('company:read', 'Company', 'View company information'),
    ('company:manage', 'Company', 'Edit company settings and details'),
    ('company:delete', 'Company', 'Delete company database'),
    ('company:share', 'Company', 'Export and share company file'),

    # Transactions Scoped
    ('transactions:read', 'Transactions', 'View transactions'),
    ('transactions:create', 'Transactions', 'Add new transactions'),
    ('transactions:update', 'Transactions', 'Edit existing transactions'),
    ('transactions:delete', 'Transactions', 'Delete transactions'),
    ('transactions:import', 'Transactions', 'Import statement transactions'),

    # Accounts Scoped
    ('accounts:read', 'Accounts', 'View bank accounts'),
    ('accounts:manage', 'Accounts', 'Create, update, or delete bank accounts'),

    # Categories Scoped
    ('categories:read', 'Categories', 'View transaction categories'),
    ('categories:manage', 'Categories', 'Create, update, or delete categories'),

    # Journal Scoped
    ('journal:read', 'Journal', 'View journal entries'),
    ('journal:post', 'Journal', 'Create and post journal entries'),
    ('journal:delete', 'Journal', 'Reverse or delete journal entries'),

    # Bank Reconciliation Scoped
    ('reconciliation:read', 'Reconciliation', 'View reconciliation history'),
    ('reconciliation:perform', 'Reconciliation', 'Perform bank reconciliation and match items'),
    ('reconciliation:approve', 'Reconciliation', 'Complete and lock reconciliation sessions'),

    # Bills & Invoices Scoped
    ('bills:manage', 'Bills', 'Create, pay, and delete bills'),
    ('invoices:manage', 'Invoices', 'Create, send, and manage invoices'),

    # Reports & Analytics Scoped
    ('reports:view', 'Reports', 'Generate and view financial reports'),
    ('reports:export', 'Reports', 'Export financial reports to PDF/Excel/CSV'),

    # Audit & Security Scoped
    ('audit:view_trail', 'Audit', 'View system audit trails and logs'),
    ('audit:export_logs', 'Audit', 'Export audit logs'),

    # System Administration Scoped
    ('admin:users_manage', 'Admin', 'Create, edit, or delete user accounts'),
    ('admin:backup_create', 'Admin', 'Create system backups'),
    ('admin:backup_restore', 'Admin', 'Restore system backups'),
    ('admin:settings_manage', 'Admin', 'Configure system-wide application settings'),
]

# ---------------------------------------------------------------------------
# System Pre-defined Roles & Permission Mappings
# ---------------------------------------------------------------------------

SYSTEM_ROLES = {
    'Admin': {
        'description': 'Full system and data administrative access',
        'permissions': [p[0] for p in ATOMIC_PERMISSIONS]
    },
    'Accountant': {
        'description': 'Full financial, journal posting, and reporting capabilities',
        'permissions': [
            'company:read', 'company:manage', 'company:share',
            'transactions:read', 'transactions:create', 'transactions:update', 'transactions:import',
            'accounts:read', 'accounts:manage',
            'categories:read', 'categories:manage',
            'journal:read', 'journal:post',
            'reconciliation:read', 'reconciliation:perform', 'reconciliation:approve',
            'bills:manage', 'invoices:manage',
            'reports:view', 'reports:export',
            'audit:view_trail'
        ]
    },
    'Bookkeeper': {
        'description': 'Transaction data entry, import, and reconciliation',
        'permissions': [
            'company:read',
            'transactions:read', 'transactions:create', 'transactions:update', 'transactions:import',
            'accounts:read',
            'categories:read',
            'journal:read', 'journal:post',
            'reconciliation:read', 'reconciliation:perform',
            'bills:manage', 'invoices:manage',
            'reports:view'
        ]
    },
    'Auditor': {
        'description': 'Read-only access with full audit trail and report export',
        'permissions': [
            'company:read',
            'transactions:read',
            'accounts:read',
            'categories:read',
            'journal:read',
            'reconciliation:read',
            'reports:view', 'reports:export',
            'audit:view_trail', 'audit:export_logs'
        ]
    },
    'Client Viewer': {
        'description': 'Strict read-only access to view transactions and basic reports',
        'permissions': [
            'company:read',
            'transactions:read',
            'accounts:read',
            'categories:read',
            'reports:view'
        ]
    }
}


def ensure_rbac_tables(db_path: str):
    """
    Creates RBAC schema tables and seeds initial permissions/roles in users.db.
    """
    try:
        with get_db_connection(db_path) as (conn, cursor):
            # 1. Permissions Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL
                )
            ''')

            # 2. Roles Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    is_system_role INTEGER DEFAULT 0,
                    description TEXT
                )
            ''')

            # 3. Role-Permissions Junction Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS role_permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_id INTEGER NOT NULL,
                    permission_id INTEGER NOT NULL,
                    UNIQUE(role_id, permission_id),
                    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
                    FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
                )
            ''')

            # 4. User-Roles Junction Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    role_id INTEGER NOT NULL,
                    UNIQUE(user_id, role_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
                )
            ''')

            # 5. User-Company-Permissions (Granular Overrides) Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_company_permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    company_id INTEGER NOT NULL,
                    permission_code TEXT NOT NULL,
                    granted_by INTEGER,
                    granted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, company_id, permission_code),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
                )
            ''')

            # 6. Security Audit Log Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS security_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    user_id INTEGER,
                    username TEXT,
                    action TEXT NOT NULL,
                    resource TEXT,
                    permission_checked TEXT,
                    granted INTEGER NOT NULL,
                    details TEXT
                )
            ''')

            # Seed Atomic Permissions
            for code, category, desc in ATOMIC_PERMISSIONS:
                cursor.execute(
                    "INSERT OR IGNORE INTO permissions (code, category, description) VALUES (?, ?, ?)",
                    (code, category, desc)
                )

            # Map permissions to dictionary for quick lookup
            cursor.execute("SELECT code, id FROM permissions")
            perm_map = {row[0]: row[1] for row in cursor.fetchall()}

            # Seed System Roles & Roles-Permissions
            for role_name, role_info in SYSTEM_ROLES.items():
                cursor.execute(
                    "INSERT OR IGNORE INTO roles (name, is_system_role, description) VALUES (?, 1, ?)",
                    (role_name, role_info['description'])
                )
                cursor.execute("SELECT id FROM roles WHERE name = ?", (role_name,))
                role_id = cursor.fetchone()[0]

                for pcode in role_info['permissions']:
                    pid = perm_map.get(pcode)
                    if pid:
                        cursor.execute(
                            "INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?)",
                            (role_id, pid)
                        )

            # Assign 'Admin' role to existing admin users
            cursor.execute("SELECT id FROM roles WHERE name = 'Admin'")
            admin_role_id = cursor.fetchone()[0]
            cursor.execute("SELECT id FROM users WHERE role = 'Admin'")
            for row in cursor.fetchall():
                user_id = row[0]
                cursor.execute(
                    "INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)",
                    (user_id, admin_role_id)
                )

            # Assign 'Client Viewer' role to non-admin users if unassigned
            cursor.execute("SELECT id FROM roles WHERE name = 'Client Viewer'")
            client_role_id = cursor.fetchone()[0]
            cursor.execute("SELECT id FROM users WHERE role != 'Admin'")
            for row in cursor.fetchall():
                user_id = row[0]
                cursor.execute(
                    "INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)",
                    (user_id, client_role_id)
                )

            conn.commit()
            logger.info("RBAC schema tables initialized and seeded successfully.")
            return True

    except Exception as e:
        logger.error(f"Error initializing RBAC schema: {e}")
        return False
