import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime, date

from model.split_transaction import SplitTransaction
from model.account import Account
from model.category import Category


class SimpleSplitDialog:
    """
    Simple split transaction dialog matching the reference image
    Uses the same table format as the company frame transaction table
    """
    
    def __init__(self, parent, db_path, transaction_data=None, split_transaction_id=None, callback=None):
        self.parent = parent
        self.db_path = db_path
        self.transaction_data = transaction_data
        self.split_transaction_id = split_transaction_id
        self.callback = callback

        # Initialize models
        self.split_transaction_model = SplitTransaction(db_path)
        self.account_model = Account(db_path)
        self.category_model = Category(db_path)

        # Data storage
        self.split_lines = []
        self.categories = {}
        self.accounts = {}

        # UI variables
        self.date_var = tk.StringVar()
        self.ref_var = tk.StringVar()
        self.total_amount = 0.0

        # Currency support
        self.currency_symbol = self.get_currency_symbol()

        # Create and show dialog
        self.create_dialog()
        self.load_data()

        if self.split_transaction_id:
            self.load_existing_split()
        elif self.transaction_data:
            self.load_from_transaction()
    
    def get_currency_symbol(self):
        """Get currency symbol for this company"""
        try:
            from utils.currency_utils import get_currency_symbol
            return get_currency_symbol(self.db_path)
        except:
            return "$"  # Fallback
    
    def create_dialog(self):
        """Create the split transaction dialog with improved UX design"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("💰 Split Transaction Entry")

        # Set minimum size to ensure all buttons are visible
        self.dialog.minsize(950, 750)

        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        self.dialog.configure(bg='#f8f9fa')

        # Center the dialog - FIXED: Ensure proper sizing
        self.dialog.update_idletasks()
        width = 1000
        height = 800
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")

        # Main container with better padding
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title section with visual hierarchy
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(title_frame, text="Split Transaction Entry",
                               font=("Segoe UI", 16, "bold"), foreground="#2c3e50")
        title_label.pack(side="left")

        # Action buttons (top right) with better styling
        action_frame = ttk.Frame(title_frame)
        action_frame.pack(side="right")

        help_btn = ttk.Button(action_frame, text="❓ Help", width=10,
                             command=self.show_help, bootstyle="info-outline")
        help_btn.pack(side="left", padx=(0, 10))

        exit_btn = ttk.Button(action_frame, text="✕ Close", width=10,
                             command=self.close_dialog, bootstyle="danger-outline")
        exit_btn.pack(side="left")

        # Transaction details section with improved layout
        details_frame = ttk.LabelFrame(main_frame, text="📋 Transaction Details", padding=15)
        details_frame.pack(fill="x", pady=(0, 20))

        # Configure grid for better alignment
        details_frame.columnconfigure(1, weight=1)
        details_frame.columnconfigure(3, weight=1)

        # Date field with better styling
        ttk.Label(details_frame, text="📅 Date:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        date_entry = ttk.Entry(details_frame, textvariable=self.date_var, width=15, font=("Segoe UI", 10))
        date_entry.grid(row=0, column=1, sticky="w", padx=(0, 30), pady=5)

        # Reference field with better styling
        ttk.Label(details_frame, text="📝 Reference:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=2, sticky="w", padx=(0, 10), pady=5)
        ref_entry = ttk.Entry(details_frame, textvariable=self.ref_var, width=25, font=("Segoe UI", 10))
        ref_entry.grid(row=0, column=3, sticky="ew", pady=5)
        
        # Split lines section with improved design
        split_frame = ttk.LabelFrame(main_frame, text="🔀 Split Transaction Lines", padding=15)
        split_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Create treeview with essential accounting columns and improved styling with grid lines
        columns = ("category", "notes", "income", "expense")

        # Configure style for grid lines
        style = ttk.Style()
        style.configure("Grid.Treeview",
                       rowheight=30,
                       borderwidth=1,
                       relief="solid")
        style.configure("Grid.Treeview.Heading",
                       font=("Segoe UI", 10, "bold"),
                       background="#e0e0e0",
                       foreground="#000000")

        self.tree = ttk.Treeview(split_frame, columns=columns, show="headings", height=10,
                                style="Grid.Treeview")
        
        # Configure columns for essential accounting elements (removed GST as not needed yet)
        self.tree.heading("category", text="📂 Category", anchor="w")
        self.tree.heading("notes", text="📝 Notes", anchor="w")
        self.tree.heading("income", text="💰 Income", anchor="e")
        self.tree.heading("expense", text="💸 Expense", anchor="e")

        # Column widths (redistributed space from removed GST column)
        self.tree.column("category", width=220, anchor="w", stretch=True, minwidth=180)
        self.tree.column("notes", width=350, anchor="w", stretch=True, minwidth=250)
        self.tree.column("income", width=150, anchor="e", stretch=False, minwidth=130)
        self.tree.column("expense", width=150, anchor="e", stretch=False, minwidth=130)

        # Add alternating row colors for better grid visibility
        self.tree.tag_configure('oddrow', background='#ffffff')
        self.tree.tag_configure('evenrow', background='#f0f0f0')

        # Scrollbar with better styling
        scrollbar = ttk.Scrollbar(split_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Pack treeview and scrollbar with improved layout
        self.tree.pack(side="left", fill="both", expand=True, pady=(10, 0))
        scrollbar.pack(side="right", fill="y", pady=(10, 0))

        # Enable double-click for inline editing
        self.tree.bind("<Double-1>", self.on_double_click_edit)

        # Totals section with improved visual design
        totals_frame = ttk.LabelFrame(main_frame, text="📊 Transaction Totals", padding=10)
        totals_frame.pack(fill="x", pady=(0, 15))

        # Create totals grid with better alignment
        totals_grid = ttk.Frame(totals_frame)
        totals_grid.pack(expand=True)

        # Headers
        ttk.Label(totals_grid, text="Income Total:", font=("Segoe UI", 10, "bold"),
                 foreground="#27ae60").grid(row=0, column=0, sticky="e", padx=(0, 10))
        ttk.Label(totals_grid, text="Expense Total:", font=("Segoe UI", 10, "bold"),
                 foreground="#e74c3c").grid(row=0, column=2, sticky="e", padx=(20, 10))

        # Values
        self.total_income_var = tk.StringVar(value="$0.00")
        self.total_expense_var = tk.StringVar(value="$0.00")

        income_label = ttk.Label(totals_grid, textvariable=self.total_income_var,
                               font=("Segoe UI", 12, "bold"), foreground="#27ae60")
        income_label.grid(row=0, column=1, sticky="w", padx=(0, 20))

        expense_label = ttk.Label(totals_grid, textvariable=self.total_expense_var,
                                font=("Segoe UI", 12, "bold"), foreground="#e74c3c")
        expense_label.grid(row=0, column=3, sticky="w")

        # Balance indicator
        self.balance_var = tk.StringVar(value="Balanced ✓")
        balance_label = ttk.Label(totals_grid, textvariable=self.balance_var,
                                font=("Segoe UI", 10, "bold"), foreground="#27ae60")
        balance_label.grid(row=1, column=0, columnspan=4, pady=(10, 0))

        # Action buttons with improved design and layout
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill="x", pady=(0, 10))

        # Left side buttons (line management)
        left_buttons = ttk.Frame(action_frame)
        left_buttons.pack(side="left")

        add_btn = ttk.Button(left_buttons, text="➕ Add Line", command=self.add_split_line,
                           bootstyle="success", width=12)
        add_btn.pack(side="left", padx=(0, 10))

        remove_btn = ttk.Button(left_buttons, text="➖ Remove Line", command=self.remove_split_line,
                              bootstyle="warning", width=12)
        remove_btn.pack(side="left", padx=(0, 10))

        edit_btn = ttk.Button(left_buttons, text="✏️ Edit Line", command=self.edit_split_line,
                            bootstyle="info", width=12)
        edit_btn.pack(side="left", padx=(0, 10))

        duplicate_btn = ttk.Button(left_buttons, text="📋 Duplicate", command=self.duplicate_split_line,
                                 bootstyle="secondary", width=12)
        duplicate_btn.pack(side="left")

        # Right side buttons (main actions)
        right_buttons = ttk.Frame(action_frame)
        right_buttons.pack(side="right")

        cancel_btn = ttk.Button(right_buttons, text="❌ Cancel", command=self.close_dialog,
                              bootstyle="secondary", width=12)
        cancel_btn.pack(side="left", padx=(0, 10))

        save_btn = ttk.Button(right_buttons, text="💾 Save Split", command=self.save_split_transaction,
                            bootstyle="primary", width=12)
        save_btn.pack(side="left")

        # Setup keyboard shortcuts
        self._setup_keyboard_shortcuts()

    def _insert_tree_row(self, values):
        """Helper method to insert row with alternating colors"""
        row_count = len(self.tree.get_children())
        tag = 'evenrow' if row_count % 2 == 0 else 'oddrow'
        return self.tree.insert("", "end", values=values, tags=(tag,))

        # Add keyboard shortcuts and UX improvements
        self._setup_keyboard_shortcuts()
        self._setup_tooltips()

        # Add initial line if we have transaction data
        if self.transaction_data:
            self.add_initial_line()

        # Initial totals calculation
        self.update_totals()
    
    def load_data(self):
        """Load categories and accounts with enhanced organization"""
        try:
            # Load categories with type information - FIXED: use get_all_categories()
            categories = self.category_model.get_all_categories()
            self.categories = {}
            self.income_categories = []
            self.expense_categories = []

            for cat in categories:
                cat_name = cat['name']
                cat_type = cat.get('type', 'expense').lower()
                self.categories[cat_name] = cat['id']

                # Organize by type for better UX
                if cat_type == 'income':
                    self.income_categories.append(cat_name)
                else:
                    self.expense_categories.append(cat_name)

            # Sort categories alphabetically
            self.income_categories.sort()
            self.expense_categories.sort()

            # Create combined sorted list for general use
            self.all_categories = sorted(self.categories.keys())

            # Load accounts
            accounts = self.account_model.get_all_accounts()
            self.accounts = {acc['name']: acc['id'] for acc in accounts}

        except Exception as e:
            print(f"Error loading data: {e}")
            # Fallback data
            self.categories = {"Uncategorized": 1}
            self.all_categories = ["Uncategorized"]
            self.income_categories = []
            self.expense_categories = ["Uncategorized"]
            self.accounts = {"Default": 1}
    
    def load_from_transaction(self):
        """Load data from the original transaction with enhanced validation setup"""
        if self.transaction_data:
            # Set date and reference
            self.date_var.set(self.transaction_data.get('date', ''))
            self.ref_var.set(self.transaction_data.get('description', '')[:20])

            # Store original amount for balance validation
            self.original_amount = abs(float(self.transaction_data.get('amount', 0)))
            self.is_balanced = False  # Initialize balance state

            # Add original amount display to UI
            if hasattr(self, 'dialog'):
                self.add_original_amount_display()
    
    def add_initial_line(self):
        """Add the first line with the original transaction amount"""
        if self.transaction_data:
            amount = abs(float(self.transaction_data.get('amount', 0)))
            transaction_type = self.transaction_data.get('type', 'expense').lower()
            
            # Determine if it's income or expense
            income_amount = f"{amount:.2f}" if transaction_type == 'income' else ""
            expense_amount = f"{amount:.2f}" if transaction_type == 'expense' else ""
            
            # Add to tree with alternating row colors
            self._insert_tree_row((
                self.transaction_data.get('category_name', 'Uncategorized'),
                self.transaction_data.get('description', ''),
                income_amount,
                expense_amount
            ))
            
            self.update_totals()

    def load_existing_split(self):
        """Load data from an existing split transaction"""
        try:
            split_data = self.split_transaction_model.get_split_transaction(self.split_transaction_id)
            if not split_data:
                messagebox.showerror("Error", "Split transaction not found")
                return

            # Set date and reference
            self.date_var.set(split_data.get('date', ''))
            self.ref_var.set(split_data.get('description', ''))

            # Load split lines
            lines = split_data.get('lines', [])
            for line in lines:
                amount = float(line.get('amount', 0))
                line_type = line.get('type', 'expense')

                # Determine income/expense columns
                income_amount = f"{amount:.2f}" if line_type == 'income' else ""
                expense_amount = f"{amount:.2f}" if line_type == 'expense' else ""

                # Add to tree with alternating row colors
                self._insert_tree_row((
                    line.get('category_name', 'Uncategorized'),
                    line.get('description', ''),
                    income_amount,
                    expense_amount
                ))

            self.update_totals()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load split transaction: {str(e)}")

    def add_split_line(self):
        """Add a new split line"""
        # Create a simple dialog for adding a line - FIXED: Center properly
        line_dialog = tk.Toplevel(self.dialog)
        line_dialog.title("➕ Add Split Line")
        line_dialog.transient(self.dialog)
        line_dialog.grab_set()

        # Center the dialog properly
        line_dialog.update_idletasks()
        width = 500
        height = 450
        x = (line_dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (line_dialog.winfo_screenheight() // 2) - (height // 2)
        line_dialog.geometry(f"{width}x{height}+{x}+{y}")

        # Variables
        category_var = tk.StringVar()
        notes_var = tk.StringVar()
        amount_var = tk.StringVar()
        type_var = tk.StringVar(value="expense")

        # Form
        form_frame = ttk.Frame(line_dialog, padding=20)
        form_frame.pack(fill="both", expand=True)

        # Category with enhanced selection
        category_frame = ttk.Frame(form_frame)
        category_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=5)
        category_frame.columnconfigure(1, weight=1)

        ttk.Label(category_frame, text="📂 Category:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 10))

        # Smart category combobox with filtering
        category_combo = ttk.Combobox(category_frame, textvariable=category_var,
                                    values=self.all_categories, width=25)
        category_combo.grid(row=0, column=1, sticky="ew", padx=(0, 10))

        # Add new category button
        add_cat_btn = ttk.Button(category_frame, text="➕", width=3,
                               command=lambda: self.add_new_category(category_var),
                               bootstyle="success-outline")
        add_cat_btn.grid(row=0, column=2, padx=(0, 5))

        # Category type filter buttons
        filter_frame = ttk.Frame(category_frame)
        filter_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(5, 0))

        ttk.Button(filter_frame, text="💰 Income", width=10,
                  command=lambda: self.filter_categories(category_combo, "income"),
                  bootstyle="success-outline").pack(side="left", padx=(0, 5))
        ttk.Button(filter_frame, text="💸 Expense", width=10,
                  command=lambda: self.filter_categories(category_combo, "expense"),
                  bootstyle="danger-outline").pack(side="left", padx=(0, 5))
        ttk.Button(filter_frame, text="📋 All", width=8,
                  command=lambda: self.filter_categories(category_combo, "all"),
                  bootstyle="secondary-outline").pack(side="left")

        # Notes
        ttk.Label(form_frame, text="Notes:").grid(row=1, column=0, sticky="w", pady=5)
        notes_entry = ttk.Entry(form_frame, textvariable=notes_var)
        notes_entry.grid(row=1, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Amount
        ttk.Label(form_frame, text="Amount:").grid(row=2, column=0, sticky="w", pady=5)
        amount_entry = ttk.Entry(form_frame, textvariable=amount_var)
        amount_entry.grid(row=2, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Type
        ttk.Label(form_frame, text="Type:").grid(row=3, column=0, sticky="w", pady=5)
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=3, column=1, sticky="ew", pady=5, padx=(10, 0))

        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")
        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(10, 0))

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)

        def add_line():
            # Enhanced validation using the new validation method
            category = category_var.get().strip()
            notes = notes_var.get().strip()
            amount = amount_var.get().strip()
            transaction_type = type_var.get()

            # Validate the data
            errors = self.validate_split_line_data(category, notes, amount, transaction_type)
            if errors:
                messagebox.showerror("Validation Error", "\n".join(errors))
                return

            try:
                amount_float = float(amount)

                # Determine income/expense columns
                income_amount = f"{amount_float:.2f}" if transaction_type == "income" else ""
                expense_amount = f"{amount_float:.2f}" if transaction_type == "expense" else ""

                # Add to tree with alternating row colors
                self._insert_tree_row((
                    category or "Uncategorized",
                    notes,
                    income_amount,
                    expense_amount
                ))

                self.update_totals()
                line_dialog.destroy()

                # Show success message for better UX
                messagebox.showinfo("Success", "Split line added successfully!")

            except ValueError:
                messagebox.showerror("Error", "Please enter a valid amount")

        ttk.Button(button_frame, text="Add", command=add_line, bootstyle=SUCCESS).pack(side="left", padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=line_dialog.destroy, bootstyle=SECONDARY).pack(side="left")

    def remove_split_line(self):
        """Remove selected split line"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to remove")
            return

        self.tree.delete(selection[0])
        self.update_totals()

    def on_double_click_edit(self, event):
        """Handle double-click for inline editing"""
        self.edit_split_line()

    def edit_line(self, event):
        """Enhanced edit functionality for split lines"""
        self.edit_split_line()

    def edit_split_line(self):
        """Edit selected split line"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to edit")
            return

        item = selection[0]
        values = self.tree.item(item, "values")

        # Create enhanced edit dialog
        line_dialog = tk.Toplevel(self.dialog)
        line_dialog.title("✏️ Edit Split Line")
        line_dialog.geometry("450x350")
        line_dialog.transient(self.dialog)
        line_dialog.grab_set()

        # Center the dialog
        line_dialog.update_idletasks()
        x = (line_dialog.winfo_screenwidth() // 2) - (450 // 2)
        y = (line_dialog.winfo_screenheight() // 2) - (350 // 2)
        line_dialog.geometry(f"450x350+{x}+{y}")

        # Variables with current values
        category_var = tk.StringVar(value=values[0])
        notes_var = tk.StringVar(value=values[1])

        # Determine amount and type from income/expense columns with better logic
        income_val = values[2] if values[2] else ""
        expense_val = values[3] if values[3] else ""

        if income_val and float(income_val) > 0:
            amount_var = tk.StringVar(value=income_val)
            type_var = tk.StringVar(value="income")
        elif expense_val and float(expense_val) > 0:
            amount_var = tk.StringVar(value=expense_val)
            type_var = tk.StringVar(value="expense")
        else:
            amount_var = tk.StringVar(value="0.00")
            type_var = tk.StringVar(value="expense")

        # Form (same as add_split_line)
        form_frame = ttk.Frame(line_dialog, padding=20)
        form_frame.pack(fill="both", expand=True)

        # Category with enhanced selection (same as add dialog)
        ttk.Label(form_frame, text="📂 Category:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        category_combo = ttk.Combobox(form_frame, textvariable=category_var, values=self.all_categories)
        category_combo.grid(row=0, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Notes
        ttk.Label(form_frame, text="Notes:").grid(row=1, column=0, sticky="w", pady=5)
        notes_entry = ttk.Entry(form_frame, textvariable=notes_var)
        notes_entry.grid(row=1, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Amount
        ttk.Label(form_frame, text="Amount:").grid(row=2, column=0, sticky="w", pady=5)
        amount_entry = ttk.Entry(form_frame, textvariable=amount_var)
        amount_entry.grid(row=2, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Type
        ttk.Label(form_frame, text="Type:").grid(row=3, column=0, sticky="w", pady=5)
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=3, column=1, sticky="ew", pady=5, padx=(10, 0))

        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")
        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(10, 0))

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)

        def update_line():
            try:
                amount = float(amount_var.get())
                transaction_type = type_var.get()

                # Determine income/expense columns
                income_amount = f"{amount:.2f}" if transaction_type == "income" else ""
                expense_amount = f"{amount:.2f}" if transaction_type == "expense" else ""

                # Update tree item
                self.tree.item(item, values=(
                    category_var.get() or "Uncategorized",
                    notes_var.get(),
                    income_amount,
                    expense_amount
                ))

                self.update_totals()
                line_dialog.destroy()

            except ValueError:
                messagebox.showerror("Error", "Please enter a valid amount")

        ttk.Button(button_frame, text="Update", command=update_line, bootstyle=SUCCESS).pack(side="left", padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=line_dialog.destroy, bootstyle=SECONDARY).pack(side="left")

    def update_totals(self):
        """Update the totals display with enhanced formatting and balance validation"""
        total_income = 0.0
        total_expense = 0.0

        for item in self.tree.get_children():
            values = self.tree.item(item, "values")

            # Income column
            if values[2]:  # Income column
                try:
                    total_income += float(values[2])
                except ValueError:
                    pass

            # Expense column
            if values[3]:  # Expense column
                try:
                    total_expense += float(values[3])
                except ValueError:
                    pass

        # Update totals with currency formatting
        self.total_income_var.set(f"{self.currency_symbol}{total_income:,.2f}")
        self.total_expense_var.set(f"{self.currency_symbol}{total_expense:,.2f}")

        # Enhanced balance validation with original transaction amount
        if hasattr(self, 'balance_var'):
            split_total = total_income + total_expense

            # Check if we have an original transaction amount to compare against
            if hasattr(self, 'original_amount') and self.original_amount > 0:
                original_amount = self.original_amount
                difference = abs(split_total - original_amount)

                if difference < 0.01:  # Essentially balanced (accounting for floating point precision)
                    self.balance_var.set("✅ Perfectly Balanced with Original Transaction")
                    self.is_balanced = True
                else:
                    if split_total > original_amount:
                        self.balance_var.set(f"⚠️ Split total exceeds original by {self.currency_symbol}{difference:,.2f}")
                    else:
                        self.balance_var.set(f"⚠️ Split total is {self.currency_symbol}{difference:,.2f} short of original")
                    self.is_balanced = False

                # Add visual feedback to the balance label
                if hasattr(self, 'balance_label'):
                    if self.is_balanced:
                        self.balance_label.configure(foreground="#27ae60")  # Green for balanced
                    else:
                        self.balance_label.configure(foreground="#e74c3c")  # Red for unbalanced
            else:
                # No original amount to compare against, just check income vs expense balance
                balance_diff = abs(total_income - total_expense)
                if balance_diff < 0.01:
                    self.balance_var.set("✅ Income and Expense Balanced")
                    self.is_balanced = True
                else:
                    difference = total_income - total_expense
                    if difference > 0:
                        self.balance_var.set(f"⚠️ Income exceeds Expense by {self.currency_symbol}{difference:,.2f}")
                    else:
                        self.balance_var.set(f"⚠️ Expense exceeds Income by {self.currency_symbol}{abs(difference):,.2f}")
                    self.is_balanced = False

        # Store totals for validation
        self.current_split_total = split_total

    def filter_categories(self, combo_widget, filter_type):
        """Filter categories by type for better user experience"""
        if filter_type == "income":
            combo_widget['values'] = self.income_categories
        elif filter_type == "expense":
            combo_widget['values'] = self.expense_categories
        else:  # "all"
            combo_widget['values'] = self.all_categories

    def add_new_category(self, category_var):
        """Add a new category on the fly"""
        # Create a simple dialog for adding new category
        cat_dialog = tk.Toplevel(self.dialog)
        cat_dialog.title("Add New Category")
        cat_dialog.geometry("350x200")
        cat_dialog.transient(self.dialog)
        cat_dialog.grab_set()

        # Center the dialog
        cat_dialog.update_idletasks()
        x = (cat_dialog.winfo_screenwidth() // 2) - (350 // 2)
        y = (cat_dialog.winfo_screenheight() // 2) - (200 // 2)
        cat_dialog.geometry(f"350x200+{x}+{y}")

        frame = ttk.Frame(cat_dialog, padding=20)
        frame.pack(fill="both", expand=True)

        # Category name
        ttk.Label(frame, text="Category Name:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(frame, textvariable=name_var, width=30)
        name_entry.pack(fill="x", pady=(0, 10))
        name_entry.focus()

        # Category type
        ttk.Label(frame, text="Category Type:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        type_var = tk.StringVar(value="expense")
        type_frame = ttk.Frame(frame)
        type_frame.pack(fill="x", pady=(0, 15))

        ttk.Radiobutton(type_frame, text="💰 Income", variable=type_var, value="income").pack(side="left", padx=(0, 20))
        ttk.Radiobutton(type_frame, text="💸 Expense", variable=type_var, value="expense").pack(side="left")

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x")

        def save_category():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror("Error", "Please enter a category name")
                return

            if name in self.categories:
                messagebox.showerror("Error", "Category already exists")
                return

            try:
                # Create the category
                cat_id = self.category_model.create_category(name, type_var.get())

                # Update local data
                self.categories[name] = cat_id
                if type_var.get() == "income":
                    self.income_categories.append(name)
                    self.income_categories.sort()
                else:
                    self.expense_categories.append(name)
                    self.expense_categories.sort()

                self.all_categories = sorted(self.categories.keys())

                # Set the new category as selected
                category_var.set(name)

                messagebox.showinfo("Success", f"Category '{name}' created successfully!")
                cat_dialog.destroy()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to create category: {str(e)}")

        ttk.Button(btn_frame, text="💾 Save", command=save_category, bootstyle="success").pack(side="left", padx=(0, 10))
        ttk.Button(btn_frame, text="❌ Cancel", command=cat_dialog.destroy, bootstyle="secondary").pack(side="left")

        # Bind Enter key to save
        cat_dialog.bind('<Return>', lambda e: save_category())



    def validate_split_line_data(self, category, notes, amount, line_type):
        """Validate split line data with enhanced checks"""
        errors = []

        # Category validation
        if not category or category.strip() == "":
            errors.append("Category is required")

        # Amount validation
        try:
            amount_float = float(amount)
            if amount_float <= 0:
                errors.append("Amount must be greater than zero")
        except ValueError:
            errors.append("Amount must be a valid number")

        # Type validation
        if line_type not in ["income", "expense"]:
            errors.append("Transaction type must be either income or expense")

        return errors

    def duplicate_split_line(self):
        """Duplicate selected split line for quick entry"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to duplicate")
            return

        item = selection[0]
        values = self.tree.item(item, "values")

        # Create new line with same values but zero amount
        self._insert_tree_row((
            values[0],  # category
            f"{values[1]} (Copy)",  # notes with copy indicator
            "",  # income (empty)
            "0.00"  # expense with zero amount for user to edit
        ))

        self.update_totals()
        messagebox.showinfo("Success", "Line duplicated! Please edit the amount.")

    def _determine_transaction_type(self, split_lines, original_type):
        """Intelligently determine transaction type based on split lines"""
        total_income = 0.0
        total_expense = 0.0

        for item in self.tree.get_children():
            values = self.tree.item(item, "values")

            # Income column
            if values[2]:  # Income column
                try:
                    total_income += float(values[2])
                except ValueError:
                    pass

            # Expense column
            if values[3]:  # Expense column
                try:
                    total_expense += float(values[3])
                except ValueError:
                    pass

        # Determine type based on which is greater
        if total_income > total_expense:
            return "income"
        elif total_expense > total_income:
            return "expense"
        else:
            # If equal or unclear, use original type
            return original_type

    def _validate_data_consistency(self, split_lines):
        """Validate data consistency before saving"""
        errors = []

        # Check for duplicate categories (warning, not error)
        categories = [line.get('category_id') for line in split_lines]
        if len(categories) != len(set(categories)):
            errors.append("Warning: Duplicate categories detected. This may be intentional.")

        # Check for zero amounts
        zero_amounts = [i for i, line in enumerate(split_lines) if line.get('amount', 0) == 0]
        if zero_amounts:
            errors.append(f"Error: Lines {', '.join(str(i+1) for i in zero_amounts)} have zero amounts")

        # Check for missing descriptions on large amounts (warning)
        large_amounts = [i for i, line in enumerate(split_lines)
                        if line.get('amount', 0) > 1000 and not line.get('description', '').strip()]
        if large_amounts:
            errors.append(f"Warning: Large amounts on lines {', '.join(str(i+1) for i in large_amounts)} have no description")

        return errors

    def _setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts for better user experience"""
        # Bind keyboard shortcuts to the dialog
        self.dialog.bind('<Control-s>', lambda e: self.save_split_transaction())
        self.dialog.bind('<Control-n>', lambda e: self.add_split_line())
        self.dialog.bind('<Delete>', lambda e: self.remove_split_line())
        self.dialog.bind('<F2>', lambda e: self.edit_split_line())
        self.dialog.bind('<Control-d>', lambda e: self.duplicate_split_line())
        self.dialog.bind('<Escape>', lambda e: self.close_dialog())
        self.dialog.bind('<F1>', lambda e: self.show_help())

        # Focus management
        self.dialog.focus_set()

    def _setup_tooltips(self):
        """Setup tooltips for better user guidance"""
        try:
            # Create tooltip helper function
            def create_tooltip(widget, text):
                def on_enter(event):
                    tooltip = tk.Toplevel()
                    tooltip.wm_overrideredirect(True)
                    tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
                    label = ttk.Label(tooltip, text=text, background="#ffffe0",
                                    relief="solid", borderwidth=1, font=("Segoe UI", 9))
                    label.pack()
                    widget.tooltip = tooltip

                def on_leave(event):
                    if hasattr(widget, 'tooltip'):
                        widget.tooltip.destroy()
                        del widget.tooltip

                widget.bind("<Enter>", on_enter)
                widget.bind("<Leave>", on_leave)

            # Add tooltips to key elements
            # Find and add tooltips to buttons and important elements
            for widget in self.dialog.winfo_children():
                self._add_tooltips_recursive(widget, create_tooltip)

        except Exception as e:
            print(f"Error setting up tooltips: {e}")

    def _add_tooltips_recursive(self, widget, create_tooltip):
        """Recursively add tooltips to widgets"""
        try:
            widget_text = ""
            if hasattr(widget, 'cget'):
                try:
                    widget_text = widget.cget('text')
                except:
                    pass

            # Add tooltips based on widget text
            if "Add Line" in widget_text:
                create_tooltip(widget, "Add a new split line (Ctrl+N)")
            elif "Remove Line" in widget_text:
                create_tooltip(widget, "Remove selected split line (Delete)")
            elif "Edit Line" in widget_text:
                create_tooltip(widget, "Edit selected split line (F2)")
            elif "Duplicate" in widget_text:
                create_tooltip(widget, "Duplicate selected split line (Ctrl+D)")
            elif "Save Split" in widget_text:
                create_tooltip(widget, "Save split transaction (Ctrl+S)")
            elif "Help" in widget_text:
                create_tooltip(widget, "Show help information (F1)")
            elif "Close" in widget_text or "Cancel" in widget_text:
                create_tooltip(widget, "Close dialog (Escape)")

            # Recursively process children
            for child in widget.winfo_children():
                self._add_tooltips_recursive(child, create_tooltip)

        except Exception as e:
            pass  # Ignore errors in tooltip setup

    def show_help(self):
        """Show help dialog with user guidance"""
        help_dialog = tk.Toplevel(self.dialog)
        help_dialog.title("💡 Split Transaction Help")
        help_dialog.geometry("600x500")
        help_dialog.transient(self.dialog)
        help_dialog.grab_set()

        # Center the dialog
        help_dialog.update_idletasks()
        x = (help_dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (help_dialog.winfo_screenheight() // 2) - (500 // 2)
        help_dialog.geometry(f"600x500+{x}+{y}")

        # Create scrollable text widget
        main_frame = ttk.Frame(help_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Split Transaction Help",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 20))

        # Create text widget with scrollbar
        text_frame = ttk.Frame(main_frame)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", font=("Segoe UI", 10),
                             bg="#f8f9fa", relief="flat", padx=10, pady=10)
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        # Help content
        help_content = """
