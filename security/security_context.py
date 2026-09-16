"""
Thread-Local SecurityContext, UserSession, and Guard Decorators.

Manages current user identity, session state, active company scope, and provides
the @require_permission decorator for service and model layer method guarding.
"""

import functools
import logging
import threading
from typing import Optional, Set

logger = logging.getLogger(__name__)


class PermissionDeniedError(Exception):
    """Raised when an operation is executed without the required atomic permission capability."""
    def __init__(self, permission_code: str, user: str = "Unknown", message: str = None):
        self.permission_code = permission_code
        self.user = user
        self.message = message or f"Access Denied: User '{user}' lacks required capability '{permission_code}'."
        super().__init__(self.message)


class UserSession:
    """Represents an authenticated user session in the application."""

    def __init__(self, user_id: int, username: str, role: str, company_id: Optional[int] = None, permissions: Optional[Set[str]] = None):
        self.user_id = user_id
        self.username = username
        self.role = role
        self.company_id = company_id
        self._effective_permissions: Optional[Set[str]] = permissions

    def is_admin(self) -> bool:
        return self.role == 'Admin'

    def __repr__(self):
        return f"<UserSession user_id={self.user_id} username='{self.username}' role='{self.role}'>"


class SecurityContext:
    """Thread-local storage container for the active UserSession."""

    _thread_local = threading.local()

    # Explicit, process-wide opt-in for unauthenticated callers (test
    # fixtures, one-off migration scripts). False means @require_permission
    # denies by default when no session is set — see enable_system_mode().
    _system_mode = False

    @classmethod
    def enable_system_mode(cls):
        """Allow @require_permission-guarded calls with no active session.

        Intended for test fixtures and migration/maintenance scripts only —
        never call this from application UI code.
        """
        cls._system_mode = True

    @classmethod
    def disable_system_mode(cls):
        cls._system_mode = False

    @classmethod
    def is_system_mode(cls) -> bool:
        return cls._system_mode

    @classmethod
    def set_current_session(cls, user_id: int, username: str, role: str, company_id: Optional[int] = None, permissions: Optional[Set[str]] = None, **kwargs) -> UserSession:
        """Sets the current thread's active UserSession."""
        session = UserSession(user_id=user_id, username=username, role=role, company_id=company_id, permissions=permissions)
        cls._thread_local.session = session
        logger.debug(f"SecurityContext: Active session set to {session}")
        return session

    @classmethod
    def get_current_session(cls) -> Optional[UserSession]:
        """Gets the current thread's active UserSession or None."""
        return getattr(cls._thread_local, 'session', None)

    @classmethod
    def set_active_company(cls, company_id: Optional[int]):
        """Sets the active company ID on the current thread's session."""
        session = cls.get_current_session()
        if session:
            session.company_id = company_id

    @classmethod
    def clear_session(cls):
        """Clears the active session from the current thread."""
        if hasattr(cls._thread_local, 'session'):
            del cls._thread_local.session
            logger.debug("SecurityContext: Active session cleared.")


def require_permission(permission_code: str):
    """
    Decorator for model and service layer methods.

    Validates that the active thread's SecurityContext has the specified permission_code
    before executing the method. Raises PermissionDeniedError if unauthorized.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            from security.rbac_manager import RBACManager

            session = SecurityContext.get_current_session()
            if session is None:
                if SecurityContext.is_system_mode():
                    # Explicitly opted-in system/test context — see enable_system_mode()
                    return func(*args, **kwargs)
                logger.warning(
                    f"SECURITY DENIAL: '{func.__name__}' called with no active session "
                    f"(capability '{permission_code}') — denying by default"
                )
                raise PermissionDeniedError(permission_code, user="Unauthenticated")

            user_id = session.user_id
            username = session.username
            company_id = session.company_id

            # Evaluate permission
            allowed = RBACManager.has_permission(
                user_id=user_id,
                permission_code=permission_code,
                company_id=company_id
            )

            # Log evaluation to security audit
            from security.security_audit import log_security_event
            log_security_event(
                user_id=user_id,
                username=username,
                action=func.__name__,
                resource=func.__module__,
                permission_checked=permission_code,
                granted=allowed
            )

            if not allowed:
                logger.warning(
                    f"SECURITY DENIAL: User '{username}' (id={user_id}) attempted '{func.__name__}' "
                    f"without capability '{permission_code}' on company={company_id}"
                )
                raise PermissionDeniedError(permission_code, user=username)

            return func(*args, **kwargs)
        return wrapper
    return decorator
