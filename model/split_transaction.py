import sqlite3
from datetime import datetime
from model.base_model import BaseModel
from utils.db_utils import get_db_connection
from utils.error_handling import DatabaseError


class SplitTransaction(BaseModel):
    """
    Model for managing split transactions
    A split transaction allows a single transaction to be divided across multiple categories or accounts
    """

    def __init__(self, db_path):
        super().__init__(db_path)
        self._create_tables()

    def table_name(self):
        return "split_transactions"

    def fields(self):
        return [
            'id', 'parent_transaction_id', 'date', 'description', 'total_amount',
            'account_id', 'type', 'created_date', 'created_by', 'notes', 'original_amount'
        ]

    def primary_key(self):
        return 'id'

    def _validate_split_transaction_input(self, date, description, total_amount, account_id, transaction_type, split_lines):
        """Enhanced validation for split transaction input data"""
        errors = []

        # Date validation
        if not date:
            errors.append("Transaction date is required")
        else:
            try:
                datetime.strptime(date, '%Y-%m-%d')
            except ValueError:
                errors.append("Invalid date format. Use YYYY-MM-DD")

        # Description validation
        if not description or not description.strip():
            errors.append("Transaction description is required")
        elif len(description.strip()) > 255:
            errors.append("Description cannot exceed 255 characters")

        # Amount validation
        if not isinstance(total_amount, (int, float)) or total_amount <= 0:
            errors.append("Total amount must be a positive number")

        # Account validation
        if not account_id or not isinstance(account_id, int):
            errors.append("Valid account ID is required")

        # Transaction type validation
        if transaction_type not in ['income', 'expense', 'transfer']:
            errors.append("Transaction type must be 'income', 'expense', or 'transfer'")

        # Split lines validation
        if not split_lines or not isinstance(split_lines, list):
            errors.append("At least one split line is required")
        elif len(split_lines) < 2:
            errors.append("Split transaction must have at least 2 lines")
        else:
            for i, line in enumerate(split_lines):
                line_errors = self._validate_split_line(line, i + 1)
                errors.extend(line_errors)

        if errors:
            raise ValueError("Validation failed:\n" + "\n".join(f"• {error}" for error in errors))

    def _validate_split_line(self, line, line_number):
        """Validate individual split line data"""
        errors = []

        if not isinstance(line, dict):
            errors.append(f"Line {line_number}: Split line must be a dictionary")
            return errors

        # Amount validation
        amount = line.get('amount')
        if not isinstance(amount, (int, float)) or amount <= 0:
            errors.append(f"Line {line_number}: Amount must be a positive number")

        # Category validation
        category_id = line.get('category_id')
        if not category_id or not isinstance(category_id, int):
            errors.append(f"Line {line_number}: Valid category ID is required")

        # Description validation (optional but if provided, should be reasonable length)
        description = line.get('description', '')
        if description and len(description) > 255:
            errors.append(f"Line {line_number}: Description cannot exceed 255 characters")

        return errors

    def _create_tables(self):
        """Create split transaction tables if they don't exist"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Create split transactions table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS split_transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        parent_transaction_id INTEGER,
                        date TEXT NOT NULL,
                        description TEXT NOT NULL,
                        total_amount REAL NOT NULL,
                        account_id INTEGER NOT NULL,
                        type TEXT NOT NULL,
                        created_date TEXT NOT NULL,
                        created_by TEXT,
                        notes TEXT,
                        original_amount REAL,
                        FOREIGN KEY (parent_transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
                        FOREIGN KEY (account_id) REFERENCES accounts(id)
                    )
                ''')

                # Create split transaction lines table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS split_transaction_lines (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        split_transaction_id INTEGER NOT NULL,
                        category_id INTEGER,
                        account_id INTEGER,
                        amount REAL NOT NULL,
                        type TEXT NOT NULL DEFAULT 'expense',
                        description TEXT,
                        percentage REAL,
                        line_order INTEGER DEFAULT 0,
                        FOREIGN KEY (split_transaction_id) REFERENCES split_transactions(id) ON DELETE CASCADE,
                        FOREIGN KEY (category_id) REFERENCES categories(id),
                        FOREIGN KEY (account_id) REFERENCES accounts(id)
                    )
                ''')

                # Migrate: add type column to existing tables that don't have it
                try:
                    cursor.execute("SELECT type FROM split_transaction_lines LIMIT 1")
                except sqlite3.OperationalError:
                    cursor.execute("ALTER TABLE split_transaction_lines ADD COLUMN type TEXT NOT NULL DEFAULT 'expense'")

                # Migrate: add original_amount column to track pre-split amount for restoration
                try:
                    cursor.execute("SELECT original_amount FROM split_transactions LIMIT 1")
                except sqlite3.OperationalError:
                    cursor.execute("ALTER TABLE split_transactions ADD COLUMN original_amount REAL")

                # Create index for better performance
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_split_transactions_parent
                    ON split_transactions(parent_transaction_id)
                ''')

                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_split_transaction_lines_split
                    ON split_transaction_lines(split_transaction_id)
                ''')

                conn.commit()

        except sqlite3.Error as e:
            raise DatabaseError(f"Error creating split transaction tables: {str(e)}")

    def create_split_transaction(self, parent_transaction_id, date, description, total_amount,
                                account_id, transaction_type, split_lines, created_by=None, notes=None):
        """
        Create a new split transaction with multiple lines and enhanced validation

        Args:
            parent_transaction_id: ID of the original transaction (can be None for new splits)
            date: Transaction date
            description: Transaction description
            total_amount: Total amount of the transaction (abs of net)
            account_id: Account ID
            transaction_type: Type of transaction (income/expense)
            split_lines: List of split line dictionaries with keys: category_id, account_id, amount, description, type
            created_by: User who created the split
            notes: Additional notes

        Returns:
            Split transaction ID if successful, None otherwise
        """
        try:
            # Enhanced input validation
            self._validate_split_transaction_input(
                date, description, total_amount, account_id, transaction_type, split_lines
            )

            with get_db_connection(self.db_path) as (conn, cursor):
                if parent_transaction_id:
                    cursor.execute(
                        'SELECT date, amount, type, account_id FROM transactions WHERE id = ?',
                        (parent_transaction_id,)
                    )
                    parent = cursor.fetchone()
                    if parent is None:
                        raise ValueError('Original transaction not found')
                    if abs(float(parent[1]) - total_amount) > 0.01:
                        raise ValueError('Split lines must equal the original transaction amount')
                    if transaction_type != parent[2]:
                        raise ValueError('Split direction must match the original transaction')
                    cursor.execute(
                        'SELECT 1 FROM split_transactions WHERE parent_transaction_id = ?',
                        (parent_transaction_id,)
                    )
                    if cursor.fetchone():
                        raise ValueError('This transaction is already split')
                    date, account_id = parent[0], parent[3]

                # Validate split lines NET amount equals transaction total (Income - Expense)
                total_income = 0.0
                total_expense = 0.0

                for line in split_lines:
                    line_type = line.get('type', 'expense').lower()
                    amount = float(line.get('amount', 0))

                    if line_type == 'income':
                        total_income += amount
                    else:  # expense
                        total_expense += amount

                # Calculate net amount (same logic as split dialog)
                net_split_amount = total_income - total_expense
                net_split_abs = abs(net_split_amount)

                if abs(net_split_abs - total_amount) > 0.01:  # Allow for small rounding differences
                    raise ValueError(f"Split lines net amount ({net_split_abs:.2f}) does not match transaction total ({total_amount:.2f}). Income: {total_income:.2f}, Expense: {total_expense:.2f}, Net: {net_split_amount:.2f}")

                # Create split transaction record
                created_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                cursor.execute('''
                    INSERT INTO split_transactions
                    (parent_transaction_id, date, description, total_amount, account_id, type, created_date, created_by, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (parent_transaction_id, date, description, total_amount, account_id,
                      transaction_type, created_date, created_by, notes))

                split_transaction_id = cursor.lastrowid

                # Create split transaction lines — now stores type per line
                for i, line in enumerate(split_lines):
                    percentage = (line['amount'] / total_amount * 100) if total_amount != 0 else 0
                    line_type = line.get('type', 'expense').lower()

                    cursor.execute('''
                        INSERT INTO split_transaction_lines
                        (split_transaction_id, category_id, account_id, amount, type, description, percentage, line_order)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (split_transaction_id, line.get('category_id'), line.get('account_id'),
                          line['amount'], line_type, line.get('description', ''), percentage, i))

                # Handle transaction creation/update based on whether this is a new split or splitting existing
                if parent_transaction_id:
                    # Read and store the original transaction amount before overwriting
                    cursor.execute('SELECT amount FROM transactions WHERE id = ?', (parent_transaction_id,))
                    orig_row = cursor.fetchone()
                    if orig_row:
                        cursor.execute('UPDATE split_transactions SET original_amount = ? WHERE id = ?',
                                       (orig_row[0], split_transaction_id))

                    # Preserve the bank transaction amount and reconciliation state.
                    cursor.execute('''
                        UPDATE transactions
                        SET description = description || ' (SPLIT)'
                        WHERE id = ? AND description NOT LIKE '%(SPLIT)%'
                    ''', (parent_transaction_id,))
                else:
                    # For new split transactions, create a new transaction record in main transactions table
                    cursor.execute('''
                        INSERT INTO transactions
                        (date, description, amount, type, account_id, category_id)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (date, description, total_amount, transaction_type, account_id,
                          split_lines[0].get('category_id', 1) if split_lines else 1))

                    # Update the split transaction with the new transaction ID as parent
                    new_transaction_id = cursor.lastrowid
                    cursor.execute('''
                        UPDATE split_transactions
                        SET parent_transaction_id = ?
                        WHERE id = ?
                    ''', (new_transaction_id, split_transaction_id))

                conn.commit()
                return split_transaction_id

        except sqlite3.Error as e:
            raise DatabaseError(f"Error creating split transaction: {str(e)}")

    def get_split_transaction(self, split_transaction_id):
        """Get a split transaction with its lines"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get split transaction details
                cursor.execute('''
                    SELECT st.*, a.name as account_name
                    FROM split_transactions st
                    LEFT JOIN accounts a ON st.account_id = a.id
                    WHERE st.id = ?
                ''', (split_transaction_id,))

                split_transaction = cursor.fetchone()
                if not split_transaction:
                    return None

                # Convert to dictionary
                columns = [desc[0] for desc in cursor.description]
                split_data = dict(zip(columns, split_transaction))

                # Get split lines
                cursor.execute('''
                    SELECT stl.*, c.name as category_name, a.name as account_name
                    FROM split_transaction_lines stl
                    LEFT JOIN categories c ON stl.category_id = c.id
                    LEFT JOIN accounts a ON stl.account_id = a.id
                    WHERE stl.split_transaction_id = ?
                    ORDER BY stl.line_order
                ''', (split_transaction_id,))

                lines = []
                for row in cursor.fetchall():
                    line_columns = [desc[0] for desc in cursor.description]
                    line_data = dict(zip(line_columns, row))
                    lines.append(line_data)

                split_data['lines'] = lines
                return split_data

        except sqlite3.Error as e:
            raise DatabaseError(f"Error getting split transaction: {str(e)}")

    def get_all_split_parent_ids(self):
        """Get all parent_transaction_id values from split_transactions table.
        Returns a list of integer IDs for quick set-based lookup."""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute(
                    "SELECT DISTINCT parent_transaction_id FROM split_transactions "
                    "WHERE parent_transaction_id IS NOT NULL"
                )
                return [row[0] for row in cursor.fetchall()]
        except Exception:
            return []

    def get_all_split_transactions(self, account_id=None, start_date=None, end_date=None):
        """Get all split transactions with optional filters — includes lines for each"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                query = '''
                    SELECT st.*, a.name as account_name,
                           COUNT(stl.id) as line_count
                    FROM split_transactions st
                    LEFT JOIN accounts a ON st.account_id = a.id
                    LEFT JOIN split_transaction_lines stl ON st.id = stl.split_transaction_id
                    WHERE 1=1
                '''
                params = []

                if account_id:
                    query += ' AND st.account_id = ?'
                    params.append(account_id)

                if start_date:
                    query += ' AND st.date >= ?'
                    params.append(start_date)

                if end_date:
                    query += ' AND st.date <= ?'
                    params.append(end_date)

                query += ' GROUP BY st.id ORDER BY st.date DESC, st.created_date DESC'

                cursor.execute(query, params)

                split_transactions = []
                for row in cursor.fetchall():
                    columns = [desc[0] for desc in cursor.description]
                    split_data = dict(zip(columns, row))
                    # Load lines for each split so callers can compute income/expense/balance
                    split_data['lines'] = self._get_split_lines(split_data['id'])
                    split_transactions.append(split_data)

                return split_transactions

        except sqlite3.Error as e:
            raise DatabaseError(f"Error getting split transactions: {str(e)}")

    def update_split_transaction(self, split_transaction_id, date=None, description=None,
                                total_amount=None, split_lines=None, notes=None):
        """Update an existing split transaction"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get current split transaction
                current_split = self.get_split_transaction(split_transaction_id)
                if not current_split:
                    raise ValueError("Split transaction not found")

                if current_split.get('original_amount') is not None:
                    if total_amount is not None and abs(total_amount - current_split['original_amount']) > 0.01:
                        raise ValueError('Split lines must equal the original transaction amount')
                    if date is not None and date != current_split['date']:
                        raise ValueError('The original transaction date cannot be changed through its split')

                # Update split transaction record
                update_fields = []
                params = []

                if date is not None:
                    update_fields.append('date = ?')
                    params.append(date)

                if description is not None:
                    update_fields.append('description = ?')
                    params.append(description)

                if total_amount is not None:
                    update_fields.append('total_amount = ?')
                    params.append(total_amount)

                if notes is not None:
                    update_fields.append('notes = ?')
                    params.append(notes)

                if update_fields:
                    params.append(split_transaction_id)
                    cursor.execute(f'''
                        UPDATE split_transactions
                        SET {', '.join(update_fields)}
                        WHERE id = ?
                    ''', params)

                # Keep the parent transaction's amount in sync, mirroring
                # create_split_transaction() — otherwise account balances
                # and reports keep summing the stale pre-edit amount.
                if (total_amount is not None and current_split.get('parent_transaction_id')
                        and current_split.get('original_amount') is None):
                    cursor.execute(
                        'UPDATE transactions SET amount = ? WHERE id = ?',
                        (total_amount, current_split['parent_transaction_id'])
                    )

                # Update split lines if provided
                if split_lines is not None:
                    # Validate: net of lines must match total
                    final_total = total_amount if total_amount is not None else current_split['total_amount']
                    total_income = 0.0
                    total_expense = 0.0
                    for line in split_lines:
                        line_type = line.get('type', 'expense').lower()
                        amt = float(line.get('amount', 0))
                        if line_type == 'income':
                            total_income += amt
                        else:
                            total_expense += amt
                    net_abs = abs(total_income - total_expense)
                    if abs(net_abs - final_total) > 0.01:
                        raise ValueError(
                            f"Split lines net amount ({net_abs:.2f}) does not match transaction total ({final_total:.2f}). "
                            f"Income: {total_income:.2f}, Expense: {total_expense:.2f}")

                    # Delete existing lines
                    cursor.execute('DELETE FROM split_transaction_lines WHERE split_transaction_id = ?',
                                 (split_transaction_id,))

                    # Insert new lines — now stores type per line
                    for i, line in enumerate(split_lines):
                        percentage = (line['amount'] / final_total * 100) if final_total != 0 else 0
                        line_type = line.get('type', 'expense').lower()

                        cursor.execute('''
                            INSERT INTO split_transaction_lines
                            (split_transaction_id, category_id, account_id, amount, type, description, percentage, line_order)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (split_transaction_id, line.get('category_id'), line.get('account_id'),
                              line['amount'], line_type, line.get('description', ''), percentage, i))

                conn.commit()
                return True

        except sqlite3.Error as e:
            raise DatabaseError(f"Error updating split transaction: {str(e)}")

    def delete_split_transaction(self, split_transaction_id):
        """Delete a split transaction and its lines"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get split transaction details
                split_transaction = self.get_split_transaction(split_transaction_id)
                if not split_transaction:
                    raise ValueError("Split transaction not found")

                # If this split has a parent transaction, restore it to pre-split state
                if split_transaction['parent_transaction_id']:
                    # Use original_amount if available, otherwise fall back to total_amount
                    restore_amount = split_transaction.get('original_amount') or split_transaction['total_amount']
                    cursor.execute('''
                        UPDATE transactions
                        SET description = REPLACE(description, ' (SPLIT)', ''),
                            amount = ?
                        WHERE id = ?
                    ''', (restore_amount, split_transaction['parent_transaction_id']))

                # Delete split transaction (lines will be deleted by CASCADE)
                cursor.execute('DELETE FROM split_transactions WHERE id = ?', (split_transaction_id,))

                conn.commit()
                return True

        except sqlite3.Error as e:
            raise DatabaseError(f"Error deleting split transaction: {str(e)}")

    def get_transaction_splits(self, transaction_id):
        """Get all splits for a specific transaction"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT st.*, a.name as account_name
                    FROM split_transactions st
                    LEFT JOIN accounts a ON st.account_id = a.id
                    WHERE st.parent_transaction_id = ?
                    ORDER BY st.created_date DESC
                ''', (transaction_id,))

                splits = []
                for row in cursor.fetchall():
                    columns = [desc[0] for desc in cursor.description]
                    split_data = dict(zip(columns, row))

                    # Get lines for this split
                    split_data['lines'] = self._get_split_lines(split_data['id'])
                    splits.append(split_data)

                return splits

        except sqlite3.Error as e:
            raise DatabaseError(f"Error getting transaction splits: {str(e)}")

    def _get_split_lines(self, split_transaction_id):
        """Helper method to get split lines"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT stl.*, c.name as category_name, a.name as account_name
                    FROM split_transaction_lines stl
                    LEFT JOIN categories c ON stl.category_id = c.id
                    LEFT JOIN accounts a ON stl.account_id = a.id
                    WHERE stl.split_transaction_id = ?
                    ORDER BY stl.line_order
                ''', (split_transaction_id,))

                lines = []
                for row in cursor.fetchall():
                    columns = [desc[0] for desc in cursor.description]
                    line_data = dict(zip(columns, row))
                    lines.append(line_data)

                return lines

        except sqlite3.Error as e:
            raise DatabaseError(f"Error getting split lines: {str(e)}")

    def get_splits_for_ids(self, parent_ids):
        """Batch-fetch split details for multiple parent transaction IDs.
        Returns a dict mapping parent_transaction_id -> list of split dicts (with lines)."""
        if not parent_ids:
            return {}
        result = {}
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                placeholders = ','.join('?' * len(parent_ids))
                cursor.execute(f'''
                    SELECT st.*, a.name as account_name
                    FROM split_transactions st
                    LEFT JOIN accounts a ON st.account_id = a.id
                    WHERE st.parent_transaction_id IN ({placeholders})
                    ORDER BY st.created_date DESC
                ''', list(parent_ids))

                splits_by_parent = {}
                split_ids = []
                split_rows = []
                for row in cursor.fetchall():
                    columns = [desc[0] for desc in cursor.description]
                    split_data = dict(zip(columns, row))
                    split_ids.append(split_data['id'])
                    split_rows.append(split_data)
                    pid = split_data['parent_transaction_id']
                    splits_by_parent.setdefault(pid, []).append(split_data)

                if split_ids:
                    placeholders2 = ','.join('?' * len(split_ids))
                    cursor.execute(f'''
                        SELECT stl.*, c.name as category_name, a.name as account_name
                        FROM split_transaction_lines stl
                        LEFT JOIN categories c ON stl.category_id = c.id
                        LEFT JOIN accounts a ON stl.account_id = a.id
                        WHERE stl.split_transaction_id IN ({placeholders2})
                        ORDER BY stl.line_order
                    ''', split_ids)

                    lines_by_split = {}
                    for row in cursor.fetchall():
                        columns = [desc[0] for desc in cursor.description]
                        line_data = dict(zip(columns, row))
                        sid = line_data['split_transaction_id']
                        lines_by_split.setdefault(sid, []).append(line_data)

                    for split_data in split_rows:
                        split_data['lines'] = lines_by_split.get(split_data['id'], [])

                result = splits_by_parent
        except sqlite3.Error as e:
            raise DatabaseError(f"Error batch-fetching splits: {str(e)}")
        return result
