import re
import sqlite3


class RulesEngine:
    """Rules engine for transaction categorization"""
    
    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize the database tables for rules"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create rules table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS import_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                pattern TEXT NOT NULL,
                category_id INTEGER,
                is_regex INTEGER DEFAULT 0,
                is_case_sensitive INTEGER DEFAULT 0,
                priority INTEGER DEFAULT 0,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_rule(self, name, pattern, category_id, is_regex=False, is_case_sensitive=False, priority=0):
        """Add a new rule"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                """INSERT INTO import_rules 
                   (name, pattern, category_id, is_regex, is_case_sensitive, priority) 
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (name, pattern, category_id, 1 if is_regex else 0, 1 if is_case_sensitive else 0, priority)
            )
            
            rule_id = cursor.lastrowid
            
            conn.commit()
            conn.close()
            
            return rule_id
            
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            raise Exception(f"Error adding rule: {str(e)}")
    
    def update_rule(self, rule_id, name, pattern, category_id, is_regex=False, is_case_sensitive=False, priority=0):
        """Update an existing rule"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                """UPDATE import_rules 
                   SET name = ?, pattern = ?, category_id = ?, 
                       is_regex = ?, is_case_sensitive = ?, priority = ?
                   WHERE id = ?""",
                (name, pattern, category_id, 1 if is_regex else 0, 
                 1 if is_case_sensitive else 0, priority, rule_id)
            )
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            raise Exception(f"Error updating rule: {str(e)}")
    
    def delete_rule(self, rule_id):
        """Delete a rule"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM import_rules WHERE id = ?", (rule_id,))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            raise Exception(f"Error deleting rule: {str(e)}")
    
    def get_rule(self, rule_id):
        """Get a rule by ID"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM import_rules WHERE id = ?", (rule_id,))
            rule = cursor.fetchone()
            
            conn.close()
            
            if rule:
                return dict(rule)
            else:
                return None
            
        except Exception as e:
            if conn:
                conn.close()
            raise Exception(f"Error getting rule: {str(e)}")
    
    def get_all_rules(self):
        """Get all rules"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT r.*, c.name as category_name 
                FROM import_rules r
                LEFT JOIN categories c ON r.category_id = c.id
                ORDER BY r.priority DESC, r.name
            """)
            
            rules = [dict(row) for row in cursor.fetchall()]
            
            conn.close()
            
            return rules
            
        except Exception as e:
            if conn:
                conn.close()
            raise Exception(f"Error getting rules: {str(e)}")
    
    def apply_rules(self, transaction_type, description="", amount=None):
        """Apply rules to transaction type (primary), description, and amount"""
        try:
            # Get all rules
            rules = self.get_all_rules()

            # Apply rules in priority order
            for rule in rules:
                pattern = rule["pattern"]
                is_regex = rule["is_regex"] == 1
                is_case_sensitive = rule["is_case_sensitive"] == 1

                # Test against transaction type first (primary matching field)
                if self._test_pattern_match(pattern, transaction_type, is_regex, is_case_sensitive):
                    return rule["category_id"]

                # If no type match and description available, try description as fallback
                if description and self._test_pattern_match(pattern, description, is_regex, is_case_sensitive):
                    return rule["category_id"]

            # No matching rule found
            return None

        except Exception as e:
            raise Exception(f"Error applying rules: {str(e)}")

    def _test_pattern_match(self, pattern, text, is_regex, is_case_sensitive):
        """Helper method to test pattern matching"""
        if is_regex:
            # Apply regex pattern
            flags = 0 if is_case_sensitive else re.IGNORECASE
            return bool(re.search(pattern, text, flags))
        else:
            # Apply simple pattern matching
            if is_case_sensitive:
                return pattern in text
            else:
                return pattern.lower() in text.lower()
    
    def test_rule(self, pattern, description, is_regex=False, is_case_sensitive=False):
        """Test if a rule pattern matches a description"""
        try:
            if is_regex:
                # Apply regex pattern
                flags = 0 if is_case_sensitive else re.IGNORECASE
                return bool(re.search(pattern, description, flags))
            else:
                # Apply simple pattern matching
                if is_case_sensitive:
                    return pattern in description
                else:
                    return pattern.lower() in description.lower()
                
        except Exception as e:
            raise Exception(f"Error testing rule: {str(e)}")
