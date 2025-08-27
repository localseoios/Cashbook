import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import sqlite3
import os
from datetime import datetime


class SimpleCompanyList:
    """
    Simple, effective company list interface.
    Minimal design, maximum performance for handling many companies.
    """
    
    def __init__(self, parent, db, on_company_select=None):
        self.parent = parent
        self.db = db
        self.on_company_select = on_company_select
        self.companies_data = []
        
        # Create the interface
        self.create_interface()
        self.load_companies()
    
    def create_interface(self):
        """Create simple, clean interface"""
        # Main container
        main_frame = ttk.Frame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Header with search and sort
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Search
        search_frame = ttk.Frame(header_frame)
        search_frame.pack(side="left", fill="x", expand=True)
        
        ttk.Label(search_frame, text="🔍 Search:", font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left", padx=(0, 15))
        self.search_entry.bind("<KeyRelease>", self.filter_companies)
        
        # Sort
        sort_frame = ttk.Frame(header_frame)
        sort_frame.pack(side="right")
        
        ttk.Label(sort_frame, text="Sort:", font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))
        self.sort_var = tk.StringVar(value="Name")
        sort_combo = ttk.Combobox(
            sort_frame,
            textvariable=self.sort_var,
            values=["Name", "Recent", "Size", "Transactions"],
            state="readonly",
            width=12
        )
        sort_combo.pack(side="left")
        sort_combo.bind("<<ComboboxSelected>>", self.sort_companies)
        
        # Company list
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True)
        
        # Enhanced treeview with more company details
        columns = ("name", "ird_no", "status", "transactions", "size", "currency")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=20)

        # Configure columns with better information
        self.tree.heading("name", text="Company Name", anchor="w")
        self.tree.heading("ird_no", text="IRD No", anchor="center")
        self.tree.heading("status", text="Status", anchor="center")
        self.tree.heading("transactions", text="Transactions", anchor="center")
        self.tree.heading("size", text="Size", anchor="center")
        self.tree.heading("currency", text="Currency", anchor="center")

        self.tree.column("name", width=250, anchor="w")
        self.tree.column("ird_no", width=120, anchor="center")
        self.tree.column("status", width=100, anchor="center")
        self.tree.column("transactions", width=100, anchor="center")
        self.tree.column("size", width=80, anchor="center")
        self.tree.column("currency", width=80, anchor="center")
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack with grid
        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Bind events
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Configure row colors for visual feedback
        self.tree.tag_configure("recent", background="#e8f5e8")
        self.tree.tag_configure("active", background="#e6f3ff")
        self.tree.tag_configure("inactive", foreground="gray")
        
        # Action buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))
        
        ttk.Button(
            button_frame,
            text="📂 Open",
            command=self.open_company,
            bootstyle=SUCCESS,
            width=12
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text=" Refresh",
            command=self.load_companies,
            bootstyle=SECONDARY,
            width=12
        ).pack(side="right")
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, font=("Segoe UI", 9))
        status_bar.pack(fill="x", pady=(5, 0))
    
    def load_companies(self):
        """Load companies efficiently"""
        self.status_var.set("Loading companies...")
        
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.companies_data = []
        
        try:
            companies = self.db.get_all_companies()
            
            for company in companies:
                company_data = self.get_company_stats(company)
                if company_data:
                    self.companies_data.append(company_data)
            
            # Sort and populate
            self.sort_companies()
            
            self.status_var.set(f"Loaded {len(self.companies_data)} companies")
            
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")
            messagebox.showerror("Error", f"Failed to load companies: {str(e)}")
    
    def get_company_stats(self, company):
        """Get basic stats for a company efficiently"""
        try:
            db_file = company['db_filename']
            if not os.path.exists(db_file):
                return None
            
            # Get file size
            file_size = os.path.getsize(db_file)
            file_size_str = f"{file_size / (1024*1024):.1f} MB"
            
            # Get basic stats from database
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            
            # Transaction count
            cursor.execute("SELECT COUNT(*) FROM transactions")
            transaction_count = cursor.fetchone()[0]
            
            # Check last accessed time for status
            try:
                cursor.execute("SELECT value FROM metadata WHERE key = 'last_accessed'")
                result = cursor.fetchone()
                if result:
                    last_accessed = datetime.fromisoformat(result[0])
                    days_since = (datetime.now() - last_accessed).days
                    if days_since <= 7:
                        status = "🟢 Active"
                        tag = "active"
                    elif days_since <= 30:
                        status = "🟡 Recent"
                        tag = "recent"
                    else:
                        status = "⚪ Inactive"
                        tag = "inactive"
                else:
                    status = "⚪ New"
                    tag = ""
            except:
                status = "⚪ Unknown"
                tag = ""
            
            conn.close()
            
            return {
                'name': company['name'],
                'db_filename': db_file,
                'transaction_count': transaction_count,
                'file_size': file_size,
                'file_size_str': file_size_str,
                'status': status,
                'tag': tag,
                'ird_no': company.get('ird_no', ''),
                'currency_code': company.get('currency_code', 'NZD'),
                'created_at': company.get('created_at', ''),
                'company_data': company  # Store full company data
            }
            
        except Exception as e:
            print(f"Error getting stats for {company['name']}: {e}")
            return None
    
    def sort_companies(self, event=None):
        """Sort companies based on selected criteria"""
        sort_by = self.sort_var.get()
        
        if sort_by == "Name":
            self.companies_data.sort(key=lambda x: x['name'].lower())
        elif sort_by == "Recent":
            # Sort by file modification time as proxy for recent access
            self.companies_data.sort(key=lambda x: os.path.getmtime(x['db_filename']), reverse=True)
        elif sort_by == "Size":
            self.companies_data.sort(key=lambda x: x['file_size'], reverse=True)
        elif sort_by == "Transactions":
            self.companies_data.sort(key=lambda x: x['transaction_count'], reverse=True)
        
        self.populate_list()
    
    def populate_list(self):
        """Populate the list with sorted data"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Add companies
        for company in self.companies_data:
            tags = [company['tag']] if company['tag'] else []
            
            self.tree.insert(
                "", "end",
                values=(
                    company['name'],
                    company.get('ird_no', 'Not set'),
                    company['status'],
                    f"{company['transaction_count']:,}",
                    company['file_size_str'],
                    company.get('currency_code', 'NZD')
                ),
                tags=tags
            )
    
    def filter_companies(self, event=None):
        """Filter companies based on search term"""
        search_term = self.search_var.get().lower()
        
        if not search_term:
            self.populate_list()
            return
        
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Filter and add matching companies
        filtered = [
            company for company in self.companies_data
            if search_term in company['name'].lower() or
               search_term in company.get('ird_no', '').lower()
        ]
        
        for company in filtered:
            tags = [company['tag']] if company['tag'] else []
            
            self.tree.insert(
                "", "end",
                values=(
                    company['name'],
                    company.get('ird_no', 'Not set'),
                    company['status'],
                    f"{company['transaction_count']:,}",
                    company['file_size_str'],
                    company.get('currency_code', 'NZD')
                ),
                tags=tags
            )
        
        self.status_var.set(f"Found {len(filtered)} companies")
    
    def on_select(self, event=None):
        """Handle company selection"""
        selection = self.tree.selection()
        if selection and self.on_company_select:
            item = selection[0]
            company_name = self.tree.item(item, "values")[0]
            
            # Find company data
            for company in self.companies_data:
                if company['name'] == company_name:
                    self.on_company_select(company)
                    break
    
    def on_double_click(self, event=None):
        """Handle double-click to open company"""
        self.open_company()
    
    def open_company(self):
        """Open selected company"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a company first")
            return

        item = selection[0]
        company_name = self.tree.item(item, "values")[0]

        # Find and open company
        for company in self.companies_data:
            if company['name'] == company_name:
                # Call the callback to open the company
                if self.on_company_select:
                    self.on_company_select(company)
                else:
                    self.update_last_accessed(company['db_filename'])
                    messagebox.showinfo("Info", f"Opening {company_name}")
                break
    

    

    
    def update_last_accessed(self, db_filename):
        """Update last accessed time"""
        try:
            conn = sqlite3.connect(db_filename)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            
            current_time = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR REPLACE INTO metadata (key, value) 
                VALUES ('last_accessed', ?)
            """, (current_time,))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error updating last accessed time: {e}")
    
    def get_selected_company(self):
        """Get currently selected company data"""
        selection = self.tree.selection()
        if not selection:
            return None
        
        item = selection[0]
        company_name = self.tree.item(item, "values")[0]
        
        for company in self.companies_data:
            if company['name'] == company_name:
                return company
        
        return None
