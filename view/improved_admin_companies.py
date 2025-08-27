import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import sqlite3
import os
from datetime import datetime


class ImprovedCompanyManagement:
    """
    Improved company management with list view and detailed sidebar.
    Handles 500+ companies efficiently with sorting and filtering.
    """
    
    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.selected_company = None
        self.companies_data = []
        
        # Create main container
        self.create_interface()
        self.load_companies()
    
    def create_interface(self):
        """Create the improved company management interface"""
        # Main container with two panels
        main_container = ttk.Frame(self.parent)
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Configure grid
        main_container.grid_columnconfigure(0, weight=2)  # Company list
        main_container.grid_columnconfigure(1, weight=1)  # Details panel
        main_container.grid_rowconfigure(0, weight=1)
        
        # Left panel - Company list
        self.create_company_list_panel(main_container)
        
        # Right panel - Company details
        self.create_details_panel(main_container)
    
    def create_company_list_panel(self, parent):
        """Create the company list panel with search and sorting"""
        list_panel = ttk.LabelFrame(parent, text="📋 Company Database", padding=15)
        list_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        # Header with search and controls
        header_frame = ttk.Frame(list_panel)
        header_frame.pack(fill="x", pady=(0, 15))
        
        # Search bar
        search_frame = ttk.Frame(header_frame)
        search_frame.pack(side="left", fill="x", expand=True)
        
        ttk.Label(search_frame, text="🔍 Search:", font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<KeyRelease>", self.filter_companies)
        
        # Sort options
        sort_frame = ttk.Frame(header_frame)
        sort_frame.pack(side="right")
        
        ttk.Label(sort_frame, text="Sort:", font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))
        self.sort_var = tk.StringVar(value="Recent")
        sort_combo = ttk.Combobox(
            sort_frame, 
            textvariable=self.sort_var,
            values=["Recent", "Name", "Created", "Size", "Transactions"],
            state="readonly",
            width=12
        )
        sort_combo.pack(side="left")
        sort_combo.bind("<<ComboboxSelected>>", self.sort_companies)
        
        # Company list with modern styling
        list_frame = ttk.Frame(list_panel)
        list_frame.pack(fill="both", expand=True)
        
        # Treeview for companies
        columns = ("name", "last_used", "transactions", "size", "status")
        self.company_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        # Configure columns
        self.company_tree.heading("name", text="Company Name", anchor="w")
        self.company_tree.heading("last_used", text="Last Used", anchor="center")
        self.company_tree.heading("transactions", text="Transactions", anchor="center")
        self.company_tree.heading("size", text="Size", anchor="center")
        self.company_tree.heading("status", text="Status", anchor="center")
        
        self.company_tree.column("name", width=250, anchor="w")
        self.company_tree.column("last_used", width=120, anchor="center")
        self.company_tree.column("transactions", width=100, anchor="center")
        self.company_tree.column("size", width=80, anchor="center")
        self.company_tree.column("status", width=80, anchor="center")
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.company_tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient="horizontal", command=self.company_tree.xview)
        self.company_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.company_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Bind selection event
        self.company_tree.bind("<<TreeviewSelect>>", self.on_company_select)
        self.company_tree.bind("<Double-1>", self.open_selected_company)
        
        # Configure row colors for recent access
        self.company_tree.tag_configure("recent_1", background="#e8f5e8")  # Most recent - light green
        self.company_tree.tag_configure("recent_2", background="#f0f8f0")  # Second most recent
        self.company_tree.tag_configure("recent_3", background="#f8f8f8")  # Third most recent
        self.company_tree.tag_configure("inactive", foreground="gray")     # Inactive companies
        
        # Action buttons
        button_frame = ttk.Frame(list_panel)
        button_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Button(
            button_frame, 
            text="➕ New Company", 
            command=self.create_new_company,
            bootstyle=SUCCESS
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            button_frame, 
            text="📂 Open Selected", 
            command=self.open_selected_company,
            bootstyle=PRIMARY
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            button_frame, 
            text="🔄 Refresh", 
            command=self.load_companies,
            bootstyle=SECONDARY
        ).pack(side="right")
    
    def create_details_panel(self, parent):
        """Create the company details panel"""
        details_panel = ttk.LabelFrame(parent, text="📊 Company Details", padding=15)
        details_panel.grid(row=0, column=1, sticky="nsew")
        
        # Company info section
        info_frame = ttk.LabelFrame(details_panel, text="Company Information", padding=10)
        info_frame.pack(fill="x", pady=(0, 15))
        
        self.company_name_label = ttk.Label(info_frame, text="Select a company", font=("Segoe UI", 12, "bold"))
        self.company_name_label.pack(anchor="w")
        
        self.company_details_frame = ttk.Frame(info_frame)
        self.company_details_frame.pack(fill="x", pady=(10, 0))
        
        # Statistics section
        stats_frame = ttk.LabelFrame(details_panel, text="Statistics", padding=10)
        stats_frame.pack(fill="x", pady=(0, 15))
        
        self.stats_frame = ttk.Frame(stats_frame)
        self.stats_frame.pack(fill="x")
        
        # Quick actions section
        actions_frame = ttk.LabelFrame(details_panel, text="Quick Actions", padding=10)
        actions_frame.pack(fill="x", pady=(0, 15))
        
        self.actions_frame = ttk.Frame(actions_frame)
        self.actions_frame.pack(fill="x")
        
        # Recent activity section
        activity_frame = ttk.LabelFrame(details_panel, text="Recent Activity", padding=10)
        activity_frame.pack(fill="both", expand=True)
        
        self.activity_text = tk.Text(activity_frame, height=8, wrap="word", font=("Segoe UI", 9))
        activity_scrollbar = ttk.Scrollbar(activity_frame, orient="vertical", command=self.activity_text.yview)
        self.activity_text.configure(yscrollcommand=activity_scrollbar.set)
        
        self.activity_text.pack(side="left", fill="both", expand=True)
        activity_scrollbar.pack(side="right", fill="y")
        
        # Initially show empty state
        self.show_empty_details()
    
    def load_companies(self):
        """Load companies from database with enhanced metadata"""
        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)
        
        self.companies_data = []
        
        try:
            # Get companies from registry
            companies = self.db.get_all_companies()
            
            for company in companies:
                company_data = self.get_company_metadata(company)
                if company_data:
                    self.companies_data.append(company_data)
            
            # Sort companies by default (recent first)
            self.sort_companies()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load companies: {str(e)}")
    
    def get_company_metadata(self, company):
        """Get comprehensive metadata for a company"""
        try:
            db_file = company['db_filename']
            if not os.path.exists(db_file):
                return None
            
            # Get file stats
            file_stats = os.stat(db_file)
            file_size = file_stats.st_size
            last_modified = datetime.fromtimestamp(file_stats.st_mtime)
            
            # Get database stats
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            
            # Transaction count
            cursor.execute("SELECT COUNT(*) FROM transactions")
            transaction_count = cursor.fetchone()[0]
            
            # Account count
            cursor.execute("SELECT COUNT(*) FROM accounts")
            account_count = cursor.fetchone()[0]
            
            # Total balance
            cursor.execute("SELECT SUM(current_balance) FROM accounts")
            total_balance = cursor.fetchone()[0] or 0.0
            
            # Last transaction date
            cursor.execute("SELECT MAX(date) FROM transactions")
            last_transaction = cursor.fetchone()[0] or "Never"
            
            # Get last accessed time (from metadata if available)
            try:
                cursor.execute("SELECT value FROM metadata WHERE key = 'last_accessed'")
                last_accessed_result = cursor.fetchone()
                if last_accessed_result:
                    last_accessed = datetime.fromisoformat(last_accessed_result[0])
                else:
                    last_accessed = last_modified
            except:
                last_accessed = last_modified
            
            conn.close()
            
            # Determine status
            days_since_access = (datetime.now() - last_accessed).days
            if days_since_access <= 1:
                status = "🟢 Active"
                priority = 1
            elif days_since_access <= 7:
                status = "🟡 Recent"
                priority = 2
            elif days_since_access <= 30:
                status = "🟠 Inactive"
                priority = 3
            else:
                status = "🔴 Old"
                priority = 4
            
            return {
                'name': company['name'],
                'db_filename': db_file,
                'last_accessed': last_accessed,
                'last_accessed_str': last_accessed.strftime("%Y-%m-%d %H:%M"),
                'transaction_count': transaction_count,
                'account_count': account_count,
                'total_balance': total_balance,
                'file_size': file_size,
                'file_size_str': f"{file_size / (1024*1024):.1f} MB",
                'last_transaction': last_transaction,
                'status': status,
                'priority': priority,
                'created_date': company.get('created_at', 'Unknown'),
                'ird_no': company.get('ird_no', ''),
                'email': company.get('email', ''),
                'phone': company.get('phone', ''),
                'address': company.get('address', ''),
                'description': company.get('description', ''),
                'currency_code': company.get('currency_code', 'NZD')
            }
            
        except Exception as e:
            print(f"Error getting metadata for {company['name']}: {e}")
            return None

    def sort_companies(self, event=None):
        """Sort companies based on selected criteria"""
        sort_by = self.sort_var.get()

        if sort_by == "Recent":
            self.companies_data.sort(key=lambda x: x['last_accessed'], reverse=True)
        elif sort_by == "Name":
            self.companies_data.sort(key=lambda x: x['name'].lower())
        elif sort_by == "Created":
            self.companies_data.sort(key=lambda x: x['created_date'], reverse=True)
        elif sort_by == "Size":
            self.companies_data.sort(key=lambda x: x['file_size'], reverse=True)
        elif sort_by == "Transactions":
            self.companies_data.sort(key=lambda x: x['transaction_count'], reverse=True)

        self.populate_company_list()

    def populate_company_list(self):
        """Populate the company list with sorted data"""
        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)

        # Add companies with color coding for recent access
        for i, company in enumerate(self.companies_data):
            # Determine tag for color coding
            tags = []
            if i < 3 and self.sort_var.get() == "Recent":
                tags.append(f"recent_{i+1}")
            elif company['priority'] >= 4:
                tags.append("inactive")

            self.company_tree.insert(
                "", "end",
                values=(
                    company['name'],
                    company['last_accessed_str'],
                    f"{company['transaction_count']:,}",
                    company['file_size_str'],
                    company['status']
                ),
                tags=tags
            )

    def filter_companies(self, event=None):
        """Filter companies based on search term"""
        search_term = self.search_var.get().lower()

        if not search_term:
            self.populate_company_list()
            return

        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)

        # Filter and add matching companies
        filtered_companies = [
            company for company in self.companies_data
            if search_term in company['name'].lower() or
               search_term in company.get('description', '').lower() or
               search_term in company.get('ird_no', '').lower()
        ]

        for company in filtered_companies:
            self.company_tree.insert(
                "", "end",
                values=(
                    company['name'],
                    company['last_accessed_str'],
                    f"{company['transaction_count']:,}",
                    company['file_size_str'],
                    company['status']
                )
            )

    def on_company_select(self, event=None):
        """Handle company selection"""
        selection = self.company_tree.selection()
        if not selection:
            self.show_empty_details()
            return

        # Get selected company name
        item = selection[0]
        company_name = self.company_tree.item(item, "values")[0]

        # Find company data
        self.selected_company = None
        for company in self.companies_data:
            if company['name'] == company_name:
                self.selected_company = company
                break

        if self.selected_company:
            self.show_company_details()

    def show_company_details(self):
        """Show detailed information for selected company"""
        company = self.selected_company

        # Update company name
        self.company_name_label.config(text=company['name'])

        # Clear previous details
        for widget in self.company_details_frame.winfo_children():
            widget.destroy()

        # Company information
        info_data = [
            ("📧 Email:", company.get('email', 'Not specified')),
            ("📞 Phone:", company.get('phone', 'Not specified')),
            ("🏢 IRD No:", company.get('ird_no', 'Not specified')),
            ("💰 Currency:", company.get('currency_code', 'NZD')),
            ("📅 Created:", company.get('created_date', 'Unknown')),
            ("📍 Address:", company.get('address', 'Not specified')),
        ]

        for label, value in info_data:
            row = ttk.Frame(self.company_details_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, font=("Segoe UI", 9, "bold"), width=12).pack(side="left")
            ttk.Label(row, text=str(value), font=("Segoe UI", 9)).pack(side="left", padx=(5, 0))

        # Update statistics
        self.show_company_statistics()

        # Update actions
        self.show_company_actions()

        # Update activity
        self.show_company_activity()

    def show_company_statistics(self):
        """Show company statistics"""
        company = self.selected_company

        # Clear previous stats
        for widget in self.stats_frame.winfo_children():
            widget.destroy()

        # Create statistics grid
        stats_data = [
            ("📊 Transactions", f"{company['transaction_count']:,}"),
            ("🏦 Accounts", f"{company['account_count']:,}"),
            ("💰 Total Balance", f"${company['total_balance']:,.2f}"),
            ("📁 Database Size", company['file_size_str']),
            ("🕒 Last Transaction", company['last_transaction']),
            ("📈 Status", company['status'])
        ]

        for i, (label, value) in enumerate(stats_data):
            row = i // 2
            col = i % 2

            stat_frame = ttk.Frame(self.stats_frame)
            stat_frame.grid(row=row, column=col, sticky="ew", padx=5, pady=2)

            ttk.Label(stat_frame, text=label, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            ttk.Label(stat_frame, text=value, font=("Segoe UI", 9)).pack(anchor="w")

        # Configure grid weights
        self.stats_frame.grid_columnconfigure(0, weight=1)
        self.stats_frame.grid_columnconfigure(1, weight=1)

    def show_company_actions(self):
        """Show quick action buttons"""
        # Clear previous actions
        for widget in self.actions_frame.winfo_children():
            widget.destroy()

        # Action buttons
        ttk.Button(
            self.actions_frame,
            text="📂 Open Company",
            command=self.open_selected_company,
            bootstyle=PRIMARY,
            width=15
        ).pack(fill="x", pady=2)

        ttk.Button(
            self.actions_frame,
            text="✏️ Edit Details",
            command=self.edit_selected_company,
            bootstyle=SECONDARY,
            width=15
        ).pack(fill="x", pady=2)

        ttk.Button(
            self.actions_frame,
            text="💾 Backup",
            command=self.backup_selected_company,
            bootstyle=INFO,
            width=15
        ).pack(fill="x", pady=2)

        ttk.Button(
            self.actions_frame,
            text="🗑️ Delete",
            command=self.delete_selected_company,
            bootstyle=DANGER,
            width=15
        ).pack(fill="x", pady=2)

    def show_company_activity(self):
        """Show recent activity for the company"""
        company = self.selected_company

        # Clear previous activity
        self.activity_text.delete("1.0", "end")

        try:
            # Get recent transactions
            conn = sqlite3.connect(company['db_filename'])
            cursor = conn.cursor()

            cursor.execute("""
                SELECT date, description, amount, type
                FROM transactions
                ORDER BY date DESC, id DESC
                LIMIT 10
            """)

            recent_transactions = cursor.fetchall()
            conn.close()

            if recent_transactions:
                self.activity_text.insert("end", "Recent Transactions:\n\n")
                for date, desc, amount, tx_type in recent_transactions:
                    activity_line = f"📅 {date} - {desc[:30]}{'...' if len(desc) > 30 else ''}\n"
                    activity_line += f"   💰 ${amount:,.2f} ({tx_type})\n\n"
                    self.activity_text.insert("end", activity_line)
            else:
                self.activity_text.insert("end", "No recent transactions found.")

        except Exception as e:
            self.activity_text.insert("end", f"Error loading activity: {str(e)}")

        # Disable editing
        self.activity_text.config(state="disabled")

    def show_empty_details(self):
        """Show empty state in details panel"""
        self.company_name_label.config(text="Select a company to view details")

        # Clear all detail frames
        for widget in self.company_details_frame.winfo_children():
            widget.destroy()
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        for widget in self.actions_frame.winfo_children():
            widget.destroy()

        self.activity_text.config(state="normal")
        self.activity_text.delete("1.0", "end")
        self.activity_text.insert("end", "Select a company from the list to view detailed information and recent activity.")
        self.activity_text.config(state="disabled")

    def create_new_company(self):
        """Create a new company"""
        # This would integrate with existing company creation dialog
        messagebox.showinfo("Info", "This would open the company creation wizard")

    def open_selected_company(self):
        """Open the selected company"""
        if not self.selected_company:
            messagebox.showwarning("Warning", "Please select a company first")
            return

        # Update last accessed time
        self.update_last_accessed(self.selected_company['db_filename'])

        # This would integrate with existing company opening logic
        messagebox.showinfo("Info", f"Opening {self.selected_company['name']}")

    def edit_selected_company(self):
        """Edit the selected company"""
        if not self.selected_company:
            messagebox.showwarning("Warning", "Please select a company first")
            return

        messagebox.showinfo("Info", f"Editing {self.selected_company['name']}")

    def backup_selected_company(self):
        """Backup the selected company"""
        if not self.selected_company:
            messagebox.showwarning("Warning", "Please select a company first")
            return

        messagebox.showinfo("Info", f"Backing up {self.selected_company['name']}")

    def delete_selected_company(self):
        """Delete the selected company"""
        if not self.selected_company:
            messagebox.showwarning("Warning", "Please select a company first")
            return

        if messagebox.askyesno("Confirm Delete",
                              f"Are you sure you want to delete {self.selected_company['name']}?\n\n"
                              f"This action cannot be undone."):
            messagebox.showinfo("Info", f"Would delete {self.selected_company['name']}")

    def update_last_accessed(self, db_filename):
        """Update the last accessed time for a company"""
        try:
            conn = sqlite3.connect(db_filename)
            cursor = conn.cursor()

            # Create metadata table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)

            # Update last accessed time
            current_time = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR REPLACE INTO metadata (key, value)
                VALUES ('last_accessed', ?)
            """, (current_time,))

            conn.commit()
            conn.close()

            # Refresh the company list to show updated access time
            self.load_companies()

        except Exception as e:
            print(f"Error updating last accessed time: {e}")
