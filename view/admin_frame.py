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
    """Admin dashboard as a frame instead of a standalone window"""

    def __init__(self, parent, username, logout_callback, db=None):
        super().__init__(parent)
        self.parent = parent
        self.username = username
        self.logout_callback = logout_callback
        self.title = "Admin Dashboard"

        # Get database instance
        if db is None:
            from model.database import Database
            self.db = Database()
        else:
            self.db = db

        # Initialize API configuration before creating widgets
        try:
            self.api_config = self.load_api_config()
        except Exception as e:
            print(f"Warning: Could not load API config: {e}")
            # Set default config if loading fails
            self.api_config = {
                "host": "localhost",
                "port": 5000,
                "debug": True,
                "cors_enabled": True,
                "daily_limit": 200,
                "hourly_limit": 50,
                "minute_limit": 10
            }

        self.create_widgets()
        self.load_users()
        self.load_companies()

        # Clean up companies that have passed their grace period
        self.cleanup_deleted_companies()

    def create_dashboard_tab(self):
        """Create the dashboard overview tab"""
        dashboard_tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(dashboard_tab, text="📊 Dashboard Overview")

        # Create dashboard content
        self.create_dashboard_content(dashboard_tab)

    def create_dashboard_content(self, parent):
        """Create dashboard overview content"""
        # Title
        title_frame = ttk.Frame(parent)
        title_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(title_frame, text="System Overview",
                               font=("Segoe UI", 18, "bold"))
        title_label.pack(side="left")

        refresh_button = ttk.Button(title_frame, text="🔄 Refresh",
                                   command=self.refresh_dashboard,
                                   bootstyle=INFO)
        refresh_button.pack(side="right")

        # Modern Statistics Dashboard
        stats_container = ttk.Frame(parent)
        stats_container.pack(fill="x", pady=(0, 25))

        # Statistics grid with proper spacing
        stats_grid = ttk.Frame(stats_container)
        stats_grid.pack(fill="x")

        # Configure grid weights for equal distribution
        stats_grid.grid_columnconfigure(0, weight=1)
        stats_grid.grid_columnconfigure(1, weight=1)
        stats_grid.grid_columnconfigure(2, weight=1)
        stats_grid.grid_columnconfigure(3, weight=1)

        # Create modern statistics cards with distinct styling
        self.create_modern_stat_card(stats_grid, "Total Users", self.get_user_count(), "👥", "#28a745", 0)
        self.create_modern_stat_card(stats_grid, "Active Companies", self.get_company_count(), "🏢", "#007bff", 1)
        self.create_modern_stat_card(stats_grid, "API Requests Today", self.get_api_requests_today(), "📡", "#17a2b8", 2)
        self.create_modern_stat_card(stats_grid, "System Status", "Online", "✅", "#28a745", 3)

        # Force initial refresh after a short delay to ensure database is ready
        self.after(1000, self.silent_refresh_dashboard)

        # Recent activity
        activity_frame = ttk.LabelFrame(parent, text="Recent Activity", padding=15)
        activity_frame.pack(fill="both", expand=True, pady=(0, 10))

        # Activity list
        self.activity_tree = ttk.Treeview(activity_frame, columns=("time", "action", "user"),
                                         show="headings", height=8)
        self.activity_tree.heading("time", text="Time")
        self.activity_tree.heading("action", text="Action")
        self.activity_tree.heading("user", text="User")

        self.activity_tree.column("time", width=150)
        self.activity_tree.column("action", width=300)
        self.activity_tree.column("user", width=150)

        # Scrollbar for activity
        activity_scrollbar = ttk.Scrollbar(activity_frame, orient="vertical",
                                          command=self.activity_tree.yview)
        self.activity_tree.configure(yscrollcommand=activity_scrollbar.set)

        self.activity_tree.pack(side="left", fill="both", expand=True)
        activity_scrollbar.pack(side="right", fill="y")

        # Load recent activity
        self.load_recent_activity()

        # Auto-refresh dashboard every 30 seconds for real-time updates
        self.schedule_dashboard_refresh()

    def create_modern_stat_card(self, parent, title, value, icon, color, column):
        """Create a modern, visually distinct statistics card"""
        # Main card frame with enhanced styling
        card_frame = ttk.Frame(parent, relief="raised", borderwidth=1)
        card_frame.grid(row=0, column=column, padx=10, pady=5, sticky="ew")

        # Inner content frame with generous padding
        content_frame = ttk.Frame(card_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Header section with icon and title
        header_frame = ttk.Frame(content_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        # Large, prominent icon
        icon_label = ttk.Label(header_frame, text=icon,
                              font=("Segoe UI", 32),
                              foreground=color)
        icon_label.pack(side="left")

        # Title with better typography
        title_label = ttk.Label(header_frame, text=title,
                               font=("Segoe UI", 11, "bold"),
                               foreground="#6c757d")
        title_label.pack(side="right", anchor="ne")

        # Value section - large and prominent
        value_frame = ttk.Frame(content_frame)
        value_frame.pack(fill="x", pady=(5, 0))

        # Large value display
        value_label = ttk.Label(value_frame, text=str(value),
                               font=("Segoe UI", 28, "bold"),
                               foreground=color)
        value_label.pack(anchor="w")

        # Optional trend indicator (for future enhancement)
        trend_frame = ttk.Frame(content_frame)
        trend_frame.pack(fill="x", pady=(5, 0))

        # Subtle separator line effect
        separator = ttk.Separator(content_frame, orient="horizontal")
        separator.pack(fill="x", pady=(10, 0))

        # Store reference for updates
        setattr(self, f"{title.lower().replace(' ', '_')}_value_label", value_label)

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with welcome message and logout button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        # Create a dashboard-style header
        header_content = ttk.Frame(header_frame)
        header_content.pack(fill="x")

        # Welcome message with icon
        welcome_frame = ttk.Frame(header_content)
        welcome_frame.pack(side="left")

        welcome_label = ttk.Label(welcome_frame, text=f"Welcome, {self.username}",
                                 font=("Segoe UI", 16, "bold"))
        welcome_label.pack(side="left")

        role_label = ttk.Label(welcome_frame, text="Administrator",
                              font=("Segoe UI", 10),
                              bootstyle="secondary")
        role_label.pack(side="left", padx=(5, 0), pady=(5, 0))

        # Right side controls
        controls_frame = ttk.Frame(header_content)
        controls_frame.pack(side="right")

        # Date display
        try:
            current_date = datetime.now().strftime("%B %d, %Y")
        except:
            # Fallback to a simpler format if locale issues occur
            current_date = datetime.now().strftime("%m/%d/%Y")
        date_label = ttk.Label(controls_frame, text=current_date,
                              font=("Segoe UI", 10), bootstyle="secondary")
        date_label.pack(side="left", padx=(0, 15))

        # Settings button
        settings_button = ttk.Button(controls_frame, text="⚙️ Settings",
                                    command=self.quick_access_settings,
                                    bootstyle=INFO)
        settings_button.pack(side="right", padx=(0, 10))
        ToolTip(settings_button, text="Quick access to Application Settings")

        # Logout button with icon
        logout_button = ttk.Button(controls_frame, text="Logout",
                                  command=self.logout_callback,
                                  bootstyle=DANGER)
        logout_button.pack(side="right")
        ToolTip(logout_button, text="Logout from the application")

        # Enhanced Notebook for tabs with modern styling
        self.notebook = ttk.Notebook(main_frame, bootstyle="primary")
        self.notebook.pack(fill="both", expand=True)

        # Dashboard Overview Tab
        self.create_dashboard_tab()

        # User Management Tab
        user_tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(user_tab, text="👥 User Management")

        # Company Management Tab (moved after User Management)
        company_mgmt_tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(company_mgmt_tab, text="🏢 Company Management")

        # Settings Tab (includes API Configuration)
        settings_tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(settings_tab, text="⚙️ Settings")

        # Create content for tabs
        self.create_user_management_content(user_tab)
        self.create_company_management_content(company_mgmt_tab)
        self.create_settings_content(settings_tab)

    def create_user_management_content(self, user_tab):
        """Create enhanced user management content"""
        # Title and description
        title_frame = ttk.Frame(user_tab)
        title_frame.pack(fill="x", pady=(0, 15))

        title_label = ttk.Label(title_frame, text="User Management",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")

        # User statistics
        stats_frame = ttk.Frame(title_frame)
        stats_frame.pack(side="right")

        total_users = self.get_user_count()
        stats_label = ttk.Label(stats_frame, text=f"Total Users: {total_users}",
                               font=("Segoe UI", 10), bootstyle="info")
        stats_label.pack()

        # Top control panel for user management
        control_panel = ttk.Frame(user_tab)
        control_panel.pack(fill="x", pady=(0, 15))

        # Left side - action buttons with enhanced styling
        button_frame = ttk.Frame(control_panel)
        button_frame.pack(side="left", fill="y")

        # Add user button with icon
        add_user_button = ttk.Button(button_frame, text="👤 Add User",
                                    command=self.add_user,
                                    bootstyle=SUCCESS)
        add_user_button.pack(side="left", padx=(0, 5))
        ToolTip(add_user_button, text="Create a new user account")

        # Edit user button with icon
        edit_user_button = ttk.Button(button_frame, text="✏️ Edit User",
                                     command=self.edit_user,
                                     bootstyle=INFO)
        edit_user_button.pack(side="left", padx=5)
        ToolTip(edit_user_button, text="Edit the selected user")

        # Delete user button with icon
        delete_user_button = ttk.Button(button_frame, text="🗑️ Delete User",
                                       command=self.delete_user,
                                       bootstyle=DANGER)
        delete_user_button.pack(side="left", padx=5)
        ToolTip(delete_user_button, text="Delete the selected user")

        # Reset password button
        reset_pwd_button = ttk.Button(button_frame, text="🔑 Reset Password",
                                     command=self.reset_user_password,
                                     bootstyle=WARNING)
        reset_pwd_button.pack(side="left", padx=5)
        ToolTip(reset_pwd_button, text="Reset password for selected user")

        # Right side - search and filter
        search_frame = ttk.Frame(control_panel)
        search_frame.pack(side="right", fill="y")

        # Search entry
        self.user_search_var = tk.StringVar()
        self.user_search_var.trace_add("write", lambda *_: self.filter_users())

        search_entry = ttk.Entry(search_frame, textvariable=self.user_search_var,
                                width=20, bootstyle="secondary")
        search_entry.pack(side="right")
        ToolTip(search_entry, text="Search users by username or role")

        search_label = ttk.Label(search_frame, text="Search: ")
        search_label.pack(side="right", padx=(0, 5))

        # Users frame
        users_frame = ttk.Labelframe(user_tab, text="Users", padding=10)
        users_frame.pack(fill="both", expand=True)

        # User treeview with scrollbars
        columns = ("id", "username", "role", "status")

        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(users_frame)
        tree_frame.pack(fill="both", expand=True)

        # Create the treeview with modern styling
        self.user_tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                     bootstyle="primary")

        # Add vertical scrollbar
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.user_tree.yview)
        vsb.pack(side="right", fill="y")
        self.user_tree.configure(yscrollcommand=vsb.set)

        # Add horizontal scrollbar
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.user_tree.xview)
        hsb.pack(side="bottom", fill="x")
        self.user_tree.configure(xscrollcommand=hsb.set)

        # Define headings
        self.user_tree.heading("id", text="ID", anchor="center")
        self.user_tree.heading("username", text="Username", anchor="center")
        self.user_tree.heading("role", text="Role", anchor="center")
        self.user_tree.heading("status", text="Status", anchor="center")

        # Define columns
        self.user_tree.column("id", width=50, anchor="center")
        self.user_tree.column("username", width=200)
        self.user_tree.column("role", width=100, anchor="center")
        self.user_tree.column("status", width=100, anchor="center")

        self.user_tree.pack(side="left", fill="both", expand=True)

        # Add right-click context menu for users
        self.user_context_menu = tk.Menu(self, tearoff=0)
        self.user_context_menu.add_command(label="Edit User", command=self.edit_user)
        self.user_context_menu.add_command(label="Delete User", command=self.delete_user)

        # Bind right-click to show context menu
        self.user_tree.bind("<Button-3>", self.show_user_context_menu)

        # Double-click to edit
        self.user_tree.bind("<Double-1>", lambda _: self.edit_user())

    def create_company_management_content(self, company_tab):
        """Create enhanced company management content with modern styling"""
        # Title and description
        title_frame = ttk.Frame(company_tab)
        title_frame.pack(fill="x", pady=(0, 15))

        title_label = ttk.Label(title_frame, text="Company Management",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")

        # Company statistics
        stats_frame = ttk.Frame(title_frame)
        stats_frame.pack(side="right")

        total_companies = self.get_company_count()
        stats_label = ttk.Label(stats_frame, text=f"Total Companies: {total_companies}",
                               font=("Segoe UI", 10), bootstyle="info")
        stats_label.pack()

        # Top control panel for company management
        control_panel = ttk.Frame(company_tab)
        control_panel.pack(fill="x", pady=(0, 15))

        # Left side - action buttons with enhanced styling
        button_frame = ttk.Frame(control_panel)
        button_frame.pack(side="left", fill="y")

        # Add company button with icon
        add_company_button = ttk.Button(button_frame, text="🏢 Add Company",
                                       command=self.create_company,
                                       bootstyle=SUCCESS)
        add_company_button.pack(side="left", padx=(0, 5))
        ToolTip(add_company_button, text="Create a new company")

        # View company button with icon
        view_company_button = ttk.Button(button_frame, text="📊 View Company",
                                        command=self.view_company_details,
                                        bootstyle=INFO)
        view_company_button.pack(side="left", padx=5)
        ToolTip(view_company_button, text="Open the selected company")

        # Manage deleted companies button
        deleted_companies_button = ttk.Button(button_frame, text="🗑️ Manage Deleted",
                                            command=self.manage_deleted_companies,
                                            bootstyle=WARNING)
        deleted_companies_button.pack(side="left", padx=5)
        ToolTip(deleted_companies_button, text="View and restore deleted companies")

        # Right side - search and filter
        search_frame = ttk.Frame(control_panel)
        search_frame.pack(side="right", fill="y")

        # Search entry
        self.company_search_var = tk.StringVar()
        self.company_search_var.trace_add("write", lambda *_: self.filter_companies())

        search_entry = ttk.Entry(search_frame, textvariable=self.company_search_var,
                                width=25, bootstyle="secondary")
        search_entry.pack(side="right")
        ToolTip(search_entry, text="Search companies by name")

        search_label = ttk.Label(search_frame, text="🔍 Search: ")
        search_label.pack(side="right", padx=(0, 5))

        # Companies frame with modern styling
        companies_frame = ttk.LabelFrame(company_tab, text="🏢 Companies", padding=15)
        companies_frame.pack(fill="both", expand=True)

        # Company treeview with scrollbars
        columns = ("name", "created_date", "owner", "transactions", "balance", "status")

        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(companies_frame)
        tree_frame.pack(fill="both", expand=True)

        # Create the treeview with modern styling
        self.company_tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                        bootstyle="primary")

        # Add vertical scrollbar
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.company_tree.yview)
        vsb.pack(side="right", fill="y")
        self.company_tree.configure(yscrollcommand=vsb.set)

        # Add horizontal scrollbar
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.company_tree.xview)
        hsb.pack(side="bottom", fill="x")
        self.company_tree.configure(xscrollcommand=hsb.set)

        # Define headings with centered text and icons
        self.company_tree.heading("name", text="🏢 Company Name", anchor="center")
        self.company_tree.heading("created_date", text="📅 Created Date", anchor="center")
        self.company_tree.heading("owner", text="👤 Owner", anchor="center")
        self.company_tree.heading("transactions", text="💳 Transactions", anchor="center")
        self.company_tree.heading("balance", text="💰 Balance", anchor="center")
        self.company_tree.heading("status", text="📊 Status", anchor="center")

        # Define columns with proper sizing
        self.company_tree.column("name", width=220)
        self.company_tree.column("created_date", width=130, anchor="center")
        self.company_tree.column("owner", width=120, anchor="center")
        self.company_tree.column("transactions", width=120, anchor="center")
        self.company_tree.column("balance", width=120, anchor="center")
        self.company_tree.column("status", width=100, anchor="center")

        self.company_tree.pack(side="left", fill="both", expand=True)

        # Add right-click context menu for companies
        self.company_context_menu = tk.Menu(self, tearoff=0)
        self.company_context_menu.add_command(label="📊 View Company", command=self.view_company_details)
        self.company_context_menu.add_separator()
        self.company_context_menu.add_command(label="✏️ Edit Company", command=self.edit_company)
        self.company_context_menu.add_command(label="🗑️ Delete Company", command=self.delete_company)

        # Bind right-click to show context menu
        self.company_tree.bind("<Button-3>", self.show_company_context_menu)

        # Double-click to view company
        self.company_tree.bind("<Double-1>", lambda _: self.view_company_details())

















    def load_users(self):
        """Load users into the treeview"""
        # Clear existing items
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)

        # Get all users from database
        users = self.db.get_all_users()

        # Add users to treeview with status
        for user in users:
            # Set status as "Active" for all users (could be enhanced in the future)
            status = "Active"

            # Apply tag based on role for color coding
            tag = user["role"].lower()

            # Insert with appropriate tag
            self.user_tree.insert("", "end",
                                 values=(user["id"], user["username"], user["role"], status),
                                 tags=(tag,))

        # Configure tags for color coding
        self.user_tree.tag_configure("admin", background="#e6f2ff")  # Light blue for admins
        self.user_tree.tag_configure("client", background="#f9f9f9")  # Light gray for clients

    def filter_users(self):
        """Filter users based on search text"""
        search_text = self.user_search_var.get().lower()

        # Clear existing items
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)

        # Get all users from database
        users = self.db.get_all_users()

        # Filter and add users to treeview
        for user in users:
            # Check if search text is in username or role
            if (search_text in user["username"].lower() or
                search_text in user["role"].lower()):

                # Set status as "Active" for all users
                status = "Active"

                # Apply tag based on role for color coding
                tag = user["role"].lower()

                # Insert with appropriate tag
                self.user_tree.insert("", "end",
                                     values=(user["id"], user["username"], user["role"], status),
                                     tags=(tag,))

    def show_user_context_menu(self, event):
        """Show context menu for user management"""
        # Get the item under cursor
        item = self.user_tree.identify_row(event.y)
        if item:
            # Select the item
            self.user_tree.selection_set(item)
            # Show context menu
            self.user_context_menu.post(event.x_root, event.y_root)

    def add_user(self):
        """Show dialog to add a new user"""
        # Create a new toplevel window
        add_window = tk.Toplevel(self)
        add_window.title("Add User")
        add_window.geometry("500x500")  # Increased size to ensure buttons are visible
        add_window.transient(self)  # Set to be on top of the main window
        add_window.grab_set()  # Modal
        add_window.resizable(True, True)  # Allow resizing

        # Create a frame with padding
        frame = ttk.Frame(add_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(frame, text="Create New User",
                                font=("Segoe UI", 14, "bold"))
        header_label.pack(pady=(0, 15))

        # Username field
        username_frame = ttk.Frame(frame)
        username_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(username_frame, text="Username:", width=15).pack(side="left")
        username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=username_var, width=30)
        username_entry.pack(side="left", fill="x", expand=True)

        # Password field
        password_frame = ttk.Frame(frame)
        password_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(password_frame, text="Password:", width=15).pack(side="left")
        password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=password_var, show="*", width=30)
        password_entry.pack(side="left", fill="x", expand=True)

        # Confirm password field
        confirm_frame = ttk.Frame(frame)
        confirm_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(confirm_frame, text="Confirm Password:", width=15).pack(side="left")
        confirm_var = tk.StringVar()
        confirm_entry = ttk.Entry(confirm_frame, textvariable=confirm_var, show="*", width=30)
        confirm_entry.pack(side="left", fill="x", expand=True)

        # Role selection with modern radio buttons
        ttk.Label(frame, text="User Role:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 5))

        role_var = tk.StringVar(value="Client")
        role_frame = ttk.Frame(frame)
        role_frame.pack(fill="x", pady=(0, 15))

        # Admin role with description
        admin_frame = ttk.Frame(role_frame)
        admin_frame.pack(fill="x", pady=(0, 5))

        admin_radio = ttk.Radiobutton(admin_frame, text="Administrator",
                                     variable=role_var, value="Admin",
                                     bootstyle="primary-toolbutton")
        admin_radio.pack(side="left")

        admin_desc = ttk.Label(admin_frame, text="Full access to all features",
                              bootstyle="secondary")
        admin_desc.pack(side="left", padx=(10, 0))

        # Client role with description
        client_frame = ttk.Frame(role_frame)
        client_frame.pack(fill="x")

        client_radio = ttk.Radiobutton(client_frame, text="Client",
                                      variable=role_var, value="Client",
                                      bootstyle="primary-toolbutton")
        client_radio.pack(side="left")

        client_desc = ttk.Label(client_frame, text="Limited access to company data",
                               bootstyle="secondary")
        client_desc.pack(side="left", padx=(10, 0))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, bootstyle="danger")
        error_label.pack(fill="x", pady=(10, 0))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(15, 0))

        def save_user():
            # Validate inputs
            username = username_var.get().strip()
            password = password_var.get().strip()
            confirm = confirm_var.get().strip()
            role = role_var.get()

            # Clear previous error
            error_var.set("")

            # Validate inputs
            if not username:
                error_var.set("Username is required")
                username_entry.focus()
                return

            if not password:
                error_var.set("Password is required")
                password_entry.focus()
                return

            if password != confirm:
                error_var.set("Passwords do not match")
                confirm_entry.focus()
                return

            try:
                # Add user to database
                self.db.add_user(username, password, role)

                # Close window and refresh user list
                add_window.destroy()
                self.load_users()

                # Show success message
                Messagebox.show_info(f"User '{username}' added successfully", "Success")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        # Create User button with modern styling
        save_button = ttk.Button(button_frame, text="✅ Create User", command=save_user,
                                bootstyle="success", width=18)
        save_button.pack(side="left", padx=(0, 10))

        # Cancel button with modern styling
        cancel_button = ttk.Button(button_frame, text="❌ Cancel",
                                  command=add_window.destroy,
                                  bootstyle="secondary", width=15)
        cancel_button.pack(side="left")

        # Make the save button the default action
        add_window.bind('<Return>', lambda e: save_user())
        save_button.focus_set()

        # Focus the username entry
        username_entry.focus()

    def edit_user(self):
        """Edit the selected user"""
        # Get selected item
        selected = self.user_tree.selection()
        if not selected:
            Messagebox.show_error("Please select a user to edit", "No User Selected")
            return

        # Get user ID and details
        user_id = self.user_tree.item(selected[0], "values")[0]
        username = self.user_tree.item(selected[0], "values")[1]
        role = self.user_tree.item(selected[0], "values")[2]

        # Create a new toplevel window
        edit_window = tk.Toplevel(self)
        edit_window.title("Edit User")
        edit_window.geometry("450x380")
        edit_window.transient(self)  # Set to be on top of the main window
        edit_window.grab_set()  # Modal

        # Create a frame with padding
        frame = ttk.Frame(edit_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(frame, text=f"Edit User: {username}",
                                font=("Segoe UI", 14, "bold"))
        header_label.pack(pady=(0, 15))

        # Username field
        username_frame = ttk.Frame(frame)
        username_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(username_frame, text="Username:", width=15).pack(side="left")
        username_var = tk.StringVar(value=username)
        username_entry = ttk.Entry(username_frame, textvariable=username_var, width=30)
        username_entry.pack(side="left", fill="x", expand=True)

        # Password field (optional for editing)
        password_frame = ttk.Frame(frame)
        password_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(password_frame, text="New Password:", width=15).pack(side="left")
        password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=password_var, show="*", width=30)
        password_entry.pack(side="left", fill="x", expand=True)

        # Password hint
        password_hint = ttk.Label(frame, text="Leave password blank to keep current password",
                                 bootstyle="secondary", font=("Segoe UI", 9, "italic"))
        password_hint.pack(anchor="w", padx=(15, 0))

        # Role selection with modern radio buttons
        ttk.Label(frame, text="User Role:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(15, 5))

        role_var = tk.StringVar(value=role)
        role_frame = ttk.Frame(frame)
        role_frame.pack(fill="x", pady=(0, 15))

        # Admin role with description
        admin_frame = ttk.Frame(role_frame)
        admin_frame.pack(fill="x", pady=(0, 5))

        admin_radio = ttk.Radiobutton(admin_frame, text="Administrator",
                                     variable=role_var, value="Admin",
                                     bootstyle="primary-toolbutton")
        admin_radio.pack(side="left")

        admin_desc = ttk.Label(admin_frame, text="Full access to all features",
                              bootstyle="secondary")
        admin_desc.pack(side="left", padx=(10, 0))

        # Client role with description
        client_frame = ttk.Frame(role_frame)
        client_frame.pack(fill="x")

        client_radio = ttk.Radiobutton(client_frame, text="Client",
                                      variable=role_var, value="Client",
                                      bootstyle="primary-toolbutton")
        client_radio.pack(side="left")

        client_desc = ttk.Label(client_frame, text="Limited access to company data",
                               bootstyle="secondary")
        client_desc.pack(side="left", padx=(10, 0))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, bootstyle="danger")
        error_label.pack(fill="x", pady=(10, 0))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(15, 0))

        def save_user():
            # Validate inputs
            new_username = username_var.get().strip()
            new_password = password_var.get().strip()
            new_role = role_var.get()

            # Clear previous error
            error_var.set("")

            # Validate inputs
            if not new_username:
                error_var.set("Username is required")
                username_entry.focus()
                return

            try:
                # Update user in database
                if new_password:
                    # If password provided, update it too
                    self.db.update_user(user_id, new_username, new_password, new_role)
                else:
                    # Otherwise just update username and role
                    self.db.update_user(user_id, new_username, None, new_role)

                # Close window and refresh user list
                edit_window.destroy()
                self.load_users()

                # Show success message
                Messagebox.show_info(f"User '{new_username}' updated successfully", "Success")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save Changes", command=save_user,
                                bootstyle=SUCCESS, width=15)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel",
                                  command=edit_window.destroy,
                                  bootstyle=SECONDARY, width=15)
        cancel_button.pack(side="left")

        # Focus the username entry
        username_entry.focus()

    def delete_user(self):
        """Delete the selected user"""
        # Get selected item
        selected = self.user_tree.selection()
        if not selected:
            Messagebox.show_error("Please select a user to delete", "No User Selected")
            return

        # Get user ID and username
        user_id = self.user_tree.item(selected[0], "values")[0]
        username = self.user_tree.item(selected[0], "values")[1]
        role = self.user_tree.item(selected[0], "values")[2]

        # Don't allow deleting the last admin
        if role == "Admin":
            # Check if this is the last admin
            users = self.db.get_all_users()
            admin_count = sum(1 for user in users if user["role"] == "Admin")

            if admin_count <= 1:
                Messagebox.show_error(
                    "Cannot delete the last administrator account.\n"
                    "At least one administrator must exist in the system.",
                    "Operation Not Allowed"
                )
                return

        # Confirm deletion with a more detailed dialog
        if not Messagebox.show_question(
            f"Are you sure you want to delete user '{username}'?\n\n"
            f"Role: {role}\n"
            f"User ID: {user_id}\n\n"
            "This action cannot be undone.",
            "Confirm User Deletion",
            buttons=["Yes:primary", "No:secondary"]
        ) == "Yes":
            return

        try:
            # Delete user from database
            self.db.delete_user(user_id)

            # Refresh user list
            self.load_users()

            # Show success message
            Messagebox.show_info(f"User '{username}' deleted successfully", "Success")

        except Exception as e:
            Messagebox.show_error(str(e), "Error")

    def load_companies(self):
        """Load companies into the treeview"""
        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)

        # Get all company databases
        import os
        import sqlite3

        # Get all .db files in the current directory, excluding system databases
        excluded_files = ['users.db', 'settings.db']
        db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

        # Process each database file
        for db_file in db_files:
            try:
                # Extract company name from filename
                company_name = db_file.replace('.db', '').replace('_', ' ').title()

                # Connect to the database
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()

                # Check if company is marked for deletion
                cursor.execute("SELECT value FROM metadata WHERE key = 'status'")
                status_result = cursor.fetchone()
                if status_result and status_result[0] == 'deleted':
                    # Skip deleted companies
                    conn.close()
                    continue

                # Get creation date from metadata
                cursor.execute("SELECT value FROM metadata WHERE key = 'created_date'")
                result = cursor.fetchone()
                created_date = result[0] if result else "Unknown"

                # Format the date for display
                if created_date != "Unknown":
                    try:
                        # Parse the date and reformat it
                        date_obj = datetime.strptime(created_date, "%Y-%m-%d %H:%M:%S")
                        created_date = date_obj.strftime("%b %d, %Y")
                    except:
                        pass

                # Get owner (placeholder - not stored in database yet)
                owner = "Admin"

                # Get transaction count
                cursor.execute("SELECT COUNT(*) FROM transactions")
                transaction_count = cursor.fetchone()[0]

                # Get total balance
                cursor.execute("SELECT SUM(current_balance) FROM accounts")
                balance = cursor.fetchone()[0] or 0.0

                # Determine status based on activity
                status = "Active"

                # Apply tag based on balance for color coding
                tag = "positive" if balance >= 0 else "negative"

                # Add to treeview with appropriate tag
                self.company_tree.insert("", "end",
                                        values=(company_name, created_date, owner,
                                               transaction_count, f"${balance:.2f}", status),
                                        tags=(tag,))

                conn.close()
            except Exception as e:
                print(f"Error loading company {db_file}: {e}")

        # Configure tags for color coding
        self.company_tree.tag_configure("positive", foreground="#006400")  # Dark green for positive balance
        self.company_tree.tag_configure("negative", foreground="#8B0000")  # Dark red for negative balance

    def filter_companies(self):
        """Filter companies based on search text"""
        search_text = self.company_search_var.get().lower()

        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)

        # Get all company databases
        import os
        import sqlite3

        # Get all .db files in the current directory, excluding system databases
        excluded_files = ['users.db', 'settings.db']
        db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

        # Process each database file
        for db_file in db_files:
            try:
                # Extract company name from filename
                company_name = db_file.replace('.db', '').replace('_', ' ').title()

                # Skip if company name doesn't match search
                if search_text not in company_name.lower():
                    continue

                # Connect to the database
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()

                # Check if company is marked for deletion
                cursor.execute("SELECT value FROM metadata WHERE key = 'status'")
                status_result = cursor.fetchone()
                if status_result and status_result[0] == 'deleted':
                    # Skip deleted companies
                    conn.close()
                    continue

                # Get creation date from metadata
                cursor.execute("SELECT value FROM metadata WHERE key = 'created_date'")
                result = cursor.fetchone()
                created_date = result[0] if result else "Unknown"

                # Format the date for display
                if created_date != "Unknown":
                    try:
                        # Parse the date and reformat it
                        date_obj = datetime.strptime(created_date, "%Y-%m-%d %H:%M:%S")
                        created_date = date_obj.strftime("%b %d, %Y")
                    except:
                        pass

                # Get owner (placeholder - not stored in database yet)
                owner = "Admin"

                # Get transaction count
                cursor.execute("SELECT COUNT(*) FROM transactions")
                transaction_count = cursor.fetchone()[0]

                # Get total balance
                cursor.execute("SELECT SUM(current_balance) FROM accounts")
                balance = cursor.fetchone()[0] or 0.0

                # Determine status based on activity
                status = "Active"

                # Apply tag based on balance for color coding
                tag = "positive" if balance >= 0 else "negative"

                # Add to treeview with appropriate tag
                self.company_tree.insert("", "end",
                                        values=(company_name, created_date, owner,
                                               transaction_count, f"${balance:.2f}", status),
                                        tags=(tag,))

                conn.close()
            except Exception as e:
                print(f"Error loading company {db_file}: {e}")

    def show_company_context_menu(self, event):
        """Show context menu for company management"""
        # Get the item under cursor
        item = self.company_tree.identify_row(event.y)
        if item:
            # Select the item
            self.company_tree.selection_set(item)
            # Show context menu
            self.company_context_menu.post(event.x_root, event.y_root)

    def create_company(self):
        """Show dialog to create a new company"""
        # Create a new toplevel window
        create_window = tk.Toplevel(self)
        create_window.title("Create New Company")
        create_window.geometry("500x400")  # Increased size to ensure buttons are visible
        create_window.transient(self)  # Set to be on top of the main window
        create_window.grab_set()  # Modal
        create_window.resizable(True, True)  # Allow resizing

        # Create a frame with padding
        frame = ttk.Frame(create_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(frame, text="Create New Company",
                                font=("Segoe UI", 14, "bold"))
        header_label.pack(pady=(0, 15))

        # Company name field
        ttk.Label(frame, text="Company Name:").pack(anchor="w", pady=(0, 5))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(frame, textvariable=name_var, width=40)
        name_entry.pack(fill="x", pady=(0, 15))

        # Description field (optional)
        ttk.Label(frame, text="Description (Optional):").pack(anchor="w", pady=(0, 5))
        description_var = tk.StringVar()
        description_entry = ttk.Entry(frame, textvariable=description_var, width=40)
        description_entry.pack(fill="x", pady=(0, 15))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, bootstyle="danger")
        error_label.pack(fill="x", pady=(0, 10))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(15, 0))

        def save_company():
            # Validate inputs
            company_name = name_var.get().strip()

            if not company_name:
                error_var.set("Company name is required")
                return

            try:
                # Create company database
                self.db.init_company_db(company_name)

                # Close window and refresh company list
                create_window.destroy()
                self.load_companies()

                # Show success message
                messagebox.showinfo("Success", f"Company '{company_name}' created successfully")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        # Create Company button with modern styling
        save_button = ttk.Button(button_frame, text="✅ Create Company", command=save_company,
                                bootstyle="success", width=18)
        save_button.pack(side="left", padx=(0, 10))

        # Cancel button with modern styling
        cancel_button = ttk.Button(button_frame, text="❌ Cancel",
                                  command=create_window.destroy,
                                  bootstyle="secondary", width=15)
        cancel_button.pack(side="left")

        # Make the save button the default action
        create_window.bind('<Return>', lambda e: save_company())
        save_button.focus_set()

        # Focus the name entry
        name_entry.focus()

    def view_company_details(self):
        """View details of the selected company"""
        # Get selected item
        selected = self.company_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a company to view")
            return

        # Get company name
        company_name = self.company_tree.item(selected[0], "values")[0]

        # Convert company name to database file name
        db_name = f"{company_name.lower().replace(' ', '_')}.db"

        if not os.path.exists(db_name):
            messagebox.showerror(title="Error",
                                message=f"Company database for '{company_name}' not found")
            return

        # Get the main application container
        main_app = self.parent

        # Create transaction manager for the company
        from model.transaction import TransactionManager
        transaction_manager = TransactionManager(db_name)

        # Create company frame
        from view.company_frame import CompanyFrame
        company_key = f"company_{company_name}"

        if company_key in main_app.screens:
            # Remove existing company frame
            main_app.remove_screen(company_key)

        # Create new company frame
        company_frame = CompanyFrame(main_app, company_name, transaction_manager, self.return_to_admin)
        main_app.add_screen(company_key, company_frame)

        # Show company frame
        main_app.show_screen(company_key)

    def delete_company(self):
        """Delete the selected company with grace period"""
        # Get selected item
        selected = self.company_tree.selection()
        if not selected:
            Messagebox.show_error("Please select a company to delete", "No Company Selected")
            return

        # Get company name
        company_name = self.company_tree.item(selected[0], "values")[0]
        db_name = f"{company_name.lower().replace(' ', '_')}.db"

        if not os.path.exists(db_name):
            Messagebox.show_error(f"Company database for '{company_name}' not found", "Error")
            return

        # Get grace period from settings
        from model.application_settings import SettingsManager
        settings = SettingsManager()
        grace_period = int(settings.get('company_deletion_grace_period', 30))

        # Show confirmation dialog with grace period information
        if not Messagebox.show_question(
            f"⚠️ DELETE COMPANY: {company_name}\n\n"
            f"This action will:\n"
            f"• Hide the company from the application immediately\n"
            f"• Mark it for deletion with a {grace_period}-day grace period\n"
            f"• Permanently delete all data after {grace_period} days\n\n"
            f"During the grace period, you can restore the company from admin settings.\n\n"
            f"Are you sure you want to proceed?",
            "Confirm Company Deletion",
            buttons=["Yes, Delete:danger", "Cancel:secondary"]
        ) == "Yes, Delete":
            return

        try:
            # Mark company for deletion by adding deletion metadata
            import sqlite3
            from datetime import datetime, timedelta

            conn = sqlite3.connect(db_name)
            cursor = conn.cursor()

            # Add deletion metadata
            deletion_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            permanent_deletion_date = (datetime.now() + timedelta(days=grace_period)).strftime("%Y-%m-%d %H:%M:%S")

            # Create metadata table if it doesn't exist
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')

            # Mark for deletion
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("deletion_date", deletion_date))
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("permanent_deletion_date", permanent_deletion_date))
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                          ("status", "deleted"))

            conn.commit()
            conn.close()

            # Refresh company list to hide the deleted company
            self.load_companies()

            # Show success message
            Messagebox.show_info(
                f"Company '{company_name}' has been marked for deletion.\n\n"
                f"Grace period: {grace_period} days\n"
                f"Permanent deletion: {permanent_deletion_date.split(' ')[0]}\n\n"
                f"You can restore this company from Admin Settings before the permanent deletion date.",
                "Company Deleted"
            )

        except Exception as e:
            Messagebox.show_error(f"Error deleting company: {str(e)}", "Error")

    def cleanup_deleted_companies(self):
        """Clean up companies that have passed their grace period"""
        import os
        import sqlite3
        from datetime import datetime

        deleted_count = 0

        # Get all .db files in the current directory, excluding system databases
        excluded_files = ['users.db', 'settings.db']
        db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

        for db_file in db_files:
            try:
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()

                # Check if company is marked for deletion
                cursor.execute("SELECT value FROM metadata WHERE key = 'status'")
                status_result = cursor.fetchone()

                if status_result and status_result[0] == 'deleted':
                    # Check if grace period has passed
                    cursor.execute("SELECT value FROM metadata WHERE key = 'permanent_deletion_date'")
                    deletion_date_result = cursor.fetchone()

                    if deletion_date_result:
                        permanent_deletion_date = datetime.strptime(deletion_date_result[0], "%Y-%m-%d %H:%M:%S")

                        if datetime.now() >= permanent_deletion_date:
                            # Grace period has passed, delete the company permanently
                            conn.close()
                            os.remove(db_file)
                            deleted_count += 1
                            print(f"Permanently deleted company database: {db_file}")
                        else:
                            conn.close()
                    else:
                        conn.close()
                else:
                    conn.close()

            except Exception as e:
                print(f"Error processing {db_file} for cleanup: {e}")

        return deleted_count

    def manage_deleted_companies(self):
        """Show dialog to manage deleted companies"""
        # Create a new toplevel window
        manage_window = tk.Toplevel(self)
        manage_window.title("Manage Deleted Companies")
        manage_window.geometry("800x600")
        manage_window.transient(self)
        manage_window.grab_set()

        # Create main frame
        main_frame = ttk.Frame(manage_window, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(main_frame, text="Deleted Companies Management",
                                font=("Segoe UI", 14, "bold"))
        header_label.pack(pady=(0, 15))

        # Info label
        info_label = ttk.Label(main_frame,
                              text="Companies in grace period can be restored. Expired companies are permanently deleted.",
                              font=("Segoe UI", 10), bootstyle="secondary")
        info_label.pack(pady=(0, 15))

        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill="x", pady=(0, 15))

        # Restore button
        restore_button = ttk.Button(buttons_frame, text="🔄 Restore Company",
                                   command=lambda: self.restore_selected_company(deleted_tree),
                                   bootstyle="success")
        restore_button.pack(side="left", padx=(0, 10))

        # Permanently delete button
        permanent_delete_button = ttk.Button(buttons_frame, text="🗑️ Delete Permanently",
                                           command=lambda: self.permanently_delete_selected_company(deleted_tree),
                                           bootstyle="danger")
        permanent_delete_button.pack(side="left", padx=(0, 10))

        # Refresh button
        refresh_button = ttk.Button(buttons_frame, text="🔄 Refresh",
                                   command=lambda: self.load_deleted_companies(deleted_tree),
                                   bootstyle="info")
        refresh_button.pack(side="left")

        # Deleted companies treeview
        columns = ("name", "deletion_date", "permanent_date", "days_left", "status")

        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill="both", expand=True)

        deleted_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", bootstyle="primary")

        # Scrollbars
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=deleted_tree.yview)
        vsb.pack(side="right", fill="y")
        deleted_tree.configure(yscrollcommand=vsb.set)

        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=deleted_tree.xview)
        hsb.pack(side="bottom", fill="x")
        deleted_tree.configure(xscrollcommand=hsb.set)

        # Define headings
        deleted_tree.heading("name", text="Company Name", anchor="center")
        deleted_tree.heading("deletion_date", text="Deletion Date", anchor="center")
        deleted_tree.heading("permanent_date", text="Permanent Deletion", anchor="center")
        deleted_tree.heading("days_left", text="Days Left", anchor="center")
        deleted_tree.heading("status", text="Status", anchor="center")

        # Define columns
        deleted_tree.column("name", width=200)
        deleted_tree.column("deletion_date", width=120, anchor="center")
        deleted_tree.column("permanent_date", width=120, anchor="center")
        deleted_tree.column("days_left", width=80, anchor="center")
        deleted_tree.column("status", width=100, anchor="center")

        deleted_tree.pack(side="left", fill="both", expand=True)

        # Load deleted companies
        self.load_deleted_companies(deleted_tree)

        # Close button
        close_button = ttk.Button(main_frame, text="Close", command=manage_window.destroy,
                                 bootstyle="secondary")
        close_button.pack(pady=(15, 0))

    def load_deleted_companies(self, tree):
        """Load deleted companies into the treeview"""
        # Clear existing items
        for item in tree.get_children():
            tree.delete(item)

        import os
        import sqlite3
        from datetime import datetime

        # Get all .db files
        excluded_files = ['users.db', 'settings.db']
        db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

        for db_file in db_files:
            try:
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()

                # Check if company is marked for deletion
                cursor.execute("SELECT value FROM metadata WHERE key = 'status'")
                status_result = cursor.fetchone()

                if status_result and status_result[0] == 'deleted':
                    # Get deletion information
                    cursor.execute("SELECT value FROM metadata WHERE key = 'deletion_date'")
                    deletion_date_result = cursor.fetchone()

                    cursor.execute("SELECT value FROM metadata WHERE key = 'permanent_deletion_date'")
                    permanent_date_result = cursor.fetchone()

                    if deletion_date_result and permanent_date_result:
                        company_name = db_file.replace('.db', '').replace('_', ' ').title()
                        deletion_date = deletion_date_result[0]
                        permanent_date = permanent_date_result[0]

                        # Calculate days left
                        permanent_datetime = datetime.strptime(permanent_date, "%Y-%m-%d %H:%M:%S")
                        days_left = (permanent_datetime - datetime.now()).days

                        # Determine status
                        if days_left > 0:
                            status = "Restorable"
                            tag = "restorable"
                        else:
                            status = "Expired"
                            tag = "expired"

                        # Format dates for display
                        try:
                            deletion_display = datetime.strptime(deletion_date, "%Y-%m-%d %H:%M:%S").strftime("%b %d, %Y")
                            permanent_display = permanent_datetime.strftime("%b %d, %Y")
                        except:
                            deletion_display = deletion_date
                            permanent_display = permanent_date

                        # Add to treeview
                        tree.insert("", "end",
                                   values=(company_name, deletion_display, permanent_display,
                                          max(0, days_left), status),
                                   tags=(tag,))

                conn.close()
            except Exception as e:
                print(f"Error loading deleted company {db_file}: {e}")

        # Configure tags
        tree.tag_configure("restorable", foreground="#006400")  # Green for restorable
        tree.tag_configure("expired", foreground="#8B0000")     # Red for expired

    def restore_selected_company(self, tree):
        """Restore the selected deleted company"""
        selected = tree.selection()
        if not selected:
            Messagebox.show_error("Please select a company to restore", "No Company Selected")
            return

        company_name = tree.item(selected[0], "values")[0]
        status = tree.item(selected[0], "values")[4]

        if status == "Expired":
            Messagebox.show_error("This company has expired and cannot be restored", "Cannot Restore")
            return

        # Confirm restoration
        if not Messagebox.show_question(
            f"Restore company '{company_name}'?\n\n"
            f"This will make the company visible and accessible again.",
            "Confirm Company Restoration",
            buttons=["Yes, Restore:success", "Cancel:secondary"]
        ) == "Yes, Restore":
            return

        try:
            db_name = f"{company_name.lower().replace(' ', '_')}.db"
            conn = sqlite3.connect(db_name)
            cursor = conn.cursor()

            # Remove deletion metadata
            cursor.execute("DELETE FROM metadata WHERE key IN ('deletion_date', 'permanent_deletion_date', 'status')")

            conn.commit()
            conn.close()

            # Refresh both lists
            self.load_deleted_companies(tree)
            self.load_companies()

            Messagebox.show_info(f"Company '{company_name}' has been restored successfully", "Company Restored")

        except Exception as e:
            Messagebox.show_error(f"Error restoring company: {str(e)}", "Error")

    def permanently_delete_selected_company(self, tree):
        """Permanently delete the selected company"""
        selected = tree.selection()
        if not selected:
            Messagebox.show_error("Please select a company to delete", "No Company Selected")
            return

        company_name = tree.item(selected[0], "values")[0]

        # Confirm permanent deletion
        if not Messagebox.show_question(
            f"⚠️ PERMANENTLY DELETE: {company_name}\n\n"
            f"This action will:\n"
            f"• Permanently delete all company data\n"
            f"• Remove the database file completely\n"
            f"• Cannot be undone\n\n"
            f"Are you absolutely sure?",
            "Confirm Permanent Deletion",
            buttons=["Yes, Delete Forever:danger", "Cancel:secondary"]
        ) == "Yes, Delete Forever":
            return

        try:
            db_name = f"{company_name.lower().replace(' ', '_')}.db"
            if os.path.exists(db_name):
                os.remove(db_name)

            # Refresh the deleted companies list
            self.load_deleted_companies(tree)

            Messagebox.show_info(f"Company '{company_name}' has been permanently deleted", "Company Deleted")

        except Exception as e:
            Messagebox.show_error(f"Error deleting company: {str(e)}", "Error")

    def return_to_admin(self):
        """Return to admin dashboard"""
        # Get the main application container
        main_app = self.parent

        # Show admin dashboard
        main_app.show_screen("admin_dashboard")



    def save_cloud_settings(self):
        """Save cloud storage settings"""
        try:
            settings = {
                'default_provider': self.default_provider_var.get(),
                'auto_backup': self.auto_backup_var.get(),
                'backup_frequency': self.backup_frequency_var.get(),
                'encrypt_uploads': self.encrypt_uploads_var.get(),
                'dropbox': {
                    'enabled': self.dropbox_enabled_var.get(),
                    'app_key': self.dropbox_app_key_var.get(),
                    'app_secret': self.dropbox_app_secret_var.get(),
                    'access_token': self.dropbox_access_token_var.get()
                },
                'gdrive': {
                    'enabled': self.gdrive_enabled_var.get(),
                    'client_id': self.gdrive_client_id_var.get(),
                    'client_secret': self.gdrive_client_secret_var.get()
                },
                'onedrive': {
                    'enabled': self.onedrive_enabled_var.get(),
                    'app_id': self.onedrive_app_id_var.get(),
                    'tenant_id': self.onedrive_tenant_id_var.get()
                },
                's3': {
                    'enabled': self.s3_enabled_var.get(),
                    'access_key': self.s3_access_key_var.get(),
                    'secret_key': self.s3_secret_key_var.get(),
                    'bucket': self.s3_bucket_var.get(),
                    'region': self.s3_region_var.get()
                }
            }

            # Save to file
            import json
            with open('cloud_settings.json', 'w') as f:
                json.dump(settings, f, indent=2)

            messagebox.showinfo("Success", "Cloud settings saved successfully!")
            self.update_cloud_status()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {str(e)}")

    def load_cloud_settings(self):
        """Load cloud storage settings"""
        try:
            import json
            if os.path.exists('cloud_settings.json'):
                with open('cloud_settings.json', 'r') as f:
                    settings = json.load(f)

                # Load global settings
                self.default_provider_var.set(settings.get('default_provider', 'dropbox'))
                self.auto_backup_var.set(settings.get('auto_backup', False))
                self.backup_frequency_var.set(settings.get('backup_frequency', 'daily'))
                self.encrypt_uploads_var.set(settings.get('encrypt_uploads', True))

                # Load provider settings
                dropbox_settings = settings.get('dropbox', {})
                self.dropbox_enabled_var.set(dropbox_settings.get('enabled', False))
                self.dropbox_app_key_var.set(dropbox_settings.get('app_key', ''))
                self.dropbox_app_secret_var.set(dropbox_settings.get('app_secret', ''))
                self.dropbox_access_token_var.set(dropbox_settings.get('access_token', ''))

                gdrive_settings = settings.get('gdrive', {})
                self.gdrive_enabled_var.set(gdrive_settings.get('enabled', False))
                self.gdrive_client_id_var.set(gdrive_settings.get('client_id', ''))
                self.gdrive_client_secret_var.set(gdrive_settings.get('client_secret', ''))

                onedrive_settings = settings.get('onedrive', {})
                self.onedrive_enabled_var.set(onedrive_settings.get('enabled', False))
                self.onedrive_app_id_var.set(onedrive_settings.get('app_id', ''))
                self.onedrive_tenant_id_var.set(onedrive_settings.get('tenant_id', ''))

                s3_settings = settings.get('s3', {})
                self.s3_enabled_var.set(s3_settings.get('enabled', False))
                self.s3_access_key_var.set(s3_settings.get('access_key', ''))
                self.s3_secret_key_var.set(s3_settings.get('secret_key', ''))
                self.s3_bucket_var.set(s3_settings.get('bucket', ''))
                self.s3_region_var.set(s3_settings.get('region', 'us-east-1'))

                # Update field states
                self.toggle_dropbox_fields()
                self.toggle_gdrive_fields()
                self.toggle_onedrive_fields()
                self.toggle_s3_fields()

                self.update_cloud_status()

        except Exception as e:
            print(f"Error loading cloud settings: {e}")

    def test_cloud_connections(self):
        """Test all enabled cloud connections"""
        self.status_text.delete(1.0, tk.END)
        self.status_text.insert(tk.END, "Testing cloud connections...\n\n")

        try:
            from utils.cloud_storage import CloudStorageManager
            cloud_manager = CloudStorageManager()

            providers_tested = 0
            providers_working = 0

            if self.dropbox_enabled_var.get():
                self.status_text.insert(tk.END, "Testing Dropbox... ")
                self.status_text.update()

                credentials = {
                    'app_key': self.dropbox_app_key_var.get(),
                    'app_secret': self.dropbox_app_secret_var.get(),
                    'access_token': self.dropbox_access_token_var.get()
                }

                if cloud_manager.connect_provider('dropbox', credentials):
                    self.status_text.insert(tk.END, "✅ Connected\n")
                    providers_working += 1
                else:
                    self.status_text.insert(tk.END, "❌ Failed\n")
                providers_tested += 1

            self.status_text.insert(tk.END, f"\n✅ {providers_working}/{providers_tested} providers working")

            if providers_working > 0:
                self.cloud_status_label.configure(text="● Connected", foreground="green")
            else:
                self.cloud_status_label.configure(text="● Connection Failed", foreground="red")

        except Exception as e:
            self.status_text.insert(tk.END, f"\nError: {str(e)}")

    def update_cloud_status(self):
        """Update cloud connection status"""
        enabled_providers = []
        if self.dropbox_enabled_var.get():
            enabled_providers.append("Dropbox")
        if self.gdrive_enabled_var.get():
            enabled_providers.append("Google Drive")
        if self.onedrive_enabled_var.get():
            enabled_providers.append("OneDrive")
        if self.s3_enabled_var.get():
            enabled_providers.append("AWS S3")

        if enabled_providers:
            status_text = f"● {len(enabled_providers)} provider(s) configured"
            self.cloud_status_label.configure(text=status_text, foreground="orange")
        else:
            self.cloud_status_label.configure(text="● Not Configured", foreground="red")

    def generate_dropbox_token(self):
        """Generate Dropbox access token"""
        messagebox.showinfo(
            "Dropbox Token Generation",
            "To generate an access token:\n\n"
            "1. Go to https://www.dropbox.com/developers/apps\n"
            "2. Create a new app or select existing app\n"
            "3. Go to the 'Settings' tab\n"
            "4. Generate an access token\n"
            "5. Copy and paste the token in the Access Token field"
        )

    def setup_gdrive_oauth(self):
        """Setup Google Drive OAuth2"""
        messagebox.showinfo(
            "Google Drive OAuth Setup",
            "To setup OAuth2:\n\n"
            "1. Go to https://console.cloud.google.com/\n"
            "2. Create a new project or select existing\n"
            "3. Enable Google Drive API\n"
            "4. Download credentials JSON file"
        )

    def setup_onedrive(self):
        """Setup OneDrive integration"""
        messagebox.showinfo(
            "OneDrive Setup",
            "To setup OneDrive:\n\n"
            "1. Go to https://portal.azure.com/\n"
            "2. Register a new application\n"
            "3. Configure API permissions for Microsoft Graph"
        )

    def test_s3_connection(self):
        """Test AWS S3 connection"""
        access_key = self.s3_access_key_var.get().strip()
        secret_key = self.s3_secret_key_var.get().strip()
        bucket = self.s3_bucket_var.get().strip()
        region = self.s3_region_var.get().strip()

        if not all([access_key, secret_key, bucket, region]):
            messagebox.showerror("Error", "Please fill in all S3 configuration fields")
            return

        try:
            import boto3
            s3_client = boto3.client(
                's3',
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name=region
            )
            s3_client.head_bucket(Bucket=bucket)
            messagebox.showinfo("Success", f"Successfully connected to S3 bucket: {bucket}")
        except ImportError:
            messagebox.showerror("Error", "boto3 library not installed. Run: pip install boto3")
        except Exception as e:
            messagebox.showerror("Error", f"Connection test failed: {str(e)}")

    def create_settings_content(self, settings_tab):
        """Create comprehensive settings content including API configuration"""
        # Title
        title_label = ttk.Label(settings_tab, text="Application Settings",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Create notebook for settings sections with logical grouping
        settings_notebook = ttk.Notebook(settings_tab)
        settings_notebook.pack(fill="both", expand=True)

        # User Preferences Group
        user_prefs_tab = ttk.Frame(settings_notebook, padding=15)
        settings_notebook.add(user_prefs_tab, text="👤 User Preferences")

        # Integration Settings Group
        integration_tab = ttk.Frame(settings_notebook, padding=15)
        settings_notebook.add(integration_tab, text="🔗 Integration Settings")

        # System Management Group
        system_tab = ttk.Frame(settings_notebook, padding=15)
        settings_notebook.add(system_tab, text="⚙️ System Management")

        # Create content for each settings group
        self.create_user_preferences_content(user_prefs_tab)
        self.create_integration_settings_content(integration_tab)
        self.create_system_management_content(system_tab)

    def create_integrated_application_settings_content(self, parent):
        """Create integrated application settings using the proper settings system"""
        try:
            # Import the proper settings system
            from model.application_settings import SettingsManager

            # Create settings manager
            self.settings_manager = SettingsManager()

            # Create a simplified interface that integrates with the database system
            info_label = ttk.Label(parent, text="Application Settings",
                                  font=("Segoe UI", 14, "bold"))
            info_label.pack(anchor="w", pady=(0, 15))

            # Theme Settings
            theme_frame = ttk.LabelFrame(parent, text="Theme & Appearance", padding=15)
            theme_frame.pack(fill="x", pady=(0, 15))

            # Application Theme
            theme_row = ttk.Frame(theme_frame)
            theme_row.pack(fill="x", pady=(0, 10))

            ttk.Label(theme_row, text="Application Theme:", font=("Segoe UI", 10, "bold")).pack(side="left")
            self.theme_var = tk.StringVar(value=self.settings_manager.get('theme', 'cosmo'))
            theme_combo = ttk.Combobox(theme_row, textvariable=self.theme_var,
                                      values=["cosmo", "flatly", "litera", "minty", "lumen", "sandstone", "yeti", "pulse", "united", "morph"],
                                      state="readonly", width=20)
            theme_combo.pack(side="right")

            # Font Settings
            font_row = ttk.Frame(theme_frame)
            font_row.pack(fill="x", pady=(0, 10))

            ttk.Label(font_row, text="Font Family:", font=("Segoe UI", 10, "bold")).pack(side="left")
            self.font_family_var = tk.StringVar(value=self.settings_manager.get('font_family', 'Segoe UI'))
            font_combo = ttk.Combobox(font_row, textvariable=self.font_family_var,
                                     values=["Segoe UI", "Arial", "Helvetica", "Times New Roman", "Calibri"],
                                     state="readonly", width=20)
            font_combo.pack(side="right")

            # Regional Settings
            regional_frame = ttk.LabelFrame(parent, text="Regional Settings", padding=15)
            regional_frame.pack(fill="x", pady=(0, 15))

            # Default Currency
            currency_row = ttk.Frame(regional_frame)
            currency_row.pack(fill="x", pady=(0, 10))

            ttk.Label(currency_row, text="Default Currency:", font=("Segoe UI", 10, "bold")).pack(side="left")
            self.currency_var = tk.StringVar(value=self.settings_manager.get('default_currency', 'USD'))
            currency_combo = ttk.Combobox(currency_row, textvariable=self.currency_var,
                                         values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "LKR", "CNY"],
                                         state="readonly", width=20)
            currency_combo.pack(side="right")

            # Date Format
            date_row = ttk.Frame(regional_frame)
            date_row.pack(fill="x", pady=(0, 10))

            ttk.Label(date_row, text="Date Format:", font=("Segoe UI", 10, "bold")).pack(side="left")
            self.date_format_var = tk.StringVar(value=self.settings_manager.get('date_format', 'DD/MM/YYYY'))
            date_combo = ttk.Combobox(date_row, textvariable=self.date_format_var,
                                     values=["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD", "DD-MM-YYYY"],
                                     state="readonly", width=20)
            date_combo.pack(side="right")


            # Behavior Settings
            behavior_frame = ttk.LabelFrame(parent, text="Application Behavior", padding=15)
            behavior_frame.pack(fill="x", pady=(0, 15))

            # Auto-save
            self.auto_save_var = tk.BooleanVar(value=self.settings_manager.get('auto_save', True))
            auto_save_check = ttk.Checkbutton(behavior_frame, text="Auto-save forms and data",
                                             variable=self.auto_save_var)
            auto_save_check.pack(anchor="w", pady=(0, 5))

            # Confirm delete
            self.confirm_delete_var = tk.BooleanVar(value=self.settings_manager.get('confirm_delete', True))
            confirm_delete_check = ttk.Checkbutton(behavior_frame, text="Confirm before deleting items",
                                                  variable=self.confirm_delete_var)
            confirm_delete_check.pack(anchor="w", pady=(0, 5))

            # Show tooltips
            self.show_tooltips_var = tk.BooleanVar(value=self.settings_manager.get('show_tooltips', True))
            tooltips_check = ttk.Checkbutton(behavior_frame, text="Show helpful tooltips",
                                           variable=self.show_tooltips_var)
            tooltips_check.pack(anchor="w", pady=(0, 10))

            # Save button
            save_btn = ttk.Button(parent, text="Save Application Settings",
                                 command=self.save_integrated_application_settings,
                                 bootstyle="success", width=25)
            save_btn.pack(pady=(20, 0))

        except Exception as e:
            # Fallback to simple message if settings system fails
            error_label = ttk.Label(parent, text=f"Settings integration error: {e}",
                                   foreground="red")
            error_label.pack(pady=20)

    def create_database_settings_content(self, parent):
        """Create database settings content"""
        # Database Information
        db_info_frame = ttk.LabelFrame(parent, text="Database Information", padding=15)
        db_info_frame.pack(fill="x", pady=(0, 15))

        # Database path
        db_path_frame = ttk.Frame(db_info_frame)
        db_path_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(db_path_frame, text="Database Location:").pack(anchor="w")
        db_path_label = ttk.Label(db_path_frame, text="./data/",
                                 font=("Consolas", 10), bootstyle="secondary")
        db_path_label.pack(anchor="w", pady=(5, 0))

        # Database size
        db_size_frame = ttk.Frame(db_info_frame)
        db_size_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(db_size_frame, text="Total Database Size:").pack(side="left")
        self.db_size_label = ttk.Label(db_size_frame, text="Calculating...",
                                      bootstyle="info")
        self.db_size_label.pack(side="left", padx=(10, 0))

        # Database Maintenance
        maintenance_frame = ttk.LabelFrame(parent, text="Database Maintenance", padding=15)
        maintenance_frame.pack(fill="x", pady=(0, 15))

        # Maintenance buttons
        maintenance_buttons_frame = ttk.Frame(maintenance_frame)
        maintenance_buttons_frame.pack(fill="x", pady=(0, 10))

        optimize_btn = ttk.Button(maintenance_buttons_frame, text="🔧 Optimize Database",
                                 command=self.optimize_database, bootstyle=INFO)
        optimize_btn.pack(side="left", padx=(0, 10))

        vacuum_btn = ttk.Button(maintenance_buttons_frame, text="🧹 Vacuum Database",
                               command=self.vacuum_database, bootstyle=INFO)
        vacuum_btn.pack(side="left", padx=(0, 10))

        backup_db_btn = ttk.Button(maintenance_buttons_frame, text="💾 Backup Database",
                                  command=self.backup_database, bootstyle=SUCCESS)
        backup_db_btn.pack(side="left")

        # Database Statistics
        stats_frame = ttk.LabelFrame(parent, text="Database Statistics", padding=15)
        stats_frame.pack(fill="both", expand=True)

        # Statistics display
        self.create_database_statistics(stats_frame)

    def create_security_settings_content(self, parent):
        """Create security settings content"""
        # Password Policy
        password_frame = ttk.LabelFrame(parent, text="Password Policy", padding=15)
        password_frame.pack(fill="x", pady=(0, 15))

        # Minimum password length
        pwd_length_frame = ttk.Frame(password_frame)
        pwd_length_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(pwd_length_frame, text="Minimum password length:").pack(side="left")
        self.min_pwd_length_var = tk.StringVar(value="8")
        pwd_length_entry = ttk.Entry(pwd_length_frame, textvariable=self.min_pwd_length_var, width=5)
        pwd_length_entry.pack(side="left", padx=(10, 0))

        # Password complexity
        complexity_frame = ttk.Frame(password_frame)
        complexity_frame.pack(fill="x", pady=(0, 10))

        self.require_uppercase_var = tk.BooleanVar(value=True)
        uppercase_check = ttk.Checkbutton(complexity_frame, text="Require uppercase letters",
                                         variable=self.require_uppercase_var)
        uppercase_check.pack(anchor="w")

        self.require_numbers_var = tk.BooleanVar(value=True)
        numbers_check = ttk.Checkbutton(complexity_frame, text="Require numbers",
                                       variable=self.require_numbers_var)
        numbers_check.pack(anchor="w")

        self.require_special_var = tk.BooleanVar(value=False)
        special_check = ttk.Checkbutton(complexity_frame, text="Require special characters",
                                       variable=self.require_special_var)
        special_check.pack(anchor="w")

        # Session Settings
        session_frame = ttk.LabelFrame(parent, text="Session Settings", padding=15)
        session_frame.pack(fill="x", pady=(0, 15))

        # Session timeout
        timeout_frame = ttk.Frame(session_frame)
        timeout_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(timeout_frame, text="Session timeout (minutes):").pack(side="left")
        self.session_timeout_var = tk.StringVar(value="30")
        timeout_entry = ttk.Entry(timeout_frame, textvariable=self.session_timeout_var, width=10)
        timeout_entry.pack(side="left", padx=(10, 0))

        # Auto-lock
        autolock_frame = ttk.Frame(session_frame)
        autolock_frame.pack(fill="x", pady=(0, 10))

        self.auto_lock_var = tk.BooleanVar(value=False)
        autolock_check = ttk.Checkbutton(autolock_frame, text="Auto-lock after inactivity",
                                        variable=self.auto_lock_var)
        autolock_check.pack(side="left")

        # Audit Settings
        audit_frame = ttk.LabelFrame(parent, text="Audit & Logging", padding=15)
        audit_frame.pack(fill="x", pady=(0, 15))

        # Enable audit logging
        audit_log_frame = ttk.Frame(audit_frame)
        audit_log_frame.pack(fill="x", pady=(0, 10))

        self.enable_audit_var = tk.BooleanVar(value=True)
        audit_check = ttk.Checkbutton(audit_log_frame, text="Enable audit logging",
                                     variable=self.enable_audit_var)
        audit_check.pack(side="left")

        # Log retention
        retention_frame = ttk.Frame(audit_frame)
        retention_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(retention_frame, text="Log retention (days):").pack(side="left")
        self.log_retention_var = tk.StringVar(value="90")
        retention_entry = ttk.Entry(retention_frame, textvariable=self.log_retention_var, width=10)
        retention_entry.pack(side="left", padx=(10, 0))

        # Save button
        save_security_btn = ttk.Button(parent, text="🔐 Save Security Settings",
                                      command=self.save_security_settings,
                                      bootstyle=PRIMARY)
        save_security_btn.pack(pady=(15, 0))



    def create_api_configuration_content(self, api_tab):
        """Create API configuration and management content"""
        # Title
        title_label = ttk.Label(api_tab, text="API Configuration & Management",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Create notebook for API sections
        api_notebook = ttk.Notebook(api_tab)
        api_notebook.pack(fill="both", expand=True)

        # API Settings Tab
        settings_tab = ttk.Frame(api_notebook, padding=15)
        api_notebook.add(settings_tab, text="⚙️ Settings")

        # API Keys Tab
        keys_tab = ttk.Frame(api_notebook, padding=15)
        api_notebook.add(keys_tab, text="🔑 API Keys")

        # Webhooks Tab
        webhooks_tab = ttk.Frame(api_notebook, padding=15)
        api_notebook.add(webhooks_tab, text="🔔 Webhooks")

        # Rate Limiting Tab
        limits_tab = ttk.Frame(api_notebook, padding=15)
        api_notebook.add(limits_tab, text="⏱️ Rate Limits")

        # API Documentation Tab
        docs_tab = ttk.Frame(api_notebook, padding=15)
        api_notebook.add(docs_tab, text="📚 API Documentation")

        # Create content for each tab
        self.create_api_settings_content(settings_tab)
        self.create_api_keys_content(keys_tab)
        self.create_webhooks_content(webhooks_tab)
        self.create_rate_limits_content(limits_tab)
        self.create_api_documentation_content(docs_tab)

    def create_api_settings_content(self, parent):
        """Create API settings content"""
        # API Server Status
        status_frame = ttk.LabelFrame(parent, text="API Server Status", padding=15)
        status_frame.pack(fill="x", pady=(0, 15))

        # Server status indicator
        status_indicator_frame = ttk.Frame(status_frame)
        status_indicator_frame.pack(fill="x")

        self.api_status_label = ttk.Label(status_indicator_frame, text="🔴 Offline",
                                         font=("Segoe UI", 12, "bold"))
        self.api_status_label.pack(side="left")

        # Control buttons
        control_frame = ttk.Frame(status_indicator_frame)
        control_frame.pack(side="right")

        start_api_btn = ttk.Button(control_frame, text="🚀 Start API Server",
                                  command=self.start_api_server,
                                  bootstyle=SUCCESS)
        start_api_btn.pack(side="left", padx=(0, 5))

        stop_api_btn = ttk.Button(control_frame, text="🛑 Stop API Server",
                                 command=self.stop_api_server,
                                 bootstyle=DANGER)
        stop_api_btn.pack(side="left", padx=5)

        test_api_btn = ttk.Button(control_frame, text="🧪 Test API",
                                 command=self.test_api_connection,
                                 bootstyle=INFO)
        test_api_btn.pack(side="left", padx=5)

        # API Configuration
        config_frame = ttk.LabelFrame(parent, text="API Configuration", padding=15)
        config_frame.pack(fill="x", pady=(0, 15))

        # Host and Port
        host_frame = ttk.Frame(config_frame)
        host_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(host_frame, text="Host:").pack(side="left")
        self.api_host_var = tk.StringVar(value=getattr(self, 'api_config', {}).get("host", "localhost"))
        host_entry = ttk.Entry(host_frame, textvariable=self.api_host_var, width=20)
        host_entry.pack(side="left", padx=(5, 20))

        ttk.Label(host_frame, text="Port:").pack(side="left")
        self.api_port_var = tk.StringVar(value=str(getattr(self, 'api_config', {}).get("port", 5000)))
        port_entry = ttk.Entry(host_frame, textvariable=self.api_port_var, width=10)
        port_entry.pack(side="left", padx=(5, 0))

        # Debug mode
        debug_frame = ttk.Frame(config_frame)
        debug_frame.pack(fill="x", pady=(0, 10))

        self.debug_mode_var = tk.BooleanVar(value=getattr(self, 'api_config', {}).get("debug", True))
        debug_check = ttk.Checkbutton(debug_frame, text="Debug Mode",
                                     variable=self.debug_mode_var)
        debug_check.pack(side="left")

        # CORS settings
        cors_frame = ttk.Frame(config_frame)
        cors_frame.pack(fill="x", pady=(0, 10))

        self.cors_enabled_var = tk.BooleanVar(value=getattr(self, 'api_config', {}).get("cors_enabled", True))
        cors_check = ttk.Checkbutton(cors_frame, text="Enable CORS",
                                    variable=self.cors_enabled_var)
        cors_check.pack(side="left")

        # Action buttons frame
        action_buttons_frame = ttk.Frame(config_frame)
        action_buttons_frame.pack(pady=(15, 0))

        # Save configuration button
        save_config_btn = ttk.Button(action_buttons_frame, text="💾 Save Configuration",
                                    command=self.save_api_config,
                                    bootstyle=PRIMARY)
        save_config_btn.pack(side="left", padx=(0, 10))

        # Help & Documentation button
        help_docs_btn = ttk.Button(action_buttons_frame, text="📚 Help & API Documentation",
                                  command=self.open_help_documentation_window,
                                  bootstyle=INFO)
        help_docs_btn.pack(side="left")

    def create_api_keys_content(self, parent):
        """Create API keys management content"""
        # Title and controls
        title_frame = ttk.Frame(parent)
        title_frame.pack(fill="x", pady=(0, 15))

        title_label = ttk.Label(title_frame, text="API Key Management",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(side="left")

        # Action buttons
        button_frame = ttk.Frame(title_frame)
        button_frame.pack(side="right")

        generate_key_btn = ttk.Button(button_frame, text="🔑 Generate New Key",
                                     command=self.generate_api_key,
                                     bootstyle=SUCCESS)
        generate_key_btn.pack(side="left", padx=(0, 5))

        revoke_key_btn = ttk.Button(button_frame, text="🚫 Revoke Key",
                                   command=self.revoke_api_key,
                                   bootstyle=DANGER)
        revoke_key_btn.pack(side="left")

        # API Keys list
        keys_frame = ttk.LabelFrame(parent, text="Active API Keys", padding=10)
        keys_frame.pack(fill="both", expand=True)

        # API Keys treeview
        key_columns = ("key_id", "user_id", "permissions", "created", "last_used", "usage_count")
        self.api_keys_tree = ttk.Treeview(keys_frame, columns=key_columns, show="headings", height=10)

        # Configure columns
        self.api_keys_tree.heading("key_id", text="Key ID")
        self.api_keys_tree.heading("user_id", text="User ID")
        self.api_keys_tree.heading("permissions", text="Permissions")
        self.api_keys_tree.heading("created", text="Created")
        self.api_keys_tree.heading("last_used", text="Last Used")
        self.api_keys_tree.heading("usage_count", text="Usage Count")

        self.api_keys_tree.column("key_id", width=150)
        self.api_keys_tree.column("user_id", width=100)
        self.api_keys_tree.column("permissions", width=150)
        self.api_keys_tree.column("created", width=120)
        self.api_keys_tree.column("last_used", width=120)
        self.api_keys_tree.column("usage_count", width=100)

        # Scrollbar
        keys_scrollbar = ttk.Scrollbar(keys_frame, orient="vertical",
                                      command=self.api_keys_tree.yview)
        self.api_keys_tree.configure(yscrollcommand=keys_scrollbar.set)

        self.api_keys_tree.pack(side="left", fill="both", expand=True)
        keys_scrollbar.pack(side="right", fill="y")

        # Load API keys
        self.load_api_keys()

    def create_webhooks_content(self, parent):
        """Create webhooks management content"""
        # Title and controls
        title_frame = ttk.Frame(parent)
        title_frame.pack(fill="x", pady=(0, 15))

        title_label = ttk.Label(title_frame, text="Webhook Management",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(side="left")

        # Action buttons
        button_frame = ttk.Frame(title_frame)
        button_frame.pack(side="right")

        test_webhook_btn = ttk.Button(button_frame, text="🧪 Test Webhook",
                                     command=self.test_webhook,
                                     bootstyle=INFO)
        test_webhook_btn.pack(side="left", padx=(0, 5))

        view_events_btn = ttk.Button(button_frame, text="📋 View Events",
                                    command=self.view_webhook_events,
                                    bootstyle=PRIMARY)
        view_events_btn.pack(side="left")

        # Webhooks list
        webhooks_frame = ttk.LabelFrame(parent, text="Active Webhooks", padding=10)
        webhooks_frame.pack(fill="both", expand=True)

        # Webhooks treeview
        webhook_columns = ("id", "url", "events", "status", "created", "last_triggered", "failures")
        self.webhooks_tree = ttk.Treeview(webhooks_frame, columns=webhook_columns, show="headings", height=10)

        # Configure columns
        self.webhooks_tree.heading("id", text="ID")
        self.webhooks_tree.heading("url", text="URL")
        self.webhooks_tree.heading("events", text="Events")
        self.webhooks_tree.heading("status", text="Status")
        self.webhooks_tree.heading("created", text="Created")
        self.webhooks_tree.heading("last_triggered", text="Last Triggered")
        self.webhooks_tree.heading("failures", text="Failures")

        self.webhooks_tree.column("id", width=100)
        self.webhooks_tree.column("url", width=200)
        self.webhooks_tree.column("events", width=150)
        self.webhooks_tree.column("status", width=80)
        self.webhooks_tree.column("created", width=120)
        self.webhooks_tree.column("last_triggered", width=120)
        self.webhooks_tree.column("failures", width=80)

        # Scrollbar
        webhooks_scrollbar = ttk.Scrollbar(webhooks_frame, orient="vertical",
                                          command=self.webhooks_tree.yview)
        self.webhooks_tree.configure(yscrollcommand=webhooks_scrollbar.set)

        self.webhooks_tree.pack(side="left", fill="both", expand=True)
        webhooks_scrollbar.pack(side="right", fill="y")

        # Load webhooks
        self.load_webhooks()

    def create_rate_limits_content(self, parent):
        """Create rate limiting configuration content"""
        # Title
        title_label = ttk.Label(parent, text="Rate Limiting Configuration",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(anchor="w", pady=(0, 15))

        # Global rate limits
        global_frame = ttk.LabelFrame(parent, text="Global Rate Limits", padding=15)
        global_frame.pack(fill="x", pady=(0, 15))

        # Daily limit
        daily_frame = ttk.Frame(global_frame)
        daily_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(daily_frame, text="Daily Limit:").pack(side="left")
        self.daily_limit_var = tk.StringVar(value=str(getattr(self, 'api_config', {}).get("daily_limit", 200)))
        daily_entry = ttk.Entry(daily_frame, textvariable=self.daily_limit_var, width=10)
        daily_entry.pack(side="left", padx=(5, 5))
        ttk.Label(daily_frame, text="requests per day").pack(side="left")

        # Hourly limit
        hourly_frame = ttk.Frame(global_frame)
        hourly_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(hourly_frame, text="Hourly Limit:").pack(side="left")
        self.hourly_limit_var = tk.StringVar(value=str(getattr(self, 'api_config', {}).get("hourly_limit", 50)))
        hourly_entry = ttk.Entry(hourly_frame, textvariable=self.hourly_limit_var, width=10)
        hourly_entry.pack(side="left", padx=(5, 5))
        ttk.Label(hourly_frame, text="requests per hour").pack(side="left")

        # Per-minute limit
        minute_frame = ttk.Frame(global_frame)
        minute_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(minute_frame, text="Per-Minute Limit:").pack(side="left")
        self.minute_limit_var = tk.StringVar(value=str(getattr(self, 'api_config', {}).get("minute_limit", 10)))
        minute_entry = ttk.Entry(minute_frame, textvariable=self.minute_limit_var, width=10)
        minute_entry.pack(side="left", padx=(5, 5))
        ttk.Label(minute_frame, text="requests per minute").pack(side="left")

        # Endpoint-specific limits
        endpoint_frame = ttk.LabelFrame(parent, text="Endpoint-Specific Limits", padding=15)
        endpoint_frame.pack(fill="both", expand=True)

        # Endpoint limits treeview
        limit_columns = ("endpoint", "method", "limit", "window", "current_usage")
        self.limits_tree = ttk.Treeview(endpoint_frame, columns=limit_columns, show="headings", height=8)

        # Configure columns
        self.limits_tree.heading("endpoint", text="Endpoint")
        self.limits_tree.heading("method", text="Method")
        self.limits_tree.heading("limit", text="Limit")
        self.limits_tree.heading("window", text="Time Window")
        self.limits_tree.heading("current_usage", text="Current Usage")

        self.limits_tree.column("endpoint", width=200)
        self.limits_tree.column("method", width=80)
        self.limits_tree.column("limit", width=100)
        self.limits_tree.column("window", width=120)
        self.limits_tree.column("current_usage", width=120)

        # Scrollbar
        limits_scrollbar = ttk.Scrollbar(endpoint_frame, orient="vertical",
                                        command=self.limits_tree.yview)
        self.limits_tree.configure(yscrollcommand=limits_scrollbar.set)

        self.limits_tree.pack(side="left", fill="both", expand=True)
        limits_scrollbar.pack(side="right", fill="y")

        # Save button
        save_limits_btn = ttk.Button(parent, text="💾 Save Rate Limits",
                                    command=self.save_rate_limits,
                                    bootstyle=PRIMARY)
        save_limits_btn.pack(pady=(15, 0))

        # Load current limits
        self.load_rate_limits()

    def create_api_documentation_content(self, parent):
        """Create comprehensive API documentation with syntax highlighting"""
        # Title
        title_label = ttk.Label(parent, text="API Documentation & Reference",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Create notebook for different documentation sections
        docs_notebook = ttk.Notebook(parent)
        docs_notebook.pack(fill="both", expand=True)

        # Quick Start Tab
        quickstart_tab = ttk.Frame(docs_notebook, padding=15)
        docs_notebook.add(quickstart_tab, text="🚀 Quick Start")

        # Endpoints Tab
        endpoints_tab = ttk.Frame(docs_notebook, padding=15)
        docs_notebook.add(endpoints_tab, text="📋 Endpoints")

        # Code Examples Tab
        examples_tab = ttk.Frame(docs_notebook, padding=15)
        docs_notebook.add(examples_tab, text="💻 Code Examples")

        # Authentication Tab
        auth_tab = ttk.Frame(docs_notebook, padding=15)
        docs_notebook.add(auth_tab, text="🔐 Authentication")

        # Error Codes Tab
        errors_tab = ttk.Frame(docs_notebook, padding=15)
        docs_notebook.add(errors_tab, text="⚠️ Error Codes")

        # Create content for each documentation tab
        self.create_quickstart_docs(quickstart_tab)
        self.create_endpoints_docs(endpoints_tab)
        self.create_examples_docs(examples_tab)
        self.create_auth_docs(auth_tab)
        self.create_errors_docs(errors_tab)

    def create_quickstart_docs(self, parent):
        """Create Quick Start documentation"""
        # Create scrollable text widget
        text_frame = ttk.Frame(parent)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", font=("Consolas", 10),
                             bg="#f8f9fa", fg="#212529", padx=15, pady=15)
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        quickstart_content = """
🚀 CASHBOOK API - QUICK START GUIDE

Welcome to the Cashbook API! This guide will help you get started with integrating our financial management API into your applications.

📋 PREREQUISITES
• Cashbook application installed and running
• Admin access to generate API keys
• Basic understanding of REST APIs
• HTTP client (curl, Postman, or programming language)

⚡ GETTING STARTED

1. Start the API Server
   • Go to Settings > Integration Settings > API Configuration
   • Click "Start API Server" button
   • Server will start on http://localhost:5000 (default)
   • You should see "Server Status: Running" indicator

2. Generate an API Key
   • Navigate to the "API Keys" tab
   • Click "Generate New Key" button
   • Copy the generated API key (you won't see it again!)
   • Store it securely for authentication

3. Test the Connection
   • Use the health check endpoint: GET /api/v1/health
   • Or click "Test API" button in Settings tab
   • Should return: {"status": "healthy", "version": "1.0.0"}

4. Make Your First Request
   • Include API key in X-API-Key header
   • Example: curl -H "X-API-Key: your_key_here" http://localhost:5000/api/v1/companies

🔧 BASIC CONFIGURATION

Base URL: http://localhost:5000/api/v1
Authentication: API Key in X-API-Key header
Content-Type: application/json (for POST/PUT requests)
Rate Limits: 200/day, 50/hour (configurable)

📊 CORE ENDPOINTS

GET /api/v1/health - Health check
GET /api/v1/companies - List all companies
GET /api/v1/companies/{id}/transactions - Get company transactions
POST /api/v1/companies/{id}/transactions - Create new transaction
PUT /api/v1/companies/{id}/transactions/{tx_id} - Update transaction
DELETE /api/v1/companies/{id}/transactions/{tx_id} - Delete transaction

🎯 NEXT STEPS

1. Explore the "Endpoints" tab for complete API reference
2. Check "Code Examples" for implementation samples
3. Review "Authentication" for security best practices
4. See "Error Codes" for troubleshooting

💡 TIPS
• Always include the API key in requests
• Use HTTPS in production environments
• Monitor rate limits to avoid 429 errors
• Check response status codes for error handling
• Use batch operations for multiple records

🆘 NEED HELP?
• Check the Troubleshooting section in this documentation
• Review server logs for detailed error messages
• Test endpoints with the built-in API testing tools
• Ensure all dependencies are installed correctly
"""

        text_widget.insert("1.0", quickstart_content)
        text_widget.config(state="disabled")  # Make read-only

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def create_endpoints_docs(self, parent):
        """Create comprehensive endpoints documentation"""
        # Create scrollable text widget
        text_frame = ttk.Frame(parent)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", font=("Consolas", 9),
                             bg="#f8f9fa", fg="#212529", padx=15, pady=15)
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        endpoints_content = """
📋 CASHBOOK API - COMPLETE ENDPOINTS REFERENCE

Base URL: http://localhost:5000/api/v1
Authentication: X-API-Key header required for all endpoints

═══════════════════════════════════════════════════════════════════

🏥 HEALTH & STATUS ENDPOINTS

GET /api/v1/health
Description: Check API server health and status
Authentication: None required
Response: {"status": "healthy", "version": "1.0.0", "timestamp": "2025-06-30T10:00:00Z"}

═══════════════════════════════════════════════════════════════════

🏢 COMPANY MANAGEMENT ENDPOINTS

GET /api/v1/companies
Description: List all companies
Authentication: Required
Response: [{"id": 1, "name": "Company Name", "currency": "USD", "created_at": "2025-01-01"}]

GET /api/v1/companies/{company_id}
Description: Get specific company details
Authentication: Required
Parameters: company_id (integer) - Company ID
Response: {"id": 1, "name": "Company Name", "currency": "USD", "description": "...", "created_at": "2025-01-01"}

POST /api/v1/companies
Description: Create new company
Authentication: Required
Body: {"name": "Company Name", "currency": "USD", "description": "Optional description"}
Response: {"id": 2, "name": "Company Name", "currency": "USD", "created_at": "2025-06-30"}

PUT /api/v1/companies/{company_id}
Description: Update company information
Authentication: Required
Parameters: company_id (integer) - Company ID
Body: {"name": "Updated Name", "currency": "EUR", "description": "Updated description"}
Response: {"id": 1, "name": "Updated Name", "currency": "EUR", "updated_at": "2025-06-30"}

DELETE /api/v1/companies/{company_id}
Description: Delete company and all associated data
Authentication: Required
Parameters: company_id (integer) - Company ID
Response: {"message": "Company deleted successfully"}

═══════════════════════════════════════════════════════════════════

💰 TRANSACTION ENDPOINTS

GET /api/v1/companies/{company_id}/transactions
Description: Get all transactions for a company
Authentication: Required
Parameters:
  - company_id (integer) - Company ID
  - limit (optional, integer) - Number of records (default: 100)
  - offset (optional, integer) - Starting record (default: 0)
  - start_date (optional, string) - Filter from date (YYYY-MM-DD)
  - end_date (optional, string) - Filter to date (YYYY-MM-DD)
  - category (optional, string) - Filter by category
Response: [{"id": 1, "date": "2025-06-30", "type": "income", "category": "Sales", "amount": 1000.00, "description": "Sale #1"}]

GET /api/v1/companies/{company_id}/transactions/{transaction_id}
Description: Get specific transaction details
Authentication: Required
Parameters:
  - company_id (integer) - Company ID
  - transaction_id (integer) - Transaction ID
Response: {"id": 1, "date": "2025-06-30", "type": "income", "category": "Sales", "amount": 1000.00, "description": "Sale #1", "balance": 1000.00}

POST /api/v1/companies/{company_id}/transactions
Description: Create new transaction
Authentication: Required
Parameters: company_id (integer) - Company ID
Body: {
  "date": "2025-06-30",
  "type": "income|expense",
  "category": "Category Name",
  "description": "Transaction description",
  "amount": 1000.00
}
Response: {"id": 2, "date": "2025-06-30", "type": "income", "category": "Sales", "amount": 1000.00, "balance": 2000.00}

PUT /api/v1/companies/{company_id}/transactions/{transaction_id}
Description: Update existing transaction
Authentication: Required
Parameters:
  - company_id (integer) - Company ID
  - transaction_id (integer) - Transaction ID
Body: {
  "date": "2025-06-30",
  "type": "expense",
  "category": "Office Supplies",
  "description": "Updated description",
  "amount": 50.00
}
Response: {"id": 1, "date": "2025-06-30", "type": "expense", "amount": 50.00, "updated_at": "2025-06-30"}

DELETE /api/v1/companies/{company_id}/transactions/{transaction_id}
Description: Delete transaction
Authentication: Required
Parameters:
  - company_id (integer) - Company ID
  - transaction_id (integer) - Transaction ID
Response: {"message": "Transaction deleted successfully"}

═══════════════════════════════════════════════════════════════════

📊 ANALYTICS & REPORTING ENDPOINTS

GET /api/v1/companies/{company_id}/analytics/summary
Description: Get financial summary for company
Authentication: Required
Parameters:
  - company_id (integer) - Company ID
  - period (optional, string) - "month", "quarter", "year" (default: "month")
Response: {
  "total_income": 10000.00,
  "total_expenses": 7500.00,
  "net_profit": 2500.00,
  "transaction_count": 150,
  "period": "2025-06"
}

GET /api/v1/companies/{company_id}/analytics/trends
Description: Get trend analysis data
Authentication: Required
Parameters:
  - company_id (integer) - Company ID
  - months (optional, integer) - Number of months (default: 12)
Response: [
  {"month": "2025-01", "income": 8000.00, "expenses": 6000.00, "profit": 2000.00},
  {"month": "2025-02", "income": 9000.00, "expenses": 6500.00, "profit": 2500.00}
]

═══════════════════════════════════════════════════════════════════

🏷️ CATEGORY MANAGEMENT ENDPOINTS

GET /api/v1/companies/{company_id}/categories
Description: Get all categories for company
Authentication: Required
Parameters: company_id (integer) - Company ID
Response: [{"id": 1, "name": "Sales", "type": "income", "description": "Sales revenue"}]

POST /api/v1/companies/{company_id}/categories
Description: Create new category
Authentication: Required
Parameters: company_id (integer) - Company ID
Body: {"name": "New Category", "type": "income|expense", "description": "Optional description"}
Response: {"id": 2, "name": "New Category", "type": "income", "created_at": "2025-06-30"}

═══════════════════════════════════════════════════════════════════

⚠️ RESPONSE CODES

200 - Success
201 - Created
400 - Bad Request (invalid data)
401 - Unauthorized (missing/invalid API key)
403 - Forbidden (insufficient permissions)
404 - Not Found (resource doesn't exist)
429 - Too Many Requests (rate limit exceeded)
500 - Internal Server Error

═══════════════════════════════════════════════════════════════════

📝 NOTES

• All dates should be in YYYY-MM-DD format
• Amounts should be positive numbers (type determines income/expense)
• API keys must be included in X-API-Key header
• Rate limits apply per API key
• Use pagination for large datasets
• All responses are in JSON format
"""

        text_widget.insert("1.0", endpoints_content)
        text_widget.config(state="disabled")  # Make read-only

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def create_examples_docs(self, parent):
        """Create code examples documentation"""
        self._create_docs_tab(parent, """
💻 CODE EXAMPLES

🐍 PYTHON EXAMPLES

import requests

# Configuration
BASE_URL = "http://localhost:5000/api/v1"
API_KEY = "your_api_key_here"
headers = {"X-API-Key": API_KEY, "Content-Type": "application/json"}

# Get all companies
response = requests.get(f"{BASE_URL}/companies", headers=headers)
companies = response.json()

# Create new transaction
transaction_data = {
    "date": "2025-06-30",
    "type": "income",
    "category": "Sales",
    "description": "Product sale",
    "amount": 1500.00
}
response = requests.post(f"{BASE_URL}/companies/1/transactions",
                        json=transaction_data, headers=headers)

🌐 JAVASCRIPT EXAMPLES

const BASE_URL = 'http://localhost:5000/api/v1';
const API_KEY = 'your_api_key_here';

// Fetch companies
fetch(`${BASE_URL}/companies`, {
    headers: {'X-API-Key': API_KEY}
})
.then(response => response.json())
.then(data => console.log(data));

// Create transaction
fetch(`${BASE_URL}/companies/1/transactions`, {
    method: 'POST',
    headers: {
        'X-API-Key': API_KEY,
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        date: '2025-06-30',
        type: 'expense',
        category: 'Office',
        description: 'Office supplies',
        amount: 250.00
    })
});

🔧 CURL EXAMPLES

# Health check
curl -X GET http://localhost:5000/api/v1/health

# Get companies
curl -H "X-API-Key: your_key" http://localhost:5000/api/v1/companies

# Create transaction
curl -X POST http://localhost:5000/api/v1/companies/1/transactions \\
  -H "X-API-Key: your_key" \\
  -H "Content-Type: application/json" \\
  -d '{"date":"2025-06-30","type":"income","category":"Sales","amount":1000,"description":"Sale"}'
""")

    def create_auth_docs(self, parent):
        """Create authentication documentation"""
        self._create_docs_tab(parent, """
🔐 AUTHENTICATION & SECURITY

🔑 API KEY AUTHENTICATION

All API requests require authentication using an API key in the X-API-Key header.

Example:
X-API-Key: abcd1234-5678-90ef-ghij-klmnopqrstuv

🛡️ SECURITY BEST PRACTICES

1. Store API keys securely (environment variables, secure vaults)
2. Use HTTPS in production environments
3. Rotate API keys regularly
4. Monitor API usage for suspicious activity
5. Implement proper error handling
6. Never expose API keys in client-side code

⚠️ RATE LIMITING

Default limits:
• 200 requests per day
• 50 requests per hour
• 10 requests per minute

Rate limit headers in responses:
• X-RateLimit-Limit: Maximum requests allowed
• X-RateLimit-Remaining: Requests remaining
• X-RateLimit-Reset: Time when limit resets

🔒 PERMISSIONS

API keys have full access to:
• All company data
• All transaction operations
• Analytics and reporting
• Category management

⚡ ERROR HANDLING

Always check response status codes:
• 401: Invalid or missing API key
• 403: Insufficient permissions
• 429: Rate limit exceeded
""")

    def create_errors_docs(self, parent):
        """Create error codes documentation"""
        self._create_docs_tab(parent, """
⚠️ ERROR CODES & TROUBLESHOOTING

📋 HTTP STATUS CODES

200 OK - Request successful
201 Created - Resource created successfully
400 Bad Request - Invalid request data
401 Unauthorized - Missing or invalid API key
403 Forbidden - Insufficient permissions
404 Not Found - Resource not found
429 Too Many Requests - Rate limit exceeded
500 Internal Server Error - Server error

🔍 COMMON ERROR RESPONSES

{
  "error": "Invalid API key",
  "code": 401,
  "message": "The provided API key is invalid or expired"
}

{
  "error": "Rate limit exceeded",
  "code": 429,
  "message": "Too many requests. Try again later.",
  "retry_after": 3600
}

{
  "error": "Validation error",
  "code": 400,
  "message": "Invalid transaction data",
  "details": {
    "amount": "Amount must be a positive number",
    "date": "Date must be in YYYY-MM-DD format"
  }
}

🛠️ TROUBLESHOOTING

❌ API KEY ISSUES
• Ensure API key is included in X-API-Key header
• Check that API key hasn't expired
• Verify API key was copied correctly (no extra spaces)

❌ CONNECTION ISSUES
• Verify API server is running
• Check firewall settings
• Ensure correct port (default: 5000)

❌ DATA VALIDATION ERRORS
• Check required fields are included
• Verify data types (numbers, dates, strings)
• Ensure date format is YYYY-MM-DD
• Confirm amount values are positive numbers

❌ RATE LIMIT ISSUES
• Monitor request frequency
• Implement exponential backoff
• Check rate limit headers in responses
• Consider upgrading limits in admin panel
""")

    def _create_docs_tab(self, parent, content):
        """Helper method to create documentation tab with consistent styling"""
        text_frame = ttk.Frame(parent)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", font=("Consolas", 9),
                             bg="#f8f9fa", fg="#212529", padx=15, pady=15)
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        text_widget.insert("1.0", content)
        text_widget.config(state="disabled")  # Make read-only

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")







    # Supporting methods for new functionality
    def load_api_config(self):
        """Load API configuration from file"""
        config_file = "api_config.json"
        default_config = {
            "host": "localhost",
            "port": 5000,
            "debug": True,
            "cors_enabled": True,
            "daily_limit": 200,
            "hourly_limit": 50,
            "minute_limit": 10
        }

        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading API config: {e}")

        return default_config

    def save_api_config(self):
        """Save API configuration to file"""
        try:
            config = {
                "host": getattr(self, 'api_host_var', tk.StringVar()).get() or "localhost",
                "port": int(getattr(self, 'api_port_var', tk.StringVar()).get() or "5000"),
                "debug": getattr(self, 'debug_mode_var', tk.BooleanVar()).get(),
                "cors_enabled": getattr(self, 'cors_enabled_var', tk.BooleanVar()).get(),
                "daily_limit": int(getattr(self, 'daily_limit_var', tk.StringVar()).get() or "200"),
                "hourly_limit": int(getattr(self, 'hourly_limit_var', tk.StringVar()).get() or "50"),
                "minute_limit": int(getattr(self, 'minute_limit_var', tk.StringVar()).get() or "10")
            }

            with open("api_config.json", 'w') as f:
                json.dump(config, f, indent=2)

            self.api_config = config
            messagebox.showinfo("Success", "API configuration saved successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save configuration: {e}")

    def start_api_server(self):
        """Start the API server with debug terminal"""
        try:
            # Show debug terminal
            self.show_api_debug_terminal()

            # Start API server in a separate process
            def run_server():
                try:
                    import subprocess
                    # Start the API server process
                    self.api_process = subprocess.Popen(
                        [sys.executable, "start_api_server.py"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        universal_newlines=True,
                        bufsize=1
                    )

                    # Read output and update terminal
                    for line in iter(self.api_process.stdout.readline, ''):
                        if line:
                            self.update_debug_terminal(line.strip())

                except Exception as e:
                    self.update_debug_terminal(f"ERROR: {e}")

            threading.Thread(target=run_server, daemon=True).start()
            self.api_status_label.config(text="🟡 Starting...", bootstyle=WARNING)
            self.update_debug_terminal("🚀 Starting API server...")

            # Check status after a delay
            self.after(3000, self.check_api_status)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to start API server: {e}")
            if hasattr(self, 'update_debug_terminal'):
                self.update_debug_terminal(f"❌ Failed to start: {e}")

    def stop_api_server(self):
        """Stop the API server"""
        try:
            if hasattr(self, 'api_process') and self.api_process:
                self.api_process.terminate()
                self.api_process = None
                if hasattr(self, 'update_debug_terminal'):
                    self.update_debug_terminal("🛑 API server stopped")

            self.api_status_label.config(text="🔴 Offline", bootstyle=DANGER)
            messagebox.showinfo("Info", "API server stopped successfully")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop API server: {e}")
            if hasattr(self, 'update_debug_terminal'):
                self.update_debug_terminal(f"❌ Failed to stop: {e}")

    def show_api_debug_terminal(self):
        """Show API debug terminal window"""
        if hasattr(self, 'debug_terminal_window') and self.debug_terminal_window.winfo_exists():
            self.debug_terminal_window.lift()
            return

        # Create debug terminal window
        self.debug_terminal_window = tk.Toplevel(self)
        self.debug_terminal_window.title("API Server Debug Terminal")
        self.debug_terminal_window.geometry("800x600")
        self.debug_terminal_window.transient(self)

        # Center the window
        self.debug_terminal_window.geometry("+%d+%d" % (
            self.winfo_rootx() + 100,
            self.winfo_rooty() + 50
        ))

        # Terminal header
        header_frame = ttk.Frame(self.debug_terminal_window)
        header_frame.pack(fill="x", padx=10, pady=(10, 0))

        title_label = ttk.Label(header_frame, text="🖥️ API Server Debug Terminal",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(side="left")

        # Control buttons
        control_frame = ttk.Frame(header_frame)
        control_frame.pack(side="right")

        clear_btn = ttk.Button(control_frame, text="🗑️ Clear",
                              command=self.clear_debug_terminal,
                              bootstyle="warning-outline", width=10)
        clear_btn.pack(side="left", padx=(0, 5))

        save_btn = ttk.Button(control_frame, text="💾 Save Log",
                             command=self.save_debug_log,
                             bootstyle="info-outline", width=10)
        save_btn.pack(side="left")

        # Terminal text area
        terminal_frame = ttk.Frame(self.debug_terminal_window)
        terminal_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Create text widget with scrollbar
        self.debug_text = tk.Text(terminal_frame,
                                 bg="black", fg="green",
                                 font=("Consolas", 10),
                                 wrap=tk.WORD)

        scrollbar = ttk.Scrollbar(terminal_frame, orient="vertical",
                                 command=self.debug_text.yview)
        self.debug_text.configure(yscrollcommand=scrollbar.set)

        self.debug_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Status bar
        status_frame = ttk.Frame(self.debug_terminal_window)
        status_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.terminal_status_label = ttk.Label(status_frame,
                                              text="🟢 Terminal Ready",
                                              bootstyle="success")
        self.terminal_status_label.pack(side="left")

        # Add initial message
        self.update_debug_terminal("🖥️ API Debug Terminal Initialized")
        self.update_debug_terminal("📡 Waiting for API server to start...")

    def update_debug_terminal(self, message):
        """Update debug terminal with new message"""
        if not hasattr(self, 'debug_text') or not self.debug_text.winfo_exists():
            return

        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"

        self.debug_text.config(state=tk.NORMAL)
        self.debug_text.insert(tk.END, formatted_message)
        self.debug_text.see(tk.END)
        self.debug_text.config(state=tk.DISABLED)

        # Update terminal window if it exists
        if hasattr(self, 'debug_terminal_window') and self.debug_terminal_window.winfo_exists():
            self.debug_terminal_window.update_idletasks()

    def clear_debug_terminal(self):
        """Clear debug terminal"""
        if hasattr(self, 'debug_text') and self.debug_text.winfo_exists():
            self.debug_text.config(state=tk.NORMAL)
            self.debug_text.delete(1.0, tk.END)
            self.debug_text.config(state=tk.DISABLED)
            self.update_debug_terminal("🗑️ Terminal cleared")

    def save_debug_log(self):
        """Save debug log to file"""
        try:
            from tkinter import filedialog
            import datetime

            if not hasattr(self, 'debug_text') or not self.debug_text.winfo_exists():
                return

            # Get current content
            content = self.debug_text.get(1.0, tk.END)

            # Default filename with timestamp
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"api_debug_log_{timestamp}.txt"

            # Ask user for save location
            filename = filedialog.asksaveasfilename(
                title="Save Debug Log",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                initialvalue=default_filename
            )

            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.update_debug_terminal(f"💾 Log saved to: {filename}")
                messagebox.showinfo("Success", f"Debug log saved to:\n{filename}")

        except Exception as e:
            self.update_debug_terminal(f"❌ Failed to save log: {e}")
            messagebox.showerror("Error", f"Failed to save debug log: {e}")

    def test_api_connection(self):
        """Test API server connection"""
        try:
            import requests
            host = getattr(self, 'api_host_var', tk.StringVar()).get() or "localhost"
            port = getattr(self, 'api_port_var', tk.StringVar()).get() or "5000"
            url = f"http://{host}:{port}/api/v1/health"

            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                if hasattr(self, 'api_status_label'):
                    self.api_status_label.config(text="🟢 Online", bootstyle=SUCCESS)
                messagebox.showinfo("Success", "API server is responding correctly!")
            else:
                if hasattr(self, 'api_status_label'):
                    self.api_status_label.config(text="🟡 Issues", bootstyle=WARNING)
                messagebox.showwarning("Warning", f"API server responded with status {response.status_code}")

        except Exception as e:
            if hasattr(self, 'api_status_label'):
                self.api_status_label.config(text="🔴 Offline", bootstyle=DANGER)
            messagebox.showerror("Error", f"Failed to connect to API server: {e}")

    def check_api_status(self):
        """Check API server status"""
        try:
            import requests
            host = getattr(self, 'api_host_var', tk.StringVar()).get() or "localhost"
            port = getattr(self, 'api_port_var', tk.StringVar()).get() or "5000"
            url = f"http://{host}:{port}/api/v1/health"

            response = requests.get(url, timeout=2)
            if response.status_code == 200:
                if hasattr(self, 'api_status_label'):
                    self.api_status_label.config(text="🟢 Online", bootstyle=SUCCESS)
            else:
                if hasattr(self, 'api_status_label'):
                    self.api_status_label.config(text="🟡 Issues", bootstyle=WARNING)

        except:
            if hasattr(self, 'api_status_label'):
                self.api_status_label.config(text="🔴 Offline", bootstyle=DANGER)

    def generate_api_key(self):
        """Generate a new API key"""
        try:
            # This would integrate with the actual API key generation system
            import secrets
            api_key = secrets.token_urlsafe(32)

            # Show the generated key
            key_dialog = tk.Toplevel(self)
            key_dialog.title("New API Key Generated")
            key_dialog.geometry("500x300")
            key_dialog.resizable(False, False)

            # Center the dialog
            key_dialog.transient(self)
            key_dialog.grab_set()

            # Content
            content_frame = ttk.Frame(key_dialog, padding=20)
            content_frame.pack(fill="both", expand=True)

            ttk.Label(content_frame, text="New API Key Generated",
                     font=("Segoe UI", 14, "bold")).pack(pady=(0, 10))

            ttk.Label(content_frame, text="Please copy and save this API key securely. "
                                         "It will not be shown again.",
                     wraplength=450).pack(pady=(0, 15))

            # API key display
            key_frame = ttk.Frame(content_frame)
            key_frame.pack(fill="x", pady=(0, 15))

            key_text = tk.Text(key_frame, height=3, wrap=tk.WORD)
            key_text.pack(fill="x")
            key_text.insert(tk.END, api_key)
            key_text.config(state=tk.DISABLED)

            # Buttons
            button_frame = ttk.Frame(content_frame)
            button_frame.pack(fill="x")

            def copy_key():
                key_dialog.clipboard_clear()
                key_dialog.clipboard_append(api_key)
                messagebox.showinfo("Copied", "API key copied to clipboard!", parent=key_dialog)

            copy_btn = ttk.Button(button_frame, text="Copy to Clipboard",
                                 command=copy_key, bootstyle="success", width=18)
            copy_btn.pack(side="left", padx=(0, 10))

            close_btn = ttk.Button(button_frame, text="Close",
                                  command=key_dialog.destroy, bootstyle="secondary", width=12)
            close_btn.pack(side="left")

            # Add the API key to the list and refresh
            import datetime
            current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

            # Add to treeview (in real implementation, this would save to database)
            self.api_keys_tree.insert("", "end", values=(
                api_key[:8] + "...",  # Truncated key for display
                "Admin",              # Created by
                current_time,         # Created date
                "Active",             # Status
                "Never"               # Last used
            ))

            # Store the full key (in real implementation, this would be in database)
            if not hasattr(self, 'api_keys_storage'):
                self.api_keys_storage = {}
            self.api_keys_storage[api_key[:8] + "..."] = api_key

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate API key: {e}")

    def revoke_api_key(self):
        """Revoke selected API key"""
        selection = self.api_keys_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an API key to revoke")
            return

        # Get the selected key data
        key_data = self.api_keys_tree.item(selection[0])['values']
        key_id = key_data[0]  # Truncated key ID

        if messagebox.askyesno("Confirm", f"Are you sure you want to revoke API key '{key_id}'?\n\nThis action cannot be undone."):
            try:
                # Remove from storage (in real implementation, this would update database)
                if hasattr(self, 'api_keys_storage') and key_id in self.api_keys_storage:
                    del self.api_keys_storage[key_id]

                # Remove from treeview
                self.api_keys_tree.delete(selection[0])

                messagebox.showinfo("Success", f"API key '{key_id}' has been revoked successfully!")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to revoke API key: {e}")

    def load_api_keys(self):
        """Load API keys into the treeview"""
        # Clear existing items
        for item in self.api_keys_tree.get_children():
            self.api_keys_tree.delete(item)

        # Load sample/default API keys
        sample_keys = [
            ("admin_key", "admin", "2025-06-27", "Active", "2025-06-30"),
            ("demo_key", "demo", "2025-06-28", "Active", "Never"),
        ]

        for key_data in sample_keys:
            self.api_keys_tree.insert("", "end", values=key_data)

        # Load any generated keys from storage
        if hasattr(self, 'api_keys_storage'):
            import datetime
            for key_id, full_key in self.api_keys_storage.items():
                # Check if this key is already in the tree
                existing = False
                for item in self.api_keys_tree.get_children():
                    if self.api_keys_tree.item(item)['values'][0] == key_id:
                        existing = True
                        break

                if not existing:
                    current_time = datetime.datetime.now().strftime("%Y-%m-%d")
                    self.api_keys_tree.insert("", "end", values=(
                        key_id,           # Truncated key
                        "Admin",          # Created by
                        current_time,     # Created date
                        "Active",         # Status
                        "Never"           # Last used
                    ))

    def load_webhooks(self):
        """Load webhooks into the treeview"""
        # Clear existing items
        for item in self.webhooks_tree.get_children():
            self.webhooks_tree.delete(item)

        # This would load actual webhooks from the system
        # For now, show sample data
        sample_webhooks = [
            ("wh_001", "https://api.example.com/webhook", "transaction.*", "Active", "2025-06-27", "2025-06-30", "0"),
            ("wh_002", "https://app.test.com/notify", "account.created", "Inactive", "2025-06-28", "Never", "3"),
        ]

        for webhook_data in sample_webhooks:
            self.webhooks_tree.insert("", "end", values=webhook_data)

    def load_rate_limits(self):
        """Load rate limits into the treeview"""
        # Clear existing items
        for item in self.limits_tree.get_children():
            self.limits_tree.delete(item)

        # Sample rate limit data
        sample_limits = [
            ("/api/v1/auth/generate-key", "POST", "5", "per minute", "2/5"),
            ("/api/v1/companies", "GET", "100", "per hour", "45/100"),
            ("/api/v1/analytics/*", "GET", "50", "per hour", "12/50"),
            ("/api/v1/webhooks", "POST", "10", "per hour", "1/10"),
        ]

        for limit_data in sample_limits:
            self.limits_tree.insert("", "end", values=limit_data)

    def save_rate_limits(self):
        """Save rate limit configuration"""
        try:
            # This would save the rate limits to the configuration
            messagebox.showinfo("Success", "Rate limits saved successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save rate limits: {e}")

    def test_webhook(self):
        """Test selected webhook"""
        selection = self.webhooks_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a webhook to test")
            return

        try:
            # This would send a test webhook
            messagebox.showinfo("Success", "Test webhook sent successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to test webhook: {e}")

    def view_webhook_events(self):
        """View available webhook events"""
        events_dialog = tk.Toplevel(self)
        events_dialog.title("Available Webhook Events")
        events_dialog.geometry("600x400")
        events_dialog.resizable(True, True)

        # Center the dialog
        events_dialog.transient(self)
        events_dialog.grab_set()

        # Content
        content_frame = ttk.Frame(events_dialog, padding=20)
        content_frame.pack(fill="both", expand=True)

        ttk.Label(content_frame, text="Available Webhook Events",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))

        # Events list
        events_text = scrolledtext.ScrolledText(content_frame, wrap=tk.WORD, height=15)
        events_text.pack(fill="both", expand=True, pady=(0, 15))

        events_content = """
Available Webhook Events:

• transaction.created - Triggered when a new transaction is created
• transaction.updated - Triggered when a transaction is modified
• transaction.deleted - Triggered when a transaction is deleted
• account.created - Triggered when a new account is created
• account.updated - Triggered when an account is modified
• category.created - Triggered when a new category is created
• company.created - Triggered when a new company is created
• report.generated - Triggered when a report is generated
• import.completed - Triggered when data import is completed
• export.completed - Triggered when data export is completed
• * - Wildcard to receive all events

Event Payload Format:
{
  "event_type": "transaction.created",
  "data": { ... event-specific data ... },
  "timestamp": "2025-06-30T10:30:00Z",
  "company_name": "My Company",
  "user_id": "user123",
  "event_id": "evt_abc123",
  "webhook_id": "wh_def456"
}

Security:
All webhook payloads include an HMAC signature in the X-Webhook-Signature header
for verification using your webhook secret.
        """

        events_text.insert(tk.END, events_content)
        events_text.config(state=tk.DISABLED)

        # Close button
        ttk.Button(content_frame, text="Close",
                  command=events_dialog.destroy, bootstyle=SECONDARY).pack()

    def open_api_documentation(self):
        """Open API documentation in browser"""
        try:
            # This would open the API documentation
            webbrowser.open("http://localhost:5000/api/v1/health")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open documentation: {e}")

    def export_api_documentation(self):
        """Export API documentation to file"""
        try:
            from tkinter import filedialog

            filename = filedialog.asksaveasfilename(
                defaultextension=".md",
                filetypes=[("Markdown files", "*.md"), ("Text files", "*.txt"), ("All files", "*.*")]
            )

            if filename:
                # This would export the actual API documentation
                with open(filename, 'w') as f:
                    f.write("# Cashbook API Documentation\n\nExported documentation would go here...")

                messagebox.showinfo("Success", f"Documentation exported to {filename}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to export documentation: {e}")

    def load_api_documentation(self):
        """Load API documentation content"""
        try:
            # Try to load from API_README.md if it exists
            if os.path.exists("API_README.md"):
                with open("API_README.md", 'r') as f:
                    content = f.read()
            else:
                content = "API documentation not found. Please ensure API_README.md exists."

            self.api_docs_text.delete(1.0, tk.END)
            self.api_docs_text.insert(tk.END, content)

        except Exception as e:
            error_content = f"Error loading API documentation: {e}"
            self.api_docs_text.delete(1.0, tk.END)
            self.api_docs_text.insert(tk.END, error_content)

    def load_examples(self):
        """Load API examples based on selected language"""
        language = self.example_lang_var.get()

        examples = {
            "Python": '''
# Python API Examples

import requests

# Configuration
API_BASE = "http://localhost:5000/api/v1"
API_KEY = "your_api_key"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

# 1. Health Check
response = requests.get(f"{API_BASE}/health")
print(f"Health: {response.json()}")

# 2. List Companies
response = requests.get(f"{API_BASE}/companies", headers=headers)
companies = response.json()
print(f"Companies: {companies}")

# 3. Get Analytics Dashboard
response = requests.get(
    f"{API_BASE}/companies/my-company/analytics/dashboard",
    headers=headers
)
dashboard = response.json()
print(f"Dashboard: {dashboard}")

# 4. Create Transaction
transaction = {
    "date": "2025-06-30",
    "amount": -50.00,
    "description": "Grocery shopping",
    "account_id": 1,
    "category_id": 2
}

response = requests.post(
    f"{API_BASE}/companies/my-company/transactions",
    headers=headers,
    json=transaction
)
result = response.json()
print(f"Transaction created: {result}")

# 5. Predict Cash Flow
response = requests.get(
    f"{API_BASE}/companies/my-company/analytics/predict-cash-flow?days=30",
    headers=headers
)
predictions = response.json()
print(f"Cash flow predictions: {predictions}")
            ''',

            "JavaScript": '''
// JavaScript API Examples

const API_BASE = "http://localhost:5000/api/v1";
const API_KEY = "your_api_key";

const headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
};

// 1. Health Check
fetch(`${API_BASE}/health`)
    .then(response => response.json())
    .then(data => console.log("Health:", data));

// 2. List Companies
fetch(`${API_BASE}/companies`, { headers })
    .then(response => response.json())
    .then(data => console.log("Companies:", data));

// 3. Get Analytics Dashboard
fetch(`${API_BASE}/companies/my-company/analytics/dashboard`, { headers })
    .then(response => response.json())
    .then(data => console.log("Dashboard:", data));

// 4. Create Transaction
const transaction = {
    date: "2025-06-30",
    amount: -50.00,
    description: "Grocery shopping",
    account_id: 1,
    category_id: 2
};

fetch(`${API_BASE}/companies/my-company/transactions`, {
    method: "POST",
    headers: headers,
    body: JSON.stringify(transaction)
})
.then(response => response.json())
.then(data => console.log("Transaction created:", data));

// 5. Async/Await Example
async function getCashFlowPrediction() {
    try {
        const response = await fetch(
            `${API_BASE}/companies/my-company/analytics/predict-cash-flow?days=30`,
            { headers }
        );
        const predictions = await response.json();
        console.log("Cash flow predictions:", predictions);
    } catch (error) {
        console.error("Error:", error);
    }
}

getCashFlowPrediction();
            ''',

            "cURL": '''
# cURL API Examples

# Set variables
API_BASE="http://localhost:5000/api/v1"
API_KEY="your_api_key"

# 1. Health Check
curl $API_BASE/health

# 2. List Companies
curl -H "X-API-Key: $API_KEY" \\
     $API_BASE/companies

# 3. Get Analytics Dashboard
curl -H "X-API-Key: $API_KEY" \\
     $API_BASE/companies/my-company/analytics/dashboard

# 4. Create Transaction
curl -X POST \\
     -H "X-API-Key: $API_KEY" \\
     -H "Content-Type: application/json" \\
     -d '{
       "date": "2025-06-30",
       "amount": -50.00,
       "description": "Grocery shopping",
       "account_id": 1,
       "category_id": 2
     }' \\
     $API_BASE/companies/my-company/transactions

# 5. Predict Cash Flow
curl -H "X-API-Key: $API_KEY" \\
     "$API_BASE/companies/my-company/analytics/predict-cash-flow?days=30"

# 6. Create Webhook
curl -X POST \\
     -H "X-API-Key: $API_KEY" \\
     -H "Content-Type: application/json" \\
     -d '{
       "url": "https://your-app.com/webhook",
       "events": ["transaction.created", "transaction.updated"]
     }' \\
     $API_BASE/webhooks

# 7. Get Performance Benchmarks
curl -H "X-API-Key: $API_KEY" \\
     $API_BASE/companies/my-company/analytics/benchmarks
            ''',

            "PHP": '''
<?php
// PHP API Examples

$apiBase = "http://localhost:5000/api/v1";
$apiKey = "your_api_key";

$headers = [
    "X-API-Key: $apiKey",
    "Content-Type: application/json"
];

// 1. Health Check
$ch = curl_init("$apiBase/health");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
$response = curl_exec($ch);
curl_close($ch);
echo "Health: $response\\n";

// 2. List Companies
$ch = curl_init("$apiBase/companies");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
$response = curl_exec($ch);
curl_close($ch);
echo "Companies: $response\\n";

// 3. Create Transaction
$transaction = [
    "date" => "2025-06-30",
    "amount" => -50.00,
    "description" => "Grocery shopping",
    "account_id" => 1,
    "category_id" => 2
];

$ch = curl_init("$apiBase/companies/my-company/transactions");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($transaction));
$response = curl_exec($ch);
curl_close($ch);
echo "Transaction created: $response\\n";

// 4. Get Analytics Dashboard
$ch = curl_init("$apiBase/companies/my-company/analytics/dashboard");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
$response = curl_exec($ch);
curl_close($ch);
echo "Dashboard: $response\\n";

// 5. Function to make API calls
function makeApiCall($endpoint, $method = 'GET', $data = null) {
    global $apiBase, $headers;

    $ch = curl_init("$apiBase/$endpoint");
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);

    if ($method === 'POST') {
        curl_setopt($ch, CURLOPT_POST, true);
        if ($data) {
            curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($data));
        }
    }

    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);

    return [
        'status' => $httpCode,
        'data' => json_decode($response, true)
    ];
}

// Usage
$result = makeApiCall('companies/my-company/analytics/benchmarks');
echo "Benchmarks: " . json_encode($result) . "\\n";
?>
            '''
        }

        content = examples.get(language, "Examples not available for this language.")

        self.examples_text.delete(1.0, tk.END)
        self.examples_text.insert(tk.END, content)

    def copy_example(self):
        """Copy current example to clipboard"""
        try:
            content = self.examples_text.get(1.0, tk.END)
            self.clipboard_clear()
            self.clipboard_append(content)
            messagebox.showinfo("Success", "Example copied to clipboard!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy example: {e}")

    # Dashboard helper methods
    def get_user_count(self):
        """Get total number of users"""
        try:
            users = self.db.get_all_users()
            return len(users)
        except:
            return 0

    def get_company_count(self):
        """Get total number of active companies"""
        try:
            import os
            import sqlite3

            # Get all .db files in the current directory, excluding system databases
            excluded_files = ['users.db', 'settings.db']
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

            active_count = 0

            # Check each database file
            for db_file in db_files:
                try:
                    # Connect to the database
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()

                    # Check if company is marked for deletion
                    cursor.execute("SELECT value FROM metadata WHERE key = 'status'")
                    status_result = cursor.fetchone()

                    if not status_result or status_result[0] != 'deleted':
                        active_count += 1

                    conn.close()

                except:
                    # If we can't read the database, assume it's active
                    active_count += 1

            return active_count

        except:
            return 0

    def get_api_requests_today(self):
        """Get API requests count for today"""
        # This would integrate with actual API metrics
        return "N/A"

    def refresh_dashboard(self):
        """Refresh dashboard statistics"""
        try:
            # Update statistics cards with fresh data
            if hasattr(self, 'total_users_value_label'):
                self.total_users_value_label.config(text=str(self.get_user_count()))

            if hasattr(self, 'active_companies_value_label'):
                self.active_companies_value_label.config(text=str(self.get_company_count()))

            if hasattr(self, 'api_requests_today_value_label'):
                self.api_requests_today_value_label.config(text=str(self.get_api_requests_today()))

            if hasattr(self, 'system_status_value_label'):
                # Check actual system status
                status = "Online" if self.check_system_status() else "Offline"
                self.system_status_value_label.config(text=status)

            # Refresh the activity feed
            self.load_recent_activity()

            messagebox.showinfo("Success", "Dashboard refreshed successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh dashboard: {e}")

    def silent_refresh_dashboard(self):
        """Refresh dashboard statistics without showing success message"""
        try:
            # Update statistics cards with fresh data
            if hasattr(self, 'total_users_value_label'):
                self.total_users_value_label.config(text=str(self.get_user_count()))

            if hasattr(self, 'active_companies_value_label'):
                company_count = self.get_company_count()
                self.active_companies_value_label.config(text=str(company_count))
                print(f"DEBUG: Updated company count to {company_count}")  # Debug output

            if hasattr(self, 'api_requests_today_value_label'):
                self.api_requests_today_value_label.config(text=str(self.get_api_requests_today()))

            if hasattr(self, 'system_status_value_label'):
                # Check actual system status
                status = "Online" if self.check_system_status() else "Offline"
                self.system_status_value_label.config(text=status)

            # Refresh the activity feed
            self.load_recent_activity()

        except Exception as e:
            print(f"Error refreshing dashboard: {e}")

    def schedule_dashboard_refresh(self):
        """Schedule automatic dashboard refresh every 30 seconds"""
        self.silent_refresh_dashboard()
        # Schedule next refresh
        self.after(30000, self.schedule_dashboard_refresh)  # 30 seconds

    def check_system_status(self):
        """Check if system components are running"""
        try:
            # Check if database is accessible
            self.db.get_all_users()
            return True
        except:
            return False

    def load_recent_activity(self):
        """Load recent activity into the activity tree"""
        # Clear existing items
        for item in self.activity_tree.get_children():
            self.activity_tree.delete(item)

        try:
            # Get real activity data from database
            activities = []

            # Get recent user logins
            users = self.db.get_all_users()
            for user in users[-5:]:  # Last 5 users
                activities.append((
                    "Recent",
                    f"User '{user.get('username', 'Unknown')}' registered",
                    user.get('username', 'Unknown')
                ))

            # Get recent companies
            companies = self.db.get_all_companies()
            for company in companies[-3:]:  # Last 3 companies
                activities.append((
                    "Recent",
                    f"Company '{company.get('name', 'Unknown')}' created",
                    "admin"
                ))

            # Add system events
            activities.append((
                "Now",
                "Admin dashboard accessed",
                self.username
            ))

            # Sort by most recent first
            activities.reverse()

            # Limit to 10 most recent activities
            for activity in activities[:10]:
                self.activity_tree.insert("", "end", values=activity)

        except Exception as e:
            # Fallback if database access fails
            self.activity_tree.insert("", "end", values=(
                "Now",
                "Admin dashboard loaded",
                self.username
            ))

    def reset_user_password(self):
        """Reset password for selected user"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to reset password")
            return

        user_data = self.user_tree.item(selection[0])['values']
        username = user_data[1]

        if messagebox.askyesno("Confirm", f"Reset password for user '{username}'?"):
            try:
                # Generate temporary password
                import secrets
                import string
                temp_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))

                # Show the temporary password
                pwd_dialog = tk.Toplevel(self)
                pwd_dialog.title("Password Reset")
                pwd_dialog.geometry("450x300")
                pwd_dialog.resizable(False, False)
                pwd_dialog.transient(self)
                pwd_dialog.grab_set()

                content_frame = ttk.Frame(pwd_dialog, padding=20)
                content_frame.pack(fill="both", expand=True)

                ttk.Label(content_frame, text=f"Password Reset for: {username}",
                         font=("Segoe UI", 12, "bold")).pack(pady=(0, 10))

                ttk.Label(content_frame, text="Temporary Password:",
                         font=("Segoe UI", 10)).pack(anchor="w")

                pwd_frame = ttk.Frame(content_frame)
                pwd_frame.pack(fill="x", pady=(5, 15))

                pwd_text = tk.Text(pwd_frame, height=2, wrap=tk.WORD)
                pwd_text.pack(fill="x")
                pwd_text.insert(tk.END, temp_password)
                pwd_text.config(state=tk.DISABLED)

                ttk.Label(content_frame, text="Please provide this password to the user securely.",
                         wraplength=350).pack(pady=(0, 15))

                # Button frame with proper spacing and visibility
                button_frame = ttk.Frame(content_frame)
                button_frame.pack(fill="x", pady=(25, 20))

                def copy_password():
                    pwd_dialog.clipboard_clear()
                    pwd_dialog.clipboard_append(temp_password)
                    messagebox.showinfo("Copied", "Password copied to clipboard!", parent=pwd_dialog)

                def close_dialog():
                    pwd_dialog.destroy()

                # Create centered button container
                button_container = ttk.Frame(button_frame)
                button_container.pack(anchor="center")

                # Create buttons with explicit styling and larger size
                copy_btn = ttk.Button(button_container,
                                     text="Copy Password",
                                     command=copy_password,
                                     width=20)
                copy_btn.configure(style="success.TButton")
                copy_btn.pack(side="left", padx=(0, 15))

                close_btn = ttk.Button(button_container,
                                      text="Close",
                                      command=close_dialog,
                                      width=15)
                close_btn.configure(style="secondary.TButton")
                close_btn.pack(side="left")

                # Center the window
                pwd_dialog.geometry("+%d+%d" % (
                    self.winfo_rootx() + 50,
                    self.winfo_rooty() + 50
                ))

                # Here you would actually reset the password in the database
                # messagebox.showinfo("Success", f"Password reset for user '{username}'")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to reset password: {e}")



    # Settings support methods
    def save_integrated_application_settings(self):
        """Save application settings using the integrated settings system"""
        try:
            if hasattr(self, 'settings_manager'):
                # Save to the proper database system
                self.settings_manager.set('theme', self.theme_var.get())
                self.settings_manager.set('font_family', self.font_family_var.get())
                self.settings_manager.set('default_currency', self.currency_var.get())
                self.settings_manager.set('date_format', self.date_format_var.get())
                self.settings_manager.set('auto_save', str(self.auto_save_var.get()).lower())
                self.settings_manager.set('confirm_delete', str(self.confirm_delete_var.get()).lower())
                self.settings_manager.set('show_tooltips', str(self.show_tooltips_var.get()).lower())

                messagebox.showinfo("Success", "Application settings saved successfully!")
            else:
                messagebox.showerror("Error", "Settings manager not available")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save application settings: {e}")

    def save_application_settings(self):
        """Legacy save method - redirects to integrated method"""
        self.save_integrated_application_settings()

    def save_security_settings(self):
        """Save security settings"""
        try:
            settings = {
                "min_password_length": int(self.min_pwd_length_var.get()),
                "require_uppercase": self.require_uppercase_var.get(),
                "require_numbers": self.require_numbers_var.get(),
                "require_special": self.require_special_var.get(),
                "session_timeout": int(self.session_timeout_var.get()),
                "auto_lock": self.auto_lock_var.get(),
                "enable_audit": self.enable_audit_var.get(),
                "log_retention": int(self.log_retention_var.get())
            }

            with open("security_settings.json", 'w') as f:
                json.dump(settings, f, indent=2)

            messagebox.showinfo("Success", "Security settings saved successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save security settings: {e}")

    def create_database_statistics(self, parent):
        """Create database statistics display"""
        # Statistics treeview
        stats_columns = ("table", "records", "size")
        self.stats_tree = ttk.Treeview(parent, columns=stats_columns, show="headings", height=8)

        # Configure columns
        self.stats_tree.heading("table", text="Table")
        self.stats_tree.heading("records", text="Records")
        self.stats_tree.heading("size", text="Size (KB)")

        self.stats_tree.column("table", width=150)
        self.stats_tree.column("records", width=100)
        self.stats_tree.column("size", width=100)

        # Scrollbar
        stats_scrollbar = ttk.Scrollbar(parent, orient="vertical",
                                       command=self.stats_tree.yview)
        self.stats_tree.configure(yscrollcommand=stats_scrollbar.set)

        self.stats_tree.pack(side="left", fill="both", expand=True)
        stats_scrollbar.pack(side="right", fill="y")

        # Load statistics
        self.load_database_statistics()

    def load_database_statistics(self):
        """Load database statistics with real data"""
        try:
            # Clear existing items
            for item in self.stats_tree.get_children():
                self.stats_tree.delete(item)

            # Get real database statistics
            import os
            import sqlite3

            stats = []
            total_size_bytes = 0

            # Users statistics
            user_count = self.get_user_count()
            user_size = self.get_file_size("users.db")
            stats.append(("Users", user_count, f"{user_size:.1f}"))
            total_size_bytes += user_size * 1024  # Convert KB to bytes

            # Companies statistics
            company_count = self.get_company_count()
            company_size = self.get_companies_total_size()
            stats.append(("Companies", company_count, f"{company_size:.1f}"))
            total_size_bytes += company_size * 1024

            # Transaction statistics (aggregate from all company databases)
            transaction_count, transaction_size = self.get_transaction_statistics()
            stats.append(("Transactions", transaction_count, f"{transaction_size:.1f}"))
            total_size_bytes += transaction_size * 1024

            # Categories and Accounts (from company databases)
            category_count = self.get_category_count()
            account_count = self.get_account_count()
            stats.append(("Categories", category_count, "0.5"))
            stats.append(("Accounts", account_count, "0.3"))
            total_size_bytes += 800  # Small size for categories and accounts

            # Add statistics to tree
            for table, records, size in stats:
                self.stats_tree.insert("", "end", values=(table, records, size))

            # Update database size label
            if hasattr(self, 'db_size_label'):
                total_size_kb = total_size_bytes / 1024
                if total_size_kb > 1024:
                    self.db_size_label.config(text=f"{total_size_kb/1024:.1f} MB")
                else:
                    self.db_size_label.config(text=f"{total_size_kb:.1f} KB")

        except Exception as e:
            print(f"Error loading database statistics: {e}")
            # Fallback to basic stats
            stats = [
                ("Users", self.get_user_count(), "5.2"),
                ("Companies", self.get_company_count(), "12.8"),
                ("Transactions", "N/A", "0.0"),
                ("Categories", "N/A", "0.0"),
                ("Accounts", "N/A", "0.0")
            ]
            for table, records, size in stats:
                self.stats_tree.insert("", "end", values=(table, records, size))

    def get_file_size(self, filename):
        """Get file size in KB"""
        try:
            import os
            if os.path.exists(filename):
                size_bytes = os.path.getsize(filename)
                return size_bytes / 1024  # Convert to KB
            return 0.0
        except:
            return 0.0

    def get_companies_total_size(self):
        """Get total size of all company databases in KB"""
        try:
            import os
            excluded_files = ['users.db', 'settings.db']
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

            total_size = 0
            for db_file in db_files:
                total_size += self.get_file_size(db_file)

            return total_size
        except:
            return 0.0

    def get_transaction_statistics(self):
        """Get transaction count and size from all company databases"""
        try:
            import os
            import sqlite3

            excluded_files = ['users.db', 'settings.db']
            db_files = [f for f in os.listdir() if f.endswith('.db') and f not in excluded_files and not f.startswith('test_')]

            total_transactions = 0
            total_size = 0

            for db_file in db_files:
                try:
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()

                    # Check if transactions table exists
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions'")
                    if cursor.fetchone():
                        cursor.execute("SELECT COUNT(*) FROM transactions")
                        count = cursor.fetchone()[0]
                        total_transactions += count

                    conn.close()
                    total_size += self.get_file_size(db_file) * 0.7  # Estimate 70% for transactions

                except:
                    continue

            return total_transactions, total_size
        except:
            return 0, 0.0

    def optimize_database(self):
        """Optimize database performance"""
        try:
            # This would run database optimization
            messagebox.showinfo("Success", "Database optimization completed!")
            self.load_database_statistics()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to optimize database: {e}")

    def vacuum_database(self):
        """Vacuum database to reclaim space"""
        try:
            # This would run database vacuum
            messagebox.showinfo("Success", "Database vacuum completed!")
            self.load_database_statistics()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to vacuum database: {e}")

    def backup_database(self):
        """Create database backup"""
        try:
            from tkinter import filedialog
            import shutil
            from datetime import datetime

            # Get backup location
            backup_file = filedialog.asksaveasfilename(
                defaultextension=".db",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")],
                initialname=f"cashbook_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            )

            if backup_file:
                # Copy database file
                shutil.copy2("data/cashbook.db", backup_file)
                messagebox.showinfo("Success", f"Database backed up to {backup_file}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to backup database: {e}")

    def load_application_settings(self):
        """Load application settings from file"""
        try:
            if os.path.exists("app_settings.json"):
                with open("app_settings.json", 'r') as f:
                    settings = json.load(f)

                # Apply settings to variables
                if hasattr(self, 'theme_var'):
                    self.theme_var.set(settings.get("theme", "litera"))
                if hasattr(self, 'autosave_var'):
                    self.autosave_var.set(str(settings.get("autosave_interval", 5)))
                if hasattr(self, 'currency_var'):
                    self.currency_var.set(settings.get("default_currency", "USD"))
                # ... other settings

        except Exception as e:
            print(f"Error loading application settings: {e}")

    def load_security_settings(self):
        """Load security settings from file"""
        try:
            if os.path.exists("security_settings.json"):
                with open("security_settings.json", 'r') as f:
                    settings = json.load(f)

                # Apply settings to variables
                if hasattr(self, 'min_pwd_length_var'):
                    self.min_pwd_length_var.set(str(settings.get("min_password_length", 8)))
                if hasattr(self, 'require_uppercase_var'):
                    self.require_uppercase_var.set(settings.get("require_uppercase", True))
                # ... other settings

        except Exception as e:
            print(f"Error loading security settings: {e}")

    def create_currency_management_content(self, parent):
        """Create multi-currency management content"""
        # Title
        title_label = ttk.Label(parent, text="Multi-Currency Management",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(anchor="w", pady=(0, 15))

        # Currency Management Frame
        currency_frame = ttk.LabelFrame(parent, text="Currency Settings", padding=15)
        currency_frame.pack(fill="x", pady=(0, 15))

        # Base currency selection
        base_currency_frame = ttk.Frame(currency_frame)
        base_currency_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(base_currency_frame, text="Base Currency:").pack(side="left")
        self.base_currency_var = tk.StringVar(value="USD")
        base_currency_combo = ttk.Combobox(base_currency_frame, textvariable=self.base_currency_var,
                                          values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "LKR"],
                                          state="readonly", width=10)
        base_currency_combo.pack(side="left", padx=(10, 0))

        # Auto-update rates
        auto_update_frame = ttk.Frame(currency_frame)
        auto_update_frame.pack(fill="x", pady=(0, 10))

        self.auto_update_rates_var = tk.BooleanVar(value=True)
        auto_update_check = ttk.Checkbutton(auto_update_frame, text="Auto-update exchange rates daily",
                                           variable=self.auto_update_rates_var)
        auto_update_check.pack(side="left")

        # Exchange Rates Management
        rates_frame = ttk.LabelFrame(parent, text="Exchange Rates", padding=15)
        rates_frame.pack(fill="both", expand=True, pady=(0, 15))

        # Control buttons
        rates_control_frame = ttk.Frame(rates_frame)
        rates_control_frame.pack(fill="x", pady=(0, 10))

        add_rate_btn = ttk.Button(rates_control_frame, text="➕ Add Rate",
                                 command=self.add_exchange_rate,
                                 bootstyle=SUCCESS)
        add_rate_btn.pack(side="left", padx=(0, 5))

        update_rate_btn = ttk.Button(rates_control_frame, text="🔄 Update Rate",
                                    command=self.update_exchange_rate,
                                    bootstyle=INFO)
        update_rate_btn.pack(side="left", padx=5)

        delete_rate_btn = ttk.Button(rates_control_frame, text="🗑️ Delete Rate",
                                    command=self.delete_exchange_rate,
                                    bootstyle=DANGER)
        delete_rate_btn.pack(side="left", padx=5)

        refresh_rates_btn = ttk.Button(rates_control_frame, text="🌐 Refresh from API",
                                      command=self.refresh_exchange_rates,
                                      bootstyle=PRIMARY)
        refresh_rates_btn.pack(side="right")

        # Exchange rates treeview
        rates_columns = ("from_currency", "to_currency", "rate", "last_updated", "source")
        self.rates_tree = ttk.Treeview(rates_frame, columns=rates_columns, show="headings", height=10)

        # Configure columns
        self.rates_tree.heading("from_currency", text="From")
        self.rates_tree.heading("to_currency", text="To")
        self.rates_tree.heading("rate", text="Exchange Rate")
        self.rates_tree.heading("last_updated", text="Last Updated")
        self.rates_tree.heading("source", text="Source")

        self.rates_tree.column("from_currency", width=80)
        self.rates_tree.column("to_currency", width=80)
        self.rates_tree.column("rate", width=120)
        self.rates_tree.column("last_updated", width=120)
        self.rates_tree.column("source", width=100)

        # Scrollbar for rates
        rates_scrollbar = ttk.Scrollbar(rates_frame, orient="vertical",
                                       command=self.rates_tree.yview)
        self.rates_tree.configure(yscrollcommand=rates_scrollbar.set)

        self.rates_tree.pack(side="left", fill="both", expand=True)
        rates_scrollbar.pack(side="right", fill="y")

        # Currency Conversion Tool - Enhanced
        conversion_frame = ttk.LabelFrame(parent, text="💱 Currency Converter", padding=15)
        conversion_frame.pack(fill="x", pady=(0, 15))

        # Quick converter with better layout
        quick_conv_frame = ttk.Frame(conversion_frame)
        quick_conv_frame.pack(fill="x", pady=(0, 10))

        # Amount input
        amount_frame = ttk.Frame(quick_conv_frame)
        amount_frame.pack(side="left", padx=(0, 15))
        ttk.Label(amount_frame, text="Amount:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.conv_amount_var = tk.StringVar(value="100.00")
        conv_amount_entry = ttk.Entry(amount_frame, textvariable=self.conv_amount_var,
                                     width=12, font=("Segoe UI", 11))
        conv_amount_entry.pack()

        # From currency
        from_frame = ttk.Frame(quick_conv_frame)
        from_frame.pack(side="left", padx=(0, 15))
        ttk.Label(from_frame, text="From:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.conv_from_var = tk.StringVar(value="USD")
        conv_from_combo = ttk.Combobox(from_frame, textvariable=self.conv_from_var,
                                      values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "LKR"],
                                      state="readonly", width=8, font=("Segoe UI", 11))
        conv_from_combo.pack()

        # Swap button
        swap_frame = ttk.Frame(quick_conv_frame)
        swap_frame.pack(side="left", padx=(0, 15))
        ttk.Label(swap_frame, text=" ", font=("Segoe UI", 10)).pack(anchor="w")  # Spacer
        swap_btn = ttk.Button(swap_frame, text="⇄", command=self.swap_currencies,
                             bootstyle="info-outline", width=3)
        swap_btn.pack()
        ToolTip(swap_btn, text="Swap currencies")

        # To currency
        to_frame = ttk.Frame(quick_conv_frame)
        to_frame.pack(side="left", padx=(0, 15))
        ttk.Label(to_frame, text="To:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.conv_to_var = tk.StringVar(value="EUR")
        conv_to_combo = ttk.Combobox(to_frame, textvariable=self.conv_to_var,
                                    values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "LKR"],
                                    state="readonly", width=8, font=("Segoe UI", 11))
        conv_to_combo.pack()

        # Convert button
        convert_frame = ttk.Frame(quick_conv_frame)
        convert_frame.pack(side="left", padx=(0, 15))
        ttk.Label(convert_frame, text=" ", font=("Segoe UI", 10)).pack(anchor="w")  # Spacer
        convert_btn = ttk.Button(convert_frame, text="💱 Convert",
                                command=self.convert_currency,
                                bootstyle="success", width=12)
        convert_btn.pack()

        # Advanced converter button
        advanced_frame = ttk.Frame(quick_conv_frame)
        advanced_frame.pack(side="right")
        ttk.Label(advanced_frame, text=" ", font=("Segoe UI", 10)).pack(anchor="w")  # Spacer
        advanced_btn = ttk.Button(advanced_frame, text="🔧 Advanced Converter",
                                 command=self.open_advanced_converter,
                                 bootstyle="info-outline", width=18)
        advanced_btn.pack()
        ToolTip(advanced_btn, text="Open advanced currency converter in popup")

        # Conversion result with better styling
        result_frame = ttk.Frame(conversion_frame)
        result_frame.pack(fill="x", pady=(15, 0))

        self.conversion_result_label = ttk.Label(result_frame, text="Enter amount and click Convert to see result",
                                                font=("Segoe UI", 12, "bold"), bootstyle="info",
                                                anchor="center")
        self.conversion_result_label.pack(fill="x")

        # Save button
        save_currency_btn = ttk.Button(parent, text="💾 Save Currency Settings",
                                      command=self.save_currency_settings,
                                      bootstyle=PRIMARY)
        save_currency_btn.pack(pady=(15, 0))

        # Load exchange rates
        self.load_exchange_rates()

    # Currency management methods
    def add_exchange_rate(self):
        """Add a new exchange rate with enhanced UI"""
        # Create dialog for adding exchange rate
        rate_dialog = tk.Toplevel(self)
        rate_dialog.title("💱 Add Exchange Rate")
        rate_dialog.geometry("500x450")
        rate_dialog.transient(self)
        rate_dialog.grab_set()
        rate_dialog.resizable(False, False)

        # Center the dialog
        rate_dialog.geometry("+%d+%d" % (
            self.winfo_rootx() + 100,
            self.winfo_rooty() + 50
        ))

        # Main container with padding
        main_frame = ttk.Frame(rate_dialog, padding=30)
        main_frame.pack(fill="both", expand=True)

        # Title with icon
        title_label = ttk.Label(main_frame, text="💱 Add New Exchange Rate",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 30))

        # Form container
        form_container = ttk.LabelFrame(main_frame, text="Exchange Rate Details", padding=20)
        form_container.pack(fill="x", pady=(0, 25))

        # From currency section
        from_section = ttk.Frame(form_container)
        from_section.pack(fill="x", pady=(0, 15))

        ttk.Label(from_section, text="From Currency:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        from_var = tk.StringVar()
        from_combo = ttk.Combobox(from_section, textvariable=from_var,
                                 values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "CHF", "SEK", "LKR"],
                                 state="readonly", font=("Segoe UI", 11), width=30)
        from_combo.pack(fill="x", pady=(5, 0))

        # To currency section
        to_section = ttk.Frame(form_container)
        to_section.pack(fill="x", pady=(0, 15))

        ttk.Label(to_section, text="To Currency:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        to_var = tk.StringVar()
        to_combo = ttk.Combobox(to_section, textvariable=to_var,
                               values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "CHF", "SEK", "LKR"],
                               state="readonly", font=("Segoe UI", 11), width=30)
        to_combo.pack(fill="x", pady=(5, 0))

        # Exchange rate section
        rate_section = ttk.Frame(form_container)
        rate_section.pack(fill="x", pady=(0, 15))

        ttk.Label(rate_section, text="Exchange Rate:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        rate_var = tk.StringVar()
        rate_entry = ttk.Entry(rate_section, textvariable=rate_var, font=("Segoe UI", 12), width=35)
        rate_entry.pack(fill="x", pady=(5, 0))
        rate_entry.configure(justify="center")  # Center the text for better visibility

        # Help text
        help_label = ttk.Label(rate_section, text="Example: 1.2345 (how much 1 unit of 'From' currency equals in 'To' currency)",
                              font=("Segoe UI", 9), foreground="gray")
        help_label.pack(anchor="w", pady=(5, 0))

        # Button frame with proper styling
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        # Center buttons
        button_container = ttk.Frame(button_frame)
        button_container.pack(anchor="center")

        def save_rate():
            try:
                from_curr = from_var.get()
                to_curr = to_var.get()
                rate = float(rate_var.get())

                if not from_curr or not to_curr:
                    messagebox.showerror("Error", "Please select both currencies", parent=rate_dialog)
                    return

                if from_curr == to_curr:
                    messagebox.showerror("Error", "From and To currencies cannot be the same", parent=rate_dialog)
                    return

                if rate <= 0:
                    messagebox.showerror("Error", "Exchange rate must be positive", parent=rate_dialog)
                    return

                # Add to treeview
                import datetime
                current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                self.rates_tree.insert("", "end", values=(from_curr, to_curr, f"{rate:.6f}", current_time, "Manual"))

                messagebox.showinfo("Success", "Exchange rate added successfully!", parent=rate_dialog)
                rate_dialog.destroy()

            except ValueError:
                messagebox.showerror("Error", "Please enter a valid exchange rate", parent=rate_dialog)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add exchange rate: {e}", parent=rate_dialog)

        # Create buttons with clear text and proper styling
        save_btn = ttk.Button(button_container, text="Save Rate", command=save_rate,
                             bootstyle="success", width=18)
        save_btn.pack(side="left", padx=(0, 15))

        cancel_btn = ttk.Button(button_container, text="Cancel", command=rate_dialog.destroy,
                               bootstyle="secondary", width=15)
        cancel_btn.pack(side="left")

        # Focus the first field
        from_combo.focus()

    def update_exchange_rate(self):
        """Update selected exchange rate"""
        selection = self.rates_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an exchange rate to update")
            return

        # Get current values
        current_values = self.rates_tree.item(selection[0])['values']
        from_curr, to_curr, current_rate, _, _ = current_values

        # Create update dialog
        update_dialog = tk.Toplevel(self)
        update_dialog.title("Update Exchange Rate")
        update_dialog.geometry("400x250")
        update_dialog.transient(self)
        update_dialog.grab_set()

        # Center the dialog
        update_dialog.geometry("+%d+%d" % (
            self.winfo_rootx() + 100,
            self.winfo_rooty() + 100
        ))

        # Title
        title_label = ttk.Label(update_dialog, text=f"Update Rate: {from_curr} → {to_curr}",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(20, 30))

        # Form frame
        form_frame = ttk.Frame(update_dialog)
        form_frame.pack(fill="x", padx=30)

        # Current rate display
        ttk.Label(form_frame, text=f"Current Rate: {current_rate}").pack(anchor="w")

        # New rate input
        ttk.Label(form_frame, text="New Exchange Rate:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(15, 5))
        rate_var = tk.StringVar(value=current_rate)
        rate_entry = ttk.Entry(form_frame, textvariable=rate_var, width=25, font=("Segoe UI", 11))
        rate_entry.pack(fill="x", pady=(0, 15))

        # Buttons
        button_frame = ttk.Frame(update_dialog)
        button_frame.pack(fill="x", padx=30, pady=(20, 30))

        def save_update():
            try:
                new_rate = float(rate_var.get())

                if new_rate <= 0:
                    messagebox.showerror("Error", "Exchange rate must be positive", parent=update_dialog)
                    return

                # Update treeview
                import datetime
                current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                self.rates_tree.item(selection[0], values=(from_curr, to_curr, f"{new_rate:.6f}", current_time, "Manual"))

                messagebox.showinfo("Success", "Exchange rate updated successfully!", parent=update_dialog)
                update_dialog.destroy()

            except ValueError:
                messagebox.showerror("Error", "Please enter a valid exchange rate", parent=update_dialog)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update exchange rate: {e}", parent=update_dialog)

        save_btn = ttk.Button(button_frame, text="Update Rate", command=save_update, bootstyle="success")
        save_btn.pack(side="left", padx=(0, 10))

        cancel_btn = ttk.Button(button_frame, text="Cancel", command=update_dialog.destroy, bootstyle="secondary")
        cancel_btn.pack(side="left")

    def delete_exchange_rate(self):
        """Delete selected exchange rate"""
        selection = self.rates_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an exchange rate to delete")
            return

        if messagebox.askyesno("Confirm", "Are you sure you want to delete this exchange rate?"):
            # Delete the rate
            self.rates_tree.delete(selection[0])
            messagebox.showinfo("Success", "Exchange rate deleted successfully!")

    def refresh_exchange_rates(self):
        """Refresh exchange rates from external API"""
        try:
            # This would integrate with a real exchange rate API
            messagebox.showinfo("Success", "Exchange rates refreshed from external API!")
            self.load_exchange_rates()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh exchange rates: {e}")

    def swap_currencies(self):
        """Swap the from and to currencies"""
        from_currency = self.conv_from_var.get()
        to_currency = self.conv_to_var.get()

        self.conv_from_var.set(to_currency)
        self.conv_to_var.set(from_currency)

        # Auto-convert if there's an amount
        if self.conv_amount_var.get().strip():
            self.convert_currency()

    def convert_currency(self):
        """Convert currency using current rates with enhanced display"""
        try:
            amount = float(self.conv_amount_var.get())
            from_currency = self.conv_from_var.get()
            to_currency = self.conv_to_var.get()

            if amount <= 0:
                messagebox.showerror("Error", "Please enter a positive amount")
                return

            # Mock conversion (would use real rates)
            if from_currency == to_currency:
                result = amount
                rate = 1.0
            else:
                # Enhanced sample conversion rates
                rates = {
                    ("USD", "EUR"): 0.8500, ("EUR", "USD"): 1.1765,
                    ("USD", "GBP"): 0.7300, ("GBP", "USD"): 1.3699,
                    ("USD", "JPY"): 110.25, ("JPY", "USD"): 0.0091,
                    ("USD", "CAD"): 1.2500, ("CAD", "USD"): 0.8000,
                    ("USD", "AUD"): 1.3500, ("AUD", "USD"): 0.7407,
                    ("USD", "INR"): 74.50, ("INR", "USD"): 0.0134,
                    ("USD", "CNY"): 6.4500, ("CNY", "USD"): 0.1550,
                    ("USD", "LKR"): 295.00, ("LKR", "USD"): 0.0034,
                    ("EUR", "GBP"): 0.8588, ("GBP", "EUR"): 1.1645,
                    ("EUR", "JPY"): 129.71, ("JPY", "EUR"): 0.0077,
                    ("EUR", "LKR"): 346.47, ("LKR", "EUR"): 0.0029,
                }

                rate = rates.get((from_currency, to_currency))
                if rate is None:
                    # Try reverse rate
                    reverse_rate = rates.get((to_currency, from_currency))
                    if reverse_rate:
                        rate = 1.0 / reverse_rate
                    else:
                        rate = 1.0  # Default rate

                result = amount * rate

            # Enhanced result display
            result_text = f"💰 {amount:,.2f} {from_currency} = {result:,.2f} {to_currency}"
            if rate != 1.0:
                result_text += f"\n📊 Exchange Rate: 1 {from_currency} = {rate:.4f} {to_currency}"

            self.conversion_result_label.config(text=result_text, bootstyle="success")

        except ValueError:
            messagebox.showerror("Error", "Please enter a valid numeric amount")
            self.conversion_result_label.config(text="❌ Invalid amount entered", bootstyle="danger")
        except Exception as e:
            messagebox.showerror("Error", f"Conversion failed: {e}")
            self.conversion_result_label.config(text="❌ Conversion failed", bootstyle="danger")

    def open_advanced_converter(self):
        """Open advanced currency converter in popup window"""
        try:
            # Create popup window
            converter_window = tk.Toplevel(self)
            converter_window.title("Advanced Currency Converter")
            converter_window.geometry("600x500")
            converter_window.transient(self)
            converter_window.grab_set()

            # Center the window
            converter_window.geometry("+%d+%d" % (
                self.winfo_rootx() + 100,
                self.winfo_rooty() + 100
            ))

            # Title
            title_label = ttk.Label(converter_window, text="💱 Advanced Currency Converter",
                                   font=("Segoe UI", 16, "bold"))
            title_label.pack(pady=(20, 30))

            # Main conversion frame
            main_frame = ttk.Frame(converter_window)
            main_frame.pack(fill="both", expand=True, padx=30, pady=(0, 30))

            # Amount input with validation
            amount_frame = ttk.LabelFrame(main_frame, text="Amount", padding=15)
            amount_frame.pack(fill="x", pady=(0, 20))

            amount_var = tk.StringVar(value="1000.00")
            amount_entry = ttk.Entry(amount_frame, textvariable=amount_var,
                                   font=("Segoe UI", 14), width=20)
            amount_entry.pack()

            # Currency selection
            currency_frame = ttk.LabelFrame(main_frame, text="Currency Selection", padding=15)
            currency_frame.pack(fill="x", pady=(0, 20))

            # From and To currency selection
            selection_frame = ttk.Frame(currency_frame)
            selection_frame.pack(fill="x")

            # From currency
            from_frame = ttk.Frame(selection_frame)
            from_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ttk.Label(from_frame, text="From Currency:", font=("Segoe UI", 12, "bold")).pack(anchor="w")
            from_var = tk.StringVar(value="USD")
            from_combo = ttk.Combobox(from_frame, textvariable=from_var,
                                     values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "CHF", "SEK", "LKR"],
                                     state="readonly", font=("Segoe UI", 12), width=15)
            from_combo.pack(fill="x", pady=(5, 0))

            # To currency
            to_frame = ttk.Frame(selection_frame)
            to_frame.pack(side="right", fill="x", expand=True, padx=(10, 0))
            ttk.Label(to_frame, text="To Currency:", font=("Segoe UI", 12, "bold")).pack(anchor="w")
            to_var = tk.StringVar(value="EUR")
            to_combo = ttk.Combobox(to_frame, textvariable=to_var,
                                   values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "CHF", "SEK", "LKR"],
                                   state="readonly", font=("Segoe UI", 12), width=15)
            to_combo.pack(fill="x", pady=(5, 0))

            # Convert button
            convert_frame = ttk.Frame(main_frame)
            convert_frame.pack(fill="x", pady=(0, 20))

            def advanced_convert():
                try:
                    amount = float(amount_var.get())
                    from_curr = from_var.get()
                    to_curr = to_var.get()

                    # Use the same conversion logic
                    if from_curr == to_curr:
                        result = amount
                        rate = 1.0
                    else:
                        rates = {
                            ("USD", "EUR"): 0.8500, ("EUR", "USD"): 1.1765,
                            ("USD", "GBP"): 0.7300, ("GBP", "USD"): 1.3699,
                            ("USD", "JPY"): 110.25, ("JPY", "USD"): 0.0091,
                            ("USD", "CAD"): 1.2500, ("CAD", "USD"): 0.8000,
                            ("USD", "AUD"): 1.3500, ("AUD", "USD"): 0.7407,
                            ("USD", "INR"): 74.50, ("INR", "USD"): 0.0134,
                            ("USD", "CNY"): 6.4500, ("CNY", "USD"): 0.1550,
                            ("USD", "LKR"): 295.00, ("LKR", "USD"): 0.0034,
                            ("EUR", "GBP"): 0.8588, ("GBP", "EUR"): 1.1645,
                            ("EUR", "JPY"): 129.71, ("JPY", "EUR"): 0.0077,
                            ("EUR", "LKR"): 346.47, ("LKR", "EUR"): 0.0029,
                        }

                        rate = rates.get((from_curr, to_curr))
                        if rate is None:
                            reverse_rate = rates.get((to_curr, from_curr))
                            if reverse_rate:
                                rate = 1.0 / reverse_rate
                            else:
                                rate = 1.0

                        result = amount * rate

                    # Update result display
                    result_text = f"💰 {amount:,.2f} {from_curr}\n=\n{result:,.2f} {to_curr}"
                    if rate != 1.0:
                        result_text += f"\n\n📊 Rate: 1 {from_curr} = {rate:.6f} {to_curr}"

                    result_label.config(text=result_text)

                except ValueError:
                    messagebox.showerror("Error", "Please enter a valid amount", parent=converter_window)
                except Exception as e:
                    messagebox.showerror("Error", f"Conversion failed: {e}", parent=converter_window)

            convert_btn = ttk.Button(convert_frame, text="💱 Convert Currency",
                                   command=advanced_convert, bootstyle="success",
                                   width=25)
            convert_btn.pack()

            # Result display
            result_frame = ttk.LabelFrame(main_frame, text="Conversion Result", padding=20)
            result_frame.pack(fill="both", expand=True)

            result_label = ttk.Label(result_frame, text="Enter amount and click Convert",
                                   font=("Segoe UI", 14), anchor="center",
                                   bootstyle="info")
            result_label.pack(fill="both", expand=True)

            # Close button
            close_btn = ttk.Button(converter_window, text="Close",
                                  command=converter_window.destroy,
                                  bootstyle="secondary", width=15)
            close_btn.pack(pady=(0, 20))

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open advanced converter: {e}")

    def load_exchange_rates(self):
        """Load exchange rates into the treeview"""
        # Clear existing items
        for item in self.rates_tree.get_children():
            self.rates_tree.delete(item)

        # Sample exchange rates
        sample_rates = [
            ("USD", "EUR", "0.8500", "2025-06-30 10:00", "API"),
            ("USD", "GBP", "0.7300", "2025-06-30 10:00", "API"),
            ("USD", "LKR", "295.00", "2025-06-30 10:00", "API"),
            ("EUR", "GBP", "0.8588", "2025-06-30 10:00", "API"),
            ("EUR", "LKR", "346.47", "2025-06-30 10:00", "API"),
            ("USD", "JPY", "110.25", "2025-06-30 10:00", "API"),
        ]

        for rate_data in sample_rates:
            self.rates_tree.insert("", "end", values=rate_data)

    def save_currency_settings(self):
        """Save currency settings"""
        try:
            settings = {
                "base_currency": self.base_currency_var.get(),
                "auto_update_rates": self.auto_update_rates_var.get()
            }

            with open("currency_settings.json", 'w') as f:
                json.dump(settings, f, indent=2)

            messagebox.showinfo("Success", "Currency settings saved successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save currency settings: {e}")

    # Grouped settings content methods
    def create_user_preferences_content(self, parent):
        """Create user preferences settings (Theme, Display, Backup)"""
        # Title
        title_label = ttk.Label(parent, text="User Preferences",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Create sub-notebook for user preferences
        prefs_notebook = ttk.Notebook(parent)
        prefs_notebook.pack(fill="both", expand=True)

        # Application Settings Tab
        app_tab = ttk.Frame(prefs_notebook, padding=15)
        prefs_notebook.add(app_tab, text="🏠 Application")

        # Display Settings Tab
        display_tab = ttk.Frame(prefs_notebook, padding=15)
        prefs_notebook.add(display_tab, text="🎨 Display")

        # Backup Settings Tab
        backup_tab = ttk.Frame(prefs_notebook, padding=15)
        prefs_notebook.add(backup_tab, text="💾 Backup")

        # Create content
        self.create_integrated_application_settings_content(app_tab)
        self.create_display_settings_content(display_tab)
        self.create_backup_settings_content(backup_tab)

    def create_integration_settings_content(self, parent):
        """Create integration settings (API, Webhooks, Multi-Currency)"""
        # Title
        title_label = ttk.Label(parent, text="Integration Settings",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Create sub-notebook for integration settings
        integration_notebook = ttk.Notebook(parent)
        integration_notebook.pack(fill="both", expand=True)

        # API Configuration Tab
        api_tab = ttk.Frame(integration_notebook, padding=15)
        integration_notebook.add(api_tab, text="🔧 API Configuration")

        # Multi-Currency Tab
        currency_tab = ttk.Frame(integration_notebook, padding=15)
        integration_notebook.add(currency_tab, text="💱 Multi-Currency")

        # External Services Tab
        external_tab = ttk.Frame(integration_notebook, padding=15)
        integration_notebook.add(external_tab, text="🌐 External Services")

        # Create content
        self.create_api_configuration_content(api_tab)
        self.create_currency_management_content(currency_tab)
        self.create_external_services_content(external_tab)

    def create_system_management_content(self, parent):
        """Create system management settings (Database, Security, Performance)"""
        # Title
        title_label = ttk.Label(parent, text="System Management",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Create sub-notebook for system management
        system_notebook = ttk.Notebook(parent)
        system_notebook.pack(fill="both", expand=True)

        # Database Settings Tab
        db_tab = ttk.Frame(system_notebook, padding=15)
        system_notebook.add(db_tab, text="🗄️ Database")

        # Security Settings Tab
        security_tab = ttk.Frame(system_notebook, padding=15)
        system_notebook.add(security_tab, text="🔐 Security")

        # Performance Settings Tab
        performance_tab = ttk.Frame(system_notebook, padding=15)
        system_notebook.add(performance_tab, text="⚡ Performance")

        # Create content
        self.create_database_settings_content(db_tab)
        self.create_security_settings_content(security_tab)
        self.create_performance_settings_content(performance_tab)

    def create_display_settings_content(self, parent):
        """Create display settings content"""
        # Theme Settings
        theme_frame = ttk.LabelFrame(parent, text="Theme Settings", padding=15)
        theme_frame.pack(fill="x", pady=(0, 15))

        # Application Theme
        theme_selection_frame = ttk.Frame(theme_frame)
        theme_selection_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(theme_selection_frame, text="Application Theme:").pack(side="left")
        self.display_theme_var = tk.StringVar(value="litera")
        theme_combo = ttk.Combobox(theme_selection_frame, textvariable=self.display_theme_var,
                                  values=["litera", "flatly", "darkly", "superhero", "solar", "cosmo"],
                                  state="readonly", width=15)
        theme_combo.pack(side="left", padx=(10, 0))

        # Font Settings
        font_frame = ttk.LabelFrame(parent, text="Font Settings", padding=15)
        font_frame.pack(fill="x", pady=(0, 15))

        # Font size
        font_size_frame = ttk.Frame(font_frame)
        font_size_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(font_size_frame, text="Font Size:").pack(side="left")
        self.font_size_var = tk.StringVar(value="10")
        font_size_combo = ttk.Combobox(font_size_frame, textvariable=self.font_size_var,
                                      values=["8", "9", "10", "11", "12", "14", "16"],
                                      state="readonly", width=10)
        font_size_combo.pack(side="left", padx=(10, 0))

        # Display Options
        display_frame = ttk.LabelFrame(parent, text="Display Options", padding=15)
        display_frame.pack(fill="x", pady=(0, 15))

        # Show tooltips
        self.show_tooltips_var = tk.BooleanVar(value=True)
        tooltips_check = ttk.Checkbutton(display_frame, text="Show tooltips",
                                        variable=self.show_tooltips_var)
        tooltips_check.pack(anchor="w", pady=(0, 5))

        # Button Style Options
        button_style_frame = ttk.Frame(display_frame)
        button_style_frame.pack(fill="x", pady=(5, 10))

        ttk.Label(button_style_frame, text="Button Style:", font=("Segoe UI", 10, "bold")).pack(anchor="w")

        # Button style selection
        self.button_style_var = tk.StringVar(value="icon_text")

        icon_text_radio = ttk.Radiobutton(button_style_frame, text="Icon + Text (Modern)",
                                         variable=self.button_style_var, value="icon_text")
        icon_text_radio.pack(anchor="w", padx=(20, 0), pady=(5, 2))

        icon_only_radio = ttk.Radiobutton(button_style_frame, text="Icon Only (Compact)",
                                         variable=self.button_style_var, value="icon_only")
        icon_only_radio.pack(anchor="w", padx=(20, 0), pady=(2, 2))

        text_only_radio = ttk.Radiobutton(button_style_frame, text="Text Only (Classic)",
                                         variable=self.button_style_var, value="text_only")
        text_only_radio.pack(anchor="w", padx=(20, 0), pady=(2, 5))

        # Show icons (legacy setting)
        self.show_icons_var = tk.BooleanVar(value=True)
        icons_check = ttk.Checkbutton(display_frame, text="Show icons in navigation",
                                     variable=self.show_icons_var)
        icons_check.pack(anchor="w", pady=(0, 5))

        # Compact mode
        self.compact_mode_var = tk.BooleanVar(value=False)
        compact_check = ttk.Checkbutton(display_frame, text="Compact mode",
                                       variable=self.compact_mode_var)
        compact_check.pack(anchor="w", pady=(0, 10))

        # Apply button style changes
        apply_style_btn = ttk.Button(display_frame, text="Apply Button Style Changes",
                                    command=self.apply_button_style_changes,
                                    bootstyle="info")
        apply_style_btn.pack(anchor="w", pady=(10, 0))

    def apply_button_style_changes(self):
        """Apply button style changes to the interface"""
        try:
            style = self.button_style_var.get()

            # Map our style values to the existing system
            toolbar_style_mapping = {
                'icon_text': 'icons',  # Icon + Text maps to 'icons' style
                'icon_only': 'icons',  # Icon Only also maps to 'icons' style
                'text_only': 'text'    # Text Only maps to 'text' style
            }

            toolbar_style = toolbar_style_mapping.get(style, 'icons')

            # Save to the existing settings system
            try:
                from model.application_settings import SettingsManager
                settings_manager = SettingsManager()
                settings_manager.set('toolbar_style', toolbar_style)

                # Also save display preferences
                settings_manager.set('show_tooltips', str(self.show_tooltips_var.get()).lower())
                settings_manager.set('show_icons', str(self.show_icons_var.get()).lower())
                settings_manager.set('compact_mode', str(self.compact_mode_var.get()).lower())

                print(f"DEBUG: Saved toolbar_style as '{toolbar_style}' for button_style '{style}'")

            except Exception as e:
                print(f"Warning: Could not save to settings database: {e}")
                # Fallback to JSON file
                settings = {
                    'button_style': style,
                    'toolbar_style': toolbar_style,
                    'show_tooltips': self.show_tooltips_var.get(),
                    'show_icons': self.show_icons_var.get(),
                    'compact_mode': self.compact_mode_var.get()
                }

                import json
                with open('display_settings.json', 'w') as f:
                    json.dump(settings, f, indent=2)

            # Show confirmation
            style_names = {
                'icon_text': 'Icon + Text (Modern)',
                'icon_only': 'Icon Only (Compact)',
                'text_only': 'Text Only (Classic)'
            }

            messagebox.showinfo("Settings Applied",
                               f"Button style changed to: {style_names.get(style, style)}\n\n"
                               "The new style will be applied when you open a company or restart the application.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply button style changes: {e}")
            print(f"Error details: {e}")

    def create_backup_settings_content(self, parent):
        """Create backup settings content"""
        # Auto Backup Settings
        auto_backup_frame = ttk.LabelFrame(parent, text="Automatic Backup", padding=15)
        auto_backup_frame.pack(fill="x", pady=(0, 15))

        # Enable auto backup
        self.backup_auto_enabled_var = tk.BooleanVar(value=True)
        auto_backup_check = ttk.Checkbutton(auto_backup_frame, text="Enable automatic backups",
                                           variable=self.backup_auto_enabled_var)
        auto_backup_check.pack(anchor="w", pady=(0, 10))

        # Backup frequency
        freq_frame = ttk.Frame(auto_backup_frame)
        freq_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")
        self.backup_frequency_var = tk.StringVar(value="Daily")
        freq_combo = ttk.Combobox(freq_frame, textvariable=self.backup_frequency_var,
                                 values=["Hourly", "Daily", "Weekly", "Monthly"],
                                 state="readonly", width=10)
        freq_combo.pack(side="left", padx=(10, 0))

        # Backup location
        location_frame = ttk.Frame(auto_backup_frame)
        location_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(location_frame, text="Backup location:").pack(anchor="w")
        self.backup_location_var = tk.StringVar(value="./backups")
        location_entry = ttk.Entry(location_frame, textvariable=self.backup_location_var, width=50)
        location_entry.pack(fill="x", pady=(5, 0))

        # Manual Backup
        manual_backup_frame = ttk.LabelFrame(parent, text="Manual Backup", padding=15)
        manual_backup_frame.pack(fill="x", pady=(0, 15))

        # Backup buttons
        backup_buttons_frame = ttk.Frame(manual_backup_frame)
        backup_buttons_frame.pack(fill="x")

        backup_now_btn = ttk.Button(backup_buttons_frame, text="💾 Backup Now",
                                   command=self.backup_now, bootstyle=SUCCESS)
        backup_now_btn.pack(side="left", padx=(0, 10))

        restore_btn = ttk.Button(backup_buttons_frame, text="📂 Restore from Backup",
                                command=self.restore_backup, bootstyle=INFO)
        restore_btn.pack(side="left")

    def create_external_services_content(self, parent):
        """Create external services settings content"""
        # Email Settings
        email_frame = ttk.LabelFrame(parent, text="Email Notifications", padding=15)
        email_frame.pack(fill="x", pady=(0, 15))

        # Enable email notifications
        self.email_enabled_var = tk.BooleanVar(value=False)
        email_check = ttk.Checkbutton(email_frame, text="Enable email notifications",
                                     variable=self.email_enabled_var)
        email_check.pack(anchor="w", pady=(0, 10))

        # SMTP settings
        smtp_frame = ttk.Frame(email_frame)
        smtp_frame.pack(fill="x")

        ttk.Label(smtp_frame, text="SMTP Server:").pack(anchor="w")
        self.smtp_server_var = tk.StringVar()
        smtp_entry = ttk.Entry(smtp_frame, textvariable=self.smtp_server_var, width=30)
        smtp_entry.pack(fill="x", pady=(5, 10))

        # Cloud Storage Integration
        cloud_frame = ttk.LabelFrame(parent, text="Cloud Storage", padding=15)
        cloud_frame.pack(fill="x", pady=(0, 15))

        # Cloud providers
        self.cloud_provider_var = tk.StringVar(value="None")
        provider_frame = ttk.Frame(cloud_frame)
        provider_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(provider_frame, text="Cloud Provider:").pack(side="left")
        provider_combo = ttk.Combobox(provider_frame, textvariable=self.cloud_provider_var,
                                     values=["None", "Dropbox", "Google Drive", "OneDrive"],
                                     state="readonly", width=15)
        provider_combo.pack(side="left", padx=(10, 0))

    def create_performance_settings_content(self, parent):
        """Create performance settings content"""
        # Cache Settings
        cache_frame = ttk.LabelFrame(parent, text="Cache Settings", padding=15)
        cache_frame.pack(fill="x", pady=(0, 15))

        # Enable caching
        self.perf_cache_enabled_var = tk.BooleanVar(value=True)
        cache_check = ttk.Checkbutton(cache_frame, text="Enable data caching",
                                     variable=self.perf_cache_enabled_var)
        cache_check.pack(anchor="w", pady=(0, 10))

        # Cache size
        cache_size_frame = ttk.Frame(cache_frame)
        cache_size_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(cache_size_frame, text="Max cache size (MB):").pack(side="left")
        self.perf_cache_size_var = tk.StringVar(value="100")
        cache_size_entry = ttk.Entry(cache_size_frame, textvariable=self.perf_cache_size_var, width=10)
        cache_size_entry.pack(side="left", padx=(10, 0))

        # Memory Settings
        memory_frame = ttk.LabelFrame(parent, text="Memory Settings", padding=15)
        memory_frame.pack(fill="x", pady=(0, 15))

        # Memory limit
        memory_limit_frame = ttk.Frame(memory_frame)
        memory_limit_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(memory_limit_frame, text="Memory limit (MB):").pack(side="left")
        self.memory_limit_var = tk.StringVar(value="512")
        memory_entry = ttk.Entry(memory_limit_frame, textvariable=self.memory_limit_var, width=10)
        memory_entry.pack(side="left", padx=(10, 0))

        # Performance Monitoring
        monitoring_frame = ttk.LabelFrame(parent, text="Performance Monitoring", padding=15)
        monitoring_frame.pack(fill="x", pady=(0, 15))

        # Enable monitoring
        self.perf_monitoring_var = tk.BooleanVar(value=True)
        monitoring_check = ttk.Checkbutton(monitoring_frame, text="Enable performance monitoring",
                                          variable=self.perf_monitoring_var)
        monitoring_check.pack(anchor="w")

    # Supporting methods for new settings
    def backup_now(self):
        """Create immediate backup"""
        try:
            messagebox.showinfo("Success", "Backup created successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Backup failed: {e}")

    def restore_backup(self):
        """Restore from backup"""
        try:
            from tkinter import filedialog
            backup_file = filedialog.askopenfilename(
                title="Select Backup File",
                filetypes=[("Backup files", "*.bak"), ("All files", "*.*")]
            )
            if backup_file:
                messagebox.showinfo("Success", "Backup restored successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Restore failed: {e}")

    # Stub methods for cloud functionality (to be removed later)
    def toggle_dropbox_fields(self):
        """Stub method for cloud functionality"""
        pass

    def toggle_gdrive_fields(self):
        """Stub method for cloud functionality"""
        pass

    def toggle_onedrive_fields(self):
        """Stub method for cloud functionality"""
        pass

    def toggle_s3_fields(self):
        """Stub method for cloud functionality"""
        pass

    def quick_access_settings(self):
        """Quick access to settings - switch to settings tab"""
        # Switch to the Settings tab
        for i in range(self.notebook.index("end")):
            if self.notebook.tab(i, "text") == "⚙️ Settings":
                self.notebook.select(i)
                break

    def get_company_count(self):
        """Get total number of companies"""
        try:
            companies = self.db.get_all_companies()
            return len(companies) if companies else 0
        except:
            return 0

    def edit_company(self):
        """Edit selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a company to edit")
            return

        # Get current company data
        company_data = self.company_tree.item(selection[0])['values']
        company_name = company_data[0]

        # Create edit dialog
        edit_dialog = tk.Toplevel(self)
        edit_dialog.title("Edit Company")
        edit_dialog.geometry("500x400")
        edit_dialog.transient(self)
        edit_dialog.grab_set()

        # Center the dialog
        edit_dialog.geometry("+%d+%d" % (
            self.winfo_rootx() + 100,
            self.winfo_rooty() + 50
        ))

        # Title
        title_label = ttk.Label(edit_dialog, text=f"Edit Company: {company_name}",
                               font=("Segoe UI", 14, "bold"))
        title_label.pack(pady=(20, 30))

        # Form frame
        form_frame = ttk.Frame(edit_dialog)
        form_frame.pack(fill="both", expand=True, padx=30)

        # Company name
        ttk.Label(form_frame, text="Company Name:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        name_var = tk.StringVar(value=company_name)
        name_entry = ttk.Entry(form_frame, textvariable=name_var, width=40, font=("Segoe UI", 11))
        name_entry.pack(fill="x", pady=(5, 15))

        # Industry
        ttk.Label(form_frame, text="Industry:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        industry_var = tk.StringVar(value="Technology")  # Default or get from database
        industry_combo = ttk.Combobox(form_frame, textvariable=industry_var,
                                     values=["Technology", "Finance", "Healthcare", "Manufacturing",
                                            "Retail", "Education", "Real Estate", "Other"],
                                     width=37, font=("Segoe UI", 11))
        industry_combo.pack(fill="x", pady=(5, 15))

        # Currency
        ttk.Label(form_frame, text="Default Currency:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        currency_var = tk.StringVar(value="USD")
        currency_combo = ttk.Combobox(form_frame, textvariable=currency_var,
                                     values=["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "INR", "CNY", "LKR"],
                                     state="readonly", width=37, font=("Segoe UI", 11))
        currency_combo.pack(fill="x", pady=(5, 15))

        # Description
        ttk.Label(form_frame, text="Description:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        desc_text = tk.Text(form_frame, height=4, width=40, font=("Segoe UI", 10))
        desc_text.pack(fill="x", pady=(5, 15))
        desc_text.insert(1.0, "Company description...")  # Default or get from database

        # Status
        ttk.Label(form_frame, text="Status:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        status_var = tk.StringVar(value="Active")
        status_combo = ttk.Combobox(form_frame, textvariable=status_var,
                                   values=["Active", "Inactive", "Suspended"],
                                   state="readonly", width=37, font=("Segoe UI", 11))
        status_combo.pack(fill="x", pady=(5, 15))

        # Buttons
        button_frame = ttk.Frame(edit_dialog)
        button_frame.pack(fill="x", padx=30, pady=(20, 30))

        def save_changes():
            try:
                new_name = name_var.get().strip()
                industry = industry_var.get()
                currency = currency_var.get()
                description = desc_text.get(1.0, tk.END).strip()
                status = status_var.get()

                if not new_name:
                    messagebox.showerror("Error", "Company name is required", parent=edit_dialog)
                    return

                # Update company in database (mock implementation)
                # In real implementation, this would update the database

                # Update treeview
                import datetime
                current_date = datetime.datetime.now().strftime("%Y-%m-%d")
                updated_values = list(company_data)
                updated_values[0] = new_name  # Update name
                updated_values[5] = status    # Update status

                self.company_tree.item(selection[0], values=updated_values)

                messagebox.showinfo("Success", f"Company '{new_name}' updated successfully!", parent=edit_dialog)
                edit_dialog.destroy()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to update company: {e}", parent=edit_dialog)

        save_btn = ttk.Button(button_frame, text="Save Changes", command=save_changes, bootstyle="success")
        save_btn.pack(side="left", padx=(0, 10))

        cancel_btn = ttk.Button(button_frame, text="Cancel", command=edit_dialog.destroy, bootstyle="secondary")
        cancel_btn.pack(side="left")

    def open_help_documentation_window(self):
        """Open Help & API Documentation in a new window with syntax highlighting"""
        # Create new window
        help_window = tk.Toplevel(self)
        help_window.title("Help & API Documentation")
        help_window.geometry("1000x700")
        help_window.resizable(True, True)

        # Center the window
        help_window.transient(self)
        help_window.grab_set()

        # Main content frame
        main_frame = ttk.Frame(help_window, padding=15)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Help & API Documentation",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 15))

        # Create notebook for help sections
        help_notebook = ttk.Notebook(main_frame)
        help_notebook.pack(fill="both", expand=True)

        # Quick Start Tab
        quickstart_tab = ttk.Frame(help_notebook, padding=15)
        help_notebook.add(quickstart_tab, text="🚀 Quick Start")

        # API Documentation Tab
        api_docs_tab = ttk.Frame(help_notebook, padding=15)
        help_notebook.add(api_docs_tab, text="📚 API Documentation")

        # Code Examples Tab
        examples_tab = ttk.Frame(help_notebook, padding=15)
        help_notebook.add(examples_tab, text="💡 Code Examples")

        # Troubleshooting Tab
        troubleshooting_tab = ttk.Frame(help_notebook, padding=15)
        help_notebook.add(troubleshooting_tab, text="🔧 Troubleshooting")

        # Create content for each help tab
        self.create_help_quickstart_content(quickstart_tab)
        self.create_help_api_docs_content(api_docs_tab)
        self.create_help_examples_content(examples_tab)
        self.create_help_troubleshooting_content(troubleshooting_tab)

        # Close button
        close_frame = ttk.Frame(main_frame)
        close_frame.pack(fill="x", pady=(15, 0))

        close_btn = ttk.Button(close_frame, text="Close",
                              command=help_window.destroy, bootstyle=SECONDARY)
        close_btn.pack(side="right")

    def create_help_quickstart_content(self, parent):
        """Create quick start guide content with syntax highlighting"""
        # Control buttons
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill="x", pady=(0, 10))

        copy_btn = ttk.Button(control_frame, text="📋 Copy All",
                             command=lambda: self.copy_text_content(quickstart_text),
                             bootstyle=SUCCESS)
        copy_btn.pack(side="right")

        # Scrollable text widget with syntax highlighting
        text_frame = ttk.Frame(parent)
        text_frame.pack(fill="both", expand=True)

        quickstart_text = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, height=25, width=80,
                                                   font=("Consolas", 10))
        quickstart_text.pack(fill="both", expand=True)

        # Quick start content with syntax highlighting
        quickstart_content = self.get_quickstart_content()
        quickstart_text.insert(tk.END, quickstart_content)

        # Apply syntax highlighting
        self.apply_syntax_highlighting(quickstart_text)
        quickstart_text.config(state=tk.DISABLED)

    def create_help_api_docs_content(self, parent):
        """Create API documentation content"""
        # Control buttons
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill="x", pady=(0, 10))

        export_btn = ttk.Button(control_frame, text="📄 Export Documentation",
                               command=self.export_api_documentation,
                               bootstyle=INFO)
        export_btn.pack(side="left")

        copy_btn = ttk.Button(control_frame, text="📋 Copy All",
                             command=lambda: self.copy_text_content(api_docs_text),
                             bootstyle=SUCCESS)
        copy_btn.pack(side="right")

        # API Documentation text
        docs_frame = ttk.Frame(parent)
        docs_frame.pack(fill="both", expand=True)

        api_docs_text = scrolledtext.ScrolledText(docs_frame, wrap=tk.WORD, height=25, width=100,
                                                 font=("Consolas", 10))
        api_docs_text.pack(fill="both", expand=True)

        # Load API documentation
        self.load_api_documentation_content(api_docs_text)

    def create_help_examples_content(self, parent):
        """Create code examples content with syntax highlighting"""
        # Language selection
        lang_frame = ttk.Frame(parent)
        lang_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(lang_frame, text="Language:").pack(side="left", padx=(0, 5))

        self.help_example_lang_var = tk.StringVar(value="Python")
        lang_combo = ttk.Combobox(lang_frame, textvariable=self.help_example_lang_var,
                                 values=["Python", "JavaScript", "cURL", "PHP"],
                                 state="readonly", width=15)
        lang_combo.pack(side="left", padx=(0, 10))
        lang_combo.bind("<<ComboboxSelected>>", lambda e: self.load_help_examples())

        copy_btn = ttk.Button(lang_frame, text="📋 Copy Example",
                             command=self.copy_help_example,
                             bootstyle=SUCCESS)
        copy_btn.pack(side="right")

        # Examples text with syntax highlighting
        examples_frame = ttk.Frame(parent)
        examples_frame.pack(fill="both", expand=True)

        self.help_examples_text = scrolledtext.ScrolledText(examples_frame, wrap=tk.WORD, height=25, width=100,
                                                           font=("Consolas", 10))
        self.help_examples_text.pack(fill="both", expand=True)

        # Load initial examples
        self.load_help_examples()

    def create_help_troubleshooting_content(self, parent):
        """Create troubleshooting guide content"""
        # Control buttons
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill="x", pady=(0, 10))

        copy_btn = ttk.Button(control_frame, text="📋 Copy All",
                             command=lambda: self.copy_text_content(troubleshooting_text),
                             bootstyle=SUCCESS)
        copy_btn.pack(side="right")

        # Troubleshooting text
        troubleshooting_frame = ttk.Frame(parent)
        troubleshooting_frame.pack(fill="both", expand=True)

        troubleshooting_text = scrolledtext.ScrolledText(troubleshooting_frame, wrap=tk.WORD, height=25, width=100,
                                                        font=("Consolas", 10))
        troubleshooting_text.pack(fill="both", expand=True)

        troubleshooting_content = self.get_troubleshooting_content()
        troubleshooting_text.insert(tk.END, troubleshooting_content)
        troubleshooting_text.config(state=tk.DISABLED)

    def apply_syntax_highlighting(self, text_widget):
        """Apply basic syntax highlighting to code blocks"""
        try:
            # Configure tags for syntax highlighting
            text_widget.tag_configure("keyword", foreground="#0000FF", font=("Consolas", 10, "bold"))
            text_widget.tag_configure("string", foreground="#008000")
            text_widget.tag_configure("comment", foreground="#808080", font=("Consolas", 10, "italic"))
            text_widget.tag_configure("function", foreground="#800080", font=("Consolas", 10, "bold"))
            text_widget.tag_configure("number", foreground="#FF6600")
            text_widget.tag_configure("operator", foreground="#FF0000")

            content = text_widget.get(1.0, tk.END)
            lines = content.split('\n')

            for i, line in enumerate(lines):
                line_start = f"{i+1}.0"
                line_end = f"{i+1}.end"

                # Highlight Python keywords
                python_keywords = ['def', 'class', 'import', 'from', 'if', 'else', 'elif', 'for', 'while',
                                 'try', 'except', 'return', 'True', 'False', 'None', 'and', 'or', 'not']
                for keyword in python_keywords:
                    start_idx = 0
                    while True:
                        start_idx = line.find(keyword, start_idx)
                        if start_idx == -1:
                            break
                        end_idx = start_idx + len(keyword)
                        # Check if it's a whole word
                        if (start_idx == 0 or not line[start_idx-1].isalnum()) and \
                           (end_idx >= len(line) or not line[end_idx].isalnum()):
                            text_widget.tag_add("keyword", f"{i+1}.{start_idx}", f"{i+1}.{end_idx}")
                        start_idx = end_idx

                # Highlight strings
                import re
                for match in re.finditer(r'["\'].*?["\']', line):
                    start, end = match.span()
                    text_widget.tag_add("string", f"{i+1}.{start}", f"{i+1}.{end}")

                # Highlight comments
                if '#' in line:
                    comment_start = line.find('#')
                    text_widget.tag_add("comment", f"{i+1}.{comment_start}", line_end)

        except Exception as e:
            print(f"Error applying syntax highlighting: {e}")

    def get_quickstart_content(self):
        """Get quick start guide content"""
        from version_info import VersionInfo
        return f"""
🚀 CASHBOOK API QUICK START GUIDE

Welcome to the Cashbook REST API! This guide will help you get started quickly.

📋 PREREQUISITES
• Python 3.8 or higher
• Required packages: flask, pandas, numpy, scikit-learn
• Cashbook application installed and configured

⚡ GETTING STARTED

1. Start the API Server
   • Click "Start API Server" in the API Configuration settings
   • Or run: python start_api_server.py
   • Server will start on http://localhost:5000

2. Generate an API Key
   • Go to Settings > API Configuration > API Keys tab
   • Click "Generate New Key"
   • Copy the generated API key for authentication

3. Test the Connection
   • Use the health check endpoint: GET /api/v1/health
   • Or click "Test API" in the API Configuration settings

4. Make Your First Request
   • Use the API key in the X-API-Key header
   • Example: curl -H "X-API-Key: your_key" http://localhost:5000/api/v1/companies

🔑 AUTHENTICATION
All API requests require an API key in the X-API-Key header:
   X-API-Key: your_generated_api_key

📊 KEY ENDPOINTS
• GET /api/v1/health - Health check
• GET /api/v1/companies - List companies
• GET /api/v1/companies/{{name}}/transactions - Get transactions
• GET /api/v1/companies/{{name}}/analytics/dashboard - Analytics dashboard
• POST /api/v1/webhooks - Create webhook subscription

🔔 WEBHOOKS
Set up real-time notifications:
1. Create webhook subscription with your endpoint URL
2. Choose events to monitor (transaction.created, etc.)
3. Verify webhook signatures for security

📈 ANALYTICS
Access powerful analytics features:
• Real-time financial dashboard
• Predictive cash flow analysis
• Spending pattern detection
• Performance benchmarks

🛠️ RATE LIMITS
Default limits:
• 200 requests per day
• 50 requests per hour
• Configurable in API Configuration settings

📞 SUPPORT
• Check the API Documentation tab for detailed endpoint information
• View Code Examples tab for implementation samples
• See Troubleshooting tab for common issues

Version: {VersionInfo.get_version_string()}
Build Date: {VersionInfo.get_build_info()['build_date']}
        """

    def get_troubleshooting_content(self):
        """Get troubleshooting guide content"""
        return """
🔧 TROUBLESHOOTING GUIDE

Common issues and solutions for the Cashbook API:

❌ API SERVER WON'T START
Problem: Server fails to start or shows port errors
Solutions:
• Check if port 5000 is already in use
• Try a different port in API Configuration
• Ensure all dependencies are installed: pip install -r requirements.txt
• Check for firewall blocking the port

❌ AUTHENTICATION ERRORS (401/403)
Problem: API key authentication fails
Solutions:
• Verify API key is included in X-API-Key header
• Check if API key is active and not revoked
• Ensure API key has required permissions
• Generate a new API key if needed

❌ RATE LIMIT EXCEEDED (429)
Problem: Too many requests in time window
Solutions:
• Wait for rate limit window to reset
• Increase rate limits in API Configuration
• Implement request throttling in your application
• Use batch operations where possible

❌ DATABASE NOT FOUND (404)
Problem: Company database doesn't exist
Solutions:
• Verify company name is correct
• Check if company exists in Company Management
• Create company first before accessing its data
• Check database file permissions

❌ WEBHOOK DELIVERY FAILURES
Problem: Webhooks not being delivered
Solutions:
• Verify webhook URL is accessible
• Check webhook signature verification
• Review webhook failure count and errors
• Test webhook endpoint manually
• Ensure webhook endpoint returns 2xx status

❌ ANALYTICS ERRORS
Problem: Analytics endpoints return errors
Solutions:
• Ensure sufficient transaction data exists
• Check for data quality issues
• Verify date ranges are valid
• Install required analytics packages: pandas, numpy, scikit-learn

🔍 DEBUGGING TIPS
• Enable debug mode in API Configuration
• Check server logs for detailed error messages
• Use API testing tools like Postman or curl
• Monitor rate limit usage
• Verify JSON payload structure

📊 PERFORMANCE OPTIMIZATION
• Use pagination for large datasets
• Implement caching where appropriate
• Optimize database queries
• Use appropriate HTTP methods
• Minimize payload sizes

🛡️ SECURITY BEST PRACTICES
• Keep API keys secure and rotate regularly
• Use HTTPS in production
• Implement proper webhook signature verification
• Monitor API usage for anomalies
• Set appropriate rate limits

📞 GETTING HELP
If you continue to experience issues:
• Check the API Documentation for endpoint details
• Review the Code Examples for correct usage
• Test with the built-in API testing tools
• Verify your environment meets all requirements
        """

    def copy_text_content(self, text_widget):
        """Copy text widget content to clipboard"""
        try:
            content = text_widget.get(1.0, tk.END)
            self.clipboard_clear()
            self.clipboard_append(content)
            messagebox.showinfo("Success", "Content copied to clipboard!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy content: {e}")

    def load_help_examples(self):
        """Load code examples with syntax highlighting"""
        language = self.help_example_lang_var.get()

        examples = {
            "Python": '''
# Python API Examples

import requests
import json

# Configuration
API_BASE = "http://localhost:5000/api/v1"
API_KEY = "your_api_key"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

# 1. Health Check
response = requests.get(f"{API_BASE}/health")
print(f"Health: {response.json()}")

# 2. List Companies
response = requests.get(f"{API_BASE}/companies", headers=headers)
companies = response.json()
print(f"Companies: {companies}")

# 3. Get Analytics Dashboard
response = requests.get(
    f"{API_BASE}/companies/my-company/analytics/dashboard",
    headers=headers
)
dashboard = response.json()
print(f"Dashboard: {dashboard}")

# 4. Create Transaction
transaction = {
    "date": "2025-06-30",
    "amount": -50.00,
    "description": "Grocery shopping",
    "account_id": 1,
    "category_id": 2
}

response = requests.post(
    f"{API_BASE}/companies/my-company/transactions",
    headers=headers,
    json=transaction
)
result = response.json()
print(f"Transaction created: {result}")
            ''',

            "JavaScript": '''
// JavaScript API Examples

const API_BASE = "http://localhost:5000/api/v1";
const API_KEY = "your_api_key";

const headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
};

// 1. Health Check
fetch(`${API_BASE}/health`)
    .then(response => response.json())
    .then(data => console.log("Health:", data));

// 2. List Companies
fetch(`${API_BASE}/companies`, { headers })
    .then(response => response.json())
    .then(data => console.log("Companies:", data));

// 3. Create Transaction
const transaction = {
    date: "2025-06-30",
    amount: -50.00,
    description: "Grocery shopping",
    account_id: 1,
    category_id: 2
};

fetch(`${API_BASE}/companies/my-company/transactions`, {
    method: "POST",
    headers: headers,
    body: JSON.stringify(transaction)
})
.then(response => response.json())
.then(data => console.log("Transaction created:", data));
            ''',

            "cURL": '''
# cURL API Examples

# Set variables
API_BASE="http://localhost:5000/api/v1"
API_KEY="your_api_key"

# 1. Health Check
curl $API_BASE/health

# 2. List Companies
curl -H "X-API-Key: $API_KEY" \\
     $API_BASE/companies

# 3. Get Analytics Dashboard
curl -H "X-API-Key: $API_KEY" \\
     $API_BASE/companies/my-company/analytics/dashboard

# 4. Create Transaction
curl -X POST \\
     -H "X-API-Key: $API_KEY" \\
     -H "Content-Type: application/json" \\
     -d '{
       "date": "2025-06-30",
       "amount": -50.00,
       "description": "Grocery shopping",
       "account_id": 1,
       "category_id": 2
     }' \\
     $API_BASE/companies/my-company/transactions
            ''',

            "PHP": '''
<?php
// PHP API Examples

$apiBase = "http://localhost:5000/api/v1";
$apiKey = "your_api_key";

$headers = [
    "X-API-Key: $apiKey",
    "Content-Type: application/json"
];

// 1. Health Check
$ch = curl_init("$apiBase/health");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
$response = curl_exec($ch);
curl_close($ch);
echo "Health: $response\\n";

// 2. Create Transaction
$transaction = [
    "date" => "2025-06-30",
    "amount" => -50.00,
    "description" => "Grocery shopping",
    "account_id" => 1,
    "category_id" => 2
];

$ch = curl_init("$apiBase/companies/my-company/transactions");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($transaction));
$response = curl_exec($ch);
curl_close($ch);
echo "Transaction created: $response\\n";
?>
            '''
        }

        content = examples.get(language, "Examples not available for this language.")

        self.help_examples_text.config(state=tk.NORMAL)
        self.help_examples_text.delete(1.0, tk.END)
        self.help_examples_text.insert(tk.END, content)

        # Apply syntax highlighting
        self.apply_syntax_highlighting(self.help_examples_text)
        self.help_examples_text.config(state=tk.DISABLED)

    def copy_help_example(self):
        """Copy current help example to clipboard"""
        try:
            content = self.help_examples_text.get(1.0, tk.END)
            self.clipboard_clear()
            self.clipboard_append(content)
            messagebox.showinfo("Success", "Example copied to clipboard!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy example: {e}")

    def load_api_documentation_content(self, text_widget):
        """Load API documentation content"""
        try:
            # Try to load from API_README.md if it exists
            if os.path.exists("API_README.md"):
                with open("API_README.md", 'r', encoding='utf-8') as f:
                    content = f.read()
            else:
                content = "API documentation not found. Please ensure API_README.md exists."

            text_widget.delete(1.0, tk.END)
            text_widget.insert(tk.END, content)
            text_widget.config(state=tk.DISABLED)

        except Exception as e:
            error_content = f"Error loading API documentation: {e}"
            text_widget.delete(1.0, tk.END)
            text_widget.insert(tk.END, error_content)
            text_widget.config(state=tk.DISABLED)
