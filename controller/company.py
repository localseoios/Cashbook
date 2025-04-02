import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import datetime

class CompanyWindow:
    def __init__(self, root, company_name, transaction_manager, close_callback):
        self.root = root
        self.company_name = company_name
        self.transaction_manager = transaction_manager
        self.close_callback = close_callback
        
        self.root.title(f"Cashbook - {company_name}")
        self.root.geometry("1000x700")
        
        self.create_widgets()
        self.load_transactions()
        self.update_summary()
    
    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill="both", expand=True)
        
        # Top bar with company name and close button
        top_bar = ttk.Frame(main_frame)
        top_bar.pack(fill="x", pady=(0, 10))
        
        company_label = ttk.Label(top_bar, text=self.company_name, font=("Arial", 16, "bold"))
        company_label.pack(side="left")
        
        close_button = ttk.Button(top_bar, text="Close Company", command=self.close_callback)
        close_button.pack(side="right")
        
        # Summary frame
        summary_frame = ttk.LabelFrame(main_frame, text="Financial Summary")
        summary_frame.pack(fill="x", pady=5)
        
        # Summary labels
        summary_inner = ttk.Frame(summary_frame, padding=10)
        summary_inner.pack(fill="x")
        
        ttk.Label(summary_inner, text="Total Income:").grid(row=0, column=0, sticky="w", padx=5)
        self.income_label = ttk.Label(summary_inner, text="$0.00", foreground="green")
        self.income_label.grid(row=0, column=1, sticky="w", padx=5)
        
        ttk.Label(summary_inner, text="Total Expenses:").grid(row=0, column=2, sticky="w", padx=5)
        self.expenses_label = ttk.Label(summary_inner, text="$0.00", foreground="red")
        self.expenses_label.grid(row=0, column=3, sticky="w", padx=5)
        
        ttk.Label(summary_inner, text="Balance:").grid(row=0, column=4, sticky="w", padx=5)
        self.balance_label = ttk.Label(summary_inner, text="$0.00")
        self.balance_label.grid(row=0, column=5, sticky="w", padx=5)
        
        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=5)
        
        add_button = ttk.Button(button_frame, text="Add Transaction", command=self.add_transaction)
        add_button.pack(side="left", padx=5)
        
        edit_button = ttk.Button(button_frame, text="Edit Transaction", command=self.edit_transaction)
        edit_button.pack(side="left", padx=5)
        
        delete_button = ttk.Button(button_frame, text="Delete Transaction", command=self.delete_transaction)
        delete_button.pack(side="left", padx=5)
        
        import_button = ttk.Button(button_frame, text="Import File", command=self.import_file)
        import_button.pack(side="left", padx=5)
        
        report_button = ttk.Button(button_frame, text="Generate Report", command=self.generate_report)
        report_button.pack(side="left", padx=5)
        
        share_button = ttk.Button(button_frame, text="Share", command=self.share_data)
        share_button.pack(side="left", padx=5)
        
        # Search frame
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill="x", pady=5)
        
        ttk.Label(search_frame, text="Search:").pack(side="left", padx=5)
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda name, index, mode: self.filter_transactions())
        
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)
        
        # Transaction list
        transactions_frame = ttk.LabelFrame(main_frame, text="Transactions")
        transactions_frame.pack(fill="both", expand=True, pady=5)
        
        # Create treeview for transactions
        columns = ("id", "date", "description", "amount", "category", "type", "source")
        self.tree = ttk.Treeview(transactions_frame, columns=columns, show="headings")
        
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
        self.tree.column("category", width=120)
        self.tree.column("type", width=80)
        self.tree.column("source", width=80)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(transactions_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(5, 0))
    
    def load_transactions(self):
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get transactions from manager
        transactions = self.transaction_manager.get_transactions()
        
        # Add to treeview
        for transaction in transactions:
            # Format amount with currency symbol
            amount_str = f"${transaction['amount']:.2f}"
            
            # Set row tags for coloring (income=green, expense=red)
            tag = "income" if transaction["type"] == "Income" else "expense"
            
            self.tree.insert("", "end", values=(
                transaction["id"],
                transaction["date"],
                transaction["description"],
                amount_str,
                transaction["category"],
                transaction["type"],
                transaction["source"]
            ), tags=(tag,))
        
        # Configure row colors
        self.tree.tag_configure("income", foreground="green")
        self.tree.tag_configure("expense", foreground="red")
        
        self.status_var.set(f"Loaded {len(transactions)} transactions")
    
    def update_summary(self):
        # Get summary from manager
        summary = self.transaction_manager.get_balance_summary()
        
        # Update labels
        self.income_label.config(text=f"${summary['income']:.2f}")
        self.expenses_label.config(text=f"${summary['expenses']:.2f}")
        self.balance_label.config(
            text=f"${summary['balance']:.2f}",
            foreground="green" if summary['balance'] &gt;= 0 else "red"
        )
    
    def filter_transactions(self):
        search_text = self.search_var.get().lower()
        
        # If search is empty, show all transactions
        if not search_text:
            self.load_transactions()
            return
        
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get transactions from manager (without filtering in database for simplicity)
        transactions = self.transaction_manager.get_transactions()
        
        # Filter and add to treeview
        filtered_count = 0
        for transaction in transactions:
            # Check if search text is in any field
            if (search_text in str(transaction["id"]).lower() or
                search_text in transaction["date"].lower() or
                search_text in transaction["description"].lower() or
                search_text in str(transaction["amount"]).lower() or
                search_text in transaction["category"].lower() or
                search_text in transaction["type"].lower() or
                search_text in transaction["source"].lower()):
                
                # Format amount with currency symbol
                amount_str = f"${transaction['amount']:.2f}"
                
                # Set row tags for coloring (income=green, expense=red)
                tag = "income" if transaction["type"] == "Income" else "expense"
                
                self.tree.insert("", "end", values=(
                    transaction["id"],
                    transaction["date"],
                    transaction["description"],
                    amount_str,
                    transaction["category"],
                    transaction["type"],
                    transaction["source"]
                ), tags=(tag,))
                
                filtered_count += 1
        
        self.status_var.set(f"Found {filtered_count} matching transactions")
    
    def add_transaction(self):
        # Create a new window for adding a transaction
        add_window = tk.Toplevel(self.root)
        add_window.title("Add Transaction")
        add_window.geometry("400x350")
        add_window.transient(self.root)  # Set as a child window
        add_window.grab_set()  # Modal window
        
        # Create form fields
        frame = ttk.Frame(add_window, padding=20)
        frame.pack(fill="both", expand=True)
        
        # Date field
        ttk.Label(frame, text="Date:").grid(row=0, column=0, sticky="w", pady=5)
        date_var = tk.StringVar(value=datetime.datetime.now().strftime("%Y-%m-%d"))
        date_entry = ttk.Entry(frame, textvariable=date_var)
        date_entry.grid(row=0, column=1, sticky="ew", pady=5)
        
        # Description field
        ttk.Label(frame, text="Description:").grid(row=1, column=0, sticky="w", pady=5)
        desc_var = tk.StringVar()
        desc_entry = ttk.Entry(frame, textvariable=desc_var)
        desc_entry.grid(row=1, column=1, sticky="ew", pady=5)
        
        # Amount field
        ttk.Label(frame, text="Amount:").grid(row=2, column=0, sticky="w", pady=5)
        amount_var = tk.DoubleVar()
        amount_entry = ttk.Entry(frame, textvariable=amount_var)
        amount_entry.grid(row=2, column=1, sticky="ew", pady=5)
        
        # Category field
        ttk.Label(frame, text="Category:").grid(row=3, column=0, sticky="w", pady=5)
        category_var = tk.StringVar()
        categories = ["Salary", "Food", "Utilities", "Rent", "Entertainment", "Other"]
        category_combo = ttk.Combobox(frame, textvariable=category_var, values=categories)
        category_combo.grid(row=3, column=1, sticky="ew", pady=5)
        
        # Transaction type
        ttk.Label(frame, text="Type:").grid(row=4, column=0, sticky="w", pady=5)
        type_var = tk.StringVar(value="Expense")
        ttk.Radiobutton(frame, text="Income", variable=type_var, value="Income").grid(row=4, column=1, sticky="w", pady=5)
        ttk.Radiobutton(frame, text="Expense", variable=type_var, value="Expense").grid(row=5, column=1, sticky="w", pady=5)
        
        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=15)
        
        def save_transaction():
            # Validate inputs
            try:
                amount = amount_var.get()
                if amount &lt;= 0:
                    messagebox.showerror("Error", "Amount must be greater than zero")
                    return
                
                date = date_var.get()
                description = desc_var.get()
                category = category_var.get()
                transaction_type = type_var.get()
                
                # Add transaction
                self.transaction_manager.add_transaction(
                    date, description, amount, category, transaction_type
                )
                
                # Close window and refresh
                add_window.destroy()
                self.load_transactions()
                self.update_summary()
                
                self.status_var.set(f"Added new {transaction_type.lower()} transaction")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add transaction: {str(e)}")
        
        save_button = ttk.Button(button_frame, text="Save", command=save_transaction)
        save_button.pack(side="left", padx=5)
        
        cancel_button = ttk.Button(button_frame, text="Cancel", command=add_window.destroy)
        cancel_button.pack(side="left", padx=5)
        
        # Make the description field focused
        desc_entry.focus_set()