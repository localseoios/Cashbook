import re
import sqlite3
import logging

from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError

logger = logging.getLogger(__name__)


class RulesEngine:
    """Rules engine for transaction categorization"""

    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database tables for rules"""
        with get_db_connection(self.db_path) as (conn, cursor):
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

            # Migration: add is_active column if missing
            try:
                cursor.execute("ALTER TABLE import_rules ADD COLUMN is_active INTEGER DEFAULT 1")
            except sqlite3.OperationalError:
                pass  # Column already exists

            # Migration: convert all type/both rules to description-only
            try:
                cursor.execute("UPDATE import_rules SET match_field = 'description' WHERE match_field IN ('type', 'both')")
            except sqlite3.OperationalError:
                pass

            conn.commit()

    def add_rule(self, name, pattern, category_id, is_regex=False, is_case_sensitive=False,
                 priority=0, match_field='description'):
        """Add a new rule"""
        with get_db_connection(self.db_path) as (conn, cursor):
            try:
                cursor.execute(
                    """INSERT INTO import_rules
                       (name, pattern, category_id, is_regex, is_case_sensitive, priority, match_field)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (name, pattern, category_id, 1 if is_regex else 0,
                     1 if is_case_sensitive else 0, priority, match_field)
                )

                rule_id = cursor.lastrowid
                conn.commit()
                return rule_id

            except sqlite3.Error as e:
                conn.rollback()
                raise DatabaseError(f"Error adding rule: {str(e)}")

    def update_rule(self, rule_id, name, pattern, category_id, is_regex=False,
                    is_case_sensitive=False, priority=0, match_field='description'):
        """Update an existing rule"""
        with get_db_connection(self.db_path) as (conn, cursor):
            try:
                cursor.execute(
                    """UPDATE import_rules
                       SET name = ?, pattern = ?, category_id = ?,
                           is_regex = ?, is_case_sensitive = ?, priority = ?, match_field = ?
                       WHERE id = ?""",
                    (name, pattern, category_id, 1 if is_regex else 0,
                     1 if is_case_sensitive else 0, priority, match_field, rule_id)
                )

                conn.commit()
                return True

            except sqlite3.Error as e:
                conn.rollback()
                raise DatabaseError(f"Error updating rule: {str(e)}")

    def delete_rule(self, rule_id):
        """Delete a rule"""
        with get_db_connection(self.db_path) as (conn, cursor):
            try:
                cursor.execute("DELETE FROM import_rules WHERE id = ?", (rule_id,))
                conn.commit()
                return True

            except sqlite3.Error as e:
                conn.rollback()
                raise DatabaseError(f"Error deleting rule: {str(e)}")

    def get_rule(self, rule_id):
        """Get a rule by ID"""
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            try:
                cursor.execute("SELECT * FROM import_rules WHERE id = ?", (rule_id,))
                rule = cursor.fetchone()

                if rule:
                    return dict(rule)
                else:
                    return None

            except sqlite3.Error as e:
                raise DatabaseError(f"Error getting rule: {str(e)}")

    def get_all_rules(self):
        """Get all rules"""
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            try:
                cursor.execute("""
                    SELECT r.*, c.name as category_name, c.type as category_type
                    FROM import_rules r
                    LEFT JOIN categories c ON r.category_id = c.id
                    ORDER BY r.priority DESC, r.name
                """)

                rules = [dict(row) for row in cursor.fetchall()]
                return rules

            except sqlite3.Error as e:
                raise DatabaseError(f"Error getting rules: {str(e)}")

    def apply_rules(self, transaction_type, description="", amount=None, cached_rules=None):
        """Apply rules to a transaction — matches on description only.
        Only active rules are considered.
        Pass cached_rules for batch operations to avoid re-fetching per transaction.

        A matched rule is skipped (not returned) if its category's accounting
        type is incompatible with the transaction's type — an Expense-type
        category is never applied to an income transaction, and a Revenue-type
        category is never applied to an expense transaction. This prevents a
        description pattern that happens to match both income and expense
        transactions (e.g. a generic bank descriptor) from miscoding one as
        the other. Balance-sheet category types (Asset/Liability/Equity) are
        unrestricted since they're legitimately used by both.
        """
        try:
            rules = cached_rules if cached_rules is not None else self.get_all_rules()

            for rule in rules:
                # Skip inactive rules
                if not rule.get("is_active", 1):
                    continue

                pattern = rule["pattern"]
                is_regex = bool(rule["is_regex"])
                is_case_sensitive = bool(rule["is_case_sensitive"])

                if not description:
                    continue
                try:
                    matches = self._test_pattern_match(pattern, description, is_regex, is_case_sensitive)
                except re.error as exc:
                    logger.warning("Skipping rule %s with invalid pattern: %s", rule.get('id'), exc)
                    continue
                if not matches:
                    continue

                category_type = (rule.get("category_type") or "").casefold()
                direction = (transaction_type or "").casefold()
                if direction == 'income' and category_type == 'expense':
                    continue
                if direction == 'expense' and category_type in ('revenue', 'income'):
                    continue

                return rule["category_id"]

            return None

        except (sqlite3.Error, re.error) as e:
            raise DatabaseError(f"Error applying rules: {str(e)}")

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
            raise DatabaseError(f"Error testing rule: {str(e)}")

    def apply_all_rules(self):
        """Apply all rules to uncategorized transactions. Returns stats dict."""
        with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
            try:
                # Get uncategorized transactions
                cursor.execute("""
                    SELECT id, type, description FROM transactions
                    WHERE category_id IS NULL OR category_id IN (0, 1)
                """)
                uncategorized = [dict(row) for row in cursor.fetchall()]

                rules = [r for r in self.get_all_rules() if r.get("is_active", 1)]
                updated = 0
                skipped = 0
                batch_updates = []

                for txn in uncategorized:
                    matched_category = self.apply_rules(
                        txn['type'], txn.get('description', ''), cached_rules=rules
                    )

                    if matched_category:
                        batch_updates.append((matched_category, txn["id"]))
                        updated += 1
                    else:
                        skipped += 1

                if batch_updates:
                    cursor.executemany(
                        "UPDATE transactions SET category_id = ? WHERE id = ? AND (category_id IS NULL OR category_id IN (0, 1))",
                        batch_updates
                    )
                conn.commit()
                return {"updated": updated, "skipped": skipped}

            except (sqlite3.Error, re.error) as e:
                conn.rollback()
                raise DatabaseError(f"Error applying all rules: {str(e)}")
