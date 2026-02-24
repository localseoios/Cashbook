#!/usr/bin/env python3
"""
Test script for the improved similarity detection system.
Tests stricter matching to avoid false positives.
"""

import os
import sys
import sqlite3
import tempfile

import pytest

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.similarity_engine import SimilarityDetectionEngine


def create_test_database():
    """Create a test database with diverse transactions"""
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create tables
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

    # Insert diverse test transactions
    transactions = [
        # Similar hotel transactions (should match)
        (1, '2024-01-01', 45.67, 'VILLA FONTAINE KOBE', 'POS', None, 1),
        (2, '2024-01-02', 52.34, 'VILLA FONTAINE TOKYO', 'POS', None, 1),
        (3, '2024-01-03', 38.90, 'VILLA FONTAINE OSAKA', 'POS', None, 1),

        # Similar gas station transactions (should match)
        (4, '2024-01-04', 120.00, 'AUTO ADVANCE HR', 'BP', None, 1),
        (5, '2024-01-05', 125.50, 'AUTO ADVANCE HR STATION', 'BP', None, 1),

        # Different transactions (should NOT match)
        (6, '2024-01-06', 89.75, 'CHANEZ CARS LTD', 'POS', None, 1),
        (7, '2024-01-07', 15.60, 'JR EAST SHINJUKU', 'POS', None, 1),
        (8, '2024-01-08', 2500.00, 'Monthly Salary', 'DD', None, 1),
        (9, '2024-01-09', 25.30, 'SUPERMARKET ABC', 'POS', None, 1),
        (10, '2024-01-10', 8.50, 'COFFEE SHOP XYZ', 'POS', None, 1),

        # Very different transactions (should definitely NOT match)
        (11, '2024-01-11', 1200.00, 'RENT PAYMENT', 'TT', None, 1),
        (12, '2024-01-12', 45.00, 'INTERNET BILL', 'DD', None, 1),
        (13, '2024-01-13', 67.80, 'PHONE BILL', 'DD', None, 1),

        # Short descriptions (should require exact match)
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
    """Test that similarity detection is now more precise"""
    db_path = create_test_database()
    engine = SimilarityDetectionEngine(db_path)

    try:
        # Test 1: Similar hotel transactions should match
        target = {
            'id': 999,
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }

        similar = engine.find_similar_transactions(target, limit=10)

        # Should find 3 VILLA FONTAINE transactions
        villa_matches = [t for t in similar if 'VILLA FONTAINE' in t['description']]
        assert len(villa_matches) == 3, f"Expected 3 VILLA FONTAINE matches, got {len(villa_matches)}"

        # All matches should have high similarity
        for match in villa_matches:
            assert match['similarity_score'] >= 0.8, f"Low similarity score: {match['similarity_score']}"

        # Test 2: Different transactions should NOT match
        target2 = {
            'id': 998,
            'description': 'COFFEE SHOP ABC',
            'type': 'POS',
            'amount': 8.75
        }

        similar2 = engine.find_similar_transactions(target2, limit=10)

        # Should not match with VILLA FONTAINE, AUTO ADVANCE, etc.
        unwanted_matches = [
            t for t in similar2
            if any(keyword in t['description'] for keyword in ['VILLA FONTAINE', 'AUTO ADVANCE', 'SALARY', 'RENT'])
        ]

        assert len(unwanted_matches) == 0, f"Found unwanted matches: {[t['description'] for t in unwanted_matches]}"

        # Test 3: Short descriptions should require exact match
        target3 = {
            'id': 997,
            'description': 'ATM',
            'type': 'ATM',
            'amount': 10.00
        }

        similar3 = engine.find_similar_transactions(target3, limit=10)

        # Should only match exact ATM, not FEE or other short descriptions
        if similar3:
            for match in similar3:
                assert match['description'] == 'ATM', f"Short description matched incorrectly: {match['description']}"

        # Test 4: Very different amounts should not match
        target4 = {
            'id': 996,
            'description': 'VILLA FONTAINE KYOTO',
            'type': 'POS',
            'amount': 500.00  # Much higher amount
        }

        similar4 = engine.find_similar_transactions(target4, limit=10)

        # Should still find VILLA FONTAINE matches but with lower scores due to amount difference
        villa_matches4 = [t for t in similar4 if 'VILLA FONTAINE' in t['description']]
        if villa_matches4:
            for match in villa_matches4:
                # Similarity should be reduced due to amount difference
                assert match['similarity_score'] < 0.95, f"Amount difference not properly penalized: {match['similarity_score']}"

    finally:
        os.unlink(db_path)


def test_similarity_thresholds():
    """Test that similarity thresholds are working correctly"""
    db_path = create_test_database()
    engine = SimilarityDetectionEngine(db_path)

    try:
        # Test with a transaction that should have some matches
        target = {
            'id': 999,
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }

        similar = engine.find_similar_transactions(target, limit=10)

        for t in similar:
            score = t['similarity_score']
            # All returned transactions should meet the threshold
            assert score >= engine.similarity_threshold, f"Transaction below threshold returned: {score}"

    finally:
        os.unlink(db_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
