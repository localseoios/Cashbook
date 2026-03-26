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
        """Create support resources section"""
        support_frame = ttk.Labelframe(self.content_frame, text="Support Resources",
                                       padding=15)
        support_frame.pack(fill="x", pady=(0, 20))

        # Support options
        support_grid = ttk.Frame(support_frame)
        support_grid.pack(fill="x")

        # Contact support button
        contact_btn = ttk.Button(support_grid, text="Contact Support",
                                 command=self.contact_support,
                                 bootstyle="success-outline", width=18)
        contact_btn.pack(side="left", padx=(0, 10))

        # Report bug button
        bug_btn = ttk.Button(support_grid, text="Report Bug",
                             command=self.report_bug,
                             bootstyle="warning-outline", width=15)
        bug_btn.pack(side="left", padx=(0, 10))

        # Feature request button
        feature_btn = ttk.Button(support_grid, text="Request Feature",
                                 command=self.request_feature,
                                 bootstyle="info-outline", width=18)
        feature_btn.pack(side="left")

        add_tooltip(contact_btn, "Get help from our support team")
        add_tooltip(bug_btn, "Report a bug or issue")
        add_tooltip(feature_btn, "Suggest a new feature")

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
        """Open the Help Center to the getting started guide."""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="getting_started")
        except Exception:
            logger.exception("Failed to open Help Center for user guide")
            messagebox.showinfo(
                "User Guide",
                "Could not open the Help Center.\n\n"
                "Try accessing help from the Help menu in the main toolbar."
            )

    def open_admin_guide(self):
        """Open the Help Center to the admin guide."""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="admin")
        except Exception:
            logger.exception("Failed to open Help Center for admin guide")
            messagebox.showinfo(
                "Admin Guide",
                "Could not open the Help Center.\n\n"
                "Try accessing help from the Help menu in the main toolbar."
            )

    def open_faq(self):
        """Open the Help Center to the FAQ section."""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="faq_getting_started")
        except Exception:
            logger.exception("Failed to open Help Center for FAQ")
            messagebox.showinfo(
                "FAQ",
                "Could not open the Help Center.\n\n"
                "Try accessing help from the Help menu in the main toolbar."
            )

    def contact_support(self):
        """Show support contact information."""
        messagebox.showinfo(
            "Contact Support",
            "For technical support or general enquiries:\n\n"
            "  Email:  support@cashbook.app\n\n"
            "When contacting support, please include:\n"
            "  - A description of the issue\n"
            "  - Steps to reproduce the problem\n"
            "  - Your application version (see System Information below)\n"
            "  - Any error messages you received\n\n"
            "You can also export your system logs from the System Information\n"
            "section and attach them to your support request."
        )

    def report_bug(self):
        """Show bug reporting instructions."""
        messagebox.showinfo(
            "Report A Bug",
            "To report a bug, please gather the following information:\n\n"
            "  1. What you were doing when the issue occurred\n"
            "  2. What you expected to happen\n"
            "  3. What actually happened (include any error messages)\n"
            "  4. Steps to reproduce the problem\n\n"
            "Then send the details to:\n\n"
            "  Email:  bugs@cashbook.app\n\n"
            "Tip: Use 'Export System Logs' in System Information to attach\n"
            "diagnostic data that will help us investigate faster."
        )

    def request_feature(self):
        """Show feature request instructions."""
        messagebox.showinfo(
            "Request A Feature",
            "We welcome your ideas for improving Cashbook!\n\n"
            "To submit a feature request, please describe:\n\n"
            "  1. The problem or workflow you want to improve\n"
            "  2. How you envision the feature working\n"
            "  3. How often you would use it\n\n"
            "Send your suggestion to:\n\n"
            "  Email:  features@cashbook.app\n\n"
            "All requests are reviewed and prioritised based on user demand\n"
            "and development feasibility."
        )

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
