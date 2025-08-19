import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime

from model.category import Category
from model.account import Account


class ImprovedTransactionDialog:
    """
    Improved transaction dialog that matches the system perfectly.
    Supports both Add and Edit modes with auto-categorization integration.
    """
    
    def __init__(self, parent, transaction_manager, mode="add", transaction_data=None):
        self.parent = parent
        self.transaction_manager = transaction_manager
        self.mode = mode  # "add" or "edit"
        self.transaction_data = transaction_data or {}
        self.result = None
        
        # Initialize models
        self.category_model = Category(transaction_manager.db_path)
        self.account_model = Account(transaction_manager.db_path)
        
        # Variables
        self.date_var = tk.StringVar()
        self.amount_var = tk.DoubleVar()
        self.description_var = tk.StringVar()
        self.type_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.account_var = tk.StringVar()
        self.reconciled_var = tk.BooleanVar()
        
        # Data storage
        self.categories = {}
        self.accounts = {}
        
        # Create dialog
        self.create_dialog()
        self.load_data()
        self.populate_fields()
    
    def create_dialog(self):
        """Create the transaction dialog"""
        title = "✏️ Edit Transaction" if self.mode == "edit" else "➕ Add New Transaction"
        
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(title)
        self.dialog.geometry("650x700")  # Increased height to show all content
        self.dialog.resizable(True, True)  # Allow resizing
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Set minimum size
        self.dialog.minsize(600, 650)

        # Center the dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (650 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (700 // 2)
        self.dialog.geometry(f"650x700+{x}+{y}")
        
        # Main frame with less padding to fit more content
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header
        self.create_header(main_frame)
        
        # Form
        self.create_form(main_frame)
        
        # Buttons
        self.create_buttons(main_frame)
        
        # Error display
        self.error_var = tk.StringVar()
        error_label = ttk.Label(main_frame, textvariable=self.error_var, foreground="red", wraplength=600)
        error_label.pack(pady=(5, 5))
    
    def create_header(self, parent):
        """Create header section"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # Title and icon
        title_text = "Edit Transaction Details" if self.mode == "edit" else "Add New Transaction"
        icon = "✏️" if self.mode == "edit" else "➕"
        
        title_label = ttk.Label(
            header_frame, 
            text=f"{icon} {title_text}", 
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(side="left")
        
        # Info label
        info_text = "Modify transaction information below" if self.mode == "edit" else "Fill in the transaction details below"
        info_label = ttk.Label(
            header_frame, 
            text=info_text, 
            font=("Segoe UI", 10),
            foreground="gray"
        )
        info_label.pack(side="left", padx=(15, 0))
    
    def create_form(self, parent):
        """Create form fields"""
        form_frame = ttk.LabelFrame(parent, text="📋 Transaction Details", padding=20)
        form_frame.pack(fill="x", pady=(0, 20))
        
        # Configure grid
        form_frame.grid_columnconfigure(1, weight=1)
        
        row = 0
        
        # Date field
        ttk.Label(form_frame, text="📅 Date:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        date_entry = ttk.Entry(form_frame, textvariable=self.date_var, width=20)
        date_entry.grid(row=row, column=1, sticky="w", pady=(0, 10))

        # Add date format hint
        ttk.Label(form_frame, text="(YYYY-MM-DD)", font=("Segoe UI", 8), foreground="gray").grid(
            row=row, column=2, sticky="w", pady=(0, 10), padx=(10, 0)
        )
        row += 1

        # Amount field
        ttk.Label(form_frame, text="💰 Amount:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        amount_entry = ttk.Entry(form_frame, textvariable=self.amount_var, width=20)
        amount_entry.grid(row=row, column=1, sticky="w", pady=(0, 10))

        # Add amount hint
        ttk.Label(form_frame, text="(Enter positive amount)", font=("Segoe UI", 8), foreground="gray").grid(
            row=row, column=2, sticky="w", pady=(0, 10), padx=(10, 0)
        )
        row += 1
        
        # Transaction type
        ttk.Label(form_frame, text="🏷️ Type:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        type_combo = ttk.Combobox(
            form_frame,
            textvariable=self.type_var,
            values=["income", "expense", "transfer"],
            state="readonly",
            width=18
        )
        type_combo.grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1

        # Account selection
        ttk.Label(form_frame, text="🏦 Account:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        self.account_combo = ttk.Combobox(
            form_frame,
            textvariable=self.account_var,
            state="readonly",
            width=30
        )
        self.account_combo.grid(row=row, column=1, sticky="ew", pady=(0, 10))
        row += 1

        # Category selection
        ttk.Label(form_frame, text="📂 Category:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        self.category_combo = ttk.Combobox(
            form_frame,
            textvariable=self.category_var,
            state="readonly",
            width=30
        )
        self.category_combo.grid(row=row, column=1, sticky="ew", pady=(0, 10))

        # Add category hint
        ttk.Label(form_frame, text="(Optional - can be auto-assigned)", font=("Segoe UI", 8), foreground="gray").grid(
            row=row, column=2, sticky="w", pady=(0, 10), padx=(10, 0)
        )
        row += 1
        
        # Description field
        ttk.Label(form_frame, text="📝 Description:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky="nw", pady=(0, 10), padx=(0, 15)
        )

        desc_frame = ttk.Frame(form_frame)
        desc_frame.grid(row=row, column=1, columnspan=2, sticky="ew", pady=(0, 10))
        desc_frame.grid_columnconfigure(0, weight=1)

        self.description_text = tk.Text(desc_frame, height=2, width=40, wrap="word", font=("Segoe UI", 9))
        desc_scrollbar = ttk.Scrollbar(desc_frame, orient="vertical", command=self.description_text.yview)
        self.description_text.configure(yscrollcommand=desc_scrollbar.set)

        self.description_text.grid(row=0, column=0, sticky="ew")
        desc_scrollbar.grid(row=0, column=1, sticky="ns")
        row += 1

        # Reconciled checkbox
        reconciled_frame = ttk.Frame(form_frame)
        reconciled_frame.grid(row=row, column=1, sticky="w", pady=(5, 0))

        reconciled_check = ttk.Checkbutton(
            reconciled_frame,
            text="✅ Mark as reconciled",
            variable=self.reconciled_var
        )
        reconciled_check.pack(side="left")
        
        # Auto-categorization info
        if self.mode == "add":
            info_frame = ttk.Frame(parent)
            info_frame.pack(fill="x", pady=(5, 0))

            info_text = ("💡 Smart Auto-Categorization: If you leave the category empty, "
                        "the system will automatically suggest categories based on similar transactions.")

            info_label = ttk.Label(
                info_frame,
                text=info_text,
                font=("Segoe UI", 9),
                foreground="blue",
                wraplength=600
            )
            info_label.pack()
    
    def create_buttons(self, parent):
        """Create action buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill="x", pady=(15, 10))
        
        # Cancel button
        cancel_btn = ttk.Button(
            button_frame, 
            text="❌ Cancel", 
            command=self.cancel,
            bootstyle=SECONDARY,
            width=15
        )
        cancel_btn.pack(side="right", padx=(10, 0))
        
        # Save button
        save_text = "💾 Update Transaction" if self.mode == "edit" else "💾 Add Transaction"
        save_btn = ttk.Button(
            button_frame, 
            text=save_text, 
            command=self.save_transaction,
            bootstyle=SUCCESS,
            width=20
        )
        save_btn.pack(side="right")
        
        # Focus on save button
        save_btn.focus_set()
    
    def load_data(self):
        """Load categories and accounts"""
        try:
            # Load categories
            categories = self.category_model.get_all_categories()
            self.categories = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
            category_names = [""] + list(self.categories.keys())  # Empty option first
            self.category_combo.config(values=category_names)
            
            # Load accounts
            accounts = self.account_model.get_all_accounts()
            self.accounts = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
            account_names = list(self.accounts.keys())
            self.account_combo.config(values=account_names)
            
        except Exception as e:
            self.error_var.set(f"Error loading data: {str(e)}")
    
    def populate_fields(self):
        """Populate fields with existing data (for edit mode)"""
        if self.mode == "edit" and self.transaction_data:
            # Set basic fields
            self.date_var.set(self.transaction_data.get('date', ''))
            self.amount_var.set(self.transaction_data.get('amount', 0.0))
            self.type_var.set(self.transaction_data.get('type', 'expense'))
            self.reconciled_var.set(bool(self.transaction_data.get('reconciled', 0)))
            
            # Set description
            description = self.transaction_data.get('description', '')
            self.description_text.delete("1.0", "end")
            self.description_text.insert("1.0", description)
            
            # Set account
            account_id = self.transaction_data.get('account_id')
            if account_id:
                for account_name, acc_id in self.accounts.items():
                    if acc_id == account_id:
                        self.account_var.set(account_name)
                        break
            
            # Set category
            category_id = self.transaction_data.get('category_id')
            if category_id:
                for category_name, cat_id in self.categories.items():
                    if cat_id == category_id:
                        self.category_var.set(category_name)
                        break
        else:
            # Set defaults for add mode
            self.date_var.set(datetime.now().strftime("%Y-%m-%d"))
            self.type_var.set("expense")
            self.amount_var.set(0.0)
            
            # Set default account if only one exists
            if len(self.accounts) == 1:
                self.account_var.set(list(self.accounts.keys())[0])
    
    def validate_input(self):
        """Validate user input"""
        try:
            # Validate date
            date_str = self.date_var.get().strip()
            if not date_str:
                raise ValueError("Date is required")
            
            # Try to parse date
            datetime.strptime(date_str, "%Y-%m-%d")
            
            # Validate amount
            amount = self.amount_var.get()
            if amount <= 0:
                raise ValueError("Amount must be greater than zero")
            
            # Validate type
            transaction_type = self.type_var.get()
            if transaction_type not in ["income", "expense", "transfer"]:
                raise ValueError("Please select a valid transaction type")
            
            # Validate account
            account_name = self.account_var.get()
            if not account_name or account_name not in self.accounts:
                raise ValueError("Please select a valid account")
            
            # Description is optional but get it
            description = self.description_text.get("1.0", "end-1c").strip()
            
            # Category is optional
            category_name = self.category_var.get()
            category_id = None
            if category_name and category_name in self.categories:
                category_id = self.categories[category_name]
            
            return {
                'date': date_str,
                'amount': amount,
                'type': transaction_type,
                'account_id': self.accounts[account_name],
                'description': description,
                'category_id': category_id,
                'reconciled': int(self.reconciled_var.get())
            }
            
        except ValueError as e:
            raise e
        except Exception as e:
            raise ValueError(f"Invalid input: {str(e)}")
    
    def save_transaction(self):
        """Save the transaction"""
        try:
            # Clear previous errors
            self.error_var.set("")
            
            # Validate input
            data = self.validate_input()
            
            if self.mode == "edit":
                # Update existing transaction
                transaction_id = self.transaction_data['id']
                self.transaction_manager.edit_transaction(
                    transaction_id=transaction_id,
                    date=data['date'],
                    amount=data['amount'],
                    account_id=data['account_id'],
                    description=data['description'],
                    category_id=data['category_id'],
                    type_name=data['type']
                )
                
                self.result = {
                    'action': 'updated',
                    'transaction_id': transaction_id,
                    'data': data
                }
                
            else:
                # Add new transaction
                transaction_id = self.transaction_manager.add_transaction(
                    date=data['date'],
                    amount=data['amount'],
                    account_id=data['account_id'],
                    description=data['description'],
                    category_id=data['category_id'],
                    type_name=data['type'],
                    reconciled=data['reconciled']
                )
                
                self.result = {
                    'action': 'added',
                    'transaction_id': transaction_id,
                    'data': data
                }
            
            # Close dialog
            self.dialog.destroy()
            
        except ValueError as e:
            self.error_var.set(str(e))
        except Exception as e:
            self.error_var.set(f"Failed to save transaction: {str(e)}")
    
    def cancel(self):
        """Cancel the dialog"""
        self.result = None
        self.dialog.destroy()
    
    def show(self):
        """Show the dialog and return result"""
        self.dialog.wait_window()
        return self.result
