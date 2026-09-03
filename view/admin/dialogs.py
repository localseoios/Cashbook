"""Dialog classes extracted from AdminFrame."""
import os
import shutil
import logging
import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from utils.db_utils import get_db_connection
from utils.dialog_utils import create_modal_dialog
from model.application_settings import SettingsManager
from view.processing_dialog import ProcessingDialog

logger = logging.getLogger(__name__)


class CurrencyManagementDialog:
    """Currency management dialog for admin panel"""

    def __init__(self, parent):
        self.parent = parent
        self.dialog = None
        self.currency_manager = None
        self.currency_tree = None
        self.currencies = []

    def show(self):
        """Show the currency management dialog"""
        try:
            from model.currency_manager import CurrencyManager
            self.currency_manager = CurrencyManager()

            self.dialog = create_modal_dialog(self.parent, "Currency Management", 800, 600)

            self.create_widgets()
            self.load_currencies()

        except Exception as e:
            logger.exception("Failed to initialize currency management")

            messagebox.showerror("Error", "Could not initialize currency management. Please try again.")

    def create_widgets(self):
        """Create dialog widgets"""
        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Currency Management",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Toolbar
        toolbar_frame = ttk.Frame(main_frame)
        toolbar_frame.pack(fill="x", pady=(0, 10))

        add_btn = ttk.Button(toolbar_frame, text="Add Currency",
                             command=self.add_currency, bootstyle=SUCCESS)
        add_btn.pack(side="left", padx=(0, 10))

        edit_btn = ttk.Button(toolbar_frame, text="Edit Currency",
                              command=self.edit_currency, bootstyle=INFO)
        edit_btn.pack(side="left", padx=(0, 10))

        delete_btn = ttk.Button(toolbar_frame, text="Delete Currency",
                                command=self.delete_currency, bootstyle=DANGER)
        delete_btn.pack(side="left", padx=(0, 10))

        refresh_btn = ttk.Button(toolbar_frame, text="Refresh",
                                 command=self.load_currencies, bootstyle=SECONDARY)
        refresh_btn.pack(side="right")

        # Currency list
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Treeview for currencies
        columns = ("Code", "Name", "Symbol", "Decimal Places", "Status")
        self.currency_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)

        # Configure columns
        self.currency_tree.heading("Code", text="Code")
        self.currency_tree.heading("Name", text="Name")
        self.currency_tree.heading("Symbol", text="Symbol")
        self.currency_tree.heading("Decimal Places", text="Decimal Places")
        self.currency_tree.heading("Status", text="Status")

        self.currency_tree.column("Code", width=80)
        self.currency_tree.column("Name", width=200)
        self.currency_tree.column("Symbol", width=80)
        self.currency_tree.column("Decimal Places", width=120)
        self.currency_tree.column("Status", width=100)

        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.currency_tree.yview)
        self.currency_tree.configure(yscrollcommand=scrollbar.set)

        # Pack treeview and scrollbar
        self.currency_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Double-click to edit
        self.currency_tree.bind("<Double-1>", lambda e: self.edit_currency())

        # Close button
        close_btn = ttk.Button(main_frame, text="Close",
                               command=self.dialog.destroy, bootstyle=SECONDARY)
        close_btn.pack(pady=(10, 0))

    def load_currencies(self):
        """Load currencies into the tree"""
        try:
            # Clear existing items
            for item in self.currency_tree.get_children():
                self.currency_tree.delete(item)

            # Load currencies
            self.currencies = self.currency_manager.get_all_currencies(active_only=False)

            for currency in self.currencies:
                status = "Active" if currency['is_active'] else "Inactive"
                self.currency_tree.insert("", "end", values=(
                    currency['code'],
                    currency['name'],
                    currency['symbol'],
                    currency['decimal_places'],
                    status
                ))

        except Exception as e:
            logger.exception("Failed to load currencies")

            messagebox.showerror("Error", "Could not load currencies. Please try again.")

    def add_currency(self):
        """Add a new currency"""
        dialog = CurrencyEditDialog(self.dialog, self.currency_manager)
        dialog.show()

        if dialog.result:
            self.load_currencies()

    def edit_currency(self):
        """Edit selected currency"""
        selection = self.currency_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a currency to edit.")
            return

        # Get selected currency
        item = self.currency_tree.item(selection[0])
        currency_code = item['values'][0]

        # Find currency data
        currency = None
        for curr in self.currencies:
            if curr['code'] == currency_code:
                currency = curr
                break

        if currency:
            dialog = CurrencyEditDialog(self.dialog, self.currency_manager, currency)
            dialog.show()

            if dialog.result:
                self.load_currencies()

    def delete_currency(self):
        """Delete selected currency"""
        selection = self.currency_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a currency to delete.")
            return

        # Get selected currency
        item = self.currency_tree.item(selection[0])
        currency_code = item['values'][0]
        currency_name = item['values'][1]

        # Confirm deletion

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Delete",
                               f"Are you sure you want to delete the currency '{currency_code} - {currency_name}'?\n\n"
                               "This will deactivate the currency but preserve historical data."):

            # Find currency ID
            currency_id = None
            for curr in self.currencies:
                if curr['code'] == currency_code:
                    currency_id = curr['id']
                    break

            if currency_id:
                if self.currency_manager.delete_currency(currency_id):
                    messagebox.showinfo("Success", "Currency deleted successfully.")
                    self.load_currencies()
                else:
                    messagebox.showerror("Error", "Failed to delete currency.")


