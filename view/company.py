import datetime
import tkinter as tk

import ttkbootstrap as ttk
from ttkbootstrap.constants import *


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
        
        company_label = ttk.Label(top_bar, text=self.company_name, font=("Helvetica", 16, "bold"))
        company_label.pack(side="left")
        
        close_button = ttk.Button(top_bar, text="Close Company", bootstyle=SECONDARY,
                                 command=self.close_callback)
        close_button.pack(side="right")
        
        # Summary frame
        summary_frame = ttk.Labelframe(main_frame, text="Financial Summary", padding=10)
        summary_frame.pack(fill="x", pady=5)
        
        # Summary labels
        summary_inner = ttk.Frame(summary_frame)
        summary_inner.pack(fill="x")
        
        ttk.Label(summary_inner, text="Total Income:").grid(row=0, column=0, sticky="w", padx=5)
        self.income_label = ttk.Label(summary_inner, text="$0.00", bootstyle=SUCCESS)
        self.income_label.grid(row=0, column=1, sticky="w", padx=5)
        
        ttk.Label(summary_inner, text="Total Expenses:").grid(row=0, column=2, sticky="w", padx=5)
        self.expenses_label = ttk.Label(summary_inner, text="$0.00", bootstyle=DANGER)
        self.expenses_label.grid(row=0, column=3, sticky="w", padx=5)
        
        ttk.Label(summary_inner, text="Balance:").grid(row=0, column=4, sticky="w", padx=5)
        self.balance_label = ttk.Label(summary_inner, text="$0.00")
        self.balance_label.grid(row=0, column=5, sticky="w", padx=5)
        
        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=5)
        
        add_button = ttk.Button(button_frame, text="Add Transaction", bootstyle=SUCCESS,
                               command=self.add_transaction)
        add_button.pack(side="left", padx=5)
        
        edit_button = ttk.Button(button_frame, text="Edit Transaction", bootstyle=INFO,
                                command=self.edit_transaction)
        edit_button.pack(side="left", padx=5)
        
        delete_button = ttk.Button(button_frame, text="Delete Transaction", bootstyle=DANGER,
                                  command=self.delete_transaction)
        delete_button.pack(side="left", padx=5)
        
        import_button = ttk.Button(button_frame, text="Import File", bootstyle=PRIMARY,
                                  command=self.import_file)
        import_button.pack(side="left", padx=5)
        
        report_button = ttk.Button(button_frame, text="Generate Report", bootstyle=WARNING,
                                  command=self.generate_report)
        report_button.pack(side="left", padx=5)
        
        share_button = ttk.Button(button_frame, text="Share", bootstyle=SECONDARY,
                                 command=self.share_data)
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
