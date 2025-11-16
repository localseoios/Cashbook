import os
import sys
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext
import json
import threading
import webbrowser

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
        
        self.create_widgets()
        self.load_dashboard_data()

    def create_widgets(self):
        """Create the main admin interface with user-friendly design"""
        # Main container with sidebar + content layout
        main_container = ttk.Frame(self)
        main_container.pack(fill="both", expand=True)
        
        # Configure grid layout
        main_container.grid_columnconfigure(1, weight=1)
        main_container.grid_rowconfigure(0, weight=1)
        
        # Create sidebar navigation
        self.create_sidebar(main_container)
        
        # Create main content area
        self.create_content_area(main_container)
        
        # Show overview by default
        self.show_section("overview")

    def create_sidebar(self, parent):
        """Create modern sidebar navigation"""
        sidebar = ttk.Frame(parent, padding=10)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 1))
        sidebar.configure(style="Card.TFrame")
        
        # Sidebar header
        header_frame = ttk.Frame(sidebar)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # App logo/title
        app_title = ttk.Label(header_frame, text="📊 System Admin", 
                             font=("Segoe UI", 14, "bold"))
        app_title.pack()
        
        # Welcome message
        welcome_msg = ttk.Label(header_frame, text=f"Welcome, {self.username}",
                               font=("Segoe UI", 10), bootstyle="secondary")
        welcome_msg.pack(pady=(5, 0))
        
        # Navigation sections
        self.create_nav_section(sidebar, "📈 Overview", "overview", 
                               "System status and quick actions")
        
        self.create_nav_section(sidebar, "👥 Manage Users", "users",
                               "Add, edit, and manage user accounts")
        
        self.create_nav_section(sidebar, "🏢 Manage Companies", "companies", 
                               "Create and organize company data")
        
        self.create_nav_section(sidebar, "⚙️ System Settings", "settings",
                               "Configure application preferences")
        
        self.create_nav_section(sidebar, "💾 Data Management", "data",
                               "Backup, restore, and maintenance")
        
        self.create_nav_section(sidebar, "📚 Help & Support", "help",
                               "Documentation and troubleshooting")
        
        # Sidebar footer
        footer_frame = ttk.Frame(sidebar)
        footer_frame.pack(side="bottom", fill="x", pady=(20, 0))
        
        # Quick stats
        self.quick_stats = ttk.Label(footer_frame, text="Loading...", 
                                    font=("Segoe UI", 8), bootstyle="secondary")
        self.quick_stats.pack()
        
        # Logout button
        logout_btn = ttk.Button(footer_frame, text="🚪 Logout", 
                               command=self.logout_callback, bootstyle="danger-outline")
        logout_btn.pack(fill="x", pady=(10, 0))

    def create_nav_section(self, parent, title, section_id, description):
        """Create a navigation section button"""
        nav_frame = ttk.Frame(parent)
        nav_frame.pack(fill="x", pady=2)
        
        # Create button with hover effects
        btn = ttk.Button(nav_frame, text=title, 
                        command=lambda: self.show_section(section_id),
                        bootstyle="outline", width=25)
        btn.pack(fill="x")
        
        # Add tooltip with description
        ToolTip(btn, text=description)
        
        # Store button reference for highlighting active section
        setattr(self, f"nav_btn_{section_id}", btn)

    def create_content_area(self, parent):
        """Create main content area"""
        # Content container with padding
        content_container = ttk.Frame(parent, padding=20)
        content_container.grid(row=0, column=1, sticky="nsew")
        content_container.grid_rowconfigure(0, weight=1)
        content_container.grid_columnconfigure(0, weight=1)
        
        # Scrollable content frame
        self.content_canvas = tk.Canvas(content_container, highlightthickness=0)
        content_scrollbar = ttk.Scrollbar(content_container, orient="vertical", 
                                         command=self.content_canvas.yview)
        self.scrollable_content = ttk.Frame(self.content_canvas)
        
        self.scrollable_content.bind(
            "<Configure>",
            lambda e: self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))
        )
        
        self.content_canvas.create_window((0, 0), window=self.scrollable_content, anchor="nw")
        self.content_canvas.configure(yscrollcommand=content_scrollbar.set)
        
        # Pack canvas and scrollbar
        self.content_canvas.grid(row=0, column=0, sticky="nsew")
        content_scrollbar.grid(row=0, column=1, sticky="ns")
        
        # Bind mouse wheel
        def _on_mousewheel(event):
            self.content_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.content_canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def show_section(self, section_id):
        """Show the selected section and update navigation"""
        # Clear current content
        for widget in self.scrollable_content.winfo_children():
            widget.destroy()
            
        # Update navigation button styles
        self.update_nav_buttons(section_id)
        
        # Show the requested section
        self.current_section = section_id
        
        if section_id == "overview":
            self.create_overview_content()
        elif section_id == "users":
            self.create_users_content()
        elif section_id == "companies":
            self.create_companies_content()
        elif section_id == "settings":
            self.create_settings_content()
        elif section_id == "data":
            self.create_data_content()
        elif section_id == "help":
            self.create_help_content()

    def update_nav_buttons(self, active_section):
        """Update navigation button styles to show active section"""
        sections = ["overview", "users", "companies", "settings", "data", "help"]
        
        for section in sections:
            btn = getattr(self, f"nav_btn_{section}", None)
            if btn:
                if section == active_section:
                    btn.configure(bootstyle="primary")
                else:
                    btn.configure(bootstyle="outline")

    def create_overview_content(self):
        """Create system overview dashboard"""
        # Page header
        self.create_page_header("System Overview", 
                               "Welcome to your administration dashboard")
        
        # Quick stats cards
        stats_frame = ttk.Frame(self.scrollable_content)
        stats_frame.pack(fill="x", pady=(0, 20))
        
        # Configure grid for responsive layout
        stats_frame.grid_columnconfigure(0, weight=1)
        stats_frame.grid_columnconfigure(1, weight=1)
        stats_frame.grid_columnconfigure(2, weight=1)
        
        # System status card
        self.create_stat_card(stats_frame, "System Status", "🟢 Running", 
                             "All systems operational", SUCCESS, 0, 0)
        
        # Users card
        user_count = self.get_user_count()
        self.create_stat_card(stats_frame, "Total Users", str(user_count), 
                             "Active user accounts", INFO, 0, 1)
        
        # Companies card
        company_count = self.get_company_count()
        self.create_stat_card(stats_frame, "Companies", str(company_count), 
                             "Active company databases", PRIMARY, 0, 2)
        
        # Quick actions section
        self.create_quick_actions()
        
        # Recent activity
        self.create_recent_activity()
        
        # System health indicators
        self.create_system_health()

    def create_page_header(self, title, subtitle):
        """Create a standard page header"""
        header_frame = ttk.Frame(self.scrollable_content)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text=title, 
                               font=("Segoe UI", 18, "bold"))
        title_label.pack(anchor="w")
        
        if subtitle:
            subtitle_label = ttk.Label(header_frame, text=subtitle,
                                      font=("Segoe UI", 11), bootstyle="secondary")
            subtitle_label.pack(anchor="w", pady=(2, 0))
            
        # Add separator
        separator = ttk.Separator(header_frame, orient="horizontal")
        separator.pack(fill="x", pady=(10, 0))

    def create_stat_card(self, parent, title, value, subtitle, style, row, col):
        """Create a statistics card"""
        card = ttk.Labelframe(parent, text=title, padding=15, bootstyle=style)
        card.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
        
        value_label = ttk.Label(card, text=value, font=("Segoe UI", 20, "bold"))
        value_label.pack()
        
        subtitle_label = ttk.Label(card, text=subtitle, font=("Segoe UI", 9),
                                  bootstyle="secondary")
        subtitle_label.pack(pady=(5, 0))

    def create_quick_actions(self):
        """Create quick action buttons"""
        actions_frame = ttk.Labelframe(self.scrollable_content, text="Quick Actions", 
                                      padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))
        
        # Create action grid
        actions_grid = ttk.Frame(actions_frame)
        actions_grid.pack(fill="x")
        
        # Configure grid
        for i in range(3):
            actions_grid.grid_columnconfigure(i, weight=1)
        
        # Common actions
        self.create_action_button(actions_grid, "➕ Add New User", 
                                 lambda: self.show_section("users"),
                                 "Create a new user account", 0, 0)
        
        self.create_action_button(actions_grid, "🏢 Create Company", 
                                 lambda: self.show_section("companies"),
                                 "Set up a new company database", 0, 1)
        
        self.create_action_button(actions_grid, "💾 Backup Data", 
                                 lambda: self.show_section("data"),
                                 "Create a backup of system data", 0, 2)

    def create_action_button(self, parent, text, command, tooltip, row, col):
        """Create an action button with icon and tooltip"""
        btn = ttk.Button(parent, text=text, command=command, 
                        bootstyle="outline", width=20)
        btn.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
        ToolTip(btn, text=tooltip)

    def create_recent_activity(self):
        """Create recent activity section"""
        activity_frame = ttk.Labelframe(self.scrollable_content, text="Recent Activity", 
                                       padding=15)
        activity_frame.pack(fill="x", pady=(0, 20))
        
        # Activity list
        activity_text = tk.Text(activity_frame, height=6, wrap=tk.WORD,
                               font=("Segoe UI", 10), state=tk.DISABLED)
        activity_text.pack(fill="x")
        
        # Load recent activity
        self.load_recent_activity(activity_text)

    def create_system_health(self):
        """Create system health indicators"""
        health_frame = ttk.Labelframe(self.scrollable_content, text="System Health", 
                                     padding=15)
        health_frame.pack(fill="x", pady=(0, 20))
        
        # Health indicators grid
        health_grid = ttk.Frame(health_frame)
        health_grid.pack(fill="x")
        
        # Configure grid
        for i in range(4):
            health_grid.grid_columnconfigure(i, weight=1)
        
        # Database health
        db_status = self.check_database_health()
        self.create_health_indicator(health_grid, "Database", db_status, 0, 0)
        
        # Disk space
        disk_status = self.check_disk_space()
        self.create_health_indicator(health_grid, "Disk Space", disk_status, 0, 1)
        
        # Backup status
        backup_status = self.check_backup_status()
        self.create_health_indicator(health_grid, "Backups", backup_status, 0, 2)
        
        # Updates
        update_status = self.check_updates()
        self.create_health_indicator(health_grid, "Updates", update_status, 0, 3)

    def create_health_indicator(self, parent, name, status, row, col):
        """Create a health status indicator"""
        indicator_frame = ttk.Frame(parent)
        indicator_frame.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
        
        # Status icon and color
        if status == "good":
            icon = "🟢"
            color = SUCCESS
        elif status == "warning":
            icon = "🟡"
            color = WARNING
        else:
            icon = "🔴"
            color = DANGER
        
        status_label = ttk.Label(indicator_frame, text=f"{icon} {name}",
                                font=("Segoe UI", 10), bootstyle=color)
        status_label.pack()

    # Helper methods for data loading
    def load_dashboard_data(self):
        """Load dashboard data asynchronously"""
        # This will be called after UI creation
        self.after(100, self.update_quick_stats)

    def update_quick_stats(self):
        """Update the quick stats in sidebar"""
        try:
            user_count = self.get_user_count()
            company_count = self.get_company_count()
            stats_text = f"Users: {user_count} | Companies: {company_count}"
            self.quick_stats.configure(text=stats_text)
        except:
            self.quick_stats.configure(text="Stats unavailable")

    def get_user_count(self):
        """Get total number of users"""
        try:
            conn = sqlite3.connect(self.db.db_path)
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
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM companies")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0

    def check_database_health(self):
        """Check database health status"""
        try:
            # Simple connectivity test
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            conn.close()
            return "good"
        except:
            return "error"

    def check_disk_space(self):
        """Check available disk space"""
        try:
            import shutil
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

    def check_updates(self):
        """Check for available updates"""
        # Placeholder - implement actual update checking
        return "good"

    def load_recent_activity(self, text_widget):
        """Load recent activity into text widget"""
        text_widget.configure(state=tk.NORMAL)
        text_widget.delete(1.0, tk.END)
        
        # Sample activity - replace with actual activity logging
        activities = [
            "✓ System started successfully",
            "👤 User 'admin' logged in",
            "🏢 Company database accessed",
            "📊 Dashboard loaded",
        ]
        
        for activity in activities:
            text_widget.insert(tk.END, f"{activity}\n")
        
        text_widget.configure(state=tk.DISABLED)

    # Placeholder methods for other sections
    def create_users_content(self):
        """Create user management content - simplified for non-technical users"""
        self.create_page_header("User Management", 
                               "Manage user accounts and permissions")
        
        # Simple user management interface would go here
        placeholder = ttk.Label(self.scrollable_content, 
                               text="User management interface will be implemented here",
                               font=("Segoe UI", 12))
        placeholder.pack(pady=50)

    def create_companies_content(self):
        """Create company management content"""
        self.create_page_header("Company Management", 
                               "Create and manage company databases")
        
        # Simple company management interface would go here
        placeholder = ttk.Label(self.scrollable_content, 
                               text="Company management interface will be implemented here",
                               font=("Segoe UI", 12))
        placeholder.pack(pady=50)

    def create_settings_content(self):
        """Create settings content"""
        self.create_page_header("System Settings", 
                               "Configure application preferences")
        
        # Simple settings interface would go here
        placeholder = ttk.Label(self.scrollable_content, 
                               text="Settings interface will be implemented here",
                               font=("Segoe UI", 12))
        placeholder.pack(pady=50)

    def create_data_content(self):
        """Create data management content"""
        self.create_page_header("Data Management", 
                               "Backup, restore, and maintain your data")
        
        # Simple data management interface would go here
        placeholder = ttk.Label(self.scrollable_content, 
                               text="Data management interface will be implemented here",
                               font=("Segoe UI", 12))
        placeholder.pack(pady=50)

    def create_help_content(self):
        """Create help and support content"""
        self.create_page_header("Help & Support", 
                               "Documentation and troubleshooting")
        
        # Simple help interface would go here
        placeholder = ttk.Label(self.scrollable_content, 
                               text="Help and support interface will be implemented here",
                               font=("Segoe UI", 12))
        placeholder.pack(pady=50)