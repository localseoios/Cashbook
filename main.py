import os
import sys
import logging
logger = logging.getLogger(__name__)

# === CRITICAL: Fix locale issue BEFORE any imports ===
import locale

# Monkey-patch locale.setlocale to catch and suppress errors during ttkbootstrap import
_original_setlocale = locale.setlocale

def _safe_setlocale(category, locale_str=None):
    """Wrapper around setlocale that falls back to 'C' if locale fails"""
    try:
        return _original_setlocale(category, locale_str)
    except locale.Error:
        # If setting locale fails, use 'C' locale
        try:
            return _original_setlocale(category, 'C')
        except Exception as e:
            # If even 'C' fails, return current locale without changing
            logger.debug(f"Suppressed: {e}")
            return _original_setlocale(category, None)

# Apply monkey-patch
locale.setlocale = _safe_setlocale

# Now try to set locale normally
try:
    _original_setlocale(locale.LC_ALL, 'en_US.UTF-8')
    _original_setlocale(locale.LC_TIME, 'en_US.UTF-8')
except Exception as e:
    logger.debug(f"Suppressed: {e}")
    try:
        _original_setlocale(locale.LC_ALL, 'C')
        _original_setlocale(locale.LC_TIME, 'C')
    except Exception as e:
        # Last resort - set environment variable
        logger.debug(f"Suppressed: {e}")
        os.environ['LC_ALL'] = 'C'
        os.environ['LC_TIME'] = 'C'

# Now safe to import tkinter and ttkbootstrap
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# Restore original setlocale after ttkbootstrap import
locale.setlocale = _original_setlocale

# Import our modules
from model.database import Database
from model.transaction import TransactionManager
from model.service_manager import initialize_services
from view.admin_frame import AdminFrame
from view.client_frame import ClientFrame
from view.company_frame import CompanyFrame
from view.login_frame import LoginFrame
from view.main_app import MainApplication
from view.reports_main_frame import ReportsMainFrame
from version_info import VersionInfo

# Import font management
from utils.font_manager import get_font_manager

# Import activity logging
from utils.activity_logger import log_user_login, log_user_logout, log_company_selection, log_system_startup
from utils.db_utils import get_db_connection

# Import database migration utility
try:
    from utils.database_migration import DatabaseMigration
except ImportError:
    DatabaseMigration = None

# Import application initialization
try:
    from utils.app_initialization import initialize_application
except ImportError:
    initialize_application = None


