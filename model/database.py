import sqlite3
import os
import hashlib

class Database:
    def __init__(self):
        self.users_db = "users.db"
        self.init_users_db()
    
    def init_users_db(self):
        """Initialize the users database if it doesn't exist"""
        conn = sqlite3.connect(self.users_db)
        cursor = conn.cursor()
        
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
        conn.close()
    
    def init_company_db(self, company_name):
        """Create a new company database"""
        db_path = f"{company_name.lower().replace(' ', '_')}.db"
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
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
        
        conn.commit()
        conn.close()
        
        return db_path
    
    def authenticate_user(self, username, password):
        """Authenticate a user and return role if successful"""
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        conn = sqlite3.connect(self.users_db)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT role FROM users WHERE username = ? AND password = ?",
            (username, hashed_password)
        )
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return result[0]  # Return role
        return None