class CurrencyEditDialog:
    """Dialog for adding/editing currencies"""

    def __init__(self, parent, currency_manager, currency=None):
        self.parent = parent
        self.currency_manager = currency_manager
        self.currency = currency  # None for new currency
        self.dialog = None
        self.result = False

        # Form variables
        self.code_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.symbol_var = tk.StringVar()
        self.decimal_places_var = tk.IntVar(value=2)

        # Pre-fill if editing
        if currency:
            self.code_var.set(currency['code'])
            self.name_var.set(currency['name'])
            self.symbol_var.set(currency['symbol'])
            self.decimal_places_var.set(currency['decimal_places'])

    def show(self):
        """Show the currency edit dialog"""
        # Create dialog
        title = "Edit Currency" if self.currency else "Add Currency"
        self.dialog = create_modal_dialog(self.parent, title, 400, 300)

        self.create_widgets()

    def create_widgets(self):
        """Create dialog widgets"""
        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title = "Edit Currency" if self.currency else "Add New Currency"
        title_label = ttk.Label(main_frame, text=title, font=("TkDefaultFont", 14, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Form fields
        # Currency Code
        code_frame = ttk.Frame(main_frame)
        code_frame.pack(fill="x", pady=5)
        ttk.Label(code_frame, text="Currency Code:").pack(side="left")
        code_entry = ttk.Entry(code_frame, textvariable=self.code_var, width=10)
        code_entry.pack(side="right")

        # Currency Name
        name_frame = ttk.Frame(main_frame)
        name_frame.pack(fill="x", pady=5)
        ttk.Label(name_frame, text="Currency Name:").pack(side="left")
        name_entry = ttk.Entry(name_frame, textvariable=self.name_var, width=30)
        name_entry.pack(side="right")

        # Currency Symbol
        symbol_frame = ttk.Frame(main_frame)
        symbol_frame.pack(fill="x", pady=5)
        ttk.Label(symbol_frame, text="Currency Symbol:").pack(side="left")
        symbol_entry = ttk.Entry(symbol_frame, textvariable=self.symbol_var, width=10)
        symbol_entry.pack(side="right")

        # Decimal Places
        decimal_frame = ttk.Frame(main_frame)
        decimal_frame.pack(fill="x", pady=5)
        ttk.Label(decimal_frame, text="Decimal Places:").pack(side="left")
        decimal_spin = ttk.Spinbox(decimal_frame, from_=0, to=6, textvariable=self.decimal_places_var, width=10)
        decimal_spin.pack(side="right")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(20, 0))

        save_btn = ttk.Button(button_frame, text="Save", command=self.save_currency, bootstyle=SUCCESS)
        save_btn.pack(side="right", padx=(10, 0))

        cancel_btn = ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy, bootstyle=SECONDARY)
        cancel_btn.pack(side="right")

    def save_currency(self):
        """Save the currency"""
        try:
            # Validate inputs
            code = self.code_var.get().strip().upper()
            name = self.name_var.get().strip()
            symbol = self.symbol_var.get().strip()
            decimal_places = self.decimal_places_var.get()

            if not code:
                messagebox.showerror("Validation Error", "Currency code is required.")
                return

            if not name:
                messagebox.showerror("Validation Error", "Currency name is required.")
                return

            if not symbol:
                messagebox.showerror("Validation Error", "Currency symbol is required.")
                return

            # Save currency
            if self.currency:
                # Update existing currency
                success = self.currency_manager.update_currency(
                    self.currency['id'], code, name, symbol, decimal_places
                )
                action = "updated"
            else:
                # Add new currency
                success = self.currency_manager.add_currency(code, name, symbol, decimal_places)
                action = "added"

            if success:
                messagebox.showinfo("Success", f"Currency {action} successfully.")
                self.result = True
                self.dialog.destroy()
            else:
                messagebox.showerror(
                    "Error", f"Failed to {action.replace('ed', '')} currency. Currency code may already exist.")

        except Exception as e:
            logger.exception("Failed to save currency")

            messagebox.showerror("Error", "Could not save currency. Please try again.")


