import sqlite3

from model.base_model import BaseModel


class Category(BaseModel):
    """
    Class for handling transaction category operations
    Represents categories for incomes and expenses
    """
    def __init__(self, db_path, id=None, name=None, type=None):
        super().__init__(db_path)
        self.id = id
        self.name = name
        self.type = type

    def __str__(self):
        return f"Category({self.name}, {self.type})"

    def table_name(self):
        return "categories"

    def fields(self):
        return ["id", "name", "type"]

    def primary_key(self):
        return "id"

    def create_category(self, name, category_type):
        """
        Create a new category
        category_type should be 'income' or 'expense'
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")

            # Insert the category
            cursor.execute('''
                INSERT INTO categories (name, type) VALUES (?, ?)
            ''', (name, category_type))

            category_id = cursor.lastrowid
            conn.commit()
            return category_id

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def get_category(self, category_id):
        """Get category details by ID"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, name, type FROM categories WHERE id = ?
            ''', (category_id,))

            category = cursor.fetchone()

            if category:
                return {
                    'id': category[0],
                    'name': category[1],
                    'type': category[2]
                }
            return None

        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def get_all_categories(self, category_type=None):
        """
        Get all categories
        If category_type is provided, filter by that type ('income' or 'expense')
        Returns an empty list if no categories found or on error (after logging)
        """
        conn = None
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            if category_type:
                cursor.execute('''
                    SELECT id, name, type FROM categories
                    WHERE type = ? ORDER BY name
                ''', (category_type,))
            else:
                cursor.execute('''
                    SELECT id, name, type FROM categories
                    ORDER BY type, name
                ''')

            categories = []
            for row in cursor.fetchall():
                # Validate row data before adding
                if row and len(row) >= 3:
                    categories.append({
                        'id': row[0],
                        'name': row[1] if row[1] is not None else '',
                        'type': row[2] if row[2] is not None else 'expense'
                    })

            return categories

        except sqlite3.Error as e:
            print(f"Database error in get_all_categories: {e}")
            # Return empty list instead of raising exception
            return []
        except Exception as e:
            print(f"Unexpected error in get_all_categories: {e}")
            # Return empty list instead of raising exception
            return []
        finally:
            if conn:
                try:
                    conn.close()
                except Exception as e:
                    print(f"Error closing database connection: {e}")

    def update_category(self, category_id, name=None, category_type=None):
        """Update category details"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Get current category data
            cursor.execute("SELECT name, type FROM categories WHERE id = ?", (category_id,))
            current = cursor.fetchone()

            if not current:
                raise ValueError(f"Category with ID {category_id} not found")

            # Use current values if new ones are not provided
            name = name if name is not None else current[0]
            category_type = category_type if category_type is not None else current[1]

            # Update the category
            cursor.execute('''
                UPDATE categories SET name = ?, type = ? WHERE id = ?
            ''', (name, category_type, category_id))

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

    def delete_category(self, category_id):
        """Delete a category (only if it's not used in transactions)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Check if there are transactions using this category
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE category_id = ?", (category_id,))
            count = cursor.fetchone()[0]

            if count > 0:
                raise ValueError("Cannot delete category that is used in transactions")

            # Delete the category
            cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))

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

    def get_category_usage(self, category_id):
        """Get number of transactions using this category"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT COUNT(*) FROM transactions WHERE category_id = ?
            ''', (category_id,))

            count = cursor.fetchone()[0]
            return count

        except sqlite3.Error as e:
            print(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def clear_all_categories(self):
        """Clear all categories from the database"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")

            # First, set all transactions with categories to NULL (uncategorized)
            cursor.execute('''
                UPDATE transactions SET category_id = NULL WHERE category_id IS NOT NULL
            ''')

            # Then delete all categories
            cursor.execute('''
                DELETE FROM categories
            ''')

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