🎯 WHAT IS A SPLIT TRANSACTION?
A split transaction allows you to divide a single transaction across multiple categories. For example, a $100 grocery bill might be split into $70 for Food and $30 for Household Supplies.

📋 HOW TO USE:
1. Fill in the Date and Reference fields
2. Click "Add Line" to create split entries
3. For each line:
   • Select a category from the dropdown
   • Add descriptive notes
   • Enter the amount
   • Choose Income or Expense type
4. Ensure the total matches your original transaction
5. Click "Save Split" when done

⌨️ KEYBOARD SHORTCUTS:
• Ctrl+N: Add new split line
• F2: Edit selected line
• Delete: Remove selected line
• Ctrl+D: Duplicate selected line
• Ctrl+S: Save split transaction
• F1: Show this help
• Escape: Close dialog

💡 TIPS FOR NON-TECHNICAL USERS:
• The balance indicator shows if your split totals match
• Green ✅ means balanced, Red ⚠️ means unbalanced
• Use the category filter buttons to find categories quickly
• Add new categories on-the-fly with the ➕ button
• Double-click any line to edit it quickly
• Use descriptive notes to remember what each split is for

🔍 CATEGORY MANAGEMENT:
• Income categories: For money coming in
• Expense categories: For money going out
• Click "All" to see all categories
• Create new categories as needed

