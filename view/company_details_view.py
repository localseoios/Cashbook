import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import sqlite3
import os
from datetime import datetime


class CompanyDetailsView:
    """
    Detailed company view with comprehensive information and analytics.
    Separate navigation page for in-depth company management.
    """
    
    def __init__(self, parent, db, company_data, on_back=None):
        self.parent = parent
        self.db = db
        self.company_data = company_data
        self.on_back = on_back
        
        # Create the detailed view
        self.create_interface()
        self.load_detailed_data()
    
    def create_interface(self):
        """Create comprehensive company details interface"""
        # Main container
        main_frame = ttk.Frame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header with navigation
        self.create_header(main_frame)
        
        # Content area with tabs
        self.create_content_tabs(main_frame)
    
    def create_header(self, parent):
        """Create header with navigation and company title"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # Back button and navigation
        nav_frame = ttk.Frame(header_frame)
        nav_frame.pack(side="left")
        
        if self.on_back:
            ttk.Button(
                nav_frame,
                text="← Back to List",
                command=self.on_back,
                bootstyle=SECONDARY
            ).pack(side="left", padx=(0, 15))
        
        # Company title and status
        title_frame = ttk.Frame(header_frame)
        title_frame.pack(side="left", fill="x", expand=True)
        
        ttk.Label(
            title_frame,
            text=self.company_data['name'],
            font=("Segoe UI", 18, "bold")
        ).pack(anchor="w")
        
        ttk.Label(
            title_frame,
            text=f"Status: {self.company_data['status']} • {self.company_data['transaction_count']:,} transactions",
            font=("Segoe UI", 11),
            foreground="gray"
        ).pack(anchor="w", pady=(5, 0))
        
        # Action buttons
        action_frame = ttk.Frame(header_frame)
        action_frame.pack(side="right")
        
        ttk.Button(
            action_frame,
            text="📂 Open Company",
            command=self.open_company,
            bootstyle=SUCCESS
        ).pack(side="right", padx=(10, 0))
        
        ttk.Button(
            action_frame,
            text="✏️ Edit",
            command=self.edit_company,
            bootstyle=PRIMARY
        ).pack(side="right", padx=(10, 0))
    
    def create_content_tabs(self, parent):
        """Create tabbed content area"""
        # Notebook for different views
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill="both", expand=True)
        
        # Overview tab
        self.create_overview_tab()
        
        # Transactions tab
        self.create_transactions_tab()
        
        # Analytics tab
        self.create_analytics_tab()
        
        # Settings tab
        self.create_settings_tab()
    
    def create_overview_tab(self):
        """Create overview tab with key information"""
        overview_frame = ttk.Frame(self.notebook)
        self.notebook.add(overview_frame, text="📊 Overview")
        
        # Scrollable content
        canvas = tk.Canvas(overview_frame)
        scrollbar = ttk.Scrollbar(overview_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Content
        content_frame = ttk.Frame(scrollable_frame, padding=20)
        content_frame.pack(fill="both", expand=True)
        
        # Company Information Card
        info_card = ttk.LabelFrame(content_frame, text="Company Information", padding=20)
        info_card.pack(fill="x", pady=(0, 20))
        
        # Two-column layout for company info
        info_grid = ttk.Frame(info_card)
        info_grid.pack(fill="x")
        info_grid.grid_columnconfigure(0, weight=1)
        info_grid.grid_columnconfigure(1, weight=1)
        
        # Left column
        left_col = ttk.Frame(info_grid)
        left_col.grid(row=0, column=0, sticky="ew", padx=(0, 20))
        
        company_info = self.company_data['company_data']
        left_info = [
            ("Company Name:", company_info['name']),
            ("IRD Number:", company_info.get('ird_no', 'Not specified')),
            ("Email:", company_info.get('email', 'Not specified')),
            ("Phone:", company_info.get('phone', 'Not specified')),
        ]
        
        for label, value in left_info:
            self.create_info_row(left_col, label, value)
        
        # Right column
        right_col = ttk.Frame(info_grid)
        right_col.grid(row=0, column=1, sticky="ew")
        
        right_info = [
            ("Currency:", company_info.get('currency_code', 'NZD')),
            ("Created:", company_info.get('created_at', 'Unknown')),
            ("Database Size:", self.company_data['file_size_str']),
            ("Category:", company_info.get('category_name', 'Uncategorized')),
        ]
        
        for label, value in right_info:
            self.create_info_row(right_col, label, value)
        
        # Description
        if company_info.get('description'):
            desc_frame = ttk.Frame(info_card)
            desc_frame.pack(fill="x", pady=(15, 0))
            ttk.Label(desc_frame, text="Description:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
            ttk.Label(desc_frame, text=company_info['description'], font=("Segoe UI", 10), wraplength=600).pack(anchor="w", pady=(5, 0))
        
        # Quick Statistics Card
        stats_card = ttk.LabelFrame(content_frame, text="Quick Statistics", padding=20)
        stats_card.pack(fill="x", pady=(0, 20))
        
        # Statistics will be populated by load_detailed_data
        self.stats_frame = ttk.Frame(stats_card)
        self.stats_frame.pack(fill="x")
        
        # Recent Activity Card
        activity_card = ttk.LabelFrame(content_frame, text="Recent Activity", padding=20)
        activity_card.pack(fill="both", expand=True)
        
        # Activity will be populated by load_detailed_data
        self.activity_frame = ttk.Frame(activity_card)
        self.activity_frame.pack(fill="both", expand=True)
    
    def create_transactions_tab(self):
        """Create transactions overview tab"""
        trans_frame = ttk.Frame(self.notebook)
        self.notebook.add(trans_frame, text="💰 Transactions")
        
        content_frame = ttk.Frame(trans_frame, padding=20)
        content_frame.pack(fill="both", expand=True)
        
        # Transaction summary
        summary_frame = ttk.LabelFrame(content_frame, text="Transaction Summary", padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))
        
        self.transaction_summary_frame = ttk.Frame(summary_frame)
        self.transaction_summary_frame.pack(fill="x")
        
        # Recent transactions list
        recent_frame = ttk.LabelFrame(content_frame, text="Recent Transactions", padding=15)
        recent_frame.pack(fill="both", expand=True)
        
        # Transactions treeview
        columns = ("date", "description", "amount", "type")
        self.trans_tree = ttk.Treeview(recent_frame, columns=columns, show="headings", height=15)
        
        self.trans_tree.heading("date", text="Date")
        self.trans_tree.heading("description", text="Description")
        self.trans_tree.heading("amount", text="Amount")
        self.trans_tree.heading("type", text="Type")
        
        self.trans_tree.column("date", width=100)
        self.trans_tree.column("description", width=300)
        self.trans_tree.column("amount", width=120)
        self.trans_tree.column("type", width=100)
        
        # Scrollbar for transactions
        trans_scrollbar = ttk.Scrollbar(recent_frame, orient="vertical", command=self.trans_tree.yview)
        self.trans_tree.configure(yscrollcommand=trans_scrollbar.set)
        
        self.trans_tree.pack(side="left", fill="both", expand=True)
        trans_scrollbar.pack(side="right", fill="y")
    
    def create_analytics_tab(self):
        """Create analytics tab"""
        analytics_frame = ttk.Frame(self.notebook)
        self.notebook.add(analytics_frame, text="📈 Analytics")
        
        content_frame = ttk.Frame(analytics_frame, padding=20)
        content_frame.pack(fill="both", expand=True)
        
        # Placeholder for analytics
        ttk.Label(
            content_frame,
            text="📈 Analytics Dashboard",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=20)
        
        ttk.Label(
            content_frame,
            text="Advanced analytics and reporting features would be implemented here.",
            font=("Segoe UI", 11)
        ).pack()
    
    def create_settings_tab(self):
        """Create settings tab"""
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="⚙️ Settings")
        
        content_frame = ttk.Frame(settings_frame, padding=20)
        content_frame.pack(fill="both", expand=True)
        
        # Company settings
        settings_card = ttk.LabelFrame(content_frame, text="Company Settings", padding=20)
        settings_card.pack(fill="x", pady=(0, 20))
        
        ttk.Label(
            settings_card,
            text="Company configuration and preferences would be managed here.",
            font=("Segoe UI", 11)
        ).pack()
        
        # Database management
        db_card = ttk.LabelFrame(content_frame, text="Database Management", padding=20)
        db_card.pack(fill="x")
        
        db_buttons_frame = ttk.Frame(db_card)
        db_buttons_frame.pack(fill="x")
        
        ttk.Button(
            db_buttons_frame,
            text="💾 Backup Database",
            command=self.backup_database,
            bootstyle=INFO
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            db_buttons_frame,
            text="🔧 Optimize Database",
            command=self.optimize_database,
            bootstyle=WARNING
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            db_buttons_frame,
            text="📊 Database Info",
            command=self.show_database_info,
            bootstyle=SECONDARY
        ).pack(side="left")
    
    def create_info_row(self, parent, label, value):
        """Create an information row"""
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        
        ttk.Label(row, text=label, font=("Segoe UI", 10, "bold"), width=15).pack(side="left")
        ttk.Label(row, text=str(value), font=("Segoe UI", 10)).pack(side="left", padx=(10, 0))
    
    def load_detailed_data(self):
        """Load detailed data for the company"""
        try:
            db_file = self.company_data['db_filename']
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            
            # Load statistics
            self.load_statistics(cursor)
            
            # Load recent activity
            self.load_recent_activity(cursor)
            
            # Load transaction summary
            self.load_transaction_summary(cursor)
            
            # Load recent transactions
            self.load_recent_transactions(cursor)
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load detailed data: {str(e)}")
    
    def load_statistics(self, cursor):
        """Load and display statistics"""
        # Clear previous stats
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        
        try:
            # Get various statistics
            cursor.execute("SELECT COUNT(*) FROM accounts")
            account_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT SUM(current_balance) FROM accounts")
            total_balance = cursor.fetchone()[0] or 0
            
            cursor.execute("SELECT COUNT(*) FROM categories")
            category_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE type = 'income'")
            income_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE type = 'expense'")
            expense_count = cursor.fetchone()[0]
            
            # Create statistics grid
            stats_grid = ttk.Frame(self.stats_frame)
            stats_grid.pack(fill="x")
            
            stats = [
                ("Accounts", f"{account_count:,}"),
                ("Total Balance", f"${total_balance:,.2f}"),
                ("Categories", f"{category_count:,}"),
                ("Income Transactions", f"{income_count:,}"),
                ("Expense Transactions", f"{expense_count:,}"),
                ("Total Transactions", f"{self.company_data['transaction_count']:,}"),
            ]
            
            # Create 3-column layout
            for i, (label, value) in enumerate(stats):
                row = i // 3
                col = i % 3
                
                stat_frame = ttk.Frame(stats_grid)
                stat_frame.grid(row=row, column=col, sticky="ew", padx=10, pady=5)
                
                ttk.Label(stat_frame, text=label, font=("Segoe UI", 9, "bold")).pack()
                ttk.Label(stat_frame, text=value, font=("Segoe UI", 12)).pack()
            
            # Configure grid weights
            for i in range(3):
                stats_grid.grid_columnconfigure(i, weight=1)
                
        except Exception as e:
            ttk.Label(self.stats_frame, text=f"Error loading statistics: {str(e)}").pack()
    
    def load_recent_activity(self, cursor):
        """Load and display recent activity"""
        # Clear previous activity
        for widget in self.activity_frame.winfo_children():
            widget.destroy()
        
        try:
            cursor.execute("""
                SELECT date, description, amount, type 
                FROM transactions 
                ORDER BY date DESC, id DESC 
                LIMIT 5
            """)
            
            recent_transactions = cursor.fetchall()
            
            if recent_transactions:
                for date, desc, amount, tx_type in recent_transactions:
                    activity_row = ttk.Frame(self.activity_frame)
                    activity_row.pack(fill="x", pady=2)
                    
                    # Date
                    ttk.Label(activity_row, text=date, font=("Segoe UI", 9), width=12).pack(side="left")
                    
                    # Description
                    desc_text = desc[:40] + "..." if len(desc) > 40 else desc
                    ttk.Label(activity_row, text=desc_text, font=("Segoe UI", 9)).pack(side="left", padx=(10, 0))
                    
                    # Amount and type
                    amount_text = f"${amount:,.2f} ({tx_type})"
                    color = "green" if tx_type == "income" else "red"
                    ttk.Label(activity_row, text=amount_text, font=("Segoe UI", 9), foreground=color).pack(side="right")
            else:
                ttk.Label(self.activity_frame, text="No recent transactions found").pack()
                
        except Exception as e:
            ttk.Label(self.activity_frame, text=f"Error loading activity: {str(e)}").pack()
    
    def load_transaction_summary(self, cursor):
        """Load transaction summary for transactions tab"""
        # Clear previous summary
        for widget in self.transaction_summary_frame.winfo_children():
            widget.destroy()
        
        try:
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'income'")
            total_income = cursor.fetchone()[0] or 0
            
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'expense'")
            total_expenses = cursor.fetchone()[0] or 0
            
            net_income = total_income - total_expenses
            
            # Create summary display
            summary_grid = ttk.Frame(self.transaction_summary_frame)
            summary_grid.pack(fill="x")
            
            summaries = [
                ("Total Income", f"${total_income:,.2f}", "green"),
                ("Total Expenses", f"${total_expenses:,.2f}", "red"),
                ("Net Income", f"${net_income:,.2f}", "green" if net_income >= 0 else "red"),
            ]
            
            for i, (label, value, color) in enumerate(summaries):
                summary_frame = ttk.Frame(summary_grid)
                summary_frame.grid(row=0, column=i, sticky="ew", padx=20)
                
                ttk.Label(summary_frame, text=label, font=("Segoe UI", 10, "bold")).pack()
                ttk.Label(summary_frame, text=value, font=("Segoe UI", 14), foreground=color).pack()
            
            # Configure grid weights
            for i in range(3):
                summary_grid.grid_columnconfigure(i, weight=1)
                
        except Exception as e:
            ttk.Label(self.transaction_summary_frame, text=f"Error loading summary: {str(e)}").pack()
    
    def load_recent_transactions(self, cursor):
        """Load recent transactions into the treeview"""
        # Clear existing items
        for item in self.trans_tree.get_children():
            self.trans_tree.delete(item)
        
        try:
            cursor.execute("""
                SELECT date, description, amount, type 
                FROM transactions 
                ORDER BY date DESC, id DESC 
                LIMIT 50
            """)
            
            transactions = cursor.fetchall()
            
            for date, desc, amount, tx_type in transactions:
                self.trans_tree.insert(
                    "", "end",
                    values=(date, desc, f"${amount:,.2f}", tx_type.title())
                )
                
        except Exception as e:
            print(f"Error loading transactions: {e}")
    
    def open_company(self):
        """Open the company for editing"""
        messagebox.showinfo("Info", f"Opening {self.company_data['name']} for editing")
    
    def edit_company(self):
        """Edit company details"""
        messagebox.showinfo("Info", f"Editing {self.company_data['name']} details")
    
    def backup_database(self):
        """Backup the company database"""
        messagebox.showinfo("Info", "Database backup functionality would be implemented here")
    
    def optimize_database(self):
        """Optimize the company database"""
        messagebox.showinfo("Info", "Database optimization functionality would be implemented here")
    
    def show_database_info(self):
        """Show database information"""
        db_file = self.company_data['db_filename']
        file_size = os.path.getsize(db_file)
        
        info_text = f"""Database Information:
        
File: {db_file}
Size: {file_size / (1024*1024):.2f} MB
Transactions: {self.company_data['transaction_count']:,}
Status: {self.company_data['status']}"""
        
        messagebox.showinfo("Database Information", info_text)
