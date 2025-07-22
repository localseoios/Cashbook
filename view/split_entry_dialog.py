import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.category import Category
from model.split_transaction import SplitTransaction
from view.components.date_picker import DatePicker


class SplitEntryDialog:
    """Modern split transaction dialog matching the screenshot style"""
    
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
        
        # Create and show dialog
        self.create_dialog()
        self.load_data()
        
        if self.transaction_data:
            self.load_from_transaction()
        elif self.split_transaction_id:
            self.load_existing_split()
    
    def create_dialog(self):
        """Create the split entry dialog with screenshot-like interface"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("FSSFS - Cashbook Split Entry")
        self.dialog.geometry("900x700")  # Increased height to prevent button cutoff
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        self.dialog.configure(bg='#f0f0f0')
        
        # Main container
        main_frame = ttk.Frame(self.dialog, padding=10)
        main_frame.pack(fill="both", expand=True)
        
        # Header with buttons (matching screenshot)
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        # Help and Exit buttons (like in screenshot)
        help_btn = ttk.Button(header_frame, text="Help", command=self.show_help,
                             bootstyle=INFO, width=8)
        help_btn.pack(side="right", padx=(0, 5))

        exit_btn = ttk.Button(header_frame, text="Exit", command=self.close_dialog,
                             bootstyle=SECONDARY, width=8)
        exit_btn.pack(side="right", padx=(0, 5))
        
        # Transaction header info
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill="x", pady=(0, 15))
        
        # Date field with date picker
        date_label = ttk.Label(info_frame, text="Date", font=("Segoe UI", 10, "bold"))
        date_label.grid(row=0, column=0, sticky="w", padx=(0, 10))

        self.date_picker = DatePicker(info_frame, initial_date=date.today())
        self.date_picker.grid(row=0, column=1, sticky="w", padx=(0, 30))
        
        # Reference field
        ref_label = ttk.Label(info_frame, text="Ref.", font=("Segoe UI", 10, "bold"))
        ref_label.grid(row=0, column=2, sticky="w", padx=(0, 10))
        
        self.ref_entry = ttk.Entry(info_frame, textvariable=self.ref_var, width=15)
        self.ref_entry.grid(row=0, column=3, sticky="w")
        
        # Split table frame
        table_frame = ttk.Frame(main_frame)
        table_frame.pack(fill="both", expand=True, pady=(0, 15))
        
        # Create the split table (matching screenshot)
        self.create_split_table(table_frame)
        
        # Summary frame (like in screenshot)
        summary_frame = ttk.Frame(main_frame)
        summary_frame.pack(fill="x", pady=(10, 10))

        # Summary labels
        self.total_income_var = tk.StringVar(value="$0.00")
        self.total_expense_var = tk.StringVar(value="$0.00")
        self.balance_var = tk.StringVar(value="$0.00")

        ttk.Label(summary_frame, text="Total Income:", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(summary_frame, textvariable=self.total_income_var, font=("Segoe UI", 10),
                 foreground="green").pack(side="left", padx=(5, 20))

        ttk.Label(summary_frame, text="Total Expense:", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(summary_frame, textvariable=self.total_expense_var, font=("Segoe UI", 10),
                 foreground="red").pack(side="left", padx=(5, 20))

        ttk.Label(summary_frame, text="Balance:", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(summary_frame, textvariable=self.balance_var, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(5, 0))

        # Bottom buttons with proper spacing
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(15, 10))  # Added padding to prevent cutoff

        # Add Row button
        add_btn = ttk.Button(button_frame, text="Add Row", command=self.add_split_row,
                            bootstyle=SUCCESS)
        add_btn.pack(side="left", padx=(0, 10))

        # Delete Row button
        delete_btn = ttk.Button(button_frame, text="Delete Row", command=self.delete_split_row,
                               bootstyle=DANGER)
        delete_btn.pack(side="left", padx=(0, 10))

        # Calculator button
        calc_btn = ttk.Button(button_frame, text="🧮 Calculator", command=self.open_calculator,
                             bootstyle=WARNING)
        calc_btn.pack(side="left", padx=(0, 10))

        # Save button
        save_btn = ttk.Button(button_frame, text="Save Split", command=self.save_split,
                             bootstyle=PRIMARY)
        save_btn.pack(side="right")

        # Cancel button
        cancel_btn = ttk.Button(button_frame, text="Cancel", command=self.close_dialog,
                               bootstyle=SECONDARY)
        cancel_btn.pack(side="right", padx=(0, 10))
    
    def create_split_table(self, parent):
        """Create the split table matching the screenshot"""
        # Table headers
        headers_frame = ttk.Frame(parent)
        headers_frame.pack(fill="x", pady=(0, 2))
        
        # Header labels with exact styling from screenshot
        ttk.Label(headers_frame, text="Category", font=("Segoe UI", 10, "bold"), 
                 background="#e0e0e0", relief="solid", borderwidth=1, width=20).pack(side="left", fill="x", expand=True)
        ttk.Label(headers_frame, text="Notes", font=("Segoe UI", 10, "bold"), 
                 background="#e0e0e0", relief="solid", borderwidth=1, width=30).pack(side="left", fill="x", expand=True)
        ttk.Label(headers_frame, text="Income", font=("Segoe UI", 10, "bold"), 
                 background="#e0e0e0", relief="solid", borderwidth=1, width=12).pack(side="left")
        ttk.Label(headers_frame, text="Expense", font=("Segoe UI", 10, "bold"), 
                 background="#e0e0e0", relief="solid", borderwidth=1, width=12).pack(side="left")
        
        # Scrollable table area
        table_container = ttk.Frame(parent)
        table_container.pack(fill="both", expand=True)
        
        # Create treeview for split entries (using same style as transaction table)
        columns = ("category", "notes", "income", "expense")
        self.split_tree = ttk.Treeview(table_container, columns=columns, show="headings", 
                                      style="Modern.Treeview", height=12)
        
        # Configure columns to match screenshot
        self.split_tree.heading("category", text="Category", anchor="w")
        self.split_tree.heading("notes", text="Notes", anchor="w")
        self.split_tree.heading("income", text="Income", anchor="e")
        self.split_tree.heading("expense", text="Expense", anchor="e")
        
        self.split_tree.column("category", width=200, anchor="w", stretch=True, minwidth=150)
        self.split_tree.column("notes", width=300, anchor="w", stretch=True, minwidth=200)
        self.split_tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.split_tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.split_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_container, orient="horizontal", command=self.split_tree.xview)
        self.split_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack table and scrollbars
        self.split_tree.pack(side="left", fill="both", expand=True)
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        
        # Bind events for inline editing
        self.split_tree.bind("<Double-1>", self.start_inline_edit)
        self.split_tree.bind("<Button-1>", self.on_tree_click)
        self.split_tree.bind("<Return>", self.start_inline_edit)

        # Variables for inline editing
        self.editing_item = None
        self.editing_column = None
        self.edit_widget = None

        # Configure tree styling to match transaction table
        self.configure_split_tree_styling()
    
    def configure_split_tree_styling(self):
        """Configure tree styling to match the main transaction table"""
        style = ttk.Style()
        
        # Use the same modern styling as the main transaction table
        style.configure("Modern.Treeview",
                       rowheight=28,
                       fieldbackground="white",
                       borderwidth=1,
                       relief="solid",
                       font=("Segoe UI", 9))
        
        style.configure("Modern.Treeview.Heading",
                       font=("Segoe UI", 10, "bold"),
                       borderwidth=1,
                       relief="solid",
                       background="#f8f9fa",
                       foreground="#495057")
        
        # Configure row colors for income/expense
        self.split_tree.tag_configure("income", background="#f0fff0", foreground="#006400")
        self.split_tree.tag_configure("expense", background="#fff5f5", foreground="#8b0000")
        self.split_tree.tag_configure("income_alt", background="#e8f5e8", foreground="#006400")
        self.split_tree.tag_configure("expense_alt", background="#f0e8e8", foreground="#8b0000")
    
    def load_data(self):
        """Load categories and accounts"""
        # Load categories
        categories = self.category_model.get_all_categories()
        self.categories = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        
        # Load accounts
        accounts = self.account_model.get_all_accounts()
        self.accounts = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
    
    def load_from_transaction(self):
        """Load data from existing transaction for splitting"""
        if not self.transaction_data:
            return

        # Set date using date picker
        try:
            trans_date = datetime.strptime(self.transaction_data.get('date', ''), '%Y-%m-%d').date()
            self.date_picker.set_date(trans_date)
        except:
            self.date_picker.set_date(date.today())

        # Set reference (could be transaction ID or description)
        self.ref_var.set(f"TXN-{self.transaction_data.get('id', '')}")

        # Store total amount
        self.total_amount = float(self.transaction_data.get('amount', 0))

        # Add initial split row with the full amount
        initial_split = {
            'category': 'Uncategorized',
            'notes': self.transaction_data.get('description', ''),
            'amount': self.total_amount,
            'type': self.transaction_data.get('type', 'expense')
        }
        self.split_lines.append(initial_split)
        self.refresh_split_display()

        # Add a second empty row for easy splitting
        empty_split = {
            'category': 'Uncategorized',
            'notes': '',
            'amount': 0.0,
            'type': self.transaction_data.get('type', 'expense')
        }
        self.split_lines.append(empty_split)
        self.refresh_split_display()
    
    def load_existing_split(self):
        """Load existing split transaction for editing"""
        if not self.split_transaction_id:
            return
        
        try:
            split_data = self.split_transaction_model.get_split_transaction(self.split_transaction_id)
            if split_data:
                # Set date using date picker
                try:
                    split_date = datetime.strptime(split_data.get('date', ''), '%Y-%m-%d').date()
                    self.date_picker.set_date(split_date)
                except:
                    self.date_picker.set_date(date.today())

                self.ref_var.set(split_data.get('description', ''))
                self.total_amount = float(split_data.get('total_amount', 0))
                
                # Load split lines
                self.split_lines = []
                for line in split_data.get('lines', []):
                    split_line = {
                        'category': line.get('category_name', 'Uncategorized'),
                        'notes': line.get('description', ''),
                        'amount': float(line.get('amount', 0)),
                        'type': 'income' if line.get('amount', 0) > 0 else 'expense'
                    }
                    self.split_lines.append(split_line)
                
                self.refresh_split_display()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load split transaction: {str(e)}")
    
    def refresh_split_display(self):
        """Refresh the split table display"""
        # Clear existing items
        for item in self.split_tree.get_children():
            self.split_tree.delete(item)
        
        # Add split lines to tree
        for i, split_line in enumerate(self.split_lines):
            amount = split_line['amount']
            split_type = split_line['type']
            
            # Format amounts
            income_amount = f"${amount:.2f}" if split_type == 'income' else ""
            expense_amount = f"${amount:.2f}" if split_type == 'expense' else ""
            
            # Determine row tag for styling
            row_tag = split_type
            if i % 2 == 1:
                row_tag = f"{split_type}_alt"
            
            # Insert row
            self.split_tree.insert("", "end", values=(
                split_line['category'],
                split_line['notes'],
                income_amount,
                expense_amount
            ), tags=(row_tag,))

        # Update summary
        self.update_summary()

    def update_summary(self):
        """Update the summary totals"""
        total_income = sum(line['amount'] for line in self.split_lines if line['type'] == 'income')
        total_expense = sum(line['amount'] for line in self.split_lines if line['type'] == 'expense')
        balance = total_income - total_expense

        self.total_income_var.set(f"${total_income:.2f}")
        self.total_expense_var.set(f"${total_expense:.2f}")
        self.balance_var.set(f"${balance:.2f}")

    def on_tree_click(self, event):
        """Handle tree click events"""
        if self.edit_widget:
            self.finish_inline_edit()

    def start_inline_edit(self, event=None):
        """Start inline editing of selected cell"""
        selection = self.split_tree.selection()
        if not selection:
            return

        item = selection[0]
        column = self.split_tree.identify_column(event.x) if event else "#1"

        # Convert column number to column name
        column_map = {"#1": "category", "#2": "notes", "#3": "income", "#4": "expense"}
        column_name = column_map.get(column, "category")

        # Don't edit income/expense columns directly - use amount dialog
        if column_name in ["income", "expense"]:
            self.edit_amount_inline(item)
            return

        self.editing_item = item
        self.editing_column = column_name

        # Get current value
        row_index = self.split_tree.index(item)
        if row_index < len(self.split_lines):
            current_value = self.split_lines[row_index].get(column_name, "")
        else:
            current_value = ""

        # Get cell position
        bbox = self.split_tree.bbox(item, column)
        if not bbox:
            return

        x, y, width, height = bbox

        # Create edit widget based on column
        if column_name == "category":
            self.edit_widget = ttk.Combobox(self.split_tree, values=list(self.categories.keys()),
                                           state="readonly")
            self.edit_widget.set(current_value)
        else:  # notes
            self.edit_widget = ttk.Entry(self.split_tree)
            self.edit_widget.insert(0, current_value)

        # Position and show edit widget
        self.edit_widget.place(x=x, y=y, width=width, height=height)
        self.edit_widget.focus_set()
        self.edit_widget.bind("<Return>", lambda e: self.finish_inline_edit())
        self.edit_widget.bind("<Escape>", lambda e: self.cancel_inline_edit())
        self.edit_widget.bind("<FocusOut>", lambda e: self.finish_inline_edit())

    def edit_amount_inline(self, item):
        """Edit amount with type selection"""
        row_index = self.split_tree.index(item)
        if row_index >= len(self.split_lines):
            return

        # Create simple amount dialog
        amount_dialog = tk.Toplevel(self.dialog)
        amount_dialog.title("Edit Amount")
        amount_dialog.geometry("300x150")
        amount_dialog.transient(self.dialog)
        amount_dialog.grab_set()

        frame = ttk.Frame(amount_dialog, padding=20)
        frame.pack(fill="both", expand=True)

        # Amount field
        ttk.Label(frame, text="Amount:").grid(row=0, column=0, sticky="w", pady=5)
        amount_var = tk.DoubleVar(value=self.split_lines[row_index]['amount'])
        amount_entry = ttk.Entry(frame, textvariable=amount_var)
        amount_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)

        # Type selection
        ttk.Label(frame, text="Type:").grid(row=1, column=0, sticky="w", pady=5)
        type_var = tk.StringVar(value=self.split_lines[row_index]['type'])
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)

        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")
        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(20, 0))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=(20, 0), sticky="ew")

        def save_amount():
            self.split_lines[row_index]['amount'] = amount_var.get()
            self.split_lines[row_index]['type'] = type_var.get()
            self.refresh_split_display()
            amount_dialog.destroy()

        ttk.Button(button_frame, text="Save", command=save_amount, bootstyle=SUCCESS).pack(side="right", padx=(10, 0))
        ttk.Button(button_frame, text="Cancel", command=amount_dialog.destroy, bootstyle=SECONDARY).pack(side="right")

        frame.columnconfigure(1, weight=1)
        amount_entry.focus_set()

    def finish_inline_edit(self):
        """Finish inline editing and save changes"""
        if not self.edit_widget or not self.editing_item:
            return

        # Get new value
        new_value = self.edit_widget.get()

        # Update split line
        row_index = self.split_tree.index(self.editing_item)
        if row_index < len(self.split_lines):
            self.split_lines[row_index][self.editing_column] = new_value
            self.refresh_split_display()

        # Clean up
        self.cancel_inline_edit()

    def cancel_inline_edit(self):
        """Cancel inline editing"""
        if self.edit_widget:
            self.edit_widget.destroy()
            self.edit_widget = None
        self.editing_item = None
        self.editing_column = None

    def add_split_row(self):
        """Add a new split row"""
        # Add empty row for inline editing
        new_split = {
            'category': 'Uncategorized',
            'notes': '',
            'amount': 0.0,
            'type': 'expense'
        }
        self.split_lines.append(new_split)
        self.refresh_split_display()

        # Auto-select the new row for editing
        children = self.split_tree.get_children()
        if children:
            last_item = children[-1]
            self.split_tree.selection_set(last_item)
            self.split_tree.focus(last_item)
    
    def edit_split_row(self, event=None):
        """Edit selected split row"""
        selection = self.split_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a row to edit")
            return
        
        # Get selected row index
        selected_item = selection[0]
        row_index = self.split_tree.index(selected_item)
        
        self.show_split_row_dialog(row_index)
    
    def delete_split_row(self):
        """Delete selected split row"""
        selection = self.split_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a row to delete")
            return
        
        if len(self.split_lines) <= 1:
            messagebox.showwarning("Warning", "Cannot delete the last split row")
            return
        
        # Get selected row index
        selected_item = selection[0]
        row_index = self.split_tree.index(selected_item)
        
        # Remove from split lines
        del self.split_lines[row_index]
        self.refresh_split_display()
        self.update_summary()

    def show_split_row_dialog(self, row_index=None):
        """Show dialog for adding/editing split row"""
        # Create dialog
        row_dialog = tk.Toplevel(self.dialog)
        row_dialog.title("Split Row Entry")
        row_dialog.geometry("500x300")
        row_dialog.transient(self.dialog)
        row_dialog.grab_set()

        # Main frame
        main_frame = ttk.Frame(row_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Variables
        category_var = tk.StringVar()
        notes_var = tk.StringVar()
        amount_var = tk.DoubleVar()
        type_var = tk.StringVar(value="expense")

        # Load existing data if editing
        if row_index is not None and row_index < len(self.split_lines):
            split_line = self.split_lines[row_index]
            category_var.set(split_line['category'])
            notes_var.set(split_line['notes'])
            amount_var.set(split_line['amount'])
            type_var.set(split_line['type'])

        # Category selection
        ttk.Label(main_frame, text="Category:").grid(row=0, column=0, sticky="w", pady=5)
        category_combo = ttk.Combobox(main_frame, textvariable=category_var,
                                     values=list(self.categories.keys()), state="readonly")
        category_combo.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)

        # Notes field
        ttk.Label(main_frame, text="Notes:").grid(row=1, column=0, sticky="w", pady=5)
        notes_entry = ttk.Entry(main_frame, textvariable=notes_var)
        notes_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)

        # Amount field
        ttk.Label(main_frame, text="Amount:").grid(row=2, column=0, sticky="w", pady=5)
        amount_entry = ttk.Entry(main_frame, textvariable=amount_var)
        amount_entry.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=5)

        # Type selection
        ttk.Label(main_frame, text="Type:").grid(row=3, column=0, sticky="w", pady=5)
        type_frame = ttk.Frame(main_frame)
        type_frame.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)

        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")
        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(20, 0))

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=(20, 0), sticky="ew")

        def save_row():
            try:
                category = category_var.get()
                notes = notes_var.get()
                amount = amount_var.get()
                trans_type = type_var.get()

                if not category:
                    messagebox.showerror("Error", "Please select a category")
                    return

                if amount <= 0:
                    messagebox.showerror("Error", "Amount must be greater than zero")
                    return

                split_line = {
                    'category': category,
                    'notes': notes,
                    'amount': amount,
                    'type': trans_type
                }

                if row_index is not None:
                    # Update existing row
                    self.split_lines[row_index] = split_line
                else:
                    # Add new row
                    self.split_lines.append(split_line)

                self.refresh_split_display()
                self.update_summary()
                row_dialog.destroy()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to save row: {str(e)}")

        ttk.Button(button_frame, text="Save", command=save_row, bootstyle=SUCCESS).pack(side="right", padx=(10, 0))
        ttk.Button(button_frame, text="Cancel", command=row_dialog.destroy, bootstyle=SECONDARY).pack(side="right")

        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        row_dialog.columnconfigure(0, weight=1)
        row_dialog.rowconfigure(0, weight=1)

    def save_split(self):
        """Save the split transaction"""
        try:
            if not self.split_lines:
                messagebox.showerror("Error", "Please add at least one split line")
                return

            # Validate split totals
            total_split = sum(line['amount'] for line in self.split_lines)
            if self.total_amount > 0 and abs(total_split - self.total_amount) > 0.01:
                result = messagebox.askyesno("Warning",
                    f"Split total (${total_split:.2f}) doesn't match transaction amount (${self.total_amount:.2f}). Continue anyway?")
                if not result:
                    return

            # Prepare split data
            date_str = self.date_picker.get_date().strftime('%Y-%m-%d')
            ref_str = self.ref_var.get()

            if not date_str:
                messagebox.showerror("Error", "Please select a date")
                return

            # Convert split lines to the format expected by the model
            model_split_lines = []
            for line in self.split_lines:
                # Find category ID
                category_id = self.categories.get(line['category'])
                if not category_id:
                    category_id = None  # Uncategorized

                model_line = {
                    'category_id': category_id,
                    'account_id': None,  # Use default account
                    'amount': line['amount'],
                    'description': line['notes']
                }
                model_split_lines.append(model_line)

            # Save split transaction
            if self.split_transaction_id:
                # Update existing split
                success = self.split_transaction_model.update_split_transaction(
                    self.split_transaction_id, date_str, ref_str, total_split,
                    model_split_lines, ""
                )
                if success:
                    messagebox.showinfo("Success", "Split transaction updated successfully!")
            else:
                # Create new split
                parent_transaction_id = self.transaction_data.get('id') if self.transaction_data else None
                account_id = self.transaction_data.get('account_id') if self.transaction_data else 1
                transaction_type = "expense"  # Default type

                split_id = self.split_transaction_model.create_split_transaction(
                    parent_transaction_id, date_str, ref_str, total_split,
                    account_id, transaction_type, model_split_lines, "current_user", ""
                )
                if split_id:
                    messagebox.showinfo("Success", "Split transaction created successfully!")

            # Call callback and close
            if self.callback:
                self.callback()

            self.close_dialog()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save split transaction: {str(e)}")

    def show_help(self):
        """Show help information for split transactions"""
        help_text = """
