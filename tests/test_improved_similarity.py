#!/usr/bin/env python3
"""
Test script for the improved similarity detection system.
Tests strict matching — only exact or near-exact descriptions should match.
"""

import os
import sys
import sqlite3
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.similarity_engine import SimilarityDetectionEngine


def create_test_database():
    """Create a test database with diverse transactions"""
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL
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

    transactions = [
        # Exact duplicate descriptions (should match)
        (1, '2024-01-01', 45.67, 'PAK N SAVE NAPIER', 'POS', None, 1),
        (2, '2024-01-02', 52.34, 'PAK N SAVE NAPIER', 'POS', None, 1),
        (3, '2024-01-03', 38.90, 'PAK N SAVE NAPIER', 'POS', None, 1),

        # Similar but DIFFERENT descriptions (should NOT match each other)
        (4, '2024-01-04', 120.00, 'VILLA FONTAINE KOBE', 'POS', None, 1),
        (5, '2024-01-05', 125.50, 'VILLA FONTAINE TOKYO', 'POS', None, 1),
        (6, '2024-01-06', 89.75, 'VILLA FONTAINE OSAKA', 'POS', None, 1),

        # Completely different transactions
        (7, '2024-01-07', 15.60, 'JR EAST SHINJUKU', 'POS', None, 1),
        (8, '2024-01-08', 2500.00, 'Monthly Salary', 'DD', None, 1),
        (9, '2024-01-09', 25.30, 'SUPERMARKET ABC', 'POS', None, 1),
        (10, '2024-01-10', 8.50, 'COFFEE SHOP XYZ', 'POS', None, 1),
        (11, '2024-01-11', 1200.00, 'RENT PAYMENT', 'TT', None, 1),

        # Short descriptions
        (14, '2024-01-14', 10.00, 'ATM', 'ATM', None, 1),
        (15, '2024-01-15', 12.00, 'FEE', 'FEE', None, 1),
    ]

    cursor.executemany('''
        INSERT INTO transactions (id, date, amount, description, type, category_id, account_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', transactions)

    conn.commit()
    conn.close()
    return db_path


def test_strict_similarity_matching():
    """Test that only exact description matches are returned"""
    db_path = create_test_database()
    engine = SimilarityDetectionEngine(db_path)

    try:
        # Test 1: Exact duplicate descriptions should match
        target = {
            'id': 999,
            'description': 'PAK N SAVE NAPIER',
            'type': 'POS',
            'amount': 47.50
        }
        similar = engine.find_similar_transactions(target, limit=10)
        pak_matches = [t for t in similar if t['description'] == 'PAK N SAVE NAPIER']
        assert len(pak_matches) == 3, f"Expected 3 exact PAK N SAVE matches, got {len(pak_matches)}"
        for match in pak_matches:
            assert match['similarity_score'] >= 0.98, f"Exact match score too low: {match['similarity_score']}"

        # Test 2: Similar but DIFFERENT hotel names should NOT match
        target2 = {
            'id': 998,
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }
        similar2 = engine.find_similar_transactions(target2, limit=10)
        # VILLA FONTAINE KOBE/TOKYO/OSAKA are different descriptions — should NOT match
        villa_matches = [t for t in similar2 if 'VILLA FONTAINE' in t['description']]
        assert len(villa_matches) == 0, f"Different descriptions incorrectly matched: {[t['description'] for t in villa_matches]}"

        # Test 3: Completely different transactions should NOT match
        target3 = {
            'id': 997,
            'description': 'COFFEE SHOP ABC',
            'type': 'POS',
            'amount': 8.75
        }
        similar3 = engine.find_similar_transactions(target3, limit=10)
        unwanted = [t for t in similar3 if t['description'] != 'COFFEE SHOP ABC']
        assert len(unwanted) == 0, f"Found unwanted matches: {[t['description'] for t in unwanted]}"

        # Test 4: Short descriptions should require exact match
        target4 = {
            'id': 996,
            'description': 'ATM',
            'type': 'ATM',
            'amount': 10.00
        }
        similar4 = engine.find_similar_transactions(target4, limit=10)
        if similar4:
            for match in similar4:
                assert match['description'] == 'ATM', f"Short description matched incorrectly: {match['description']}"

    finally:
        os.unlink(db_path)


def test_similarity_thresholds():
    """Test that similarity thresholds are properly enforced"""
    db_path = create_test_database()
    engine = SimilarityDetectionEngine(db_path)

    try:
        target = {
            'id': 999,
            'description': 'PAK N SAVE NAPIER',
            'type': 'POS',
            'amount': 47.50
        }
        similar = engine.find_similar_transactions(target, limit=10)
        for t in similar:
            score = t['similarity_score']
            assert score >= engine.similarity_threshold, f"Transaction below threshold returned: {score}"

    finally:
        os.unlink(db_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
