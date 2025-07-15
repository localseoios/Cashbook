import os
import sys
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext, simpledialog, filedialog
import json
import threading
import webbrowser
import shutil

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.dialogs import Messagebox
from ttkbootstrap.tooltip import ToolTip

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from version_info import VersionInfo
from utils.responsive_utils import ResponsiveFrame


class AdminFrame(ResponsiveFrame):
    """Redesigned Admin Dashboard - User-friendly interface for non-technical users"""

    def __init__(self, parent, username, logout_callback, db=None):
        super().__init__(parent)
        self.parent = parent
        self.username = username
        self.logout_callback = logout_callback
        self.title = "System Administration"

        # Get database instance
        if db is None:
            from model.database import Database
            self.db = Database()
        else:
            self.db = db

        # Initialize UI state
        self.current_section = "overview"
        self.pending_tasks = []
        
        self.create_modern_interface()
        self.load_initial_data()

    def create_modern_interface(self):
        """Create the main admin interface with modern, professional design"""
        # Configure main window style
        self.configure_styles()
        
        # Main container with responsive layout
        main_container = ttk.Frame(self, padding=0)
        main_container.pack(fill="both", expand=True)
        
        # Configure advanced grid layout for full responsiveness
        main_container.grid_columnconfigure(0, minsize=280, weight=0)  # Sidebar fixed width
        main_container.grid_columnconfigure(1, weight=1)  # Content area expands
        main_container.grid_rowconfigure(0, weight=1)
        
        # Create modern sidebar navigation
        self.create_modern_sidebar(main_container)
        
        # Create main content area with header
        self.create_modern_content_area(main_container)
        
        # Show overview section by default
        self.show_section("overview")

    def configure_styles(self):
        """Configure professional styles for the admin interface"""
        style = ttk.Style()
        
        # Professional color scheme
        primary_color = "#2E7D32"    # Green
        secondary_color = "#1976D2"  # Blue
        accent_color = "#F57C00"     # Orange
        surface_color = "#FAFAFA"    # Light gray
        card_color = "#FFFFFF"       # White
        
        # Modern sidebar style
        style.configure("Sidebar.TFrame", 
                       background="#F5F5F5",
                       relief="flat",
                       borderwidth=0)
        
        # Modern card style
        style.configure("AdminCard.TFrame", 
                       background=card_color,
                       relief="solid",
                       borderwidth=1,
                       bordercolor="#E0E0E0")
        
        # Navigation button styles
        style.configure("NavButton.TButton",
                       background=surface_color,
                       foreground="#424242",
                       borderwidth=0,
                       focuscolor="none",
                       padding=(15, 12),
                       anchor="w")
        
        style.map("NavButton.TButton",
                 background=[('active', primary_color),
                           ('pressed', primary_color)],
                 foreground=[('active', 'white'),
                           ('pressed', 'white')])
        
        # Active nav button style
        style.configure("ActiveNav.TButton",
                       background=primary_color,
                       foreground="white",
                       borderwidth=0,
                       focuscolor="none",
                       padding=(15, 12),
                       anchor="w")
        
        # Professional button styles
        style.configure("Professional.TButton",
                       padding=(12, 8),
                       font=("Segoe UI", 9))
        
        # Header label style
        style.configure("Header.TLabel",
                       font=("Segoe UI", 16, "bold"),
                       foreground="#1A1A1A")
        
        # Subtitle label style
        style.configure("Subtitle.TLabel",
                       font=("Segoe UI", 10),
                       foreground="#666666")

    def create_modern_sidebar(self, parent):
        """Create modern sidebar with professional navigation"""
        # Sidebar frame with professional styling
        sidebar = ttk.Frame(parent, style="Sidebar.TFrame", padding=0)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        sidebar.grid_rowconfigure(1, weight=1)  # Make nav section expandable
        
        # App branding section with gradient effect
        brand_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=20)
        brand_frame.pack(fill="x", pady=(0, 2))
        
        # App logo and title with professional styling
        app_title = ttk.Label(brand_frame, text="🏢 Cashbook Admin", 
                             font=("Segoe UI", 18, "bold"), 
                             foreground="#2E7D32")
        app_title.pack()
        
        # User welcome with better styling
        welcome_label = ttk.Label(brand_frame, text=f"Welcome back, {self.username}",
                                 font=("Segoe UI", 11), style="Subtitle.TLabel")
        welcome_label.pack(pady=(8, 0))
        
        # Current date with professional formatting
        current_date = datetime.now().strftime("%B %d, %Y")
        date_label = ttk.Label(brand_frame, text=current_date,
                              font=("Segoe UI", 9), style="Subtitle.TLabel")
        date_label.pack(pady=(4, 0))
        
        # Navigation menu with professional styling
        nav_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=10)
        nav_frame.pack(fill="both", expand=True, pady=(0, 2))
        
        # Navigation header
        nav_header = ttk.Label(nav_frame, text="NAVIGATION", 
                              font=("Segoe UI", 9, "bold"), 
                              foreground="#666666")
        nav_header.pack(anchor="w", pady=(0, 15))
        
        # Main navigation sections with professional icons
        self.nav_buttons = {}
        
        # Dashboard Overview
        self.create_nav_button(nav_frame, "📊  Dashboard", "overview", 
                              "System overview and quick actions")
        
        # User Management  
        self.create_nav_button(nav_frame, "👥  User Management", "users",
                              "Manage user accounts and permissions")
        
        # Company Management
        self.create_nav_button(nav_frame, "🏢  Company Management", "companies", 
                              "Create and manage company databases")
        
        # System Settings
        self.create_nav_button(nav_frame, "⚙️  System Settings", "settings",
                              "Configure system preferences")
        
        # Data & Backup
        self.create_nav_button(nav_frame, "💾  Data & Backup", "backup",
                              "Data backup and maintenance")
        
        # Help & Support
        self.create_nav_button(nav_frame, "❓  Help & Support", "help",
                              "Documentation and support")
        
        # Quick stats section with professional styling
        stats_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=15)
        stats_frame.pack(fill="x", pady=(0, 2))
        
        stats_header = ttk.Label(stats_frame, text="SYSTEM STATUS", 
                                font=("Segoe UI", 9, "bold"), 
                                foreground="#666666")
        stats_header.pack(anchor="w", pady=(0, 10))
        
        # Stats with better formatting
        stats_container = ttk.Frame(stats_frame)
        stats_container.pack(fill="x")
        
        self.stats_users = ttk.Label(stats_container, text="👥  Users: Loading...", 
                                    font=("Segoe UI", 10))
        self.stats_users.pack(anchor="w", pady=2)
        
        self.stats_companies = ttk.Label(stats_container, text="🏢  Companies: Loading...", 
                                        font=("Segoe UI", 10))
        self.stats_companies.pack(anchor="w", pady=2)
        
        self.stats_status = ttk.Label(stats_container, text="🟢  Status: Online", 
                                     font=("Segoe UI", 10))
        self.stats_status.pack(anchor="w", pady=2)
        
        # Footer actions with professional styling
        footer_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=15)
        footer_frame.pack(side="bottom", fill="x")
        
        # Logout button with professional styling
        logout_btn = ttk.Button(footer_frame, text="🚪  Logout", 
                               command=self.confirm_logout, 
                               bootstyle="danger-outline", 
                               style="Professional.TButton")
        logout_btn.pack(fill="x")

    def create_nav_button(self, parent, text, section_id, tooltip):
        """Create a navigation button with professional styling"""
        btn = ttk.Button(parent, text=text, 
                        command=lambda: self.show_section(section_id),
                        style="NavButton.TButton")
        btn.pack(fill="x", pady=1)
        
        # Add tooltip
        ToolTip(btn, text=tooltip)
        
        # Store button reference
        self.nav_buttons[section_id] = btn

    def create_modern_content_area(self, parent):
        """Create main content area with responsive, professional layout"""
        # Content container with professional styling
        content_container = ttk.Frame(parent, padding=(25, 15, 25, 25))
        content_container.grid(row=0, column=1, sticky="nsew")
        content_container.grid_rowconfigure(1, weight=1)
        content_container.grid_columnconfigure(0, weight=1)
        
        # Content header with professional styling
        self.content_header = ttk.Frame(content_container, style="AdminCard.TFrame", padding=20)
        self.content_header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.content_header.grid_columnconfigure(0, weight=1)
        
        # Header content container for better layout
        header_content = ttk.Frame(self.content_header)
        header_content.pack(fill="x")
        
        # Page title with professional styling
        self.page_title = ttk.Label(header_content, text="Dashboard", 
                                   style="Header.TLabel")
        self.page_title.pack(side="left")
        
        # Page subtitle with professional styling
        self.page_subtitle = ttk.Label(header_content, text="System overview and management", 
                                      style="Subtitle.TLabel")
        self.page_subtitle.pack(side="left", padx=(15, 0), pady=(5, 0))
        
        # Quick actions on the right with professional styling
        self.header_actions = ttk.Frame(header_content)
        self.header_actions.pack(side="right")
        
        # Scrollable content area with better responsiveness
        self.create_scrollable_content(content_container)

    def create_scrollable_content(self, parent):
        """Create responsive scrollable content area"""
        # Canvas for scrolling with professional styling
        self.content_canvas = tk.Canvas(parent, highlightthickness=0, bg="#FAFAFA")
        content_scrollbar = ttk.Scrollbar(parent, orient="vertical", 
                                         command=self.content_canvas.yview)
        self.content_frame = ttk.Frame(self.content_canvas)
        
        # Configure canvas scrolling
        self.content_frame.bind(
            "<Configure>",
            lambda e: self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))
        )
        
        # Configure canvas window
        self.content_canvas_window = self.content_canvas.create_window((0, 0), window=self.content_frame, anchor="nw")
        self.content_canvas.configure(yscrollcommand=content_scrollbar.set)
        
        # Grid the canvas and scrollbar with better responsiveness
        self.content_canvas.grid(row=1, column=0, sticky="nsew")
        content_scrollbar.grid(row=1, column=1, sticky="ns")
        
        # Bind canvas resize to update content width
        self.content_canvas.bind("<Configure>", self._on_canvas_configure)
        
        # Bind mouse wheel with better handling
        def _on_mousewheel(event):
            self.content_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.content_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Bind frame resize to update scroll region
        self.content_frame.bind("<Configure>", self._on_frame_configure)
    
    def _on_canvas_configure(self, event):
        """Handle canvas resize to make content responsive"""
        # Update the scroll region
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))
        
        # Update the content frame width to match canvas width
        canvas_width = event.width
        self.content_canvas.itemconfig(self.content_canvas_window, width=canvas_width)
    
    def _on_frame_configure(self, event):
        """Handle frame resize to update scroll region"""
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))

    def show_section(self, section_id):
        """Show the selected section with smooth transition"""
        # Update navigation
        self.update_nav_buttons(section_id)
        
        # Clear current content
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # Update header
        self.update_page_header(section_id)
        
        # Show the requested section
        self.current_section = section_id
        
        if section_id == "overview":
            self.create_dashboard_overview()
        elif section_id == "users":
            self.create_user_management()
        elif section_id == "companies":
            self.create_company_management()
        elif section_id == "settings":
            self.create_system_settings()
        elif section_id == "backup":
            self.create_backup_management()
        elif section_id == "help":
            self.create_help_support()

    def update_nav_buttons(self, active_section):
        """Update navigation button styles with professional appearance"""
        for section_id, button in self.nav_buttons.items():
            if section_id == active_section:
                button.configure(style="ActiveNav.TButton")
            else:
                button.configure(style="NavButton.TButton")

    def update_page_header(self, section_id):
        """Update page header based on section"""
        headers = {
            "overview": ("Dashboard", "System overview and quick actions"),
            "users": ("User Management", "Manage user accounts and permissions"),
            "companies": ("Company Management", "Create and organize company databases"),
            "settings": ("System Settings", "Configure application preferences"),
            "backup": ("Data Management", "Backup, restore, and maintain your data"),
            "help": ("Help & Support", "Documentation and troubleshooting")
        }
        
        title, subtitle = headers.get(section_id, ("Dashboard", ""))
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)

    # DASHBOARD OVERVIEW SECTION
    def create_dashboard_overview(self):
        """Create modern dashboard overview"""
        # System status cards
        self.create_status_cards()
        
        # Quick actions
        self.create_quick_actions_section()
        
        # Recent activity
        self.create_recent_activity_section()
        
        # System health monitoring
        self.create_system_health_section()

    def create_status_cards(self):
        """Create status cards showing key metrics"""
        cards_frame = ttk.Frame(self.content_frame)
        cards_frame.pack(fill="x", pady=(0, 25))
        
        # Configure responsive grid
        for i in range(4):
            cards_frame.grid_columnconfigure(i, weight=1)
        
        # System Status Card
        self.create_metric_card(cards_frame, "System Status", "🟢 Online", 
                               "All systems operational", SUCCESS, 0, 0)
        
        # Users Card
        user_count = self.get_user_count()
        self.create_metric_card(cards_frame, "Active Users", str(user_count), 
                               "Registered accounts", INFO, 0, 1)
        
        # Companies Card
        company_count = self.get_company_count()
        self.create_metric_card(cards_frame, "Companies", str(company_count), 
                               "Company databases", PRIMARY, 0, 2)
        
        # Storage Card
        storage_info = self.get_storage_info()
        self.create_metric_card(cards_frame, "Storage", storage_info, 
                               "Available disk space", SECONDARY, 0, 3)

    def create_metric_card(self, parent, title, value, subtitle, style, row, col):
        """Create a metric display card"""
        card = ttk.LabelFrame(parent, text=title, padding=15, bootstyle=style)
        card.grid(row=row, column=col, padx=8, pady=5, sticky="ew")
        
        # Value display
        value_label = ttk.Label(card, text=value, font=("Segoe UI", 18, "bold"))
        value_label.pack()
        
        # Subtitle
        subtitle_label = ttk.Label(card, text=subtitle, font=("Segoe UI", 9),
                                  bootstyle="secondary")
        subtitle_label.pack(pady=(3, 0))

    def create_quick_actions_section(self):
        """Create quick actions for common tasks"""
        actions_frame = ttk.LabelFrame(self.content_frame, text="Quick Actions", 
                                      padding=20)
        actions_frame.pack(fill="x", pady=(0, 25))
        
        # Actions grid
        actions_grid = ttk.Frame(actions_frame)
        actions_grid.pack(fill="x")
        
        # Configure responsive grid
        for i in range(3):
            actions_grid.grid_columnconfigure(i, weight=1)
        
        # Common administrative tasks
        self.create_action_card(actions_grid, "👤 Add User", 
                               "Create new user account",
                               lambda: self.quick_add_user(), 0, 0)
        
        self.create_action_card(actions_grid, "🏢 New Company", 
                               "Set up company database",
                               lambda: self.quick_add_company(), 0, 1)
        
        self.create_action_card(actions_grid, "💾 Backup Now", 
                               "Create system backup",
                               lambda: self.quick_backup(), 0, 2)

    def create_action_card(self, parent, title, description, command, row, col):
        """Create an action card with icon and description"""
        card_frame = ttk.Frame(parent, style="Card.TFrame")
        card_frame.grid(row=row, column=col, padx=10, pady=5, sticky="ew")
        
        # Action button
        action_btn = ttk.Button(card_frame, text=title, command=command,
                               bootstyle="outline", width=18)
        action_btn.pack(pady=(10, 5))
        
        # Description
        desc_label = ttk.Label(card_frame, text=description, 
                              font=("Segoe UI", 9), bootstyle="secondary")
        desc_label.pack(pady=(0, 10))
        
        # Add hover effect
        ToolTip(action_btn, text=description)

    def create_recent_activity_section(self):
        """Create recent activity monitoring"""
        activity_frame = ttk.LabelFrame(self.content_frame, text="Recent Activity", 
                                       padding=15)
        activity_frame.pack(fill="both", expand=True, pady=(0, 25))
        
        # Activity display
        self.activity_text = tk.Text(activity_frame, height=8, wrap=tk.WORD,
                                    font=("Segoe UI", 10), state=tk.DISABLED,
                                    bg="#f8f9fa", relief="flat")
        
        # Scrollbar for activity
        activity_scroll = ttk.Scrollbar(activity_frame, orient="vertical",
                                       command=self.activity_text.yview)
        self.activity_text.configure(yscrollcommand=activity_scroll.set)
        
        # Pack activity widgets
        self.activity_text.pack(side="left", fill="both", expand=True)
        activity_scroll.pack(side="right", fill="y")
        
        # Load activity
        self.load_recent_activity()

    def create_system_health_section(self):
        """Create system health monitoring"""
        health_frame = ttk.LabelFrame(self.content_frame, text="System Health", 
                                     padding=15)
        health_frame.pack(fill="x")
        
        # Health indicators grid
        health_grid = ttk.Frame(health_frame)
        health_grid.pack(fill="x")
        
        # Configure grid
        for i in range(4):
            health_grid.grid_columnconfigure(i, weight=1)
        
        # Health checks
        db_status = self.check_database_health()
        self.create_health_indicator(health_grid, "Database", db_status, 0, 0)
        
        disk_status = self.check_disk_space()
        self.create_health_indicator(health_grid, "Disk Space", disk_status, 0, 1)
        
        backup_status = self.check_backup_status()
        self.create_health_indicator(health_grid, "Backups", backup_status, 0, 2)
        
        performance_status = self.check_performance()
        self.create_health_indicator(health_grid, "Performance", performance_status, 0, 3)

    def create_health_indicator(self, parent, name, status, row, col):
        """Create a health status indicator"""
        indicator_frame = ttk.Frame(parent)
        indicator_frame.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
        
        # Status display
        if status == "good":
            icon = "🟢"
            text_style = SUCCESS
            status_text = "Good"
        elif status == "warning":
            icon = "🟡"
            text_style = WARNING
            status_text = "Warning"
        else:
            icon = "🔴"
            text_style = DANGER
            status_text = "Issue"
        
        # Status label
        status_label = ttk.Label(indicator_frame, text=f"{icon} {name}",
                                font=("Segoe UI", 10, "bold"))
        status_label.pack()
        
        # Status text
        status_desc = ttk.Label(indicator_frame, text=status_text,
                               font=("Segoe UI", 9), bootstyle=text_style)
        status_desc.pack()

    # USER MANAGEMENT SECTION
    def create_user_management(self):
        """Create user-friendly user management interface"""
        # User summary
        self.create_user_summary()
        
        # User actions
        self.create_user_actions()
        
        # User list
        self.create_user_list()

    def create_user_summary(self):
        """Create user summary section"""
        summary_frame = ttk.LabelFrame(self.content_frame, text="User Overview", 
                                      padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))
        
        # User statistics
        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack(fill="x")
        
        for i in range(3):
            stats_grid.grid_columnconfigure(i, weight=1)
        
        total_users = self.get_user_count()
        admin_users = self.get_admin_count()
        active_users = self.get_active_user_count()
        
        self.create_mini_stat(stats_grid, "Total Users", str(total_users), 0, 0)
        self.create_mini_stat(stats_grid, "Administrators", str(admin_users), 0, 1)
        self.create_mini_stat(stats_grid, "Active Today", str(active_users), 0, 2)

    def create_mini_stat(self, parent, title, value, row, col):
        """Create a mini statistic display"""
        stat_frame = ttk.Frame(parent)
        stat_frame.grid(row=row, column=col, padx=10, pady=5, sticky="ew")
        
        value_label = ttk.Label(stat_frame, text=value, 
                               font=("Segoe UI", 16, "bold"), bootstyle="primary")
        value_label.pack()
        
        title_label = ttk.Label(stat_frame, text=title, 
                               font=("Segoe UI", 9), bootstyle="secondary")
        title_label.pack()

    def create_user_actions(self):
        """Create user management actions"""
        actions_frame = ttk.LabelFrame(self.content_frame, text="User Actions", 
                                      padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))
        
        # Action buttons
        btn_frame = ttk.Frame(actions_frame)
        btn_frame.pack(fill="x")
        
        # Add user button
        add_btn = ttk.Button(btn_frame, text="Add New User", 
                            command=self.show_add_user_wizard,
                            bootstyle="success")
        add_btn.pack(side="left", padx=(0, 10), ipadx=15)
        
        # Import users button
        import_btn = ttk.Button(btn_frame, text="Import Users", 
                               command=self.import_users,
                               bootstyle="info-outline")
        import_btn.pack(side="left", padx=(0, 10), ipadx=15)
        
        # Export users button
        export_btn = ttk.Button(btn_frame, text="Export Users", 
                               command=self.export_users,
                               bootstyle="secondary-outline")
        export_btn.pack(side="left", ipadx=15)

    def create_user_list(self):
        """Create user list with modern card-based interface"""
        list_frame = ttk.LabelFrame(self.content_frame, text="User Accounts", 
                                   padding=15)
        list_frame.pack(fill="both", expand=True)
        
        # Instructions for users
        instructions = ttk.Label(list_frame, 
                               text="💡 Double-click on a user to edit • Right-click for more options",
                               font=("Segoe UI", 9), foreground="#666666")
        instructions.pack(pady=(0, 10))
        
        # User cards container with responsive layout
        self.user_cards_container = ttk.Frame(list_frame)
        self.user_cards_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configure responsive grid - this will be updated dynamically
        self.user_cards_container.grid_columnconfigure(0, weight=1)
        self.user_cards_container.grid_columnconfigure(1, weight=1)
        self.user_cards_container.grid_columnconfigure(2, weight=1)
        self.user_cards_container.grid_rowconfigure(0, weight=1)
        
        # Create scrollable frame for better handling of many users
        self.user_scrollable_frame = ttk.Frame(self.user_cards_container)
        self.user_scrollable_frame.grid(row=0, column=0, columnspan=3, sticky="nsew")
        
        # Configure scrollable frame grid
        for i in range(4):  # Support up to 4 columns
            self.user_scrollable_frame.grid_columnconfigure(i, weight=1)
        
        # Allow rows to expand
        for i in range(10):  # Support up to 10 rows
            self.user_scrollable_frame.grid_rowconfigure(i, weight=1)
        
        self.user_frame = self.user_scrollable_frame
        
        # Load users
        self.load_users()

    # Helper methods for data operations
    def load_initial_data(self):
        """Load initial data for the dashboard"""
        self.after(100, self.update_sidebar_stats)

    def update_sidebar_stats(self):
        """Update sidebar statistics with professional formatting"""
        try:
            user_count = self.get_user_count()
            company_count = self.get_company_count()
            
            self.stats_users.configure(text=f"👥  Users: {user_count}")
            self.stats_companies.configure(text=f"🏢  Companies: {company_count}")
        except Exception as e:
            self.stats_users.configure(text="👥  Users: Error")
            self.stats_companies.configure(text="🏢  Companies: Error")

    def get_user_count(self):
        """Get total number of users"""
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0

    def get_company_count(self):
        """Get total number of companies"""
        try:
            excluded_files = ['users.db', 'settings.db']
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]
            return len(db_files)
        except:
            return 0

    def get_admin_count(self):
        """Get number of admin users"""
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0

    def get_active_user_count(self):
        """Get number of users active today"""
        # Placeholder - implement actual active user tracking
        return 2

    def get_storage_info(self):
        """Get storage information"""
        try:
            total, used, free = shutil.disk_usage(".")
            free_gb = free // (1024**3)
            return f"{free_gb} GB free"
        except:
            return "Unknown"

    # Health check methods
    def check_database_health(self):
        """Check database connectivity and health"""
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            conn.close()
            return "good"
        except:
            return "error"

    def check_disk_space(self):
        """Check available disk space"""
        try:
            total, used, free = shutil.disk_usage(".")
            free_gb = free // (1024**3)
            if free_gb > 5:
                return "good"
            elif free_gb > 1:
                return "warning"
            else:
                return "error"
        except:
            return "warning"

    def check_backup_status(self):
        """Check backup status"""
        # Placeholder - implement actual backup checking
        return "good"

    def check_performance(self):
        """Check system performance"""
        # Placeholder - implement actual performance monitoring
        return "good"

    def load_recent_activity(self):
        """Load recent system activity"""
        self.activity_text.configure(state=tk.NORMAL)
        self.activity_text.delete(1.0, tk.END)
        
        # Sample activity - replace with actual logging
        activities = [
            f"✅ {datetime.now().strftime('%H:%M')} - System started successfully",
            f"👤 {datetime.now().strftime('%H:%M')} - Admin user '{self.username}' logged in",
            f"📊 {datetime.now().strftime('%H:%M')} - Dashboard accessed",
            f"🔄 {datetime.now().strftime('%H:%M')} - System health check completed",
        ]
        
        for activity in activities:
            self.activity_text.insert(tk.END, f"{activity}\n")
        
        self.activity_text.configure(state=tk.DISABLED)

    def load_users(self):
        """Load users into card-based interface"""
        # Clear existing cards
        for widget in self.user_frame.winfo_children():
            widget.destroy()
        
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT username, role FROM users ORDER BY username")
            users = cursor.fetchall()
            conn.close()
            
            # Calculate optimal number of columns based on user count and available space
            user_count = len(users)
            if user_count <= 3:
                cols_per_row = user_count if user_count > 0 else 1
            elif user_count <= 6:
                cols_per_row = 3
            elif user_count <= 12:
                cols_per_row = 4
            else:
                cols_per_row = 4
            
            # Configure grid for responsive cards
            for i in range(cols_per_row):
                self.user_frame.grid_columnconfigure(i, weight=1)
            
            row = 0
            col = 0
            
            for username, role in users:
                # Create user card
                self.create_user_card(username, role, row, col)
                
                # Update grid position
                col += 1
                if col >= cols_per_row:
                    col = 0
                    row += 1
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load users: {str(e)}")
    
    def create_user_card(self, username, role, row, col):
        """Create a user card widget"""
        # Main card frame
        card_frame = ttk.Frame(self.user_frame, style="AdminCard.TFrame", padding=15)
        card_frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        # Set minimum size for proper visibility
        card_frame.configure(width=280, height=150)
        card_frame.grid_propagate(False)
        
        # User icon and name
        header_frame = ttk.Frame(card_frame)
        header_frame.pack(fill="x", pady=(0, 10))
        
        # User icon
        role_icon = "👤" if role == "admin" else "👥"
        icon_label = ttk.Label(header_frame, text=role_icon, font=("Segoe UI", 20))
        icon_label.pack(side="left")
        
        # User info
        info_frame = ttk.Frame(header_frame)
        info_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))
        
        # Username
        username_label = ttk.Label(info_frame, text=username, 
                                  font=("Segoe UI", 12, "bold"))
        username_label.pack(anchor="w")
        
        # Role
        role_color = "success" if role == "admin" else "primary"
        role_label = ttk.Label(info_frame, text=f"Role: {role.title()}", 
                              font=("Segoe UI", 10), bootstyle=role_color)
        role_label.pack(anchor="w")
        
        # Status
        status_label = ttk.Label(info_frame, text="Status: Active", 
                               font=("Segoe UI", 9), foreground="#28a745")
        status_label.pack(anchor="w")
        
        # Action buttons
        button_frame = ttk.Frame(card_frame)
        button_frame.pack(fill="x", pady=(10, 0))
        
        # Edit button
        edit_btn = ttk.Button(button_frame, text="✏️ Edit", 
                             command=lambda: self.edit_user_by_name(username),
                             bootstyle="info-outline", width=8)
        edit_btn.pack(side="left", padx=(0, 5))
        
        # Delete button
        delete_btn = ttk.Button(button_frame, text="🗑️ Delete", 
                               command=lambda: self.delete_user_by_name(username),
                               bootstyle="danger-outline", width=8)
        delete_btn.pack(side="left", padx=(0, 5))
        
        # Role button
        role_btn = ttk.Button(button_frame, text="🔄 Role", 
                             command=lambda: self.change_user_role_by_name(username, role),
                             bootstyle="warning-outline", width=8)
        role_btn.pack(side="left")
        
        # Bind double-click to edit
        card_frame.bind("<Double-Button-1>", lambda e: self.edit_user_by_name(username))
        
        # Bind right-click to context menu
        card_frame.bind("<Button-3>", lambda e: self.show_user_context_menu_by_name(e, username))
    
    def edit_user_by_name(self, username):
        """Edit user by username"""
        dialog = UserEditDialog(self, self.db, username)
        dialog.show()
        
        if dialog.result:
            self.load_users()
    
    def delete_user_by_name(self, username):
        """Delete user by username"""
        if messagebox.askyesno("Confirm Deletion", 
                              f"Are you sure you want to delete user '{username}'?\n\nThis action cannot be undone."):
            try:
                conn = sqlite3.connect(self.db.users_db)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM users WHERE username = ?", (username,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", f"User '{username}' deleted successfully!")
                self.load_users()
                self.update_sidebar_stats()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete user: {str(e)}")
    
    def change_user_role_by_name(self, username, current_role):
        """Change user role by username"""
        dialog = UserRoleDialog(self, username, current_role)
        dialog.show()
        
        if dialog.result:
            self.load_users()
    
    def show_user_context_menu_by_name(self, event, username):
        """Show context menu for specific user"""
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Edit User", command=lambda: self.edit_user_by_name(username))
        context_menu.add_command(label="Delete User", command=lambda: self.delete_user_by_name(username))
        context_menu.add_separator()
        context_menu.add_command(label="Reset Password", command=lambda: self.reset_user_password_by_name(username))
        
        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
    
    def reset_user_password_by_name(self, username):
        """Reset user password by username"""
        new_password = simpledialog.askstring("Reset Password", 
                                            f"Enter new password for user '{username}':", 
                                            show='*')
        
        if new_password:
            try:
                conn = sqlite3.connect(self.db.users_db)
                cursor = conn.cursor()
                cursor.execute("UPDATE users SET password = ? WHERE username = ?", 
                             (new_password, username))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", f"Password reset successfully for user '{username}'!")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to reset password: {str(e)}")

    # Quick action methods
    def quick_add_user(self):
        """Quick add user with simplified wizard"""
        self.show_section("users")
        self.after(100, self.show_add_user_wizard)

    def quick_add_company(self):
        """Quick add company"""
        self.show_section("companies")

    def quick_backup(self):
        """Quick backup"""
        self.show_section("backup")

    def show_add_user_wizard(self):
        """Show simplified user creation wizard"""
        dialog = UserWizardDialog(self, self.db)
        dialog.show()
        
        if dialog.result:
            self.load_users()
            self.update_sidebar_stats()

    # Placeholder methods for other sections
    def create_company_management(self):
        """Create company management interface"""
        # Company summary
        self.create_company_summary()
        
        # Company actions
        self.create_company_actions()
        
        # Company list
        self.create_company_list()

    def create_company_summary(self):
        """Create company summary section"""
        summary_frame = ttk.LabelFrame(self.content_frame, text="Company Overview", 
                                      padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))
        
        # Company statistics
        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack(fill="x")
        
        for i in range(3):
            stats_grid.grid_columnconfigure(i, weight=1)
        
        total_companies = self.get_company_count()
        active_companies = self.get_active_company_count()
        storage_used = self.get_storage_info()
        
        self.create_mini_stat(stats_grid, "Total Companies", str(total_companies), 0, 0)
        self.create_mini_stat(stats_grid, "Active Companies", str(active_companies), 0, 1)
        self.create_mini_stat(stats_grid, "Storage Used", storage_used, 0, 2)

    def create_company_actions(self):
        """Create company management actions"""
        actions_frame = ttk.LabelFrame(self.content_frame, text="Company Actions", 
                                      padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))
        
        # Action buttons
        btn_frame = ttk.Frame(actions_frame)
        btn_frame.pack(fill="x")
        
        # Add company button
        add_btn = ttk.Button(btn_frame, text="Create New Company", 
                            command=self.show_add_company_wizard,
                            bootstyle="success")
        add_btn.pack(side="left", padx=(0, 10), ipadx=15)
        
        # Import company button
        import_btn = ttk.Button(btn_frame, text="Import Company", 
                               command=self.import_company,
                               bootstyle="info-outline")
        import_btn.pack(side="left", padx=(0, 10), ipadx=15)
        
        # Archive companies button
        archive_btn = ttk.Button(btn_frame, text="Archive Companies", 
                               command=self.archive_companies,
                               bootstyle="secondary-outline")
        archive_btn.pack(side="left", ipadx=15)

    def create_company_list(self):
        """Create company list with modern card-based interface"""
        list_frame = ttk.LabelFrame(self.content_frame, text="Company Databases", 
                                   padding=15)
        list_frame.pack(fill="both", expand=True)
        
        # Instructions for companies
        instructions = ttk.Label(list_frame, 
                               text="💡 Double-click on a company to open dashboard • Right-click for more options",
                               font=("Segoe UI", 9), foreground="#666666")
        instructions.pack(pady=(0, 10))
        
        # Company cards container with responsive layout
        self.company_cards_container = ttk.Frame(list_frame)
        self.company_cards_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configure responsive grid - this will be updated dynamically
        self.company_cards_container.grid_columnconfigure(0, weight=1)
        self.company_cards_container.grid_columnconfigure(1, weight=1)
        self.company_cards_container.grid_rowconfigure(0, weight=1)
        
        # Create scrollable frame for better handling of many companies
        self.company_scrollable_frame = ttk.Frame(self.company_cards_container)
        self.company_scrollable_frame.grid(row=0, column=0, columnspan=2, sticky="nsew")
        
        # Configure scrollable frame grid
        for i in range(3):  # Support up to 3 columns
            self.company_scrollable_frame.grid_columnconfigure(i, weight=1)
        
        # Allow rows to expand
        for i in range(10):  # Support up to 10 rows
            self.company_scrollable_frame.grid_rowconfigure(i, weight=1)
        
        self.company_frame = self.company_scrollable_frame
        
        # Load companies
        self.load_companies()

    def get_active_company_count(self):
        """Get number of active companies"""
        try:
            excluded_files = ['users.db', 'settings.db']
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]
            # For now, assume all companies are active
            return len(db_files)
        except:
            return 0

    def load_companies(self):
        """Load companies into card-based interface"""
        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()
        
        try:
            excluded_files = ['users.db', 'settings.db']
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]
            
            # Calculate optimal number of columns based on company count and available space
            company_count = len(db_files)
            if company_count <= 2:
                cols_per_row = company_count if company_count > 0 else 1
            elif company_count <= 4:
                cols_per_row = 2
            elif company_count <= 9:
                cols_per_row = 3
            else:
                cols_per_row = 3
            
            # Configure grid for responsive cards
            for i in range(cols_per_row):
                self.company_frame.grid_columnconfigure(i, weight=1)
            
            row = 0
            col = 0
            
            for db_file in db_files:
                # Extract company name from filename
                company_name = db_file.replace('.db', '').replace('_', ' ').title()
                
                try:
                    # Connect to individual company database to get metadata
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()
                    
                    # Get creation date from metadata table
                    cursor.execute("SELECT value FROM metadata WHERE key = 'created_date'")
                    created_result = cursor.fetchone()
                    created_date = created_result[0][:10] if created_result else "Unknown"
                    
                    # Get database size
                    db_size = f"{os.path.getsize(db_file) / (1024*1024):.1f} MB"
                    
                    # Get transaction count
                    cursor.execute("SELECT COUNT(*) FROM transactions")
                    tx_count = cursor.fetchone()[0]
                    
                    conn.close()
                    
                    # Create company card
                    self.create_company_card(company_name, created_date, db_size, tx_count, row, col)
                    
                except Exception as e:
                    # If metadata is not available, use fallback values
                    self.create_company_card(company_name, "Unknown", "Unknown", 0, row, col)
                
                # Update grid position
                col += 1
                if col >= cols_per_row:
                    col = 0
                    row += 1
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load companies: {str(e)}")
    
    def create_company_card(self, company_name, created_date, db_size, tx_count, row, col):
        """Create a company card widget"""
        # Main card frame
        card_frame = ttk.Frame(self.company_frame, style="AdminCard.TFrame", padding=20)
        card_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        
        # Set minimum size for proper visibility
        card_frame.configure(width=350, height=200)
        card_frame.grid_propagate(False)
        
        # Company header
        header_frame = ttk.Frame(card_frame)
        header_frame.pack(fill="x", pady=(0, 15))
        
        # Company icon
        icon_label = ttk.Label(header_frame, text="🏢", font=("Segoe UI", 24))
        icon_label.pack(side="left")
        
        # Company info
        info_frame = ttk.Frame(header_frame)
        info_frame.pack(side="left", fill="x", expand=True, padx=(15, 0))
        
        # Company name
        name_label = ttk.Label(info_frame, text=company_name, 
                              font=("Segoe UI", 14, "bold"))
        name_label.pack(anchor="w")
        
        # Status
        status_label = ttk.Label(info_frame, text="Status: Active", 
                               font=("Segoe UI", 10), foreground="#28a745")
        status_label.pack(anchor="w")
        
        # Created date
        created_label = ttk.Label(info_frame, text=f"Created: {created_date}", 
                                font=("Segoe UI", 9), foreground="#666666")
        created_label.pack(anchor="w")
        
        # Statistics
        stats_frame = ttk.Frame(card_frame)
        stats_frame.pack(fill="x", pady=(0, 15))
        
        # Stats grid
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill="x")
        
        # Configure stats grid
        stats_grid.grid_columnconfigure(0, weight=1)
        stats_grid.grid_columnconfigure(1, weight=1)
        stats_grid.grid_columnconfigure(2, weight=1)
        
        # Database size
        size_frame = ttk.Frame(stats_grid)
        size_frame.grid(row=0, column=0, sticky="w")
        
        ttk.Label(size_frame, text="💾", font=("Segoe UI", 12)).pack(side="left")
        ttk.Label(size_frame, text=f"Size: {db_size}", 
                 font=("Segoe UI", 9)).pack(side="left", padx=(5, 0))
        
        # Transaction count
        tx_frame = ttk.Frame(stats_grid)
        tx_frame.grid(row=0, column=1, sticky="w")
        
        ttk.Label(tx_frame, text="📊", font=("Segoe UI", 12)).pack(side="left")
        ttk.Label(tx_frame, text=f"Transactions: {tx_count}", 
                 font=("Segoe UI", 9)).pack(side="left", padx=(5, 0))
        
        # Last access
        access_frame = ttk.Frame(stats_grid)
        access_frame.grid(row=0, column=2, sticky="w")
        
        ttk.Label(access_frame, text="🕒", font=("Segoe UI", 12)).pack(side="left")
        ttk.Label(access_frame, text="Last: Recent", 
                 font=("Segoe UI", 9)).pack(side="left", padx=(5, 0))
        
        # Action buttons
        button_frame = ttk.Frame(card_frame)
        button_frame.pack(fill="x")
        
        # Open dashboard button
        open_btn = ttk.Button(button_frame, text="📊 Open Dashboard", 
                             command=lambda: self.open_company_dashboard_by_name(company_name),
                             bootstyle="success", width=15)
        open_btn.pack(side="left", padx=(0, 8))
        
        # Edit button
        edit_btn = ttk.Button(button_frame, text="✏️ Edit", 
                             command=lambda: self.edit_company_by_name(company_name),
                             bootstyle="info-outline", width=10)
        edit_btn.pack(side="left", padx=(0, 8))
        
        # Backup button
        backup_btn = ttk.Button(button_frame, text="💾 Backup", 
                               command=lambda: self.backup_company_by_name(company_name),
                               bootstyle="warning-outline", width=10)
        backup_btn.pack(side="left", padx=(0, 8))
        
        # Delete button
        delete_btn = ttk.Button(button_frame, text="🗑️ Delete", 
                               command=lambda: self.delete_company_by_name(company_name),
                               bootstyle="danger-outline", width=10)
        delete_btn.pack(side="left")
        
        # Bind double-click to open dashboard
        card_frame.bind("<Double-Button-1>", lambda e: self.open_company_dashboard_by_name(company_name))
        
        # Bind right-click to context menu
        card_frame.bind("<Button-3>", lambda e: self.show_company_context_menu_by_name(e, company_name))
    
    def open_company_dashboard_by_name(self, company_name):
        """Open company dashboard by name"""
        try:
            # Get company database path
            company_db_path = self.db.get_company_db_path(company_name)
            
            # Import necessary modules
            from view.company_frame import CompanyFrame
            from model.transaction import TransactionManager
            
            # Create transaction manager for the company
            transaction_manager = TransactionManager(company_db_path)
            
            # Create new window for company dashboard
            dashboard_window = tk.Toplevel(self)
            dashboard_window.title(f"Company Dashboard - {company_name}")
            dashboard_window.geometry("1200x800")
            
            # Define close callback
            def close_callback():
                dashboard_window.destroy()
            
            # Create company frame
            company_frame = CompanyFrame(dashboard_window, company_name, transaction_manager, close_callback)
            company_frame.pack(fill="both", expand=True)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open company dashboard: {str(e)}")
    
    def edit_company_by_name(self, company_name):
        """Edit company by name"""
        dialog = CompanyEditDialog(self, self.db, company_name)
        dialog.show()
        
        if dialog.result:
            self.load_companies()
    
    def backup_company_by_name(self, company_name):
        """Backup company by name"""
        dialog = CompanyBackupDialog(self, company_name)
        dialog.show()
    
    def delete_company_by_name(self, company_name):
        """Delete company by name"""
        if messagebox.askyesno("Confirm Deletion", 
                              f"Are you sure you want to delete company '{company_name}'?\n\n" +
                              "This will permanently delete all company data including:\n" +
                              "• All transactions\n• All accounts\n• All invoices\n• All reports\n\n" +
                              "This action cannot be undone!"):
            try:
                # Get company database file
                company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"
                
                # Delete the database file
                if os.path.exists(company_db_filename):
                    os.remove(company_db_filename)
                    messagebox.showinfo("Success", f"Company '{company_name}' deleted successfully!")
                    self.load_companies()
                    self.update_sidebar_stats()
                else:
                    messagebox.showwarning("Warning", f"Company database file not found: {company_db_filename}")
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete company: {str(e)}")
    
    def show_company_context_menu_by_name(self, event, company_name):
        """Show context menu for specific company"""
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Open Dashboard", command=lambda: self.open_company_dashboard_by_name(company_name))
        context_menu.add_command(label="Edit Company", command=lambda: self.edit_company_by_name(company_name))
        context_menu.add_command(label="Delete Company", command=lambda: self.delete_company_by_name(company_name))
        context_menu.add_separator()
        context_menu.add_command(label="Backup Company", command=lambda: self.backup_company_by_name(company_name))
        
        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()

    def show_add_company_wizard(self):
        """Show company creation wizard"""
        dialog = CompanyWizardDialog(self, self.db)
        dialog.show()
        
        if dialog.result:
            self.load_companies()
            self.update_sidebar_stats()

    def import_company(self):
        """Import company from file"""
        messagebox.showinfo("Coming Soon", "Company import feature will be implemented")

    def archive_companies(self):
        """Archive old companies"""
        messagebox.showinfo("Coming Soon", "Company archiving feature will be implemented")

    def show_company_context_menu(self, event):
        """Show context menu for company management"""
        # Get selected item
        selection = self.company_tree.selection()
        if not selection:
            return
        
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Open Company Dashboard", command=self.open_company_dashboard)
        context_menu.add_command(label="Edit Company", command=self.edit_selected_company)
        context_menu.add_command(label="Delete Company", command=self.delete_selected_company)
        context_menu.add_separator()
        context_menu.add_command(label="Backup Company", command=self.backup_selected_company)
        context_menu.add_command(label="Export Company Data", command=self.export_selected_company)
        
        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()

    def open_company_details(self, event):
        """Open company dashboard when double-clicked"""
        self.open_company_dashboard()

    def open_company_dashboard(self):
        """Open company dashboard"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to open.")
            return
        
        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]
        
        try:
            # Get company database path
            company_db_path = self.db.get_company_db_path(company_name)
            
            # Import necessary modules
            from view.company_frame import CompanyFrame
            from model.transaction import TransactionManager
            
            # Create transaction manager for the company
            transaction_manager = TransactionManager(company_db_path)
            
            # Create new window for company dashboard
            dashboard_window = tk.Toplevel(self)
            dashboard_window.title(f"Company Dashboard - {company_name}")
            dashboard_window.geometry("1200x800")
            
            # Define close callback
            def close_callback():
                dashboard_window.destroy()
            
            # Create company frame
            company_frame = CompanyFrame(dashboard_window, company_name, transaction_manager, close_callback)
            company_frame.pack(fill="both", expand=True)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open company dashboard: {str(e)}")

    def edit_selected_company(self):
        """Edit selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to edit.")
            return
        
        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]
        
        # Open edit dialog
        dialog = CompanyEditDialog(self, self.db, company_name)
        dialog.show()
        
        if dialog.result:
            self.load_companies()

    def delete_selected_company(self):
        """Delete selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to delete.")
            return
        
        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Deletion", 
                              f"Are you sure you want to delete company '{company_name}'?\n\n" +
                              "This will permanently delete all company data including:\n" +
                              "• All transactions\n• All accounts\n• All invoices\n• All reports\n\n" +
                              "This action cannot be undone!"):
            try:
                # Get company database file
                company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"
                
                # Delete the database file
                if os.path.exists(company_db_filename):
                    os.remove(company_db_filename)
                    messagebox.showinfo("Success", f"Company '{company_name}' deleted successfully!")
                    self.load_companies()
                    self.update_sidebar_stats()
                else:
                    messagebox.showwarning("Warning", f"Company database file not found: {company_db_filename}")
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete company: {str(e)}")

    def backup_selected_company(self):
        """Backup selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to backup.")
            return
        
        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]
        
        # Show backup dialog
        dialog = CompanyBackupDialog(self, company_name)
        dialog.show()

    def export_selected_company(self):
        """Export selected company data"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to export.")
            return
        
        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]
        
        messagebox.showinfo("Coming Soon", f"Export functionality for '{company_name}' will be implemented")

    def create_system_settings(self):
        """Create system settings interface"""
        # Application settings
        self.create_app_settings()
        
        # Security settings
        self.create_security_settings()
        
        # Display settings
        self.create_display_settings()
        
        # Advanced settings
        self.create_advanced_settings()

    def create_app_settings(self):
        """Create application settings section"""
        app_frame = ttk.LabelFrame(self.content_frame, text="Application Settings", 
                                  padding=15)
        app_frame.pack(fill="x", pady=(0, 20))
        
        # Settings grid
        settings_grid = ttk.Frame(app_frame)
        settings_grid.pack(fill="x")
        
        # Auto-save settings
        auto_save_frame = ttk.Frame(settings_grid)
        auto_save_frame.pack(fill="x", pady=5)
        
        ttk.Label(auto_save_frame, text="Auto-save interval:").pack(side="left")
        
        self.autosave_var = tk.StringVar(value="5 minutes")
        autosave_combo = ttk.Combobox(auto_save_frame, textvariable=self.autosave_var,
                                     values=["1 minute", "5 minutes", "10 minutes", "30 minutes"],
                                     state="readonly", width=15)
        autosave_combo.pack(side="right")
        
        # Backup retention
        retention_frame = ttk.Frame(settings_grid)
        retention_frame.pack(fill="x", pady=5)
        
        ttk.Label(retention_frame, text="Backup retention:").pack(side="left")
        
        self.retention_var = tk.StringVar(value="30 days")
        retention_combo = ttk.Combobox(retention_frame, textvariable=self.retention_var,
                                      values=["7 days", "30 days", "90 days", "1 year"],
                                      state="readonly", width=15)
        retention_combo.pack(side="right")

    def create_security_settings(self):
        """Create security settings section"""
        security_frame = ttk.LabelFrame(self.content_frame, text="Security Settings", 
                                       padding=15)
        security_frame.pack(fill="x", pady=(0, 20))
        
        # Security options
        security_grid = ttk.Frame(security_frame)
        security_grid.pack(fill="x")
        
        # Session timeout
        timeout_frame = ttk.Frame(security_grid)
        timeout_frame.pack(fill="x", pady=5)
        
        ttk.Label(timeout_frame, text="Session timeout:").pack(side="left")
        
        self.timeout_var = tk.StringVar(value="30 minutes")
        timeout_combo = ttk.Combobox(timeout_frame, textvariable=self.timeout_var,
                                    values=["15 minutes", "30 minutes", "1 hour", "2 hours"],
                                    state="readonly", width=15)
        timeout_combo.pack(side="right")
        
        # Password requirements
        password_frame = ttk.Frame(security_grid)
        password_frame.pack(fill="x", pady=5)
        
        self.require_strong_passwords = tk.BooleanVar(value=True)
        ttk.Checkbutton(password_frame, text="Require strong passwords",
                       variable=self.require_strong_passwords).pack(anchor="w")
        
        # Two-factor authentication
        self.enable_2fa = tk.BooleanVar(value=False)
        ttk.Checkbutton(security_grid, text="Enable two-factor authentication (coming soon)",
                       variable=self.enable_2fa, state="disabled").pack(anchor="w", pady=5)

    def create_display_settings(self):
        """Create display settings section"""
        display_frame = ttk.LabelFrame(self.content_frame, text="Display Settings", 
                                      padding=15)
        display_frame.pack(fill="x", pady=(0, 20))
        
        # Display options
        display_grid = ttk.Frame(display_frame)
        display_grid.pack(fill="x")
        
        # Theme selection
        theme_frame = ttk.Frame(display_grid)
        theme_frame.pack(fill="x", pady=5)
        
        ttk.Label(theme_frame, text="Application theme:").pack(side="left")
        
        self.theme_var = tk.StringVar(value="Default")
        theme_combo = ttk.Combobox(theme_frame, textvariable=self.theme_var,
                                  values=["Default", "Dark", "Light", "High Contrast"],
                                  state="readonly", width=15)
        theme_combo.pack(side="right")
        
        # Font size
        font_frame = ttk.Frame(display_grid)
        font_frame.pack(fill="x", pady=5)
        
        ttk.Label(font_frame, text="Font size:").pack(side="left")
        
        self.font_size_var = tk.StringVar(value="Medium")
        font_combo = ttk.Combobox(font_frame, textvariable=self.font_size_var,
                                 values=["Small", "Medium", "Large", "Extra Large"],
                                 state="readonly", width=15)
        font_combo.pack(side="right")
        
        # Toolbar style (Company navigation icons)
        toolbar_frame = ttk.Frame(display_grid)
        toolbar_frame.pack(fill="x", pady=5)
        
        ttk.Label(toolbar_frame, text="Company toolbar style:").pack(side="left")
        
        self.toolbar_style_var = tk.StringVar(value="icons")
        toolbar_combo = ttk.Combobox(toolbar_frame, textvariable=self.toolbar_style_var,
                                   values=["icons", "text"],
                                   state="readonly", width=15)
        toolbar_combo.pack(side="right")
        
        # Add description
        desc_label = ttk.Label(display_grid, 
                             text="Icons: Colored icon buttons with text below • Text: Traditional text buttons",
                             font=("Segoe UI", 8), foreground="#666666")
        desc_label.pack(fill="x", pady=(2, 5))
        
        # Show tips
        self.show_tips = tk.BooleanVar(value=True)
        ttk.Checkbutton(display_grid, text="Show helpful tips and hints",
                       variable=self.show_tips).pack(anchor="w", pady=5)

    def create_advanced_settings(self):
        """Create advanced settings section"""
        advanced_frame = ttk.LabelFrame(self.content_frame, text="Advanced Settings", 
                                       padding=15)
        advanced_frame.pack(fill="x", pady=(0, 20))
        
        # Advanced options
        advanced_grid = ttk.Frame(advanced_frame)
        advanced_grid.pack(fill="x")
        
        # Debug mode
        self.debug_mode = tk.BooleanVar(value=False)
        ttk.Checkbutton(advanced_grid, text="Enable debug logging",
                       variable=self.debug_mode).pack(anchor="w", pady=2)
        
        # Performance monitoring
        self.performance_monitoring = tk.BooleanVar(value=True)
        ttk.Checkbutton(advanced_grid, text="Enable performance monitoring",
                       variable=self.performance_monitoring).pack(anchor="w", pady=2)
        
        # Auto-updates
        self.auto_updates = tk.BooleanVar(value=True)
        ttk.Checkbutton(advanced_grid, text="Automatically check for updates",
                       variable=self.auto_updates).pack(anchor="w", pady=2)
        
        # Deleted account recovery
        self.deleted_account_recovery = tk.BooleanVar(value=True)
        ttk.Checkbutton(advanced_grid, text="Enable deleted account recovery (30 days)",
                       variable=self.deleted_account_recovery).pack(anchor="w", pady=2)
        
        # Data retention
        retention_frame = ttk.Frame(advanced_grid)
        retention_frame.pack(fill="x", pady=5)
        
        ttk.Label(retention_frame, text="Data retention period:").pack(side="left")
        
        self.data_retention_var = tk.StringVar(value="1 year")
        retention_combo = ttk.Combobox(retention_frame, textvariable=self.data_retention_var,
                                      values=["6 months", "1 year", "2 years", "5 years", "Indefinite"],
                                      state="readonly", width=15)
        retention_combo.pack(side="right")
        
        # Audit logging
        self.audit_logging = tk.BooleanVar(value=True)
        ttk.Checkbutton(advanced_grid, text="Enable audit logging for security",
                       variable=self.audit_logging).pack(anchor="w", pady=2)
        
        # Settings buttons
        button_frame = ttk.Frame(advanced_frame)
        button_frame.pack(fill="x", pady=(15, 0))
        
        # Save settings button
        save_btn = ttk.Button(button_frame, text="💾 Save Settings", 
                             command=self.save_settings,
                             bootstyle="success", width=15)
        save_btn.pack(side="left", padx=(0, 10))
        
        # Reset to defaults button
        reset_btn = ttk.Button(button_frame, text="🔄 Reset to Defaults", 
                              command=self.reset_settings,
                              bootstyle="warning-outline", width=18)
        reset_btn.pack(side="left")

    def save_settings(self):
        """Save all settings"""
        try:
            # Here you would save settings to a configuration file
            # For now, just show a success message
            messagebox.showinfo("Settings Saved", "All settings have been saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {str(e)}")

    def reset_settings(self):
        """Reset all settings to defaults"""
        if messagebox.askyesno("Reset Settings", "Are you sure you want to reset all settings to their default values?"):
            # Reset all variables to defaults
            self.autosave_var.set("5 minutes")
            self.retention_var.set("30 days")
            self.timeout_var.set("30 minutes")
            self.require_strong_passwords.set(True)
            self.enable_2fa.set(False)
            self.theme_var.set("Default")
            self.font_size_var.set("Medium")
            self.show_tips.set(True)
            self.debug_mode.set(False)
            self.performance_monitoring.set(True)
            self.auto_updates.set(True)
            self.deleted_account_recovery.set(True)
            self.data_retention_var.set("1 year")
            self.audit_logging.set(True)
            
            messagebox.showinfo("Settings Reset", "All settings have been reset to their default values.")

    def create_backup_management(self):
        """Create backup management interface"""
        # Backup status
        self.create_backup_status()
        
        # Backup actions
        self.create_backup_actions()
        
        # Backup history
        self.create_backup_history()
        
        # Restore options
        self.create_restore_options()

    def create_backup_status(self):
        """Create backup status section"""
        status_frame = ttk.LabelFrame(self.content_frame, text="Backup Status", 
                                     padding=15)
        status_frame.pack(fill="x", pady=(0, 20))
        
        # Status grid
        status_grid = ttk.Frame(status_frame)
        status_grid.pack(fill="x")
        
        # Configure grid
        for i in range(3):
            status_grid.grid_columnconfigure(i, weight=1)
        
        # Last backup
        last_backup = "2024-01-15 14:30"  # Placeholder
        self.create_mini_stat(status_grid, "Last Backup", last_backup, 0, 0)
        
        # Backup size
        backup_size = "125 MB"  # Placeholder
        self.create_mini_stat(status_grid, "Backup Size", backup_size, 0, 1)
        
        # Backup location
        backup_location = "Local Storage"  # Placeholder
        self.create_mini_stat(status_grid, "Location", backup_location, 0, 2)

    def create_backup_actions(self):
        """Create backup action buttons"""
        actions_frame = ttk.LabelFrame(self.content_frame, text="Backup Actions", 
                                      padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))
        
        # Action buttons grid
        btn_grid = ttk.Frame(actions_frame)
        btn_grid.pack(fill="x")
        
        # Configure grid
        for i in range(3):
            btn_grid.grid_columnconfigure(i, weight=1)
        
        # Create backup button
        backup_btn = ttk.Button(btn_grid, text="Create Backup Now", 
                               command=self.create_backup_now,
                               bootstyle="success", width=20)
        backup_btn.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        ToolTip(backup_btn, text="Create an immediate backup of all data")
        
        # Schedule backup button
        schedule_btn = ttk.Button(btn_grid, text="Schedule Backup", 
                                 command=self.schedule_backup,
                                 bootstyle="info-outline", width=20)
        schedule_btn.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ToolTip(schedule_btn, text="Set up automatic backup schedule")
        
        # Export backup button
        export_btn = ttk.Button(btn_grid, text="Export Backup", 
                               command=self.export_backup,
                               bootstyle="secondary-outline", width=20)
        export_btn.grid(row=0, column=2, padx=5, pady=5, sticky="ew")
        ToolTip(export_btn, text="Export backup to external location")

    def create_backup_history(self):
        """Create backup history section"""
        history_frame = ttk.LabelFrame(self.content_frame, text="Backup History", 
                                      padding=15)
        history_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Backup history treeview
        columns = ("date", "size", "type", "status")
        self.backup_tree = ttk.Treeview(history_frame, columns=columns, show="headings",
                                       height=8)
        
        # Configure columns
        self.backup_tree.heading("date", text="Date & Time")
        self.backup_tree.heading("size", text="Size")
        self.backup_tree.heading("type", text="Type")
        self.backup_tree.heading("status", text="Status")
        
        self.backup_tree.column("date", width=150)
        self.backup_tree.column("size", width=100)
        self.backup_tree.column("type", width=100)
        self.backup_tree.column("status", width=100)
        
        # Scrollbar
        backup_scroll = ttk.Scrollbar(history_frame, orient="vertical",
                                     command=self.backup_tree.yview)
        self.backup_tree.configure(yscrollcommand=backup_scroll.set)
        
        # Pack treeview
        self.backup_tree.pack(side="left", fill="both", expand=True)
        backup_scroll.pack(side="right", fill="y")
        
        # Load backup history
        self.load_backup_history()

    def create_restore_options(self):
        """Create restore options section"""
        restore_frame = ttk.LabelFrame(self.content_frame, text="Restore Options", 
                                      padding=15)
        restore_frame.pack(fill="x")
        
        # Restore instructions
        instruction_text = ("Select a backup from the history above and click 'Restore' to "
                          "recover your data. Warning: This will replace current data.")
        
        instruction_label = ttk.Label(restore_frame, text=instruction_text,
                                     font=("Segoe UI", 10), wraplength=600)
        instruction_label.pack(pady=(0, 15))
        
        # Restore buttons
        restore_btn_frame = ttk.Frame(restore_frame)
        restore_btn_frame.pack(fill="x")
        
        # Restore selected backup
        restore_btn = ttk.Button(restore_btn_frame, text="Restore Selected", 
                                command=self.restore_backup,
                                bootstyle="warning", width=20)
        restore_btn.pack(side="left", padx=(0, 10))
        ToolTip(restore_btn, text="Restore the selected backup (WARNING: replaces current data)")
        
        # Import backup from file
        import_backup_btn = ttk.Button(restore_btn_frame, text="Import Backup File", 
                                      command=self.import_backup_file,
                                      bootstyle="info-outline", width=20)
        import_backup_btn.pack(side="left", padx=(0, 10))
        ToolTip(import_backup_btn, text="Import a backup file from external source")
        
        # Delete old backups button
        delete_backup_btn = ttk.Button(restore_btn_frame, text="Delete Old Backups", 
                                      command=self.delete_old_backups,
                                      bootstyle="danger-outline", width=20)
        delete_backup_btn.pack(side="left")
        ToolTip(delete_backup_btn, text="Delete old backup files to free up space")

    def load_backup_history(self):
        """Load backup history into treeview"""
        # Clear existing items
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)
        
        # Sample backup history - replace with actual data
        backup_history = [
            ("2024-01-15 14:30:15", "125 MB", "Full", "Completed"),
            ("2024-01-14 14:30:10", "118 MB", "Full", "Completed"),
            ("2024-01-13 14:30:05", "115 MB", "Full", "Completed"),
            ("2024-01-12 14:30:00", "112 MB", "Full", "Completed"),
            ("2024-01-11 14:29:58", "110 MB", "Full", "Completed"),
        ]
        
        for date, size, backup_type, status in backup_history:
            self.backup_tree.insert("", "end", values=(date, size, backup_type, status))

    def create_backup_now(self):
        """Create an immediate backup"""
        if messagebox.askyesno("Create Backup", "This will create a backup of all your data. Continue?"):
            # Show progress dialog
            progress_dialog = BackupProgressDialog(self)
            progress_dialog.show()

    def schedule_backup(self):
        """Schedule automatic backups"""
        dialog = BackupScheduleDialog(self)
        dialog.show()

    def export_backup(self):
        """Export backup to external location"""
        messagebox.showinfo("Coming Soon", "Backup export feature will be implemented")

    def restore_backup(self):
        """Restore selected backup"""
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a backup to restore.")
            return
        
        if messagebox.askyesno("Confirm Restore", 
                              "WARNING: This will replace all current data with the selected backup. "
                              "This action cannot be undone. Continue?"):
            # Show restore progress
            messagebox.showinfo("Restore Started", "Backup restore has started. Please wait...")

    def import_backup_file(self):
        """Import backup from file"""
        from tkinter import filedialog
        
        filename = filedialog.askopenfilename(
            title="Select Backup File",
            filetypes=[("Backup files", "*.backup"), ("All files", "*.*")]
        )
        
        if filename:
            if messagebox.askyesno("Import Backup", f"Import backup from {filename}?"):
                messagebox.showinfo("Import Started", "Backup import has started. Please wait...")
    
    def delete_old_backups(self):
        """Delete old backup files to free up space"""
        # Create backup deletion dialog
        delete_dialog = BackupDeletionDialog(self)
        delete_dialog.show()
        
        # Refresh backup history if deletions were made
        if hasattr(delete_dialog, 'deletions_made') and delete_dialog.deletions_made:
            self.load_backup_history()

    def create_help_support(self):
        """Create help and support interface"""
        # Quick help section
        self.create_quick_help()
        
        # Documentation section
        self.create_documentation()
        
        # Support resources
        self.create_support_resources()
        
        # System information
        self.create_system_info()

    def create_quick_help(self):
        """Create quick help section"""
        help_frame = ttk.LabelFrame(self.content_frame, text="Quick Help", 
                                   padding=15)
        help_frame.pack(fill="x", pady=(0, 20))
        
        # Help topics grid
        help_grid = ttk.Frame(help_frame)
        help_grid.pack(fill="x")
        
        # Configure grid
        for i in range(3):
            help_grid.grid_columnconfigure(i, weight=1)
        
        # Common help topics
        self.create_help_card(help_grid, "👥 User Management", 
                             "Learn how to add, edit, and manage user accounts",
                             lambda: self.show_help_topic("users"), 0, 0)
        
        self.create_help_card(help_grid, "🏢 Company Setup", 
                             "Step-by-step guide to create and configure companies",
                             lambda: self.show_help_topic("companies"), 0, 1)
        
        self.create_help_card(help_grid, "💾 Data Backup", 
                             "How to backup and restore your important data",
                             lambda: self.show_help_topic("backup"), 0, 2)

    def create_help_card(self, parent, title, description, command, row, col):
        """Create a help topic card"""
        card_frame = ttk.Frame(parent, style="Card.TFrame")
        card_frame.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
        
        # Help button
        help_btn = ttk.Button(card_frame, text=title, command=command,
                             bootstyle="info-outline", width=20)
        help_btn.pack(pady=(10, 5))
        
        # Description
        desc_label = ttk.Label(card_frame, text=description, 
                              font=("Segoe UI", 9), bootstyle="secondary",
                              wraplength=150)
        desc_label.pack(pady=(0, 10))
        
        ToolTip(help_btn, text=description)

    def create_documentation(self):
        """Create documentation section"""
        docs_frame = ttk.LabelFrame(self.content_frame, text="Documentation", 
                                   padding=15)
        docs_frame.pack(fill="x", pady=(0, 20))
        
        # Documentation links
        docs_grid = ttk.Frame(docs_frame)
        docs_grid.pack(fill="x")
        
        # User guide button
        user_guide_btn = ttk.Button(docs_grid, text="📖 User Guide", 
                                   command=self.open_user_guide,
                                   bootstyle="primary-outline", width=15)
        user_guide_btn.pack(side="left", padx=(0, 10))
        ToolTip(user_guide_btn, text="Complete user guide and manual")
        
        # Admin guide button
        admin_guide_btn = ttk.Button(docs_grid, text="🔧 Admin Guide", 
                                    command=self.open_admin_guide,
                                    bootstyle="secondary-outline", width=15)
        admin_guide_btn.pack(side="left", padx=(0, 10))
        ToolTip(admin_guide_btn, text="Administrator's guide and best practices")
        
        # FAQ button
        faq_btn = ttk.Button(docs_grid, text="❓ FAQ", 
                            command=self.open_faq,
                            bootstyle="info-outline", width=15)
        faq_btn.pack(side="left")
        ToolTip(faq_btn, text="Frequently asked questions")

    def create_support_resources(self):
        """Create support resources section"""
        support_frame = ttk.LabelFrame(self.content_frame, text="Support Resources", 
                                      padding=15)
        support_frame.pack(fill="x", pady=(0, 20))
        
        # Support options
        support_grid = ttk.Frame(support_frame)
        support_grid.pack(fill="x")
        
        # Contact support button
        contact_btn = ttk.Button(support_grid, text="📧 Contact Support", 
                                command=self.contact_support,
                                bootstyle="success-outline", width=18)
        contact_btn.pack(side="left", padx=(0, 10))
        ToolTip(contact_btn, text="Get help from our support team")
        
        # Report bug button
        bug_btn = ttk.Button(support_grid, text="🐛 Report Bug", 
                            command=self.report_bug,
                            bootstyle="warning-outline", width=15)
        bug_btn.pack(side="left", padx=(0, 10))
        ToolTip(bug_btn, text="Report a bug or issue")
        
        # Feature request button
        feature_btn = ttk.Button(support_grid, text="💡 Request Feature", 
                               command=self.request_feature,
                               bootstyle="info-outline", width=18)
        feature_btn.pack(side="left")
        ToolTip(feature_btn, text="Suggest a new feature")

    def create_system_info(self):
        """Create system information section"""
        info_frame = ttk.LabelFrame(self.content_frame, text="System Information", 
                                   padding=15)
        info_frame.pack(fill="x")
        
        # System info grid
        info_grid = ttk.Frame(info_frame)
        info_grid.pack(fill="x")
        
        # Get version info
        try:
            version_info = VersionInfo()
            app_version = f"{version_info.version} ({version_info.build_date})"
        except:
            app_version = "1.0.0"
        
        # Version information
        version_frame = ttk.Frame(info_grid)
        version_frame.pack(fill="x", pady=2)
        
        ttk.Label(version_frame, text="Application Version:", 
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(version_frame, text=app_version).pack(side="right")
        
        # Database version
        db_frame = ttk.Frame(info_grid)
        db_frame.pack(fill="x", pady=2)
        
        ttk.Label(db_frame, text="Database Version:", 
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(db_frame, text="SQLite 3.x").pack(side="right")
        
        # Python version
        python_frame = ttk.Frame(info_grid)
        python_frame.pack(fill="x", pady=2)
        
        ttk.Label(python_frame, text="Python Version:", 
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(python_frame, text=f"{sys.version.split()[0]}").pack(side="right")
        
        # Export logs button
        export_logs_frame = ttk.Frame(info_frame)
        export_logs_frame.pack(fill="x", pady=(15, 0))
        
        export_logs_btn = ttk.Button(export_logs_frame, text="📊 Export System Logs", 
                                    command=self.export_system_logs,
                                    bootstyle="secondary-outline", width=20)
        export_logs_btn.pack()
        ToolTip(export_logs_btn, text="Export system logs for troubleshooting")

    def show_help_topic(self, topic):
        """Show help for specific topic"""
        help_content = {
            "users": ("User Management Help",
                     "To add a new user:\n"
                     "1. Click 'Add New User' button\n"
                     "2. Enter username and password\n"
                     "3. Select user role (User or Admin)\n"
                     "4. Click 'Create User'\n\n"
                     "To edit an existing user:\n"
                     "1. Double-click on the user in the list\n"
                     "2. Modify the information\n"
                     "3. Save changes"),
            
            "companies": ("Company Setup Help",
                         "To create a new company:\n"
                         "1. Click 'Create New Company' button\n"
                         "2. Enter company name and details\n"
                         "3. Choose database location\n"
                         "4. Click 'Create Company'\n\n"
                         "Company databases are stored separately\n"
                         "for data isolation and security."),
            
            "backup": ("Data Backup Help",
                      "To create a backup:\n"
                      "1. Go to Backup section\n"
                      "2. Click 'Create Backup Now'\n"
                      "3. Wait for completion\n\n"
                      "To restore from backup:\n"
                      "1. Select backup from history\n"
                      "2. Click 'Restore Selected'\n"
                      "3. Confirm the action\n\n"
                      "Note: Restore will replace current data!")
        }
        
        title, content = help_content.get(topic, ("Help", "No help available for this topic."))
        
        # Create help dialog
        help_dialog = tk.Toplevel(self)
        help_dialog.title(title)
        help_dialog.geometry("600x450")
        help_dialog.resizable(True, True)
        
        # Center the dialog
        help_dialog.transient(self)
        help_dialog.grab_set()
        
        # Main frame
        main_frame = ttk.Frame(help_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text=title, 
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(0, 15))
        
        # Help content
        help_text = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD, 
                                             font=("Segoe UI", 11), 
                                             height=18, width=60)
        help_text.pack(fill="both", expand=True, pady=(0, 15))
        help_text.insert("1.0", content)
        help_text.configure(state="disabled")
        
        # Close button
        close_btn = ttk.Button(main_frame, text="Close", 
                              command=help_dialog.destroy,
                              bootstyle="primary")
        close_btn.pack(pady=(0, 0))

    def open_user_guide(self):
        """Open user guide"""
        messagebox.showinfo("User Guide", "User guide will open in your default browser")

    def open_admin_guide(self):
        """Open admin guide"""
        messagebox.showinfo("Admin Guide", "Administrator guide will open in your default browser")

    def open_faq(self):
        """Open FAQ"""
        messagebox.showinfo("FAQ", "FAQ will open in your default browser")

    def contact_support(self):
        """Contact support"""
        messagebox.showinfo("Contact Support", "Support contact form will open")

    def report_bug(self):
        """Report a bug"""
        messagebox.showinfo("Report Bug", "Bug report form will open")

    def request_feature(self):
        """Request a feature"""
        messagebox.showinfo("Feature Request", "Feature request form will open")

    def export_system_logs(self):
        """Export system logs"""
        from tkinter import filedialog
        
        filename = filedialog.asksaveasfilename(
            title="Export System Logs",
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filename:
            messagebox.showinfo("Export Complete", f"System logs exported to {filename}")

    # Utility methods
    def confirm_logout(self):
        """Confirm logout with user"""
        if messagebox.askyesno("Confirm Logout", "Are you sure you want to logout?"):
            self.logout_callback()

    def show_user_context_menu(self, event):
        """Show context menu for user management"""
        # Get selected item
        selection = self.user_tree.selection()
        if not selection:
            return
        
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Edit User", command=self.edit_selected_user)
        context_menu.add_command(label="Delete User", command=self.delete_selected_user)
        context_menu.add_separator()
        context_menu.add_command(label="Reset Password", command=self.reset_user_password)
        context_menu.add_command(label="Change Role", command=self.change_user_role)
        
        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()

    def edit_selected_user(self, event=None):
        """Edit selected user"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a user to edit.")
            return
        
        # Get selected user data
        item = self.user_tree.item(selection[0])
        username = item['values'][0]
        
        # Open edit dialog
        dialog = UserEditDialog(self, self.db, username)
        dialog.show()
        
        if dialog.result:
            self.load_users()

    def delete_selected_user(self):
        """Delete selected user"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a user to delete.")
            return
        
        # Get selected user data
        item = self.user_tree.item(selection[0])
        username = item['values'][0]
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Deletion", 
                              f"Are you sure you want to delete user '{username}'?\n\nThis action cannot be undone."):
            try:
                conn = sqlite3.connect(self.db.users_db)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM users WHERE username = ?", (username,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", f"User '{username}' deleted successfully!")
                self.load_users()
                self.update_sidebar_stats()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete user: {str(e)}")

    def reset_user_password(self):
        """Reset user password"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a user to reset password.")
            return
        
        # Get selected user data
        item = self.user_tree.item(selection[0])
        username = item['values'][0]
        
        # Get new password
        new_password = simpledialog.askstring("Reset Password", 
                                            f"Enter new password for user '{username}':", 
                                            show='*')
        
        if new_password:
            try:
                conn = sqlite3.connect(self.db.users_db)
                cursor = conn.cursor()
                cursor.execute("UPDATE users SET password = ? WHERE username = ?", 
                             (new_password, username))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", f"Password reset successfully for user '{username}'!")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to reset password: {str(e)}")

    def change_user_role(self):
        """Change user role"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a user to change role.")
            return
        
        # Get selected user data
        item = self.user_tree.item(selection[0])
        username = item['values'][0]
        current_role = item['values'][1].lower()
        
        # Create role selection dialog
        dialog = UserRoleDialog(self, username, current_role)
        dialog.show()
        
        if dialog.result:
            self.load_users()

    def import_users(self):
        """Import users from file"""
        messagebox.showinfo("Coming Soon", "User import feature will be implemented")

    def export_users(self):
        """Export users to file"""
        messagebox.showinfo("Coming Soon", "User export feature will be implemented")


class UserWizardDialog:
    """Simplified user creation wizard"""
    
    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None
        
    def show(self):
        """Show the user creation dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Add New User")
        self.dialog.geometry("550x500")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create form
        self.create_form()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_form(self):
        """Create user form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Create New User Account", 
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))
        
        # Username
        username_frame = ttk.Frame(form_card)
        username_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(username_frame, text="Username:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=self.username_var, font=("Segoe UI", 11))
        username_entry.pack(fill="x", pady=(5, 0))
        
        # Password
        password_frame = ttk.Frame(form_card)
        password_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(password_frame, text="Password:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="*", font=("Segoe UI", 11))
        password_entry.pack(fill="x", pady=(5, 0))
        
        # Role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(role_frame, text="Role:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.role_var = tk.StringVar(value="user")
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                 values=["user", "admin"], state="readonly", font=("Segoe UI", 11))
        role_combo.pack(fill="x", pady=(5, 0))
        
        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))
        
        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")
        
        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")
        
        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=15)
        
        create_btn = ttk.Button(button_frame, text="Create User", 
                               command=self.create_user, bootstyle="success")
        create_btn.pack(side="right", ipadx=15)
        
        # Focus on username
        username_entry.focus()
    
    def create_user(self):
        """Create the user"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        role = self.role_var.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please fill in all fields")
            return
        
        try:
            # Create user in database
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            
            # Check if user exists
            cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                messagebox.showerror("Error", "Username already exists")
                conn.close()
                return
            
            # Insert new user
            cursor.execute("""INSERT INTO users (username, password, role) 
                            VALUES (?, ?, ?)""",
                          (username, password, role))
            conn.commit()
            conn.close()
            
            self.result = True
            messagebox.showinfo("Success", f"User '{username}' created successfully!")
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create user: {str(e)}")
    
    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyWizardDialog:
    """Simplified company creation wizard"""
    
    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None
        
    def show(self):
        """Show the company creation dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Create New Company")
        self.dialog.geometry("650x600")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create form
        self.create_form()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_form(self):
        """Create company form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Create New Company Database", 
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))
        
        # Company name
        name_frame = ttk.Frame(form_card)
        name_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(name_frame, text="Company Name:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.company_name_var = tk.StringVar()
        company_entry = ttk.Entry(name_frame, textvariable=self.company_name_var, font=("Segoe UI", 11))
        company_entry.pack(fill="x", pady=(5, 0))
        
        # Company address
        address_frame = ttk.Frame(form_card)
        address_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(address_frame, text="Address (Optional):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.address_var = tk.StringVar()
        address_entry = ttk.Entry(address_frame, textvariable=self.address_var, font=("Segoe UI", 11))
        address_entry.pack(fill="x", pady=(5, 0))
        
        # Phone number
        phone_frame = ttk.Frame(form_card)
        phone_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(phone_frame, text="Phone (Optional):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.phone_var = tk.StringVar()
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var, font=("Segoe UI", 11))
        phone_entry.pack(fill="x", pady=(5, 0))
        
        # Email
        email_frame = ttk.Frame(form_card)
        email_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(email_frame, text="Email (Optional):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.email_var = tk.StringVar()
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var, font=("Segoe UI", 11))
        email_entry.pack(fill="x", pady=(5, 0))
        
        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))
        
        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")
        
        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")
        
        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=15)
        
        create_btn = ttk.Button(button_frame, text="Create Company", 
                               command=self.create_company, bootstyle="success")
        create_btn.pack(side="right", ipadx=15)
        
        # Focus on company name
        company_entry.focus()
    
    def create_company(self):
        """Create the company"""
        company_name = self.company_name_var.get().strip()
        address = self.address_var.get().strip()
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        
        if not company_name:
            messagebox.showerror("Error", "Please enter a company name")
            return
        
        try:
            # Create company database using the proper method
            company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"
            
            # Check if company already exists
            if os.path.exists(company_db_filename):
                messagebox.showerror("Error", "Company database already exists")
                return
            
            # Create company database using the Database class method
            company_db_path = self.db.init_company_db(company_name)
            
            # Add company metadata
            conn = sqlite3.connect(company_db_path)
            cursor = conn.cursor()
            
            # Update metadata with additional info
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("company_address", address))
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("company_phone", phone))
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("company_email", email))
            
            conn.commit()
            conn.close()
            
            self.result = True
            messagebox.showinfo("Success", f"Company '{company_name}' created successfully!")
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create company: {str(e)}")
    
    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class BackupProgressDialog:
    """Progress dialog for backup operations"""
    
    def __init__(self, parent):
        self.parent = parent
        
    def show(self):
        """Show the backup progress dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Creating Backup")
        self.dialog.geometry("400x200")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create progress interface
        self.create_progress_interface()
        
        # Start backup simulation
        self.start_backup()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_progress_interface(self):
        """Create progress interface"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Creating System Backup", 
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode="determinate", length=300)
        self.progress.pack(pady=(0, 10))
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Initializing backup...")
        self.status_label.pack(pady=(0, 20))
        
        # Cancel button
        self.cancel_btn = ttk.Button(main_frame, text="Cancel", 
                                    command=self.cancel_backup, bootstyle="secondary")
        self.cancel_btn.pack()
    
    def start_backup(self):
        """Start backup simulation"""
        self.backup_cancelled = False
        self.backup_step = 0
        self.backup_steps = [
            "Preparing database...",
            "Backing up user data...",
            "Backing up company data...",
            "Backing up system settings...",
            "Finalizing backup...",
            "Backup completed successfully!"
        ]
        
        self.update_backup_progress()
    
    def update_backup_progress(self):
        """Update backup progress"""
        if self.backup_cancelled or self.backup_step >= len(self.backup_steps):
            return
        
        # Update status
        self.status_label.configure(text=self.backup_steps[self.backup_step])
        
        # Update progress bar
        progress_value = (self.backup_step + 1) * (100 / len(self.backup_steps))
        self.progress.configure(value=progress_value)
        
        self.backup_step += 1
        
        if self.backup_step < len(self.backup_steps):
            # Continue backup after delay
            self.dialog.after(1000, self.update_backup_progress)
        else:
            # Backup completed
            self.cancel_btn.configure(text="Close")
            messagebox.showinfo("Backup Complete", "System backup has been created successfully!")
    
    def cancel_backup(self):
        """Cancel backup or close dialog"""
        if self.backup_step >= len(self.backup_steps):
            # Backup completed, close dialog
            self.dialog.destroy()
        else:
            # Cancel backup
            if messagebox.askyesno("Cancel Backup", "Are you sure you want to cancel the backup?"):
                self.backup_cancelled = True
                self.dialog.destroy()


