import sqlite3
from datetime import datetime
from model.base_model import BaseModel


class CompanyCategory(BaseModel):
    """Model for managing company categories"""

    def __init__(self, db_path):
        """Initialize the CompanyCategory model with database path"""
        super().__init__(db_path)
        self._table_name = "company_categories"

    def table_name(self):
        """Return the table name for this model"""
        return self._table_name

    def fields(self):
        """Return a list of field names for this model"""
        return [
            'id', 'name', 'description', 'color', 'created_at', 'updated_at'
        ]

    def primary_key(self):
        """Return the primary key field name"""
        return "id"

    def create_category(self, name, description=None, color="#3498db"):
        """Create a new company category"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")

            # Insert the category
            cursor.execute('''
                INSERT INTO company_categories (name, description, color, created_at, updated_at) 
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (name, description, color))

            category_id = cursor.lastrowid
            conn.commit()
            return category_id

        except sqlite3.IntegrityError as e:
            if conn:
                conn.rollback()
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"Category '{name}' already exists")
            else:
                raise
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def update_category(self, category_id, name=None, description=None, color=None):
        """Update an existing company category"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")

            # Build update query dynamically
            updates = []
            params = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            if color is not None:
                updates.append("color = ?")
                params.append(color)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(category_id)

                query = f"UPDATE company_categories SET {', '.join(updates)} WHERE id = ?"
                cursor.execute(query, params)

                if cursor.rowcount == 0:
                    raise ValueError(f"Category with ID {category_id} not found")

                conn.commit()
                return True

        except sqlite3.IntegrityError as e:
            if conn:
                conn.rollback()
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"Category '{name}' already exists")
            else:
                raise
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def delete_category(self, category_id):
        """Delete a company category"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")

            # Check if category is in use
            cursor.execute("SELECT COUNT(*) FROM companies WHERE category_id = ?", (category_id,))
            usage_count = cursor.fetchone()[0]

            if usage_count > 0:
                raise ValueError(f"Cannot delete category: {usage_count} companies are using this category")

            # Delete the category
            cursor.execute("DELETE FROM company_categories WHERE id = ?", (category_id,))

            if cursor.rowcount == 0:
                raise ValueError(f"Category with ID {category_id} not found")

            conn.commit()
            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def get_all_categories(self):
        """Get all company categories"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, name, description, color, created_at, updated_at
                FROM company_categories
                ORDER BY name
            ''')

            categories = []
            for row in cursor.fetchall():
                categories.append({
                    'id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'color': row[3],
                    'created_at': row[4],
                    'updated_at': row[5]
                })

            return categories

        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def get_category_by_id(self, category_id):
        """Get a specific category by ID"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, name, description, color, created_at, updated_at
                FROM company_categories
                WHERE id = ?
            ''', (category_id,))

            row = cursor.fetchone()
            if row:
                return {
                    'id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'color': row[3],
                    'created_at': row[4],
                    'updated_at': row[5]
                }
            return None

        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def get_category_usage_count(self, category_id):
        """Get the number of companies using this category"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM companies WHERE category_id = ?", (category_id,))
            return cursor.fetchone()[0]

        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
