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
        """Create the split transaction dialog matching the reference image"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Cashbook Split Entry")
        self.dialog.geometry("800x600")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        self.dialog.configure(bg='#f0f0f0')
        
        # Main container
        main_frame = ttk.Frame(self.dialog, padding=10)
        main_frame.pack(fill="both", expand=True)
        
        # Header section (Date and Ref)
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Date field
        ttk.Label(header_frame, text="Date", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 5))
        date_entry = ttk.Entry(header_frame, textvariable=self.date_var, width=12)
        date_entry.grid(row=1, column=0, sticky="w", padx=(0, 20))
        
        # Ref field
        ttk.Label(header_frame, text="Ref.", font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w", padx=(0, 5))
        ref_entry = ttk.Entry(header_frame, textvariable=self.ref_var, width=15)
        ref_entry.grid(row=1, column=1, sticky="w", padx=(0, 20))
        
        # Help and Exit buttons (top right)
        button_frame = ttk.Frame(header_frame)
        button_frame.grid(row=0, column=2, rowspan=2, sticky="ne", padx=(20, 0))
        
        help_btn = ttk.Button(button_frame, text="Help", width=8, bootstyle=INFO)
        help_btn.pack(side="left", padx=(0, 5))
        
        exit_btn = ttk.Button(button_frame, text="Exit", width=8, command=self.close_dialog, bootstyle=DANGER)
        exit_btn.pack(side="left")
        
        # Transaction table (matching company frame format)
        table_frame = ttk.LabelFrame(main_frame, text="Split Transaction Lines", padding=10)
        table_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        # Create treeview with same columns as company frame transaction table
        columns = ("category", "notes", "income", "expense", "gst")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
        
        # Configure columns to match the reference image
        self.tree.heading("category", text="Category", anchor="w")
        self.tree.heading("notes", text="Notes", anchor="w")
        self.tree.heading("income", text="Income", anchor="e")
        self.tree.heading("expense", text="Expense", anchor="e")
        self.tree.heading("gst", text="GST", anchor="e")
        
        # Column widths
        self.tree.column("category", width=200, anchor="w")
        self.tree.column("notes", width=250, anchor="w")
        self.tree.column("income", width=100, anchor="e")
        self.tree.column("expense", width=100, anchor="e")
        self.tree.column("gst", width=80, anchor="e")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack treeview and scrollbar
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Totals section (bottom)
        totals_frame = ttk.Frame(main_frame)
        totals_frame.pack(fill="x", pady=(0, 10))
        
        # Totals labels (right aligned like in the image)
        totals_inner = ttk.Frame(totals_frame)
        totals_inner.pack(side="right")
        
        ttk.Label(totals_inner, text="Totals", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="e", padx=(0, 10))
        
        self.total_income_var = tk.StringVar(value="0.00")
        self.total_expense_var = tk.StringVar(value="0.00")
        
        ttk.Label(totals_inner, textvariable=self.total_income_var, font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="e", padx=(0, 10))
        ttk.Label(totals_inner, textvariable=self.total_expense_var, font=("Segoe UI", 10, "bold")).grid(row=0, column=2, sticky="e", padx=(0, 10))
        
        # Bottom buttons
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill="x")
        
        # Add line button
        add_btn = ttk.Button(bottom_frame, text="Add Line", command=self.add_split_line, bootstyle=SUCCESS)
        add_btn.pack(side="left", padx=(0, 10))
        
        # Remove line button
        remove_btn = ttk.Button(bottom_frame, text="Remove Line", command=self.remove_split_line, bootstyle=WARNING)
        remove_btn.pack(side="left", padx=(0, 10))
        
        # Save button (right side)
        save_btn = ttk.Button(bottom_frame, text="Save Split", command=self.save_split, bootstyle=PRIMARY)
        save_btn.pack(side="right")
        
        # Bind double-click for editing
        self.tree.bind("<Double-1>", self.edit_line)
        
        # Add initial line if we have transaction data
        if self.transaction_data:
            self.add_initial_line()
    
    def load_data(self):
        """Load categories and accounts"""
        try:
            # Load categories
            categories = self.category_model.get_all()
            self.categories = {cat['name']: cat['id'] for cat in categories}
            
            # Load accounts
            accounts = self.account_model.get_all_accounts()
            self.accounts = {acc['name']: acc['id'] for acc in accounts}
            
        except Exception as e:
            print(f"Error loading data: {e}")
    
    def load_from_transaction(self):
        """Load data from the original transaction"""
        if self.transaction_data:
            # Set date and reference
            self.date_var.set(self.transaction_data.get('date', ''))
            self.ref_var.set(self.transaction_data.get('description', '')[:20])
            
            # Store total amount
            self.total_amount = abs(float(self.transaction_data.get('amount', 0)))
    
    def add_initial_line(self):
        """Add the first line with the original transaction amount"""
        if self.transaction_data:
            amount = abs(float(self.transaction_data.get('amount', 0)))
            transaction_type = self.transaction_data.get('type', 'expense').lower()
            
            # Determine if it's income or expense
            income_amount = f"{amount:.2f}" if transaction_type == 'income' else ""
            expense_amount = f"{amount:.2f}" if transaction_type == 'expense' else ""
            
            # Add to tree
            self.tree.insert("", "end", values=(
                self.transaction_data.get('category_name', 'Uncategorized'),
                self.transaction_data.get('description', ''),
                income_amount,
                expense_amount,
                "15%"  # Default GST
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

                # Add to tree
                self.tree.insert("", "end", values=(
                    line.get('category_name', 'Uncategorized'),
                    line.get('description', ''),
                    income_amount,
                    expense_amount,
                    "15%"  # Default GST
                ))

            self.update_totals()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load split transaction: {str(e)}")

    def add_split_line(self):
        """Add a new split line"""
        # Create a simple dialog for adding a line
        line_dialog = tk.Toplevel(self.dialog)
        line_dialog.title("Add Split Line")
        line_dialog.geometry("400x300")
        line_dialog.transient(self.dialog)
        line_dialog.grab_set()

        # Variables
        category_var = tk.StringVar()
        notes_var = tk.StringVar()
        amount_var = tk.StringVar()
        type_var = tk.StringVar(value="expense")
        gst_var = tk.StringVar(value="15%")

        # Form
        form_frame = ttk.Frame(line_dialog, padding=20)
        form_frame.pack(fill="both", expand=True)

        # Category
        ttk.Label(form_frame, text="Category:").grid(row=0, column=0, sticky="w", pady=5)
        category_combo = ttk.Combobox(form_frame, textvariable=category_var, values=list(self.categories.keys()))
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

        # GST
        ttk.Label(form_frame, text="GST:").grid(row=4, column=0, sticky="w", pady=5)
        gst_combo = ttk.Combobox(form_frame, textvariable=gst_var, values=["0%", "15%"], width=10)
        gst_combo.grid(row=4, column=1, sticky="w", pady=5, padx=(10, 0))

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)

        def add_line():
            try:
                amount = float(amount_var.get())
                transaction_type = type_var.get()

                # Determine income/expense columns
                income_amount = f"{amount:.2f}" if transaction_type == "income" else ""
                expense_amount = f"{amount:.2f}" if transaction_type == "expense" else ""

                # Add to tree
                self.tree.insert("", "end", values=(
                    category_var.get() or "Uncategorized",
                    notes_var.get(),
                    income_amount,
                    expense_amount,
                    gst_var.get()
                ))

                self.update_totals()
                line_dialog.destroy()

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

    def edit_line(self, event):
        """Edit selected line on double-click"""
        selection = self.tree.selection()
        if not selection:
            return

        item = selection[0]
        values = self.tree.item(item, "values")

        # Create edit dialog (similar to add_split_line but pre-filled)
        line_dialog = tk.Toplevel(self.dialog)
        line_dialog.title("Edit Split Line")
        line_dialog.geometry("400x300")
        line_dialog.transient(self.dialog)
        line_dialog.grab_set()

        # Variables with current values
        category_var = tk.StringVar(value=values[0])
        notes_var = tk.StringVar(value=values[1])

        # Determine amount and type from income/expense columns
        income_val = values[2]
        expense_val = values[3]

        if income_val:
            amount_var = tk.StringVar(value=income_val)
            type_var = tk.StringVar(value="income")
        else:
            amount_var = tk.StringVar(value=expense_val)
            type_var = tk.StringVar(value="expense")

        gst_var = tk.StringVar(value=values[4])

        # Form (same as add_split_line)
        form_frame = ttk.Frame(line_dialog, padding=20)
        form_frame.pack(fill="both", expand=True)

        # Category
        ttk.Label(form_frame, text="Category:").grid(row=0, column=0, sticky="w", pady=5)
        category_combo = ttk.Combobox(form_frame, textvariable=category_var, values=list(self.categories.keys()))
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

        # GST
        ttk.Label(form_frame, text="GST:").grid(row=4, column=0, sticky="w", pady=5)
        gst_combo = ttk.Combobox(form_frame, textvariable=gst_var, values=["0%", "15%"], width=10)
        gst_combo.grid(row=4, column=1, sticky="w", pady=5, padx=(10, 0))

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)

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
                    expense_amount,
                    gst_var.get()
                ))

                self.update_totals()
                line_dialog.destroy()

            except ValueError:
                messagebox.showerror("Error", "Please enter a valid amount")

        ttk.Button(button_frame, text="Update", command=update_line, bootstyle=SUCCESS).pack(side="left", padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=line_dialog.destroy, bootstyle=SECONDARY).pack(side="left")

    def update_totals(self):
        """Update the totals display"""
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

        self.total_income_var.set(f"{total_income:.2f}")
        self.total_expense_var.set(f"{total_expense:.2f}")

    def save_split(self):
        """Save the split transaction"""
        try:
            # Validate we have lines
            if not self.tree.get_children():
                messagebox.showerror("Error", "Please add at least one split line")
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
                # Create new split transaction
                if self.transaction_data:
                    parent_transaction_id = self.transaction_data.get('id')
                    account_id = self.transaction_data.get('account_id', 1)
                else:
                    parent_transaction_id = None
                    account_id = 1  # Default account

                split_id = self.split_transaction_model.create_split_transaction(
                    parent_transaction_id=parent_transaction_id,
                    date=date_str,
                    description=f"Split: {ref_str}",
                    total_amount=total_amount,
                    account_id=account_id,
                    transaction_type="expense",  # Default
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
