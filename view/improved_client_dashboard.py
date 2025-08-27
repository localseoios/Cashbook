import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import sqlite3
import os
from datetime import datetime


class ImprovedClientDashboard:
    """
    Improved client dashboard with list view for companies.
    Optimized for handling many companies with beautiful UI/UX.
    """
    
    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.selected_company = None
        self.companies_data = []
        
        # Create main interface
        self.create_interface()
        self.load_companies()
    
    def create_interface(self):
        """Create the improved client dashboard interface"""
        # Main container
        main_container = ttk.Frame(self.parent)
        main_container.pack(fill="both", expand=True, padx=25, pady=25)
        
        # Header section
        self.create_header(main_container)
        
        # Content area with two panels
        content_frame = ttk.Frame(main_container)
        content_frame.pack(fill="both", expand=True, pady=(20, 0))
        
        # Configure grid for responsive layout
        content_frame.grid_columnconfigure(0, weight=2)  # Company list
        content_frame.grid_columnconfigure(1, weight=1)  # Quick info
        content_frame.grid_rowconfigure(0, weight=1)
        
        # Left panel - Company list
        self.create_company_panel(content_frame)
        
        # Right panel - Quick info and actions
        self.create_info_panel(content_frame)
    
    def create_header(self, parent):
        """Create the dashboard header"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # Title and welcome message
        title_frame = ttk.Frame(header_frame)
        title_frame.pack(side="left")
        
        ttk.Label(
            title_frame, 
            text="💼 My Companies", 
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w")
        
        ttk.Label(
            title_frame, 
            text="Select a company to start working", 
            font=("Segoe UI", 11),
            foreground="gray"
        ).pack(anchor="w", pady=(5, 0))
        
        # Quick stats
        stats_frame = ttk.Frame(header_frame)
        stats_frame.pack(side="right")
        
        self.stats_label = ttk.Label(
            stats_frame, 
            text="Loading...", 
            font=("Segoe UI", 10),
            foreground="blue"
        )
        self.stats_label.pack()
    
    def create_company_panel(self, parent):
        """Create the company list panel"""
        company_panel = ttk.LabelFrame(parent, text="📋 Your Companies", padding=20)
        company_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        
        # Search and filter bar
        search_frame = ttk.Frame(company_panel)
        search_frame.pack(fill="x", pady=(0, 15))
        
        # Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)
        
        ttk.Label(search_left, text="🔍", font=("Segoe UI", 12)).pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_left, textvariable=self.search_var, font=("Segoe UI", 10))
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 15))
        search_entry.bind("<KeyRelease>", self.filter_companies)
        search_entry.insert(0, "Search companies...")
        search_entry.bind("<FocusIn>", self.clear_search_placeholder)
        search_entry.bind("<FocusOut>", self.restore_search_placeholder)
        
        # View toggle
        view_frame = ttk.Frame(search_frame)
        view_frame.pack(side="right")
        
        ttk.Label(view_frame, text="View:", font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))
        self.view_var = tk.StringVar(value="Recent")
        view_combo = ttk.Combobox(
            view_frame,
            textvariable=self.view_var,
            values=["Recent", "Alphabetical", "Most Used", "Newest"],
            state="readonly",
            width=12,
            font=("Segoe UI", 9)
        )
        view_combo.pack(side="left")
        view_combo.bind("<<ComboboxSelected>>", self.sort_companies)
        
        # Company list
        list_frame = ttk.Frame(company_panel)
        list_frame.pack(fill="both", expand=True)
        
        # Modern list with enhanced columns
        columns = ("name", "status", "last_used", "activity")
        self.company_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=12)
        
        # Configure columns with better headers
        self.company_tree.heading("name", text="Company Name", anchor="w")
        self.company_tree.heading("status", text="Status", anchor="center")
        self.company_tree.heading("last_used", text="Last Opened", anchor="center")
        self.company_tree.heading("activity", text="Recent Activity", anchor="center")
        
        self.company_tree.column("name", width=280, anchor="w")
        self.company_tree.column("status", width=100, anchor="center")
        self.company_tree.column("last_used", width=120, anchor="center")
        self.company_tree.column("activity", width=120, anchor="center")
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.company_tree.yview)
        self.company_tree.configure(yscrollcommand=v_scrollbar.set)
        
        # Pack with grid for better control
        self.company_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Bind events
        self.company_tree.bind("<<TreeviewSelect>>", self.on_company_select)
        self.company_tree.bind("<Double-1>", self.open_selected_company)
        
        # Configure beautiful row styling
        self.company_tree.tag_configure("recent_1", background="#e8f5e8", font=("Segoe UI", 10, "bold"))
        self.company_tree.tag_configure("recent_2", background="#f0f8f0", font=("Segoe UI", 10))
        self.company_tree.tag_configure("recent_3", background="#f8f8f8", font=("Segoe UI", 10))
        self.company_tree.tag_configure("active", background="#e6f3ff", font=("Segoe UI", 10))
        self.company_tree.tag_configure("inactive", foreground="gray", font=("Segoe UI", 10))
        
        # Action buttons
        button_frame = ttk.Frame(company_panel)
        button_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Button(
            button_frame,
            text="📂 Open Company",
            command=self.open_selected_company,
            bootstyle=SUCCESS,
            width=15
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text="➕ New Company",
            command=self.create_new_company,
            bootstyle=PRIMARY,
            width=15
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text="🔄 Refresh",
            command=self.load_companies,
            bootstyle=SECONDARY,
            width=12
        ).pack(side="right")
    
    def create_info_panel(self, parent):
        """Create the information and quick actions panel"""
        info_panel = ttk.LabelFrame(parent, text="📊 Quick Info", padding=20)
        info_panel.grid(row=0, column=1, sticky="nsew")
        
        # Selected company info
        self.company_info_frame = ttk.LabelFrame(info_panel, text="Selected Company", padding=15)
        self.company_info_frame.pack(fill="x", pady=(0, 15))
        
        self.selected_company_label = ttk.Label(
            self.company_info_frame,
            text="No company selected",
            font=("Segoe UI", 12, "bold"),
            foreground="gray"
        )
        self.selected_company_label.pack(anchor="w")
        
        self.company_details_frame = ttk.Frame(self.company_info_frame)
        self.company_details_frame.pack(fill="x", pady=(10, 0))
        
        # Quick stats
        self.quick_stats_frame = ttk.LabelFrame(info_panel, text="Quick Stats", padding=15)
        self.quick_stats_frame.pack(fill="x", pady=(0, 15))
        
        # Recent companies
        self.recent_frame = ttk.LabelFrame(info_panel, text="Recently Opened", padding=15)
        self.recent_frame.pack(fill="x", pady=(0, 15))
        
        # Quick actions
        self.actions_frame = ttk.LabelFrame(info_panel, text="Quick Actions", padding=15)
        self.actions_frame.pack(fill="x")
        
        # Initialize with empty state
        self.show_empty_selection()
        self.update_quick_stats()
        self.show_recent_companies()
        self.create_quick_actions()
    
    def load_companies(self):
        """Load companies with enhanced metadata"""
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
            
            # Sort and populate
            self.sort_companies()
            self.update_header_stats()
            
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
            last_modified = datetime.fromtimestamp(file_stats.st_mtime)
            
            # Get database stats
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            
            # Transaction count
            cursor.execute("SELECT COUNT(*) FROM transactions")
            transaction_count = cursor.fetchone()[0]
            
            # Recent transactions (last 7 days)
            cursor.execute("""
                SELECT COUNT(*) FROM transactions 
                WHERE date >= date('now', '-7 days')
            """)
            recent_transactions = cursor.fetchone()[0]
            
            # Get last accessed time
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
            
            # Determine status and activity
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
                status = "🔴 Dormant"
                priority = 4
            
            # Activity description
            if recent_transactions > 0:
                activity = f"{recent_transactions} this week"
            else:
                activity = "No recent activity"
            
            return {
                'name': company['name'],
                'db_filename': db_file,
                'last_accessed': last_accessed,
                'last_accessed_str': last_accessed.strftime("%m/%d %H:%M"),
                'transaction_count': transaction_count,
                'recent_transactions': recent_transactions,
                'status': status,
                'priority': priority,
                'activity': activity,
                'created_date': company.get('created_at', 'Unknown'),
                'ird_no': company.get('ird_no', ''),
                'currency_code': company.get('currency_code', 'NZD'),
                'description': company.get('description', '')
            }
            
        except Exception as e:
            print(f"Error getting metadata for {company['name']}: {e}")
            return None

    def sort_companies(self, event=None):
        """Sort companies based on selected view"""
        view_by = self.view_var.get()

        if view_by == "Recent":
            self.companies_data.sort(key=lambda x: x['last_accessed'], reverse=True)
        elif view_by == "Alphabetical":
            self.companies_data.sort(key=lambda x: x['name'].lower())
        elif view_by == "Most Used":
            self.companies_data.sort(key=lambda x: x['transaction_count'], reverse=True)
        elif view_by == "Newest":
            self.companies_data.sort(key=lambda x: x['created_date'], reverse=True)

        self.populate_company_list()

    def populate_company_list(self):
        """Populate the company list with beautiful styling"""
        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)

        # Add companies with enhanced styling
        for i, company in enumerate(self.companies_data):
            # Determine styling tags
            tags = []

            # Color coding for recent access (top 3 when sorted by recent)
            if self.view_var.get() == "Recent" and i < 3:
                tags.append(f"recent_{i+1}")
            elif company['recent_transactions'] > 0:
                tags.append("active")
            elif company['priority'] >= 4:
                tags.append("inactive")

            self.company_tree.insert(
                "", "end",
                values=(
                    company['name'],
                    company['status'],
                    company['last_accessed_str'],
                    company['activity']
                ),
                tags=tags
            )

    def filter_companies(self, event=None):
        """Filter companies based on search term"""
        search_term = self.search_var.get().lower()

        # Ignore placeholder text
        if search_term == "search companies...":
            return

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
                    company['status'],
                    company['last_accessed_str'],
                    company['activity']
                )
            )

    def clear_search_placeholder(self, event):
        """Clear search placeholder text"""
        if self.search_var.get() == "Search companies...":
            self.search_var.set("")

    def restore_search_placeholder(self, event):
        """Restore search placeholder if empty"""
        if not self.search_var.get():
            self.search_var.set("Search companies...")

    def on_company_select(self, event=None):
        """Handle company selection"""
        selection = self.company_tree.selection()
        if not selection:
            self.show_empty_selection()
            return

        # Get selected company
        item = selection[0]
        company_name = self.company_tree.item(item, "values")[0]

        # Find company data
        self.selected_company = None
        for company in self.companies_data:
            if company['name'] == company_name:
                self.selected_company = company
                break

        if self.selected_company:
            self.show_company_selection()

    def show_company_selection(self):
        """Show details for selected company"""
        company = self.selected_company

        # Update selected company label
        self.selected_company_label.config(
            text=company['name'],
            foreground="black"
        )

        # Clear previous details
        for widget in self.company_details_frame.winfo_children():
            widget.destroy()

        # Company details
        details = [
            ("💰 Currency:", company.get('currency_code', 'NZD')),
            ("📊 Transactions:", f"{company['transaction_count']:,}"),
            ("🕒 Last Opened:", company['last_accessed_str']),
            ("📈 Status:", company['status']),
        ]

        for label, value in details:
            row = ttk.Frame(self.company_details_frame)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=label, font=("Segoe UI", 9, "bold"), width=12).pack(side="left")
            ttk.Label(row, text=str(value), font=("Segoe UI", 9)).pack(side="left", padx=(5, 0))

    def show_empty_selection(self):
        """Show empty selection state"""
        self.selected_company_label.config(
            text="No company selected",
            foreground="gray"
        )

        # Clear details
        for widget in self.company_details_frame.winfo_children():
            widget.destroy()

        ttk.Label(
            self.company_details_frame,
            text="Select a company from the list to view details",
            font=("Segoe UI", 9),
            foreground="gray"
        ).pack(pady=10)

    def update_header_stats(self):
        """Update header statistics"""
        total_companies = len(self.companies_data)
        active_companies = len([c for c in self.companies_data if c['priority'] <= 2])

        stats_text = f"📊 {total_companies} companies • {active_companies} recently active"
        self.stats_label.config(text=stats_text)

    def update_quick_stats(self):
        """Update quick statistics panel"""
        # Clear previous stats
        for widget in self.quick_stats_frame.winfo_children():
            widget.destroy()

        if not self.companies_data:
            ttk.Label(
                self.quick_stats_frame,
                text="No companies found",
                font=("Segoe UI", 9),
                foreground="gray"
            ).pack()
            return

        # Calculate stats
        total_companies = len(self.companies_data)
        total_transactions = sum(c['transaction_count'] for c in self.companies_data)
        active_companies = len([c for c in self.companies_data if c['priority'] <= 2])

        stats = [
            ("📊 Total Companies", str(total_companies)),
            ("🟢 Active Companies", str(active_companies)),
            ("📈 Total Transactions", f"{total_transactions:,}"),
        ]

        for label, value in stats:
            row = ttk.Frame(self.quick_stats_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, font=("Segoe UI", 9, "bold")).pack(side="left")
            ttk.Label(row, text=value, font=("Segoe UI", 9)).pack(side="right")

    def show_recent_companies(self):
        """Show recently opened companies"""
        # Clear previous
        for widget in self.recent_frame.winfo_children():
            widget.destroy()

        if not self.companies_data:
            ttk.Label(
                self.recent_frame,
                text="No recent companies",
                font=("Segoe UI", 9),
                foreground="gray"
            ).pack()
            return

        # Get top 3 recent companies
        recent_companies = sorted(self.companies_data, key=lambda x: x['last_accessed'], reverse=True)[:3]

        for i, company in enumerate(recent_companies):
            row = ttk.Frame(self.recent_frame)
            row.pack(fill="x", pady=2)

            # Number badge
            badge_color = ["🥇", "🥈", "🥉"][i]
            ttk.Label(row, text=badge_color, font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))

            # Company name (clickable)
            company_btn = ttk.Button(
                row,
                text=company['name'][:20] + ("..." if len(company['name']) > 20 else ""),
                command=lambda c=company: self.quick_open_company(c),
                bootstyle=LINK,
                width=18
            )
            company_btn.pack(side="left")

    def create_quick_actions(self):
        """Create quick action buttons"""
        # Clear previous
        for widget in self.actions_frame.winfo_children():
            widget.destroy()

        actions = [
            ("📂 Open Selected", self.open_selected_company, SUCCESS),
            ("➕ New Company", self.create_new_company, PRIMARY),
            ("⚙️ Settings", self.open_settings, SECONDARY),
            ("❓ Help", self.show_help, INFO),
        ]

        for text, command, style in actions:
            ttk.Button(
                self.actions_frame,
                text=text,
                command=command,
                bootstyle=style,
                width=15
            ).pack(fill="x", pady=2)

    def quick_open_company(self, company):
        """Quick open a company from recent list"""
        self.selected_company = company
        self.open_selected_company()

    def open_selected_company(self):
        """Open the selected company"""
        if not self.selected_company:
            messagebox.showwarning("Warning", "Please select a company first")
            return

        # Update last accessed time
        self.update_last_accessed(self.selected_company['db_filename'])

        # This would integrate with existing company opening logic
        messagebox.showinfo("Success", f"Opening {self.selected_company['name']}")

    def create_new_company(self):
        """Create a new company"""
        messagebox.showinfo("Info", "This would open the company creation wizard")

    def open_settings(self):
        """Open settings"""
        messagebox.showinfo("Info", "This would open the settings panel")

    def show_help(self):
        """Show help information"""
        help_text = """💼 Company Dashboard Help

🔍 Search: Type to find companies by name or IRD number
📊 Views: Sort companies by recent access, name, usage, or creation date
🟢 Status Colors: Green=Active, Yellow=Recent, Orange=Inactive, Red=Dormant
🥇 Recent: Top 3 recently opened companies with quick access

Double-click any company to open it quickly!"""

        messagebox.showinfo("Help", help_text)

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

            # Refresh the company list
            self.load_companies()

        except Exception as e:
            print(f"Error updating last accessed time: {e}")
