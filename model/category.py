import sqlite3

from model.base_model import BaseModel


class Category(BaseModel):
    """
    Class for handling transaction category operations
    Represents categories for incomes and expenses
    """
    def __init__(self, db_path, id=None, name=None, type=None, gst_percentage=None):
        super().__init__(db_path)
        self.id = id
        self.name = name
        self.type = type
        self.gst_percentage = gst_percentage

    def __str__(self):
        return f"Category({self.name}, {self.type}, GST: {self.gst_percentage}%)"

    def table_name(self):
        return "categories"

    def fields(self):
        return ["id", "name", "type", "gst_percentage"]

    def primary_key(self):
        return "id"

    def create_category(self, name, category_type, gst_percentage=0.0):
        """
        Create a new category
        category_type should be 'income' or 'expense'
        gst_percentage is the GST percentage (default 0.0)
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Enable foreign keys
            cursor.execute("PRAGMA foreign_keys = ON")

            # Insert the category
            cursor.execute('''
                INSERT INTO categories (name, type, gst_percentage) VALUES (?, ?, ?)
            ''', (name, category_type, gst_percentage))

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
                SELECT id, name, type, gst_percentage FROM categories WHERE id = ?
            ''', (category_id,))

            category = cursor.fetchone()

            if category:
                return {
                    'id': category[0],
                    'name': category[1],
                    'type': category[2],
                    'gst_percentage': category[3] if len(category) > 3 and category[3] is not None else 0.0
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
                    SELECT id, name, type, gst_percentage FROM categories
                    WHERE type = ? ORDER BY name
                ''', (category_type,))
            else:
                cursor.execute('''
                    SELECT id, name, type, gst_percentage FROM categories
                    ORDER BY name
                ''')

            categories = []
            for row in cursor.fetchall():
                # Validate row data before adding
                if row and len(row) >= 3:
                    categories.append({
                        'id': row[0],
                        'name': row[1] if row[1] is not None else '',
                        'type': row[2] if row[2] is not None else 'expense',
                        'gst_percentage': row[3] if len(row) > 3 and row[3] is not None else 0.0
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

    def update_category(self, category_id, name=None, category_type=None, gst_percentage=None):
        """Update category details"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Get current category data
            cursor.execute("SELECT name, type, gst_percentage FROM categories WHERE id = ?", (category_id,))
            current = cursor.fetchone()

            if not current:
                raise ValueError(f"Category with ID {category_id} not found")

            # Use current values if new ones are not provided
            name = name if name is not None else current[0]
            category_type = category_type if category_type is not None else current[1]
            gst_percentage = gst_percentage if gst_percentage is not None else (current[2] if len(current) > 2 and current[2] is not None else 0.0)

            # Update the category
            cursor.execute('''
                UPDATE categories SET name = ?, type = ?, gst_percentage = ? WHERE id = ?
            ''', (name, category_type, gst_percentage, category_id))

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

    def update_gst_percentage(self, category_id, new_gst_percentage, changed_by=None, reason=None):
        """
        Update category GST percentage with audit trail
        This will trigger automatic cache invalidation via database trigger
        and log the change to gst_rate_history table

        Args:
            category_id: ID of the category
            new_gst_percentage: New GST percentage value (0.0 to 100.0)
            changed_by: Optional name/ID of user making the change
            reason: Optional reason for the GST percentage change

        Returns:
            True if successful

        Raises:
            ValueError: If category not found or invalid GST percentage
            sqlite3.Error: If database error occurs
        """
        try:
            # Validate GST percentage
            if new_gst_percentage < 0 or new_gst_percentage > 100:
                raise ValueError("GST percentage must be between 0 and 100")

            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Get current category data
            cursor.execute(
                "SELECT name, gst_percentage FROM categories WHERE id = ?",
                (category_id,)
            )
            current = cursor.fetchone()

            if not current:
                raise ValueError(f"Category with ID {category_id} not found")

            old_gst = current[1] if current[1] is not None else 0.0

            # Only update if the percentage has changed
            if abs(old_gst - new_gst_percentage) < 0.001:  # Float comparison tolerance
                return True  # No change needed

            # Update category GST percentage
            # This will trigger the database trigger that:
            # 1. Logs to gst_rate_history
            # 2. Invalidates GST cache for all transactions with this category
            cursor.execute(
                "UPDATE categories SET gst_percentage = ? WHERE id = ?",
                (new_gst_percentage, category_id)
            )

            # Update the audit trail entry with changed_by and reason if provided
            if changed_by or reason:
                cursor.execute("""
                    UPDATE gst_rate_history
                    SET changed_by = ?, reason = ?
                    WHERE category_id = ?
                      AND changed_date = (
                          SELECT MAX(changed_date)
                          FROM gst_rate_history
                          WHERE category_id = ?
                      )
                """, (changed_by, reason, category_id, category_id))

            conn.commit()

            # Log the change for informational purposes
            print(f"[GST Update] Category '{current[0]}' GST changed from {old_gst}% to {new_gst_percentage}%")
            if changed_by:
                print(f"  Changed by: {changed_by}")
            if reason:
                print(f"  Reason: {reason}")

            return True

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error updating GST percentage: {e}")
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