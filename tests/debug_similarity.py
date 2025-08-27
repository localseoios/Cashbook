#!/usr/bin/env python3
"""
Debug script to understand why similarity detection isn't working.
"""

import os
import sys
import sqlite3
import tempfile

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from model.similarity_engine import SimilarityDetectionEngine


def create_simple_test_db():
    """Create a simple test database"""
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            type TEXT,
            category_id INTEGER,
            account_id INTEGER DEFAULT 1
        )
    ''')
    
    # Insert simple test transactions
    transactions = [
        (1, '2024-01-01', 45.67, 'VILLA FONTAINE KOBE', 'POS', None, 1),
        (2, '2024-01-02', 52.34, 'VILLA FONTAINE TOKYO', 'POS', None, 1),
        (3, '2024-01-03', 38.90, 'VILLA FONTAINE OSAKA', 'POS', None, 1),
    ]
    
    cursor.executemany('''
        INSERT INTO transactions (id, date, amount, description, type, category_id, account_id) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', transactions)
    
    conn.commit()
    conn.close()
    
    return db_path


def debug_similarity():
    """Debug similarity calculation step by step"""
    print("🔍 Debugging Similarity Detection...")
    
    db_path = create_simple_test_db()
    engine = SimilarityDetectionEngine(db_path)
    
    try:
        # Test target
        target = {
            'id': 999,
            'description': 'VILLA FONTAINE NAGOYA',
            'type': 'POS',
            'amount': 47.50
        }
        
        print(f"Target: {target}")
        print(f"Similarity threshold: {engine.similarity_threshold}")
        
        # Get all transactions manually
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transactions")
        all_transactions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        print(f"\nAll transactions in database:")
        for t in all_transactions:
            print(f"  - ID {t['id']}: {t['description']} ({t['type']}) ${t['amount']}")
        
        # Test similarity calculation manually
        print(f"\nManual similarity calculations:")
        target_desc = str(target.get('description', '')).strip()
        target_type = str(target.get('type', '')).strip()
        target_amount = float(target.get('amount', 0))
        
        for transaction in all_transactions:
            desc = str(transaction.get('description', '')).strip()
            t_type = str(transaction.get('type', '')).strip()
            amount = float(transaction.get('amount', 0))
            
            similarity = engine._calculate_similarity(
                target_desc, target_type, target_amount,
                desc, t_type, amount
            )
            
            print(f"  - {desc} vs {target_desc}: similarity = {similarity:.3f}")
            
            # Debug text similarity specifically
            text_sim = engine._calculate_text_similarity_strict(
                engine._clean_text(target_desc), 
                engine._clean_text(desc)
            )
            print(f"    Text similarity: {text_sim:.3f}")
            
            # Debug meaningful word similarity
            word_sim = engine._calculate_meaningful_word_similarity(
                engine._clean_text(target_desc), 
                engine._clean_text(desc)
            )
            print(f"    Word similarity: {word_sim:.3f}")
        
        # Now test the actual find_similar_transactions method
        print(f"\nUsing find_similar_transactions method:")
        similar = engine.find_similar_transactions(target, limit=10)
        print(f"Found {len(similar)} similar transactions:")
        
        for t in similar:
            print(f"  - {t['description']} (similarity: {t['similarity_score']:.3f})")
        
        return True
        
    except Exception as e:
        print(f"❌ Debug failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.unlink(db_path)


if __name__ == "__main__":
    debug_similarity()
