import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox
import logging
logger = logging.getLogger(__name__)

import ttkbootstrap as ttk
from ttkbootstrap.constants import DANGER, INFO, PRIMARY, SECONDARY, SUCCESS
from view.processing_dialog import ProcessingDialog
from utils.db_utils import get_db_connection


class ClientFrame(ttk.Frame):
    """Client dashboard as a frame instead of a standalone window"""

    def __init__(self, parent, username, logout_callback, create_company_callback,
                 open_company_callback, user_id=None, users_db=None):
        super().__init__(parent)
        self.parent = parent
        self.username = username
        self.user_id = user_id
        self.users_db = users_db
        self.logout_callback = logout_callback
        self.create_company_callback = create_company_callback
        self.open_company_callback = open_company_callback
        self.title = "Client Dashboard"

        self.create_widgets()

    def create_widgets(self):
        # Main frame with modern styling
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with welcome message and logout button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 30))

        # Left side - welcome and subtitle
        welcome_frame = ttk.Frame(header_frame)
        welcome_frame.pack(side="left")

        welcome_label = ttk.Label(welcome_frame, text=f"Welcome back, {self.username}!",
                                font=("TkDefaultFont", 18, "bold"))
        welcome_label.pack(anchor="w")

        subtitle_label = ttk.Label(welcome_frame, text="Manage your companies and access your financial data",
                                 font=("TkDefaultFont", 11), foreground="gray")
        subtitle_label.pack(anchor="w", pady=(5, 0))

        # Right side - logout button
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback, bootstyle=DANGER)
        logout_button.pack(side="right")

        # Action buttons with modern styling
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill="x", pady=(0, 20))

        # Create company button with icon-like styling
        create_button = ttk.Button(action_frame, text="+ Create New Company",
                                 command=self.create_company, bootstyle=SUCCESS,
                                 width=20)
        create_button.pack(side="left", padx=(0, 10))

        # Import company button
        import_button = ttk.Button(action_frame, text="Import Company",
                                 command=self.import_company, bootstyle=INFO,
                                 width=16)
        import_button.pack(side="left", padx=(0, 10))

        # Refresh button
        refresh_button = ttk.Button(action_frame, text="Refresh",
                                  command=self.load_companies, bootstyle=SECONDARY,
                                  width=12)
        refresh_button.pack(side="left")

        # Sort options
        sort_frame = ttk.Frame(action_frame)
        sort_frame.pack(side="right")

        ttk.Label(sort_frame, text="Sort by:", font=("TkDefaultFont", 11)).pack(side="left", padx=(0, 5))

        self.sort_var = tk.StringVar(value="Last Used")
        sort_combo = ttk.Combobox(sort_frame, textvariable=self.sort_var,
                                values=["Last Used", "Name", "Created Date", "Balance"],
                                state="readonly", width=12)
        sort_combo.pack(side="left")
        sort_combo.bind("<<ComboboxSelected>>", lambda e: self.load_companies())

        # Companies container with modern card layout
        companies_container = ttk.Frame(main_frame)
        companies_container.pack(fill="both", expand=True)

        # Create canvas for scrollable card view
        self.canvas = tk.Canvas(companies_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(companies_container, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind mousewheel to canvas
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)

        # Load companies
        self.load_companies()

    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling"""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def load_companies(self):
        """Load companies as modern cards with last-used sorting.

        If the user has company assignments in user_companies, only show
        those companies.  If no assignments exist (legacy behaviour),
        fall back to showing all company .db files.
        """
        # Clear existing cards
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        # Try permission-based filtering first
        allowed_db_files = self._get_allowed_db_files()

        # Get all company databases with metadata
        companies_data = []
        excluded_files = ['users.db', 'settings.db', 'qif_patterns.db']
        if allowed_db_files is not None:
            # Permission-filtered: only show assigned companies
            db_files = [f for f in allowed_db_files if os.path.exists(f)]
        else:
            # Legacy fallback: show all company .db files
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

        for db_file in db_files:
            try:
                # Extract company name from filename
                company_name = db_file.replace('.db', '').replace('_', ' ').title()

                # Connect to the database
                with get_db_connection(db_file) as (conn, cursor):
                    # Get metadata
                    company_info = {
                        'name': company_name,
                        'db_file': db_file,
                        'created_date': 'Unknown',
                        'last_accessed': 'Never',
                        'transaction_count': 0,
                        'balance': 0.0,
                        'last_accessed_timestamp': 0
                    }

                    # Get created date
                    try:
                        cursor.execute("SELECT value FROM metadata WHERE key = 'created_date'")
                        result = cursor.fetchone()
                        if result:
                            company_info['created_date'] = result[0]
                    except Exception:
                        pass

                    # Get last accessed date
                    try:
                        cursor.execute("SELECT value FROM metadata WHERE key = 'last_accessed'")
                        result = cursor.fetchone()
                        if result:
                            company_info['last_accessed'] = result[0]
                            # Convert to timestamp for sorting
                            try:
                                dt = datetime.strptime(result[0], "%Y-%m-%d %H:%M:%S")
                                company_info['last_accessed_timestamp'] = dt.timestamp()
                            except Exception:
                                pass
                    except Exception:
                        pass

                    # Get transaction count
                    try:
                        cursor.execute("SELECT COUNT(*) FROM transactions")
                        company_info['transaction_count'] = cursor.fetchone()[0]
                    except Exception:
                        pass

                    # Get total balance
                    try:
                        cursor.execute("SELECT SUM(current_balance) FROM accounts")
                        balance = cursor.fetchone()[0]
                        company_info['balance'] = balance or 0.0
                    except Exception:
                        pass

                    # Get company currency
                    try:
                        cursor.execute("SELECT value FROM metadata WHERE key = 'currency_code'")
                        result = cursor.fetchone()
                        if result:
                            currency_code = result[0]
                            # Get currency symbol
                            try:
                                from model.currency_manager import CurrencyManager
                                currency_manager = CurrencyManager()
                                currency = currency_manager.get_currency_by_code(currency_code)
                                if currency:
                                    company_info['currency'] = f"{currency_code} ({currency['symbol']})"
                                else:
                                    company_info['currency'] = currency_code
                            except Exception:
                                company_info['currency'] = currency_code
                        else:
                            company_info['currency'] = "NZD ($)"
                    except Exception:
                        company_info['currency'] = "NZD ($)"

                    companies_data.append(company_info)

            except Exception as e:
                logger.error(f"Error loading company {db_file}: {e}")

        # Sort companies based on selected criteria
        sort_by = self.sort_var.get()
        if sort_by == "Last Used":
            companies_data.sort(key=lambda x: x['last_accessed_timestamp'], reverse=True)
        elif sort_by == "Name":
            companies_data.sort(key=lambda x: x['name'])
        elif sort_by == "Created Date":
            companies_data.sort(key=lambda x: x['created_date'], reverse=True)
        elif sort_by == "Balance":
            companies_data.sort(key=lambda x: x['balance'], reverse=True)

        # Create cards for each company
        if not companies_data:
            # Check if this is a permissions issue vs genuinely no companies
            if allowed_db_files is not None and len(allowed_db_files) == 0:
                self.create_no_access_state()
            else:
                self.create_empty_state()
        else:
            self.create_company_cards(companies_data)

    def _get_allowed_db_files(self):
        """Return list of .db filenames this user is allowed to access.

        Returns None if no user_companies rows exist (legacy fallback).
        Returns empty list if user has zero assignments.
        """
        if not self.user_id or not self.users_db:
            return None
        try:
            from model.company_registry import CompanyRegistry
            registry = CompanyRegistry(self.users_db)
            assigned = registry.get_companies_for_user(self.user_id)
            if not assigned:
                # Check if user_companies table has ANY rows for this user
                # If table is empty across the board, treat as legacy
                from utils.db_utils import get_db_connection
                with get_db_connection(self.users_db) as (conn, cursor):
                    cursor.execute("SELECT COUNT(*) FROM user_companies")
                    total = cursor.fetchone()[0]
                if total == 0:
                    return None  # Legacy: no assignments configured yet
                return []  # User explicitly has no assignments
            return [c['db_filename'] for c in assigned]
        except Exception as e:
            logger.error(f"Error checking user company permissions: {e}")
            return None  # Fallback to legacy on error

    def create_empty_state(self):
        """Create empty state when no companies exist"""
        empty_frame = ttk.Frame(self.scrollable_frame)
        empty_frame.pack(fill="both", expand=True, pady=50)

        # Empty state icon (using text as icon)
        icon_label = ttk.Label(empty_frame, text="", font=("TkDefaultFont", 48))
        icon_label.pack()

        # Empty state message
        message_label = ttk.Label(empty_frame, text="No companies found",
                                font=("TkDefaultFont", 16, "bold"))
        message_label.pack(pady=(10, 5))

        subtitle_label = ttk.Label(empty_frame, text="Create your first company to get started",
                                 font=("TkDefaultFont", 11), foreground="gray")
        subtitle_label.pack()

        # Create button
        create_btn = ttk.Button(empty_frame, text="+ Create Your First Company",
                              command=self.create_company, bootstyle=SUCCESS)
        create_btn.pack(pady=20)

    def create_no_access_state(self):
        """Show message when user has no company assignments."""
        frame = ttk.Frame(self.scrollable_frame)
        frame.pack(fill="both", expand=True, pady=50)

        # Icon for visual consistency with create_empty_state
        ttk.Label(frame, text="", font=("TkDefaultFont", 48)).pack()

        ttk.Label(frame, text="No Companies Assigned",
                  font=("TkDefaultFont", 16, "bold")).pack(pady=(10, 5))
        ttk.Label(frame,
                  text="You don't have access to any companies yet.\nPlease contact your administrator.",
                  font=("TkDefaultFont", 11), foreground="gray",
                  justify="center").pack()

    def create_company_cards(self, companies_data):
        """Create modern cards for companies"""
        # Calculate cards per row based on window width (responsive design)
        cards_per_row = max(1, min(3, len(companies_data)))

        current_row_frame = None
        cards_in_current_row = 0

        for i, company in enumerate(companies_data):
            # Create new row frame if needed
            if cards_in_current_row == 0:
                current_row_frame = ttk.Frame(self.scrollable_frame)
                current_row_frame.pack(fill="x", pady=(0, 15))

            # Create company card with enhanced styling
            card_frame = ttk.Labelframe(current_row_frame, text="", padding=20, relief="raised", borderwidth=2)
            card_frame.pack(side="left", fill="both", expand=True, padx=(0, 15 if cards_in_current_row < cards_per_row - 1 else 0))

            # Add hover effect simulation (color change on click)
            self.add_card_interactions(card_frame, company)

            # Company name header
            name_label = ttk.Label(card_frame, text=company['name'],
                                 font=("TkDefaultFont", 14, "bold"))
            name_label.pack(anchor="w")

            # Last accessed info with color coding
            last_accessed = company['last_accessed']
            if last_accessed == 'Never':
                access_color = "orange"
                access_text = "New Company"
            else:
                access_color = "green"
                access_text = f"Last used: {last_accessed}"

            access_label = ttk.Label(card_frame, text=access_text,
                                   font=("TkDefaultFont", 9), foreground=access_color)
            access_label.pack(anchor="w", pady=(5, 10))

            # Stats frame
            stats_frame = ttk.Frame(card_frame)
            stats_frame.pack(fill="x", pady=(0, 15))

            # Balance with color coding
            balance = company['balance']
            balance_color = "green" if balance >= 0 else "red"
            balance_text = f"${balance:,.2f}"

            ttk.Label(stats_frame, text="Balance:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
            ttk.Label(stats_frame, text=balance_text, font=("TkDefaultFont", 12, "bold"),
                     foreground=balance_color).pack(anchor="w")

            # Transaction count
            ttk.Label(stats_frame, text=f"Transactions: {company['transaction_count']}",
                     font=("TkDefaultFont", 9)).pack(anchor="w", pady=(5, 0))

            # Currency
            ttk.Label(stats_frame, text=f"Currency: {company['currency']}",
                     font=("TkDefaultFont", 9)).pack(anchor="w")

            # Created date
            ttk.Label(stats_frame, text=f"Created: {company['created_date']}",
                     font=("TkDefaultFont", 9)).pack(anchor="w")

            # Action buttons
            button_frame = ttk.Frame(card_frame)
            button_frame.pack(fill="x")

            open_btn = ttk.Button(button_frame, text="Open",
                                command=lambda name=company['name']: self.open_company_by_name(name),
                                bootstyle=PRIMARY, width=12)
            open_btn.pack(side="left")

            # Quick stats button
            stats_btn = ttk.Button(button_frame, text="Stats",
                                 command=lambda name=company['name']: self.show_quick_stats(name),
                                 bootstyle=INFO, width=3)
            stats_btn.pack(side="right")

            cards_in_current_row += 1

            # Reset row if we've reached the limit
            if cards_in_current_row >= cards_per_row:
                cards_in_current_row = 0

    def add_card_interactions(self, card_frame, company):
        """Add interactive features to company cards"""
        # Store original relief for hover effect
        original_relief = card_frame.cget("relief")

        def on_enter(event):
            card_frame.configure(relief="solid", borderwidth=3)

        def on_leave(event):
            card_frame.configure(relief=original_relief, borderwidth=2)

        # Bind hover events to the card frame and all its children
        def bind_hover_recursive(widget):
            # Unbind previous events first to prevent accumulation
            widget.unbind("<Enter>")
            widget.unbind("<Leave>")
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            for child in widget.winfo_children():
                bind_hover_recursive(child)

        bind_hover_recursive(card_frame)

    def open_company_by_name(self, company_name):
        """Open company and update last accessed time"""
        # Update last accessed time in database
        self.update_last_accessed(company_name)

        # Call the original open company callback
        self.open_company_callback(company_name)

    def update_last_accessed(self, company_name):
        """Update the last accessed timestamp for a company"""
        try:
            db_file = company_name.lower().replace(' ', '_') + '.db'
            if os.path.exists(db_file):
                with get_db_connection(db_file) as (conn, cursor):
                    # Create metadata table if it doesn't exist
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS metadata (
                            key TEXT PRIMARY KEY,
                            value TEXT
                        )
                    ''')

                    # Update last accessed time
                    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute('''
                        INSERT OR REPLACE INTO metadata (key, value)
                        VALUES ('last_accessed', ?)
                    ''', (current_time,))

                    conn.commit()
        except Exception as e:
            logger.error(f"Error updating last accessed time: {e}")

    def show_quick_stats(self, company_name):
        """Show quick statistics for a company"""
        try:
            db_file = company_name.lower().replace(' ', '_') + '.db'
            if not os.path.exists(db_file):
                messagebox.showerror("Error", "Company database not found")
                return

            with get_db_connection(db_file) as (conn, cursor):
                # Get detailed statistics
                stats = {}

                # Account count
                cursor.execute("SELECT COUNT(*) FROM accounts")
                stats['accounts'] = cursor.fetchone()[0]

                # Recent transactions (last 30 days)
                cursor.execute("""
                    SELECT COUNT(*) FROM transactions
                    WHERE date >= date('now', '-30 days')
                """)
                stats['recent_transactions'] = cursor.fetchone()[0]

                # Income vs Expenses this month
                cursor.execute("""
                    SELECT
                        SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) as income,
                        SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) as expenses
                    FROM transactions
                    WHERE date >= date('now', 'start of month')
                """)
                result = cursor.fetchone()
                stats['monthly_income'] = result[0] or 0
                stats['monthly_expenses'] = result[1] or 0

            # Show stats in a message box
            stats_text = f"""Company: {company_name}

