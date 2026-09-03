"""
Security Audit Logger for RBAC & Authorization Events.
"""

import logging
from typing import Dict, List, Optional, Any
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


from model.rbac_schema import ensure_rbac_tables

def log_security_event(
    user_id: Optional[int],
    username: str,
    action: str,
    resource: str,
    permission_checked: str,
    granted: bool,
    details: str = "",
    db_path: str = "users.db"
) -> bool:
    """
    Logs an authorization check (grant or denial) to security_audit_log.
    """
    try:
        ensure_rbac_tables(db_path)
        with get_db_connection(db_path) as (conn, cursor):
            cursor.execute("""
                INSERT INTO security_audit_log
                (user_id, username, action, resource, permission_checked, granted, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, username, action, resource, permission_checked, 1 if granted else 0, details))
            conn.commit()
            return True
    except Exception as e:
        logger.error(f"Failed to log security audit event: {e}")
        return False


def get_recent_security_audits(
    limit: int = 50, db_path: str = "users.db"
) -> List[Dict[str, Any]]:
    """Fetches recent security audit log records."""
    try:
        ensure_rbac_tables(db_path)
        with get_db_connection(db_path, row_factory=True) as (conn, cursor):
            cursor.execute("""
                SELECT * FROM security_audit_log
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error fetching security audit logs: {e}")
        return []
