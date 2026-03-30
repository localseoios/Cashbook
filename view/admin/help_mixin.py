"""Help & support section mixin for AdminFrame."""
import logging
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext, filedialog

import ttkbootstrap as ttk

from utils.db_utils import get_db_connection
from utils.help_content import HelpContent
from utils.help_dialogs import HelpDialog, HelpCenter
from utils.help_system import help_manager
from utils.tooltip_utils import add_tooltip

logger = logging.getLogger(__name__)


class HelpMixin:
    """Help and support methods extracted from AdminFrame."""

    def create_help_support(self):
        """Create help and support interface with admin-relevant content."""
        colors = self._get_theme_colors()

        # === Action buttons row ===
        actions_frame = ttk.Frame(self.content_frame)
        actions_frame.pack(fill="x", pady=(0, 16))

        for i in range(4):
            actions_frame.grid_columnconfigure(i, weight=1, uniform="helpact")

        ttk.Button(
            actions_frame, text="Help Center",
            command=self._open_help_center,
            bootstyle="success", cursor="hand2",
        ).grid(row=0, column=0, padx=4, pady=4, sticky="ew", ipady=8)

        ttk.Button(
            actions_frame, text="Keyboard Shortcuts",
            command=lambda: HelpDialog.show_keyboard_shortcuts(),
            bootstyle="info", cursor="hand2",
        ).grid(row=0, column=1, padx=4, pady=4, sticky="ew", ipady=8)

        ttk.Button(
            actions_frame, text="Report a Bug",
            command=self._show_bug_report_dialog,
            bootstyle="warning-outline", cursor="hand2",
        ).grid(row=0, column=2, padx=4, pady=4, sticky="ew", ipady=8)

        ttk.Button(
            actions_frame, text="View on GitHub",
            command=self._open_repo_url,
            bootstyle="secondary-outline", cursor="hand2",
        ).grid(row=0, column=3, padx=4, pady=4, sticky="ew", ipady=8)

        # === Admin Help Topics (genuinely useful for admin users) ===
        admin_frame = ttk.Labelframe(self.content_frame, text="Admin Guide",
                                     padding=12)
        admin_frame.pack(fill="x", pady=(0, 16))

        admin_grid = ttk.Frame(admin_frame)
        admin_grid.pack(fill="x")

        for i in range(5):
            admin_grid.grid_columnconfigure(i, weight=1, uniform="admintopic")

        admin_topics = [
            ("User Management", "user_management",
             "Create users, assign roles and company permissions"),
            ("Company Setup", "company_setup",
             "Create and manage company databases"),
            ("Backup & Restore", "backup_restore",
             "Protect your data with backups"),
            ("System Settings", "system_settings",
             "Configure themes, fonts, and preferences"),
            ("System Health", "system_health",
             "Understand dashboard health indicators"),
        ]

        for col, (label, key, description) in enumerate(admin_topics):
            card = ttk.Frame(admin_grid)
            card.grid(row=0, column=col, padx=3, pady=4, sticky="nsew")

            btn = ttk.Button(
                card, text=label,
                command=lambda k=key: HelpDialog.show_context_help(
                    k, HelpContent.ADMIN_HELP[k]
                ),
                bootstyle="success-outline", width=18, cursor="hand2",
            )
            btn.pack(pady=(6, 3))

            ttk.Label(card, text=description, font=("TkDefaultFont", 8),
                      bootstyle="secondary", wraplength=130,
                      justify="center").pack(pady=(0, 6))

            help_manager.add_help_tooltip(btn, description)

        # === Company Feature Help (for when admin needs to understand features) ===
        topics_frame = ttk.Labelframe(self.content_frame, text="Feature Reference",
                                      padding=12)
        topics_frame.pack(fill="both", expand=True, pady=(0, 16))

        topics_grid = ttk.Frame(topics_frame)
        topics_grid.pack(fill="both", expand=True)

        for i in range(4):
            topics_grid.grid_columnconfigure(i, weight=1, uniform="topic")

        help_topics = [
            ("Dashboard", "dashboard",
             "Financial status overview and quick actions"),
            ("Transactions", "transactions",
             "Transaction management workflows"),
            ("Accounts", "accounts",
             "Bank and cash account tracking"),
            ("Categories", "categories",
             "Transaction categorization system"),
            ("Reports", "reports",
             "Financial report generation"),
            ("Import / Export", "import_export",
             "Data import and export features"),
            ("Cloud Sharing", "cloud_sharing",
             "Cloud storage and data sharing"),
            ("Shortcuts", None,
             "Keyboard shortcuts reference"),
        ]

        for idx, (label, context_key, description) in enumerate(help_topics):
            row = idx // 4
            col = idx % 4

            card = ttk.Frame(topics_grid)
            card.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")

            if context_key:
                cmd = lambda key=context_key: HelpDialog.show_context_help(
                    key, HelpContent.CONTEXT_HELP[key]
                )
            else:
                cmd = lambda: HelpDialog.show_keyboard_shortcuts()

            btn = ttk.Button(
                card, text=label, command=cmd,
                bootstyle="info-outline", width=18, cursor="hand2",
            )
            btn.pack(pady=(6, 3))

            ttk.Label(card, text=description, font=("TkDefaultFont", 8),
                      bootstyle="secondary", wraplength=140,
                      justify="center").pack(pady=(0, 6))

            add_tooltip(btn, description)

        # === System information (compact) ===
        self._create_system_info()

    def _open_help_center(self):
        """Open the browsable Help Center with all articles."""
        HelpCenter.show()

    def _show_bug_report_dialog(self):
        """Show bug report form in a compact dialog window."""
        dialog = tk.Toplevel(self)
        dialog.title("Report a Bug")
        dialog.geometry("500x420")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        # Center
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 250
        y = (dialog.winfo_screenheight() // 2) - 210
        dialog.geometry(f"500x420+{x}+{y}")

        main = ttk.Frame(dialog, padding=16)
        main.pack(fill="both", expand=True)

        # Type
        type_frame = ttk.Frame(main)
        type_frame.pack(fill="x", pady=(0, 8))

        report_type_var = tk.StringVar(value="Bug Report")
        ttk.Label(type_frame, text="Type:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))
        for label in ("Bug Report", "Feature Request"):
            ttk.Radiobutton(type_frame, text=label, variable=report_type_var,
                            value=label).pack(side="left", padx=(0, 12))

        # Title
        ttk.Label(main, text="Title:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        title_var = tk.StringVar()
        ttk.Entry(main, textvariable=title_var).pack(fill="x", pady=(2, 8))

        # Description
        ttk.Label(main, text="Description:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        desc_text = scrolledtext.ScrolledText(main, wrap=tk.WORD,
                                               font=("TkDefaultFont", 10), height=5)
        desc_text.pack(fill="x", pady=(2, 8))

        # Steps
        ttk.Label(main, text="Steps to Reproduce (optional):",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        steps_text = scrolledtext.ScrolledText(main, wrap=tk.WORD,
                                                font=("TkDefaultFont", 10), height=3)
        steps_text.pack(fill="x", pady=(2, 12))

        # Buttons
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill="x")

        def submit():
            title = title_var.get().strip()
            if not title:
                messagebox.showwarning("Missing Title", "Please enter a title.",
                                       parent=dialog)
                return
            self._submit_bug_report(
                report_type_var.get(), title,
                desc_text.get("1.0", "end-1c").strip(),
                steps_text.get("1.0", "end-1c").strip(),
            )
            dialog.destroy()

        ttk.Button(btn_frame, text="Submit (opens GitHub)", command=submit,
                   bootstyle="success").pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy,
                   bootstyle="secondary-outline").pack(side="left")

        dialog.bind("<Escape>", lambda e: dialog.destroy())

    def _submit_bug_report(self, report_type, title, description, steps):
        """Build a pre-filled GitHub Issue URL and open in browser."""
        import urllib.parse
        import webbrowser

        sys_info = self._get_system_info_string()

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
        labels = "bug" if report_type == "Bug Report" else "enhancement"
        params = urllib.parse.urlencode({
            "title": title, "body": body, "labels": labels,
        })
        url = f"{self._GITHUB_REPO_URL}/issues/new?{params}"

        try:
            webbrowser.open(url)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open browser:\n{e}")

    def _create_system_info(self):
        """Create compact system information section."""
        info_frame = ttk.Labelframe(self.content_frame, text="System Information",
                                    padding=12)
        info_frame.pack(fill="x")

        info_grid = ttk.Frame(info_frame)
        info_grid.pack(fill="x")

        try:
            from version_info import VersionInfo
            app_version = f"{VersionInfo.get_version_string()} ({VersionInfo.get_build_info()['build_date']})"
        except Exception:
            app_version = "Unknown"

        info_items = [
            ("Application Version", app_version),
            ("Database", "SQLite 3.x"),
            ("Python", sys.version.split()[0]),
        ]

        for label, value in info_items:
            row = ttk.Frame(info_grid)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=f"{label}:", font=("TkDefaultFont", 9, "bold")).pack(side="left")
            ttk.Label(row, text=value, font=("TkDefaultFont", 9)).pack(side="right")

        # Export logs button
        ttk.Button(info_frame, text="Export System Logs",
                   command=self.export_system_logs,
                   bootstyle="secondary-outline", width=18).pack(pady=(8, 0))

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
        """Open bug report dialog."""
        self._show_bug_report_dialog()

    def request_feature(self):
        """Open bug report dialog in feature mode."""
        self._show_bug_report_dialog()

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

            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            self.currency_combo['values'] = currency_choices

            current = self.currency_var.get()
            current_code = current.split(' - ')[0].strip() if current else 'NZD'
            for choice in currency_choices:
                if choice.startswith(current_code):
                    self.currency_var.set(choice)
                    break

            self.currency_status_label.config(text=f"{len(currencies)} currencies available")

        except Exception as e:
            self.currency_status_label.config(text=f"Error loading currencies: {str(e)}")

    def open_currency_management(self):
        """Open currency management dialog"""
        try:
            dialog = CurrencyManagementDialog(self)
            dialog.show()
            self.refresh_currency_list()
        except Exception as e:
            logger.exception("Failed to open currency management")
            messagebox.showerror("Error", "Could not open currency management. Please try again.")


# Late import to avoid circular dependencies
try:
    from view.admin.dialogs import CurrencyManagementDialog
except ImportError:
    pass