Quick Statistics:
• Accounts: {stats['accounts']}
• Recent Transactions (30 days): {stats['recent_transactions']}

This Month:
• Income: ${stats['monthly_income']:,.2f}
• Expenses: ${stats['monthly_expenses']:,.2f}
• Net: ${stats['monthly_income'] - stats['monthly_expenses']:,.2f}"""

            messagebox.showinfo("Company Statistics", stats_text)

        except Exception as e:
            logger.exception("Failed to load statistics")

            messagebox.showerror("Error", "Could not load data. Please try again.")

    def import_company(self):
        """Import complete company data from another user"""
        try:
            from tkinter import filedialog, simpledialog
            from utils.company_export_import import CompanyExportImport

            # Ask user to select import file
            import_path = filedialog.askopenfilename(
                title="Import Company Data",
                filetypes=[
                    ("Cashbook Export Files", "*.cbx"),
                    ("ZIP Files", "*.zip"),
                    ("All Files", "*.*")
                ]
            )

            if not import_path:
                return  # User cancelled

            # Validate the import file first
            temp_importer = CompanyExportImport("")  # Empty path for validation
            validation_result = temp_importer.validate_export_file(import_path)

            if not validation_result['valid']:
                messagebox.showerror(
                    "Invalid Import File",
                    f"The selected file is not a valid company export:\n{validation_result['error']}"
                )
                return

            # Show import preview
            metadata = validation_result['metadata']
            preview_message = (
                f"Company Export File Information:\n\n"
                f"Company Name: {metadata['company_name']}\n"
                f"Export Date: {metadata['export_date']}\n"
                f"Total Records: {metadata['total_records']}\n"
                f"Total Tables: {metadata['total_tables']}\n\n"
                f"Do you want to import this company data?"
            )

            if not messagebox.askyesno("Confirm Import", preview_message):
                return

            # Ask for new company name (optional)
            new_name = simpledialog.askstring(
                "Company Name",
                f"Enter name for imported company:\n(Leave empty to use: {metadata['company_name']})",
                initialvalue=metadata['company_name']
            )

            if new_name is None:  # User cancelled
                return

            # Show progress dialog
            progress = ProcessingDialog(self, "Importing Company Data", "Importing company data...")

            # Perform import
            importer = CompanyExportImport("")  # Empty path for import
            result = importer.import_company(import_path, new_name)

            progress.close()

            if result['success']:
                messagebox.showinfo(
                    "Import Successful",
                    f"Company data imported successfully!\n\n"
                    f"Company: {result['company_name']}\n"
                    f"Records imported: {result['import_results']['total_imported']}\n"
                    f"Tables imported: {result['import_results']['tables_imported']}\n\n"
                    f"The imported company is now available in your company list."
                )
                # Refresh the company list to show the new company
                self.load_companies()
            else:
                messagebox.showerror(
                    "Import Failed",
                    f"Failed to import company data:\n{result['message']}"
                )

        except ImportError:
            messagebox.showerror(
                "Error",
                "The import functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("An error occurred during import")

            messagebox.showerror("Import Error", "Could not import data. Please check the file and try again.")

    def create_company(self):
        """Call the create company callback"""
        self.create_company_callback()

        # Refresh the company list
        self.load_companies()

    def open_company(self):
        """Legacy method - now handled by open_company_by_name"""
        messagebox.showinfo("Info", "Please click the 'Open' button on a company card to open it.")