🔀 SPLIT TRANSACTION HELP

OVERVIEW:
Split transactions allow you to divide a single transaction across multiple categories.

HOW TO USE:
1. Enter the transaction date and reference
2. Add split rows using "Add Row" button
3. For each row:
   - Select a category from dropdown
   - Enter notes/description
   - Enter amount
   - Choose Income or Expense type
4. Use the calculator for quick calculations
5. Check the summary totals at bottom
6. Click "Save Split" when done

TIPS:
• Total split amounts should equal original transaction amount
• Use calculator button for quick calculations
• Income amounts show in green, expenses in red
• Split transactions will show as "Split" in main transaction table

KEYBOARD SHORTCUTS:
• Double-click row to edit
• Tab to navigate between fields
• Enter to save row changes
        """

        # Create help dialog
        help_dialog = tk.Toplevel(self.dialog)
        help_dialog.title("Split Transaction Help")
        help_dialog.geometry("600x500")
        help_dialog.transient(self.dialog)
        help_dialog.grab_set()

        # Help content
        help_frame = ttk.Frame(help_dialog, padding=20)
        help_frame.pack(fill="both", expand=True)

        # Help text
        help_label = ttk.Label(help_frame, text=help_text, font=("Segoe UI", 10),
                              justify="left", wraplength=550)
        help_label.pack(fill="both", expand=True)

        # Close button
        close_btn = ttk.Button(help_frame, text="Close", command=help_dialog.destroy,
                              bootstyle=SECONDARY)
        close_btn.pack(pady=(20, 0))

    def open_calculator(self):
        """Open Windows calculator for easy calculations"""
        try:
            import subprocess
            subprocess.Popen("calc.exe")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open calculator: {str(e)}")

    def close_dialog(self):
        """Close the dialog"""
        if hasattr(self, 'dialog'):
            self.dialog.destroy()
