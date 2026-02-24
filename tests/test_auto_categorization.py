#!/usr/bin/env python3
"""
Test script for the auto-categorization system.
This script tests the core functionality of the similarity detection and auto-categorization features.
"""

import os
import sys
import sqlite3
import tempfile
from datetime import datetime

import pytest

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.similarity_engine import SimilarityDetectionEngine
from model.auto_categorization_service import AutoCategorizationService
from model.rules_engine import RulesEngine
from model.category import Category


def create_test_database():
    """Create a temporary test database with sample data"""
    # Create temporary database
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create tables
    cursor.execute('''
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            gst_percentage REAL DEFAULT 0.0
        )
    ''')

    cursor.execute('''
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            type TEXT,
            category_id INTEGER,
            account_id INTEGER DEFAULT 1,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE import_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            pattern TEXT NOT NULL,
            category_id INTEGER,
            is_regex INTEGER DEFAULT 0,
            is_case_sensitive INTEGER DEFAULT 0,
            priority INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
    ''')

    # Insert test categories
    categories = [
        (1, 'Groceries', 'expense'),
        (2, 'Gas', 'expense'),
        (3, 'Restaurants', 'expense'),
        (4, 'Salary', 'income'),
        (5, 'Utilities', 'expense')
    ]

    cursor.executemany('INSERT INTO categories (id, name, type) VALUES (?, ?, ?)', categories)

    # Insert test transactions
    transactions = [
        (1, '2024-01-01', 45.67, 'VILLA FONTAINE KOBE', 'POS', None, 1),
        (2, '2024-01-02', 52.34, 'VILLA FONTAINE TOKYO', 'POS', None, 1),
        (3, '2024-01-03', 38.90, 'VILLA FONTAINE OSAKA', 'POS', None, 1),
        (4, '2024-01-04', 120.00, 'AUTO ADVANCE HR', 'BP', None, 1),
        (5, '2024-01-05', 125.50, 'AUTO ADVANCE HR', 'BP', None, 1),
        (6, '2024-01-06', 89.75, 'CHANEZ CARS LTD', 'POS', None, 1),
        (7, '2024-01-07', 95.20, 'CHANEZ CARS LTD', 'POS', None, 1),
        (8, '2024-01-08', 15.60, 'JR EAST SHINJUKU', 'POS', None, 1),
        (9, '2024-01-09', 18.40, 'JR EAST TOKYO', 'POS', None, 1),
        (10, '2024-01-10', 2500.00, 'Monthly Salary', 'DD', 4, 1),  # Already categorized
    ]

    cursor.executemany('''
        INSERT INTO transactions (id, date, amount, description, type, category_id, account_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', transactions)

    conn.commit()
    conn.close()

    return db_path


def test_similarity_detection():
    """Test the similarity detection engine"""
    db_path = create_test_database()

    try:
        engine = SimilarityDetectionEngine(db_path)

        # Test finding similar transactions
        target_transaction = {
            'id': 999,  # Non-existent ID
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }

        similar = engine.find_similar_transactions(target_transaction, limit=5)
        assert isinstance(similar, list)

        # Test grouping similar transactions
        all_transactions = []
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transactions WHERE category_id IS NULL")
        all_transactions = [dict(row) for row in cursor.fetchall()]
        conn.close()

        groups = engine.group_similar_transactions(all_transactions)
        assert isinstance(groups, dict)

    finally:
        os.unlink(db_path)


def test_auto_categorization_service():
    """Test the auto-categorization service"""
    db_path = create_test_database()

    try:
        service = AutoCategorizationService(db_path)

        # Test processing a new transaction
        new_transaction = {
            'id': 11,
            'description': 'VILLA FONTAINE KYOTO',
            'type': 'POS',
            'amount': 55.80,
            'category_id': None
        }

        # Add the transaction to database first
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO transactions (id, date, amount, description, type, category_id, account_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (11, '2024-01-11', 55.80, 'VILLA FONTAINE KYOTO', 'POS', None, 1))
        conn.commit()
        conn.close()

        # Test similarity detection
        similar = service.similarity_engine.find_similar_transactions(new_transaction, limit=5)
        assert isinstance(similar, list)

        # Test pattern generation
        patterns = service.similarity_engine.suggest_category_patterns([new_transaction] + similar)
        assert isinstance(patterns, list)

        # Test statistics
        stats = service.get_statistics()
        assert isinstance(stats, dict)

    finally:
        os.unlink(db_path)


def test_rule_creation():
    """Test intelligent rule creation"""
    db_path = create_test_database()

    try:
        service = AutoCategorizationService(db_path)

        # Test creating rules from similar transactions
        transaction_data = {
            'id': 1,
            'description': 'VILLA FONTAINE KOBE',
            'type': 'POS',
            'amount': 45.67
        }

        # Test pattern generation
        similar_transactions = service.similarity_engine.find_similar_transactions(transaction_data)
        all_transactions = [transaction_data] + similar_transactions

        patterns = service._generate_intelligent_patterns(all_transactions)
        assert isinstance(patterns, list)

        # Test rule creation
        service._create_auto_rule(transaction_data, 3)  # Category ID 3 (Restaurants)

        # Check if rule was created
        rules = service.rules_engine.get_all_rules()
        auto_rules = [r for r in rules if r['name'].startswith('Auto:')]
        assert len(auto_rules) > 0, "Expected at least one automatic rule to be created"

    finally:
        os.unlink(db_path)


def test_integration():
    """Test integration between components"""
    db_path = create_test_database()

    try:
        # Test that all components work together
        similarity_engine = SimilarityDetectionEngine(db_path)
        auto_service = AutoCategorizationService(db_path)
        rules_engine = RulesEngine(db_path)
        category_model = Category(db_path)

        # Test data flow
        transaction = {
            'id': 12,
            'description': 'VILLA FONTAINE SHIBUYA',
            'type': 'POS',
            'amount': 62.30,
            'category_id': None
        }

        # 1. Find similar transactions
        similar = similarity_engine.find_similar_transactions(transaction)
        assert isinstance(similar, list)

        # 2. Generate patterns
        patterns = similarity_engine.suggest_category_patterns([transaction] + similar)
        assert isinstance(patterns, list)

        # 3. Create a rule
        if patterns:
            best_pattern = patterns[0]
            rule_id = rules_engine.add_rule(
                name=f"Test: {best_pattern['pattern']}",
                pattern=best_pattern['pattern'],
                category_id=3,  # Restaurants
                is_regex=False,
                is_case_sensitive=False,
                priority=5
            )
            assert rule_id is not None

        # 4. Test rule application
        category_id = rules_engine.apply_rules(transaction['type'], transaction['description'])

        # 5. Get categories
        categories = category_model.get_all_categories()
        assert len(categories) > 0, "Expected at least one category"

    finally:
        os.unlink(db_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
