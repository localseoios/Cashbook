import tkinter as tk
from tkinter import messagebox
import logging
from datetime import date, datetime
logger = logging.getLogger(__name__)

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.application_settings import SettingsManager
from view.components.date_picker import DatePicker
from view.mixins.context_menu_mixin import ContextMenuMixin


class AccountManagementFrame(ContextMenuMixin, ttk.Frame):
    """Account management frame for creating, editing, and deleting accounts"""

    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Account Management - {company_name}"

        from utils.currency_utils import get_currency_symbol
        self.currency_symbol = get_currency_symbol(self.db_path)

        # Create account model
        self.account_model = Account(self.db_path)

        self.create_widgets()
        self.load_accounts()

    def get_company_currency(self):
        """Get the company's default currency"""
        try:
            from model.currency_manager import CurrencyService
            currency_service = CurrencyService()
            return currency_service.get_company_currency(self.db_path)
        except Exception as e:
            logger.error(f"Error getting company currency: {e}")
            return "NZD"  # Default fallback

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 12))

        title_label = ttk.Label(header_frame, text="Banking Accounts", font=("TkDefaultFont", 18, "bold"))
        title_label.pack(side="left")

        # Get company currency first
        self.company_currency = self.get_company_currency()

        # Currency info
        currency_info = ttk.Label(header_frame, text=f"Currency: {self.company_currency}",
                                 font=("TkDefaultFont", 10), foreground="#666666")
        currency_info.pack(side="left", padx=(20, 0))

        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER, width=10)
        close_button.pack(side="right")

        ttk.Label(main_frame,
                  text="Choose an account to review its balances. Use Edit to change its opening amount or date.",
                  foreground="#53708f").pack(anchor="w", pady=(0, 14))

        overview = ttk.Frame(main_frame)
        overview.pack(fill="x", pady=(0, 18))
        self.account_count_summary = tk.StringVar(value="0")
        self.opening_summary = tk.StringVar(value="—")
        self.current_summary = tk.StringVar(value="—")
        for index, (label, value) in enumerate((
            ("BANK ACCOUNTS", self.account_count_summary),
            ("OPENING BALANCES", self.opening_summary),
            ("CURRENT BALANCES", self.current_summary),
        )):
            card = ttk.Frame(overview, padding=(4, 10))
            card.grid(row=0, column=index, sticky="ew", padx=(0, 18) if index < 2 else 0)
            overview.columnconfigure(index, weight=1, uniform="account_overview")
            ttk.Label(card, text=label, foreground="#53708f",
                      font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
            ttk.Label(card, textvariable=value, foreground="#214b78",
                      font=("TkDefaultFont", 17, "bold")).pack(anchor="w", pady=(5, 0))

        # The list and form use the full content width, one at a time.
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)

        # Left side: Account list with modern styling
        self.list_frame = ttk.Labelframe(content_frame, text="Accounts", padding=15)
        self.list_frame.pack(fill="both", expand=True)
        list_frame = self.list_frame

        # Account list buttons with modern styling
        button_frame = ttk.Frame(list_frame)
        button_frame.pack(fill="x", pady=(0, 15))

        add_button = ttk.Button(button_frame, text="New", command=self.add_account,
                               bootstyle=SUCCESS, width=10)
        add_button.pack(side="left", padx=(0, 5))

        edit_button = ttk.Button(button_frame, text="Edit", command=self.edit_account,
                                bootstyle=WARNING, width=10)
        edit_button.pack(side="left", padx=5)

        delete_button = ttk.Button(button_frame, text="Delete", command=self.delete_account,
                                  bootstyle="danger-outline", width=10)
        delete_button.pack(side="left", padx=5)

        self.account_list_hint = tk.StringVar(value='Double-click an account to edit it')
        ttk.Label(list_frame, textvariable=self.account_list_hint,
                  foreground='#53708f').pack(anchor='w', pady=(0, 8))

        # Account treeview with enhanced styling like transaction table
        columns = ("id", "number", "name", "classification", "type", "currency",
                   "balance", "opening_date", "opening")

        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill="both", expand=True)

        # Configure modern treeview style (matching category management)
        style = ttk.Style()

        # Configure the main treeview style
        style.configure("Accounts.Treeview",
                       background="white",
                       foreground="#333333",
                       rowheight=38,
                       fieldbackground="white",
                       borderwidth=0)

        # Configure the heading style with bold font and modern colors
        style.configure("Accounts.Treeview.Heading",
                       font=("TkDefaultFont", 10, "bold"),
                       borderwidth=1,
                       relief="solid",
                       background="#f8f9fa",
                       foreground="#495057")

        # Configure selection colors
        style.map("Accounts.Treeview",
                 background=[("selected", "#e3f2fd")],
                 foreground=[("selected", "#1976d2")])

        # Create the treeview with modern style
        self.account_tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                        height=12, style="Accounts.Treeview")
        self.account_tree.configure(displaycolumns=("name", "number", "type", "opening_date",
                                                     "opening", "balance", "currency"))

        # Define headings
        self.account_tree.heading("id", text="ID", anchor="center")
        self.account_tree.heading("number", text="Account Number", anchor="w")
        self.account_tree.heading("name", text="Account Name", anchor="w")
        self.account_tree.heading("classification", text="Classification", anchor="w")
        self.account_tree.heading("type", text="Account Type", anchor="w")
        self.account_tree.heading("currency", text="Currency", anchor="center")
        self.account_tree.heading("balance", text="Current Balance", anchor="e")
        self.account_tree.heading("opening_date", text="Opening Date", anchor="center")
        self.account_tree.heading("opening", text="Opening Balance", anchor="e")

        # Define columns with better spacing and alignment
        self.account_tree.column("id", width=80, minwidth=60, anchor="center", stretch=False)
        self.account_tree.column("number", width=140, minwidth=100, anchor="w", stretch=False)
        self.account_tree.column("name", width=250, minwidth=190, anchor="w", stretch=True)
        self.account_tree.column("classification", width=140, minwidth=110, anchor="w", stretch=False)
        self.account_tree.column("type", width=190, minwidth=145, anchor="w", stretch=True)
        self.account_tree.column("currency", width=100, minwidth=70, anchor="center", stretch=False)
        self.account_tree.column("balance", width=170, minwidth=140, anchor="e", stretch=False)
        self.account_tree.column("opening_date", width=135, minwidth=120, anchor="center", stretch=False)
        self.account_tree.column("opening", width=165, minwidth=140, anchor="e", stretch=False)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical", command=self.account_tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.account_tree.xview)
        self.account_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack scrollbars and treeview with improved spacing
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.account_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Add right-click context menu with default account option
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Account", command=self.edit_account)
        self.context_menu.add_command(label="Set as Default Account", command=self.set_as_default_account)
        self.context_menu.add_command(label="Clear Default Account", command=self.clear_default_account)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Account", command=self.delete_account)

        # Bind right-click to show context menu
        self.account_tree.bind("<Button-3>", lambda e: self.show_context_menu(e, self.account_tree, self.context_menu))
        self.account_tree.bind("<Shift-F10>", lambda e: self.show_context_menu_keyboard(e, self.account_tree, self.context_menu))
        self.account_tree.bind("<Menu>", lambda e: self.show_context_menu_keyboard(e, self.account_tree, self.context_menu))

        # Double-click to edit
        self.account_tree.bind("<Double-1>", lambda event: self.edit_account())

        # Full-width form replaces the list during New/Edit.
        self.details_frame = ttk.Frame(content_frame, padding=20)
        self.details_panel_visible = False

        self.form_title_var = tk.StringVar(value="Bank account")
        ttk.Label(self.details_frame, textvariable=self.form_title_var,
                  font=("TkDefaultFont", 16, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(self.details_frame,
                  text="Set the starting amount and its date. A negative amount reduces the balance.",
                  foreground="#53708f").pack(anchor="w", pady=(0, 20))

        # Account details form
        form_frame = ttk.Frame(self.details_frame)
        form_frame.pack(anchor="nw", fill="x")

        # Account name
        ttk.Label(form_frame, text="Account Name:", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, sticky="w", pady=8)
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(form_frame, textvariable=self.name_var, font=("TkDefaultFont", 10), width=44)
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=5)

        # Account Classification
        ttk.Label(form_frame, text="Classification:", font=("TkDefaultFont", 11, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        self.classification_var = tk.StringVar()
        from model.account import Account
        classifications = Account.get_all_classifications()
        self.classification_combo = ttk.Combobox(form_frame, textvariable=self.classification_var, values=classifications,
                                          state="readonly", font=("TkDefaultFont", 10))
        self.classification_combo.grid(row=1, column=1, sticky="ew", pady=5)
        self.classification_combo.bind("<<ComboboxSelected>>", self.on_classification_changed)

        # Account type
        ttk.Label(form_frame, text="Account Type:", font=("TkDefaultFont", 11, "bold")).grid(row=2, column=0, sticky="w", pady=5)
        self.type_var = tk.StringVar()
        self.type_combo = ttk.Combobox(form_frame, textvariable=self.type_var, state="readonly", font=("TkDefaultFont", 10))
        self.type_combo.grid(row=2, column=1, sticky="ew", pady=5)

        # Account Number
        ttk.Label(form_frame, text="Account Number:", font=("TkDefaultFont", 11, "bold")).grid(row=3, column=0, sticky="w", pady=5)
        self.account_number_var = tk.StringVar()
        self.account_number_entry = ttk.Entry(form_frame, textvariable=self.account_number_var, font=("TkDefaultFont", 10))
        self.account_number_entry.grid(row=3, column=1, sticky="ew", pady=5)

        # Currency (display only - uses company currency)
        ttk.Label(form_frame, text="Currency:", font=("TkDefaultFont", 11, "bold")).grid(row=4, column=0, sticky="w", pady=5)
        self.currency_display_var = tk.StringVar(value=self.company_currency)
        currency_label = ttk.Label(form_frame, textvariable=self.currency_display_var,
                                  font=("TkDefaultFont", 10), foreground="#214b78")
        currency_label.grid(row=4, column=1, sticky="w", pady=5)

        # Opening balance
        ttk.Label(form_frame, text="Opening Balance (+ or -):", font=("TkDefaultFont", 11, "bold")).grid(row=5, column=0, sticky="w", pady=5)
        self.balance_var = tk.DoubleVar(value=0.0)
        self.balance_entry = ttk.Entry(form_frame, textvariable=self.balance_var)
        self.balance_entry.grid(row=5, column=1, sticky="ew", pady=5)

        ttk.Label(form_frame, text="Opening Balance Date:",
                  font=("TkDefaultFont", 10, "bold")).grid(row=6, column=0, sticky="w", pady=5)
        self.opening_date_picker = DatePicker(form_frame, initial_date=date.today())
        self.opening_date_picker.grid(row=6, column=1, sticky="w", pady=5)
        self.opening_date_var = self.opening_date_picker.date_var

        # Description
        ttk.Label(form_frame, text="Description:", font=("TkDefaultFont", 11, "bold")).grid(row=7, column=0, sticky="w", pady=5)
        self.description_var = tk.StringVar()
        self.description_entry = ttk.Entry(form_frame, textvariable=self.description_var, font=("TkDefaultFont", 10))
        self.description_entry.grid(row=7, column=1, sticky="ew", pady=5)

        # Error message with better styling
        self.error_var = tk.StringVar()
        error_label = ttk.Label(form_frame, textvariable=self.error_var, foreground="red", font=("TkDefaultFont", 10))
        error_label.grid(row=8, column=0, columnspan=2, sticky="ew", pady=5)

        # Form buttons with better styling
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=9, column=1, sticky="w", pady=(18, 0))

        self.save_button = ttk.Button(button_frame, text="Save Account", command=self.save_account,
                                     bootstyle=SUCCESS, width=15)
        self.save_button.pack(side="left", padx=(0, 10))

        self.cancel_button = ttk.Button(button_frame, text="Cancel", command=self.cancel_edit,
                                       bootstyle=SECONDARY, width=12)
        self.cancel_button.pack(side="left")

        # Configure grid weights
        form_frame.columnconfigure(1, minsize=380)

        # Disable form initially
        self.enable_form(False)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(10, 0))

    def show_details_panel(self):
        """Show the account form in place of the list."""
        if not self.details_panel_visible:
            self.list_frame.pack_forget()
            self.details_frame.pack(fill="both", expand=True)
            self.details_panel_visible = True

    def hide_details_panel(self):
        """Return to the full-width account list."""
        if self.details_panel_visible:
            self.details_frame.pack_forget()
            self.list_frame.pack(fill="both", expand=True)
            self.details_panel_visible = False

    def on_classification_changed(self, event=None):
        """Handle classification selection change"""
        classification = self.classification_var.get()
        if classification:
            from model.account import Account
            types_dict = Account.get_types_for_classification(classification)

            # Flatten the types dictionary to get all types for this classification
            all_types = []
            for category, types in types_dict.items():
                all_types.extend(types)

            # Update the type combobox
            self.type_combo['values'] = all_types
            if all_types:
                # Use admin default account type if available
                try:
                    from model.application_settings import SettingsManager
                    _default_type = SettingsManager().get_default_account_type()
                    if _default_type in all_types:
                        self.type_var.set(_default_type)
                    else:
                        self.type_var.set(all_types[0])
                except Exception:
                    self.type_var.set(all_types[0])
            else:
                self.type_var.set("")

    def load_accounts(self):
        """Load accounts into the treeview with enhanced styling and default account indicator"""
        # Clear existing items
        for item in self.account_tree.get_children():
            self.account_tree.delete(item)

        # Configure enhanced row styling with alternating colors (matching category management)
        self.account_tree.tag_configure("odd_row", background="#f7faff")
        self.account_tree.tag_configure("even_row", background="white")
        self.account_tree.tag_configure("default_account", background="#e8f2ff",
                                        foreground="#214b78", font=("TkDefaultFont", 9, "bold"))

        try:
            # Get all accounts
            accounts = self.account_model.get_all_accounts()

            if hasattr(self, 'account_count_summary'):
                self.account_count_summary.set(str(len(accounts)))
                currencies = {account['currency'] for account in accounts}
                if len(currencies) == 1:
                    from model.currency import Currency
                    symbols = {c['code']: c.get('symbol', '') for c in
                               Currency(self.db_path).get_all_currencies(active_only=False)}
                    symbol = symbols.get(next(iter(currencies)), self.currency_symbol)
                    self.opening_summary.set(
                        f"{symbol}{sum(a['opening_balance'] or 0 for a in accounts):,.2f}")
                    self.current_summary.set(
                        f"{symbol}{sum(a['current_balance'] or 0 for a in accounts):,.2f}")
                else:
                    # Never add balances denominated in different currencies.
                    self.opening_summary.set('—' if not accounts else 'See accounts below')
                    self.current_summary.set('—' if not accounts else 'See accounts below')

            # Get default account ID
            default_account_id = self.account_model.get_default_account()

            # Map each account's OWN stored currency code to its symbol,
            # rather than formatting every row with self.currency_symbol
            # (the company's *current* default). An account keeps the
            # currency it was created with even after the company's
            # default currency is later changed, so using the company-wide
            # symbol for every row could show a currency code and symbol
            # that disagree (e.g. code says USD, symbol shows euros).
            from model.currency import Currency
            currency_symbols = {
                c['code']: c.get('symbol', '')
                for c in Currency(self.db_path).get_all_currencies(active_only=False)
            }

            # Add to treeview with enhanced styling
            for index, account in enumerate(accounts):
                account_id = account["id"]

                # Check if this is the default account
                if account_id == default_account_id:
                    row_tag = "default_account"
                    account_name = f"⭐ {account['name']}"  # Add star indicator
                else:
                    # Determine row tag for striping (matching category management)
                    row_tag = "even_row" if index % 2 == 0 else "odd_row"
                    account_name = account["name"]

                account_symbol = currency_symbols.get(account["currency"], self.currency_symbol)
                opening_date = account.get('opening_balance_date')
                if not opening_date and account.get('opening_balance'):
                    opening_date = self.account_model.get_account(account_id).get('legacy_opening_date')
                self.account_tree.insert(
                    "", "end",
                    values=(
                        account_id,
                        account.get("account_number") or '—',
                        account_name,
                        account.get("classification", ""),
                        account["type"],
                        account["currency"],
                        f"{account_symbol}{account['current_balance']:,.2f}",
                        opening_date or '—',
                        f"{account_symbol}{account['opening_balance']:,.2f}"
                    ),
                    tags=(row_tag,)
                )

            if hasattr(self, 'account_list_hint'):
                self.account_list_hint.set(
                    f"{len(accounts)} bank account{'s' if len(accounts) != 1 else ''}"
                    " · Double-click to edit · Opening balances are separate from transactions"
                )

            # Update status with default account info
            if default_account_id:
                default_account = next((a for a in accounts if a["id"] == default_account_id), None)
                if default_account:
                    self.status_var.set(f"Loaded {len(accounts)} accounts | Default: {default_account['name']}")
                else:
                    self.status_var.set(f"Loaded {len(accounts)} accounts")
            else:
                self.status_var.set(f"Loaded {len(accounts)} accounts")

        except Exception as e:
            logger.exception("Failed to load accounts")

            messagebox.showerror("Error", "Could not load accounts. Please try again.")
            self.status_var.set("Error loading accounts")

    def add_account(self):
        """Prepare form for adding a new account"""
        # Clear form
        self.name_var.set("")
        self.classification_var.set("")
        self.type_var.set("")
        self.account_number_var.set("")
        self.currency_display_var.set(self.company_currency)
        self.balance_var.set(0.0)
        self.opening_date_picker.selected_date = date.today()
        self.opening_date_var.set(self.opening_date_picker.format_date(date.today()))
        self.description_var.set("")
        self.error_var.set("")

        # Clear type combobox
        self.type_combo['values'] = []

        # Set current operation
        self.current_operation = "add"
        self.current_account_id = None
        self.form_title_var.set("New bank account")
        self.enable_form(True)
        self.show_details_panel()
        self.name_entry.focus_set()

    def edit_account(self):
        """Prepare form for editing an existing account"""
        # Get selected item
        selected = self.account_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select an account to edit")
            return

        # Get account ID
        account_id = self.account_tree.item(selected[0], "values")[0]

        try:
            # Get account details
            account = self.account_model.get_account(account_id)

            if not account:
                messagebox.showerror("Error", f"Account with ID {account_id} not found")
                return

            # Populate form
            self.name_var.set(account["name"])
            classification = account.get("classification", "")
            self.classification_var.set(classification)

            # Update type combobox based on classification
            if classification:
                self.on_classification_changed()

            self.type_var.set(account["type"])
            self.account_number_var.set(account.get("account_number", ""))
            self.currency_display_var.set(account["currency"])
            self.balance_var.set(account["opening_balance"])
            stored_date = (account.get('opening_balance_date')
                           or account.get('legacy_opening_date')
                           or account.get('created_date'))
            try:
                selected_date = date.fromisoformat(stored_date[:10])
                self.opening_date_picker.selected_date = selected_date
                self.opening_date_var.set(self.opening_date_picker.format_date(selected_date))
            except (TypeError, ValueError):
                self.opening_date_var.set('')
            self.description_var.set(account.get("description", ""))
            self.error_var.set("")

            # Set current operation
            self.current_operation = "edit"
            self.current_account_id = account_id
            self.form_title_var.set(f"Edit bank account: {account['name']}")
            self.enable_form(True)
            self.show_details_panel()
            self.name_entry.focus_set()

        except Exception as e:
            logger.exception("Failed to get account details")

            messagebox.showerror("Error", "Could not get account details. Please try again.")

    def delete_account(self):
        """Delete the selected account with cascade delete of transactions"""
        from utils.db_utils import get_db_connection

        # Get selected item
        selected = self.account_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select an account to delete")
            return

        # Get account ID and name
        account_id = self.account_tree.item(selected[0], "values")[0]
        account_name = self.account_tree.item(selected[0], "values")[2]

        # Check how many transactions exist for this account
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("SELECT COUNT(*) FROM transactions WHERE account_id = ?", (account_id,))
                transaction_count = cursor.fetchone()[0]
        except Exception as e:
            logger.exception("Failed to check transactions")

            messagebox.showerror("Error", "Could not check transactions. Please try again.")
            return

        # Confirm deletion with transaction count
        if transaction_count > 0:
            message = (f"Are you sure you want to delete account '{account_name}'?\n\n"
                      f"This account has {transaction_count} transaction(s).\n"
                      f"All transactions will be permanently deleted.\n\n"
                      f"This action cannot be undone!")
        else:
            message = f"Are you sure you want to delete account '{account_name}'?\n\nThis action cannot be undone!"

        from model.application_settings import SettingsManager
        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Deletion", message, icon='warning'):
            return

        try:
            # Delete account with cascade
            result = self.account_model.delete_account(account_id, cascade=True)

            # Refresh account list
            self.load_accounts()

            # Notify parent company frame to refresh account switcher
            self.refresh_parent_account_switcher()

            # Show success message
            if result['transactions_deleted'] > 0:
                self.status_var.set(f"Deleted account '{account_name}' and {result['transactions_deleted']} transaction(s)")
            else:
                self.status_var.set(f"Deleted account '{account_name}'")

        except Exception as e:
            logger.exception("Failed to delete account")

            messagebox.showerror("Error", "Could not delete account. Please try again.")

    def save_account(self):
        """Save the current account (add or edit)"""
        # Clear error
        self.error_var.set("")

        # Validate inputs
        try:
            name = self.name_var.get().strip()
            classification = self.classification_var.get()
            account_type = self.type_var.get()
            account_number = self.account_number_var.get().strip()
            currency = self.company_currency  # Use company currency
            opening_balance = self.balance_var.get()
            opening_date = datetime.strptime(
                self.opening_date_var.get().strip(), SettingsManager().get_date_format()
            ).date().isoformat()
            description = self.description_var.get().strip()

            # Validate required fields
            if not name:
                self.error_var.set("Account name is required")
                return

            if not classification:
                self.error_var.set("Account classification is required")
                return

            if not account_type:
                self.error_var.set("Account type is required")
                return

            # Save account
            if self.current_operation == "add":
                # Create new account
                self.account_model.create_account(
                    name=name,
                    account_type=account_type,
                    currency=currency,
                    opening_balance=opening_balance,
                    opening_balance_date=opening_date,
                    description=description,
                    classification=classification,
                    account_number=account_number
                )

                self.status_var.set(f"Added new account: {name}")

            elif self.current_operation == "edit":
                # Update existing account
                self.account_model.update_account(
                    account_id=self.current_account_id,
                    name=name,
                    account_type=account_type,
                    description=description,
                    classification=classification,
                    account_number=account_number,
                    opening_balance=opening_balance,
                    opening_balance_date=opening_date
                )

                self.status_var.set(f"Updated account: {name}")

            # Refresh account list
            self.load_accounts()

            # Notify parent company frame to refresh account switcher
            self.refresh_parent_account_switcher()

            # Disable form
            self.enable_form(False)

            # Hide details panel after successful save
            self.hide_details_panel()

        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")

    def cancel_edit(self):
        """Cancel the current edit operation"""
        # Hide details panel
        self.hide_details_panel()

        # Disable form
        self.enable_form(False)

        # Clear error
        self.error_var.set("")

    def enable_form(self, enabled):
        """Enable or disable the account form"""
        for widget in (self.name_entry, self.account_number_entry, self.description_entry):
            widget.configure(state='normal' if enabled else 'disabled')
        self.classification_combo.configure(state='readonly' if enabled else 'disabled')
        self.type_combo.configure(state='readonly' if enabled else 'disabled')
        for widget in (self.balance_entry, self.opening_date_picker.date_entry,
                       self.opening_date_picker.calendar_button):
            widget.configure(state='normal' if enabled else 'disabled')

        # Enable/disable buttons
        self.save_button.configure(state='normal' if enabled else 'disabled')
        self.cancel_button.configure(state='normal' if enabled else 'disabled')

    def refresh_parent_account_switcher(self):
        """Notify parent company frame to refresh its account switcher"""
        try:
            # Get the main application container
            main_app = self.parent

            # Get the company frame key
            company_key = f"company_{self.company_name}"

            # Check if company frame exists in screens
            if company_key in main_app.screens:
                company_frame = main_app.screens[company_key]

                # Call refresh method if it exists
                if hasattr(company_frame, 'refresh_account_switcher'):
                    company_frame.refresh_account_switcher()
        except Exception as e:
            logger.error(f"Error refreshing parent account switcher: {e}")

    def set_as_default_account(self):
        """Set the selected account as the default account"""
        # Get selected item
        selected = self.account_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select an account to set as default")
            return

        # Get account ID and name
        account_id = self.account_tree.item(selected[0], "values")[0]
        account_name = self.account_tree.item(selected[0], "values")[2]

        # Remove star if it exists
        if account_name.startswith("⭐ "):
            account_name = account_name[2:]

        try:
            # Set as default account
            self.account_model.set_default_account(account_id)

            # Refresh account list to show indicator
            self.load_accounts()

            # Notify parent to refresh
            self.refresh_parent_account_switcher()

            self.status_var.set(f"Set '{account_name}' as default account")

        except Exception as e:
            logger.exception("Failed to set default account")

            messagebox.showerror("Error", "Could not set default account. Please try again.")

    def clear_default_account(self):
        """Clear the default account setting"""
        try:
            # Clear default account
            self.account_model.clear_default_account()

            # Refresh account list to remove indicator
            self.load_accounts()

            # Notify parent to refresh
            self.refresh_parent_account_switcher()

            self.status_var.set("Cleared default account setting")

        except Exception as e:
            logger.exception("Failed to clear default account")

            messagebox.showerror("Error", "Could not clear default account. Please try again.")
