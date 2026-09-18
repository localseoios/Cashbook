import logging
import sqlite3
import json
from datetime import datetime, timedelta
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class BillReminder:
    """
    Class for managing bill reminders
    """
    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize the database tables for reminders"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Create reminder_settings table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS reminder_settings (
                        id INTEGER PRIMARY KEY,
                        user_id INTEGER,
                        days_before INTEGER DEFAULT 3,
                        reminder_time TEXT DEFAULT '09:00',
                        enabled INTEGER DEFAULT 1,
                        notification_type TEXT DEFAULT 'popup',
                        last_check TEXT
                    )
                """)

                # Create reminder_history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS reminder_history (
                        id INTEGER PRIMARY KEY,
                        bill_id INTEGER,
                        reminder_date TEXT,
                        dismissed INTEGER DEFAULT 0,
                        FOREIGN KEY (bill_id) REFERENCES bills(id)
                    )
                """)

                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
    
    def get_settings(self, user_id=None):
        """
        Get reminder settings for a user
        
        Args:
            user_id: User ID (optional)
            
        Returns:
            Dictionary of reminder settings
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                if user_id:
                    cursor.execute("SELECT * FROM reminder_settings WHERE user_id = ?", (user_id,))
                else:
                    cursor.execute("SELECT * FROM reminder_settings WHERE user_id IS NULL")

                settings = cursor.fetchone()

                if not settings:
                    # Create default settings
                    if user_id:
                        cursor.execute("""
                            INSERT INTO reminder_settings
                            (user_id, days_before, reminder_time, enabled, notification_type)
                            VALUES (?, 3, '09:00', 1, 'popup')
                        """, (user_id,))
                    else:
                        cursor.execute("""
                            INSERT INTO reminder_settings
                            (days_before, reminder_time, enabled, notification_type)
                            VALUES (3, '09:00', 1, 'popup')
                        """)

                    conn.commit()

                    if user_id:
                        cursor.execute("SELECT * FROM reminder_settings WHERE user_id = ?", (user_id,))
                    else:
                        cursor.execute("SELECT * FROM reminder_settings WHERE user_id IS NULL")

                    settings = cursor.fetchone()

                # Convert to dictionary
                settings_dict = {}
                if settings:
                    for i, column in enumerate(cursor.description):
                        settings_dict[column[0]] = settings[i]

                return settings_dict

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return {}
    
    def update_settings(self, settings, user_id=None):
        """
        Update reminder settings
        
        Args:
            settings: Dictionary of settings to update
            user_id: User ID (optional)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Check if settings exist
                if user_id:
                    cursor.execute("SELECT id FROM reminder_settings WHERE user_id = ?", (user_id,))
                else:
                    cursor.execute("SELECT id FROM reminder_settings WHERE user_id IS NULL")

                existing = cursor.fetchone()

                if existing:
                    # Update existing settings
                    set_clause = ", ".join([f"{key} = ?" for key in settings.keys()])
                    values = list(settings.values())

                    if user_id:
                        cursor.execute(f"UPDATE reminder_settings SET {set_clause} WHERE user_id = ?",
                                      values + [user_id])
                    else:
                        cursor.execute(f"UPDATE reminder_settings SET {set_clause} WHERE user_id IS NULL",
                                      values)
                else:
                    # Create new settings
                    keys = list(settings.keys())
                    if user_id:
                        keys.append("user_id")

                    placeholders = ", ".join(["?" for _ in range(len(keys))])
                    columns = ", ".join(keys)

                    values = list(settings.values())
                    if user_id:
                        values.append(user_id)

                    cursor.execute(f"INSERT INTO reminder_settings ({columns}) VALUES ({placeholders})",
                                  values)

                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return False
    
    def check_due_bills(self):
        """
        Check for bills that are due soon
        
        Returns:
            List of bills that need reminders
        """
        try:
            # Get settings
            settings = self.get_settings()
            days_before = settings.get("days_before", 3)
            enabled = settings.get("enabled", 1)
            
            if not enabled:
                return []
            
            # Calculate date range
            today = datetime.now().date()
            reminder_date = today + timedelta(days=days_before)

            # Update last check time
            self.update_settings({"last_check": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

            # Get bills due within the reminder window (today through
            # reminder_date), not just on the single exact reminder_date.
            # This is only triggered manually (no scheduler), so an exact-
            # date match meant a bill's entire reminder window silently
            # passed with no reminder if the user didn't click Check for
            # Due Bills on that one specific day. reminder_history's own
            # per-day dedup (below) still prevents duplicate reminders once
            # caught up.
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("""
                    SELECT b.*, c.name as category_name, a.name as account_name
                    FROM bills b
                    LEFT JOIN categories c ON b.category_id = c.id
                    LEFT JOIN accounts a ON b.account_id = a.id
                    WHERE b.due_date BETWEEN ? AND ? AND b.status = 'unpaid'
                """, (today.strftime("%Y-%m-%d"), reminder_date.strftime("%Y-%m-%d")))

                bills = cursor.fetchall()

                # Convert to dictionary
                result = []
                for bill in bills:
                    bill_dict = {}
                    for i, column in enumerate(cursor.description):
                        bill_dict[column[0]] = bill[i]

                    # Check if reminder already exists
                    cursor.execute("""
                        SELECT * FROM reminder_history
                        WHERE bill_id = ? AND reminder_date = ? AND dismissed = 0
                    """, (bill_dict["id"], today.strftime("%Y-%m-%d")))

                    if not cursor.fetchone():
                        # Create reminder history
                        cursor.execute("""
                            INSERT INTO reminder_history (bill_id, reminder_date, dismissed)
                            VALUES (?, ?, 0)
                        """, (bill_dict["id"], today.strftime("%Y-%m-%d")))

                        result.append(bill_dict)

                conn.commit()
                return result

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return []
    
    def get_active_reminders(self):
        """
        Get active (non-dismissed) reminders
        
        Returns:
            List of active reminders with bill details
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("""
                    SELECT r.*, b.payee, b.amount, b.due_date, b.status
                    FROM reminder_history r
                    JOIN bills b ON r.bill_id = b.id
                    WHERE r.dismissed = 0 AND b.status = 'unpaid'
                    ORDER BY b.due_date ASC
                """)

                reminders = cursor.fetchall()

                # Convert to dictionary
                result = []
                for reminder in reminders:
                    reminder_dict = {}
                    for i, column in enumerate(cursor.description):
                        reminder_dict[column[0]] = reminder[i]
                    result.append(reminder_dict)

                return result

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return []
    
    def dismiss_reminder(self, reminder_id):
        """
        Dismiss a reminder
        
        Args:
            reminder_id: ID of the reminder to dismiss
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("UPDATE reminder_history SET dismissed = 1 WHERE id = ?", (reminder_id,))
                conn.commit()
                return True

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return False
    
    def export_to_calendar(self, file_path):
        """
        Export upcoming bills to iCalendar format
        
        Args:
            file_path: Path to save the calendar file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            from icalendar import Calendar, Event
            from datetime import datetime, timedelta
            import pytz
            
            # Get upcoming bills
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("""
                    SELECT b.*, c.name as category_name, a.name as account_name
                    FROM bills b
                    LEFT JOIN categories c ON b.category_id = c.id
                    LEFT JOIN accounts a ON b.account_id = a.id
                    WHERE b.status = 'unpaid'
                    ORDER BY b.due_date ASC
                """)

                bills = cursor.fetchall()
                columns = [column[0] for column in cursor.description]

            # Create calendar
            cal = Calendar()
            cal.add('prodid', '-//Cashbook//cashbook.app//')
            cal.add('version', '2.0')

            # Add bills as events
            for bill in bills:
                bill_dict = {}
                for i, col_name in enumerate(columns):
                    bill_dict[col_name] = bill[i]

                event = Event()
                event.add('summary', f"Bill Due: {bill_dict['payee']}")
                event.add('description', f"Amount: ${bill_dict['amount']:.2f}\nCategory: {bill_dict.get('category_name', 'Uncategorized')}")

                # Parse due date
                due_date = datetime.strptime(bill_dict['due_date'], "%Y-%m-%d").date()
                event.add('dtstart', due_date)

                # Add reminder 3 days before
                from icalendar import vDuration
                event.add('valarm', {
                    'action': 'DISPLAY',
                    'description': f"Bill Due: {bill_dict['payee']} - ${bill_dict['amount']:.2f}",
                    'trigger': vDuration(-timedelta(days=3))
                })

                cal.add_component(event)
            
            # Write to file
            with open(file_path, 'wb') as f:
                f.write(cal.to_ical())
            
            return True
            
        except Exception as e:
            logger.error(f"Error exporting to calendar: {e}")
            return False
