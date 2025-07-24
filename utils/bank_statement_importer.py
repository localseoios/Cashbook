import csv
import json
import sqlite3
from datetime import datetime

from model.bank_format_template import BankFormatTemplate
from model.rules_engine import RulesEngine
from utils.duplicate_detector import DuplicateDetector


class BankStatementImporter:
    """
    Enhanced bank statement importer with template support and duplicate detection
    """
    
    def __init__(self, db_path):
        self.db_path = db_path
        self.duplicate_detector = DuplicateDetector(db_path)
        self.template_manager = BankFormatTemplate(db_path)
        self.rules_engine = RulesEngine(db_path)
    
    def parse_csv_with_template(self, file_path, template_id):
        """
        Parse CSV file using a bank format template
        """
        template = self.template_manager.get_template_by_id(template_id)
        if not template:
            raise ValueError(f"Template with ID {template_id} not found")
        
        transactions = []
        field_mapping = template['field_mapping']
        
        try:
            with open(file_path, 'r', encoding='utf-8', newline='') as csvfile:
                # Skip lines if specified in template
                for _ in range(template['skip_lines']):
                    next(csvfile)
                
                reader = csv.reader(csvfile, delimiter=template['delimiter'])
                
                # Skip header if specified
                if template['has_header']:
                    next(reader)
                
                for row_num, row in enumerate(reader, start=1):
                    try:
                        transaction = self._parse_csv_row(row, field_mapping, template)
                        if transaction:
                            transaction['row_number'] = row_num
                            transactions.append(transaction)
                    except Exception as e:
                        print(f"Error parsing row {row_num}: {str(e)}")
                        continue
        
        except Exception as e:
            raise Exception(f"Error reading CSV file: {str(e)}")
        
        return transactions
    
    def _parse_csv_row(self, row, field_mapping, template):
        """
        Parse a single CSV row using field mapping
        """
        if len(row) == 0:
            return None
        
        transaction = {}
        
        try:
            # Parse date
            if 'date' in field_mapping:
                date_col = field_mapping['date']
                if isinstance(date_col, int) and date_col < len(row):
                    date_str = row[date_col].strip()
                    if date_str:
                        if template['date_format']:
                            parsed_date = datetime.strptime(date_str, template['date_format'])
                            transaction['date'] = parsed_date.strftime('%Y-%m-%d')
                        else:
                            # Try common date formats
                            for fmt in ['%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d', '%d-%m-%Y']:
                                try:
                                    parsed_date = datetime.strptime(date_str, fmt)
                                    transaction['date'] = parsed_date.strftime('%Y-%m-%d')
                                    break
                                except ValueError:
                                    continue
            
            # Parse description
            if 'description' in field_mapping:
                desc_col = field_mapping['description']
                if isinstance(desc_col, int) and desc_col < len(row):
                    transaction['description'] = row[desc_col].strip()
            
            # Parse amount (handle different formats)
            amount = 0.0
            if 'amount' in field_mapping:
                amount_col = field_mapping['amount']
                if isinstance(amount_col, int) and amount_col < len(row):
                    amount_str = row[amount_col].strip().replace(',', '')
                    if amount_str:
                        try:
                            amount = float(amount_str)
                        except ValueError:
                            amount = 0.0
            elif 'debit' in field_mapping and 'credit' in field_mapping:
                # Handle separate debit/credit columns
                debit_col = field_mapping['debit']
                credit_col = field_mapping['credit']
                
                debit_amount = 0.0
                credit_amount = 0.0
                
                if isinstance(debit_col, int) and debit_col < len(row):
                    debit_str = row[debit_col].strip().replace(',', '')
                    if debit_str:
                        try:
                            debit_amount = float(debit_str)
                        except ValueError:
                            pass
                
                if isinstance(credit_col, int) and credit_col < len(row):
                    credit_str = row[credit_col].strip().replace(',', '')
                    if credit_str:
                        try:
                            credit_amount = float(credit_str)
                        except ValueError:
                            pass
                
                # Net amount (credit - debit for bank perspective)
                amount = credit_amount - debit_amount
            
            transaction['amount'] = amount
            
            # Determine transaction type
            transaction['type'] = 'income' if amount > 0 else 'expense'
            
            # Parse additional fields
            if 'reference' in field_mapping:
                ref_col = field_mapping['reference']
                if isinstance(ref_col, int) and ref_col < len(row):
                    transaction['reference'] = row[ref_col].strip()
            
            if 'balance' in field_mapping:
                balance_col = field_mapping['balance']
                if isinstance(balance_col, int) and balance_col < len(row):
                    balance_str = row[balance_col].strip().replace(',', '')
                    if balance_str:
                        try:
                            transaction['balance'] = float(balance_str)
                        except ValueError:
                            pass
            
            # Only return transaction if we have essential data
            if 'date' in transaction and 'amount' in transaction and transaction['amount'] != 0:
                return transaction
            
        except Exception as e:
            raise Exception(f"Error parsing transaction data: {str(e)}")
        
        return None
    
    def parse_qif_file(self, file_path):
        """
        Enhanced QIF file parser that properly maps to transaction table columns:
        - Date: Transaction date
        - Type: Income/Expense based on amount sign
        - Category: QIF category field
        - Notes: Combined payee and memo fields
        - Income: Positive amounts
        - Expense: Negative amounts (stored as positive)
        - Balance: Calculated running balance
        """
        transactions = []

        try:
            with open(file_path, 'r', encoding='utf-8') as qif_file:
                current_transaction = {}

                for line in qif_file:
                    line = line.strip()

                    if not line:
                        continue

                    if line.startswith('!Type:'):
                        # QIF file type declaration
                        continue
                    elif line.startswith('D'):
                        # Date - maps to Date column
                        date_str = line[1:]
                        try:
                            # Try different QIF date formats
                            for fmt in ['%m/%d/%Y', '%m/%d/%y', '%d/%m/%Y', '%d/%m/%y', '%Y-%m-%d']:
                                try:
                                    parsed_date = datetime.strptime(date_str, fmt)
                                    current_transaction['date'] = parsed_date.strftime('%Y-%m-%d')
                                    break
                                except ValueError:
                                    continue
                        except:
                            pass
                    elif line.startswith('T'):
                        # Amount - store amount and determine income/expense for database
                        amount_str = line[1:].replace(',', '')
                        try:
                            amount = float(amount_str)
                            # Store the absolute amount for the database
                            current_transaction['amount'] = abs(amount)
                            # Store income/expense type for database (separate from QIF type)
                            current_transaction['income_expense_type'] = 'income' if amount > 0 else 'expense'
                            # Store original amount for balance calculation
                            current_transaction['original_amount'] = amount
                        except ValueError:
                            pass
                    elif line.startswith('P'):
                        # Payee - will be part of Notes/Description
                        current_transaction['payee'] = line[1:]
                    elif line.startswith('M'):
                        # Memo/Description - will be part of Notes/Description
                        current_transaction['memo'] = line[1:]
                    elif line.startswith('L'):
                        # Category/Class - maps directly to Type column (POS, DD, AP, BP, etc.)
                        qif_type = line[1:]
                        # Remove any subcategory separators and clean up
                        if ':' in qif_type:
                            qif_type = qif_type.split(':')[0]
                        # Store the actual QIF L field value as the transaction type
                        current_transaction['type'] = qif_type.strip()
                    elif line.startswith('N'):
                        # Number field - could be transaction type or reference number
                        n_value = line[1:].strip()

                        # Check if this looks like a transaction type
                        # Common patterns: POS, DD, AP, BP, FEE, FT, DC, or with N prefix like NPOS, NBP
                        transaction_type_patterns = ['POS', 'DD', 'AP', 'BP', 'FEE', 'FT', 'DC', 'DEP', 'CHK', 'ATM', 'TFR', 'INT', 'DIV']

                        # Check if it's a known transaction type (with or without N prefix)
                        is_transaction_type = False
                        clean_type = n_value

                        # Check direct match
                        if n_value.upper() in transaction_type_patterns:
                            is_transaction_type = True
                            clean_type = n_value.upper()
                        # Check with N prefix (NPOS, NBP, etc.)
                        elif n_value.upper().startswith('N') and n_value[1:].upper() in transaction_type_patterns:
                            is_transaction_type = True
                            clean_type = n_value[1:].upper()  # Remove N prefix

                        if is_transaction_type:
                            # Store as transaction type
                            current_transaction['type'] = clean_type
                        else:
                            # Store as reference number
                            current_transaction['reference'] = n_value
                    elif line.startswith('C'):
                        # Cleared status - can be used for reconciliation
                        current_transaction['cleared'] = line[1:]
                    elif line.startswith('^'):
                        # End of transaction - process and add to list
                        if 'date' in current_transaction and 'amount' in current_transaction:
                            # Build clean description like original Cashbook (no prefixes)
                            description_parts = []

                            # Add payee if available (no "Payee:" prefix)
                            payee = current_transaction.get('payee', '')
                            if payee:
                                description_parts.append(payee)

                            # Add memo if available (no "Memo:" prefix)
                            memo = current_transaction.get('memo', '')
                            if memo and memo != payee:
                                description_parts.append(memo)

                            # Add reference number if available (but not as "Ref: XXX")
                            if 'reference' in current_transaction and current_transaction['reference']:
                                description_parts.append(current_transaction['reference'])

                            # Combine all parts to create full description
                            if description_parts:
                                full_description = ' | '.join(description_parts)
                            else:
                                # Fallback to just payee or memo if available
                                full_description = payee or memo or 'QIF Import'

                            # Extract "Ref: XXX" from description and use XXX as type
                            import re
                            ref_match = re.search(r'\|\s*Ref:\s*([A-Z]+)', full_description)
                            if ref_match:
                                # Extract the reference type (POS, BP, DD, etc.)
                                ref_type = ref_match.group(1)
                                current_transaction['type'] = ref_type

                                # Check if the Ref was in the payee field
                                ref_in_payee = payee and '| Ref:' in payee

                                if ref_in_payee and memo:
                                    # The Ref was in payee and we have a separate memo
                                    # Use only the cleaned payee (without Ref) as the description
                                    cleaned_payee = re.sub(r'\|\s*Ref:\s*[A-Z]+', '', payee).strip()
                                    current_transaction['description'] = cleaned_payee
                                else:
                                    # Remove the "| Ref: XXX" part from full description
                                    clean_description = re.sub(r'\|\s*Ref:\s*[A-Z]+', '', full_description).strip()
                                    # Also clean up any trailing separators
                                    clean_description = re.sub(r'\s*\|\s*$', '', clean_description).strip()
                                    current_transaction['description'] = clean_description
                            else:
                                # No Ref found, use the full description and keep existing type
                                current_transaction['description'] = full_description

                            # Ensure we have a transaction type from QIF L or N field
                            if 'type' not in current_transaction or not current_transaction['type']:
                                # Fallback to income/expense if no type field was provided
                                current_transaction['type'] = current_transaction.get('income_expense_type', 'expense')

                            # Store the QIF-specific type for display purposes
                            qif_specific_type = current_transaction.get('type', '')
                            # Check if this is a QIF-specific type (not just income/expense)
                            if qif_specific_type not in ['income', 'expense']:
                                current_transaction['qif_type'] = qif_specific_type

                            # All imported transactions start as Unassigned for rule processing
                            current_transaction['category'] = 'Unassigned'

                            # Add cleared status for potential reconciliation
                            if 'cleared' in current_transaction:
                                current_transaction['reconciled'] = 1 if current_transaction['cleared'] in ['*', 'X', 'R'] else 0
                            else:
                                current_transaction['reconciled'] = 0

                            transactions.append(current_transaction.copy())

                        current_transaction = {}

        except Exception as e:
            raise Exception(f"Error parsing QIF file: {str(e)}")

        return transactions
    
    def import_with_duplicate_check(self, file_path, account_id, template_id=None, 
                                   auto_categorize=True, skip_duplicates=True):
        """
        Import bank statement with comprehensive duplicate checking
        """
        import_result = {
            'total_transactions': 0,
            'imported_count': 0,
            'duplicate_count': 0,
            'error_count': 0,
            'review_count': 0,
            'errors': [],
            'duplicates': [],
            'reviews': []
        }
        
        try:
            # Parse transactions based on file type
            if template_id:
                # Get template to check file type
                template = self.template_manager.get_template_by_id(template_id)
                if template and template['file_type'] == 'QIF':
                    # Use QIF parser for QIF templates
                    transactions = self.parse_qif_file(file_path)
                else:
                    # Use CSV parser for CSV templates
                    transactions = self.parse_csv_with_template(file_path, template_id)
            elif file_path.lower().endswith('.qif'):
                transactions = self.parse_qif_file(file_path)
            else:
                raise ValueError("Unsupported file format or no template specified")
            
            import_result['total_transactions'] = len(transactions)
            
            # Check duplicates for all transactions
            duplicate_reports = self.duplicate_detector.batch_check_duplicates(transactions, account_id)
            
            # Process each transaction based on duplicate check results
            for i, report in enumerate(duplicate_reports):
                transaction = report['transaction_data']
                
                try:
                    if report['recommendation'] == 'skip' and skip_duplicates:
                        import_result['duplicate_count'] += 1
                        import_result['duplicates'].append({
                            'transaction': transaction,
                            'reason': 'Exact duplicate found',
                            'existing_transactions': report['exact_duplicates']
                        })
                    elif report['recommendation'] == 'review':
                        import_result['review_count'] += 1
                        import_result['reviews'].append({
                            'transaction': transaction,
                            'potential_duplicates': report['fuzzy_duplicates']
                        })
                        # For now, import review transactions (user can decide later)
                        self._import_single_transaction(transaction, account_id, auto_categorize)
                        import_result['imported_count'] += 1
                    else:
                        # Import the transaction
                        self._import_single_transaction(transaction, account_id, auto_categorize)
                        import_result['imported_count'] += 1
                
                except Exception as e:
                    import_result['error_count'] += 1
                    import_result['errors'].append({
                        'transaction': transaction,
                        'error': str(e)
                    })
            
            # Record import statistics
            self._record_import_statistics(file_path, account_id, template_id, import_result)
            
        except Exception as e:
            raise Exception(f"Error during import: {str(e)}")
        
        return import_result
    
    def _import_single_transaction(self, transaction, account_id, auto_categorize=True):
        """
        Import a single transaction into the database with proper QIF mapping
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Auto-categorize using rules engine if enabled
            category_id = None
            if auto_categorize:
                # Apply rules based on transaction type (from QIF L field) and description
                transaction_type = transaction.get('type', '')
                description = transaction.get('description', '')

                # Try rules engine with type as primary matching field
                category_id = self.rules_engine.apply_rules(transaction_type, description, transaction.get('amount'))

                # If no rule matches, leave as None (will be Unassigned)

            # Check if table has extended fields (import_hash, etc.)
            cursor.execute("PRAGMA table_info(transactions)")
            columns = [column[1] for column in cursor.fetchall()]
            has_extended_fields = 'import_hash' in columns

            # Prepare transaction data
            reconciled = transaction.get('reconciled', 0)

            if has_extended_fields:
                # Generate import hash for duplicate detection
                import_hash = self.duplicate_detector.generate_transaction_hash(
                    transaction['date'],
                    transaction['amount'],
                    transaction.get('description', ''),
                    account_id
                )

                # For QIF imports, we need to determine the actual income/expense type
                # based on the original amount sign, not just the QIF type value
                actual_type = transaction.get('income_expense_type', 'expense')

                # If we have a QIF-specific type (POS, BP, DD, etc.), store it in bank_reference
                # but use the actual income/expense type for the type field in database
                qif_specific_type = transaction.get('qif_type', '') or (
                    transaction['type'] if transaction['type'] not in ['income', 'expense', 'Unassigned'] else ''
                )

                # Insert transaction with extended fields
                cursor.execute('''
                    INSERT INTO transactions
                    (date, amount, account_id, description, category_id, type, reconciled,
                     import_hash, bank_reference, import_source, import_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    transaction['date'],
                    transaction['amount'],  # Store as positive amount (already processed)
                    account_id,
                    transaction.get('description', ''),
                    category_id,
                    actual_type,  # Use actual income/expense type for proper display
                    reconciled,
                    import_hash,
                    f"{qif_specific_type}|{transaction.get('reference', '')}" if qif_specific_type else transaction.get('reference', ''),  # Store QIF specific type in bank_reference
                    'QIF Import',
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ))
            else:
                # Insert transaction with basic fields only
                cursor.execute('''
                    INSERT INTO transactions
                    (date, amount, account_id, description, category_id, type, reconciled)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    transaction['date'],
                    transaction['amount'],  # Store as positive amount (already processed)
                    account_id,
                    transaction.get('description', ''),
                    category_id,
                    transaction['type'],
                    reconciled
                ))

            conn.commit()
            return cursor.lastrowid

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error importing transaction: {str(e)}")
        finally:
            if conn:
                conn.close()
    
    def _record_import_statistics(self, filename, account_id, template_id, import_result):
        """
        Record import statistics in the database
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO bank_statement_imports 
                (filename, account_id, import_date, total_transactions, 
                 successful_imports, duplicates_found, errors_count, template_id, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                filename,
                account_id,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                import_result['total_transactions'],
                import_result['imported_count'],
                import_result['duplicate_count'],
                import_result['error_count'],
                template_id,
                'completed'
            ))
            
            conn.commit()
            
        except sqlite3.Error as e:
            print(f"Error recording import statistics: {str(e)}")
        finally:
            if conn:
                conn.close()
