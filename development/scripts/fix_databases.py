#!/usr/bin/env python3
"""
Script to fix database issues by creating missing tables and initializing default data
"""
import sqlite3
import json
import os
from datetime import datetime

def create_bank_format_templates_table(db_path):
    """Create the bank_format_templates table and populate with default data"""
    try:
        conn = sqlite3.connect(db_path, timeout=30)
        cursor = conn.cursor()
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA busy_timeout = 10000")
        
        # Create bank_format_templates table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bank_format_templates (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                bank_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                field_mapping TEXT NOT NULL,
                date_format TEXT,
                delimiter TEXT,
                has_header INTEGER DEFAULT 1,
                skip_lines INTEGER DEFAULT 0,
                created_date TEXT NOT NULL,
                is_active INTEGER DEFAULT 1
            )
        ''')
        
        # Check if templates already exist
        cursor.execute("SELECT COUNT(*) FROM bank_format_templates")
        if cursor.fetchone()[0] > 0:
            print(f"Bank format templates already exist in {db_path}")
            conn.close()
            return True
        
        # Insert default templates
        default_templates = [
            {
                'name': 'ANZ CSV Standard',
                'bank_name': 'ANZ',
                'file_type': 'CSV',
                'field_mapping': json.dumps({
                    'date': 0,
                    'description': 1,
                    'amount': 2,
                    'balance': 3
                }),
                'date_format': '%d/%m/%Y',
                'delimiter': ',',
                'has_header': 1,
                'skip_lines': 0
            },
            {
                'name': 'ASB CSV Standard',
                'bank_name': 'ASB',
                'file_type': 'CSV',
                'field_mapping': json.dumps({
                    'date': 0,
                    'description': 1,
                    'amount': 2,
                    'type': 3,
                    'balance': 4
                }),
                'date_format': '%d/%m/%Y',
                'delimiter': ',',
                'has_header': 1,
                'skip_lines': 1
            },
            {
                'name': 'Westpac CSV Standard',
                'bank_name': 'Westpac',
                'file_type': 'CSV',
                'field_mapping': json.dumps({
                    'date': 0,
                    'description': 1,
                    'debit': 2,
                    'credit': 3,
                    'balance': 4
                }),
                'date_format': '%d/%m/%Y',
                'delimiter': ',',
                'has_header': 1,
                'skip_lines': 0
            },
            {
                'name': 'BNZ CSV Standard',
                'bank_name': 'BNZ',
                'file_type': 'CSV',
                'field_mapping': json.dumps({
                    'date': 0,
                    'description': 1,
                    'amount': 2,
                    'balance': 3,
                    'reference': 4
                }),
                'date_format': '%d/%m/%Y',
                'delimiter': ',',
                'has_header': 1,
                'skip_lines': 0
            }
        ]
        
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        for template in default_templates:
            cursor.execute('''
                INSERT INTO bank_format_templates 
                (name, bank_name, file_type, field_mapping, date_format, delimiter, 
                 has_header, skip_lines, created_date, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (template['name'], template['bank_name'], template['file_type'], 
                  template['field_mapping'], template['date_format'], template['delimiter'],
                  template['has_header'], template['skip_lines'], current_date, 1))
        
        conn.commit()
        print(f"Successfully created bank_format_templates table and added {len(default_templates)} default templates to {db_path}")
        return True
        
    except sqlite3.Error as e:
        print(f"Error creating bank_format_templates table in {db_path}: {e}")
        return False
    finally:
        if conn:
            conn.close()

def fix_all_databases():
    """Fix all database files in the current directory"""
    print("Fixing database issues...")
    
    # List of database files to check/fix
    db_files = []
    
    # Find all .db files in current directory
    for file in os.listdir('.'):
        if file.endswith('.db'):
            db_files.append(file)
    
    if not db_files:
        print("No database files found in current directory")
        # Create essential databases
        essential_dbs = ['users.db', 'settings.db']
        for db_name in essential_dbs:
            print(f"Creating {db_name}...")
            create_bank_format_templates_table(db_name)
            db_files.append(db_name)
    
    success_count = 0
    for db_file in db_files:
        print(f"\nProcessing {db_file}...")
        if create_bank_format_templates_table(db_file):
            success_count += 1
        else:
            print(f"Failed to process {db_file}")
    
    print(f"\nCompleted processing {success_count}/{len(db_files)} database files")
    return success_count == len(db_files)

if __name__ == "__main__":
    print("Database Fix Script")
    print("=" * 30)
    
    if fix_all_databases():
        print("\nAll databases fixed successfully!")
    else:
        print("\nSome databases could not be fixed. Check the output above.")
    
    print("\nPress Enter to continue...")
    input()
