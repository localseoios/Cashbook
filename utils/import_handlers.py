import csv
import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime
from utils.error_handling import CashbookError, ValidationError

# Make pandas import optional
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


class ImportHandler:
    """
    Handles importing transactions from various file formats like CSV, Excel, etc.
    """
    
    def __init__(self, transaction_manager):
        """
        Initialize the ImportHandler with a transaction manager
        
        Args:
            transaction_manager: Instance of TransactionManager to add imported transactions
        """
        self.transaction_manager = transaction_manager
    
    def import_from_csv(self, filepath):
        """
        Import transactions from a CSV file
        
        Args:
            filepath: Path to the CSV file
            
        Returns:
            int: Number of transactions imported
        """
        try:
            transactions = []
            with open(filepath, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    # Validate required fields
                    if not all(k in row for k in ['date', 'amount', 'type']):
                        raise ValueError(f"Missing required fields in row: {row}")
                    
                    # Convert date string to datetime object
                    try:
                        date = datetime.strptime(row['date'], '%Y-%m-%d')
                    except ValueError:
                        raise ValueError(f"Invalid date format in row: {row}")
                    
                    # Create transaction dictionary
                    transaction = {
                        'date': date,
                        'amount': float(row['amount']),
                        'type': row['type'],
                        'category': row.get('category', ''),
                        'description': row.get('description', '')
                    }
                    transactions.append(transaction)
            
            # Add transactions to database
            for transaction in transactions:
                self.transaction_manager.add_transaction(
                    transaction['date'],
                    transaction['amount'],
                    transaction['type'],
                    transaction['category'],
                    transaction['description']
                )
            
            return len(transactions)
        
        except Exception as e:
            raise ImportError(f"Failed to import CSV: {str(e)}")
    
    def import_from_excel(self, filepath):
        """
        Import transactions from an Excel file
        
        Args:
            filepath: Path to the Excel file
            
        Returns:
            int: Number of transactions imported
        """
        if not PANDAS_AVAILABLE:
            raise ImportError("pandas module is required for Excel imports. Please install it using 'pip install pandas'")
            
        try:
            # Read Excel file
            df = pd.read_excel(filepath)
            transactions = []
            
            # Process each row
            for _, row in df.iterrows():
                # Create transaction dictionary
                transaction = {
                    'date': row['date'],
                    'amount': float(row['amount']),
                    'type': row['type'],
                    'category': row.get('category', ''),
                    'description': row.get('description', '')
                }
                transactions.append(transaction)
            
            # Add transactions to database
            for transaction in transactions:
                self.transaction_manager.add_transaction(
                    transaction['date'],
                    transaction['amount'],
                    transaction['type'],
                    transaction['category'],
                    transaction['description']
                )
            
            return len(transactions)
        
        except Exception as e:
            raise ImportError(f"Failed to import Excel file: {str(e)}")
    
    def import_cb_file(self, file_path):
        """Import transactions from a .cb file (assumed to be CSV-like)"""
        try:
            transactions = []
            
            with open(file_path, 'r') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    # Adapt this to the actual .cb file format
                    # Example assuming columns: Date, Description, Amount, Category, Type
                    transactions.append({
                        'date': row.get('Date', ''),
                        'description': row.get('Description', ''),
                        'amount': float(row.get('Amount', 0)),
                        'category': row.get('Category', ''),
                        'type': row.get('Type', 'Expense'),
                        'source': 'Imported'
                    })
            
            return transactions
            
        except Exception as e:
            raise CashbookError(f"Error importing .cb file: {str(e)}")
    
    def import_qif_file(self, file_path):
        """Import transactions from a .qif file - DEPRECATED: Use BankStatementImporter instead"""
        # This method is deprecated - use BankStatementImporter.parse_qif_file() instead
        # which correctly maps QIF L field to Type column
        from utils.bank_statement_importer import BankStatementImporter
        importer = BankStatementImporter(self.transaction_manager.db_path)
        return importer.parse_qif_file(file_path)
    
    def preview_and_import(self, file_path):
        """Preview imported transactions and add them to the database"""
        file_ext = os.path.splitext(file_path)[-1].lower()
        
        if file_ext == '.cb':
            transactions = self.import_cb_file(file_path)
        elif file_ext == '.qif':
            transactions = self.import_qif_file(file_path)
        else:
            raise ValidationError(f"Unsupported file format: {file_ext}")
        
        # At this point, we would normally show a preview UI
        # For this example, we'll directly import the transactions
        
        for transaction in transactions:
            self.transaction_manager.add_transaction(
                transaction['date'],
                transaction['description'],
                transaction['amount'],
                transaction['category'],
                transaction['type'],
                transaction['source']
            )
        
        return len(transactions)