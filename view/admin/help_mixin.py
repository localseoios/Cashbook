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

logger = logging.getLogger(__name__)


class HelpMixin:
    """Help & Support section implementation for AdminFrame."""

    _GITHUB_REPO_URL = "https://github.com/localseoios/Cashbook"

    def create_help_support(self):
        """Create a modern, clean Help & Documentation Hub."""

        # ── Header Banner ──────────────────────────────────────────────────
        header_frame = ttk.Frame(self.content_frame, padding=(0, 0, 0, 20))
        header_frame.pack(fill="x")

        ttk.Label(
            header_frame,
            text="Help & Documentation Hub",
            font=("TkDefaultFont", 18, "bold"),
            style="Primary.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            header_frame,
            text="Explore user documentation, keyboard shortcut guides, and diagnostic support tools.",
            font=("TkDefaultFont", 10),
            style="Secondary.TLabel"
        ).pack(anchor="w", pady=(4, 0))

        # ── Quick Action Cards (3-column grid) ─────────────────────────────
        actions_grid = ttk.Frame(self.content_frame)
        actions_grid.pack(fill="x", pady=(0, 20))

        for i in range(3):
            actions_grid.grid_columnconfigure(i, weight=1, uniform="act_card")

        # Card 1: Interactive Knowledge Base
        c1 = ttk.Labelframe(actions_grid, text="Knowledge Base", padding=15)
        c1.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        ttk.Label(c1, text="Interactive documentation with searchable articles.",
                  font=("TkDefaultFont", 9), wraplength=200, justify="left").pack(anchor="w", pady=(0, 12))
        ttk.Button(c1, text="Open Help Center", command=self._open_help_center,
                   style="Success.TButton", width=18).pack(anchor="w")

        # Card 2: Keyboard Shortcuts
        c2 = ttk.Labelframe(actions_grid, text="Keyboard Shortcuts", padding=15)
        c2.grid(row=0, column=1, padx=4, sticky="nsew")
        ttk.Label(c2, text="View all application shortcut keys for fast workflow execution.",
                  font=("TkDefaultFont", 9), wraplength=200, justify="left").pack(anchor="w", pady=(0, 12))
        ttk.Button(c2, text="View Shortcuts", command=lambda: HelpDialog.show_keyboard_shortcuts(),
                   style="Info.TButton", width=18).pack(anchor="w")

        # Card 3: Report an Issue
        c3 = ttk.Labelframe(actions_grid, text="Feedback & Bugs", padding=15)
        c3.grid(row=0, column=2, padx=(8, 0), sticky="nsew")
        ttk.Label(c3, text="Submit bug reports or request new features directly on GitHub.",
                  font=("TkDefaultFont", 9), wraplength=200, justify="left").pack(anchor="w", pady=(0, 12))
        ttk.Button(c3, text="Report Issue", command=self._show_bug_report_dialog,
                   style="Warning.TButton", width=18).pack(anchor="w")

        # ── Feature Reference Guides (2x2 Grid) ────────────────────────────
        guide_frame = ttk.Labelframe(self.content_frame, text="Feature Documentation", padding=15)
        guide_frame.pack(fill="x", pady=(0, 20))

        guide_grid = ttk.Frame(guide_frame)
        guide_grid.pack(fill="x")

        for i in range(2):
            guide_grid.grid_columnconfigure(i, weight=1, uniform="guide_col")

        guides = [
            ("User & Access Control (RBAC)", "user_management",
             "Configure roles, permission matrix, and multi-company user access."),
            ("Company Database & Backups", "company_setup",
             "Create companies, set up automatic backups, and manage restoring data."),
            ("Financial Reporting & GST", "reports",
             "Generate IR372-compliant GST returns, P&L statements, and Trial Balance."),
            ("Bank Import & Auto-Categorization", "import_export",
             "Import CSV/QIF statements and configure intelligent categorization rules.")
        ]

        for idx, (title, key, desc) in enumerate(guides):
            r = idx // 2
            c = idx % 2
            tile = ttk.Frame(guide_grid, padding=8)
            tile.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")

            ttk.Label(tile, text=title, font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
            ttk.Label(tile, text=desc, font=("TkDefaultFont", 9), wraplength=320, justify="left").pack(anchor="w", pady=(2, 8))

            cmd = lambda k=key: HelpDialog.show_context_help(
                k, HelpContent.ADMIN_HELP.get(k, HelpContent.CONTEXT_HELP.get(k, {}))
            )
            ttk.Button(tile, text="Read Guide →", command=cmd, style="Secondary.TButton", width=14).pack(anchor="w")

        # ── System Diagnostics & Logs ──────────────────────────────────────
        diag_frame = ttk.Labelframe(self.content_frame, text="System Information & Diagnostics", padding=15)
        diag_frame.pack(fill="x")

        diag_grid = ttk.Frame(diag_frame)
        diag_grid.pack(fill="x", pady=(0, 10))

        for i in range(3):
            diag_grid.grid_columnconfigure(i, weight=1)

        try:
            from version_info import VersionInfo
            app_ver = f"{VersionInfo.get_version_string()}"
        except Exception:
            app_ver = "5.0.0"

        ttk.Label(diag_grid, text=f"App Version: {app_ver}", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(diag_grid, text=f"Database: SQLite 3.x", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=1, sticky="w")
        ttk.Label(diag_grid, text=f"Python: {sys.version.split()[0]}", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=2, sticky="w")

        ttk.Button(
            diag_frame,
            text="Export Diagnostic Logs",
            command=self.export_system_logs,
            style="Outline.TButton",
            width=22
        ).pack(anchor="w", pady=(5, 0))

    def _open_help_center(self):
        """Open the browsable Help Center."""
        HelpCenter.show()

    def _show_bug_report_dialog(self, default_type="Bug Report"):
        """Show bug report form in a compact dialog window."""
        dialog = tk.Toplevel(self)
        dialog.title("Report a Bug" if default_type == "Bug Report" else "Request a Feature")
        dialog.geometry("520x440")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 260
        y = (dialog.winfo_screenheight() // 2) - 220
        dialog.geometry(f"520x440+{x}+{y}")

        main = ttk.Frame(dialog, padding=20)
        main.pack(fill="both", expand=True)

        type_frame = ttk.Frame(main)
        type_frame.pack(fill="x", pady=(0, 10))

        report_type_var = tk.StringVar(value=default_type)
        ttk.Label(type_frame, text="Type:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 10))
        for label in ("Bug Report", "Feature Request"):
            ttk.Radiobutton(type_frame, text=label, variable=report_type_var, value=label).pack(side="left", padx=(0, 15))

        ttk.Label(main, text="Title:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        title_var = tk.StringVar()
        ttk.Entry(main, textvariable=title_var).pack(fill="x", pady=(2, 10))

        ttk.Label(main, text="Description:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        desc_text = scrolledtext.ScrolledText(main, wrap=tk.WORD, font=("TkDefaultFont", 10), height=4)
        desc_text.pack(fill="x", pady=(2, 10))

        ttk.Label(main, text="Steps to Reproduce (optional):", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        steps_text = scrolledtext.ScrolledText(main, wrap=tk.WORD, font=("TkDefaultFont", 10), height=3)
        steps_text.pack(fill="x", pady=(2, 15))

        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill="x")

        def submit():
            title = title_var.get().strip()
            if not title:
                messagebox.showwarning("Missing Title", "Please enter a title.", parent=dialog)
                return
            self._submit_bug_report(
                report_type_var.get(), title,
                desc_text.get("1.0", "end-1c").strip(),
                steps_text.get("1.0", "end-1c").strip(),
            )
            dialog.destroy()

        ttk.Button(btn_frame, text="Submit on GitHub", command=submit, style="Success.TButton").pack(side="left", padx=(0, 10))
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy, style="Secondary.TButton").pack(side="left")
        dialog.bind("<Escape>", lambda e: dialog.destroy())

    def _submit_bug_report(self, report_type, title, description, steps):
        """Build a pre-filled GitHub Issue URL and open in browser."""
        import urllib.parse
        import webbrowser

        sys_info = self._get_system_info_string()
        body_parts = [f"## {report_type}\n"]

        if description:
            body_parts.append(f"### Description\n{description}\n")
        if steps:
            body_parts.append(f"### Steps to Reproduce\n{steps}\n")
        body_parts.append(f"### System Information\n```\n{sys_info}\n```")

        body = "\n".join(body_parts)
        labels = "bug" if report_type == "Bug Report" else "enhancement"
        params = urllib.parse.urlencode({"title": title, "body": body, "labels": labels})
        url = f"{self._GITHUB_REPO_URL}/issues/new?{params}"

        try:
            webbrowser.open(url)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open browser:\n{e}")

    def _get_system_info_string(self):
        """Build system info string for bug reports."""
        import platform
        try:
            from version_info import VersionInfo
            app_ver = VersionInfo.get_version_string()
        except Exception:
            app_ver = "5.0.0"
        return (
            f"App Version: {app_ver}\n"
            f"OS: {platform.system()} {platform.release()} ({platform.machine()})\n"
            f"Python: {sys.version.split()[0]}"
        )

    def export_system_logs(self):
        """Export system activity logs to a file."""
        filename = filedialog.asksaveasfilename(
            title="Export Diagnostic Logs",
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")]
        )

        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write("Cashbook System Log Export\n")
                    f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"{'=' * 60}\n\n")
                    users_db = getattr(getattr(self, 'db', None), 'users_db', 'users.db')
                    with get_db_connection(users_db, timeout=30) as (conn, cursor):
                        cursor.execute("""
                            SELECT timestamp, username, action, details
                            FROM security_audit_log
                            ORDER BY timestamp DESC
                            LIMIT 500
                        """)
                        for row in cursor.fetchall():
                            f.write(f"[{row[0]}] {row[1]} - {row[2]}: {row[3]}\n")
                messagebox.showinfo("Export Complete", f"System logs exported successfully to:\n{filename}")
            except Exception as e:
                logger.exception("Failed to export logs")
                messagebox.showerror("Export Failed", f"Could not export logs:\n{e}")