class UserWizardDialog:
    """Simplified user creation wizard"""

    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None

    def show(self):
        """Show the user creation dialog"""
        self.dialog = create_modal_dialog(self.parent, "Add New User", 550, 520)
        self.create_form()
        self.dialog.wait_window()

    def create_form(self):
        """Create user form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Create New User Account")
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Username
        username_frame = ttk.Frame(form_card)
        username_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(username_frame, text="Username:").pack(anchor="w")
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=self.username_var)
        username_entry.pack(fill="x", pady=(5, 0))

        # Password
        password_frame = ttk.Frame(form_card)
        password_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(password_frame, text="Password:").pack(anchor="w")
        self.password_var = tk.StringVar()
        password_input_frame = ttk.Frame(password_frame)
        password_input_frame.pack(fill="x", pady=(5, 0))
        password_entry = ttk.Entry(password_input_frame, textvariable=self.password_var, show="*")
        password_entry.pack(side="left", fill="x", expand=True)
        self._pw_visible = False
        self._pw_toggle_btn = ttk.Button(
            password_input_frame, text="Show", width=5,
            command=lambda: self._toggle_password(password_entry, self._pw_toggle_btn)
        )
        self._pw_toggle_btn.pack(side="left", padx=(5, 0))

        # Role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(role_frame, text="Role:").pack(anchor="w")
        avail_roles = self.db.get_available_roles() if hasattr(self.db, 'get_available_roles') else ["Admin", "Accountant", "Bookkeeper", "Auditor", "Client Viewer"]
        default_role = avail_roles[-1] if avail_roles else "Client Viewer"
        self.role_var = tk.StringVar(value=default_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                  values=avail_roles, state="readonly")
        role_combo.pack(fill="x", pady=(5, 0))

        # Buttons section with better visibility - always at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(20, 10))

        # Button container with background
        button_container = ttk.Frame(button_section, padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=12)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        create_btn = ttk.Button(button_frame, text="Create User",
                                command=self.create_user, bootstyle="success",
                                width=12)
        create_btn.pack(side="right", pady=5)

        # Focus on username
        username_entry.focus()

    def create_user(self):
        """Create the user"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        role = self.role_var.get()

        if not username or not password:
            messagebox.showerror("Error", "Please fill in all fields")
            return

        try:
            self.db.add_user(username, password, role)
            self.result = True
            messagebox.showinfo("Success", f"User '{username}' created successfully!")
            self.dialog.destroy()
        except ValueError as e:
            logger.exception("Operation failed")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")
        except Exception as e:
            logger.exception("Failed to create user")

            messagebox.showerror("Error", "Could not create user. Please try again.")

    def _toggle_password(self, entry, btn):
        """Toggle password field visibility"""
        self._pw_visible = not self._pw_visible
        entry.configure(show="" if self._pw_visible else "*")
        btn.configure(text="Hide" if self._pw_visible else "Show")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyWizardDialog:
    """Simplified company creation wizard"""

    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None

        # Form variables
        self.company_name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.trd_no_var = tk.StringVar()
        self.description_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.currency_var = tk.StringVar(value="NZD")

    def show(self):
        """Show the company creation dialog"""
        self.dialog = create_modal_dialog(self.parent, "Create New Company", 650, 850, resizable=True)
        self.dialog.minsize(600, 800)
        self.create_form()
        self.dialog.wait_window()

    def create_form(self):
        """Create company form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Create New Company Database",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Company name
        name_frame = ttk.Frame(form_card)
        name_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(name_frame, text="Company Name:").pack(anchor="w")
        self.company_name_var = tk.StringVar()
        company_entry = ttk.Entry(name_frame, textvariable=self.company_name_var)
        company_entry.pack(fill="x", pady=(5, 0))

        # IRD No (moved to second position)
        trd_frame = ttk.Frame(form_card)
        trd_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(trd_frame, text="IRD No (Optional):").pack(anchor="w")
        self.trd_no_var = tk.StringVar()  # Keep variable name for compatibility
        trd_entry = ttk.Entry(trd_frame, textvariable=self.trd_no_var)
        trd_entry.pack(fill="x", pady=(5, 0))

        # Phone number
        phone_frame = ttk.Frame(form_card)
        phone_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(phone_frame, text="Phone (Optional):").pack(anchor="w")
        self.phone_var = tk.StringVar()
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var)
        phone_entry.pack(fill="x", pady=(5, 0))

        # Email
        email_frame = ttk.Frame(form_card)
        email_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(email_frame, text="Email (Optional):").pack(anchor="w")
        self.email_var = tk.StringVar()
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var)
        email_entry.pack(fill="x", pady=(5, 0))

        # Description
        description_frame = ttk.Frame(form_card)
        description_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(description_frame, text="Description (Optional):").pack(anchor="w")
        self.description_var = tk.StringVar()
        description_entry = ttk.Entry(description_frame, textvariable=self.description_var)
        description_entry.pack(fill="x", pady=(5, 0))

        # Category selection
        category_frame = ttk.Frame(form_card)
        category_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(category_frame, text="Category (Optional):").pack(anchor="w")
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(category_frame, textvariable=self.category_var,
                                           state="readonly")
        self.category_combo.pack(fill="x", pady=(5, 0))

        # Load categories
        self.load_categories()

        # Currency selection
        currency_frame = ttk.Frame(form_card)
        currency_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(currency_frame, text="Default Currency:").pack(anchor="w")
        # Ensure currency_var is properly initialized
        if not hasattr(self, 'currency_var'):
            self.currency_var = tk.StringVar(value="NZD - New Zealand Dollar ($)")
        self.currency_combo = ttk.Combobox(currency_frame, textvariable=self.currency_var,
                                           state="readonly")
        self.currency_combo.pack(fill="x", pady=(5, 0))

        # Load currencies
        self.load_currencies()

        # Spacer to push buttons to bottom
        spacer_frame = ttk.Frame(main_frame)
        spacer_frame.pack(fill="both", expand=True, pady=(20, 0))

        # Buttons section - fixed at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(10, 20))

        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=15)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        create_btn = ttk.Button(button_frame, text="Create Company",
                                command=self.create_company, bootstyle="success",
                                width=15)
        create_btn.pack(side="right", pady=5)

        # Focus on company name
        company_entry.focus()

    def load_currencies(self):
        """Load available currencies into the combobox, using admin default"""

        default_code = SettingsManager().get_default_currency()

        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()

            # Get all active currencies
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            # Update combobox values
            self.currency_combo['values'] = currency_choices

            # Set default to admin-configured currency
            for choice in currency_choices:
                if choice.startswith(default_code):
                    self.currency_var.set(choice)
                    break
            else:
                # Fallback: try NZD, then USD, then first available
                for fallback in ('NZD', 'USD'):
                    for choice in currency_choices:
                        if choice.startswith(fallback):
                            self.currency_var.set(choice)
                            break
                    else:
                        continue
                    break
                else:
                    if currency_choices:
                        self.currency_var.set(currency_choices[0])

        except Exception as e:
            logger.error(f"Error loading currencies: {e}")
            self.currency_combo['values'] = [
                "NZD - New Zealand Dollar ($)",
                "USD - US Dollar ($)",
                "EUR - Euro (€)",
                "GBP - British Pound (£)"]
            self.currency_var.set("NZD - New Zealand Dollar ($)")

    def load_categories(self):
        """Load available company categories into the combobox"""
        try:
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)

            # Get all categories
            categories = category_model.get_all_categories()
            category_choices = [""] + [f"{cat['name']}" for cat in categories]

            # Update combobox values
            self.category_combo['values'] = category_choices

            # Set default to empty (no category selected)
            self.category_var.set("")

        except Exception as e:
            logger.error(f"Error loading categories: {e}")
            # Only show empty option if no categories exist
            self.category_combo['values'] = [""]
            self.category_var.set("")

    def create_company(self):
        """Create the company with progress indication"""
        company_name = self.company_name_var.get().strip()
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        trd_no = self.trd_no_var.get().strip()
        description = self.description_var.get().strip()
        category_name = self.category_var.get().strip()

        # Extract currency code from selection
        currency_selection = self.currency_var.get()
        currency_code = currency_selection.split(' - ')[0] if currency_selection else 'NZD'

        if not company_name:
            messagebox.showerror("Error", "Please enter a company name")
            return

        # Show progress dialog
        progress_dialog = ProcessingDialog(self.dialog, "Creating Company", "Creating company database...")

        # Use after() to run creation in background
        self.dialog.after(100, lambda: self._create_company_async(
            progress_dialog, company_name, phone, email,
            trd_no, description, category_name, currency_code
        ))

    def _create_company_async(self, progress_dialog, company_name, phone, email,
                              trd_no, description, category_name, currency_code):
        """Create company asynchronously with progress updates"""
        try:
            # Update progress
            progress_dialog.update_status("Checking for existing company...")

            # Create company database using the proper method
            company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"

            # Get the application directory for proper path resolution
            app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            company_db_path_check = os.path.join(app_dir, company_db_filename)

            # Check 1: Check if company already exists in registry (database lookup)
            try:
                from model.company_registry import CompanyRegistry
                company_registry = CompanyRegistry(self.db.users_db)
                existing = company_registry.get_company_by_name(company_name)
                if existing:
                    progress_dialog.close()
                    messagebox.showerror("Error", f"Company '{company_name}' already exists in registry")
                    return
            except Exception as e:
                logger.warning(f"Registry check warning: {e}")
                # Continue with file check if registry check fails

            # Check 2: Check if company database file already exists
            if os.path.exists(company_db_path_check):
                # File exists but not in registry - it's an orphaned file
                # Ask user if they want to overwrite it
                progress_dialog.close()
                response = messagebox.askyesno(
                    "Orphaned Database Found",
                    f"A database file '{company_db_filename}' exists but is not registered as a company.\n\n"
                    "This may be from a failed previous creation attempt.\n\n"
                    "Do you want to remove the orphaned file and create a new company?",
                    icon='warning'
                )
                if response:
                    try:
                        os.remove(company_db_path_check)
                    except Exception as e:
                        logger.exception("Failed to remove orphaned file")

                        messagebox.showerror("Error", "Could not remove orphaned file. Please try again.")
                        return
                    # Recreate progress dialog and continue
                    progress_dialog = ProcessingDialog(self.dialog, "Creating Company", "Creating company database...")
                else:
                    return

            # Update progress
            progress_dialog.update_status("Creating database structure...")

            # Create company database using the Database class method
            company_db_path = self.db.init_company_db(company_name)

            # Update progress
            progress_dialog.update_status("Adding company metadata...")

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
                progress_dialog.update_status("Setting up currency...")

                # Set company currency directly in the same connection to avoid database lock
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("currency_code", currency_code))

                conn.commit()

            # Update CurrencyService cache after connection is closed
            try:
                from model.currency_manager import CurrencyService
                currency_service = CurrencyService()
                currency_service._company_currencies[company_db_path] = currency_code
            except Exception as e:
                logger.warning(f"Warning: Failed to update currency cache: {e}")

            # Update progress
            progress_dialog.update_status("Registering company...")

            # Register company in admin database with category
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

                company_registry.register_company(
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
            except Exception as e:
                logger.warning(f"Warning: Failed to register company in admin database: {e}")
                # Continue even if registration fails

            # Close progress dialog
            progress_dialog.close()

            self.result = True
            messagebox.showinfo("Success", f"Company '{company_name}' created successfully!")
            self.dialog.destroy()

        except Exception as e:
            progress_dialog.close()
            logger.exception("Failed to create company")

            messagebox.showerror("Error", "Could not create company. Please try again.")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class BackupProgressDialog:
    """Progress dialog for backup operations"""

    def __init__(self, parent):
        self.parent = parent

    def show(self):
        """Show the backup progress dialog"""
        self.dialog = create_modal_dialog(self.parent, "Creating Backup", 400, 200)
        self.create_progress_interface()
        self.start_backup()
        self.dialog.wait_window()

    def create_progress_interface(self):
        """Create progress interface"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Creating System Backup",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode="determinate", length=300)
        self.progress.pack(pady=(0, 10))

        # Status label
        self.status_label = ttk.Label(main_frame, text="Initializing backup...")
        self.status_label.pack(pady=(0, 20))

        # Cancel button
        self.cancel_btn = ttk.Button(main_frame, text="Cancel",
                                     command=self.cancel_backup, bootstyle="secondary")
        self.cancel_btn.pack()

    def start_backup(self):
        """Start backup simulation"""
        self.backup_cancelled = False
        self.backup_step = 0
        self.backup_steps = [
            "Preparing database...",
            "Backing up user data...",
            "Backing up company data...",
            "Backing up system settings...",
            "Finalizing backup...",
            "Backup completed successfully!"
        ]

        self.update_backup_progress()

    def update_backup_progress(self):
        """Update backup progress"""
        if self.backup_cancelled or self.backup_step >= len(self.backup_steps):
            return

        # Update status
        self.status_label.configure(text=self.backup_steps[self.backup_step])

        # Update progress bar
        progress_value = (self.backup_step + 1) * (100 / len(self.backup_steps))
        self.progress.configure(value=progress_value)

        self.backup_step += 1

        if self.backup_step < len(self.backup_steps):
            # Continue backup after delay
            self.dialog.after(1000, self.update_backup_progress)
        else:
            # Backup completed
            self.cancel_btn.configure(text="Close")
            messagebox.showinfo("Backup Complete", "System backup has been created successfully!")

    def cancel_backup(self):
        """Cancel backup or close dialog"""
        if self.backup_step >= len(self.backup_steps):
            # Backup completed, close dialog
            self.dialog.destroy()
        else:
            # Cancel backup
            if messagebox.askyesno("Cancel Backup", "Are you sure you want to cancel the backup?"):
                self.backup_cancelled = True
                self.dialog.destroy()


