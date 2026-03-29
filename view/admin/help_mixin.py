"""Help & support section mixin for AdminFrame."""
import logging
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext, filedialog

import ttkbootstrap as ttk

from utils.db_utils import get_db_connection
from utils.tooltip_utils import add_tooltip

logger = logging.getLogger(__name__)


class HelpMixin:
    """Help and support methods extracted from AdminFrame."""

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
        help_frame = ttk.Labelframe(self.content_frame, text="Quick Help",
                                    padding=15)
        help_frame.pack(fill="x", pady=(0, 20))

        # Help topics grid
        help_grid = ttk.Frame(help_frame)
        help_grid.pack(fill="x")

        # Configure grid
        for i in range(3):
            help_grid.grid_columnconfigure(i, weight=1)

        # Common help topics
        self.create_help_card(help_grid, "User Management",
                              "Learn how to add, edit, and manage user accounts",
                              lambda: self.show_help_topic("users"), 0, 0)

        self.create_help_card(help_grid, "Company Setup",
                              "Step-by-step guide to create and configure companies",
                              lambda: self.show_help_topic("companies"), 0, 1)

        self.create_help_card(help_grid, "Data Backup",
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
                               font=("TkDefaultFont", 9), bootstyle="secondary",
                               wraplength=150)
        desc_label.pack(pady=(0, 10))

        add_tooltip(help_btn, description)

    def create_documentation(self):
        """Create documentation section"""
        docs_frame = ttk.Labelframe(self.content_frame, text="Documentation",
                                    padding=15)
        docs_frame.pack(fill="x", pady=(0, 20))

        # Documentation links
        docs_grid = ttk.Frame(docs_frame)
        docs_grid.pack(fill="x")

        # User guide button
        user_guide_btn = ttk.Button(docs_grid, text="User Guide",
                                    command=self.open_user_guide,
                                    bootstyle="primary-outline", width=15)
        user_guide_btn.pack(side="left", padx=(0, 10))

        # Admin guide button
        admin_guide_btn = ttk.Button(docs_grid, text="Admin Guide",
                                     command=self.open_admin_guide,
                                     bootstyle="secondary-outline", width=15)
        admin_guide_btn.pack(side="left", padx=(0, 10))

        # FAQ button
        faq_btn = ttk.Button(docs_grid, text="FAQ",
                             command=self.open_faq,
                             bootstyle="info-outline", width=15)
        faq_btn.pack(side="left")

        add_tooltip(user_guide_btn, "Complete user guide and manual")
        add_tooltip(admin_guide_btn, "Administrator's guide and best practices")
        add_tooltip(faq_btn, "Frequently asked questions")

    def create_support_resources(self):
        """Create support resources section with bug reporting form."""
        support_frame = ttk.Labelframe(self.content_frame, text="Report Bug / Request Feature",
                                       padding=15)
        support_frame.pack(fill="x", pady=(0, 20))

        # Type selector
        type_frame = ttk.Frame(support_frame)
        type_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(type_frame, text="Type:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 10))
        self._report_type_var = tk.StringVar(value="Bug Report")
        for label in ("Bug Report", "Feature Request"):
            ttk.Radiobutton(type_frame, text=label, variable=self._report_type_var,
                            value=label).pack(side="left", padx=(0, 15))

        # Title
        ttk.Label(support_frame, text="Title:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self._report_title_var = tk.StringVar()
        ttk.Entry(support_frame, textvariable=self._report_title_var, width=70).pack(fill="x", pady=(2, 8))

        # Description
        ttk.Label(support_frame, text="Description:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self._report_desc_text = scrolledtext.ScrolledText(support_frame, wrap=tk.WORD,
                                                            font=("TkDefaultFont", 10),
                                                            height=5, width=70)
        self._report_desc_text.pack(fill="x", pady=(2, 8))

        # Steps to reproduce (for bugs)
        ttk.Label(support_frame, text="Steps to Reproduce (optional):",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self._report_steps_text = scrolledtext.ScrolledText(support_frame, wrap=tk.WORD,
                                                             font=("TkDefaultFont", 10),
                                                             height=3, width=70)
        self._report_steps_text.pack(fill="x", pady=(2, 8))

        # System info (auto-filled, read-only)
        sys_info = self._get_system_info_string()
        ttk.Label(support_frame, text="System Info (auto-filled):",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self._report_sysinfo_text = scrolledtext.ScrolledText(support_frame, wrap=tk.WORD,
                                                               font=("TkDefaultFont", 9),
                                                               height=3, width=70)
        self._report_sysinfo_text.pack(fill="x", pady=(2, 8))
        self._report_sysinfo_text.insert("1.0", sys_info)
        self._report_sysinfo_text.configure(state="disabled")

        # Action buttons
        btn_frame = ttk.Frame(support_frame)
        btn_frame.pack(fill="x", pady=(5, 0))

        submit_btn = ttk.Button(btn_frame, text="Submit (opens GitHub)",
                                command=self._submit_report,
                                bootstyle="success", width=25)
        submit_btn.pack(side="left", padx=(0, 10))

        repo_btn = ttk.Button(btn_frame, text="View Project on GitHub",
                               command=self._open_repo_url,
                               bootstyle="info-outline", width=22)
        repo_btn.pack(side="left")

        add_tooltip(submit_btn, "Opens a pre-filled GitHub Issue in your browser")
        add_tooltip(repo_btn, "Open the project repository in your browser")

    def create_system_info(self):
        """Create system information section"""
        info_frame = ttk.Labelframe(self.content_frame, text="System Information",
                                    padding=15)
        info_frame.pack(fill="x")

        # System info grid
        info_grid = ttk.Frame(info_frame)
        info_grid.pack(fill="x")

        # Get version info
        try:
            from version_info import VersionInfo
            app_version = f"{VersionInfo.get_version_string()} ({VersionInfo.get_build_info()['build_date']})"
        except Exception:
            app_version = "2.5.0"

        # Version information
        version_frame = ttk.Frame(info_grid)
        version_frame.pack(fill="x", pady=2)

        ttk.Label(version_frame, text="Application Version:",
                  font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(version_frame, text=app_version).pack(side="right")

        # Database version
        db_frame = ttk.Frame(info_grid)
        db_frame.pack(fill="x", pady=2)

        ttk.Label(db_frame, text="Database Version:",
                  font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(db_frame, text="SQLite 3.x").pack(side="right")

        # Python version
        python_frame = ttk.Frame(info_grid)
        python_frame.pack(fill="x", pady=2)

        ttk.Label(python_frame, text="Python Version:",
                  font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(python_frame, text=f"{sys.version.split()[0]}").pack(side="right")

        # Export logs button
        export_logs_frame = ttk.Frame(info_frame)
        export_logs_frame.pack(fill="x", pady=(15, 0))

        export_logs_btn = ttk.Button(export_logs_frame, text="Export System Logs",
                                     command=self.export_system_logs,
                                     bootstyle="secondary-outline", width=20)
        export_logs_btn.pack()
        add_tooltip(export_logs_btn, "Export system logs for troubleshooting")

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

        help_dialog.transient(self)
        help_dialog.grab_set()

        def _close_help():
            self.focus_set()
            help_dialog.destroy()

        help_dialog.protocol("WM_DELETE_WINDOW", _close_help)
        help_dialog.bind("<Escape>", lambda e: _close_help())

        # Main frame
        main_frame = ttk.Frame(help_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=title,
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 15))

        # Help content
        help_text = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD,
                                              font=("TkDefaultFont", 11),
                                              height=18, width=60)
        help_text.pack(fill="both", expand=True, pady=(0, 15))
        help_text.insert("1.0", content)
        help_text.configure(state="disabled")

        # Close button
        close_btn = ttk.Button(main_frame, text="Close",
                               command=_close_help,
                               bootstyle="primary")
        close_btn.pack(pady=(0, 0))

    def open_user_guide(self):
        """Open user guide"""
        guide_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Docs', 'QUICK_START.txt')
        if os.path.exists(guide_path):
            import subprocess
            try:
                if sys.platform == 'darwin':
                    subprocess.Popen(['open', guide_path])
                elif sys.platform == 'win32':
                    os.startfile(guide_path)
                else:
                    subprocess.Popen(['xdg-open', guide_path])
            except Exception:
                messagebox.showinfo("User Guide", f"Guide available at:\n{guide_path}")
        else:
            messagebox.showinfo("User Guide", "User guide is not yet available.\nCheck the Docs folder for documentation.")

    def open_admin_guide(self):
        """Open admin guide"""
        messagebox.showinfo("Admin Guide", "Administrator guide is not yet available.\nCheck the Docs folder for documentation.")

    def open_faq(self):
        """Open FAQ"""
        messagebox.showinfo("FAQ", "FAQ is not yet available.\nCheck the Docs folder for documentation.")

    # GitHub repository URL for issue reporting
    _GITHUB_REPO_URL = "https://github.com/AkashKarna662/Cashbook"

    def _get_system_info_string(self):
        """Build system info string for bug reports."""
        import platform
        try:
            from version_info import VersionInfo
            app_ver = VersionInfo.get_version_string()
        except Exception:
            app_ver = "unknown"
        return (
            f"App Version: {app_ver}\n"
            f"OS: {platform.system()} {platform.release()} ({platform.machine()})\n"
            f"Python: {sys.version.split()[0]}"
        )

    def _submit_report(self):
        """Build a pre-filled GitHub Issue URL and open in browser."""
        import urllib.parse
        import webbrowser

        title = self._report_title_var.get().strip()
        if not title:
            messagebox.showwarning("Missing Title", "Please enter a title for your report.")
            return

        report_type = self._report_type_var.get()
        description = self._report_desc_text.get("1.0", "end-1c").strip()
        steps = self._report_steps_text.get("1.0", "end-1c").strip()
        sys_info = self._get_system_info_string()

        # Build issue body
        body_parts = []
        if report_type == "Bug Report":
            body_parts.append("## Bug Report\n")
        else:
            body_parts.append("## Feature Request\n")

        if description:
            body_parts.append(f"### Description\n{description}\n")
        if steps:
            body_parts.append(f"### Steps to Reproduce\n{steps}\n")
        body_parts.append(f"### System Information\n```\n{sys_info}\n```")

        body = "\n".join(body_parts)

        # Build GitHub new issue URL
        labels = "bug" if report_type == "Bug Report" else "enhancement"
        params = urllib.parse.urlencode({
            "title": title,
            "body": body,
            "labels": labels,
        })
        url = f"{self._GITHUB_REPO_URL}/issues/new?{params}"

        try:
            webbrowser.open(url)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open browser:\n{e}")

    def _open_repo_url(self):
        """Open the GitHub repository URL."""
        import webbrowser
        try:
            webbrowser.open(self._GITHUB_REPO_URL)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open browser:\n{e}")

    def contact_support(self):
        """Open project repository."""
        self._open_repo_url()

    def report_bug(self):
        """Focus the bug report form."""
        self._report_type_var.set("Bug Report")
        self._report_title_var.set("")

    def request_feature(self):
        """Focus the feature request form."""
        self._report_type_var.set("Feature Request")
        self._report_title_var.set("")

    def export_system_logs(self):
        """Export system logs to a file"""
        filename = filedialog.asksaveasfilename(
            title="Export System Logs",
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")]
        )

        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Cashbook System Log Export\n")
                    f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"{'=' * 60}\n\n")
                    # Export recent activity from users.db
                    if hasattr(self, 'db') and self.db:
                        try:
                            with get_db_connection(self.db.users_db, timeout=30) as (conn, cursor):
                                cursor.execute("""
                                    SELECT timestamp, username, action, details
                                    FROM activity_log
                                    ORDER BY timestamp DESC
                                    LIMIT 500
                                """)
                                for row in cursor.fetchall():
                                    f.write(f"[{row[0]}] {row[1]} - {row[2]}: {row[3]}\n")
                        except Exception as e:
                            f.write(f"Could not read activity log: {e}\n")
                    else:
                        f.write("No database connection available for log export.\n")
                messagebox.showinfo("Export Complete", f"System logs exported to {filename}")
            except Exception as e:
                logger.exception("Failed to export logs")

                messagebox.showerror("Export Failed", "Could not export logs. Please try again.")

    # Utility methods
    def confirm_logout(self):
        """Confirm logout with user"""
        if messagebox.askyesno("Confirm Logout", "Are you sure you want to logout?"):
            self.logout_callback()

    def refresh_currency_list(self):
        """Refresh the currency dropdown list"""
        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()

            # Get all active currencies
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            # Update combobox values
            self.currency_combo['values'] = currency_choices

            # Match current currency_var value to a formatted choice
            current = self.currency_var.get()
            # Extract code if already formatted (e.g. "NZD - ...")
            current_code = current.split(' - ')[0].strip() if current else 'NZD'
            for choice in currency_choices:
                if choice.startswith(current_code):
                    self.currency_var.set(choice)
                    break

            # Update status
            self.currency_status_label.config(text=f"{len(currencies)} currencies available")

        except Exception as e:
            self.currency_status_label.config(text=f"Error loading currencies: {str(e)}")

    def open_currency_management(self):
        """Open currency management dialog"""
        try:
            dialog = CurrencyManagementDialog(self)
            dialog.show()

            # Refresh currency list after dialog closes
            self.refresh_currency_list()

        except Exception as e:
            logger.exception("Failed to open currency management")

            messagebox.showerror("Error", "Could not open currency management. Please try again.")


# Late import to avoid circular dependencies — CurrencyManagementDialog is defined in dialogs.py
try:
    from view.admin.dialogs import CurrencyManagementDialog
except ImportError:
    pass
