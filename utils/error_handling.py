"""
Enhanced Error Handling and Recovery System for Cashbook Application
Provides comprehensive error handling, logging, and recovery options
"""
import logging
import traceback
import sqlite3
import os
import sys
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable, Union
from enum import Enum
import tkinter as tk
from tkinter import messagebox

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for better classification"""
    DATABASE = "database"
    VALIDATION = "validation"
    NETWORK = "network"
    FILE_IO = "file_io"
    USER_INPUT = "user_input"
    SYSTEM = "system"
    BUSINESS_LOGIC = "business_logic"
    UI = "ui"


class CashbookError(Exception):
    """Base exception class for Cashbook application"""
    
    def __init__(self, message: str, category: ErrorCategory = ErrorCategory.SYSTEM,
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM, 
                 recovery_suggestions: List[str] = None,
                 technical_details: str = None):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.recovery_suggestions = recovery_suggestions or []
        self.technical_details = technical_details
        self.timestamp = datetime.now()


class DatabaseError(CashbookError):
    """Database-related errors"""
    
    def __init__(self, message: str, sql_query: str = None, 
                 severity: ErrorSeverity = ErrorSeverity.HIGH, **kwargs):
        super().__init__(message, ErrorCategory.DATABASE, severity, **kwargs)
        self.sql_query = sql_query


class ValidationError(CashbookError):
    """Validation-related errors"""
    
    def __init__(self, message: str, field_name: str = None, 
                 field_value: Any = None, **kwargs):
        super().__init__(message, ErrorCategory.VALIDATION, ErrorSeverity.LOW, **kwargs)
        self.field_name = field_name
        self.field_value = field_value


class BusinessLogicError(CashbookError):
    """Business logic errors"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(message, ErrorCategory.BUSINESS_LOGIC, ErrorSeverity.MEDIUM, **kwargs)


class ErrorLogger:
    """Centralized error logging system"""
    
    def __init__(self, log_file: str = "cashbook_errors.log", 
                 max_log_size: int = 10 * 1024 * 1024):  # 10MB
        self.log_file = log_file
        self.max_log_size = max_log_size
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging configuration"""
        # Create logs directory if it doesn't exist
        log_dir = os.path.dirname(self.log_file) if os.path.dirname(self.log_file) else "logs"
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger('CashbookApp')
    
    def log_error(self, error: Union[Exception, CashbookError], context: Dict[str, Any] = None):
        """Log an error with context information"""
        context = context or {}
        
        if isinstance(error, CashbookError):
            log_data = {
                'error_type': type(error).__name__,
                'message': error.message,
                'category': error.category.value,
                'severity': error.severity.value,
                'timestamp': error.timestamp.isoformat(),
                'recovery_suggestions': error.recovery_suggestions,
                'technical_details': error.technical_details,
                'context': context
            }
            
            # Add specific error details
            if isinstance(error, DatabaseError):
                log_data['sql_query'] = error.sql_query
            elif isinstance(error, ValidationError):
                log_data['field_name'] = error.field_name
                log_data['field_value'] = str(error.field_value)
        else:
            log_data = {
                'error_type': type(error).__name__,
                'message': str(error),
                'category': ErrorCategory.SYSTEM.value,
                'severity': ErrorSeverity.MEDIUM.value,
                'timestamp': datetime.now().isoformat(),
                'traceback': traceback.format_exc(),
                'context': context
            }
        
        # Log based on severity
        if isinstance(error, CashbookError):
            if error.severity == ErrorSeverity.CRITICAL:
                self.logger.critical(json.dumps(log_data, indent=2))
            elif error.severity == ErrorSeverity.HIGH:
                self.logger.error(json.dumps(log_data, indent=2))
            elif error.severity == ErrorSeverity.MEDIUM:
                self.logger.warning(json.dumps(log_data, indent=2))
            else:
                self.logger.info(json.dumps(log_data, indent=2))
        else:
            self.logger.error(json.dumps(log_data, indent=2))
        
        # Rotate log if too large
        self.rotate_log_if_needed()
    
    def rotate_log_if_needed(self):
        """Rotate log file if it's too large"""
        try:
            if os.path.exists(self.log_file) and os.path.getsize(self.log_file) > self.max_log_size:
                # Create backup
                backup_file = f"{self.log_file}.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                os.rename(self.log_file, backup_file)
                
                # Remove old backups (keep only last 5)
                log_dir = os.path.dirname(self.log_file) or "."
                backup_files = [f for f in os.listdir(log_dir) 
                               if f.startswith(os.path.basename(self.log_file)) and f != os.path.basename(self.log_file)]
                backup_files.sort(reverse=True)
                
                for old_backup in backup_files[5:]:
                    try:
                        os.remove(os.path.join(log_dir, old_backup))
                    except OSError:
                        pass
        except Exception:
            pass  # Don't let log rotation errors break the application