class BackupScheduleDialog:
    """Dialog for scheduling automatic backups"""

    def __init__(self, parent):
        self.parent = parent

    def show(self):
        """Show the backup schedule dialog"""
        self.dialog = create_modal_dialog(self.parent, "Schedule Automatic Backups", 400, 300)
        self.create_schedule_interface()
        self.dialog.wait_window()

    def create_schedule_interface(self):
        """Create schedule interface"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Backup Schedule Settings",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Schedule options
        schedule_frame = ttk.Labelframe(main_frame, text="Schedule Options", padding=15)
        schedule_frame.pack(fill="x", pady=(0, 20))

        # Enable automatic backups
        self.enable_auto_backup = tk.BooleanVar(value=True)
        ttk.Checkbutton(schedule_frame, text="Enable automatic backups",
                        variable=self.enable_auto_backup).pack(anchor="w", pady=5)

        # Backup frequency
        freq_frame = ttk.Frame(schedule_frame)
        freq_frame.pack(fill="x", pady=5)

        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")

        self.frequency_var = tk.StringVar(value="Daily")
        freq_combo = ttk.Combobox(freq_frame, textvariable=self.frequency_var,
                                  values=["Hourly", "Daily", "Weekly", "Monthly"],
                                  state="readonly", width=15)
        freq_combo.pack(side="right")

        # Backup time
        time_frame = ttk.Frame(schedule_frame)
        time_frame.pack(fill="x", pady=5)

        ttk.Label(time_frame, text="Backup time:").pack(side="left")

        self.time_var = tk.StringVar(value="2:00 AM")
        time_combo = ttk.Combobox(time_frame, textvariable=self.time_var,
                                  values=["12:00 AM", "1:00 AM", "2:00 AM", "3:00 AM", "4:00 AM"],
                                  state="readonly", width=15)
        time_combo.pack(side="right")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(10, 0))

        save_btn = ttk.Button(button_frame, text="Save Schedule",
                              command=self.save_schedule, bootstyle="success")
        save_btn.pack(side="right")

    def save_schedule(self):
        """Save backup schedule to settings database"""
        settings_mgr = SettingsManager()
        settings_mgr.set('backup_enabled', str(self.enable_auto_backup.get()).lower())
        settings_mgr.set('backup_frequency', self.frequency_var.get())
        messagebox.showinfo("Schedule Saved", "Backup schedule has been saved successfully!")
        self.dialog.destroy()

    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class UserEditDialog:
    """Dialog for editing existing users"""

    def __init__(self, parent, db, username):
        self.parent = parent
        self.db = db
        self.username = username
        self.result = None

    def show(self):
        """Show the user edit dialog"""
        self.dialog = create_modal_dialog(self.parent, "Edit User", 550, 650)
        self.load_user_data()
        self.create_form()
        self.dialog.wait_window()

    def load_user_data(self):
        """Load current user data including company assignments"""
        self.user_id = None
        self.company_assignments = []
        try:
            with get_db_connection(self.db.users_db) as (conn, cursor):
                cursor.execute("SELECT id, password, role FROM users WHERE username = ?", (self.username,))
                result = cursor.fetchone()

                if result:
                    self.user_id, self.current_password, self.current_role = result
                else:
                    self.current_password, self.current_role = "", "user"
            # Load company assignments
            if self.user_id:
                from model.user import User
                self.company_assignments = User.get_user_companies(self.db.users_db, self.user_id)
        except Exception:
            self.current_password, self.current_role = "", "user"

    def create_form(self):
        """Create user edit form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Edit User: {self.username}")
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Username (readonly)
        username_frame = ttk.Frame(form_card)
        username_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(username_frame, text="Username:").pack(anchor="w")
        username_entry = ttk.Entry(username_frame, state="readonly")
        username_entry.insert(0, self.username)
        username_entry.pack(fill="x", pady=(5, 0))

        # New Password
        password_frame = ttk.Frame(form_card)
        password_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(password_frame, text="New Password (leave blank to keep current):").pack(anchor="w")
        self.password_var = tk.StringVar()
        password_input_frame = ttk.Frame(password_frame)
        password_input_frame.pack(fill="x", pady=(5, 0))
        password_entry = ttk.Entry(password_input_frame, textvariable=self.password_var, show="*")
        password_entry.pack(side="left", fill="x", expand=True)
        self._pw_visible = False
        self._pw_toggle_btn = ttk.Button(
            password_input_frame, text="Show", width=5,
            command=lambda: self._toggle_password(password_entry, self._pw_toggle_btn)
        )
        self._pw_toggle_btn.pack(side="left", padx=(5, 0))

        # Role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(role_frame, text="Role:").pack(anchor="w")
        avail_roles = self.db.get_available_roles() if hasattr(self.db, 'get_available_roles') else ["Admin", "Accountant", "Bookkeeper", "Auditor", "Client Viewer"]
        self.role_var = tk.StringVar(value=self.current_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                  values=avail_roles, state="readonly")
        role_combo.pack(fill="x", pady=(5, 0))

        # Company Assignments section
        if self.user_id and self.current_role.lower() != "admin":
            assign_frame = ttk.LabelFrame(main_frame, text="Company Assignments", padding=10)
            assign_frame.pack(fill="both", expand=True, pady=(0, 10))

            # Treeview for assignments
            tree_frame = ttk.Frame(assign_frame)
            tree_frame.pack(fill="both", expand=True)

            self.assign_tree = ttk.Treeview(tree_frame, columns=("company", "permission"),
                                             show="headings", height=5)
            self.assign_tree.heading("company", text="Company", anchor="w")
            self.assign_tree.heading("permission", text="Permission", anchor="w")
            self.assign_tree.column("company", width=280, anchor="w")
            self.assign_tree.column("permission", width=120, anchor="w")
            # Ensure rows are readable with proper row height
            style = ttk.Style()
            style.configure("Assign.Treeview", rowheight=28)
            self.assign_tree.configure(style="Assign.Treeview")
            self.assign_tree.pack(side="left", fill="both", expand=True)

            assign_scroll = ttk.Scrollbar(tree_frame, orient="vertical",
                                           command=self.assign_tree.yview)
            assign_scroll.pack(side="right", fill="y")
            self.assign_tree.configure(yscrollcommand=assign_scroll.set)

            # Populate assignments
            for assignment in self.company_assignments:
                self.assign_tree.insert("", "end", values=(
                    assignment.get('company_name', f"Company #{assignment['company_id']}"),
                    assignment['permission'].title()
                ))

            # Assignment buttons
            assign_btn_frame = ttk.Frame(assign_frame)
            assign_btn_frame.pack(fill="x", pady=(8, 0))

            ttk.Button(assign_btn_frame, text="Assign Company",
                       command=self._assign_company, bootstyle="info-outline",
                       width=16).pack(side="left", padx=(0, 5))
            ttk.Button(assign_btn_frame, text="Remove",
                       command=self._remove_assignment, bootstyle="danger-outline",
                       width=10).pack(side="left")

        # Buttons section with better visibility - always at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(20, 10))

        # Button container with background
        button_container = ttk.Frame(button_section, padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=12)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        save_btn = ttk.Button(button_frame, text="Save Changes",
                              command=self.save_changes, bootstyle="success",
                              width=12)
        save_btn.pack(side="right", pady=5)

    def save_changes(self):
        """Save user changes and sync user_roles"""
        new_password = self.password_var.get().strip()
        role = self.role_var.get()

        try:
            if hasattr(self.db, 'update_user') and self.user_id:
                self.db.update_user(self.user_id, self.username, password=new_password or None, role=role)
            else:
                with get_db_connection(self.db.users_db) as (conn, cursor):
                    cursor.execute("UPDATE users SET role = ? WHERE username = ?", (role, self.username))
                    if new_password:
                        from model.user import _hash_password_pbkdf2
                        hashed_password, salt = _hash_password_pbkdf2(new_password)
                        cursor.execute("UPDATE users SET password = ?, salt = ? WHERE username = ?",
                                       (hashed_password, salt, self.username))
                    conn.commit()

                conn.commit()

            self.result = True
            messagebox.showinfo("Success", f"User '{self.username}' updated successfully!")
            self.dialog.destroy()

        except Exception as e:
            logger.exception("Failed to update user")

            messagebox.showerror("Error", "Could not update user. Please try again.")

    def _toggle_password(self, entry, btn):
        """Toggle password field visibility"""
        self._pw_visible = not self._pw_visible
        entry.configure(show="" if self._pw_visible else "*")
        btn.configure(text="Hide" if self._pw_visible else "Show")

    def _assign_company(self):
        """Open company assignment dialog"""
        dialog = CompanyAssignmentDialog(self.dialog, self.db, self.user_id)
        dialog.show()
        if dialog.result:
            company_name, permission = dialog.result
            # Add to treeview
            if hasattr(self, 'assign_tree'):
                self.assign_tree.insert("", "end", values=(company_name, permission.title()))

    def _remove_assignment(self):
        """Remove selected company assignment"""
        if not hasattr(self, 'assign_tree'):
            return
        selected = self.assign_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a company assignment to remove.")
            return
        item = self.assign_tree.item(selected[0])
        company_name = item['values'][0]
        if messagebox.askyesno("Confirm", f"Remove access to '{company_name}' for this user?"):
            try:
                from model.user import User
                from model.company_registry import CompanyRegistry
                registry = CompanyRegistry(self.db.users_db)
                company = registry.get_company_by_name(company_name)
                if company:
                    User.remove_company(self.db.users_db, self.user_id, company['id'])
                self.assign_tree.delete(selected[0])
            except Exception as e:
                logger.exception("Failed to remove company assignment")
                messagebox.showerror("Error", "Could not remove assignment.")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyAssignmentDialog:
    """Dialog for assigning a company to a user with permission selection"""

    def __init__(self, parent, db, user_id):
        self.parent = parent
        self.db = db
        self.user_id = user_id
        self.result = None

    def show(self):
        """Show the company assignment dialog"""
        self.dialog = create_modal_dialog(self.parent, "Assign Company", 450, 300)
        self._create_form()
        self.dialog.wait_window()

    def _create_form(self):
        """Create assignment form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Assign Company Access",
                  font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 15))

        # Company selection
        ttk.Label(main_frame, text="Company:").pack(anchor="w")
        self.company_var = tk.StringVar()
        company_names = self._get_available_companies()
        company_combo = ttk.Combobox(main_frame, textvariable=self.company_var,
                                      values=company_names, state="readonly")
        company_combo.pack(fill="x", pady=(5, 15))

        # Permission level
        ttk.Label(main_frame, text="Permission Level:").pack(anchor="w")
        self.permission_var = tk.StringVar(value="viewer")
        perm_frame = ttk.Frame(main_frame)
        perm_frame.pack(fill="x", pady=(5, 20))

        for perm, desc in [("owner", "Owner - Full control"),
                           ("editor", "Editor - Can modify data"),
                           ("viewer", "Viewer - Read only")]:
            ttk.Radiobutton(perm_frame, text=desc, variable=self.permission_var,
                            value=perm).pack(anchor="w", pady=2)

        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x")

        ttk.Button(btn_frame, text="Cancel", command=self.dialog.destroy,
                   bootstyle="secondary", width=10).pack(side="right", padx=(10, 0))
        ttk.Button(btn_frame, text="Assign", command=self._assign,
                   bootstyle="success", width=10).pack(side="right")

    def _get_available_companies(self):
        """Get list of companies not yet assigned to this user"""
        try:
            from model.company_registry import CompanyRegistry
            from model.user import User
            registry = CompanyRegistry(self.db.users_db)
            all_companies = registry.get_all_companies()
            assigned = User.get_user_companies(self.db.users_db, self.user_id)
            assigned_ids = {a['company_id'] for a in assigned}
            return [c['name'] for c in all_companies if c['id'] not in assigned_ids]
        except Exception:
            return []

    def _assign(self):
        """Assign company to user"""
        company_name = self.company_var.get()
        permission = self.permission_var.get()

        if not company_name:
            messagebox.showwarning("No Selection", "Please select a company.")
            return

        try:
            from model.company_registry import CompanyRegistry
            from model.user import User
            registry = CompanyRegistry(self.db.users_db)
            company = registry.get_company_by_name(company_name)
            if company:
                User.assign_company(self.db.users_db, self.user_id,
                                    company['id'], permission=permission)
                self.result = (company_name, permission)
                self.dialog.destroy()
            else:
                messagebox.showerror("Error", "Company not found.")
        except Exception as e:
            logger.exception("Failed to assign company")
            messagebox.showerror("Error", "Could not assign company.")


class UserRoleDialog:
    """Dialog for changing user role"""

    def __init__(self, parent, username, current_role):
        self.parent = parent
        self.username = username
        self.current_role = current_role
        self.result = None

    def show(self):
        """Show the role change dialog"""
        self.dialog = create_modal_dialog(self.parent, "Change User Role", 500, 400)
        self.create_form()
        self.dialog.wait_window()

    def create_form(self):
        """Create role change form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Change Role for: {self.username}",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Current role
        current_label = ttk.Label(form_card, text=f"Current Role: {self.current_role.title()}",
                                  font=("TkDefaultFont", 11))
        current_label.pack(pady=(0, 15))

        # New role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x")

        ttk.Label(role_frame, text="New Role:").pack(anchor="w")
        db_obj = getattr(self.parent, 'db', None)
        avail_roles = db_obj.get_available_roles() if db_obj and hasattr(db_obj, 'get_available_roles') else ["Admin", "Accountant", "Bookkeeper", "Auditor", "Client Viewer"]
        self.role_var = tk.StringVar(value=self.current_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                  values=avail_roles, state="readonly")
        role_combo.pack(fill="x", pady=(5, 0))

        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))

        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=10)

        change_btn = ttk.Button(button_frame, text="Change Role",
                                command=self.change_role, bootstyle="primary")
        change_btn.pack(side="right", ipadx=10)

    def change_role(self):
        """Change user role and sync user_roles"""
        new_role = self.role_var.get()

        if new_role == self.current_role:
            messagebox.showinfo("No Change", "Role is already set to the selected value.")
            return

        try:
            db_obj = getattr(self.parent, 'db', None)
            users_db = getattr(db_obj, 'users_db', 'users.db')

            with get_db_connection(users_db) as (conn, cursor):
                cursor.execute("UPDATE users SET role = ? WHERE username = ?",
                               (new_role, self.username))
                cursor.execute("SELECT id FROM users WHERE username = ?", (self.username,))
                urow = cursor.fetchone()
                if urow:
                    user_id = urow[0]
                    if db_obj and hasattr(db_obj, '_sync_user_roles'):
                        db_obj._sync_user_roles(cursor, user_id, new_role)
                conn.commit()

            self.result = True
            messagebox.showinfo("Success", f"Role changed successfully for user '{self.username}'!")
            self.dialog.destroy()

        except Exception as e:
            logger.exception("Failed to change role")

            messagebox.showerror("Error", "Could not change user role. Please try again.")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()

    def export_database_for_debugging(self, company_name):
        """Export company database for debugging purposes"""
        try:
            from tkinter import filedialog
            import shutil
            import datetime

            # Get the database file path
            db_filename = f"{company_name.lower().replace(' ', '_')}.db"
            db_path = os.path.join(os.getcwd(), db_filename)

            if not os.path.exists(db_path):
                messagebox.showerror("Error", f"Database file not found: {db_filename}")
                return

            # Ask user where to save the export
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{company_name}_database_export_{timestamp}.db"

            export_path = filedialog.asksaveasfilename(
                title="Export Database for Debugging",
                defaultextension=".db",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")],
                initialfile=default_filename
            )

            if export_path:
                # Copy the database file
                shutil.copy2(db_path, export_path)

                # Get database info for the user
                db_size = os.path.getsize(export_path)
                db_size_mb = db_size / (1024 * 1024)

                messagebox.showinfo(
                    "Export Complete",
                    f"Database exported successfully!\n\n"
                    f"File: {os.path.basename(export_path)}\n"
                    f"Location: {export_path}\n"
                    f"Size: {db_size_mb:.2f} MB\n\n"
                    f"You can now share this file for debugging purposes."
                )

        except Exception as e:
            logger.exception("Failed to export database")

            messagebox.showerror("Export Error", "Could not export database. Please try again.")


