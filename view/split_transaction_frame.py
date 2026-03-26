import logging
import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

logger = logging.getLogger(__name__)

from model.account import Account
from model.split_transaction import SplitTransaction
# Old import removed - using SimpleSplitDialog instead


class SplitTransactionFrame(ttk.Frame):
    """
    Frame for managing split transactions
    """

    def __init__(self, parent, db_path, user_role="admin", close_callback=None):
        super().__init__(parent)
        self.db_path = db_path
        self.user_role = user_role
        self.parent = parent
        self.close_callback = close_callback

        # Initialize models
        self.split_transaction_model = SplitTransaction(db_path)
        self.account_model = Account(db_path)

        # Data storage
        self.accounts = {}
        self.current_splits = []

        # UI variables
        self.account_filter_var = tk.StringVar()
        self.date_from_var = tk.StringVar()
        self.date_to_var = tk.StringVar()
        self.search_var = tk.StringVar()

        # Create widgets
        self.create_widgets()
        self.load_accounts()
        self.load_split_transactions()

        # F1 help binding
        self.bind("<F1>", lambda e: self._show_help())

    def _show_help(self):
        """Show context-sensitive help for split transactions"""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="split_transaction")
        except Exception:
            pass

    def create_widgets(self):
        """Create the main UI widgets"""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header frame with title and close button
        header_frame = ttk.Frame(self)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header_frame.grid_columnconfigure(0, weight=1)

        title_label = ttk.Label(header_frame, text="Split Transaction Management",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.grid(row=0, column=0, sticky="w")

        # Close button
        if self.close_callback:
            close_btn = ttk.Button(header_frame, text="Close",
                                   command=self.close_callback, bootstyle=DANGER)
            close_btn.grid(row=0, column=1, sticky="e")

        # Filters frame
        filters_frame = ttk.Labelframe(self, text="Filters", padding=10)
        filters_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        filters_frame.grid_columnconfigure(1, weight=1)
        filters_frame.grid_columnconfigure(3, weight=1)
        filters_frame.grid_columnconfigure(5, weight=1)

        # Account filter
        ttk.Label(filters_frame, text="Account:").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.account_filter_combo = ttk.Combobox(filters_frame, textvariable=self.account_filter_var,
                                                 state="readonly", width=20)
        self.account_filter_combo.grid(row=0, column=1, sticky="ew", padx=(0, 10))

        # Date range filters
        ttk.Label(filters_frame, text="From:").grid(row=0, column=2, sticky="w", padx=(0, 5))
        self.date_from_entry = ttk.Entry(filters_frame, width=12)
        self.date_from_entry.grid(row=0, column=3, sticky="ew", padx=(0, 10))
        self.date_from_entry.insert(0, "YYYY-MM-DD")

        ttk.Label(filters_frame, text="To:").grid(row=0, column=4, sticky="w", padx=(0, 5))
        self.date_to_entry = ttk.Entry(filters_frame, width=12)
        self.date_to_entry.grid(row=0, column=5, sticky="ew", padx=(0, 10))
        self.date_to_entry.insert(0, "YYYY-MM-DD")

        # Search and filter buttons
        search_frame = ttk.Frame(filters_frame)
        search_frame.grid(row=0, column=6, sticky="ew", padx=(10, 0))

        ttk.Label(search_frame, text="Search:").pack(side="left", padx=(0, 5))
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=15)
        search_entry.pack(side="left", padx=(0, 5))

        filter_btn = ttk.Button(search_frame, text="Filter", command=self.apply_filters,
                                bootstyle=INFO, width=8)
        filter_btn.pack(side="left", padx=(0, 5))

        clear_btn = ttk.Button(search_frame, text="Clear", command=self.clear_filters,
                               bootstyle=SECONDARY, width=8)
        clear_btn.pack(side="left")

        # Main content frame
        content_frame = ttk.Frame(self)
        content_frame.grid(row=2, column=0, sticky="nsew")
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_rowconfigure(1, weight=1)

        # Action buttons
        action_frame = ttk.Frame(content_frame)
        action_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        new_split_btn = ttk.Button(action_frame, text="New Split Transaction",
                                   command=self.create_new_split, bootstyle=SUCCESS)
        new_split_btn.pack(side="left", padx=(0, 10))

        edit_split_btn = ttk.Button(action_frame, text="Edit Split",
                                    command=self.edit_selected_split, bootstyle=PRIMARY)
        edit_split_btn.pack(side="left", padx=(0, 10))

        delete_split_btn = ttk.Button(action_frame, text="Delete Split",
                                      command=self.delete_selected_split, bootstyle=DANGER)
        delete_split_btn.pack(side="left", padx=(0, 10))

        view_details_btn = ttk.Button(action_frame, text="View Details",
                                      command=self.view_split_details, bootstyle=INFO)
        view_details_btn.pack(side="left", padx=(0, 10))

        # Calculator button
        calc_btn = ttk.Button(action_frame, text="Calculator",
                              command=self.open_calculator, bootstyle=WARNING)
        calc_btn.pack(side="left", padx=(0, 10))

        # Split transactions table view button
        table_btn = ttk.Button(action_frame, text="Split Transactions Table",
                               command=self.view_split_transactions_table, bootstyle=INFO)
        table_btn.pack(side="left", padx=(0, 10))

        # Refresh button on the right
        refresh_btn = ttk.Button(action_frame, text="Refresh",
                                 command=self.load_split_transactions, bootstyle=SECONDARY)
        refresh_btn.pack(side="right")

        # Split transactions list
        list_frame = ttk.Labelframe(content_frame, text="Split Transactions", padding=10)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        # Treeview for split transactions
        columns = ("id", "date", "description", "total_amount", "account", "type", "lines", "created_date")
        self.splits_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)

        # Configure columns
        self.splits_tree.heading("id", text="ID")
        self.splits_tree.heading("date", text="Date")
        self.splits_tree.heading("description", text="Description")
        self.splits_tree.heading("total_amount", text="Total Amount")
        self.splits_tree.heading("account", text="Account")
        self.splits_tree.heading("type", text="Type")
        self.splits_tree.heading("lines", text="Split Lines")
        self.splits_tree.heading("created_date", text="Created")

        self.splits_tree.column("id", width=50, stretch=False)
        self.splits_tree.column("date", width=90, stretch=False)
        self.splits_tree.column("description", width=200, stretch=True)
        self.splits_tree.column("total_amount", width=100, stretch=False)
        self.splits_tree.column("account", width=120, stretch=True)
        self.splits_tree.column("type", width=70, stretch=False)
        self.splits_tree.column("lines", width=60, stretch=False)
        self.splits_tree.column("created_date", width=100, stretch=False)

        # Alternating row colors
        self.splits_tree.tag_configure("oddrow", background="#f9f9f9")
        self.splits_tree.tag_configure("evenrow", background="#ffffff")

        self.splits_tree.grid(row=0, column=0, sticky="nsew")

        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.splits_tree.yview)
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.splits_tree.configure(yscrollcommand=v_scrollbar.set)

        h_scrollbar = ttk.Scrollbar(list_frame, orient="horizontal", command=self.splits_tree.xview)
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        self.splits_tree.configure(xscrollcommand=h_scrollbar.set)

        # Bind double-click to view details
        self.splits_tree.bind("<Double-1>", lambda e: self.view_split_details())

        # Status bar
        status_frame = ttk.Frame(content_frame)
        status_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        self.status_var = tk.StringVar()
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side="left")

        # Summary on the right
        self.summary_var = tk.StringVar()
        summary_label = ttk.Label(status_frame, textvariable=self.summary_var, font=("TkDefaultFont", 9, "bold"))
        summary_label.pack(side="right")

    def load_accounts(self):
        """Load available accounts"""
        try:
            accounts = self.account_model.get_all_accounts()
            self.accounts = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}

            account_names = ["All Accounts"] + list(self.accounts.keys())
            self.account_filter_combo.configure(values=account_names)
            self.account_filter_var.set("All Accounts")

        except Exception as e:
            logger.exception("Failed to load accounts")

            messagebox.showerror("Error", "Could not load accounts. Please try again.")

    def load_split_transactions(self):
        """Load split transactions with current filters"""
        try:
            # Get filter values
            account_id = None
            if self.account_filter_var.get() != "All Accounts":
                account_id = self.accounts.get(self.account_filter_var.get())

            start_date = None
            end_date = None

            try:
                if hasattr(self, 'date_from_entry'):
                    from_date = self.date_from_entry.get().strip()
                    if from_date and from_date != "YYYY-MM-DD":
                        start_date = from_date
                if hasattr(self, 'date_to_entry'):
                    to_date = self.date_to_entry.get().strip()
                    if to_date and to_date != "YYYY-MM-DD":
                        end_date = to_date
            except Exception:
                pass

            # Load split transactions
            self.current_splits = self.split_transaction_model.get_all_split_transactions(
                account_id=account_id, start_date=start_date, end_date=end_date
            )

            # Apply search filter
            search_term = self.search_var.get().lower()
            if search_term:
                self.current_splits = [
                    split for split in self.current_splits
                    if search_term in split['description'].lower() or
                    search_term in str(split['total_amount']) or
                    search_term in split.get('account_name', '').lower()
                ]

            # Clear existing items
            for item in self.splits_tree.get_children():
                self.splits_tree.delete(item)

            # Populate treeview
            total_amount = 0
            for i, split in enumerate(self.current_splits):
                total_amount += split['total_amount']

                # Format created date
                created_date = split.get('created_date', '')
                if created_date:
                    try:
                        dt = datetime.strptime(created_date, '%Y-%m-%d %H:%M:%S')
                        created_date = dt.strftime('%Y-%m-%d %H:%M')
                    except Exception:
                        pass

                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.splits_tree.insert("", "end", values=(
                    split['id'],
                    split['date'],
                    split['description'][:50] + "..." if len(split['description']) > 50 else split['description'],
                    f"${split['total_amount']:.2f}",
                    split.get('account_name', ''),
                    split['type'].title(),
                    split.get('line_count', 0),
                    created_date
                ), tags=(row_tag,))

            # Update status and summary
            self.status_var.set(f"Loaded {len(self.current_splits)} split transactions")
            self.summary_var.set(f"Total Amount: ${total_amount:.2f}")

        except Exception as e:
            logger.exception("Failed to load split transactions")

            messagebox.showerror("Error", "Could not load split transaction details. Please try again.")
            self.status_var.set("Error loading split transactions")

    def apply_filters(self):
        """Apply current filters"""
        self.load_split_transactions()

    def clear_filters(self):
        """Clear all filters"""
        self.account_filter_var.set("All Accounts")
        self.search_var.set("")

        # Clear date filters
        try:
            self.date_from_entry.delete(0, tk.END)
            self.date_from_entry.insert(0, "YYYY-MM-DD")
            self.date_to_entry.delete(0, tk.END)
            self.date_to_entry.insert(0, "YYYY-MM-DD")
        except Exception:
            pass

        self.load_split_transactions()

    def create_new_split(self):
        """Create a new split transaction"""
        from view.simple_split_dialog import SimpleSplitDialog
        dialog = SimpleSplitDialog(
            parent=self,
            db_path=self.db_path,
            callback=self.load_split_transactions
        )

    def edit_selected_split(self):
        """Edit the selected split transaction"""
        selection = self.splits_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a split transaction to edit")
            return

        split_id = self.splits_tree.item(selection[0], "values")[0]

        try:
            from view.simple_split_dialog import SimpleSplitDialog
            dialog = SimpleSplitDialog(
                parent=self,
                db_path=self.db_path,
                split_transaction_id=int(split_id),
                callback=self.load_split_transactions
            )

        except Exception as e:
            logger.exception("Failed to edit split transactio")

            messagebox.showerror("Error", "Could not edit split transaction. Please try again.")

    def delete_selected_split(self):
        """Delete the selected split transaction"""
        selection = self.splits_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a split transaction to delete")
            return

        split_id = self.splits_tree.item(selection[0], "values")[0]
        description = self.splits_tree.item(selection[0], "values")[2]

        from model.application_settings import SettingsManager
        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Delete",
                                   f"Are you sure you want to delete the split transaction '{description}'?\n\n"
                                   f"This action cannot be undone."):
            return

        try:
            success = self.split_transaction_model.delete_split_transaction(int(split_id))
            if success:
                messagebox.showinfo("Success", "Split transaction deleted successfully")
                self.load_split_transactions()
            else:
                messagebox.showerror("Error", "Failed to delete split transaction")

        except Exception as e:
            logger.exception("Failed to delete split transactio")

            messagebox.showerror("Error", "Could not delete split transaction. Please try again.")

    def view_split_details(self):
        """View details of the selected split transaction"""
        selection = self.splits_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a split transaction to view")
            return

        split_id = self.splits_tree.item(selection[0], "values")[0]

        try:
            split_data = self.split_transaction_model.get_split_transaction(int(split_id))
            if not split_data:
                messagebox.showerror("Error", "Split transaction not found")
                return

            # Create enhanced details dialog
            details_dialog = tk.Toplevel(self)
            details_dialog.title(f"Split Transaction Details - ID {split_id}")
            details_dialog.geometry("800x700")
            details_dialog.minsize(600, 400)
            details_dialog.transient(self)
            details_dialog.grab_set()

            def _close_details():
                self.focus_set()
                details_dialog.destroy()

            details_dialog.protocol("WM_DELETE_WINDOW", _close_details)
            details_dialog.bind("<Escape>", lambda e: _close_details())

            main_frame = ttk.Frame(details_dialog, padding=20)
            main_frame.pack(fill="both", expand=True)

            # Header with title and close button
            header_frame = ttk.Frame(main_frame)
            header_frame.pack(fill="x", pady=(0, 15))

            ttk.Label(header_frame, text=f"Split Transaction Details - ID {split_id}",
                      font=("TkDefaultFont", 14, "bold")).pack(side="left")

            close_btn = ttk.Button(header_frame, text="Close",
                                   command=_close_details, bootstyle=DANGER)
            close_btn.pack(side="right")

            # Transaction details in a modern layout
            details_frame = ttk.Labelframe(main_frame, text="Transaction Information", padding=15)
            details_frame.pack(fill="x", pady=(0, 15))

            # Create a grid layout for details
            details_grid = ttk.Frame(details_frame)
            details_grid.pack(fill="x")

            # Row 1
            ttk.Label(
                details_grid, text="ID:", font=(
                    "TkDefaultFont", 10, "bold")).grid(
                row=0, column=0, sticky="w", padx=(
                    0, 10), pady=2)
            ttk.Label(details_grid, text=str(split_data['id'])).grid(row=0, column=1, sticky="w", padx=(0, 30), pady=2)

            ttk.Label(
                details_grid, text="Date:", font=(
                    "TkDefaultFont", 10, "bold")).grid(
                row=0, column=2, sticky="w", padx=(
                    0, 10), pady=2)
            ttk.Label(details_grid, text=split_data['date']).grid(row=0, column=3, sticky="w", pady=2)

            # Row 2
            ttk.Label(
                details_grid,
                text="Total Amount:",
                font=(
                    "TkDefaultFont",
                    10,
                    "bold")).grid(
                row=1,
                column=0,
                sticky="w",
                padx=(
                    0,
                    10),
                pady=2)
            ttk.Label(details_grid, text=f"${split_data['total_amount']:.2f}",
                      font=("TkDefaultFont", 10, "bold"), foreground="green").grid(row=1, column=1, sticky="w", padx=(0, 30), pady=2)

            ttk.Label(
                details_grid, text="Type:", font=(
                    "TkDefaultFont", 10, "bold")).grid(
                row=1, column=2, sticky="w", padx=(
                    0, 10), pady=2)
            ttk.Label(details_grid, text=split_data['type'].title()).grid(row=1, column=3, sticky="w", pady=2)

            # Row 3
            ttk.Label(
                details_grid,
                text="Account:",
                font=(
                    "TkDefaultFont",
                    10,
                    "bold")).grid(
                row=2,
                column=0,
                sticky="w",
                padx=(
                    0,
                    10),
                pady=2)
            ttk.Label(details_grid, text=split_data.get('account_name', 'N/A')
                      ).grid(row=2, column=1, sticky="w", padx=(0, 30), pady=2)

            ttk.Label(
                details_grid,
                text="Created:",
                font=(
                    "TkDefaultFont",
                    10,
                    "bold")).grid(
                row=2,
                column=2,
                sticky="w",
                padx=(
                    0,
                    10),
                pady=2)
            ttk.Label(details_grid, text=split_data.get('created_date', 'N/A')
                      ).grid(row=2, column=3, sticky="w", pady=2)

            # Description (full width)
            ttk.Label(
                details_grid, text="Description:", font=(
                    "TkDefaultFont", 10, "bold")).grid(
                row=3, column=0, sticky="w", padx=(
                    0, 10), pady=(
                    10, 2))
            desc_label = ttk.Label(details_grid, text=split_data['description'], wraplength=600)
            desc_label.grid(row=3, column=1, columnspan=3, sticky="w", pady=(10, 2))

            # Split lines with enhanced display
            lines_frame = ttk.Labelframe(main_frame, text="Split Lines Details", padding=15)
            lines_frame.pack(fill="both", expand=True, pady=(0, 15))

            # Treeview for lines with modern styling
            lines_columns = ("category", "amount", "percentage", "type", "description")
            lines_tree = ttk.Treeview(lines_frame, columns=lines_columns, show="headings",
                                      height=8, style="Modern.Treeview")

            # Configure headers
            lines_tree.heading("category", text="Category", anchor="w")
            lines_tree.heading("amount", text="Amount", anchor="e")
            lines_tree.heading("percentage", text="Percentage", anchor="e")
            lines_tree.heading("type", text="Type", anchor="center")
            lines_tree.heading("description", text="Description", anchor="w")

            # Configure columns
            lines_tree.column("category", width=180, anchor="w", stretch=True)
            lines_tree.column("amount", width=120, anchor="e", stretch=False)
            lines_tree.column("percentage", width=100, anchor="e", stretch=False)
            lines_tree.column("type", width=100, anchor="center", stretch=False)
            lines_tree.column("description", width=250, anchor="w", stretch=True)

            # Add scrollbar
            lines_scrollbar = ttk.Scrollbar(lines_frame, orient="vertical", command=lines_tree.yview)
            lines_tree.configure(yscrollcommand=lines_scrollbar.set)

            # Pack tree and scrollbar
            lines_tree.pack(side="left", fill="both", expand=True)
            lines_scrollbar.pack(side="right", fill="y")

            # Populate lines with enhanced formatting
            total_amount = 0
            for i, line in enumerate(split_data.get('lines', [])):
                amount = float(line.get('amount', 0))
                total_amount += amount

                # Determine type based on amount (you might want to store this in the model)
                line_type = "Income" if amount > 0 else "Expense"

                # Row styling
                row_tag = "income" if amount > 0 else "expense"
                if i % 2 == 1:
                    row_tag = f"{row_tag}_alt"

                lines_tree.insert("", "end", values=(
                    line.get('category_name', 'Uncategorized'),
                    f"${abs(amount):.2f}",
                    f"{line.get('percentage', 0):.1f}%",
                    line_type,
                    line.get('description', '')
                ), tags=(row_tag,))

            # Configure line styling
            lines_tree.tag_configure("income", background="#f0fff0", foreground="#006400")
            lines_tree.tag_configure("income_alt", background="#e8f5e8", foreground="#006400")
            lines_tree.tag_configure("expense", background="#fff5f5", foreground="#8b0000")
            lines_tree.tag_configure("expense_alt", background="#f0e8e8", foreground="#8b0000")

            # Summary section
            summary_frame = ttk.Frame(main_frame)
            summary_frame.pack(fill="x", pady=(0, 15))

            ttk.Label(summary_frame, text=f"Total Split Lines: {len(split_data.get('lines', []))}",
                      font=("TkDefaultFont", 10, "bold")).pack(side="left")
            ttk.Label(summary_frame, text=f"Total Amount: ${split_data['total_amount']:.2f}",
                      font=("TkDefaultFont", 10, "bold"), foreground="green").pack(side="right")

            # Action buttons
            button_frame = ttk.Frame(main_frame)
            button_frame.pack(fill="x")

            edit_btn = ttk.Button(button_frame, text="Edit Split",
                                  command=lambda: self.edit_split_from_details(split_id, details_dialog),
                                  bootstyle=PRIMARY)
            edit_btn.pack(side="left", padx=(0, 10))

            close_btn = ttk.Button(button_frame, text="Close", command=details_dialog.destroy,
                                   bootstyle=SECONDARY)
            close_btn.pack(side="right")

        except Exception as e:
            logger.exception("Failed to load split transaction details")

            messagebox.showerror("Error", "Could not load split transaction details. Please try again.")

    def edit_split_from_details(self, split_id, details_dialog):
        """Edit split transaction from details view"""
        details_dialog.destroy()  # Close details dialog

        # Select the split in the tree and edit it
        for item in self.splits_tree.get_children():
            if self.splits_tree.item(item, "values")[0] == str(split_id):
                self.splits_tree.selection_set(item)
                self.edit_selected_split()
                break

    def open_calculator(self):
        """Open platform-appropriate calculator application"""
        try:
            import sys, subprocess
            if sys.platform == "win32":
                subprocess.Popen("calc.exe")
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-a", "Calculator"])
            else:
                for calc in ["gnome-calculator", "kcalc", "xcalc"]:
                    try:
                        subprocess.Popen([calc])
                        break
                    except FileNotFoundError:
                        continue
                else:
                    messagebox.showerror("Error", "No calculator application found.")
                    return
        except Exception as e:
            logger.exception("Failed to open calculator")

            messagebox.showerror("Error", "Could not open calculator. Please try again.")

    def view_split_transactions_table(self):
        """View split transactions in a detailed table format"""
        try:
            # Create split transactions table dialog
            split_dialog = tk.Toplevel(self)
            split_dialog.title("Split Transactions - Detailed Table View")
            split_dialog.geometry("1024x700")
            split_dialog.minsize(600, 400)
            split_dialog.transient(self)

            def _close_split():
                self.focus_set()
                split_dialog.destroy()

            split_dialog.protocol("WM_DELETE_WINDOW", _close_split)
            split_dialog.bind("<Escape>", lambda e: _close_split())

            main_frame = ttk.Frame(split_dialog, padding=10)
            main_frame.pack(fill="both", expand=True)

            # Header
            header_frame = ttk.Frame(main_frame)
            header_frame.pack(fill="x", pady=(0, 10))

            ttk.Label(header_frame, text="Split Transactions - Detailed View",
                      font=("TkDefaultFont", 14, "bold")).pack(side="left")

            close_btn = ttk.Button(header_frame, text="Close",
                                   command=_close_split, bootstyle=DANGER)
            close_btn.pack(side="right")

            # Split transactions table
            table_frame = ttk.Frame(main_frame)
            table_frame.pack(fill="both", expand=True)

            # Create treeview for split transactions with detailed columns
            columns = ("split_id", "date", "description", "total_amount", "account", "type",
                       "lines_count", "categories", "created_date", "status")
            split_tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                      style="Modern.Treeview")

            # Configure columns for split transactions
            split_tree.heading("split_id", text="Split ID", anchor="center")
            split_tree.heading("date", text="Date", anchor="center")
            split_tree.heading("description", text="Description", anchor="w")
            split_tree.heading("total_amount", text="Total Amount", anchor="e")
            split_tree.heading("account", text="Account", anchor="w")
            split_tree.heading("type", text="Type", anchor="center")
            split_tree.heading("lines_count", text="Lines", anchor="center")
            split_tree.heading("categories", text="Categories", anchor="w")
            split_tree.heading("created_date", text="Created", anchor="center")
            split_tree.heading("status", text="Status", anchor="center")

            split_tree.column("split_id", width=80, anchor="center", stretch=False)
            split_tree.column("date", width=120, anchor="center", stretch=False)
            split_tree.column("description", width=200, anchor="w", stretch=True)
            split_tree.column("total_amount", width=120, anchor="e", stretch=False)
            split_tree.column("account", width=150, anchor="w", stretch=False)
            split_tree.column("type", width=100, anchor="center", stretch=False)
            split_tree.column("lines_count", width=80, anchor="center", stretch=False)
            split_tree.column("categories", width=200, anchor="w", stretch=True)
            split_tree.column("created_date", width=140, anchor="center", stretch=False)
            split_tree.column("status", width=100, anchor="center", stretch=False)

            # Add scrollbars
            v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=split_tree.yview)
            h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=split_tree.xview)
            split_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

            # Alternating row colors
            split_tree.tag_configure("oddrow", background="#f9f9f9")
            split_tree.tag_configure("evenrow", background="#ffffff")

            # Pack table and scrollbars
            split_tree.pack(side="left", fill="both", expand=True)
            v_scrollbar.pack(side="right", fill="y")
            h_scrollbar.pack(side="bottom", fill="x")

            # Load split transactions data
            self.load_split_transactions_into_table(split_tree)

        except Exception as e:
            logger.exception("Failed to open split transactions table")

            messagebox.showerror("Error", "Could not open split transactions table. Please try again.")

    def load_split_transactions_into_table(self, tree):
        """Load split transactions into the detailed table view"""
        try:
            # Get all split transactions
            splits = self.split_transaction_model.get_all_split_transactions()

            for i, split in enumerate(splits):
                # Get split lines to extract categories
                lines = split.get('lines', [])
                categories_list = []
                for line in lines:
                    cat_name = line.get('category_name', 'Uncategorized')
                    if cat_name not in categories_list:
                        categories_list.append(cat_name)

                categories_str = ", ".join(categories_list) if categories_list else "Uncategorized"

                # Format created date
                created_date = split.get('created_date', '')
                if created_date:
                    try:
                        dt = datetime.strptime(created_date, '%Y-%m-%d %H:%M:%S')
                        created_date = dt.strftime('%Y-%m-%d %H:%M')
                    except Exception:
                        pass

                # Determine status
                status = "Active"
                if split.get('parent_transaction_id'):
                    status = "Linked"

                # Insert into tree
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                tree.insert("", "end", values=(
                    split['id'],
                    split['date'],
                    split['description'][:50] + "..." if len(split['description']) > 50 else split['description'],
                    f"${split['total_amount']:.2f}",
                    split.get('account_name', 'N/A'),
                    split['type'].title(),
                    len(lines),
                    categories_str[:40] + "..." if len(categories_str) > 40 else categories_str,
                    created_date,
                    status
                ), tags=(row_tag,))

        except Exception as e:
            logger.error(f"Error loading split transactions: {e}")
            # Add error row if loading fails
            tree.insert("", "end", values=(
                "N/A", "N/A", "Error loading split transactions", "", "", "", "", "", "", ""
            ))
