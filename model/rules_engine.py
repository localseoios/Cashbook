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
                match_field TEXT DEFAULT 'description',
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)

        # Migration: add match_field column if missing
        try:
            cursor.execute("ALTER TABLE import_rules ADD COLUMN match_field TEXT DEFAULT 'description'")
        except sqlite3.OperationalError:
            pass  # Column already exists

        conn.commit()
        conn.close()

    def add_rule(self, name, pattern, category_id, is_regex=False, is_case_sensitive=False,
                 priority=0, match_field='description'):
        """Add a new rule"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """INSERT INTO import_rules
                   (name, pattern, category_id, is_regex, is_case_sensitive, priority, match_field)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (name, pattern, category_id, 1 if is_regex else 0,
                 1 if is_case_sensitive else 0, priority, match_field)
            )

            rule_id = cursor.lastrowid

            conn.commit()
            conn.close()

            return rule_id

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
                conn.close()
            raise Exception(f"Error adding rule: {str(e)}")

    def update_rule(self, rule_id, name, pattern, category_id, is_regex=False,
                    is_case_sensitive=False, priority=0, match_field='description'):
        """Update an existing rule"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """UPDATE import_rules
                   SET name = ?, pattern = ?, category_id = ?,
                       is_regex = ?, is_case_sensitive = ?, priority = ?, match_field = ?
                   WHERE id = ?""",
                (name, pattern, category_id, 1 if is_regex else 0,
                 1 if is_case_sensitive else 0, priority, match_field, rule_id)
            )

            conn.commit()
            conn.close()

            return True

        except sqlite3.Error as e:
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

        except sqlite3.Error as e:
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

        except sqlite3.Error as e:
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

        except sqlite3.Error as e:
            if conn:
                conn.close()
            raise Exception(f"Error getting rules: {str(e)}")

    def apply_rules(self, transaction_type, description="", amount=None):
        """Apply rules to a transaction using match_field to control matching"""
        try:
            rules = self.get_all_rules()

            for rule in rules:
                pattern = rule["pattern"]
                is_regex = bool(rule["is_regex"])
                is_case_sensitive = bool(rule["is_case_sensitive"])
                match_field = rule.get("match_field", "description")

                if match_field == "description":
                    if description and self._test_pattern_match(pattern, description, is_regex, is_case_sensitive):
                        return rule["category_id"]
                elif match_field == "type":
                    if self._test_pattern_match(pattern, transaction_type, is_regex, is_case_sensitive):
                        return rule["category_id"]
                elif match_field == "both":
                    if description and self._test_pattern_match(pattern, description, is_regex, is_case_sensitive):
                        return rule["category_id"]
                    if self._test_pattern_match(pattern, transaction_type, is_regex, is_case_sensitive):
                        return rule["category_id"]

            return None

        except (sqlite3.Error, re.error) as e:
            raise Exception(f"Error applying rules: {str(e)}")

    def _test_pattern_match(self, pattern, text, is_regex, is_case_sensitive):
        """Helper method to test pattern matching with wildcard support"""
        if is_regex:
            flags = 0 if is_case_sensitive else re.IGNORECASE
            return bool(re.search(pattern, text, flags))
        elif '*' in pattern:
            # Convert wildcard pattern to regex: escape literal chars, replace * with .*
            regex_pattern = re.escape(pattern).replace(r'\*', '.*')
            flags = 0 if is_case_sensitive else re.IGNORECASE
            return bool(re.search(regex_pattern, text, flags))
        else:
            if is_case_sensitive:
                return pattern in text
            else:
                return pattern.lower() in text.lower()

    def test_rule(self, pattern, description, is_regex=False, is_case_sensitive=False):
        """Test if a rule pattern matches a description"""
        try:
            return self._test_pattern_match(pattern, description, is_regex, is_case_sensitive)
        except (re.error, TypeError) as e:
            raise Exception(f"Error testing rule: {str(e)}")

    def apply_all_rules(self):
        """Apply all rules to uncategorized transactions. Returns stats dict."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Get uncategorized transactions
            cursor.execute("""
                SELECT id, type, description FROM transactions
                WHERE category_id IS NULL OR category_id = 0
            """)
            uncategorized = [dict(row) for row in cursor.fetchall()]

            rules = self.get_all_rules()
            updated = 0
            skipped = 0

            for txn in uncategorized:
                matched_category = None
                for rule in rules:
                    pattern = rule["pattern"]
                    is_regex = bool(rule["is_regex"])
                    is_case_sensitive = bool(rule["is_case_sensitive"])
                    match_field = rule.get("match_field", "description")

                    desc = txn.get("description", "")
                    txn_type = txn.get("type", "")

                    if match_field == "description":
                        if desc and self._test_pattern_match(pattern, desc, is_regex, is_case_sensitive):
                            matched_category = rule["category_id"]
                            break
                    elif match_field == "type":
                        if self._test_pattern_match(pattern, txn_type, is_regex, is_case_sensitive):
                            matched_category = rule["category_id"]
                            break
                    elif match_field == "both":
                        if desc and self._test_pattern_match(pattern, desc, is_regex, is_case_sensitive):
                            matched_category = rule["category_id"]
                            break
                        if self._test_pattern_match(pattern, txn_type, is_regex, is_case_sensitive):
                            matched_category = rule["category_id"]
                            break

                if matched_category:
                    cursor.execute(
                        "UPDATE transactions SET category_id = ? WHERE id = ?",
                        (matched_category, txn["id"])
                    )
                    updated += 1
                else:
                    skipped += 1

            conn.commit()
            conn.close()
            return {"updated": updated, "skipped": skipped}

        except (sqlite3.Error, re.error) as e:
            if conn:
                conn.rollback()
                conn.close()
            raise Exception(f"Error applying all rules: {str(e)}")
