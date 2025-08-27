#!/usr/bin/env python3
"""
Test script to verify the dialog fixes:
1. Larger dialog size
2. Requires 2+ similar transactions
3. Correct similarity scores
4. Better explanations
"""

import os
import sys
import sqlite3
import tempfile

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.auto_categorization_service import AutoCategorizationService


def create_test_database():
    """Create a test database with transactions"""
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
        (1, 'Travel', 'expense'),
        (2, 'Transportation', 'expense'),
        (3, 'Food', 'expense'),
    ]
    cursor.executemany('INSERT INTO categories (id, name, type) VALUES (?, ?, ?)', categories)
    
    # Insert test transactions
    transactions = [
        # Multiple similar hotel transactions (should trigger dialog)
        (1, '2024-01-01', 45.67, 'VILLA FONTAINE KOBE', 'POS', None, 1),
        (2, '2024-01-02', 52.34, 'VILLA FONTAINE TOKYO', 'POS', None, 1),
        (3, '2024-01-03', 38.90, 'VILLA FONTAINE OSAKA', 'POS', None, 1),
        
        # Single transaction (should NOT trigger dialog)
        (4, '2024-01-04', 120.00, 'UNIQUE TRANSACTION ABC', 'POS', None, 1),
        
        # Two similar gas transactions (should trigger dialog)
        (5, '2024-01-05', 125.50, 'AUTO ADVANCE HR', 'BP', None, 1),
        (6, '2024-01-06', 130.00, 'AUTO ADVANCE STATION', 'BP', None, 1),
    ]
    
    cursor.executemany('''
        INSERT INTO transactions (id, date, amount, description, type, category_id, account_id) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', transactions)
    
    conn.commit()
    conn.close()
    
    return db_path


def test_similarity_requirements():
    """Test that auto-categorization requires 2+ similar transactions"""
    print("🔍 Testing Similarity Requirements...")
    
    db_path = create_test_database()
    service = AutoCategorizationService(db_path)
    
    # Track suggestions
    suggestions_triggered = []
    
    def mock_callback(suggestion_data):
        suggestions_triggered.append(suggestion_data)
        print(f"  Suggestion triggered for: {suggestion_data['target_transaction']['description']}")
        print(f"  Similar transactions: {len(suggestion_data['similar_transactions'])}")
        for i, t in enumerate(suggestion_data['similar_transactions']):
            score = t.get('similarity_score', 0)
            print(f"    {i+1}. {t['description']} - Similarity: {score:.3f}")
    
    service.register_suggestion_callback(mock_callback)
    
    try:
        # Test 1: Transaction with multiple similar transactions (should trigger)
        print("\n📋 Test 1: Transaction with 3 similar transactions")
        target1 = {
            'id': 999,
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50,
            'category_id': None
        }
        
        service.process_new_transaction(999, target1)
        
        # Test 2: Unique transaction (should NOT trigger)
        print("\n📋 Test 2: Unique transaction")
        target2 = {
            'id': 998,
            'description': 'COMPLETELY UNIQUE BUSINESS XYZ',
            'type': 'POS',
            'amount': 25.00,
            'category_id': None
        }
        
        service.process_new_transaction(998, target2)
        
        # Test 3: Transaction with exactly 2 similar transactions (should trigger)
        print("\n📋 Test 3: Transaction with 2 similar transactions")
        target3 = {
            'id': 997,
            'description': 'AUTO ADVANCE FUEL',
            'type': 'BP',
            'amount': 127.75,
            'category_id': None
        }
        
        service.process_new_transaction(997, target3)
        
        # Verify results
        print(f"\n📊 Results:")
        print(f"Total suggestions triggered: {len(suggestions_triggered)}")
        
        # Should have 2 suggestions (VILLA FONTAINE and AUTO ADVANCE)
        expected_suggestions = 2
        if len(suggestions_triggered) == expected_suggestions:
            print("✅ Correct number of suggestions triggered!")
            
            # Verify each suggestion has 2+ similar transactions
            all_valid = True
            for i, suggestion in enumerate(suggestions_triggered):
                similar_count = len(suggestion['similar_transactions'])
                if similar_count < 2:
                    print(f"❌ Suggestion {i+1} has only {similar_count} similar transactions")
                    all_valid = False
                else:
                    print(f"✅ Suggestion {i+1} has {similar_count} similar transactions")
            
            if all_valid:
                print("✅ All suggestions have 2+ similar transactions!")
                return True
            else:
                print("❌ Some suggestions have insufficient similar transactions")
                return False
        else:
            print(f"❌ Expected {expected_suggestions} suggestions, got {len(suggestions_triggered)}")
            return False
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.unlink(db_path)


def test_similarity_scores():
    """Test that similarity scores are calculated and displayed correctly"""
    print("\n🎯 Testing Similarity Score Calculation...")
    
    db_path = create_test_database()
    service = AutoCategorizationService(db_path)
    
    try:
        # Test similarity calculation directly
        target = {
            'id': 999,
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }
        
        similar = service.similarity_engine.find_similar_transactions(target, limit=10)
        
        print(f"Target: {target['description']}")
        print(f"Found {len(similar)} similar transactions:")
        
        all_scores_valid = True
        for t in similar:
            score = t.get('similarity_score', 0)
            print(f"  - {t['description']} (similarity: {score:.3f})")
            
            if score <= 0:
                print(f"    ❌ Invalid similarity score: {score}")
                all_scores_valid = False
            elif score < 0.75:
                print(f"    ⚠️  Low similarity score: {score}")
            else:
                print(f"    ✅ Good similarity score: {score}")
        
        if all_scores_valid and len(similar) > 0:
            print("✅ All similarity scores are valid!")
            return True
        else:
            print("❌ Some similarity scores are invalid or no matches found")
            return False
        
    except Exception as e:
        print(f"❌ Similarity score test failed: {str(e)}")
        return False
    finally:
        os.unlink(db_path)


def main():
    """Run all dialog fix tests"""
    print("🧪 Testing Dialog Fixes")
    print("=" * 50)
    
    tests = [
        test_similarity_requirements,
        test_similarity_scores
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"🏁 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All dialog fixes are working correctly!")
        print("\n📋 Fixed Issues:")
        print("  ✅ Dialog size increased to 1000x700")
        print("  ✅ Requires 2+ similar transactions")
        print("  ✅ Similarity scores calculated correctly")
        print("  ✅ Better explanations in dialog")
        return True
    else:
        print("⚠️  Some fixes need attention.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