⚖️ BALANCE VALIDATION:
• Your split lines should add up to the original transaction amount
• The system will warn you if totals don't match
• You can save unbalanced splits, but it's not recommended

❓ NEED MORE HELP?
Contact your system administrator or refer to the user manual for additional assistance.
        """

        text_widget.insert("1.0", help_content.strip())
        text_widget.config(state="disabled")  # Make read-only

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Close button
        close_btn = ttk.Button(main_frame, text="✅ Got it!",
                              command=help_dialog.destroy, bootstyle="success")
        close_btn.pack(pady=(20, 0))

    def _add_visual_feedback(self):
        """Add visual feedback for better user experience"""
        # Add status bar for user guidance
        status_frame = ttk.Frame(self.dialog)
        status_frame.pack(fill="x", side="bottom", padx=20, pady=(0, 10))

        self.status_var = tk.StringVar(value="💡 Tip: Use Ctrl+N to add a new split line")
        status_label = ttk.Label(status_frame, textvariable=self.status_var,
                                font=("Segoe UI", 9), foreground="#666666")
        status_label.pack(side="left")

        # Add progress indicator for balance
        self.progress_var = tk.StringVar(value="⚪ Ready")
        progress_label = ttk.Label(status_frame, textvariable=self.progress_var,
                                  font=("Segoe UI", 9, "bold"))
        progress_label.pack(side="right")

    def update_status_message(self, message):
        """Update status message for user guidance"""
        if hasattr(self, 'status_var'):
            self.status_var.set(message)

    def update_progress_indicator(self, status, color="#666666"):
        """Update progress indicator"""
        if hasattr(self, 'progress_var'):
            self.progress_var.set(status)

    def add_original_amount_display(self):
        """Add display of original transaction amount for reference"""
        if hasattr(self, 'original_amount') and self.original_amount > 0:
            # Find the totals frame and add original amount info
            for widget in self.dialog.winfo_children():
                if isinstance(widget, ttk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, ttk.LabelFrame) and "Transaction Totals" in child.cget('text'):
                            # Add original amount display
                            orig_frame = ttk.Frame(child)
                            orig_frame.pack(fill="x", pady=(10, 0))

                            ttk.Label(orig_frame, text="Original Transaction Amount:",
                                    font=("Segoe UI", 10, "bold"), foreground="#3498db").pack(side="left")
                            ttk.Label(orig_frame, text=f"{self.currency_symbol}{self.original_amount:,.2f}",
                                    font=("Segoe UI", 12, "bold"), foreground="#3498db").pack(side="left", padx=(10, 0))
                            break

    def save_split_transaction(self):
        """Save the split transaction with enhanced validation"""
        try:
            # Validate we have lines
            if not self.tree.get_children():
                messagebox.showerror("Error", "Please add at least one split line")
                return

            # Enhanced balance validation before saving
            self.update_totals()  # Ensure totals are current

            if hasattr(self, 'original_amount') and self.original_amount > 0:
                if not self.is_balanced:
                    result = messagebox.askyesno(
                        "Balance Warning",
                        f"The split total does not match the original transaction amount of {self.currency_symbol}{self.original_amount:,.2f}.\n\n"
                        f"Current split total: {self.currency_symbol}{self.current_split_total:,.2f}\n\n"
                        "Do you want to save anyway?",
                        icon="warning"
                    )
                    if not result:
                        return

            # Get date and reference
            date_str = self.date_var.get()
            ref_str = self.ref_var.get()

            if not date_str:
                messagebox.showerror("Error", "Please enter a date")
                return

            # Collect split lines
            split_lines = []
            total_amount = 0.0

            for item in self.tree.get_children():
                values = self.tree.item(item, "values")
                category_name = values[0]
                notes = values[1]
                income_str = values[2]
                expense_str = values[3]

                # Determine amount and type
                if income_str:
                    amount = float(income_str)
                    line_type = "income"
                elif expense_str:
                    amount = float(expense_str)
                    line_type = "expense"
                else:
                    continue  # Skip empty lines

                total_amount += amount

                # Get category ID
                category_id = self.categories.get(category_name, 1)  # Default to first category

                split_lines.append({
                    'category_id': category_id,
                    'amount': amount,
                    'description': notes,
                    'type': line_type
                })

            # Save split transaction
            if self.split_transaction_id:
                # Update existing split transaction
                success = self.split_transaction_model.update_split_transaction(
                    self.split_transaction_id,
                    date_str,
                    f"Split: {ref_str}",
                    total_amount,
                    split_lines,
                    f"Updated split transaction"
                )

                if success:
                    messagebox.showinfo("Success", "Split transaction updated successfully!")

                    # Call callback if provided
                    if self.callback:
                        self.callback()

                    self.close_dialog()
                else:
                    messagebox.showerror("Error", "Failed to update split transaction")
            else:
                # Create new split transaction with enhanced type handling
                if self.transaction_data:
                    parent_transaction_id = self.transaction_data.get('id')
                    account_id = self.transaction_data.get('account_id', 1)
                    # Determine transaction type from original transaction or split lines
                    original_type = self.transaction_data.get('type', 'expense')
                else:
                    parent_transaction_id = None
                    account_id = 1  # Default account
                    original_type = 'expense'  # Default

                # Intelligently determine transaction type based on split lines
                transaction_type = self._determine_transaction_type(split_lines, original_type)

                split_id = self.split_transaction_model.create_split_transaction(
                    parent_transaction_id=parent_transaction_id,
                    date=date_str,
                    description=f"Split: {ref_str}",
                    total_amount=total_amount,
                    account_id=account_id,
                    transaction_type=transaction_type,
                    split_lines=split_lines,
                    created_by="current_user",
                    notes=f"Split from transaction {parent_transaction_id}" if parent_transaction_id else "New split transaction"
                )

                if split_id:
                    messagebox.showinfo("Success", "Split transaction saved successfully!")

                    # Call callback if provided
                    if self.callback:
                        self.callback()

                    self.close_dialog()
                else:
                    messagebox.showerror("Error", "Failed to save split transaction")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save split transaction: {str(e)}")

    def close_dialog(self):
        """Close the dialog"""
        self.dialog.destroy()