class CashbookApp:
    def __init__(self, root):
        self.root = root

        # Register tk root with background worker for thread-safe callbacks
        from utils.background_worker import get_background_worker
        get_background_worker().set_tk_root(root)

        # Initialize font manager early
        self.font_manager = get_font_manager()
        
        self.db = Database()
        self.current_user = None
        self.current_role = None
        self.current_user_id = None
        self.current_company = None
        self.transaction_manager = None

        # Set up error handling for tkinter callbacks
        self.root.report_callback_exception = self.show_error

        # Session timeout tracking
        self._session_timeout_id = None
        self._setup_session_timeout()

        # Create the main application container
        self.main_app = MainApplication(root, self)

        # Create screens
        self.login_frame = LoginFrame(self.main_app, self.authenticate_user)
        self.main_app.add_screen("login", self.login_frame)

        # Start with login screen
        self.show_login()

    def show_error(self, exc_type, exc_value, exc_traceback):
        """Handle uncaught exceptions in tkinter callbacks"""
        import traceback
        error_message = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))

        error_window = ttk.Toplevel(self.root)
        error_window.title("Error")
        error_window.geometry("500x300")

        def _close_err():
            self.root.focus_set()
            error_window.destroy()

        error_window.protocol("WM_DELETE_WINDOW", _close_err)
        error_window.bind("<Escape>", lambda e: _close_err())

        error_label = ttk.Label(error_window, text="An error occurred:", font=("Helvetica", 12, "bold"))
        error_label.pack(pady=(10, 5))

        error_text = ttk.Text(error_window, wrap="word", height=10, width=60)
        error_text.insert("1.0", error_message)
        error_text.config(state="disabled")
        error_text.pack(padx=10, pady=5, fill="both", expand=True)

        close_button = ttk.Button(error_window, text="Close", bootstyle=DANGER, command=_close_err)
        close_button.pack(pady=10)

        print(f"Error: {error_message}", file=sys.stderr)

    def check_first_time_user(self, company_frame):
        """Check if this is a first-time user and offer guided tour"""
        try:
            # Check if user has seen the tour before
            tour_file = "user_tour_completed.txt"

            if not os.path.exists(tour_file):
                # First time user - offer guided tour
                response = messagebox.askyesno(
                    "Welcome to Cashbook!",
                    "🎉 Welcome to Cashbook!\n\n"
                    "Would you like to take a quick guided tour to learn about the main features?\n\n"
                    "The tour takes about 2 minutes and will help you get started quickly.",
                    icon="question"
                )

                if response:
                    # Start guided tour
                    company_frame.start_guided_tour()

                # Mark tour as offered (whether accepted or not)
                import datetime
                with open(tour_file, 'w') as f:
                    f.write("Tour offered on: " + str(datetime.datetime.now()))

        except Exception as e:
            logger.error(f"Error checking first-time user: {e}")

    def _setup_session_timeout(self):
        """Set up inactivity-based session timeout using admin settings"""
        import time
        from model.application_settings import SettingsManager
        timeout_minutes = SettingsManager().get_session_timeout()
        self._timeout_ms = timeout_minutes * 60 * 1000
        self._last_activity = time.time()
        self._last_motion_reset = 0  # Throttle motion events

        # Bind user activity events to reset timer
        self.root.bind_all('<Key>', self._reset_activity_timer, add='+')
        self.root.bind_all('<Button>', self._reset_activity_timer, add='+')
        self.root.bind_all('<Motion>', self._reset_activity_timer_throttled, add='+')

    def _reset_activity_timer_throttled(self, event=None):
        """Throttled version for mouse motion — at most once per second"""
        import time
        now = time.time()
        if now - self._last_motion_reset < 1.0:
            return
        self._last_motion_reset = now
        self._reset_activity_timer(event)

    def _reset_activity_timer(self, event=None):
        """Reset the inactivity timer on user activity"""
        import time
        self._last_activity = time.time()

        # Cancel existing timeout check
        if self._session_timeout_id:
            self.root.after_cancel(self._session_timeout_id)
            self._session_timeout_id = None

        # Only schedule timeout check if user is logged in
        if self.current_user:
            self._session_timeout_id = self.root.after(self._timeout_ms, self._check_session_timeout)

    def _check_session_timeout(self):
        """Check if session has timed out due to inactivity"""
        import time
        if self.current_user and self._last_activity:
            elapsed_ms = (time.time() - self._last_activity) * 1000
            if elapsed_ms >= self._timeout_ms:
                messagebox.showwarning("Session Timeout",
                                       "Your session has expired due to inactivity.\nYou will be logged out.")
                self.logout()

    def show_login(self):
        # Show login screen
        self.main_app.show_screen("login")
        self.login_frame.focus_username()

    def authenticate_user(self, username, password):
        role, user_id = self.db.authenticate_user(username, password)

        if role:
            self.current_user = username
            self.current_role = role
            self.current_user_id = user_id

            # Set thread-local SecurityContext session for active user
            try:
                from security.security_context import SecurityContext
                SecurityContext.set_current_session(
                    user_id=user_id,
                    username=username,
                    role=role
                )
            except Exception as e:
                logger.error(f"Error setting SecurityContext session: {e}")

            # Initialize activity timer on login
            import time
            self._last_activity = time.time()

            # Log successful login
            log_user_login(username, self.db.users_db)

            if role.lower() == "admin":
                self.show_admin_dashboard()
            else:
                self.show_client_dashboard()

            return True

        return False

    def logout(self):
        # Log logout before clearing user info
        if self.current_user:
            log_user_logout(self.current_user, self.db.users_db)
        
        try:
            from security.security_context import SecurityContext
            SecurityContext.clear_session()
        except Exception:
            pass

        self.current_user = None
        self.current_role = None
        self.current_user_id = None
        self.current_company = None
        self.transaction_manager = None
        self.show_login()

    def show_admin_dashboard(self):
        # Create admin dashboard if it doesn't exist
        if "admin_dashboard" not in self.main_app.screens:
            admin_frame = AdminFrame(self.main_app, self.current_user, self.logout, self.db, self)
            self.main_app.add_screen("admin_dashboard", admin_frame)

        # Show admin dashboard
        self.main_app.show_screen("admin_dashboard")

        # Maximize window for dashboard
        try:
            root = self.root
            import sys
            if sys.platform == 'darwin':
                root.state('zoomed')
            elif sys.platform == 'win32':
                root.state('zoomed')
            else:
                root.attributes('-zoomed', True)
        except Exception:
            pass

    def show_client_dashboard(self):
        # Create client dashboard if it doesn't exist
        if "client_dashboard" not in self.main_app.screens:
            client_frame = ClientFrame(
                self.main_app,
                self.current_user,
                self.logout,
                self.create_company,
                self.open_company,
                user_id=self.current_user_id,
                users_db=self.db.users_db,
            )
            self.main_app.add_screen("client_dashboard", client_frame)
        else:
            # Refresh the company list
            self.main_app.screens["client_dashboard"].load_companies()

        # Show client dashboard
        self.main_app.show_screen("client_dashboard")

        # Maximize window for dashboard
        try:
            root = self.root
            import sys
            if sys.platform == 'darwin':
                root.state('zoomed')
            elif sys.platform == 'win32':
                root.state('zoomed')
            else:
                root.attributes('-zoomed', True)
        except Exception:
            pass

    def create_company(self):
        # Show a dialog to create a new company
        create_window = ttk.Toplevel(self.root)
        create_window.title("Create New Company")
        create_window.geometry("650x800")
        create_window.minsize(600, 750)
        create_window.transient(self.root)
        create_window.grab_set()
        create_window.resizable(False, False)

        def _close_create():
            self.root.focus_set()
            create_window.destroy()

        create_window.protocol("WM_DELETE_WINDOW", _close_create)
        create_window.bind("<Escape>", lambda e: _close_create())

        # Center the dialog
        create_window.update_idletasks()
        x = (create_window.winfo_screenwidth() // 2) - (create_window.winfo_width() // 2)
        y = (create_window.winfo_screenheight() // 2) - (create_window.winfo_height() // 2)
        create_window.geometry(f"+{x}+{y}")

        # Main frame with padding
        main_frame = ttk.Frame(create_window, padding=30)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(main_frame, text="Create New Company Database",
                                font=("Segoe UI", 16, "bold"))
        header_label.pack(pady=(0, 30))

        # Form frame
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill="x", pady=(0, 20))

        # Company Name (Required)
        ttk.Label(form_frame, text="Company Name:", font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=(0, 15))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=name_var, width=40, font=("Segoe UI", 11))
        name_entry.grid(row=0, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # IRD No (Optional) - moved to second position
        ttk.Label(form_frame, text="IRD No (Optional):", font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=(0, 15))
        trd_no_var = tk.StringVar()  # Keep variable name for compatibility
        trd_no_entry = ttk.Entry(form_frame, textvariable=trd_no_var, width=40, font=("Segoe UI", 11))
        trd_no_entry.grid(row=1, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # Phone (Optional)
        ttk.Label(form_frame, text="Phone (Optional):", font=("Segoe UI", 11)).grid(row=2, column=0, sticky="w", pady=(0, 15))
        phone_var = tk.StringVar()
        phone_entry = ttk.Entry(form_frame, textvariable=phone_var, width=40, font=("Segoe UI", 11))
        phone_entry.grid(row=2, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # Email (Optional)
        ttk.Label(form_frame, text="Email (Optional):", font=("Segoe UI", 11)).grid(row=3, column=0, sticky="w", pady=(0, 15))
        email_var = tk.StringVar()
        email_entry = ttk.Entry(form_frame, textvariable=email_var, width=40, font=("Segoe UI", 11))
        email_entry.grid(row=3, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # Description (Optional)
        ttk.Label(form_frame, text="Description (Optional):", font=("Segoe UI", 11)).grid(row=4, column=0, sticky="w", pady=(0, 15))
        description_var = tk.StringVar()
        description_entry = ttk.Entry(form_frame, textvariable=description_var, width=40, font=("Segoe UI", 11))
        description_entry.grid(row=4, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # Category (Optional) - Client can only select from existing categories
        ttk.Label(form_frame, text="Category (Optional):", font=("Segoe UI", 11)).grid(row=5, column=0, sticky="w", pady=(0, 15))
        category_var = tk.StringVar()
        category_combo = ttk.Combobox(form_frame, textvariable=category_var, state="readonly", width=37, font=("Segoe UI", 11))
        category_combo.grid(row=5, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # Load categories
        try:
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)
            categories = category_model.get_all_categories()
            category_choices = [""] + [f"{cat['name']}" for cat in categories]
            category_combo['values'] = category_choices
            category_var.set("")
        except Exception as e:
            logger.error(f"Error loading categories: {e}")
            category_combo['values'] = ["", "General", "Retail", "Manufacturing", "Services"]
            category_var.set("")

        # Default Currency — pre-select from admin settings
        from model.application_settings import SettingsManager
        _default_currency_code = SettingsManager().get_default_currency()

        ttk.Label(form_frame, text="Default Currency:", font=("Segoe UI", 11)).grid(row=6, column=0, sticky="w", pady=(0, 15))
        currency_var = tk.StringVar(value=f"{_default_currency_code}")
        currency_combo = ttk.Combobox(form_frame, textvariable=currency_var, state="readonly", width=37, font=("Segoe UI", 11))
        currency_combo.grid(row=6, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))

        # Load currencies
        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]
            currency_combo['values'] = currency_choices

            # Set default to admin-configured currency
            for choice in currency_choices:
                if choice.startswith(_default_currency_code):
                    currency_var.set(choice)
                    break
            else:
                # Fallback: try NZD, then USD
                for fallback in ('NZD', 'USD'):
                    for choice in currency_choices:
                        if choice.startswith(fallback):
                            currency_var.set(choice)
                            break
                    else:
                        continue
                    break
        except Exception as e:
            logger.error(f"Error loading currencies: {e}")
            currency_combo['values'] = ["NZD - New Zealand Dollar ($)", "USD - US Dollar ($)", "EUR - Euro (€)", "GBP - British Pound (£)", "LKR - Sri Lankan Rupee (Rs)"]
            currency_var.set("NZD - New Zealand Dollar ($)")

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Spacer to push buttons to bottom
        spacer_frame = ttk.Frame(main_frame)
        spacer_frame.pack(fill="both", expand=True, pady=(20, 0))

        # Button frame - fixed at bottom
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(side="bottom", fill="x", pady=(10, 20))

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        def save_company():
            company_name = name_var.get().strip()
            phone = phone_var.get().strip()
            email = email_var.get().strip()
            trd_no = trd_no_var.get().strip()
            description = description_var.get().strip()
            category_name = category_var.get().strip()
            currency_selection = currency_var.get()
            currency_code = currency_selection.split(' - ')[0] if currency_selection else 'NZD'

            if not company_name:
                messagebox.showerror(title="Error",
                                      message="Company name is required",
                                      parent=create_window)
                return

            # Show progress dialog
            progress_dialog = create_progress_dialog()

            # Use after() to run creation in background
            create_window.after(100, lambda: create_company_async(
                progress_dialog, company_name, phone, email,
                trd_no, description, category_name, currency_code
            ))

        def create_progress_dialog():
            """Create a progress dialog"""
            progress_dialog = tk.Toplevel(create_window)
            progress_dialog.title("Creating Company")
            progress_dialog.geometry("400x150")
            progress_dialog.resizable(False, False)
            progress_dialog.transient(create_window)
            progress_dialog.grab_set()
            progress_dialog.protocol("WM_DELETE_WINDOW", lambda: None)

            # Center the dialog
            progress_dialog.update_idletasks()
            x = (progress_dialog.winfo_screenwidth() // 2) - (progress_dialog.winfo_width() // 2)
            y = (progress_dialog.winfo_screenheight() // 2) - (progress_dialog.winfo_height() // 2)
            progress_dialog.geometry(f"+{x}+{y}")

            # Progress content
            main_frame = ttk.Frame(progress_dialog, padding=20)
            main_frame.pack(fill="both", expand=True)

            ttk.Label(main_frame, text="Creating company database...",
                     font=("Segoe UI", 12)).pack(pady=(0, 15))

            progress_bar = ttk.Progressbar(main_frame, mode='indeterminate')
            progress_bar.pack(fill="x", pady=(0, 15))
            progress_bar.start()

            status_label = ttk.Label(main_frame, text="Initializing...",
                                    font=("Segoe UI", 10), foreground="#666666")
            status_label.pack()

            progress_dialog.progress_bar = progress_bar
            progress_dialog.status_label = status_label

            return progress_dialog

        def create_company_async(progress_dialog, company_name, phone, email,
                                trd_no, description, category_name, currency_code):
            """Create company asynchronously with progress updates"""
            try:
                # Update progress
                progress_dialog.status_label.config(text="Checking for existing company...")
                progress_dialog.update()

                # Check if company already exists
                import re
                safe_name = re.sub(r'[^a-z0-9_]', '', company_name.lower().replace(' ', '_'))
                company_db_filename = f"{safe_name}.db"
                if os.path.exists(company_db_filename):
                    progress_dialog.destroy()
                    messagebox.showerror("Error", "Company database already exists")
                    return

                # Update progress
                progress_dialog.status_label.config(text="Creating database structure...")
                progress_dialog.update()

                # Create company database
                company_db_path = self.db.init_company_db(company_name)

                # Update progress
                progress_dialog.status_label.config(text="Adding company metadata...")
                progress_dialog.update()

                # Add company metadata
                with get_db_connection(company_db_path) as (conn, cursor):
                    # Update metadata with additional info
                    if phone:
                        cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                      ("company_phone", phone))
                    if email:
                        cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                      ("company_email", email))
                    if trd_no:
                        cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                      ("company_trd_no", trd_no))
                    if description:
                        cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                      ("company_description", description))

                    # Update progress
                    progress_dialog.status_label.config(text="Setting up currency...")
                    progress_dialog.update()

                    # Set company currency
                    try:
                        from model.currency_manager import CurrencyService
                        currency_service = CurrencyService()
                        currency_service.set_company_currency(company_db_path, currency_code)
                    except Exception as e:
                        logger.warning(f"Warning: Failed to set company currency: {e}")

                    conn.commit()

                # Update progress
                progress_dialog.status_label.config(text="Registering company...")
                progress_dialog.update()

                # Register company in admin database with category (for clients too)
                try:
                    from model.company_registry import CompanyRegistry
                    from model.company_category import CompanyCategory

                    company_registry = CompanyRegistry(self.db.users_db)

                    # Get category ID if category is selected
                    category_id = None
                    if category_name:
                        category_model = CompanyCategory(self.db.users_db)
                        categories = category_model.get_all_categories()
                        for cat in categories:
                            if cat['name'] == category_name:
                                category_id = cat['id']
                                break

                    company_id = company_registry.register_company(
                        name=company_name,
                        db_filename=company_db_filename,
                        address=None,  # Address field removed
                        phone=phone,
                        email=email,
                        trd_no=trd_no,
                        description=description,
                        category_id=category_id,
                        currency_code=currency_code
                    )

                    # Auto-assign company to creator as Owner
                    if company_id and self.current_user_id:
                        try:
                            from model.user import User
                            User.assign_company(
                                self.db.users_db,
                                self.current_user_id,
                                company_id,
                                permission="owner",
                            )
                        except Exception as assign_err:
                            logger.warning(f"Failed to auto-assign company: {assign_err}")
                except Exception as e:
                    logger.warning(f"Warning: Failed to register company in admin database: {e}")
                    # Continue even if registration fails

                # Close progress dialog
                progress_dialog.destroy()

                self.root.focus_set()
                create_window.destroy()
                messagebox.showinfo("Success", f"Company '{company_name}' created successfully!")

                # Open the new company
                self.open_company(company_name)

            except Exception as e:
                progress_dialog.destroy()
                messagebox.showerror(title="Error",
                                      message=f"Failed to create company: {str(e)}",
                                      parent=create_window)

        # Cancel button
        cancel_btn = ttk.Button(button_frame, text="Cancel",
                               command=_close_create, bootstyle="secondary",
                               width=15)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        # Create button
        create_btn = ttk.Button(button_frame, text="Create Company",
                               command=save_company, bootstyle="success",
                               width=15)
        create_btn.pack(side="right", pady=5)

        # Focus on name entry
        name_entry.focus_set()

        # Make Enter key trigger create
        create_window.bind('<Return>', lambda e: save_company())

    def open_company(self, company_name):
        # The registered file remains stable when the display name changes.
        try:
            db_name = self.db.get_company_db_path(company_name)
        except ValueError:
            messagebox.showerror(title="Error",
                                 message=f"Company database for '{company_name}' not found")
            return

        if not os.path.exists(db_name):
            messagebox.showerror(title="Error",
                                message=f"Company database for '{company_name}' not found")
            return

        # Check and migrate database if needed
        if DatabaseMigration:
            try:
                issues = DatabaseMigration.check_database_health(db_name)
                if issues:
                    logger.info(f"Database issues found for {company_name}: {issues}")
                    logger.info(f"Attempting to migrate {db_name}...")
                    if DatabaseMigration.migrate_company_database(db_name):
                        logger.info(f"Successfully migrated {db_name}")
                    else:
                        logger.error(f"Failed to migrate {db_name}")
                        messagebox.showerror(title="Database Error",
                                           message=f"Database migration failed for '{company_name}'. Please check the database.")
                        return
            except Exception as e:
                logger.error(f"Migration error for {db_name}: {e}")

        # Set current company and create transaction manager
        self.current_company = company_name
        self.transaction_manager = TransactionManager(db_name)

        # Initialize services for this company
        sm = initialize_services(db_name, self.main_app)

        # Register view-layer dialog factories so model never imports view
        from view.processing_dialog import ProcessingDialog
        from view.categorization_suggestion_dialog import CategorizationSuggestionDialog
        sm.register_dialog_factory("processing", ProcessingDialog)
        sm.register_dialog_factory("categorization_suggestion", CategorizationSuggestionDialog)

        # Log company selection activity
        if self.current_user:
            log_company_selection(self.current_user, company_name, self.db.users_db)

        # Create company frame
        company_key = f"company_{company_name}"
        if company_key in self.main_app.screens:
            # Remove existing company frame
            self.main_app.remove_screen(company_key)

        # Resolve the company's numeric ID and the user's permission level for it
        user_permission = None
        company_id = None
        if hasattr(self.db, 'users_db'):
            try:
                from model.company_registry import CompanyRegistry
                registry = CompanyRegistry(self.db.users_db)
                company_data = registry.get_company_by_name(company_name)
                if company_data:
                    company_id = company_data['id']
            except Exception as e:
                logger.debug(f"Could not resolve company_id for {company_name}: {e}")

        if self.current_role == "Admin":
            user_permission = "owner"  # Admin always has full access
        elif self.current_user_id and company_id is not None:
            try:
                from model.user import UserModel
                user_permission = UserModel.get_permission_level(
                    self.db.users_db, self.current_user_id, company_id
                )
            except Exception as e:
                logger.debug(f"Could not resolve permission for {company_name}: {e}")
            if not user_permission:
                user_permission = "viewer"  # Default to most restrictive

        # Set the active company on the security session so RBAC checks
        # (RBACManager.get_effective_permissions/has_permission) actually
        # evaluate this user's per-company assignment instead of only their
        # global role.
        from security.security_context import SecurityContext
        SecurityContext.set_active_company(company_id)

        # Create new company frame
        company_frame = CompanyFrame(self.main_app, company_name, self.transaction_manager,
                                     self.close_company, permission=user_permission, company_id=company_id)
        self.main_app.add_screen(company_key, company_frame)

        # Show company frame
        self.main_app.show_screen(company_key)

        # Check if this is a first-time user and offer guided tour
        self.check_first_time_user(company_frame)

    def close_company(self):
        self.current_company = None
        self.transaction_manager = None

        from security.security_context import SecurityContext
        SecurityContext.set_active_company(None)

        if self.current_role == "Admin":
            self.show_admin_dashboard()
        else:
            self.show_client_dashboard()

    def show_reports(self, company_name=None):
        """Show reports for the current or specified company"""
        if not company_name and not self.current_company:
            messagebox.showerror("Error", "No company is currently open")
            return

        company_name = company_name or self.current_company
        db_path = self.db.get_company_db_path(company_name)

        # Create reports key
        reports_key = f"reports_{company_name}"

        # Create new reports frame if it doesn't exist
        if reports_key not in self.main_app.screens:
            reports_frame = ReportsMainFrame(
                self.main_app,
                db_path,
                return_callback=lambda: self.main_app.show_screen(f"company_{company_name}")
            )
            self.main_app.add_screen(reports_key, reports_frame)

        # Show reports frame
        self.main_app.show_screen(reports_key)

def create_splash_screen(parent):
    """Create and show splash screen during application startup"""
    splash = tk.Toplevel(parent)
    splash.withdraw()  # Hide initially

    # Remove window decorations
    splash.overrideredirect(True)

    # Set size and center on screen
    width = 500
    height = 300
    screen_width = splash.winfo_screenwidth()
    screen_height = splash.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    splash.geometry(f"{width}x{height}+{x}+{y}")

    # Create main frame with background
    main_frame = tk.Frame(splash, bg="#0d6efd", highlightthickness=2, highlightbackground="#0a58ca")
    main_frame.pack(fill="both", expand=True)

    # App name
    app_label = tk.Label(
        main_frame,
        text="Cashbook",
        font=("Segoe UI", 32, "bold"),
        bg="#0d6efd",
        fg="white"
    )
    app_label.pack(pady=(60, 10))

    # Version
    version_label = tk.Label(
        main_frame,
        text=f"Version {VersionInfo.get_version_string()}",
        font=("Segoe UI", 12),
        bg="#0d6efd",
        fg="white"
    )
    version_label.pack(pady=(0, 40))

    # Loading message
    loading_label = tk.Label(
        main_frame,
        text="Loading application...",
        font=("Segoe UI", 11),
        bg="#0d6efd",
        fg="white"
    )
    loading_label.pack(pady=(0, 20))

    # Progress bar
    progress = ttk.Progressbar(main_frame, mode='indeterminate', length=300)
    progress.pack(pady=(0, 30))
    progress.start(10)

    # Copyright
    copyright_label = tk.Label(
        main_frame,
        text="© 2026 Cashbook Application",
        font=("Segoe UI", 9),
        bg="#0d6efd",
        fg="white"
    )
    copyright_label.pack(side="bottom", pady=10)

    # Show splash screen
    splash.deiconify()
    splash.update()

    return splash


if __name__ == "__main__":
    # When running as frozen EXE with console=False, redirect stderr to a log file
    # so startup crashes leave a diagnostic trail instead of vanishing silently
    if getattr(sys, 'frozen', False):
        try:
            _app_dir = os.path.dirname(sys.executable)
            _log_path = os.path.join(_app_dir, 'cashbook_error.log')
            sys.stderr = open(_log_path, 'a', encoding='utf-8')
            # Also set CWD to the EXE directory so relative paths resolve correctly
            os.chdir(_app_dir)
        except Exception as e:
            logger.debug(f"Suppressed: {e}")

    # Load admin settings
    from model.application_settings import SettingsManager
    _settings = SettingsManager()

    # Create the main ttkbootstrap window with admin theme setting
    root = ttk.Window(themename=_settings.get_theme() or "litera")
    root.title(VersionInfo.get_window_title())

    # Apply admin window size settings
    _win_w, _win_h = _settings.get_window_size()
    root.geometry(f"{_win_w}x{_win_h}")
    root.minsize(800, 600)  # Set minimum window size

    # Restore saved window geometry (position + size) from last session
    _saved_geometry = _settings.get_window_geometry()
    if _saved_geometry:
        try:
            root.geometry(_saved_geometry)
        except Exception:
            pass  # Fall back to default size if saved geometry is invalid

    # Maximize window on startup if configured
    if _settings.should_maximize_on_startup():
        if sys.platform == "win32":
            root.state("zoomed")
        else:
            try:
                root.attributes("-zoomed", True)
            except tk.TclError:
                root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")

    # Keep root hidden while initializing
    root.withdraw()

    # Show splash screen on the actual root
    splash = create_splash_screen(root)
    splash.update()

    # Initialize application (databases, templates, etc.)
    if initialize_application:
        try:
            splash.update()
            initialize_application()
        except Exception as e:
            print(f"Warning: Application initialization failed: {e}")

    # Set application icon (shows in taskbar and title bar)
    try:
        from PIL import Image, ImageTk
        from utils.app_initialization import get_resource_path

        # Use PNG for cross-platform compatibility (works on Mac, Linux, Windows)
        png_path = get_resource_path(os.path.join('resources', 'logo.png'))
        if os.path.exists(png_path):
            icon_image = Image.open(png_path)
            # Create multiple sizes for better display
            icon_photo = ImageTk.PhotoImage(icon_image)
            root.iconphoto(True, icon_photo)
            # Keep reference to prevent garbage collection
            root._icon_photo = icon_photo

        # Additionally set .ico for Windows taskbar (if on Windows)
        if sys.platform == 'win32':
            ico_path = get_resource_path(os.path.join('resources', 'logo.ico'))
            if os.path.exists(ico_path):
                root.iconbitmap(ico_path)
    except Exception as e:
        logger.debug(f"Could not load image for app icon: {e}")

    app = CashbookApp(root)

    # Apply admin font settings globally to ALL named fonts
    try:
        import tkinter.font as tkfont
        _font_family = _settings.get_font_family()
        _font_size = int(_settings.get_font_size())
        # Configure all standard Tk named fonts so every widget picks up the change
        for font_name in ("TkDefaultFont", "TkTextFont", "TkMenuFont",
                          "TkFixedFont", "TkHeadingFont", "TkCaptionFont",
                          "TkSmallCaptionFont", "TkIconFont", "TkTooltipFont"):
            try:
                f = tkfont.nametofont(font_name)
                f.configure(family=_font_family, size=_font_size)
            except Exception as e:
                logger.debug(f"Suppressed: {e}")
        # Also force ttkbootstrap style to use the configured font
        style = root.style
        style.configure(".", font=(_font_family, _font_size))
        style.configure("TLabel", font=(_font_family, _font_size))
        style.configure("TButton", font=(_font_family, _font_size))
        style.configure("TEntry", font=(_font_family, _font_size))
        style.configure("TCombobox", font=(_font_family, _font_size))
        style.configure("Treeview", font=(_font_family, _font_size))
        style.configure("Treeview.Heading", font=(_font_family, _font_size, "bold"))
    except Exception as e:
        print(f"Warning: Could not apply font settings: {e}")

    # Log system startup
    log_system_startup(app.db.users_db)

    # Save window geometry on exit so position is restored next launch
    def _on_closing():
        if not messagebox.askokcancel("Quit", "Are you sure you want to exit?"):
            return
        try:
            _settings.save_window_geometry(root.geometry())
        except Exception:
            pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", _on_closing)

    # Close splash screen and show main window
    splash.destroy()
    root.deiconify()

    root.mainloop()

# -*- coding: utf-8 -*-