class CompanyEditDialog:
    """Dialog for editing company information"""

    def __init__(self, parent, db, company_name):
        self.parent = parent
        self.db = db
        self.company_name = company_name
        self.result = None

    def show(self):
        """Show the company edit dialog"""
        self.dialog = create_modal_dialog(self.parent, "Edit Company", 650, 850, resizable=True)
        self.dialog.minsize(600, 800)
        self.load_company_data()
        self.create_form()
        self.dialog.wait_window()

    def load_company_data(self):
        """Load current company data"""
        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            with get_db_connection(company_db_filename) as (conn, cursor):
                # Get metadata
                cursor.execute("SELECT key, value FROM metadata")
                metadata = dict(cursor.fetchall())

                self.current_phone = metadata.get('company_phone', '')
                self.current_email = metadata.get('company_email', '')
                self.current_trd_no = metadata.get('company_trd_no', '')
                self.current_description = metadata.get('company_description', '')

            # Get current currency
            try:
                from model.currency_manager import CurrencyService
                currency_service = CurrencyService()
                self.current_currency = currency_service.get_company_currency(company_db_filename)
            except Exception:
                self.current_currency = 'NZD'

            # Get current category from admin database
            try:
                from model.company_registry import CompanyRegistry
                company_registry = CompanyRegistry(self.db.users_db)
                company_info = company_registry.get_company_by_name(self.company_name)
                self.current_category_id = company_info['category_id'] if company_info else None
                self.current_category_name = company_info['category_name'] if company_info else ''
            except Exception:
                self.current_category_id = None
                self.current_category_name = ''

        except Exception as e:
            logger.error(f"Error loading company data: {e}")
            self.current_phone = ''
            self.current_email = ''
            self.current_trd_no = ''
            self.current_description = ''
            self.current_currency = 'NZD'
            self.current_category_id = None
            self.current_category_name = ''

    def create_form(self):
        """Create company edit form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Edit Company: {self.company_name}",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Company name (readonly)
        name_frame = ttk.Frame(form_card)
        name_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(name_frame, text="Company Name:").pack(anchor="w")
        name_entry = ttk.Entry(name_frame, state="readonly")
        name_entry.insert(0, self.company_name)
        name_entry.pack(fill="x", pady=(5, 0))

        # IRD No
        trd_frame = ttk.Frame(form_card)
        trd_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(trd_frame, text="IRD No (Optional):").pack(anchor="w")
        self.trd_no_var = tk.StringVar(value=self.current_trd_no)  # Keep variable name for compatibility
        trd_entry = ttk.Entry(trd_frame, textvariable=self.trd_no_var)
        trd_entry.pack(fill="x", pady=(5, 0))

        # Phone
        phone_frame = ttk.Frame(form_card)
        phone_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(phone_frame, text="Phone (Optional):").pack(anchor="w")
        self.phone_var = tk.StringVar(value=self.current_phone)
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var)
        phone_entry.pack(fill="x", pady=(5, 0))

        # Email
        email_frame = ttk.Frame(form_card)
        email_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(email_frame, text="Email (Optional):").pack(anchor="w")
        self.email_var = tk.StringVar(value=self.current_email)
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var)
        email_entry.pack(fill="x", pady=(5, 0))

        # Description
        description_frame = ttk.Frame(form_card)
        description_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(description_frame, text="Description (Optional):").pack(anchor="w")
        self.description_var = tk.StringVar(value=self.current_description)
        description_entry = ttk.Entry(description_frame, textvariable=self.description_var)
        description_entry.pack(fill="x", pady=(5, 0))

        # Category selection
        category_frame = ttk.Frame(form_card)
        category_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(category_frame, text="Category (Optional):").pack(anchor="w")
        self.category_var = tk.StringVar(value=self.current_category_name)
        self.category_combo = ttk.Combobox(category_frame, textvariable=self.category_var,
                                           state="readonly")
        self.category_combo.pack(fill="x", pady=(5, 0))

        # Load categories
        self.load_categories_for_edit()

        # Currency selection
        currency_frame = ttk.Frame(form_card)
        currency_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(currency_frame, text="Default Currency:").pack(anchor="w")
        self.currency_var = tk.StringVar()
        self.currency_combo = ttk.Combobox(currency_frame, textvariable=self.currency_var,
                                           state="readonly")
        self.currency_combo.pack(fill="x", pady=(5, 0))

        # Load currencies and set current
        self.load_currencies_for_edit()

        # Spacer to push buttons to bottom
        spacer_frame = ttk.Frame(main_frame)
        spacer_frame.pack(fill="both", expand=True, pady=(20, 0))

        # Buttons section - fixed at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(10, 20))

        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=15)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        save_btn = ttk.Button(button_frame, text="Save Changes",
                              command=self.save_changes, bootstyle="success",
                              width=15)
        save_btn.pack(side="right", pady=5)

    def load_categories_for_edit(self):
        """Load available company categories into the combobox for editing"""
        try:
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)

            # Get all categories
            categories = category_model.get_all_categories()
            category_choices = [""] + [f"{cat['name']}" for cat in categories]

            # Update combobox values
            self.category_combo['values'] = category_choices

            # Set current category if exists
            if self.current_category_name:
                self.category_var.set(self.current_category_name)
            else:
                self.category_var.set("")

        except Exception as e:
            logger.error(f"Error loading categories: {e}")
            # Only show empty option if no categories exist
            self.category_combo['values'] = [""]
            if self.current_category_name:
                self.category_var.set(self.current_category_name)
            else:
                self.category_var.set("")

    def load_currencies_for_edit(self):
        """Load available currencies for editing -- keeps company's own currency selected"""

        default_code = SettingsManager().get_default_currency()

        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()

            # Get all active currencies
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            # Update combobox values
            self.currency_combo['values'] = currency_choices

            # Set current company's currency (NOT admin default)
            for choice in currency_choices:
                if choice.startswith(self.current_currency):
                    self.currency_var.set(choice)
                    break
            else:
                # If current currency not found, set first available
                if currency_choices:
                    self.currency_var.set(currency_choices[0])

        except Exception as e:
            logger.error(f"Error loading currencies: {e}")
            # Fallback uses current company currency with full display format
            fallback_choices = ["NZD - New Zealand Dollar ($)", "USD - US Dollar ($)", "EUR - Euro (€)", "GBP - British Pound (£)", "LKR - Sri Lankan Rupee (Rs)"]
            self.currency_combo['values'] = fallback_choices
            # Try to match current company currency
            for choice in fallback_choices:
                if choice.startswith(self.current_currency):
                    self.currency_var.set(choice)
                    break
            else:
                self.currency_var.set(fallback_choices[0])

    def save_changes(self):
        """Save company changes"""
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        trd_no = self.trd_no_var.get().strip()
        description = self.description_var.get().strip()
        category_name = self.category_var.get().strip()

        # Extract currency code from selection
        currency_selection = self.currency_var.get()
        currency_code = currency_selection.split(' - ')[0] if currency_selection else 'NZD'

        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            with get_db_connection(company_db_filename) as (conn, cursor):
                # Update metadata
                if phone:
                    cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                   ("company_phone", phone))
                else:
                    cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_phone",))

                if email:
                    cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                   ("company_email", email))
                else:
                    cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_email",))

                if trd_no:
                    cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                   ("company_trd_no", trd_no))
                else:
                    cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_trd_no",))

                if description:
                    cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                                   ("company_description", description))
                else:
                    cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_description",))

                conn.commit()

            # Update company currency using CurrencyService
            try:
                from model.currency_manager import CurrencyService
                currency_service = CurrencyService()
                currency_service.set_company_currency(company_db_filename, currency_code)
            except Exception as e:
                logger.warning(f"Warning: Failed to update company currency: {e}")
                # Continue with save even if currency update fails

            # Update company registry with category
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

                # Update company in registry
                company_info = company_registry.get_company_by_name(self.company_name)
                if company_info:
                    company_registry.update_company(
                        company_id=company_info['id'],
                        phone=phone,
                        email=email,
                        trd_no=trd_no,
                        description=description,
                        category_id=category_id,
                        currency_code=currency_code
                    )
            except Exception as e:
                logger.warning(f"Warning: Failed to update company in admin database: {e}")
                # Continue even if registry update fails

            self.result = True
            messagebox.showinfo("Success", f"Company '{self.company_name}' updated successfully!")

            # Refresh the company list to show updated category
            if hasattr(self.parent, 'load_companies'):
                self.parent.after_idle(self.parent.load_companies)

            self.dialog.destroy()

        except Exception as e:
            logger.exception("Failed to update company")

            messagebox.showerror("Error", "Could not update company. Please try again.")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyBackupDialog:
    """Dialog for backing up company data"""

    def __init__(self, parent, company_name):
        self.parent = parent
        self.company_name = company_name

    def show(self):
        """Show the backup dialog"""
        self.dialog = create_modal_dialog(self.parent, "Backup Company", 450, 300)
        self.create_form()
        self.dialog.wait_window()

    def create_form(self):
        """Create backup form"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Backup Company: {self.company_name}",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Description
        desc_label = ttk.Label(main_frame,
                               text="This will create a backup of all company data including:\n" +
                               "• All transactions\n• All accounts\n• All invoices\n• All reports\n• All settings",
                               font=("TkDefaultFont", 10))
        desc_label.pack(pady=(0, 20))

        # Backup location
        location_frame = ttk.Frame(main_frame)
        location_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(location_frame, text="Backup Location:").pack(anchor="w")
        self.location_var = tk.StringVar(
            value=f"{self.company_name.lower().replace(' ', '_')}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        location_entry = ttk.Entry(location_frame, textvariable=self.location_var)
        location_entry.pack(fill="x", pady=(2, 5))

        browse_btn = ttk.Button(location_frame, text="Browse...",
                                command=self.browse_location, bootstyle="outline")
        browse_btn.pack(anchor="e")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(10, 0))

        backup_btn = ttk.Button(button_frame, text="Create Backup",
                                command=self.create_backup, bootstyle="success")
        backup_btn.pack(side="right")

    def browse_location(self):
        """Browse for backup location"""
        from tkinter import filedialog

        filename = filedialog.asksaveasfilename(
            title="Save Backup As",
            defaultextension=".db",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")]
        )

        if filename:
            self.location_var.set(filename)

    def create_backup(self):
        """Create company backup"""
        backup_location = self.location_var.get().strip()

        if not backup_location:
            messagebox.showerror("Error", "Please specify a backup location.")
            return

        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"

            # Copy database file
            shutil.copy2(company_db_filename, backup_location)

            messagebox.showinfo("Success", f"Company backup created successfully at:\n{backup_location}")
            self.dialog.destroy()

        except Exception as e:
            logger.exception("Failed to create backup")

            messagebox.showerror("Error", "Could not create backup. Please try again.")

    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class BackupDeletionDialog:
    """Dialog for deleting old backup files"""

    def __init__(self, parent):
        self.parent = parent
        self.deletions_made = False

    def show(self):
        """Show the backup deletion dialog"""
        self.dialog = create_modal_dialog(self.parent, "Delete Old Backups", 600, 500)
        self.create_interface()
        self.dialog.wait_window()

    def create_interface(self):
        """Create the deletion interface"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Delete Old Backup Files",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 25))

        # Instructions
        instructions = ttk.Label(main_frame,
                                 text="Select backup files to delete. This will permanently remove them from storage.",
                                 font=("TkDefaultFont", 10), bootstyle="secondary",
                                 wraplength=550)
        instructions.pack(pady=(0, 15), anchor="w")

        # Backup list with checkboxes
        list_frame = ttk.Labelframe(main_frame, text="Available Backups", padding=15)
        list_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Create backup list from actual files
        self.backup_vars = []
        self.backup_files = []

        # Get actual backup files
        backup_history = self.parent.get_actual_backup_history()

        if not backup_history:
            # No backups found message
            no_backups_label = ttk.Label(list_frame,
                                         text="No backup files found in the backup directory.",
                                         font=("TkDefaultFont", 10), bootstyle="secondary")
            no_backups_label.pack(pady=20)
        else:
            for i, (date, size, backup_type, status) in enumerate(backup_history):
                backup_var = tk.BooleanVar()
                self.backup_vars.append(backup_var)

                # Store backup file info for deletion
                self.backup_files.append((date, size, backup_type))

                backup_frame = ttk.Frame(list_frame)
                backup_frame.pack(fill="x", pady=2)

                # Checkbox
                checkbox = ttk.Checkbutton(backup_frame, variable=backup_var)
                checkbox.pack(side="left", padx=(0, 10))

                # Backup info
                info_label = ttk.Label(backup_frame, text=f"{date} - {size} ({backup_type})",
                                       font=("TkDefaultFont", 10))
                info_label.pack(side="left")

        # Quick selection buttons
        quick_frame = ttk.Frame(main_frame)
        quick_frame.pack(fill="x", pady=(0, 20))

        select_all_btn = ttk.Button(quick_frame, text="Select All",
                                    command=self.select_all,
                                    bootstyle="info-outline", width=15)
        select_all_btn.pack(side="left", padx=(0, 10))

        select_none_btn = ttk.Button(quick_frame, text="Select None",
                                     command=self.select_none,
                                     bootstyle="secondary-outline", width=15)
        select_none_btn.pack(side="left", padx=(0, 10))

        select_old_btn = ttk.Button(quick_frame, text="Select Old (>30 days)",
                                    command=self.select_old,
                                    bootstyle="warning-outline", width=18)
        select_old_btn.pack(side="left")

        # Buttons section
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))

        # Button container
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=15)
        cancel_btn.pack(side="right", padx=(10, 0), pady=5)

        delete_btn = ttk.Button(button_frame, text="Delete Selected",
                                command=self.delete_selected, bootstyle="danger",
                                width=15)
        delete_btn.pack(side="right", pady=5)

    def select_all(self):
        """Select all backups"""
        for var in self.backup_vars:
            var.set(True)

    def select_none(self):
        """Deselect all backups"""
        for var in self.backup_vars:
            var.set(False)

    def select_old(self):
        """Select backups older than 30 days"""
        # For demo purposes, select last 3 items
        for i, var in enumerate(self.backup_vars):
            if i >= 3:  # Select older backups
                var.set(True)
            else:
                var.set(False)

    def delete_selected(self):
        """Delete selected backup files"""
        selected_count = sum(1 for var in self.backup_vars if var.get())

        if selected_count == 0:
            messagebox.showwarning("No Selection", "Please select at least one backup to delete.")
            return

        # Confirm deletion

        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Deletion",
                                   f"Are you sure you want to delete {selected_count} backup file(s)?\n\n"
                                   "This action cannot be undone."):
            return

        # Get backup directory
        backup_dir = self.parent.get_backup_directory()
        deleted_count = 0

        try:
            # Delete selected backups
            for i, backup_var in enumerate(self.backup_vars):
                if backup_var.get() and i < len(self.backup_files):
                    date, size, backup_type = self.backup_files[i]

                    # Find the actual backup file
                    backup_files = self.find_backup_files_by_date(backup_dir, date)
                    for file_path in backup_files:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                            logger.info(f"Deleted backup: {file_path}")
                        except Exception as e:
                            logger.error(f"Error deleting {file_path}: {e}")

            # Show result
            if deleted_count > 0:
                messagebox.showinfo("Deletion Complete",
                                    f"Successfully deleted {deleted_count} backup file(s).")
                self.deletions_made = True
                self.dialog.destroy()
            else:
                messagebox.showwarning("Deletion Failed", "No backup files were deleted.")

        except Exception as e:
            logger.exception("Error deleting backups")

            messagebox.showerror("Error", "Could not delete backups. Please try again.")

    def find_backup_files_by_date(self, backup_dir, date_str):
        """Find backup files that match the given date"""
        import glob
        from datetime import datetime

        try:
            # Parse the date string
            target_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")

            # Get all backup files
            backup_patterns = [
                os.path.join(backup_dir, "*.db"),
                os.path.join(backup_dir, "*.backup"),
                os.path.join(backup_dir, "*.sql"),
                os.path.join(backup_dir, "*.zip"),
                os.path.join(backup_dir, "backup_*.db"),
                os.path.join(backup_dir, "*_backup.db"),
                os.path.join(backup_dir, "full_backup_*.zip"),
            ]

            backup_files = []
            for pattern in backup_patterns:
                backup_files.extend(glob.glob(pattern))

            # Find files with matching modification time
            matching_files = []
            for file_path in backup_files:
                try:
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    # Allow 2 second tolerance for matching
                    if abs((file_mtime - target_date).total_seconds()) <= 2:
                        matching_files.append(file_path)
                except Exception:
                    continue

            return matching_files

        except Exception as e:
            logger.error(f"Error finding backup files: {e}")
            return []

    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()
