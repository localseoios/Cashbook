import datetime
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip

from model.account import Account
from model.category import Category
from view.components.date_picker import DatePicker


class CompanyFrame(ttk.Frame):
    """Company window as a frame instead of a standalone window"""

    def __init__(self, parent, company_name, transaction_manager, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.transaction_manager = transaction_manager
        self.close_callback = close_callback
        self.title = f"Cashbook - {company_name}"

        self.create_widgets()
        self.load_transactions()
        self.update_summary()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with company name and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        company_label = ttk.Label(header_frame, text=self.company_name, font=("Segoe UI", 16, "bold"))
        company_label.pack(side="left")

        close_button = ttk.Button(header_frame, text="Close Company", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")

        # Summary frame
        summary_frame = ttk.Frame(main_frame)
        summary_frame.pack(fill="x", pady=(0, 10))

        # Income
        income_frame = ttk.LabelFrame(summary_frame, text="Income", bootstyle=SUCCESS)
        income_frame.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.income_label = ttk.Label(income_frame, text="$0.00", font=("Segoe UI", 14, "bold"), foreground="green")
        self.income_label.pack(pady=10)

        # Expenses
        expenses_frame = ttk.LabelFrame(summary_frame, text="Expenses", bootstyle=DANGER)
        expenses_frame.pack(side="left", fill="x", expand=True, padx=5)

        self.expenses_label = ttk.Label(expenses_frame, text="$0.00", font=("Segoe UI", 14, "bold"), foreground="red")
        self.expenses_label.pack(pady=10)

        # Balance
        balance_frame = ttk.LabelFrame(summary_frame, text="Balance", bootstyle=INFO)
        balance_frame.pack(side="left", fill="x", expand=True, padx=(5, 0))

        self.balance_label = ttk.Label(balance_frame, text="$0.00", font=("Segoe UI", 14, "bold"))
        self.balance_label.pack(pady=10)

        # Button toolbar frame
        toolbar_frame = ttk.Frame(main_frame)
        toolbar_frame.pack(fill="x", pady=10)

        # Create button groups
        transaction_group = ttk.LabelFrame(toolbar_frame, text="Transaction", padding=(5, 0, 5, 5))
        transaction_group.pack(side="left", padx=(0, 10), fill="y")

        data_group = ttk.LabelFrame(toolbar_frame, text="Data Management", padding=(5, 0, 5, 5))
        data_group.pack(side="left", padx=(0, 10), fill="y")

        operations_group = ttk.LabelFrame(toolbar_frame, text="Operations", padding=(5, 0, 5, 5))
        operations_group.pack(side="left", padx=(0, 10), fill="y")

        analysis_group = ttk.LabelFrame(toolbar_frame, text="Analysis", padding=(5, 0, 5, 5))
        analysis_group.pack(side="left", padx=(0, 10), fill="y")

        import_export_group = ttk.LabelFrame(toolbar_frame, text="Import/Export", padding=(5, 0, 5, 5))
        import_export_group.pack(side="left", padx=(0, 10), fill="y")

        # Transaction Management Group
        add_button = ttk.Button(transaction_group, text="Add", command=self.add_transaction,
                               bootstyle=SUCCESS, width=8)
        add_button.pack(side="left", padx=2)
        ToolTip(add_button, text="Add a new transaction")

        edit_button = ttk.Button(transaction_group, text="Edit", command=self.edit_transaction,
                                width=8)
        edit_button.pack(side="left", padx=2)
        ToolTip(edit_button, text="Edit the selected transaction")

        delete_button = ttk.Button(transaction_group, text="Delete", command=self.delete_transaction,
                                  bootstyle=DANGER, width=8)
        delete_button.pack(side="left", padx=2)
        ToolTip(delete_button, text="Delete the selected transaction")

        # Data Management Group
        accounts_button = ttk.Button(data_group, text="Accounts", command=self.manage_accounts,
                                    width=10)
        accounts_button.pack(side="left", padx=2)
        ToolTip(accounts_button, text="Manage bank accounts and credit cards")

        categories_button = ttk.Button(data_group, text="Categories", command=self.manage_categories,
                                      width=10)
        categories_button.pack(side="left", padx=2)
        ToolTip(categories_button, text="Manage income and expense categories")

        dashboard_button = ttk.Button(data_group, text="Dashboard", command=self.open_account_dashboard,
                                     width=10)
        dashboard_button.pack(side="left", padx=2)
        ToolTip(dashboard_button, text="View account dashboard with balances and statistics")

        # Financial Operations Group
        journal_button = ttk.Button(operations_group, text="Journal", command=self.open_journal_entry,
                                   width=10)
        journal_button.pack(side="left", padx=2)
        ToolTip(journal_button, text="Create journal entries for accounting adjustments")

        reconciliation_button = ttk.Button(operations_group, text="Reconcile", command=self.open_reconciliation,
                                          width=10)
        reconciliation_button.pack(side="left", padx=2)
        ToolTip(reconciliation_button, text="Reconcile accounts with bank statements")

        bills_button = ttk.Button(operations_group, text="Bills", command=self.open_bills_dashboard,
                                 width=10, bootstyle=WARNING)
        bills_button.pack(side="left", padx=2)
        ToolTip(bills_button, text="Manage bills and recurring payments")

        reminders_button = ttk.Button(operations_group, text="Reminders", command=self.open_reminder_settings,
                                     width=10)
        reminders_button.pack(side="left", padx=2)
        ToolTip(reminders_button, text="Configure bill reminders and notifications")

        # Data Analysis Group
        reports_button = ttk.Button(analysis_group, text="Reports", command=self.open_reports,
                                   bootstyle=INFO, width=8)
        reports_button.pack(side="left", padx=2)
        ToolTip(reports_button, text="Generate financial reports")

        charts_button = ttk.Button(analysis_group, text="Charts", command=self.open_charts,
                                  bootstyle=INFO, width=8)
        charts_button.pack(side="left", padx=2)
        ToolTip(charts_button, text="View financial charts and visualizations")

        # Import/Export Group
        import_trans_button = ttk.Button(import_export_group, text="Import Tx", command=self.open_import,
                                        width=8)
        import_trans_button.pack(side="left", padx=2)
        ToolTip(import_trans_button, text="Import transactions from bank statements")

        import_button = ttk.Button(import_export_group, text="Import", command=self.import_file,
                                  width=8)
        import_button.pack(side="left", padx=2)
        ToolTip(import_button, text="Import data from files")

        export_button = ttk.Button(import_export_group, text="Export", command=self.generate_report,
                                  width=8)
        export_button.pack(side="left", padx=2)
        ToolTip(export_button, text="Export data to various formats")

        share_button = ttk.Button(import_export_group, text="Share", command=self.share_data,
                                 width=8)
        share_button.pack(side="left", padx=2)
        ToolTip(share_button, text="Share data with others")

        # Search frame
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill="x", pady=5)

        ttk.Label(search_frame, text="Search:").pack(side="left", padx=5)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda name, index, mode: self.filter_transactions())

        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)

        # Filter frame
        filter_frame = ttk.LabelFrame(main_frame, text="Filters", padding=10)
        filter_frame.pack(fill="x", pady=5)

        # Date range filter
        date_filter_frame = ttk.Frame(filter_frame)
        date_filter_frame.pack(side="left", padx=10)

        ttk.Label(date_filter_frame, text="Date Range:").grid(row=0, column=0, padx=5)

        # From date
        ttk.Label(date_filter_frame, text="From:").grid(row=0, column=1, padx=5)
        self.from_date_var = tk.StringVar()
        from_date_entry = ttk.Entry(date_filter_frame, textvariable=self.from_date_var, width=10)
        from_date_entry.grid(row=0, column=2, padx=5)

        # To date
        ttk.Label(date_filter_frame, text="To:").grid(row=0, column=3, padx=5)
        self.to_date_var = tk.StringVar()
        to_date_entry = ttk.Entry(date_filter_frame, textvariable=self.to_date_var, width=10)
        to_date_entry.grid(row=0, column=4, padx=5)

        # Account filter
        account_filter_frame = ttk.Frame(filter_frame)
        account_filter_frame.pack(side="left", padx=10)

        ttk.Label(account_filter_frame, text="Account:").grid(row=0, column=0, padx=5)

        # Get accounts from database
        from model.account import Account
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

        # Create account dropdown
        self.account_filter_var = tk.StringVar()
        account_names = ["All Accounts"] + [account["name"] for account in accounts]
        self.account_map_by_name = {account["name"]: account["id"] for account in accounts}

        account_combo = ttk.Combobox(account_filter_frame, textvariable=self.account_filter_var,
                                    values=account_names, width=15, state="readonly")
        account_combo.current(0)  # Set to "All Accounts"
        account_combo.grid(row=0, column=1, padx=5)

        # Apply filter button
        apply_filter_button = ttk.Button(filter_frame, text="Apply", command=self.filter_transactions)
        apply_filter_button.pack(side="left", padx=10)

        # Reset filter button
        reset_filter_button = ttk.Button(filter_frame, text="Reset", command=self.reset_filters)
        reset_filter_button.pack(side="left", padx=5)

        # Transaction list
        transactions_frame = ttk.Labelframe(main_frame, text="Transactions")
        transactions_frame.pack(fill="both", expand=True, pady=5)

        # Create treeview for transactions
        columns = ("id", "date", "description", "amount", "category", "type", "source")
        self.tree = ttk.Treeview(transactions_frame, columns=columns, show="headings", bootstyle=PRIMARY)

        # Define headings
        self.tree.heading("id", text="ID")
        self.tree.heading("date", text="Date")
        self.tree.heading("description", text="Description")
        self.tree.heading("amount", text="Amount")
        self.tree.heading("category", text="Category")
        self.tree.heading("type", text="Type")
        self.tree.heading("source", text="Source")

        # Define columns
        self.tree.column("id", width=50)
        self.tree.column("date", width=100)
        self.tree.column("description", width=200)
        self.tree.column("amount", width=100)
        self.tree.column("category", width=100)
        self.tree.column("type", width=100)
        self.tree.column("source", width=100)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(transactions_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(transactions_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        # Add right-click context menu
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Transaction", command=self.edit_transaction)
        self.context_menu.add_command(label="Delete Transaction", command=self.delete_transaction)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Mark as Reconciled", command=self.mark_as_reconciled)
        self.context_menu.add_command(label="Mark as Unreconciled", command=self.mark_as_unreconciled)

        # Bind right-click to show context menu
        self.tree.bind("<Button-3>", self.show_context_menu)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(5, 0))

    def load_transactions(self):
        """Load transactions from the database"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get transactions from manager
        if self.transaction_manager:
            transactions = self.transaction_manager.get_transactions()

            # Add to treeview
            for transaction in transactions:
                # Determine transaction type
                transaction_type = transaction.get('type', '')

                # Format amount with currency symbol
                amount = f"${transaction['amount']:.2f}"

                # Get category name
                category = transaction.get('category_name', 'Uncategorized')

                # Get account name
                account = transaction.get('account_name', 'Unknown')

                # Insert into treeview
                self.tree.insert(
                    "", "end",
                    values=(
                        transaction['id'],
                        transaction['date'],
                        transaction['description'],
                        amount,
                        category,
                        transaction_type,
                        account
                    ),
                    tags=(transaction_type,)
                )

            # Configure row colors
            self.tree.tag_configure("income", foreground="green")
            self.tree.tag_configure("expense", foreground="red")

            self.status_var.set(f"Loaded {len(transactions)} transactions")

    def update_summary(self):
        """Update summary information"""
        if self.transaction_manager:
            # Get summary from manager
            summary = self.transaction_manager.get_balance_summary()

            # Update labels
            self.income_label.config(text=f"${summary.get('income', 0):.2f}")
            self.expenses_label.config(text=f"${summary.get('expenses', 0):.2f}")

            balance = summary.get('balance', 0)
            self.balance_label.config(
                text=f"${balance:.2f}",
                foreground="green" if balance >= 0 else "red"
            )

    def filter_transactions(self):
        """Filter transactions based on search, date range, and account"""
        # Get filter values
        search_text = self.search_var.get().lower()
        from_date = self.from_date_var.get()
        to_date = self.to_date_var.get()
        account_filter = self.account_filter_var.get()

        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get transactions from manager
        if self.transaction_manager:
            transactions = self.transaction_manager.get_transactions()

            # Filter and add to treeview
            filtered_count = 0
            for transaction in transactions:
                # Check date range
                if from_date and transaction['date'] < from_date:
                    continue
                if to_date and transaction['date'] > to_date:
                    continue

                # Check account filter
                if account_filter != "All Accounts":
                    account_id = self.account_map_by_name.get(account_filter)
                    if account_id and transaction.get('account_id') != account_id:
                        continue

                # Check search text
                if search_text and not (
                   search_text in str(transaction.get('id', '')).lower() or \
                   search_text in transaction.get('date', '').lower() or \
                   search_text in transaction.get('description', '').lower() or \
                   search_text in str(transaction.get('amount', '')).lower() or \
                   search_text in transaction.get('category_name', '').lower() or \
                   search_text in transaction.get('type', '').lower() or \
                   search_text in transaction.get('account_name', '').lower()):
                    continue

                # Determine transaction type
                transaction_type = transaction.get('type', '')

                # Format amount with currency symbol
                amount = f"${transaction['amount']:.2f}"

                # Get category name
                category = transaction.get('category_name', 'Uncategorized')

                # Get account name
                account = transaction.get('account_name', 'Unknown')

                # Insert into treeview
                self.tree.insert(
                    "", "end",
                    values=(
                        transaction['id'],
                        transaction['date'],
                        transaction['description'],
                        amount,
                        category,
                        transaction_type,
                        account
                    ),
                    tags=(transaction_type,)
                )
                filtered_count += 1

            # Configure row colors
            self.tree.tag_configure("income", foreground="green")
            self.tree.tag_configure("expense", foreground="red")

            self.status_var.set(f"Found {filtered_count} transactions")

    def reset_filters(self):
        """Reset all filters"""
        self.search_var.set("")
        self.from_date_var.set("")
        self.to_date_var.set("")
        self.account_filter_var.set("All Accounts")
        self.filter_transactions()

    def add_transaction(self):
        """Show dialog to add a new transaction"""
        # Create a new toplevel window
        add_window = tk.Toplevel(self)
        add_window.title("Add Transaction")
        add_window.geometry("500x450")
        add_window.transient(self)  # Set to be on top of the main window
        add_window.grab_set()  # Modal

        # Create a frame with padding
        frame = ttk.Frame(add_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Transaction type selection
        ttk.Label(frame, text="Transaction Type:", font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=(0, 10))

        type_var = tk.StringVar(value="expense")
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=0, column=1, sticky="w", pady=(0, 10))

        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")

        # Date field with date picker
        ttk.Label(frame, text="Date:", font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=(0, 10))
        date_picker = DatePicker(frame, initial_date=datetime.date.today())
        date_picker.grid(row=1, column=1, sticky="ew", pady=(0, 10))

        # Description field
        ttk.Label(frame, text="Description:", font=("Segoe UI", 11)).grid(row=2, column=0, sticky="w", pady=(0, 10))
        desc_var = tk.StringVar()
        desc_entry = ttk.Entry(frame, textvariable=desc_var)
        desc_entry.grid(row=2, column=1, sticky="ew", pady=(0, 10))

        # Amount field
        ttk.Label(frame, text="Amount ($):", font=("Segoe UI", 11)).grid(row=3, column=0, sticky="w", pady=(0, 10))
        amount_var = tk.DoubleVar(value=0.0)
        amount_entry = ttk.Entry(frame, textvariable=amount_var)
        amount_entry.grid(row=3, column=1, sticky="ew", pady=(0, 10))

        # Category dropdown
        ttk.Label(frame, text="Category:", font=("Segoe UI", 11)).grid(row=4, column=0, sticky="w", pady=(0, 10))

        # Get categories from database
        category_model = Category(self.transaction_manager.db_path)
        categories = category_model.get_all_categories()

        # Create a dictionary to map category names to IDs
        self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        category_names = list(self.category_map.keys())

        category_var = tk.StringVar()
        if category_names:
            category_var.set(category_names[0])

        category_dropdown = ttk.Combobox(frame, textvariable=category_var, values=category_names, state="readonly")
        category_dropdown.grid(row=4, column=1, sticky="ew", pady=(0, 10))

        # Account dropdown
        ttk.Label(frame, text="Account:", font=("Segoe UI", 11)).grid(row=5, column=0, sticky="w", pady=(0, 10))

        # Get accounts from database
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

        # Create a dictionary to map account names to IDs
        self.account_map = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
        account_names = list(self.account_map.keys())

        account_var = tk.StringVar()
        if account_names:
            account_var.set(account_names[0])

        account_dropdown = ttk.Combobox(frame, textvariable=account_var, values=account_names, state="readonly")
        account_dropdown.grid(row=5, column=1, sticky="ew", pady=(0, 10))

        # Notes field
        ttk.Label(frame, text="Notes:", font=("Segoe UI", 11)).grid(row=6, column=0, sticky="nw", pady=(0, 10))
        notes_var = tk.StringVar()
        notes_entry = ttk.Entry(frame, textvariable=notes_var)
        notes_entry.grid(row=6, column=1, sticky="ew", pady=(0, 10))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, foreground="red")
        error_label.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=8, column=0, columnspan=2, pady=(10, 0))

        def save_transaction():
            # Clear previous error
            error_var.set("")

            # Validate inputs
            try:
                # Get values
                transaction_type = type_var.get()
                date = date_picker.get_date().strftime("%Y-%m-%d")
                description = desc_var.get().strip()
                amount = amount_var.get()
                category_id = self.category_map.get(category_var.get())
                account_id = self.account_map.get(account_var.get())
                notes = notes_var.get().strip()

                # Validate required fields
                if not description:
                    error_var.set("Description is required")
                    desc_entry.focus_set()
                    return

                if amount <= 0:
                    error_var.set("Amount must be greater than zero")
                    amount_entry.focus_set()
                    return

                if not category_id:
                    error_var.set("Category is required")
                    category_dropdown.focus_set()
                    return

                if not account_id:
                    error_var.set("Account is required")
                    account_dropdown.focus_set()
                    return

                # Add transaction
                self.transaction_manager.add_transaction(
                    date=date,
                    amount=amount,
                    account_id=account_id,
                    description=description,
                    category_id=category_id,
                    type_name=transaction_type,
                    reconciled=0
                )

                # Close window and refresh
                add_window.destroy()
                self.load_transactions()
                self.update_summary()

                self.status_var.set(f"Added new {transaction_type} transaction")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save", command=save_transaction, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel", command=add_window.destroy, bootstyle=DANGER)
        cancel_button.pack(side="left")

        # Configure grid column weights
        frame.columnconfigure(1, weight=1)

        # Set focus to description field
        desc_entry.focus_set()

    def edit_transaction(self):
        """Show dialog to edit the selected transaction"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to edit")
            return

        # Get transaction ID
        transaction_id = self.tree.item(selected[0], "values")[0]

        # Get transaction details
        transaction = None
        try:
            # Get transactions from manager
            transactions = self.transaction_manager.get_transactions()

            # Find the selected transaction
            for t in transactions:
                if str(t['id']) == str(transaction_id):
                    transaction = t
                    break

            if not transaction:
                messagebox.showerror("Error", f"Transaction with ID {transaction_id} not found")
                return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get transaction details: {str(e)}")
            return

        # Create a new toplevel window
        edit_window = tk.Toplevel(self)
        edit_window.title("Edit Transaction")
        edit_window.geometry("500x450")
        edit_window.transient(self)  # Set to be on top of the main window
        edit_window.grab_set()  # Modal

        # Create a frame with padding
        frame = ttk.Frame(edit_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Transaction type selection
        ttk.Label(frame, text="Transaction Type:", font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=(0, 10))

        type_var = tk.StringVar(value=transaction.get('type', 'expense'))
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=0, column=1, sticky="w", pady=(0, 10))

        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")

        # Date field with date picker
        ttk.Label(frame, text="Date:", font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=(0, 10))

        # Parse the date
        try:
            transaction_date = datetime.datetime.strptime(transaction.get('date', ''), "%Y-%m-%d").date()
        except ValueError:
            transaction_date = datetime.date.today()

        date_picker = DatePicker(frame, initial_date=transaction_date)
        date_picker.grid(row=1, column=1, sticky="ew", pady=(0, 10))

        # Description field
        ttk.Label(frame, text="Description:", font=("Segoe UI", 11)).grid(row=2, column=0, sticky="w", pady=(0, 10))
        desc_var = tk.StringVar(value=transaction.get('description', ''))
        desc_entry = ttk.Entry(frame, textvariable=desc_var)
        desc_entry.grid(row=2, column=1, sticky="ew", pady=(0, 10))

        # Amount field
        ttk.Label(frame, text="Amount ($):", font=("Segoe UI", 11)).grid(row=3, column=0, sticky="w", pady=(0, 10))
        amount_var = tk.DoubleVar(value=transaction.get('amount', 0.0))
        amount_entry = ttk.Entry(frame, textvariable=amount_var)
        amount_entry.grid(row=3, column=1, sticky="ew", pady=(0, 10))

        # Category dropdown
        ttk.Label(frame, text="Category:", font=("Segoe UI", 11)).grid(row=4, column=0, sticky="w", pady=(0, 10))

        # Get categories from database
        category_model = Category(self.transaction_manager.db_path)
        categories = category_model.get_all_categories()

        # Create a dictionary to map category names to IDs
        self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        category_names = list(self.category_map.keys())

        # Find the current category in the map
        current_category = None
        for name, cat_id in self.category_map.items():
            if cat_id == transaction.get('category_id'):
                current_category = name
                break

        category_var = tk.StringVar(value=current_category if current_category else (category_names[0] if category_names else ""))
        category_dropdown = ttk.Combobox(frame, textvariable=category_var, values=category_names, state="readonly")
        category_dropdown.grid(row=4, column=1, sticky="ew", pady=(0, 10))

        # Account dropdown
        ttk.Label(frame, text="Account:", font=("Segoe UI", 11)).grid(row=5, column=0, sticky="w", pady=(0, 10))

        # Get accounts from database
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

        # Create a dictionary to map account names to IDs
        self.account_map = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
        account_names = list(self.account_map.keys())

        # Find the current account in the map
        current_account = None
        for name, acc_id in self.account_map.items():
            if acc_id == transaction.get('account_id'):
                current_account = name
                break

        account_var = tk.StringVar(value=current_account if current_account else (account_names[0] if account_names else ""))
        account_dropdown = ttk.Combobox(frame, textvariable=account_var, values=account_names, state="readonly")
        account_dropdown.grid(row=5, column=1, sticky="ew", pady=(0, 10))

        # Notes field
        ttk.Label(frame, text="Notes:", font=("Segoe UI", 11)).grid(row=6, column=0, sticky="nw", pady=(0, 10))
        notes_var = tk.StringVar(value=transaction.get('notes', ''))
        notes_entry = ttk.Entry(frame, textvariable=notes_var)
        notes_entry.grid(row=6, column=1, sticky="ew", pady=(0, 10))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, foreground="red")
        error_label.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=8, column=0, columnspan=2, pady=(10, 0))

        def save_transaction():
            # Clear previous error
            error_var.set("")

            # Validate inputs
            try:
                # Get values
                transaction_type = type_var.get()
                date = date_picker.get_date().strftime("%Y-%m-%d")
                description = desc_var.get().strip()
                amount = amount_var.get()
                category_id = self.category_map.get(category_var.get())
                account_id = self.account_map.get(account_var.get())
                notes = notes_var.get().strip()

                # Validate required fields
                if not description:
                    error_var.set("Description is required")
                    desc_entry.focus_set()
                    return

                if amount <= 0:
                    error_var.set("Amount must be greater than zero")
                    amount_entry.focus_set()
                    return

                if not category_id:
                    error_var.set("Category is required")
                    category_dropdown.focus_set()
                    return

                if not account_id:
                    error_var.set("Account is required")
                    account_dropdown.focus_set()
                    return

                # Update transaction
                self.transaction_manager.edit_transaction(
                    transaction_id=transaction_id,
                    date=date,
                    amount=amount,
                    account_id=account_id,
                    description=description,
                    category_id=category_id,
                    type_name=transaction_type
                )

                # Close window and refresh
                edit_window.destroy()
                self.load_transactions()
                self.update_summary()

                self.status_var.set(f"Updated transaction {transaction_id}")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save", command=save_transaction, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel", command=edit_window.destroy, bootstyle=DANGER)
        cancel_button.pack(side="left")

        # Configure grid column weights
        frame.columnconfigure(1, weight=1)

        # Set focus to description field
        desc_entry.focus_set()

    def delete_transaction(self):
        """Delete the selected transaction"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to delete")
            return

        # Get transaction ID and description
        transaction_id = self.tree.item(selected[0], "values")[0]
        description = self.tree.item(selected[0], "values")[2]

        # Confirm deletion
        if not messagebox.askyesno("Confirm", f"Are you sure you want to delete the transaction '{description}'?\n\nThis action cannot be undone."):
            return

        try:
            # Delete transaction
            self.transaction_manager.delete_transaction(transaction_id)

            # Refresh transaction list
            self.load_transactions()
            self.update_summary()

            # Show success message
            self.status_var.set(f"Deleted transaction {transaction_id}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete transaction: {str(e)}")

    def import_file(self):
        """Import transactions from a file"""
        messagebox.showinfo("Import File", "This feature is not yet implemented.")

    def generate_report(self):
        """Generate a report of transactions"""
        messagebox.showinfo("Generate Report", "This feature is not yet implemented.")

    def share_data(self):
        """Share transaction data"""
        messagebox.showinfo("Share Data", "This feature is not yet implemented.")

    def show_context_menu(self, event):
        """Show the context menu on right-click"""
        # Select the item under the cursor
        item = self.tree.identify_row(event.y)
        if item:
            # Select the item
            self.tree.selection_set(item)
            # Show the context menu
            self.context_menu.post(event.x_root, event.y_root)

    def mark_as_reconciled(self):
        """Mark the selected transaction as reconciled"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to mark as reconciled")
            return

        # Get transaction ID
        transaction_id = self.tree.item(selected[0], "values")[0]

        try:
            # Mark as reconciled
            self.transaction_manager.mark_as_reconciled(transaction_id, 1)

            # Refresh transaction list
            self.load_transactions()

            # Show success message
            self.status_var.set(f"Marked transaction {transaction_id} as reconciled")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to mark transaction as reconciled: {str(e)}")

    def mark_as_unreconciled(self):
        """Mark the selected transaction as unreconciled"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to mark as unreconciled")
            return

        # Get transaction ID
        transaction_id = self.tree.item(selected[0], "values")[0]

        try:
            # Mark as unreconciled
            self.transaction_manager.mark_as_reconciled(transaction_id, 0)

            # Refresh transaction list
            self.load_transactions()

            # Show success message
            self.status_var.set(f"Marked transaction {transaction_id} as unreconciled")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to mark transaction as unreconciled: {str(e)}")

    def manage_accounts(self):
        """Open the account management screen"""
        # Get the main application container
        main_app = self.parent

        # Create account management frame
        from view.account_management_frame import AccountManagementFrame
        account_key = f"account_management_{self.company_name}"

        if account_key in main_app.screens:
            # Remove existing account management frame
            main_app.remove_screen(account_key)

        # Create new account management frame
        account_frame = AccountManagementFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(account_key, account_frame)

        # Show account management frame
        main_app.show_screen(account_key)

    def return_to_company(self):
        """Return to company view"""
        # Get the main application container
        main_app = self.parent

        # Show company frame
        company_key = f"company_{self.company_name}"
        main_app.show_screen(company_key)

    def manage_categories(self):
        """Open the category management screen"""
        # Get the main application container
        main_app = self.parent

        # Create category management frame
        from view.category_management_frame import CategoryManagementFrame
        category_key = f"category_management_{self.company_name}"

        if category_key in main_app.screens:
            # Remove existing category management frame
            main_app.remove_screen(category_key)

        # Create new category management frame
        category_frame = CategoryManagementFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(category_key, category_frame)

        # Show category management frame
        main_app.show_screen(category_key)

    def open_account_dashboard(self):
        """Open the account dashboard"""
        # Get the main application container
        main_app = self.parent

        # Create account dashboard frame
        from view.account_dashboard_frame import AccountDashboardFrame
        dashboard_key = f"account_dashboard_{self.company_name}"

        if dashboard_key in main_app.screens:
            # Remove existing dashboard frame
            main_app.remove_screen(dashboard_key)

        # Create new dashboard frame
        dashboard_frame = AccountDashboardFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company,
            self.filter_by_account
        )
        main_app.add_screen(dashboard_key, dashboard_frame)

        # Show dashboard frame
        main_app.show_screen(dashboard_key)

    def open_journal_entry(self):
        """Open the journal entry screen"""
        # Get the main application container
        main_app = self.parent

        # Create journal entry frame
        from view.journal_entry_frame import JournalEntryFrame
        journal_key = f"journal_entry_{self.company_name}"

        if journal_key in main_app.screens:
            # Remove existing journal frame
            main_app.remove_screen(journal_key)

        # Create new journal frame
        journal_frame = JournalEntryFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(journal_key, journal_frame)

        # Show journal frame
        main_app.show_screen(journal_key)

    def filter_by_account(self, account_id, account_name):
        """Filter transactions by account and return to company view"""
        # Return to company view
        self.return_to_company()

        # Set account filter
        self.account_filter_var.set(account_name)

        # Apply filter
        self.filter_transactions()

    def open_reconciliation(self):
        """Open the reconciliation screen"""
        # Get the main application container
        main_app = self.parent

        # Create reconciliation frame
        from view.reconciliation_frame import ReconciliationFrame
        reconciliation_key = f"reconciliation_{self.company_name}"

        if reconciliation_key in main_app.screens:
            # Remove existing reconciliation frame
            main_app.remove_screen(reconciliation_key)

        # Create new reconciliation frame
        reconciliation_frame = ReconciliationFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(reconciliation_key, reconciliation_frame)

        # Show reconciliation frame
        main_app.show_screen(reconciliation_key)

    def open_import(self):
        """Open the import screen"""
        # Get the main application container
        main_app = self.parent

        # Create import frame
        from view.import_frame import ImportFrame
        import_key = f"import_{self.company_name}"

        if import_key in main_app.screens:
            # Remove existing import frame
            main_app.remove_screen(import_key)

        # Create new import frame
        import_frame = ImportFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(import_key, import_frame)

        # Show import frame
        main_app.show_screen(import_key)

    def open_charts(self):
        """Open the charts screen"""
        # Get the main application container
        main_app = self.parent

        # Create charts frame
        from view.charts_frame import ChartsFrame
        charts_key = f"charts_{self.company_name}"

        if charts_key in main_app.screens:
            # Remove existing charts frame
            main_app.remove_screen(charts_key)

        # Create new charts frame
        charts_frame = ChartsFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(charts_key, charts_frame)

        # Show charts frame
        main_app.show_screen(charts_key)

    def open_bills_dashboard(self):
        """Open the bills dashboard screen"""
        # Get the main application container
        main_app = self.parent

        # Create bills dashboard frame
        from view.bills_dashboard_frame import BillsDashboardFrame
        bills_key = f"bills_dashboard_{self.company_name}"

        if bills_key in main_app.screens:
            # Remove existing bills dashboard frame
            main_app.remove_screen(bills_key)

        # Create new bills dashboard frame
        bills_frame = BillsDashboardFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(bills_key, bills_frame)

        # Show bills dashboard frame
        main_app.show_screen(bills_key)

    def open_reminder_settings(self):
        """Open the reminder settings screen"""
        # Get the main application container
        main_app = self.parent

        # Create reminder settings frame
        from view.reminder_settings_frame import ReminderSettingsFrame
        reminder_key = f"reminder_settings_{self.company_name}"

        if reminder_key in main_app.screens:
            # Remove existing reminder settings frame
            main_app.remove_screen(reminder_key)

        # Create new reminder settings frame
        reminder_frame = ReminderSettingsFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(reminder_key, reminder_frame)

        # Show reminder settings frame
        main_app.show_screen(reminder_key)

    def open_reports(self):
        """Open the reports screen"""
        # Get the main application container
        main_app = self.parent

        # Try to use the app controller if available
        if hasattr(main_app, 'app_controller'):
            app_controller = main_app.app_controller
            app_controller.show_reports(self.company_name)
        else:
            # Direct implementation if app_controller is not available
            from view.reports_frame import ReportsFrame
            reports_key = f"reports_{self.company_name}"

            if reports_key in main_app.screens:
                # Remove existing reports frame
                main_app.remove_screen(reports_key)

            # Create new reports frame
            reports_frame = ReportsFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company
            )
            main_app.add_screen(reports_key, reports_frame)

            # Show reports frame
            main_app.show_screen(reports_key)
