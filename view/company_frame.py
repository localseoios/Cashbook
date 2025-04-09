import datetime
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *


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
        
        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=10)
        
        # Transaction buttons
        add_button = ttk.Button(button_frame, text="Add Transaction", command=self.add_transaction, bootstyle=SUCCESS)
        add_button.pack(side="left", padx=(0, 5))
        
        edit_button = ttk.Button(button_frame, text="Edit Transaction", command=self.edit_transaction)
        edit_button.pack(side="left", padx=5)
        
        delete_button = ttk.Button(button_frame, text="Delete Transaction", command=self.delete_transaction, bootstyle=DANGER)
        delete_button.pack(side="left", padx=5)
        
        # Import/Export buttons
        import_button = ttk.Button(button_frame, text="Import", command=self.import_file)
        import_button.pack(side="right", padx=(5, 0))
        
        export_button = ttk.Button(button_frame, text="Export", command=self.generate_report)
        export_button.pack(side="right", padx=5)
        
        share_button = ttk.Button(button_frame, text="Share", command=self.share_data)
        share_button.pack(side="right", padx=5)
        
        # Search frame
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill="x", pady=5)
        
        ttk.Label(search_frame, text="Search:").pack(side="left", padx=5)
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda name, index, mode: self.filter_transactions())
        
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)
        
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
        """Filter transactions based on search text"""
        search_text = self.search_var.get().lower()
        
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get transactions from manager
        if self.transaction_manager:
            transactions = self.transaction_manager.get_transactions()
            
            # Filter and add to treeview
            filtered_count = 0
            for transaction in transactions:
                # Check if search text is in any field
                if search_text in str(transaction.get('id', '')).lower() or \
                   search_text in transaction.get('date', '').lower() or \
                   search_text in transaction.get('description', '').lower() or \
                   search_text in str(transaction.get('amount', '')).lower() or \
                   search_text in transaction.get('category_name', '').lower() or \
                   search_text in transaction.get('type', '').lower() or \
                   search_text in transaction.get('account_name', '').lower():
                    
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
    
    def add_transaction(self):
        """Show dialog to add a new transaction"""
        messagebox.showinfo("Add Transaction", "This feature is not yet implemented.")
    
    def edit_transaction(self):
        """Show dialog to edit the selected transaction"""
        messagebox.showinfo("Edit Transaction", "This feature is not yet implemented.")
    
    def delete_transaction(self):
        """Delete the selected transaction"""
        messagebox.showinfo("Delete Transaction", "This feature is not yet implemented.")
    
    def import_file(self):
        """Import transactions from a file"""
        messagebox.showinfo("Import File", "This feature is not yet implemented.")
    
    def generate_report(self):
        """Generate a report of transactions"""
        messagebox.showinfo("Generate Report", "This feature is not yet implemented.")
    
    def share_data(self):
        """Share transaction data"""
        messagebox.showinfo("Share Data", "This feature is not yet implemented.")
