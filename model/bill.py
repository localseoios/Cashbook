import logging
import sqlite3
from datetime import datetime, timedelta
from model.base_model import BaseModel

logger = logging.getLogger(__name__)


class Bill(BaseModel):
    """
    Model class for bills
    Represents bills and recurring payments in the cashbook system
    """
    def __init__(self, db_path, id=None, payee=None, amount=0.0, due_date=None, 
                 status="unpaid", category_id=None, account_id=None, 
                 recurring=0, recurrence_pattern=None, description=None):
        super().__init__(db_path)
        self.id = id
        self.payee = payee
        self.amount = amount
        self.due_date = due_date
        self.status = status
        self.category_id = category_id
        self.account_id = account_id
        self.recurring = recurring
        self.recurrence_pattern = recurrence_pattern
        self.description = description

    def table_name(self):
        return "bills"

    def fields(self):
        return ["id", "payee", "amount", "due_date", "status", "category_id", 
                "account_id", "recurring", "recurrence_pattern", "description"]

    def primary_key(self):
        return "id"

    def validate(self):
        """Validate bill data"""
        if not self.payee:
            raise ValueError("Payee is required")
        
        if self.amount <= 0:
            raise ValueError("Amount must be greater than zero")
        
        if not self.due_date:
            raise ValueError("Due date is required")
        
        if self.status not in ["unpaid", "paid", "partial", "cancelled"]:
            raise ValueError("Invalid status")
        
        if self.recurring and not self.recurrence_pattern:
            raise ValueError("Recurrence pattern is required for recurring bills")
        
        return True

    def save(self):
        """Save the bill to the database"""
        self.validate()
        
        data = {
            "payee": self.payee,
            "amount": self.amount,
            "due_date": self.due_date,
            "status": self.status,
            "category_id": self.category_id,
            "account_id": self.account_id,
            "recurring": self.recurring,
            "recurrence_pattern": self.recurrence_pattern,
            "description": self.description
        }
        
        if self.id:
            # Update existing bill
            return self.update(self.id, data)
        else:
            # Create new bill
            self.id = self.create(data)
            
            # If it's a recurring bill, generate the next occurrence
            if self.recurring and self.id:
                self.generate_next_occurrence()
                
            return self.id is not None

    def get_all_bills(self, status=None, due_before=None, due_after=None, account_id=None):
        """
        Get all bills with optional filtering
        
        Args:
            status: Filter by status (unpaid, paid, partial, cancelled)
            due_before: Filter by due date before this date
            due_after: Filter by due date after this date
            account_id: Filter by account ID
            
        Returns:
            List of bills
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Start building the query
            query = """
                SELECT b.*, c.name as category_name, a.name as account_name
                FROM bills b
                LEFT JOIN categories c ON b.category_id = c.id
                LEFT JOIN accounts a ON b.account_id = a.id
                WHERE 1=1
            """
            params = []
            
            # Add filters
            if status:
                query += " AND b.status = ?"
                params.append(status)
                
            if due_before:
                query += " AND b.due_date <= ?"
                params.append(due_before)
                
            if due_after:
                query += " AND b.due_date >= ?"
                params.append(due_after)
                
            if account_id:
                query += " AND b.account_id = ?"
                params.append(account_id)
                
            # Order by due date
            query += " ORDER BY b.due_date ASC"
            
            cursor.execute(query, params)
            bills = cursor.fetchall()
            
            # Convert to dictionary
            result = []
            for bill in bills:
                bill_dict = {}
                for i, column in enumerate(cursor.description):
                    bill_dict[column[0]] = bill[i]
                result.append(bill_dict)
                
            conn.close()
            return result
            
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return []

    def get_upcoming_bills(self, days=30, account_id=None):
        """
        Get upcoming bills due within the specified number of days
        
        Args:
            days: Number of days to look ahead
            account_id: Filter by account ID
            
        Returns:
            List of upcoming bills
        """
        today = datetime.now().strftime("%Y-%m-%d")
        future_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        
        return self.get_all_bills(
            status="unpaid", 
            due_after=today, 
            due_before=future_date,
            account_id=account_id
        )

    def get_overdue_bills(self, account_id=None):
        """
        Get overdue bills (due date has passed but still unpaid)
        
        Args:
            account_id: Filter by account ID
            
        Returns:
            List of overdue bills
        """
        today = datetime.now().strftime("%Y-%m-%d")
        
        return self.get_all_bills(
            status="unpaid", 
            due_before=today,
            account_id=account_id
        )

    def mark_as_paid(self, bill_id, transaction_id=None):
        """
        Mark a bill as paid
        
        Args:
            bill_id: ID of the bill to mark as paid
            transaction_id: ID of the transaction used to pay the bill
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Update bill status
            cursor.execute(
                "UPDATE bills SET status = ? WHERE id = ?",
                ("paid", bill_id)
            )
            
            # If transaction_id is provided, link the bill to the transaction
            if transaction_id:
                # Check if bill_transactions table exists
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bill_transactions'")
                if not cursor.fetchone():
                    # Create bill_transactions table
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS bill_transactions (
                            bill_id INTEGER,
                            transaction_id INTEGER,
                            PRIMARY KEY (bill_id, transaction_id),
                            FOREIGN KEY (bill_id) REFERENCES bills(id),
                            FOREIGN KEY (transaction_id) REFERENCES transactions(id)
                        )
                    """)
                
                # Link bill to transaction
                cursor.execute(
                    "INSERT INTO bill_transactions (bill_id, transaction_id) VALUES (?, ?)",
                    (bill_id, transaction_id)
                )
            
            conn.commit()
            conn.close()
            
            # If it's a recurring bill, generate the next occurrence
            bill = self.get_by_id(bill_id)
            if bill and bill.get("recurring"):
                self.generate_next_occurrence(bill)
                
            return True
            
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return False

    def mark_as_partial(self, bill_id, amount_paid, transaction_id=None):
        """
        Mark a bill as partially paid
        
        Args:
            bill_id: ID of the bill to mark as partially paid
            amount_paid: Amount paid
            transaction_id: ID of the transaction used to pay the bill
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Get current bill
            cursor.execute("SELECT * FROM bills WHERE id = ?", (bill_id,))
            bill = cursor.fetchone()
            
            if not bill:
                conn.close()
                return False
                
            # Convert to dictionary
            bill_dict = {}
            for i, column in enumerate(cursor.description):
                bill_dict[column[0]] = bill[i]
                
            # Calculate remaining amount
            remaining = bill_dict["amount"] - amount_paid
            
            if remaining <= 0:
                # If remaining amount is zero or negative, mark as paid
                return self.mark_as_paid(bill_id, transaction_id)
                
            # Update bill status
            cursor.execute(
                "UPDATE bills SET status = ? WHERE id = ?",
                ("partial", bill_id)
            )
            
            # If transaction_id is provided, link the bill to the transaction
            if transaction_id:
                # Check if bill_transactions table exists
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bill_transactions'")
                if not cursor.fetchone():
                    # Create bill_transactions table
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS bill_transactions (
                            bill_id INTEGER,
                            transaction_id INTEGER,
                            amount REAL,
                            PRIMARY KEY (bill_id, transaction_id),
                            FOREIGN KEY (bill_id) REFERENCES bills(id),
                            FOREIGN KEY (transaction_id) REFERENCES transactions(id)
                        )
                    """)
                
                # Link bill to transaction with amount
                cursor.execute(
                    "INSERT INTO bill_transactions (bill_id, transaction_id, amount) VALUES (?, ?, ?)",
                    (bill_id, transaction_id, amount_paid)
                )
            
            conn.commit()
            conn.close()
            return True
            
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return False

    def generate_next_occurrence(self, bill=None):
        """
        Generate the next occurrence of a recurring bill
        
        Args:
            bill: Bill data (if None, use self)
            
        Returns:
            ID of the new bill if successful, None otherwise
        """
        if not bill:
            if not self.id or not self.recurring or not self.recurrence_pattern:
                return None
                
            bill_data = {
                "id": self.id,
                "payee": self.payee,
                "amount": self.amount,
                "due_date": self.due_date,
                "status": self.status,
                "category_id": self.category_id,
                "account_id": self.account_id,
                "recurring": self.recurring,
                "recurrence_pattern": self.recurrence_pattern,
                "description": self.description
            }
        else:
            bill_data = bill
            
        # Parse recurrence pattern
        pattern = bill_data.get("recurrence_pattern", "")
        if not pattern:
            return None
            
        # Calculate next due date based on pattern
        try:
            current_due_date = datetime.strptime(bill_data.get("due_date"), "%Y-%m-%d")
            
            if pattern == "daily":
                next_due_date = current_due_date + timedelta(days=1)
            elif pattern == "weekly":
                next_due_date = current_due_date + timedelta(weeks=1)
            elif pattern == "biweekly":
                next_due_date = current_due_date + timedelta(weeks=2)
            elif pattern == "monthly":
                # Add one month (approximately)
                month = current_due_date.month + 1
                year = current_due_date.year
                if month > 12:
                    month = 1
                    year += 1
                next_due_date = current_due_date.replace(year=year, month=month)
            elif pattern == "quarterly":
                # Add three months (approximately)
                month = current_due_date.month + 3
                year = current_due_date.year
                if month > 12:
                    month -= 12
                    year += 1
                next_due_date = current_due_date.replace(year=year, month=month)
            elif pattern == "yearly":
                next_due_date = current_due_date.replace(year=current_due_date.year + 1)
            else:
                # Invalid pattern
                return None
                
            # Create new bill with next due date
            new_bill = Bill(
                db_path=self.db_path,
                payee=bill_data.get("payee"),
                amount=bill_data.get("amount"),
                due_date=next_due_date.strftime("%Y-%m-%d"),
                status="unpaid",
                category_id=bill_data.get("category_id"),
                account_id=bill_data.get("account_id"),
                recurring=bill_data.get("recurring"),
                recurrence_pattern=bill_data.get("recurrence_pattern"),
                description=bill_data.get("description")
            )
            
            # Save new bill
            if new_bill.save():
                return new_bill.id
                
            return None
            
        except Exception as e:
            logger.error(f"Error generating next occurrence: {e}")
            return None
