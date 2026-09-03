"""User management section mixin for AdminFrame."""
import csv
import hashlib
import os
import logging
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog, filedialog

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.application_settings import SettingsManager
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class UserManagementMixin:
    """User management methods extracted from AdminFrame."""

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
        summary_frame = ttk.Labelframe(self.content_frame, text="User Overview",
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
                                font=("TkDefaultFont", 16, "bold"), bootstyle="primary")
        value_label.pack()

        title_label = ttk.Label(stat_frame, text=title,
                                font=("TkDefaultFont", 9), bootstyle="secondary")
        title_label.pack()

    def create_user_actions(self):
        """Create user management actions"""
        actions_frame = ttk.Labelframe(self.content_frame, text="User Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        # Action buttons
        btn_frame = ttk.Frame(actions_frame)
        btn_frame.pack(fill="x")

        # Add user button with PNG icon
        add_icon = self.icon_manager.get_button_icon('add')
        if add_icon:
            add_btn = ttk.Button(btn_frame, text=" Add New User",
                                 image=add_icon, compound="left",
                                 command=self.show_add_user_wizard,
                                 bootstyle="success",
                                 width=15)
            add_btn.image = add_icon
        else:
            add_btn = ttk.Button(btn_frame, text="Add New User",
                                 command=self.show_add_user_wizard,
                                 bootstyle="success",
                                 width=15)
        add_btn.pack(side="left", padx=(0, 10), pady=5)

        # Import users button with PNG icon
        import_icon = self.icon_manager.get_button_icon('import')
        if import_icon:
            import_btn = ttk.Button(btn_frame, text=" Import Users",
                                    image=import_icon, compound="left",
                                    command=self.import_users,
                                    bootstyle="info-outline",
                                    width=13)
            import_btn.image = import_icon
        else:
            import_btn = ttk.Button(btn_frame, text="Import Users",
                                    command=self.import_users,
                                    bootstyle="info-outline",
                                    width=13)
        import_btn.pack(side="left", padx=(0, 10), pady=5)

        # Export users button with PNG icon
        export_icon = self.icon_manager.get_button_icon('export')
        if export_icon:
            export_btn = ttk.Button(btn_frame, text=" Export Users",
                                    image=export_icon, compound="left",
                                    command=self.export_users,
                                    bootstyle="secondary-outline",
                                    width=13)
            export_btn.image = export_icon
        else:
            export_btn = ttk.Button(btn_frame, text="Export Users",
                                    command=self.export_users,
                                    bootstyle="secondary-outline",
                                    width=13)
        export_btn.pack(side="left", padx=(0, 10), pady=5)

        # Manage Roles & Permission Matrix button
        matrix_btn = ttk.Button(
            btn_frame,
            text="Manage Roles & Matrix",
            command=self.manage_role_matrix,
            style="Primary.TButton",
            width=20
        )
        matrix_btn.pack(side="left", padx=(0, 10), pady=5)

        # Security Audit Log button
        audit_btn = ttk.Button(
            btn_frame,
            text="Security Audit Log",
            command=self.show_security_audit_log,
            style="Info.TButton",
            width=18
        )
        audit_btn.pack(side="left", pady=5)

    def manage_role_matrix(self):
        """Open the Role and Permission Matrix configuration dialog."""
        from view.admin.rbac_dialogs import RolePermissionMatrixDialog
        users_db = getattr(self.db, 'users_db', 'users.db')
        dialog = RolePermissionMatrixDialog(self, users_db)
        dialog.show()
        if dialog.result:
            self.load_users()

    def show_security_audit_log(self):
        """Open the Security Audit Log modal dialog."""
        from view.admin.rbac_dialogs import SecurityAuditDialog
        users_db = getattr(self.db, 'users_db', 'users.db')
        dialog = SecurityAuditDialog(self, users_db)
        dialog.show()

    def create_user_list(self):
        """Create user list with modern card-based interface"""
        list_frame = ttk.Labelframe(self.content_frame, text="User Accounts",
                                    padding=15)
        list_frame.pack(fill="both", expand=True)

        # Instructions for users
        instructions = ttk.Label(list_frame,
                                 text="Double-click on a user to edit - Right-click for more options",
                                 font=("TkDefaultFont", 9), bootstyle="secondary",
                                 wraplength=800)
        instructions.pack(pady=(0, 10), anchor="w")

        # Search bar to filter user cards by username
        search_bar = ttk.Frame(list_frame)
        search_bar.pack(fill="x", pady=(0, 10))

        ttk.Label(search_bar, text="Search Users:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))
        self.user_search_var = tk.StringVar()
        user_search_entry = ttk.Entry(search_bar, textvariable=self.user_search_var, width=30)
        user_search_entry.pack(side="left")
        user_search_entry.bind("<KeyRelease>", lambda e: self._filter_user_cards())

        clear_user_search_btn = ttk.Button(
            search_bar, text="Clear", bootstyle="secondary-outline", width=6,
            command=lambda: (self.user_search_var.set(""), self._filter_user_cards())
        )
        clear_user_search_btn.pack(side="left", padx=(8, 0))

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
        # Update sidebar stats
        self.after(100, self.update_sidebar_stats)

        # Load the initial dashboard overview
        self.after(200, lambda: self.show_section("overview") if self.winfo_exists() else None)

    def update_sidebar_stats(self):
        """Update sidebar statistics"""
        try:
            user_count = self.get_user_count()
            company_count = self.get_company_count()
            self.stats_users.configure(text=str(user_count))
            self.stats_companies.configure(text=str(company_count))
        except Exception as e:
            self.stats_users.configure(text="--")
            self.stats_companies.configure(text="--")

    def get_user_count(self):
        """Get total number of users"""
        return self.db.get_user_count()

    def get_company_count(self):
        """Get total number of companies from registry"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()
            return len(companies)
        except Exception:
            # Fallback to file count method
            try:
                excluded_files = ['users.db', 'settings.db']
                db_files = [f for f in os.listdir() if f.endswith(
                    '.db') and f not in excluded_files and not f.startswith('test_')]
                return len(db_files)
            except Exception:
                return 0

    def get_admin_count(self):
        """Get number of admin users"""
        return self.db.get_admin_count()

    def get_storage_info(self):
        """Get storage information"""
        try:
            import shutil
            total, used, free = shutil.disk_usage(".")
            free_gb = free // (1024**3)
            return f"{free_gb} GB free"
        except Exception:
            return "Unknown"

    def get_active_user_count(self):
        """Get number of users active today from audit trail"""
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            with get_db_connection(self.db.users_db) as (conn, cursor):

                # Check if audit_trail table exists
                cursor.execute("""
                    SELECT name FROM sqlite_master
                    WHERE type='table' AND name='audit_trail'
                """)
                if not cursor.fetchone():
                    return 1  # At least current user is active

                # Count distinct users who logged in today
                cursor.execute("""
                    SELECT COUNT(DISTINCT user_id) FROM audit_trail
                    WHERE action = 'LOGIN' AND date(timestamp) = ?
                """, (today,))
                result = cursor.fetchone()

                return result[0] if result and result[0] > 0 else 1

        except Exception as e:
            logger.error(f"Error getting active user count: {e}")
            return 1  # At least current user

    def load_users(self):
        """Load users into card-based interface"""
        # Use helper method to check widget validity
        if not self._is_widget_valid('user_frame'):
            if not self._ensure_section_initialized('users', 'user_frame'):
                return

        # Clear existing cards
        for widget in self.user_frame.winfo_children():
            widget.destroy()

        try:
            users = self.db.get_all_users()

            # Calculate optimal number of columns based on user count and available space
            user_count = len(users)
            if user_count <= 3:
                cols_per_row = user_count if user_count > 0 else 1
            elif user_count <= 6:
                cols_per_row = 3
            else:
                cols_per_row = 4

            # Configure grid for responsive cards
            for i in range(cols_per_row):
                self.user_frame.grid_columnconfigure(i, weight=1)

            row = 0
            col = 0

            for user in users:
                # Create user card — pass full user dict for status computation
                self.create_user_card(user['username'], user['role'], row, col,
                                      user_data=user)

                # Update grid position
                col += 1
                if col >= cols_per_row:
                    col = 0
                    row += 1

        except Exception as e:
            logger.exception("Failed to load users")

            messagebox.showerror("Error", "Could not load users. Please try again.")

    def _filter_user_cards(self):
        """Filter displayed user cards based on the user search entry."""
        query = getattr(self, 'user_search_var', None)
        query_text = query.get().strip().lower() if query else ""

        if not self._is_widget_valid('user_frame'):
            return

        try:
            users = self.db.get_all_users()
        except Exception:
            return

        # Filter users by username (case-insensitive substring match)
        if query_text:
            users = [u for u in users if query_text in u['username'].lower()]

        # Clear and redraw
        for widget in self.user_frame.winfo_children():
            widget.destroy()

        user_count = len(users)
        if user_count <= 3:
            cols_per_row = user_count if user_count > 0 else 1
        elif user_count <= 6:
            cols_per_row = 3
        else:
            cols_per_row = 4

        for i in range(cols_per_row):
            self.user_frame.grid_columnconfigure(i, weight=1)

        row = 0
        col = 0
        for user in users:
            self.create_user_card(user['username'], user['role'], row, col, user_data=user)
            col += 1
            if col >= cols_per_row:
                col = 0
                row += 1

        if not users:
            no_results = ttk.Label(self.user_frame, text="No users match the search.",
                                   font=("TkDefaultFont", 10), bootstyle="secondary")
            no_results.grid(row=0, column=0, pady=20)

    def _get_user_status_label(self, user_data):
        """Derive a human-readable status string from user data.

        Since the users table has no is_active column, all users present in the
        database are considered Enabled (they can log in).  We differentiate the
        built-in admin account from regular accounts for clarity.
        """
        username = user_data.get('username', '')
        role = user_data.get('role', '')
        if username.lower() == 'admin' and role.lower() in ('admin', 'administrator'):
            return "Active (System Admin)", "#1565C0"  # Blue for system admin
        return "Active", "#28a745"  # Green for regular active user

    def create_user_card(self, username, role, row, col, user_data=None):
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

        # User avatar — colored circle with initial letter (stable hash for consistent color)
        import hashlib
        avatar_colors = ['#0078D4', '#27AE60', '#E74C3C', '#8E44AD', '#F39C12', '#1ABC9C']
        _stable_hash = int(hashlib.md5(username.encode()).hexdigest(), 16)
        avatar_color = avatar_colors[_stable_hash % len(avatar_colors)]
        initial = username[0].upper() if username else "?"
        avatar_canvas = tk.Canvas(header_frame, width=40, height=40,
                                  highlightthickness=0, bg=self._get_theme_colors()['card'])
        avatar_canvas.pack(side="left")
        avatar_canvas.create_oval(2, 2, 38, 38, fill=avatar_color, outline=avatar_color)
        avatar_canvas.create_text(20, 20, text=initial, fill="white",
                                  font=("TkDefaultFont", 16, "bold"))

        # User info
        info_frame = ttk.Frame(header_frame)
        info_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))

        # Username
        username_label = ttk.Label(info_frame, text=username,
                                   font=("TkDefaultFont", 12, "bold"))
        username_label.pack(anchor="w")

        # Role
        role_color = "success" if role == "admin" else "primary"
        role_label = ttk.Label(info_frame, text=f"Role: {role.title()}",
                               font=("TkDefaultFont", 10), bootstyle=role_color)
        role_label.pack(anchor="w")

        # Status — computed from actual user data rather than hardcoded
        _udata = user_data if user_data is not None else {'username': username, 'role': role}
        status_text, status_color = self._get_user_status_label(_udata)
        status_label = ttk.Label(info_frame, text=f"Status: {status_text}",
                                 font=("TkDefaultFont", 9), foreground=status_color)
        status_label.pack(anchor="w")

        # Action buttons
        button_frame = ttk.Frame(card_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        edit_icon = self.icon_manager.get_text_icon('edit')
        delete_icon = self.icon_manager.get_text_icon('delete')
        refresh_icon = self.icon_manager.get_text_icon('refresh')

        # Edit button
        edit_btn = ttk.Button(button_frame, text=f"{edit_icon} Edit",
                              command=lambda: self.edit_user_by_name(username),
                              bootstyle="info-outline", width=8)
        edit_btn.pack(side="left", padx=(0, 5))

        # Delete button
        delete_btn = ttk.Button(button_frame, text=f"{delete_icon} Delete",
                                command=lambda: self.delete_user_by_name(username),
                                bootstyle="danger-outline", width=8)
        delete_btn.pack(side="left", padx=(0, 5))

        # Role button
        role_btn = ttk.Button(button_frame, text="Role",
                              command=lambda: self.change_user_role_by_name(username, role),
                              bootstyle="warning-outline", width=6)
        role_btn.pack(side="left", padx=(0, 5))

        # Perms button
        perm_btn = ttk.Button(button_frame, text="Perms",
                              command=lambda: self.manage_user_permissions_by_name(username),
                              bootstyle="success-outline", width=6)
        perm_btn.pack(side="left")

        # Bind double-click to edit
        card_frame.bind("<Double-Button-1>", lambda e: self.edit_user_by_name(username))

        # Bind right-click to context menu
        card_frame.bind("<Button-3>", lambda e: self.show_user_context_menu_by_name(e, username))

    def manage_user_permissions_by_name(self, username):
        """Open company permissions dialog for a user."""
        from view.admin.rbac_dialogs import UserPermissionGrantDialog
        users_db = getattr(self.db, 'users_db', 'users.db')
        dialog = UserPermissionGrantDialog(self, username, users_db)
        dialog.show()

    def edit_user_by_name(self, username):
        """Edit user by username"""
        from view.admin.dialogs import UserEditDialog
        dialog = UserEditDialog(self, self.db, username)
        dialog.show()

        if dialog.result:
            self.load_users()

    def delete_user_by_name(self, username):
        """Delete user by username"""

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Deletion",
                               f"Are you sure you want to delete user '{username}'?\n\nThis action cannot be undone."):
            try:
                # Find user ID by username
                users = self.db.get_all_users()
                user = next((u for u in users if u['username'] == username), None)
                if user:
                    self.db.delete_user(user['id'])
                    messagebox.showinfo("Success", f"User '{username}' deleted successfully!")
                    self.load_users()
                    self.update_sidebar_stats()
                else:
                    messagebox.showerror("Error", f"User '{username}' not found")
            except Exception as e:
                logger.exception("Failed to delete user")

                messagebox.showerror("Error", "Could not delete user. Please try again.")

    def change_user_role_by_name(self, username, current_role):
        """Change user role by username"""
        from view.admin.dialogs import UserRoleDialog
        dialog = UserRoleDialog(self, username, current_role)
        dialog.show()

        if dialog.result:
            self.load_users()

    def show_user_context_menu_by_name(self, event, username):
        """Show context menu for specific user"""
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Edit User", command=lambda: self.edit_user_by_name(username))
        context_menu.add_command(label="Manage Companies", command=lambda: self.edit_user_by_name(username))
        context_menu.add_command(label="Delete User", command=lambda: self.delete_user_by_name(username))
        context_menu.add_separator()
        context_menu.add_command(label="Reset Password", command=lambda: self.reset_user_password_by_name(username))

        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h

        # Show context menu
        try:
            context_menu.tk_popup(x, y)
        finally:
            context_menu.grab_release()

    def reset_user_password_by_name(self, username):
        """Reset user password by username with validation and confirmation"""
        new_password = simpledialog.askstring("Reset Password",
                                              f"Enter new password for user '{username}':\n"
                                              "(minimum 8 characters)",
                                              show='*')

        if new_password is None:
            # User cancelled
            return

        # Validate: not empty
        if not new_password.strip():
            messagebox.showerror("Invalid Password",
                                 "Password cannot be empty. Please enter a valid password.")
            return

        # Validate: minimum length
        _min_pw_len = SettingsManager().get_password_min_length()
        if len(new_password) < _min_pw_len:
            messagebox.showerror("Password Too Short",
                                 f"Password must be at least {_min_pw_len} characters long.\n"
                                 f"You entered {len(new_password)} character(s).")
            return

        # Confirm the new password
        confirm_password = simpledialog.askstring("Confirm Password",
                                                  f"Confirm new password for user '{username}':",
                                                  show='*')

        if confirm_password is None:
            # User cancelled confirmation
            return

        if new_password != confirm_password:
            messagebox.showerror("Password Mismatch",
                                 "The passwords you entered do not match. Password was not changed.")
            return

        # Final confirmation dialog before making the change
        confirmed = messagebox.askyesno(
            "Confirm Password Reset",
            f"Are you sure you want to reset the password for user '{username}'?\n\n"
            "This action cannot be undone."
        )
        if not confirmed:
            return

        try:
            users = self.db.get_all_users()
            user = next((u for u in users if u['username'] == username), None)
            if user:
                self.db.reset_user_password(user['id'], new_password)
                messagebox.showinfo("Success", f"Password reset successfully for user '{username}'!")
            else:
                messagebox.showerror("Error", f"User '{username}' not found")
        except Exception as e:
            logger.exception("Failed to reset password")

            messagebox.showerror("Error", "Could not reset password. Please try again.")

    # Quick action methods
    def quick_add_user(self):
        """Quick add user with simplified wizard"""
        self.show_section("users")
        self.after(100, self.show_add_user_wizard)

    def quick_add_company(self):
        """Quick add company"""
        self.show_section("companies")
        self.after(100, self.show_add_company_wizard)

    def quick_backup(self):
        """Quick backup — navigate to backup section and trigger backup immediately"""
        self.show_section("backup")
        self.after(100, self.backup_now)

    def show_add_user_wizard(self):
        """Show simplified user creation wizard"""
        from view.admin.dialogs import UserWizardDialog
        dialog = UserWizardDialog(self, self.db)
        dialog.show()

        if dialog.result:
            self.load_users()
            self.update_sidebar_stats()
            # Refresh overview stats if the overview section is currently shown
            if self.current_section == "overview":
                self._refresh_overview_stats()

    def import_users(self):
        """Import users from a CSV file.

        Expected CSV columns: username, role, password
        The password column is plain-text and will be hashed on import.
        """
        file_path = filedialog.askopenfilename(
            title="Import Users from CSV",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            parent=self
        )
        if not file_path:
            return

        try:
            imported = 0
            skipped = 0
            errors = []

            with open(file_path, newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                # Validate required columns
                required_cols = {'username', 'role', 'password'}
                if reader.fieldnames is None or not required_cols.issubset(
                        {c.strip().lower() for c in reader.fieldnames}):
                    messagebox.showerror(
                        "Import Error",
                        f"CSV must contain columns: {', '.join(sorted(required_cols))}\n"
                        f"Found: {reader.fieldnames}"
                    )
                    return

                for row_num, row in enumerate(reader, start=2):
                    username = row.get('username', '').strip()
                    role = row.get('role', '').strip()
                    password = row.get('password', '').strip()

                    if not username:
                        errors.append(f"Row {row_num}: username is empty \u2014 skipped")
                        skipped += 1
                        continue

                    _min_pw_len = SettingsManager().get_password_min_length()
                    if not password or len(password) < _min_pw_len:
                        errors.append(
                            f"Row {row_num}: password for '{username}' is empty or less "
                            f"than {_min_pw_len} characters \u2014 skipped"
                        )
                        skipped += 1
                        continue

                    avail_roles = self.db.get_available_roles() if hasattr(self.db, 'get_available_roles') else ["Admin", "Accountant", "Bookkeeper", "Auditor", "Client Viewer"]
                    matched_role = next((r for r in avail_roles if r.lower() == role.lower()), None)
                    if not matched_role:
                        matched_role = 'Client Viewer'  # Default role
                    role = matched_role

                    # Check for duplicate username
                    existing = self.db.get_all_users()
                    if any(u['username'].lower() == username.lower() for u in existing):
                        errors.append(f"Row {row_num}: user '{username}' already exists \u2014 skipped")
                        skipped += 1
                        continue

                    try:
                        self.db.add_user(username, password, role)
                        imported += 1
                    except Exception as e:
                        errors.append(f"Row {row_num}: failed to add '{username}' \u2014 {e}")
                        skipped += 1

            # Show summary
            summary = f"Import complete.\n\nImported: {imported} user(s)\nSkipped:  {skipped} user(s)"
            if errors:
                summary += "\n\nDetails:\n" + "\n".join(errors[:10])
                if len(errors) > 10:
                    summary += f"\n... and {len(errors) - 10} more"
            messagebox.showinfo("Import Users", summary)

            # Refresh user list by re-rendering the users section if currently visible
            if self.current_section == "users":
                self.show_section("overview")
                self.show_section("users")

        except Exception as e:
            logger.exception("Failed to import users")

            messagebox.showerror("Import Error", "Could not import users. Please try again.")

    def export_users(self):
        """Export all users to a CSV file."""
        file_path = filedialog.asksaveasfilename(
            title="Export Users to CSV",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="users_export.csv",
            parent=self
        )
        if not file_path:
            return

        try:
            users = self.db.get_all_users()
            if not users:
                messagebox.showinfo("Export Users", "No users to export.")
                return

            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['username', 'role']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for user in users:
                    writer.writerow({
                        'username': user.get('username', ''),
                        'role': user.get('role', ''),
                    })

            messagebox.showinfo(
                "Export Users",
                f"Exported {len(users)} user(s) to:\n{file_path}\n\n"
                "Note: Passwords are NOT included in the export for security reasons."
            )

        except Exception as e:
            logger.exception("Failed to export users")

            messagebox.showerror("Export Error", "Could not export users. Please try again.")
