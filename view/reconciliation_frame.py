import datetime
import os
import sqlite3
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.transaction import TransactionManager
from view.components.date_picker import DatePicker


class ReconciliationFrame(ttk.Frame):
    """Reconciliation frame for reconciling transactions with bank statements"""

    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Account Reconciliation - {company_name}"

        # Create models
        self.account_model = Account(self.db_path)
        self.transaction_manager = TransactionManager(self.db_path)

        # Selected account
        self.selected_account_id = None
        self.selected_account_name = None

        # Reconciliation session data
        self.statement_balance = 0.0
        self.statement_date = datetime.date.today()
        self.session_active = False

        # Create widgets
        self.create_widgets()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text="Account Reconciliation", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")

        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")

        # Account selection frame
        account_frame = ttk.Labelframe(main_frame, text="Select Account to Reconcile", padding=10)
        account_frame.pack(fill="x", pady=(0, 20))

        # Get accounts
        accounts = self.account_model.get_all_accounts()
        account_names = [account["name"] for account in accounts]
        self.account_map = {account["name"]: account["id"] for account in accounts}

        # Account dropdown
        ttk.Label(account_frame, text="Account:").pack(side="left", padx=5)
        self.account_var = tk.StringVar()
        account_combo = ttk.Combobox(account_frame, textvariable=self.account_var, values=account_names, width=30, state="readonly")
        account_combo.pack(side="left", padx=5)
        account_combo.bind("<<ComboboxSelected>>", self.on_account_selected)

        # Statement information frame
        self.statement_frame = ttk.Labelframe(main_frame, text="Statement Information", padding=10)
        self.statement_frame.pack(fill="x", pady=(0, 20))

        # Statement date
        date_frame = ttk.Frame(self.statement_frame)
        date_frame.pack(fill="x", pady=5)

        ttk.Label(date_frame, text="Statement Date:").pack(side="left", padx=5)
        date_picker_frame = ttk.Frame(date_frame)
        date_picker_frame.pack(side="left", padx=5)
        self.date_picker = DatePicker(date_picker_frame)

        # Statement ending balance
        balance_frame = ttk.Frame(self.statement_frame)
        balance_frame.pack(fill="x", pady=5)

        ttk.Label(balance_frame, text="Statement Ending Balance:").pack(side="left", padx=5)
        self.balance_var = tk.StringVar()
        balance_entry = ttk.Entry(balance_frame, textvariable=self.balance_var, width=15)
        balance_entry.pack(side="left", padx=5)

        # Start reconciliation button
        self.start_button = ttk.Button(self.statement_frame, text="Start Reconciliation", command=self.start_reconciliation, bootstyle=SUCCESS)
        self.start_button.pack(side="left", padx=5, pady=10)

        # Finish reconciliation button
        self.finish_button = ttk.Button(self.statement_frame, text="Finish Reconciliation", command=self.finish_reconciliation, bootstyle=PRIMARY, state="disabled")
        self.finish_button.pack(side="left", padx=5, pady=10)

        # Cancel reconciliation button
        self.cancel_button = ttk.Button(self.statement_frame, text="Cancel", command=self.cancel_reconciliation, bootstyle=SECONDARY, state="disabled")
        self.cancel_button.pack(side="left", padx=5, pady=10)

        # Reconciliation workspace (side-by-side view)
        self.workspace_frame = ttk.Labelframe(main_frame, text="Reconciliation Workspace", padding=10)
        self.workspace_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Split into left and right panes
        self.paned_window = ttk.Panedwindow(self.workspace_frame, orient="horizontal")
        self.paned_window.pack(fill="both", expand=True)

        # Left pane: Unreconciled transactions
        left_frame = ttk.Frame(self.paned_window)
        self.paned_window.add(left_frame, weight=1)

        ttk.Label(left_frame, text="Unreconciled Transactions", font=("Segoe UI", 12, "bold")).pack(fill="x", pady=5)

        # Unreconciled transactions treeview
        unreconciled_frame = ttk.Frame(left_frame)
        unreconciled_frame.pack(fill="both", expand=True)

        columns = ("id", "date", "description", "amount", "type")
        self.unreconciled_tree = ttk.Treeview(unreconciled_frame, columns=columns, show="headings", height=10, selectmode="extended")

        # Define headings
        self.unreconciled_tree.heading("id", text="ID")
        self.unreconciled_tree.heading("date", text="Date")
        self.unreconciled_tree.heading("description", text="Description")
        self.unreconciled_tree.heading("amount", text="Amount")
        self.unreconciled_tree.heading("type", text="Type")

        # Define columns
        self.unreconciled_tree.column("id", width=50, stretch=False)
        self.unreconciled_tree.column("date", width=100)
        self.unreconciled_tree.column("description", width=200)
        self.unreconciled_tree.column("amount", width=100, anchor="e")
        self.unreconciled_tree.column("type", width=100)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(unreconciled_frame, orient="vertical", command=self.unreconciled_tree.yview)
        scrollbar_x = ttk.Scrollbar(unreconciled_frame, orient="horizontal", command=self.unreconciled_tree.xview)
        self.unreconciled_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.unreconciled_tree.pack(fill="both", expand=True)

        # Configure row colors
        self.unreconciled_tree.tag_configure("income", foreground="green")
        self.unreconciled_tree.tag_configure("expense", foreground="red")

        # Add buttons for reconciliation actions
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill="x", pady=5)

        self.mark_button = ttk.Button(button_frame, text="Mark as Reconciled", command=self.mark_as_reconciled, state="disabled")
        self.mark_button.pack(side="left", padx=5)

        self.auto_match_button = ttk.Button(button_frame, text="Auto-Match", command=self.auto_match, state="disabled")
        self.auto_match_button.pack(side="left", padx=5)

        # Right pane: Reconciled transactions
        right_frame = ttk.Frame(self.paned_window)
        self.paned_window.add(right_frame, weight=1)

        ttk.Label(right_frame, text="Reconciled Transactions", font=("Segoe UI", 12, "bold")).pack(fill="x", pady=5)

        # Reconciled transactions treeview
        reconciled_frame = ttk.Frame(right_frame)
        reconciled_frame.pack(fill="both", expand=True)

        self.reconciled_tree = ttk.Treeview(reconciled_frame, columns=columns, show="headings", height=10, selectmode="extended")

        # Define headings
        self.reconciled_tree.heading("id", text="ID")
        self.reconciled_tree.heading("date", text="Date")
        self.reconciled_tree.heading("description", text="Description")
        self.reconciled_tree.heading("amount", text="Amount")
        self.reconciled_tree.heading("type", text="Type")

        # Define columns
        self.reconciled_tree.column("id", width=50, stretch=False)
        self.reconciled_tree.column("date", width=100)
        self.reconciled_tree.column("description", width=200)
        self.reconciled_tree.column("amount", width=100, anchor="e")
        self.reconciled_tree.column("type", width=100)

        # Add scrollbars
        scrollbar_y2 = ttk.Scrollbar(reconciled_frame, orient="vertical", command=self.reconciled_tree.yview)
        scrollbar_x2 = ttk.Scrollbar(reconciled_frame, orient="horizontal", command=self.reconciled_tree.xview)
        self.reconciled_tree.configure(yscrollcommand=scrollbar_y2.set, xscrollcommand=scrollbar_x2.set)

        # Pack scrollbars and treeview
        scrollbar_y2.pack(side="right", fill="y")
        scrollbar_x2.pack(side="bottom", fill="x")
        self.reconciled_tree.pack(fill="both", expand=True)

        # Configure row colors
        self.reconciled_tree.tag_configure("income", foreground="green")
        self.reconciled_tree.tag_configure("expense", foreground="red")

        # Add buttons for reconciliation actions
        button_frame2 = ttk.Frame(right_frame)
        button_frame2.pack(fill="x", pady=5)

        self.unmark_button = ttk.Button(button_frame2, text="Unmark as Reconciled", command=self.unmark_as_reconciled, state="disabled")
        self.unmark_button.pack(side="left", padx=5)

        # Summary frame
        self.summary_frame = ttk.Labelframe(main_frame, text="Reconciliation Summary", padding=10)
        self.summary_frame.pack(fill="x", pady=(0, 10))

        # Create a grid for the summary information
        summary_grid = ttk.Frame(self.summary_frame)
        summary_grid.pack(fill="x", padx=10, pady=5)

        # Statement balance
        ttk.Label(summary_grid, text="Statement Balance:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.statement_balance_var = tk.StringVar(value="$0.00")
        ttk.Label(summary_grid, textvariable=self.statement_balance_var).grid(row=0, column=1, sticky="e", padx=5, pady=2)

        # Book balance
        ttk.Label(summary_grid, text="Book Balance:", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.book_balance_var = tk.StringVar(value="$0.00")
        ttk.Label(summary_grid, textvariable=self.book_balance_var).grid(row=1, column=1, sticky="e", padx=5, pady=2)

        # Reconciled total
        ttk.Label(summary_grid, text="Reconciled Total:", font=("Segoe UI", 10, "bold")).grid(row=0, column=2, sticky="w", padx=5, pady=2)
        self.reconciled_total_var = tk.StringVar(value="$0.00")
        ttk.Label(summary_grid, textvariable=self.reconciled_total_var).grid(row=0, column=3, sticky="e", padx=5, pady=2)

        # Difference
        ttk.Label(summary_grid, text="Difference:", font=("Segoe UI", 10, "bold")).grid(row=1, column=2, sticky="w", padx=5, pady=2)
        self.difference_var = tk.StringVar(value="$0.00")
        self.difference_label = ttk.Label(summary_grid, textvariable=self.difference_var, foreground="red")
        self.difference_label.grid(row=1, column=3, sticky="e", padx=5, pady=2)

        # Configure grid weights
        summary_grid.columnconfigure(0, weight=1)
        summary_grid.columnconfigure(1, weight=1)
        summary_grid.columnconfigure(2, weight=1)
        summary_grid.columnconfigure(3, weight=1)

        # Status bar
        self.status_var = tk.StringVar(value="Select an account to begin reconciliation")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(10, 0))

        # Disable workspace initially
        self.enable_workspace(False)

    def on_account_selected(self, event):
        """Handle account selection"""
        account_name = self.account_var.get()
        if account_name:
            self.selected_account_id = self.account_map.get(account_name)
            self.selected_account_name = account_name

            # Get account balance
            account = self.account_model.get_account(self.selected_account_id)
            if account:
                self.book_balance_var.set(f"${account['current_balance']:.2f}")

                # Update status
                self.status_var.set(f"Selected account: {account_name} (Balance: ${account['current_balance']:.2f})")

                # Enable start button
                self.start_button.configure(state="normal")
            else:
                self.status_var.set(f"Error: Could not get account details for {account_name}")
                self.start_button.configure(state="disabled")
        else:
            self.selected_account_id = None
            self.selected_account_name = None
            self.book_balance_var.set("$0.00")
            self.status_var.set("Select an account to begin reconciliation")
            self.start_button.configure(state="disabled")

    def start_reconciliation(self):
        """Start the reconciliation process"""
        if not self.selected_account_id:
            messagebox.showerror("Error", "Please select an account to reconcile")
            return

        # Validate statement balance
        try:
            balance_str = self.balance_var.get().strip()
            if not balance_str:
                messagebox.showerror("Error", "Please enter the statement ending balance")
                return

            # Remove currency symbol if present
            if balance_str.startswith("$"):
                balance_str = balance_str[1:]

            self.statement_balance = float(balance_str)
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid statement balance")
            return

        # Get statement date
        self.statement_date = self.date_picker.get_date()
        if not self.statement_date:
            messagebox.showerror("Error", "Please enter a valid statement date")
            return

        # Update statement balance display
        self.statement_balance_var.set(f"${self.statement_balance:.2f}")

        # Load unreconciled transactions
        self.load_unreconciled_transactions()

        # Enable workspace
        self.enable_workspace(True)

        # Disable account selection and start button
        self.account_var.set(self.selected_account_name)
        self.start_button.configure(state="disabled")
        self.finish_button.configure(state="normal")
        self.cancel_button.configure(state="normal")

        # Set session active
        self.session_active = True

        # Update status
        self.status_var.set(f"Reconciliation session started for {self.selected_account_name}")

        # Update summary
        self.update_summary()

    def finish_reconciliation(self):
        """Finish the reconciliation process"""
        if not self.session_active:
            return

        # Check if reconciliation is balanced
        difference = self.get_difference()
        if abs(difference) > 0.01:  # Allow for small rounding errors
            if not messagebox.askyesno("Warning", f"The reconciliation is not balanced. There is a difference of ${difference:.2f}. Do you want to continue anyway?"):
                return

        # Create a reconciliation record
        try:
            # Begin transaction
            self.transaction_manager.begin_transaction()

            # Get reconciled transactions
            reconciled_transactions = []
            for item in self.reconciled_tree.get_children():
                transaction_id = self.reconciled_tree.item(item, "values")[0]
                reconciled_transactions.append(transaction_id)

            # Mark all transactions in the reconciled tree as reconciled
            for transaction_id in reconciled_transactions:
                self.transaction_manager.mark_as_reconciled(transaction_id, 1)

            # Create reconciliation record in the database
            self.create_reconciliation_record()

            # Commit transaction
            self.transaction_manager.commit_transaction()

            # Generate reconciliation report
            self.generate_reconciliation_report()

            # Reset the workspace
            self.reset_workspace()

            # Update status
            self.status_var.set(f"Reconciliation completed for {self.selected_account_name}")

            # Show success message
            messagebox.showinfo("Success", f"Reconciliation completed for {self.selected_account_name}")

        except Exception as e:
            # Rollback transaction
            self.transaction_manager.rollback_transaction()

            # Show error message
            messagebox.showerror("Error", f"Failed to complete reconciliation: {str(e)}")
            self.status_var.set("Error completing reconciliation")

    def cancel_reconciliation(self):
        """Cancel the reconciliation process"""
        if not self.session_active:
            return

        # Confirm cancellation
        if not messagebox.askyesno("Confirm", "Are you sure you want to cancel the reconciliation? All progress will be lost."):
            return

        # Reset the workspace
        self.reset_workspace()

        # Update status
        self.status_var.set("Reconciliation cancelled")

    def reset_workspace(self):
        """Reset the reconciliation workspace"""
        # Clear trees
        for item in self.unreconciled_tree.get_children():
            self.unreconciled_tree.delete(item)

        for item in self.reconciled_tree.get_children():
            self.reconciled_tree.delete(item)

        # Reset variables
        self.statement_balance = 0.0
        self.statement_date = datetime.date.today()
        self.session_active = False

        # Reset displays
        self.statement_balance_var.set("$0.00")
        self.reconciled_total_var.set("$0.00")
        self.difference_var.set("$0.00")

        # Reset date picker
        self.date_picker.set_date(datetime.date.today())

        # Reset balance entry
        self.balance_var.set("")

        # Enable account selection and start button
        self.start_button.configure(state="normal")
        self.finish_button.configure(state="disabled")
        self.cancel_button.configure(state="disabled")

        # Disable workspace
        self.enable_workspace(False)

    def load_unreconciled_transactions(self):
        """Load unreconciled transactions for the selected account"""
        # Clear existing items
        for item in self.unreconciled_tree.get_children():
            self.unreconciled_tree.delete(item)

        try:
            # Get unreconciled transactions
            transactions = self.transaction_manager.get_unreconciled_transactions(self.selected_account_id)

            # Add to treeview
            for transaction in transactions:
                # Format amount with currency symbol
                amount = f"${transaction['amount']:.2f}"

                # Determine transaction type
                transaction_type = transaction.get('type', '')

                # Insert into treeview
                self.unreconciled_tree.insert(
                    "", "end",
                    values=(
                        transaction['id'],
                        transaction['date'],
                        transaction['description'],
                        amount,
                        transaction_type
                    ),
                    tags=(transaction_type,)
                )

            # Update status
            self.status_var.set(f"Loaded {len(transactions)} unreconciled transactions")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load unreconciled transactions: {str(e)}")
            self.status_var.set("Error loading unreconciled transactions")

    def mark_as_reconciled(self):
        """Mark selected transactions as reconciled"""
        # Get selected items
        selected = self.unreconciled_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select transactions to mark as reconciled")
            return

        # Move selected items to reconciled tree
        for item in selected:
            # Get transaction data
            values = self.unreconciled_tree.item(item, "values")
            tags = self.unreconciled_tree.item(item, "tags")

            # Add to reconciled tree
            self.reconciled_tree.insert(
                "", "end",
                values=values,
                tags=tags
            )

            # Remove from unreconciled tree
            self.unreconciled_tree.delete(item)

        # Update summary
        self.update_summary()

        # Update status
        self.status_var.set(f"Marked {len(selected)} transactions as reconciled")

        # Enable finish button if reconciliation is balanced
        difference = self.get_difference()
        if abs(difference) < 0.01:  # Balanced (allow for small rounding errors)
            self.finish_button.configure(state="normal")
            self.status_var.set("Reconciliation is balanced! You can now finish the reconciliation.")

    def unmark_as_reconciled(self):
        """Unmark selected transactions as reconciled"""
        # Get selected items
        selected = self.reconciled_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select transactions to unmark as reconciled")
            return

        # Move selected items to unreconciled tree
        for item in selected:
            # Get transaction data
            values = self.reconciled_tree.item(item, "values")
            tags = self.reconciled_tree.item(item, "tags")

            # Add to unreconciled tree
            self.unreconciled_tree.insert(
                "", "end",
                values=values,
                tags=tags
            )

            # Remove from reconciled tree
            self.reconciled_tree.delete(item)

        # Update summary
        self.update_summary()

        # Update status
        self.status_var.set(f"Unmarked {len(selected)} transactions as reconciled")

    def auto_match(self):
        """Automatically match transactions based on amount and date"""
        if not self.session_active:
            return

        # Get all unreconciled transactions
        unreconciled_items = self.unreconciled_tree.get_children()
        if not unreconciled_items:
            messagebox.showinfo("Info", "No unreconciled transactions to match")
            return

        # Get transaction data
        unreconciled_transactions = []
        for item in unreconciled_items:
            values = self.unreconciled_tree.item(item, "values")
            transaction_id = values[0]
            date = values[1]
            amount_str = values[3]
            transaction_type = values[4]

            # Remove currency symbol
            if amount_str.startswith("$"):
                amount_str = amount_str[1:]

            amount = float(amount_str)

            unreconciled_transactions.append({
                "item": item,
                "id": transaction_id,
                "date": date,
                "amount": amount,
                "type": transaction_type,
                "values": values,
                "tags": self.unreconciled_tree.item(item, "tags")
            })

        # Group transactions by amount
        amount_groups = {}
        for transaction in unreconciled_transactions:
            amount = transaction["amount"]
            if amount not in amount_groups:
                amount_groups[amount] = []
            amount_groups[amount].append(transaction)

        # Find matching pairs (same amount, opposite types)
        matched_items = []
        for amount, transactions in amount_groups.items():
            # Skip if only one transaction with this amount
            if len(transactions) < 2:
                continue

            # Group by type
            income_transactions = [t for t in transactions if t["type"] == "income"]
            expense_transactions = [t for t in transactions if t["type"] == "expense"]

            # Match income and expense transactions with the same amount
            for income in income_transactions:
                for expense in expense_transactions:
                    # Check if dates are close (within 3 days)
                    income_date = datetime.datetime.strptime(income["date"], "%Y-%m-%d").date()
                    expense_date = datetime.datetime.strptime(expense["date"], "%Y-%m-%d").date()
                    date_diff = abs((income_date - expense_date).days)

                    if date_diff <= 3:  # Within 3 days
                        matched_items.append(income["item"])
                        matched_items.append(expense["item"])
                        break
                else:
                    continue
                break

        # If no matches found by date, try matching just by amount
        if not matched_items:
            for amount, transactions in amount_groups.items():
                # Skip if only one transaction with this amount
                if len(transactions) < 2:
                    continue

                # Group by type
                income_transactions = [t for t in transactions if t["type"] == "income"]
                expense_transactions = [t for t in transactions if t["type"] == "expense"]

                # Match one income and one expense transaction with the same amount
                if income_transactions and expense_transactions:
                    matched_items.append(income_transactions[0]["item"])
                    matched_items.append(expense_transactions[0]["item"])

        # Mark matched items as reconciled
        if matched_items:
            # Select matched items
            self.unreconciled_tree.selection_set(matched_items)

            # Mark as reconciled
            self.mark_as_reconciled()

            # Show success message
            messagebox.showinfo("Auto-Match", f"Successfully matched {len(matched_items)} transactions")
        else:
            messagebox.showinfo("Auto-Match", "No matching transactions found")

    def update_summary(self):
        """Update the reconciliation summary"""
        # Calculate reconciled total
        reconciled_total = 0.0
        for item in self.reconciled_tree.get_children():
            # Get amount and type
            amount_str = self.reconciled_tree.item(item, "values")[3]
            transaction_type = self.reconciled_tree.item(item, "values")[4]

            # Remove currency symbol
            if amount_str.startswith("$"):
                amount_str = amount_str[1:]

            amount = float(amount_str)

            # Add or subtract based on type
            if transaction_type == "income":
                reconciled_total += amount
            elif transaction_type == "expense":
                reconciled_total -= amount

        # Update reconciled total
        self.reconciled_total_var.set(f"${reconciled_total:.2f}")

        # Calculate difference
        difference = self.get_difference()

        # Update difference
        self.difference_var.set(f"${difference:.2f}")

        # Update difference color
        if abs(difference) < 0.01:  # Balanced (allow for small rounding errors)
            self.difference_label.configure(foreground="green")
        else:
            self.difference_label.configure(foreground="red")

    def get_difference(self):
        """Calculate the difference between statement balance and reconciled total"""
        # Get statement balance
        statement_balance = self.statement_balance

        # Get book balance
        book_balance_str = self.book_balance_var.get()
        if book_balance_str.startswith("$"):
            book_balance_str = book_balance_str[1:]
        book_balance = float(book_balance_str)

        # Get reconciled total
        reconciled_total_str = self.reconciled_total_var.get()
        if reconciled_total_str.startswith("$"):
            reconciled_total_str = reconciled_total_str[1:]
        reconciled_total = float(reconciled_total_str)

        # Calculate difference
        return statement_balance - (book_balance + reconciled_total)

    def enable_workspace(self, enabled):
        """Enable or disable the reconciliation workspace"""
        state = "normal" if enabled else "disabled"

        # Enable/disable buttons
        self.mark_button.configure(state=state)
        self.unmark_button.configure(state=state)
        self.auto_match_button.configure(state=state)

    def create_reconciliation_record(self):
        """Create a reconciliation record in the database"""
        # Connect to database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Create reconciliation_history table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reconciliation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER NOT NULL,
                    statement_date TEXT NOT NULL,
                    statement_balance REAL NOT NULL,
                    book_balance REAL NOT NULL,
                    reconciled_total REAL NOT NULL,
                    difference REAL NOT NULL,
                    created_date TEXT NOT NULL,
                    FOREIGN KEY (account_id) REFERENCES accounts(id)
                )
            """)

            # Get current values
            statement_balance = self.statement_balance

            book_balance_str = self.book_balance_var.get()
            if book_balance_str.startswith("$"):
                book_balance_str = book_balance_str[1:]
            book_balance = float(book_balance_str)

            reconciled_total_str = self.reconciled_total_var.get()
            if reconciled_total_str.startswith("$"):
                reconciled_total_str = reconciled_total_str[1:]
            reconciled_total = float(reconciled_total_str)

            difference = self.get_difference()

            # Insert reconciliation record
            cursor.execute("""
                INSERT INTO reconciliation_history (
                    account_id, statement_date, statement_balance, book_balance,
                    reconciled_total, difference, created_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                self.selected_account_id,
                self.statement_date.strftime("%Y-%m-%d"),
                statement_balance,
                book_balance,
                reconciled_total,
                difference,
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            # Commit changes
            conn.commit()

        except Exception as e:
            # Rollback changes
            conn.rollback()
            raise e

        finally:
            # Close connection
            conn.close()

    def generate_reconciliation_report(self):
        """Generate a reconciliation report"""
        # Create report directory if it doesn't exist
        import os
        reports_dir = os.path.join(os.path.dirname(self.db_path), "reports")
        if not os.path.exists(reports_dir):
            os.makedirs(reports_dir)

        # Generate report filename
        report_filename = f"reconciliation_{self.selected_account_name}_{self.statement_date.strftime('%Y%m%d')}.txt"
        report_path = os.path.join(reports_dir, report_filename)

        # Get reconciled transactions
        reconciled_transactions = []
        for item in self.reconciled_tree.get_children():
            values = self.reconciled_tree.item(item, "values")
            transaction_id = values[0]
            date = values[1]
            description = values[2]
            amount_str = values[3]
            transaction_type = values[4]

            # Remove currency symbol
            if amount_str.startswith("$"):
                amount_str = amount_str[1:]

            amount = float(amount_str)

            reconciled_transactions.append({
                "id": transaction_id,
                "date": date,
                "description": description,
                "amount": amount,
                "type": transaction_type
            })

        # Get summary values
        statement_balance = self.statement_balance

        book_balance_str = self.book_balance_var.get()
        if book_balance_str.startswith("$"):
            book_balance_str = book_balance_str[1:]
        book_balance = float(book_balance_str)

        reconciled_total_str = self.reconciled_total_var.get()
        if reconciled_total_str.startswith("$"):
            reconciled_total_str = reconciled_total_str[1:]
        reconciled_total = float(reconciled_total_str)

        difference = self.get_difference()

        # Generate report content
        report_content = f"Reconciliation Report for {self.selected_account_name}\n"
        report_content += f"Statement Date: {self.statement_date.strftime('%Y-%m-%d')}\n"
        report_content += f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        report_content += "Summary:\n"
        report_content += f"Statement Balance: ${statement_balance:.2f}\n"
        report_content += f"Book Balance: ${book_balance:.2f}\n"
        report_content += f"Reconciled Total: ${reconciled_total:.2f}\n"
        report_content += f"Difference: ${difference:.2f}\n\n"

        report_content += "Reconciled Transactions:\n"
        report_content += "-" * 80 + "\n"
        report_content += f"{'ID':<10} {'Date':<12} {'Type':<10} {'Amount':<12} {'Description':<30}\n"
        report_content += "-" * 80 + "\n"

        for transaction in reconciled_transactions:
            report_content += f"{transaction['id']:<10} {transaction['date']:<12} {transaction['type']:<10} ${transaction['amount']:<10.2f} {transaction['description'][:30]:<30}\n"

        report_content += "-" * 80 + "\n\n"

        # Write report to file
        with open(report_path, "w") as f:
            f.write(report_content)

        # Show success message
        messagebox.showinfo("Report Generated", f"Reconciliation report saved to:\n{report_path}")
