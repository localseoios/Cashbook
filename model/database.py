import hashlib
import os
import sqlite3
import time


class Database:
    def __init__(self):
        self.users_db = "users.db"
        self.init_users_db()
    
    def init_users_db(self):
        """Initialize the users database if it doesn't exist"""
        try:
            conn = sqlite3.connect(self.users_db, timeout=30)
            cursor = conn.cursor()
            
            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")
            
            # Set busy timeout to 10 seconds
            cursor.execute("PRAGMA busy_timeout = 10000")
            
            # Create users table if it doesn't exist
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
            ''')
            
            # Add default admin if no users exist
            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                # Create default admin with password 'admin'
                hashed_password = hashlib.sha256("admin".encode()).hexdigest()
                cursor.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    ("admin", hashed_password, "Admin")
                )
            
            conn.commit()
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def init_company_db(self, company_name):
        """Create a new company database"""
        db_path = f"{company_name.lower().replace(' ', '_')}.db"
        
        # Check if database already exists
        if os.path.exists(db_path):
            return db_path
        
        try:
            conn = sqlite3.connect(db_path, timeout=30)
            cursor = conn.cursor()
            
            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")
            
            # Set busy timeout to 10 seconds
            cursor.execute("PRAGMA busy_timeout = 10000")
            
            # Create transactions table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY,
                date TEXT NOT NULL,
                description TEXT,
                amount REAL NOT NULL,
                category TEXT,
                type TEXT NOT NULL,
                source TEXT NOT NULL
            )
            ''')
            
            # Create metadata table
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            ''')
            
            # Add creation timestamp
            current_time = time.strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "INSERT INTO metadata (key, value) VALUES (?, ?)",
                ("created_date", current_time)
            )
            
            conn.commit()
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
        
        return db_path
    
    def authenticate_user(self, username, password):
        """Authenticate a user and return role if successful"""
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        try:
            conn = sqlite3.connect(self.users_db, timeout=30)
            cursor = conn.cursor()
            
            # Set busy timeout
            cursor.execute("PRAGMA busy_timeout = 10000")
            
            cursor.execute(
                "SELECT role FROM users WHERE username = ? AND password = ?",
                (username, hashed_password)
            )
            
            result = cursor.fetchone()
            
            if result:
                return result[0]  # Return role
            return None
            
        except sqlite3.Error as e:
            print(f"Authentication error: {e}")
            return None
        finally:
            if conn:
                conn.close()
