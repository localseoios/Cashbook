import hashlib
import secrets
import sqlite3

from model.base_model import BaseModel
from utils.error_handling import DatabaseError


def _hash_password_pbkdf2(password, salt=None):
    """Hash password with PBKDF2-HMAC-SHA256 and a random salt."""
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
    return hashed, salt


class User(BaseModel):
    """
    Model class for users
    """
    def __init__(self, db_path, id=None, username=None, password=None, role=None):
        super().__init__(db_path)
        self.id = id
        self.username = username
        self.password = password  # Plain text password (temporary)
        self.role = role

    def table_name(self):
        return "users"

    def fields(self):
        return ["id", "username", "password", "role", "salt"]

    def primary_key(self):
        return "id"

    def validate(self):
        """Validate user data"""
        if not self.username:
            raise ValueError("Username is required")

        if not self.password and not self.id:
            raise ValueError("Password is required")

        if self.role not in ["Admin", "Client"]:
            raise ValueError("Role must be 'Admin' or 'Client'")

        # Check if username already exists
        if not self.id:  # Only check for new users
            conn = None
            try:
                conn = self._get_connection()
                cursor = conn.cursor()

                cursor.execute("SELECT COUNT(*) FROM users WHERE username = ?", (self.username,))
                count = cursor.fetchone()[0]

                if count > 0:
                    raise ValueError(f"Username '{self.username}' already exists")
            finally:
                if conn:
                    conn.close()

    def save(self):
        """Save the user to the database"""
        self.validate()

        # Hash the password if it's not already hashed
        if self.password and not self.id:
            hashed_password, salt = _hash_password_pbkdf2(self.password)
        else:
            hashed_password = self.password
            salt = None

        data = {
            "username": self.username,
            "role": self.role
        }

        if hashed_password:
            data["password"] = hashed_password
            if salt:
                data["salt"] = salt

        if self.id:
            # Update existing user
            return self.update(self.id, data)
        else:
            # Create new user
            self.id = self.create(data)
            return self.id is not None

    def change_password(self, new_password):
        """Change the user's password"""
        if not self.id:
            raise ValueError("User must be saved before changing password")

        if not new_password:
            raise ValueError("New password is required")

        hashed_password, salt = _hash_password_pbkdf2(new_password)

        return self.update(self.id, {"password": hashed_password, "salt": salt})

    def delete(self):
        """Delete the user, with special handling for admin users"""
        if not self.id:
            return False

        conn = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Check if this is an admin user
            cursor.execute("SELECT role FROM users WHERE id = ?", (self.id,))
            user_role = cursor.fetchone()[0]

            if user_role == "Admin":
                # Check if this is the last admin
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Admin'")
                admin_count = cursor.fetchone()[0]

                if admin_count <= 1:
                    raise ValueError("Cannot delete the last admin user")

            # Delete the user
            cursor.execute("DELETE FROM users WHERE id = ?", (self.id,))
            conn.commit()

            return True
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise DatabaseError(f"Error deleting user: {str(e)}")
        finally:
            if conn:
                conn.close()

    # ------------------------------------------------------------------
    # Company permission methods
    # ------------------------------------------------------------------

    @staticmethod
    def assign_company(db_path, user_id, company_id, permission="viewer", assigned_by=None):
        """Assign a company to a user with a permission level."""
        import sqlite3 as _sqlite3
        from utils.db_utils import get_db_connection
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute(
                    """INSERT INTO user_companies (user_id, company_id, permission, assigned_by)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT(user_id, company_id)
                       DO UPDATE SET permission = excluded.permission,
                                     assigned_by = excluded.assigned_by,
                                     assigned_at = CURRENT_TIMESTAMP""",
                    (user_id, company_id, permission, assigned_by),
                )
                conn.commit()
                return True
        except _sqlite3.Error as e:
            raise DatabaseError(f"Error assigning company: {e}")

    @staticmethod
    def remove_company(db_path, user_id, company_id):
        """Remove a company assignment from a user."""
        import sqlite3 as _sqlite3
        from utils.db_utils import get_db_connection
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute(
                    "DELETE FROM user_companies WHERE user_id = ? AND company_id = ?",
                    (user_id, company_id),
                )
                conn.commit()
                return cursor.rowcount > 0
        except _sqlite3.Error as e:
            raise DatabaseError(f"Error removing company assignment: {e}")

    @staticmethod
    def get_user_companies(db_path, user_id):
        """Get all companies assigned to a user with permission levels.

        Returns list of dicts: [{company_id, permission, assigned_at}, ...]
        """
        import sqlite3 as _sqlite3
        from utils.db_utils import get_db_connection
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute(
                    """SELECT uc.company_id, uc.permission, uc.assigned_at,
                              c.name as company_name
                       FROM user_companies uc
                       JOIN companies c ON uc.company_id = c.id
                       WHERE uc.user_id = ?
                       ORDER BY c.name""",
                    (user_id,),
                )
                return [
                    {
                        "company_id": row[0],
                        "permission": row[1],
                        "assigned_at": row[2],
                        "company_name": row[3],
                    }
                    for row in cursor.fetchall()
                ]
        except _sqlite3.Error as e:
            raise DatabaseError(f"Error getting user companies: {e}")

    @staticmethod
    def get_permission_level(db_path, user_id, company_id):
        """Get the permission level for a user on a specific company.

        Returns permission string ('owner', 'editor', 'viewer') or None.
        """
        import sqlite3 as _sqlite3
        from utils.db_utils import get_db_connection
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute(
                    "SELECT permission FROM user_companies WHERE user_id = ? AND company_id = ?",
                    (user_id, company_id),
                )
                row = cursor.fetchone()
                return row[0] if row else None
        except _sqlite3.Error:
            return None

    @classmethod
    def authenticate(cls, db_path, username, password):
        """
        Authenticate a user with username and password

        Returns:
            User object if authentication successful, None otherwise
        """
        model = cls(db_path)

        try:
            conn = model._get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "SELECT id, username, role, password, salt FROM users WHERE username = ?",
                (username,)
            )

            result = cursor.fetchone()

            if result:
                user_id, uname, role, stored_hash, salt = result

                # Verify password: PBKDF2 if salt exists, legacy SHA-256 otherwise
                if salt:
                    candidate = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
                    match = (candidate == stored_hash)
                else:
                    legacy_hash = hashlib.sha256(password.encode()).hexdigest()
                    match = (legacy_hash == stored_hash)

                if match:
                    # Migrate legacy SHA-256 hash to PBKDF2 on successful login
                    if not salt:
                        new_hash, new_salt = _hash_password_pbkdf2(password)
                        cursor.execute(
                            "UPDATE users SET password = ?, salt = ? WHERE id = ?",
                            (new_hash, new_salt, user_id)
                        )
                        conn.commit()

                    return cls(db_path, id=user_id, username=uname, role=role)

            return None
        except sqlite3.Error as e:
            raise DatabaseError(f"Authentication error: {str(e)}")
        finally:
            if conn:
                conn.close()

    @classmethod
    def get_by_username(cls, db_path, username):
        """Get a user by username"""
        model = cls(db_path)

        try:
            conn = model._get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "SELECT id, username, role FROM users WHERE username = ?",
                (username,)
            )

            result = cursor.fetchone()

            if result:
                # Create and return a user object
                user = cls(
                    db_path,
                    id=result[0],
                    username=result[1],
                    role=result[2]
                )
                return user

            return None
        except sqlite3.Error as e:
            raise DatabaseError(f"Error fetching user: {str(e)}")
        finally:
            if conn:
                conn.close()