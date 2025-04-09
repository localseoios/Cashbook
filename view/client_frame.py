import os
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import DANGER, INFO, PRIMARY, SUCCESS


class ClientFrame(ttk.Frame):
    """Client dashboard as a frame instead of a standalone window"""
    
    def __init__(self, parent, username, logout_callback, create_company_callback, open_company_callback):
        super().__init__(parent)
        self.parent = parent
        self.username = username
        self.logout_callback = logout_callback
        self.create_company_callback = create_company_callback
        self.open_company_callback = open_company_callback
        self.title = "Client Dashboard"
        
        self.create_widgets()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with welcome message and logout button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        welcome_label = ttk.Label(header_frame, text=f"Welcome, {self.username}", font=("Segoe UI", 16, "bold"))
        welcome_label.pack(side="left")
        
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback, bootstyle=DANGER)
        logout_button.pack(side="right")
        
        # Company management buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(0, 10))
        
        create_company_button = ttk.Button(button_frame, text="Create Company", command=self.create_company, bootstyle=SUCCESS)
        create_company_button.pack(side="left", padx=(0, 10))
        
        open_company_button = ttk.Button(button_frame, text="Open Company", command=self.open_company, bootstyle=PRIMARY)
        open_company_button.pack(side="left")
        
        # Companies frame
        companies_frame = ttk.Labelframe(main_frame, text="Your Companies")
        companies_frame.pack(fill="both", expand=True)
        
        # Create treeview for companies
        columns = ("name", "created", "transactions", "balance")
        self.company_tree = ttk.Treeview(companies_frame, columns=columns, show="headings")
        
        # Define headings
        self.company_tree.heading("name", text="Company Name")
        self.company_tree.heading("created", text="Created Date")
        self.company_tree.heading("transactions", text="Transactions")
        self.company_tree.heading("balance", text="Balance")
        
        # Define columns
        self.company_tree.column("name", width=200)
        self.company_tree.column("created", width=150)
        self.company_tree.column("transactions", width=100)
        self.company_tree.column("balance", width=100)
        
        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(companies_frame, orient="vertical", command=self.company_tree.yview)
        scrollbar_x = ttk.Scrollbar(companies_frame, orient="horizontal", command=self.company_tree.xview)
        self.company_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.company_tree.pack(fill="both", expand=True)
        
        # Load companies
        self.load_companies()
        
        # Double-click to open company
        self.company_tree.bind("<Double-1>", lambda event: self.open_company())
    
    def load_companies(self):
        """Load companies into the treeview"""
        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)
        
        # Get all company databases
        import os
        import sqlite3
        
        # Get all .db files in the current directory
        db_files = [f for f in os.listdir() if f.endswith('.db') and f != 'users.db']
        
        # Process each database file
        for db_file in db_files:
            try:
                # Extract company name from filename
                company_name = db_file.replace('.db', '').replace('_', ' ').title()
                
                # Connect to the database
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                
                # Get created date
                cursor.execute("SELECT value FROM metadata WHERE key = 'created_date'")
                result = cursor.fetchone()
                created_date = result[0] if result else "Unknown"
                
                # Get transaction count
                cursor.execute("SELECT COUNT(*) FROM transactions")
                transaction_count = cursor.fetchone()[0]
                
                # Get total balance
                cursor.execute("SELECT SUM(current_balance) FROM accounts")
                balance = cursor.fetchone()[0] or 0.0
                
                # Add to treeview
                self.company_tree.insert("", "end", values=(company_name, created_date, transaction_count, f"${balance:.2f}"))
                
                conn.close()
            except Exception as e:
                print(f"Error loading company {db_file}: {e}")
    
    def create_company(self):
        """Call the create company callback"""
        self.create_company_callback()
        
        # Refresh the company list
        self.load_companies()
    
    def open_company(self):
        """Open the selected company"""
        # Get selected item
        selected = self.company_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a company to open")
            return
        
        # Get company name
        company_name = self.company_tree.item(selected[0], "values")[0]
        
        # Call the open company callback
        self.open_company_callback(company_name)
