import sqlite3
import time
from datetime import datetime


class TransactionManager:
    def __init__(self, db_path):
        self.db_path = db_path
    
    def _get_connection(self):
        """Get a database connection with proper settings"""
        conn = sqlite3.connect(self.db_path, timeout=30)
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout = 10000")
        return conn, cursor
    
    def add_transaction(self, date, description, amount, category, type_name, source="Manual"):
        """Add a new transaction to the database"""
        conn = None
        try:
            conn, cursor = self._get_connection()
            
            cursor.execute(
                "INSERT INTO transactions (date, description, amount, category, type, source) VALUES (?, ?, ?, ?, ?, ?)",
                (date, description, amount, category, type_name, source)
            )
            
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error adding transaction: {str(e)}")
        finally:
            if conn:
                conn.close()
    
    def edit_transaction(self, id, updates):
        """Edit an existing transaction"""
        conn = None
        try:
            conn, cursor = self._get_connection()
            
            # Build update query dynamically based on updates dictionary
            set_clause = ", ".join([f"{key} = ?" for key in updates.keys()])
            values = list(updates.values())
            values.append(id)
            
            cursor.execute(
                f"UPDATE transactions SET {set_clause} WHERE id = ?",
                values
            )
            
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error editing transaction: {str(e)}")
        finally:
            if conn:
                conn.close()
    
    def delete_transaction(self, id):
        """Delete a transaction by ID"""
        conn = None
        try:
            conn, cursor = self._get_connection()
            
            cursor.execute("DELETE FROM transactions WHERE id = ?", (id,))
            
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error deleting transaction: {str(e)}")
        finally:
            if conn:
                conn.close()
    
    def get_transactions(self, filters=None):
        """Get transactions with optional filters"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row  # Return rows as dictionaries
            cursor = conn.cursor()
            cursor.execute("PRAGMA busy_timeout = 10000")
            
            query = "SELECT * FROM transactions"
            params = []
            
            if filters:
                where_clauses = []
                for key, value in filters.items():
                    where_clauses.append(f"{key} LIKE ?")
                    params.append(f"%{value}%")
                
                if where_clauses:
                    query += " WHERE " + " AND ".join(where_clauses)
            
            query += " ORDER BY date DESC"
            
            cursor.execute(query, params)
            results = [dict(row) for row in cursor.fetchall()]
            
            return results
        except sqlite3.Error as e:
            raise Exception(f"Error fetching transactions: {str(e)}")
        finally:
            if conn:
                conn.close()
    
    def get_balance_summary(self):
        """Get summary of income, expenses, and balance"""
        conn = None
        try:
            conn, cursor = self._get_connection()
            
            # Get total income
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'Income'")
            total_income = cursor.fetchone()[0] or 0
            
            # Get total expenses
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'Expense'")
            total_expenses = cursor.fetchone()[0] or 0
            
            return {
                "income": total_income,
                "expenses": total_expenses,
                "balance": total_income - total_expenses
            }
        except sqlite3.Error as e:
            raise Exception(f"Error calculating balance: {str(e)}")
        finally:
            if conn:
                conn.close()