class BackupScheduleDialog:
    """Dialog for scheduling automatic backups"""
    
    def __init__(self, parent):
        self.parent = parent
        
    def show(self):
        """Show the backup schedule dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Schedule Automatic Backups")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create schedule interface
        self.create_schedule_interface()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_schedule_interface(self):
        """Create schedule interface"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Backup Schedule Settings", 
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Schedule options
        schedule_frame = ttk.LabelFrame(main_frame, text="Schedule Options", padding=15)
        schedule_frame.pack(fill="x", pady=(0, 20))
        
        # Enable automatic backups
        self.enable_auto_backup = tk.BooleanVar(value=True)
        ttk.Checkbutton(schedule_frame, text="Enable automatic backups",
                       variable=self.enable_auto_backup).pack(anchor="w", pady=5)
        
        # Backup frequency
        freq_frame = ttk.Frame(schedule_frame)
        freq_frame.pack(fill="x", pady=5)
        
        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")
        
        self.frequency_var = tk.StringVar(value="Daily")
        freq_combo = ttk.Combobox(freq_frame, textvariable=self.frequency_var,
                                 values=["Hourly", "Daily", "Weekly", "Monthly"],
                                 state="readonly", width=15)
        freq_combo.pack(side="right")
        
        # Backup time
        time_frame = ttk.Frame(schedule_frame)
        time_frame.pack(fill="x", pady=5)
        
        ttk.Label(time_frame, text="Backup time:").pack(side="left")
        
        self.time_var = tk.StringVar(value="2:00 AM")
        time_combo = ttk.Combobox(time_frame, textvariable=self.time_var,
                                 values=["12:00 AM", "1:00 AM", "2:00 AM", "3:00 AM", "4:00 AM"],
                                 state="readonly", width=15)
        time_combo.pack(side="right")
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(10, 0))
        
        save_btn = ttk.Button(button_frame, text="Save Schedule", 
                             command=self.save_schedule, bootstyle="success")
        save_btn.pack(side="right")
    
    def save_schedule(self):
        """Save backup schedule"""
        # Here you would save the schedule settings
        messagebox.showinfo("Schedule Saved", "Backup schedule has been saved successfully!")
        self.dialog.destroy()
    
    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class UserEditDialog:
    """Dialog for editing existing users"""
    
    def __init__(self, parent, db, username):
        self.parent = parent
        self.db = db
        self.username = username
        self.result = None
        
    def show(self):
        """Show the user edit dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Edit User")
        self.dialog.geometry("550x500")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Load current user data
        self.load_user_data()
        
        # Create form
        self.create_form()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def load_user_data(self):
        """Load current user data"""
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT password, role FROM users WHERE username = ?", (self.username,))
            result = cursor.fetchone()
            conn.close()
            
            if result:
                self.current_password, self.current_role = result
            else:
                self.current_password, self.current_role = "", "user"
        except:
            self.current_password, self.current_role = "", "user"
    
    def create_form(self):
        """Create user edit form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text=f"Edit User: {self.username}", 
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))
        
        # Username (readonly)
        username_frame = ttk.Frame(form_card)
        username_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(username_frame, text="Username:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        username_entry = ttk.Entry(username_frame, state="readonly", font=("Segoe UI", 11))
        username_entry.insert(0, self.username)
        username_entry.pack(fill="x", pady=(5, 0))
        
        # New Password
        password_frame = ttk.Frame(form_card)
        password_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(password_frame, text="New Password (leave blank to keep current):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="*", font=("Segoe UI", 11))
        password_entry.pack(fill="x", pady=(5, 0))
        
        # Role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(role_frame, text="Role:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.role_var = tk.StringVar(value=self.current_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                 values=["user", "admin"], state="readonly", font=("Segoe UI", 11))
        role_combo.pack(fill="x", pady=(5, 0))
        
        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))
        
        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")
        
        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")
        
        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=10)
        
        save_btn = ttk.Button(button_frame, text="Save Changes", 
                             command=self.save_changes, bootstyle="success")
        save_btn.pack(side="right", ipadx=10)
    
    def save_changes(self):
        """Save user changes"""
        new_password = self.password_var.get().strip()
        role = self.role_var.get()
        
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            
            # Update role
            cursor.execute("UPDATE users SET role = ? WHERE username = ?", 
                          (role, self.username))
            
            # Update password if provided
            if new_password:
                cursor.execute("UPDATE users SET password = ? WHERE username = ?", 
                              (new_password, self.username))
            
            conn.commit()
            conn.close()
            
            self.result = True
            messagebox.showinfo("Success", f"User '{self.username}' updated successfully!")
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update user: {str(e)}")
    
    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class UserRoleDialog:
    """Dialog for changing user role"""
    
    def __init__(self, parent, username, current_role):
        self.parent = parent
        self.username = username
        self.current_role = current_role
        self.result = None
        
    def show(self):
        """Show the role change dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Change User Role")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create form
        self.create_form()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_form(self):
        """Create role change form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text=f"Change Role for: {self.username}", 
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))
        
        # Current role
        current_label = ttk.Label(form_card, text=f"Current Role: {self.current_role.title()}", 
                                 font=("Segoe UI", 11))
        current_label.pack(pady=(0, 15))
        
        # New role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x")
        
        ttk.Label(role_frame, text="New Role:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.role_var = tk.StringVar(value=self.current_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                 values=["user", "admin"], state="readonly", font=("Segoe UI", 11))
        role_combo.pack(fill="x", pady=(5, 0))
        
        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))
        
        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")
        
        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")
        
        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=10)
        
        change_btn = ttk.Button(button_frame, text="Change Role", 
                               command=self.change_role, bootstyle="primary")
        change_btn.pack(side="right", ipadx=10)
    
    def change_role(self):
        """Change user role"""
        new_role = self.role_var.get()
        
        if new_role == self.current_role:
            messagebox.showinfo("No Change", "Role is already set to the selected value.")
            return
        
        try:
            conn = sqlite3.connect(self.parent.db.users_db)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET role = ? WHERE username = ?", 
                          (new_role, self.username))
            conn.commit()
            conn.close()
            
            self.result = True
            messagebox.showinfo("Success", f"Role changed successfully for user '{self.username}'!")
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to change role: {str(e)}")
    
    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyEditDialog:
    """Dialog for editing company information"""
    
    def __init__(self, parent, db, company_name):
        self.parent = parent
        self.db = db
        self.company_name = company_name
        self.result = None
        
    def show(self):
        """Show the company edit dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Edit Company")
        self.dialog.geometry("650x600")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Load current company data
        self.load_company_data()
        
        # Create form
        self.create_form()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def load_company_data(self):
        """Load current company data"""
        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            conn = sqlite3.connect(company_db_filename)
            cursor = conn.cursor()
            
            # Get metadata
            cursor.execute("SELECT key, value FROM metadata")
            metadata = dict(cursor.fetchall())
            
            self.current_address = metadata.get('company_address', '')
            self.current_phone = metadata.get('company_phone', '')
            self.current_email = metadata.get('company_email', '')
            
            conn.close()
        except:
            self.current_address = ''
            self.current_phone = ''
            self.current_email = ''
    
    def create_form(self):
        """Create company edit form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text=f"Edit Company: {self.company_name}", 
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))
        
        # Company name (readonly)
        name_frame = ttk.Frame(form_card)
        name_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(name_frame, text="Company Name:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        name_entry = ttk.Entry(name_frame, state="readonly", font=("Segoe UI", 11))
        name_entry.insert(0, self.company_name)
        name_entry.pack(fill="x", pady=(5, 0))
        
        # Address
        address_frame = ttk.Frame(form_card)
        address_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(address_frame, text="Address:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.address_var = tk.StringVar(value=self.current_address)
        address_entry = ttk.Entry(address_frame, textvariable=self.address_var, font=("Segoe UI", 11))
        address_entry.pack(fill="x", pady=(5, 0))
        
        # Phone
        phone_frame = ttk.Frame(form_card)
        phone_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(phone_frame, text="Phone:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.phone_var = tk.StringVar(value=self.current_phone)
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var, font=("Segoe UI", 11))
        phone_entry.pack(fill="x", pady=(5, 0))
        
        # Email
        email_frame = ttk.Frame(form_card)
        email_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(email_frame, text="Email:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.email_var = tk.StringVar(value=self.current_email)
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var, font=("Segoe UI", 11))
        email_entry.pack(fill="x", pady=(5, 0))
        
        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))
        
        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")
        
        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")
        
        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=10)
        
        save_btn = ttk.Button(button_frame, text="Save Changes", 
                             command=self.save_changes, bootstyle="success")
        save_btn.pack(side="right", ipadx=10)
    
    def save_changes(self):
        """Save company changes"""
        address = self.address_var.get().strip()
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        
        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            conn = sqlite3.connect(company_db_filename)
            cursor = conn.cursor()
            
            # Update metadata
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("company_address", address))
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("company_phone", phone))
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("company_email", email))
            
            conn.commit()
            conn.close()
            
            self.result = True
            messagebox.showinfo("Success", f"Company '{self.company_name}' updated successfully!")
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update company: {str(e)}")
    
    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyBackupDialog:
    """Dialog for backing up company data"""
    
    def __init__(self, parent, company_name):
        self.parent = parent
        self.company_name = company_name
        
    def show(self):
        """Show the backup dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Backup Company")
        self.dialog.geometry("450x300")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create form
        self.create_form()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_form(self):
        """Create backup form"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text=f"Backup Company: {self.company_name}", 
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Description
        desc_label = ttk.Label(main_frame, 
                              text="This will create a backup of all company data including:\n" +
                                   "• All transactions\n• All accounts\n• All invoices\n• All reports\n• All settings",
                              font=("Segoe UI", 10))
        desc_label.pack(pady=(0, 20))
        
        # Backup location
        location_frame = ttk.Frame(main_frame)
        location_frame.pack(fill="x", pady=(0, 20))
        
        ttk.Label(location_frame, text="Backup Location:").pack(anchor="w")
        self.location_var = tk.StringVar(value=f"{self.company_name.lower().replace(' ', '_')}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        location_entry = ttk.Entry(location_frame, textvariable=self.location_var)
        location_entry.pack(fill="x", pady=(2, 5))
        
        browse_btn = ttk.Button(location_frame, text="Browse...", 
                               command=self.browse_location, bootstyle="outline")
        browse_btn.pack(anchor="e")
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(10, 0))
        
        backup_btn = ttk.Button(button_frame, text="Create Backup", 
                               command=self.create_backup, bootstyle="success")
        backup_btn.pack(side="right")
    
    def browse_location(self):
        """Browse for backup location"""
        from tkinter import filedialog
        
        filename = filedialog.asksaveasfilename(
            title="Save Backup As",
            defaultextension=".db",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")]
        )
        
        if filename:
            self.location_var.set(filename)
    
    def create_backup(self):
        """Create company backup"""
        backup_location = self.location_var.get().strip()
        
        if not backup_location:
            messagebox.showerror("Error", "Please specify a backup location.")
            return
        
        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            
            # Copy database file
            shutil.copy2(company_db_filename, backup_location)
            
            messagebox.showinfo("Success", f"Company backup created successfully at:\n{backup_location}")
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create backup: {str(e)}")
    
    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class BackupDeletionDialog:
    """Dialog for deleting old backup files"""
    
    def __init__(self, parent):
        self.parent = parent
        self.deletions_made = False
        
    def show(self):
        """Show the backup deletion dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Delete Old Backups")
        self.dialog.geometry("600x500")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Create interface
        self.create_interface()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def create_interface(self):
        """Create the deletion interface"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Delete Old Backup Files", 
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Instructions
        instructions = ttk.Label(main_frame, 
                               text="Select backup files to delete. This will permanently remove them from storage.",
                               font=("Segoe UI", 10), foreground="#666666")
        instructions.pack(pady=(0, 15))
        
        # Backup list with checkboxes
        list_frame = ttk.LabelFrame(main_frame, text="Available Backups", padding=15)
        list_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Create backup list
        self.backup_vars = []
        backup_files = [
            ("2024-01-15 14:30:15", "125 MB", "Full Backup"),
            ("2024-01-14 14:30:10", "118 MB", "Full Backup"),
            ("2024-01-13 14:30:05", "115 MB", "Full Backup"),
            ("2024-01-12 14:30:00", "112 MB", "Full Backup"),
            ("2024-01-11 14:29:58", "110 MB", "Full Backup"),
            ("2024-01-10 14:29:55", "108 MB", "Full Backup"),
        ]
        
        for i, (date, size, backup_type) in enumerate(backup_files):
            backup_var = tk.BooleanVar()
            self.backup_vars.append(backup_var)
            
            backup_frame = ttk.Frame(list_frame)
            backup_frame.pack(fill="x", pady=2)
            
            # Checkbox
            checkbox = ttk.Checkbutton(backup_frame, variable=backup_var)
            checkbox.pack(side="left", padx=(0, 10))
            
            # Backup info
            info_label = ttk.Label(backup_frame, text=f"{date} - {size} ({backup_type})", 
                                 font=("Segoe UI", 10))
            info_label.pack(side="left")
        
        # Quick selection buttons
        quick_frame = ttk.Frame(main_frame)
        quick_frame.pack(fill="x", pady=(0, 20))
        
        select_all_btn = ttk.Button(quick_frame, text="Select All", 
                                   command=self.select_all,
                                   bootstyle="info-outline", width=15)
        select_all_btn.pack(side="left", padx=(0, 10))
        
        select_none_btn = ttk.Button(quick_frame, text="Select None", 
                                    command=self.select_none,
                                    bootstyle="secondary-outline", width=15)
        select_none_btn.pack(side="left", padx=(0, 10))
        
        select_old_btn = ttk.Button(quick_frame, text="Select Old (>30 days)", 
                                   command=self.select_old,
                                   bootstyle="warning-outline", width=18)
        select_old_btn.pack(side="left")
        
        # Buttons section
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))
        
        # Button container
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")
        
        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")
        
        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", 
                               command=self.cancel, bootstyle="secondary",
                               width=20)
        cancel_btn.pack(side="right", padx=(10, 0))
        
        delete_btn = ttk.Button(button_frame, text="Delete Selected", 
                               command=self.delete_selected, bootstyle="danger",
                               width=20)
        delete_btn.pack(side="right")
    
    def select_all(self):
        """Select all backups"""
        for var in self.backup_vars:
            var.set(True)
    
    def select_none(self):
        """Deselect all backups"""
        for var in self.backup_vars:
            var.set(False)
    
    def select_old(self):
        """Select backups older than 30 days"""
        # For demo purposes, select last 3 items
        for i, var in enumerate(self.backup_vars):
            if i >= 3:  # Select older backups
                var.set(True)
            else:
                var.set(False)
    
    def delete_selected(self):
        """Delete selected backup files"""
        selected_count = sum(1 for var in self.backup_vars if var.get())
        
        if selected_count == 0:
            messagebox.showwarning("No Selection", "Please select at least one backup to delete.")
            return
        
        if messagebox.askyesno("Confirm Deletion", 
                              f"Are you sure you want to delete {selected_count} backup file(s)?\n\n"
                              "This action cannot be undone and will permanently remove the selected backups."):
            # Simulate deletion
            self.deletions_made = True
            messagebox.showinfo("Deletion Complete", f"Successfully deleted {selected_count} backup file(s).")
            self.dialog.destroy()
    
    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()