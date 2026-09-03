"""
Security Audit Log section mixin for AdminFrame.
"""

import csv
import logging
import tkinter as tk
from tkinter import messagebox, filedialog
from typing import Dict, List, Any

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from security.security_audit import get_recent_security_audits

logger = logging.getLogger(__name__)


class SecurityAuditMixin:
    """Security Audit section methods for AdminFrame."""

    def create_security_audit_section(self):
        """Create security audit log viewer interface."""
        # Summary Header
        self.create_audit_summary()

        # Toolbar / Search bar
        self.create_audit_toolbar()

        # Audit Treeview
        self.create_audit_list()

    def create_audit_summary(self):
        summary_frame = ttk.Labelframe(self.content_frame, text="Security Audit Summary", padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))

        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack(fill="x")

        for i in range(3):
            stats_grid.grid_columnconfigure(i, weight=1)

        users_db = getattr(self.db, 'users_db', 'users.db')
        audits = get_recent_security_audits(limit=500, db_path=users_db)
        total_events = len(audits)
        allowed_count = sum(1 for a in audits if a.get('granted'))
        denied_count = sum(1 for a in audits if not a.get('granted'))

        self.create_mini_stat(stats_grid, "Total Security Events", str(total_events), 0, 0)
        self.create_mini_stat(stats_grid, "Granted Operations", str(allowed_count), 0, 1)
        self.create_mini_stat(stats_grid, "Access Denials", str(denied_count), 0, 2)

    def create_audit_toolbar(self):
        toolbar = ttk.Frame(self.content_frame)
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Label(toolbar, text="Search Logs:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))
        self.audit_search_var = tk.StringVar()
        entry = ttk.Entry(toolbar, textvariable=self.audit_search_var, width=25)
        entry.pack(side="left")
        entry.bind("<KeyRelease>", lambda e: self.load_audit_logs())

        clear_btn = ttk.Button(
            toolbar,
            text="Clear",
            style="Secondary.TButton",
            width=6,
            command=lambda: (self.audit_search_var.set(""), self.load_audit_logs())
        )
        clear_btn.pack(side="left", padx=(8, 15))

        refresh_btn = ttk.Button(
            toolbar,
            text="Refresh",
            style="Info.TButton",
            width=10,
            command=self.load_audit_logs
        )
        refresh_btn.pack(side="left", padx=(0, 10))

        export_btn = ttk.Button(
            toolbar,
            text="Export Audit CSV",
            style="Success.TButton",
            width=15,
            command=self.export_audit_logs
        )
        export_btn.pack(side="right")

    def create_audit_list(self):
        container = ttk.Labelframe(self.content_frame, text="Recent Security Audit Logs", padding=15)
        container.pack(fill="both", expand=True)

        columns = ("timestamp", "username", "action", "permission", "status", "resource", "details")
        self.audit_tree = ttk.Treeview(container, columns=columns, show="headings", height=15)

        self.audit_tree.heading("timestamp", text="Timestamp")
        self.audit_tree.heading("username", text="User")
        self.audit_tree.heading("action", text="Action")
        self.audit_tree.heading("permission", text="Capability Checked")
        self.audit_tree.heading("status", text="Status")
        self.audit_tree.heading("resource", text="Resource")
        self.audit_tree.heading("details", text="Details")

        self.audit_tree.column("timestamp", width=150, anchor="center")
        self.audit_tree.column("username", width=100, anchor="center")
        self.audit_tree.column("action", width=120, anchor="w")
        self.audit_tree.column("permission", width=150, anchor="w")
        self.audit_tree.column("status", width=90, anchor="center")
        self.audit_tree.column("resource", width=150, anchor="w")
        self.audit_tree.column("details", width=200, anchor="w")

        # Tags for colored status pills
        self.audit_tree.tag_configure("allowed", foreground="#27AE60")
        self.audit_tree.tag_configure("denied", foreground="#E74C3C")

        self.audit_tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.audit_tree.yview)
        self.audit_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_audit_logs()

    def load_audit_logs(self):
        if not hasattr(self, 'audit_tree') or not self.audit_tree.winfo_exists():
            return

        for item in self.audit_tree.get_children():
            self.audit_tree.delete(item)

        users_db = getattr(self.db, 'users_db', 'users.db')
        logs = get_recent_security_audits(limit=250, db_path=users_db)
        query = self.audit_search_var.get().strip().lower() if hasattr(self, 'audit_search_var') else ""

        for log in logs:
            username = str(log.get('username', 'Anonymous'))
            perm = str(log.get('permission_checked', ''))
            action = str(log.get('action', ''))

            if query and query not in username.lower() and query not in perm.lower() and query not in action.lower():
                continue

            granted = log.get('granted', 0)
            status_str = "ALLOWED" if granted else "DENIED"
            tag = "allowed" if granted else "denied"

            self.audit_tree.insert(
                "", "end",
                values=(
                    log.get('timestamp', ''),
                    username,
                    action,
                    perm,
                    status_str,
                    log.get('resource', ''),
                    log.get('details', '')
                ),
                tags=(tag,)
            )

    def export_audit_logs(self):
        file_path = filedialog.asksaveasfilename(
            title="Export Security Audit Logs to CSV",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="security_audit_log.csv",
            parent=self
        )
        if not file_path:
            return

        try:
            users_db = getattr(self.db, 'users_db', 'users.db')
            logs = get_recent_security_audits(limit=1000, db_path=users_db)

            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "User ID", "Username", "Action", "Resource", "Permission Checked", "Granted", "Details"])
                for l in logs:
                    writer.writerow([
                        l.get('timestamp'), l.get('user_id'), l.get('username'),
                        l.get('action'), l.get('resource'), l.get('permission_checked'),
                        "ALLOWED" if l.get('granted') else "DENIED", l.get('details')
                    ])
            messagebox.showinfo("Export Successful", f"Exported {len(logs)} audit record(s) to:\n{file_path}")
        except Exception as e:
            logger.error(f"Error exporting audit log: {e}")
            messagebox.showerror("Export Error", f"Could not export audit log: {e}")
