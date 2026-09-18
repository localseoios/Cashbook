import csv
import json
import logging
import sqlite3
from datetime import datetime

logger = logging.getLogger(__name__)

from model.bank_format_template import BankFormatTemplate
from utils.error_handling import DatabaseError, CashbookError
from model.rules_engine import RulesEngine
from model.service_manager import get_service_manager
from utils.db_utils import get_db_connection
from utils.duplicate_detector import DuplicateDetector
from utils.intelligent_qif_parser import IntelligentQIFParser


class BankStatementImporter:
    """
    Enhanced bank statement importer with template support and duplicate detection
    """
    
    def __init__(self, db_path):
        self.db_path = db_path
        self.duplicate_detector = DuplicateDetector(db_path)
        self.template_manager = BankFormatTemplate(db_path)
        self.rules_engine = RulesEngine(db_path)
        self.intelligent_parser = IntelligentQIFParser()
        self._csv_amount_parse_failures = 0
    
    def parse_csv_with_template(self, file_path, template_id):
        """
        Parse CSV file using a bank format template
        """
        template = self.template_manager.get_template_by_id(template_id)
        if not template:
            raise ValueError(f"Template with ID {template_id} not found")
        
        transactions = []
        field_mapping = template['field_mapping']
        self._csv_amount_parse_failures = 0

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
                        logger.error(f"Error parsing row {row_num}: {str(e)}")
                        continue
        
        except Exception as e:
            raise CashbookError(f"Error reading CSV file: {str(e)}")

        if self._csv_amount_parse_failures:
            logger.warning(
                f"CSV import: {self._csv_amount_parse_failures} row(s) skipped "
                f"due to an unparseable amount (see warnings above for each row)"
            )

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
            amount_parse_failed = False
            if 'amount' in field_mapping:
                amount_col = field_mapping['amount']
                if isinstance(amount_col, int) and amount_col < len(row):
                    amount_str = row[amount_col].strip().replace(',', '')
                    if amount_str:
                        try:
                            amount = float(amount_str)
                        except ValueError:
                            amount = 0.0
                            amount_parse_failed = True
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
                            amount_parse_failed = True

                if isinstance(credit_col, int) and credit_col < len(row):
                    credit_str = row[credit_col].strip().replace(',', '')
                    if credit_str:
                        try:
                            credit_amount = float(credit_str)
                        except ValueError:
                            amount_parse_failed = True
                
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

            if amount_parse_failed:
                self._csv_amount_parse_failures += 1
                logger.warning(f"Skipping CSV row with unparseable amount: {row}")

        except Exception as e:
            raise CashbookError(f"Error parsing transaction data: {str(e)}")
        
        return None
    
    def parse_qif_file(self, file_path):
        """
        Intelligent QIF file parser that analyzes file structure and adapts to different formats.
        Uses pattern detection and learning to handle QIF files from any bank or software.
        """
        try:
            # Use intelligent parser to analyze and parse the file
            transactions, field_mapping = self.intelligent_parser.parse_qif_file(file_path)

            logger.info(f"Intelligent QIF parser detected field mapping: {field_mapping}")

            # Post-process transactions for compatibility with existing system
            for transaction in transactions:
                # Ensure all required fields are present
                if 'category' not in transaction:
                    transaction['category'] = 'Unassigned'

                if 'reconciled' not in transaction:
                    transaction['reconciled'] = 0

                # Store QIF-specific type for display if different from income/expense
                if 'type' in transaction and transaction['type'] not in ['income', 'expense']:
                    transaction['qif_type'] = transaction['type']

            return transactions

        except Exception as e:
            logger.warning(f"Intelligent parser failed, falling back to legacy parser: {e}")
            # Fallback to legacy parser if intelligent parser fails
            return self._legacy_parse_qif_file(file_path)

    def _legacy_parse_qif_file(self, file_path):
        """
        Legacy QIF parser as fallback for when intelligent parser fails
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
                        continue
                    elif line.startswith('D'):
                        date_str = line[1:]
                        try:
                            # DD/MM first to match the rest of the app (NZ/international locale)
                            for fmt in ['%d/%m/%Y', '%d/%m/%y', '%m/%d/%Y', '%m/%d/%y', '%Y-%m-%d']:
                                try:
                                    parsed_date = datetime.strptime(date_str, fmt)
                                    current_transaction['date'] = parsed_date.strftime('%Y-%m-%d')
                                    break
                                except ValueError:
                                    continue
                        except Exception:
                            pass
                    elif line.startswith('T'):
                        amount_str = line[1:].replace(',', '')
                        try:
                            amount = float(amount_str)
                            current_transaction['amount'] = abs(amount)
                            current_transaction['income_expense_type'] = 'income' if amount > 0 else 'expense'
                            current_transaction['original_amount'] = amount
                        except ValueError:
                            pass
                    elif line.startswith('P'):
                        current_transaction['payee'] = line[1:]
                    elif line.startswith('M'):
                        current_transaction['memo'] = line[1:]
                    elif line.startswith('L'):
                        current_transaction['type'] = line[1:].strip()
                    elif line.startswith('N'):
                        current_transaction['reference'] = line[1:]
                    elif line.startswith('^'):
                        if 'date' in current_transaction and 'amount' in current_transaction:
                            # Build description
                            description_parts = []
                            if 'payee' in current_transaction:
                                description_parts.append(current_transaction['payee'])
                            if 'memo' in current_transaction and current_transaction['memo'] != current_transaction.get('payee', ''):
                                description_parts.append(current_transaction['memo'])

                            current_transaction['description'] = ' | '.join(description_parts) if description_parts else 'QIF Import'
                            current_transaction['category'] = 'Unassigned'
                            current_transaction['reconciled'] = 0

                            if 'type' not in current_transaction:
                                current_transaction['type'] = current_transaction.get('income_expense_type', 'expense')

                            transactions.append(current_transaction.copy())

                        current_transaction = {}

        except Exception as e:
            raise CashbookError(f"Error parsing QIF file: {str(e)}")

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

            # === PHASE 3: Get imported transaction IDs for background categorization ===
            # Instead of blocking import with categorization, just collect IDs
            if import_result['imported_count'] > 0:
                try:
                    # Get recently imported uncategorized transactions
                    with get_db_connection(self.db_path) as (conn, cursor):
                        cursor.execute("""
                            SELECT id FROM transactions
                            WHERE account_id = ? AND (category_id IS NULL OR category_id = 1)
                            AND import_source = 'QIF Import'
                            ORDER BY id DESC LIMIT ?
                        """, (account_id, import_result['imported_count'] * 2))  # Get more to be safe

                        transaction_ids = [row[0] for row in cursor.fetchall()]

                    # Store transaction IDs in result for caller to process in background
                    import_result['imported_transaction_ids'] = transaction_ids

                    logger.info(f"Import complete: {import_result['imported_count']} transactions imported")
                    logger.info(f"  {len(transaction_ids)} uncategorized transactions ready for background scan")

                except Exception as e:
                    logger.warning(f"Warning: Could not get transaction IDs for background scan: {str(e)}")
                    import_result['imported_transaction_ids'] = []

        except Exception as e:
            raise CashbookError(f"Error during import: {str(e)}")

        return import_result
    
    def _import_single_transaction(self, transaction, account_id, auto_categorize=True):
        """
        Import a single transaction into the database with proper QIF mapping
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):

                # Auto-categorize using rules engine if enabled
                category_id = None
                if auto_categorize:
                    # Apply rules based on transaction type and description.
                    # Prefer the normalized income/expense direction (set for
                    # QIF imports based on amount sign) over the raw QIF type,
                    # which can be a bank-specific code (POS, DD, etc.) rather
                    # than 'income'/'expense' — the rules engine needs the
                    # real direction to guard against cross-type miscoding.
                    transaction_type = transaction.get('income_expense_type') or transaction.get('type', '')
                    description = transaction.get('description', '')

                    # Try rules engine with type as primary matching field
                    category_id = self.rules_engine.apply_rules(transaction_type, description, transaction.get('amount'))

                    # If no rule matches, leave as None (will be Unassigned)

                # Check if table has extended fields (import_hash, etc.)
                cursor.execute("PRAGMA table_info(transactions)")
                columns = [column[1] for column in cursor.fetchall()]
                has_extended_fields = 'import_hash' in columns

                # Get company currency from currency manager
                currency_code = 'NZD'  # Default fallback
                try:
                    from model.currency_manager import currency_service
                    currency_code = currency_service.get_company_currency(self.db_path)
                    logger.debug(f"Using company currency: {currency_code}")
                except Exception as e:
                    logger.error(f"Error determining company currency, using {currency_code}: {e}")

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
                         import_hash, bank_reference, import_source, import_date, currency_code, exchange_rate, base_amount)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        currency_code,  # Use detected company currency
                        1.0,  # Default exchange rate for company currency
                        transaction['amount']  # Base amount same as amount for company currency
                    ))
                else:
                    # Generate import hash for duplicate detection even for basic imports
                    import_hash = self.duplicate_detector.generate_transaction_hash(
                        transaction['date'],
                        transaction['amount'],
                        transaction.get('description', ''),
                        account_id
                    )

                    # Insert transaction with basic fields only
                    cursor.execute('''
                        INSERT INTO transactions
                        (date, amount, account_id, description, category_id, type, reconciled, currency_code, exchange_rate, base_amount, import_hash)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        transaction['date'],
                        transaction['amount'],  # Store as positive amount (already processed)
                        account_id,
                        transaction.get('description', ''),
                        category_id,
                        transaction['type'],
                        reconciled,
                        currency_code,  # Use detected company currency
                        1.0,  # Default exchange rate
                        transaction['amount'],  # Base amount same as amount
                        import_hash
                    ))

                conn.commit()
                return cursor.lastrowid

        except sqlite3.Error as e:
            raise DatabaseError(f"Error importing transaction: {str(e)}")
    
    def _record_import_statistics(self, filename, account_id, template_id, import_result):
        """
        Record import statistics in the database
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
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
            logger.error(f"Error recording import statistics: {str(e)}")
