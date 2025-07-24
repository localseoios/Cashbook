#!/usr/bin/env python3
"""
Test script to verify QIF L field mapping to Type column
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.bank_statement_importer import BankStatementImporter

def test_qif_l_field_mapping():
    """Test that QIF L field maps correctly to Type column"""
    
    # Create test QIF content
    qif_content = """!Type:Bank
D01/15/2024
T-50.00
PStarbucks Coffee
LPOS
MDaily coffee purchase
^
D01/16/2024
T-25.00
PShell Gas Station
LDD
MFuel purchase
^
D01/17/2024
T-120.00
PGrocery Store
LAP
MWeekly groceries
^
D01/18/2024
T-15.00
PBank Fee
LBP
MMonthly maintenance fee
^
"""
    
    # Write test file
    with open('test_qif_temp.qif', 'w') as f:
        f.write(qif_content)
    
    try:
        # Parse QIF file
        importer = BankStatementImporter('test.db')
        transactions = importer.parse_qif_file('test_qif_temp.qif')
        
        print("QIF L Field Mapping Test Results:")
        print("=" * 50)
        
        expected_types = ['POS', 'DD', 'AP', 'BP']
        
        for i, transaction in enumerate(transactions):
            transaction_type = transaction.get('type', 'NOT_FOUND')
            expected_type = expected_types[i] if i < len(expected_types) else 'UNKNOWN'
            
            status = "PASS" if transaction_type == expected_type else "FAIL"
            
            print(f"Transaction {i+1}: {status}")
            print(f"  Expected Type: {expected_type}")
            print(f"  Actual Type: {transaction_type}")
            print(f"  Description: {transaction.get('description', 'N/A')}")
            print()
        
        # Check if all types are correct
        all_correct = all(
            transactions[i].get('type') == expected_types[i] 
            for i in range(min(len(transactions), len(expected_types)))
        )
        
        print("=" * 50)
        if all_correct:
            print("SUCCESS: QIF L field correctly maps to Type column!")
            print("Transaction types show: POS, DD, AP, BP (not Income/Expense)")
        else:
            print("FAILURE: QIF L field mapping is incorrect")
            print("Transaction types still show Income/Expense instead of L field values")
        
        return all_correct
        
    finally:
        # Clean up
        if os.path.exists('test_qif_temp.qif'):
            os.remove('test_qif_temp.qif')
        if os.path.exists('test.db'):
            os.remove('test.db')

if __name__ == "__main__":
    test_qif_l_field_mapping()
