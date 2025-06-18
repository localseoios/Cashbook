import os
import unittest
import sqlite3
from datetime import datetime

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.rules_engine import RulesEngine
from model.category import Category
from model.transaction import TransactionManager

class TestRulesEngine(unittest.TestCase):
    """Test cases for the RulesEngine model"""

    def setUp(self):
        """Set up test environment"""
        self.db_path = ":memory:"  # Use in-memory database for tests
        
        # Initialize connection and create tables
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
        # Create categories table
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL
        )
        ''')
        
        # Create import_rules table
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS import_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern TEXT NOT NULL,
            description TEXT,
            category_id INTEGER,
            is_regex BOOLEAN DEFAULT 0,
            is_case_sensitive BOOLEAN DEFAULT 0,
            priority INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories (id)
        )
        ''')
        
        # Insert test categories
        self.cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ("Food", "expense"))
        self.expense_category_id = self.cursor.lastrowid
        
        self.cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ("Salary", "income"))
        self.income_category_id = self.cursor.lastrowid
        
        # Insert test rules
        self.cursor.execute(
            "INSERT INTO import_rules (pattern, description, category_id, is_regex, is_case_sensitive, priority) VALUES (?, ?, ?, ?, ?, ?)",
            ("Grocery", "Grocery expenses", self.expense_category_id, 0, 0, 10)
        )
        self.simple_rule_id = self.cursor.lastrowid
        
        self.cursor.execute(
            "INSERT INTO import_rules (pattern, description, category_id, is_regex, is_case_sensitive, priority) VALUES (?, ?, ?, ?, ?, ?)",
            ("^SALARY", "Salary income", self.income_category_id, 1, 1, 20)
        )
        self.regex_rule_id = self.cursor.lastrowid
        
        self.conn.commit()
        
        # Initialize models
        self.rules_engine = RulesEngine(self.db_path)
        
    def tearDown(self):
        """Tear down test environment"""
        self.conn.close()

    def test_apply_rules_simple_match(self):
        """Test applying rules with simple pattern matching"""
        # Should match the "Grocery" rule
        category_id = self.rules_engine.apply_rules("Grocery Store Purchase")
        self.assertEqual(category_id, self.expense_category_id)
        
        # Should not match any rule
        category_id = self.rules_engine.apply_rules("Restaurant")
        self.assertIsNone(category_id)

    def test_apply_rules_case_sensitivity(self):
        """Test applying rules with case sensitivity"""
        # Case-insensitive match (default for simple patterns)
        category_id = self.rules_engine.apply_rules("grocery store")
        self.assertEqual(category_id, self.expense_category_id)
        
        # Case-sensitive regex match
        category_id = self.rules_engine.apply_rules("SALARY deposit")
        self.assertEqual(category_id, self.income_category_id)
        
        # Case-sensitive regex non-match
        category_id = self.rules_engine.apply_rules("salary deposit")
        self.assertIsNone(category_id)

    def test_apply_rules_regex_match(self):
        """Test applying rules with regex pattern matching"""
        # Should match the regex pattern "^SALARY"
        category_id = self.rules_engine.apply_rules("SALARY June 2025")
        self.assertEqual(category_id, self.income_category_id)
        
        # Should not match because it doesn't start with "SALARY"
        category_id = self.rules_engine.apply_rules("June SALARY deposit")
        self.assertIsNone(category_id)

    def test_apply_rules_priority(self):
        """Test applying rules with different priorities"""
        # Add a rule with higher priority that could conflict
        self.cursor.execute(
            "INSERT INTO import_rules (pattern, description, category_id, is_regex, is_case_sensitive, priority) VALUES (?, ?, ?, ?, ?, ?)",
            ("Grocery Store", "Specific grocery", self.income_category_id, 0, 0, 30)
        )
        high_priority_rule_id = self.cursor.lastrowid
        self.conn.commit()
        
        # Should match the higher priority rule
        category_id = self.rules_engine.apply_rules("Grocery Store Purchase")
        self.assertEqual(category_id, self.income_category_id)
        
        # Clean up
        self.cursor.execute("DELETE FROM import_rules WHERE id = ?", (high_priority_rule_id,))
        self.conn.commit()

    def test_add_rule(self):
        """Test adding a new rule"""
        rule_id = self.rules_engine.add_rule({
            'pattern': 'Coffee',
            'description': 'Coffee purchases',
            'category_id': self.expense_category_id,
            'is_regex': False,
            'is_case_sensitive': False,
            'priority': 15
        })
        
        self.assertIsNotNone(rule_id)
        
        # Verify rule was added
        self.cursor.execute("SELECT * FROM import_rules WHERE id = ?", (rule_id,))
        rule = self.cursor.fetchone()
        self.assertEqual(rule[1], 'Coffee')  # pattern
        self.assertEqual(rule[3], self.expense_category_id)  # category_id

    def test_update_rule(self):
        """Test updating an existing rule"""
        result = self.rules_engine.update_rule(self.simple_rule_id, {
            'pattern': 'Supermarket',
            'description': 'Updated description',
            'priority': 25
        })
        
        self.assertTrue(result)
        
        # Verify rule was updated
        self.cursor.execute("SELECT * FROM import_rules WHERE id = ?", (self.simple_rule_id,))
        rule = self.cursor.fetchone()
        self.assertEqual(rule[1], 'Supermarket')  # pattern
        self.assertEqual(rule[2], 'Updated description')  # description
        self.assertEqual(rule[5], 25)  # priority

    def test_delete_rule(self):
        """Test deleting a rule"""
        result = self.rules_engine.delete_rule(self.simple_rule_id)
        self.assertTrue(result)
        
        # Verify rule was deleted
        self.cursor.execute("SELECT * FROM import_rules WHERE id = ?", (self.simple_rule_id,))
        rule = self.cursor.fetchone()
        self.assertIsNone(rule)

    def test_get_all_rules(self):
        """Test getting all rules"""
        rules = self.rules_engine.get_all_rules()
        
        # Should have at least the two rules we created
        self.assertGreaterEqual(len(rules), 2)
        
        # Verify fields
        rule_ids = [rule['id'] for rule in rules]
        self.assertIn(self.simple_rule_id, rule_ids)
        self.assertIn(self.regex_rule_id, rule_ids)

    def test_test_rule(self):
        """Test the rule testing functionality"""
        # Test simple rule match
        result1 = self.rules_engine.test_rule({
            'pattern': 'Coffee',
            'is_regex': False,
            'is_case_sensitive': False
        }, "I bought coffee today")
        self.assertTrue(result1)
        
        # Test simple rule non-match
        result2 = self.rules_engine.test_rule({
            'pattern': 'Coffee',
            'is_regex': False,
            'is_case_sensitive': True
        }, "I bought COFFEE today")
        self.assertFalse(result2)
        
        # Test regex rule match
        result3 = self.rules_engine.test_rule({
            'pattern': '^Payment.*#\\d+$',
            'is_regex': True,
            'is_case_sensitive': False
        }, "Payment received #12345")
        self.assertTrue(result3)
        
        # Test regex rule non-match
        result4 = self.rules_engine.test_rule({
            'pattern': '^Payment.*#\\d+$',
            'is_regex': True,
            'is_case_sensitive': False
        }, "Received payment #12345")
        self.assertFalse(result4)


if __name__ == '__main__':
    unittest.main()