class ErrorHandler:
    """Centralized error handling system"""
    
    def __init__(self, logger: ErrorLogger = None):
        self.logger = logger or ErrorLogger()
        self.recovery_handlers: Dict[ErrorCategory, List[Callable]] = {}
        self.user_notification_enabled = True
        
        # Register default recovery handlers
        self.register_default_handlers()
    
    def register_recovery_handler(self, category: ErrorCategory, handler: Callable):
        """Register a recovery handler for a specific error category"""
        if category not in self.recovery_handlers:
            self.recovery_handlers[category] = []
        self.recovery_handlers[category].append(handler)
    
    def register_default_handlers(self):
        """Register default recovery handlers"""
        # Database recovery handlers
        self.register_recovery_handler(ErrorCategory.DATABASE, self.handle_database_error)
        
        # File I/O recovery handlers
        self.register_recovery_handler(ErrorCategory.FILE_IO, self.handle_file_io_error)
        
        # Network recovery handlers
        self.register_recovery_handler(ErrorCategory.NETWORK, self.handle_network_error)
    
    def handle_error(self, error: Union[Exception, CashbookError], 
                    context: Dict[str, Any] = None, 
                    show_user_dialog: bool = True) -> bool:
        """
        Handle an error with logging, recovery attempts, and user notification
        
        Returns:
            bool: True if error was recovered, False otherwise
        """
        context = context or {}
        
        # Log the error
        self.logger.log_error(error, context)
        
        # Determine error category
        if isinstance(error, CashbookError):
            category = error.category
        else:
            category = self.categorize_error(error)
        
        # Attempt recovery
        recovery_successful = self.attempt_recovery(error, category, context)
        
        # Show user notification if enabled and appropriate
        if show_user_dialog and self.user_notification_enabled:
            self.show_user_error_dialog(error, recovery_successful, context)
        
        return recovery_successful
    
    def categorize_error(self, error: Exception) -> ErrorCategory:
        """Categorize a generic exception"""
        error_type = type(error).__name__
        error_message = str(error).lower()
        
        if isinstance(error, sqlite3.Error) or 'database' in error_message:
            return ErrorCategory.DATABASE
        elif isinstance(error, (FileNotFoundError, PermissionError, OSError)):
            return ErrorCategory.FILE_IO
        elif 'network' in error_message or 'connection' in error_message:
            return ErrorCategory.NETWORK
        elif isinstance(error, ValueError) and 'validation' in error_message:
            return ErrorCategory.VALIDATION
        else:
            return ErrorCategory.SYSTEM
    
    def attempt_recovery(self, error: Union[Exception, CashbookError], 
                        category: ErrorCategory, context: Dict[str, Any]) -> bool:
        """Attempt to recover from an error"""
        if category not in self.recovery_handlers:
            return False
        
        for handler in self.recovery_handlers[category]:
            try:
                if handler(error, context):
                    return True
            except Exception as recovery_error:
                # Log recovery failure but don't let it break the main error handling
                self.logger.log_error(recovery_error, {
                    'original_error': str(error),
                    'recovery_handler': handler.__name__
                })
        
        return False
    
    def handle_database_error(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Handle database errors with recovery attempts"""
        try:
            # Check if it's a connection issue
            if 'database is locked' in str(error).lower():
                # Wait and retry
                import time
                time.sleep(1)
                return True
            
            # Check if it's a missing table issue
            if 'no such table' in str(error).lower():
                # Attempt to create missing tables
                db_path = context.get('db_path')
                if db_path:
                    return self.recreate_missing_tables(db_path, str(error))
            
            # Check if it's a corrupted database
            if 'database disk image is malformed' in str(error).lower():
                # Attempt database repair
                db_path = context.get('db_path')
                if db_path:
                    return self.repair_database(db_path)
        
        except Exception:
            pass
        
        return False
    
    def handle_file_io_error(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Handle file I/O errors with recovery attempts"""
        try:
            if isinstance(error, FileNotFoundError):
                # Attempt to create missing directories
                file_path = context.get('file_path')
                if file_path:
                    directory = os.path.dirname(file_path)
                    if directory and not os.path.exists(directory):
                        os.makedirs(directory, exist_ok=True)
                        return True
            
            elif isinstance(error, PermissionError):
                # Suggest running as administrator or changing permissions
                return False  # Can't automatically fix permission issues
        
        except Exception:
            pass
        
        return False
    
    def handle_network_error(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Handle network errors with recovery attempts"""
        # For now, just return False as network errors usually require user intervention
        return False
    
    def recreate_missing_tables(self, db_path: str, error_message: str) -> bool:
        """Attempt to recreate missing database tables"""
        try:
            # This would need to be implemented based on your specific database schema
            # For now, return False
            return False
        except Exception:
            return False
    
    def repair_database(self, db_path: str) -> bool:
        """Attempt to recover a corrupted database's data into a fresh file.

        Never deletes the original in place — sqlite_master rows describe
        every table/index/trigger, so dropping them destroys the schema
        (and with it the data) rather than repairing anything. Instead this
        dumps whatever rows are still readable (via iterdump, which walks
        row-by-row and can skip past corrupted pages) into a brand new
        database file, and only swaps it in if that recovery actually
        produced a real schema.
        """
        import shutil
        import sqlite3

        backup_path = f"{db_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            shutil.copy2(db_path, backup_path)
        except Exception:
            logger.error(f"Could not back up {db_path} before repair attempt, aborting")
            return False

        recovered_path = f"{db_path}.recovered_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            with get_db_connection(db_path) as (conn, cursor):
                cursor.execute("PRAGMA integrity_check")
                result = cursor.fetchone()
                if result[0] == "ok":
                    return True  # Nothing to repair

                dump_statements = list(conn.iterdump())

            if not dump_statements:
                logger.error(f"Could not recover any data from {db_path}")
                return False

            recovered_conn = sqlite3.connect(recovered_path)
            try:
                for statement in dump_statements:
                    recovered_conn.execute(statement)
                recovered_conn.commit()

                table_count = recovered_conn.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'"
                ).fetchone()[0]
            finally:
                recovered_conn.close()

            if table_count == 0:
                logger.error(f"Recovery of {db_path} produced no tables, keeping original")
                os.remove(recovered_path)
                return False

            # Swap the recovered database in; the pre-repair copy stays at backup_path.
            os.replace(recovered_path, db_path)
            logger.warning(
                f"Recovered {db_path} into a fresh database from {len(dump_statements)} "
                f"statements; pre-repair copy kept at {backup_path}"
            )
            return True

        except Exception as e:
            logger.error(f"Database repair failed for {db_path}: {e}")
            if os.path.exists(recovered_path):
                try:
                    os.remove(recovered_path)
                except Exception:
                    pass
            return False
    
    def show_user_error_dialog(self, error: Union[Exception, CashbookError], 
                              recovery_successful: bool, context: Dict[str, Any]):
        """Show user-friendly error dialog"""
        if isinstance(error, CashbookError):
            title = f"{error.category.value.title()} Error"
            message = error.message
            recovery_suggestions = error.recovery_suggestions
        else:
            title = "Application Error"
            message = str(error)
            recovery_suggestions = []
        
        # Create detailed message
        detailed_message = message
        
        if recovery_successful:
            detailed_message += "\n\nThe error has been automatically resolved."
        elif recovery_suggestions:
            detailed_message += "\n\nSuggested actions:"
            for suggestion in recovery_suggestions:
                detailed_message += f"\n- {suggestion}"
        
        # Show appropriate dialog based on severity
        if isinstance(error, CashbookError) and error.severity == ErrorSeverity.CRITICAL:
            messagebox.showerror(title, detailed_message)
        elif isinstance(error, CashbookError) and error.severity == ErrorSeverity.HIGH:
            messagebox.showerror(title, detailed_message)
        elif isinstance(error, CashbookError) and error.severity == ErrorSeverity.MEDIUM:
            messagebox.showwarning(title, detailed_message)
        else:
            messagebox.showinfo(title, detailed_message)


class ErrorRecoveryDialog:
    """Dialog for showing error details and recovery options"""
    
    def __init__(self, parent, error: Union[Exception, CashbookError], 
                 recovery_options: List[Dict[str, Any]] = None):
        self.parent = parent
        self.error = error
        self.recovery_options = recovery_options or []
        self.result = None
        
        self.create_dialog()
    
    def create_dialog(self):
        """Create the error recovery dialog"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Error Recovery")
        self.dialog.geometry("600x400")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        self.dialog.protocol("WM_DELETE_WINDOW", self._close)
        self.dialog.bind("<Escape>", lambda e: self._close())

        # Center the dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the dialog UI"""
        main_frame = tk.Frame(self.dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Error icon and title
        header_frame = tk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        error_icon = tk.Label(header_frame, text="Warning", font=("Segoe UI", 14, "bold"))
        error_icon.pack(side="left", padx=(0, 10))
        
        title_label = tk.Label(
            header_frame,
            text="An Error Occurred",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(side="left")
        
        # Error message
        message_frame = tk.Labelframe(main_frame, text="Error Details", padding=10)
        message_frame.pack(fill="x", pady=(0, 20))
        
        message_text = tk.Text(
            message_frame,
            height=6,
            wrap="word",
            font=("Segoe UI", 10),
            state="disabled"
        )
        message_text.pack(fill="both", expand=True)
        
        # Insert error message
        error_message = str(self.error)
        if isinstance(self.error, CashbookError) and self.error.technical_details:
            error_message += f"\n\nTechnical Details:\n{self.error.technical_details}"
        
        message_text.config(state="normal")
        message_text.insert("1.0", error_message)
        message_text.config(state="disabled")
        
        # Recovery options
        if self.recovery_options:
            options_frame = tk.Labelframe(main_frame, text="Recovery Options", padding=10)
            options_frame.pack(fill="x", pady=(0, 20))
            
            for i, option in enumerate(self.recovery_options):
                btn = tk.Button(
                    options_frame,
                    text=option['text'],
                    command=lambda opt=option: self.select_option(opt),
                    width=30
                )
                btn.pack(pady=5)
        
        # Buttons
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill="x")
        
        tk.Button(
            button_frame,
            text="Close",
            command=self._close,
            width=10
        ).pack(side="right")
        
        tk.Button(
            button_frame,
            text="Copy Error",
            command=self.copy_error,
            width=10
        ).pack(side="right", padx=(0, 10))
    
    def _close(self):
        self.parent.focus_set()
        self.dialog.destroy()

    def select_option(self, option: Dict[str, Any]):
        """Handle recovery option selection"""
        self.result = option
        if 'callback' in option:
            option['callback']()
        self.parent.focus_set()
        self.dialog.destroy()
    
    def copy_error(self):
        """Copy error details to clipboard"""
        error_text = f"Error: {str(self.error)}\n"
        error_text += f"Time: {datetime.now().isoformat()}\n"
        
        if isinstance(self.error, CashbookError):
            error_text += f"Category: {self.error.category.value}\n"
            error_text += f"Severity: {self.error.severity.value}\n"
            if self.error.technical_details:
                error_text += f"Technical Details: {self.error.technical_details}\n"
        
        self.dialog.clipboard_clear()
        self.dialog.clipboard_append(error_text)
        messagebox.showinfo("Copied", "Error details copied to clipboard")


# Global error handler instance
_global_error_handler = None

def get_error_handler() -> ErrorHandler:
    """Get the global error handler instance"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    return _global_error_handler

def handle_error(error: Union[Exception, CashbookError],
                context: Dict[str, Any] = None,
                show_dialog: bool = True) -> bool:
    """Convenience function to handle errors using the global handler"""
    return get_error_handler().handle_error(error, context, show_dialog)


def error_handler(show_dialog: bool = True,
                 category: ErrorCategory = None,
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 recovery_suggestions: List[str] = None):
    """
    Decorator for automatic error handling

    Usage:
        @error_handler(show_dialog=True, category=ErrorCategory.DATABASE)
        def some_database_function():
            # Function code here
            pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except CashbookError as e:
                # Already a CashbookError, just handle it
                handle_error(e, {'function': func.__name__}, show_dialog)
                return None
            except Exception as e:
                # Convert to CashbookError if category is specified
                if category:
                    cashbook_error = CashbookError(
                        message=str(e),
                        category=category,
                        severity=severity,
                        recovery_suggestions=recovery_suggestions,
                        technical_details=traceback.format_exc()
                    )
                    handle_error(cashbook_error, {'function': func.__name__}, show_dialog)
                else:
                    handle_error(e, {'function': func.__name__}, show_dialog)
                return None

        return wrapper
    return decorator


def safe_execute(func: Callable, *args, default_return=None,
                context: Dict[str, Any] = None, **kwargs):
    """
    Safely execute a function with automatic error handling

    Args:
        func: Function to execute
        *args: Function arguments
        default_return: Value to return if function fails
        context: Additional context for error handling
        **kwargs: Function keyword arguments

    Returns:
        Function result or default_return if error occurs
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        handle_error(e, context or {'function': func.__name__})
        return default_return


class ErrorContext:
    """Context manager for error handling"""

    def __init__(self, operation_name: str, show_dialog: bool = True,
                 category: ErrorCategory = ErrorCategory.SYSTEM):
        self.operation_name = operation_name
        self.show_dialog = show_dialog
        self.category = category
        self.context = {'operation': operation_name}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            if not isinstance(exc_val, CashbookError):
                # Convert to CashbookError
                exc_val = CashbookError(
                    message=str(exc_val),
                    category=self.category,
                    technical_details=traceback.format_exc()
                )

            handle_error(exc_val, self.context, self.show_dialog)
            return True  # Suppress the exception
        return False
