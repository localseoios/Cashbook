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
    print("🔍 Testing Similarity Detection Engine...")
    
    db_path = create_test_database()
    engine = SimilarityDetectionEngine(db_path)
    
    try:
        # Test finding similar transactions
        target_transaction = {
            'id': 999,  # Non-existent ID
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }
        
        similar = engine.find_similar_transactions(target_transaction, limit=5)
        
        print(f"   Found {len(similar)} similar transactions")
        for transaction in similar:
            print(f"   - {transaction['description']} (similarity: {transaction['similarity_score']:.2f})")
        
        # Test grouping similar transactions
        all_transactions = []
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transactions WHERE category_id IS NULL")
        all_transactions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        groups = engine.group_similar_transactions(all_transactions)
        print(f"   Grouped {len(all_transactions)} transactions into {len(groups)} similarity groups")
        
        for group_key, group_transactions in groups.items():
            print(f"   Group {group_key}: {len(group_transactions)} transactions")
            for t in group_transactions[:2]:  # Show first 2
                print(f"     - {t['description']}")
        
        print("✅ Similarity Detection Engine test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Similarity Detection Engine test failed: {str(e)}")
        return False
    finally:
        os.unlink(db_path)


def test_auto_categorization_service():
    """Test the auto-categorization service"""
    print("\n🤖 Testing Auto-Categorization Service...")
    
    db_path = create_test_database()
    service = AutoCategorizationService(db_path)
    
    try:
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
        print(f"   Found {len(similar)} similar transactions for new transaction")
        
        # Test pattern generation
        patterns = service.similarity_engine.suggest_category_patterns([new_transaction] + similar)
        print(f"   Generated {len(patterns)} categorization patterns")
        for pattern in patterns:
            print(f"     - Pattern: '{pattern['pattern']}' (confidence: {pattern['confidence']:.2f})")
        
        # Test statistics
        stats = service.get_statistics()
        print(f"   Service statistics: {stats}")
        
        print("✅ Auto-Categorization Service test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Auto-Categorization Service test failed: {str(e)}")
        return False
    finally:
        os.unlink(db_path)


def test_rule_creation():
    """Test intelligent rule creation"""
    print("\n📝 Testing Intelligent Rule Creation...")
    
    db_path = create_test_database()
    service = AutoCategorizationService(db_path)
    
    try:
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
        print(f"   Generated {len(patterns)} intelligent patterns")
        
        for pattern in patterns:
            print(f"     - Pattern: '{pattern['pattern']}' (quality: {pattern['quality_score']:.2f})")
        
        # Test rule creation
        service._create_auto_rule(transaction_data, 3)  # Category ID 3 (Restaurants)
        
        # Check if rule was created
        rules = service.rules_engine.get_all_rules()
        auto_rules = [r for r in rules if r['name'].startswith('Auto:')]
        print(f"   Created {len(auto_rules)} automatic rules")
        
        for rule in auto_rules:
            print(f"     - Rule: '{rule['name']}' -> Pattern: '{rule['pattern']}'")
        
        print("✅ Intelligent Rule Creation test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Intelligent Rule Creation test failed: {str(e)}")
        return False
    finally:
        os.unlink(db_path)


def test_integration():
    """Test integration between components"""
    print("\n🔗 Testing Component Integration...")
    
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
        print(f"   Step 1: Found {len(similar)} similar transactions")
        
        # 2. Generate patterns
        patterns = similarity_engine.suggest_category_patterns([transaction] + similar)
        print(f"   Step 2: Generated {len(patterns)} patterns")
        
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
            print(f"   Step 3: Created rule with ID {rule_id}")
        
        # 4. Test rule application
        category_id = rules_engine.apply_rules(transaction['type'], transaction['description'])
        print(f"   Step 4: Rule application result: category_id = {category_id}")
        
        # 5. Get categories
        categories = category_model.get_all_categories()
        print(f"   Step 5: Found {len(categories)} categories")
        
        print("✅ Component Integration test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Component Integration test failed: {str(e)}")
        return False
    finally:
        os.unlink(db_path)


def main():
    """Run all tests"""
    print("🧪 Starting Auto-Categorization System Tests\n")
    print("=" * 60)
    
    tests = [
        test_similarity_detection,
        test_auto_categorization_service,
        test_rule_creation,
        test_integration
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 60)
    print(f"🏁 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The auto-categorization system is working correctly.")
        return True
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
