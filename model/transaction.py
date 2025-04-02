import sqlite3
from datetime import datetime


class TransactionManager:
    def __init__(self, db_path):
        self.db_path = db_path
    
    def add_transaction(self, date, description, amount, category, type_name, source="Manual"):
        """Add a new transaction to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO transactions (date, description, amount, category, type, source) VALUES (?, ?, ?, ?, ?, ?)",
            (date, description, amount, category, type_name, source)
        )
        
        conn.commit()
        conn.close()
    
    def edit_transaction(self, id, updates):
        """Edit an existing transaction"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        set_clause = ", ".join([f"{key} = ?" for key in updates.keys()])
        values = list(updates.values())
        values.append(id)
        
        cursor.execute(
            f"UPDATE transactions SET {set_clause} WHERE id = ?",
            values
        )
        
        conn.commit()
        conn.close()
    
    def delete_transaction(self, id):
        """Delete a transaction by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM transactions WHERE id = ?", (id,))
        
        conn.commit()
        conn.close()
    
    def get_transactions(self, filters=None):
        """Get transactions with optional filters"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        cursor = conn.cursor()
        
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
        
        conn.close()
        return results
    
    def get_balance_summary(self):
        """Get summary of income, expenses, and balance"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get total income
        cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'Income'")
        total_income = cursor.fetchone()[0] or 0
        
        # Get total expenses
        cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'Expense'")
        total_expenses = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            "income": total_income,
            "expenses": total_expenses,
            "balance": total_income - total_expenses
        }