"""
Role Permission Matrix & User Grant Dialogs for Cashbook Admin Panel.
"""

import logging
import sqlite3
import tkinter as tk
from tkinter import messagebox, simpledialog
from typing import Dict, List, Set, Optional

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.rbac_schema import ATOMIC_PERMISSIONS, SYSTEM_ROLES, ensure_rbac_tables
from security.rbac_manager import RBACManager
from utils.db_utils import get_db_connection
from utils.dialog_utils import create_modal_dialog

logger = logging.getLogger(__name__)


class CustomRoleCreationDialog:
    """Modern dialog for creating a custom RBAC role with description and base template."""

    def __init__(self, parent, db_path: str = "users.db"):
        self.parent = parent
        self.db_path = db_path
        self.result = False
        self.created_role_name = None

    def show(self):
        self.dialog = create_modal_dialog(self.parent, "Create Custom Role", 480, 320)

        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(
            main_frame,
            text="Create Custom Role",
            font=("TkDefaultFont", 14, "bold"),
            style="Primary.TLabel"
        ).pack(anchor="w", pady=(0, 15))

        # Role Name
        ttk.Label(main_frame, text="Role Name:").pack(anchor="w")
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(main_frame, textvariable=self.name_var)
        name_entry.pack(fill="x", pady=(4, 12))
        name_entry.focus_set()

        # Description
        ttk.Label(main_frame, text="Description:").pack(anchor="w")
        self.desc_var = tk.StringVar()
        desc_entry = ttk.Entry(main_frame, textvariable=self.desc_var)
        desc_entry.pack(fill="x", pady=(4, 12))

        # Base Template
        ttk.Label(main_frame, text="Initial Capability Template:").pack(anchor="w")
        self.template_var = tk.StringVar(value="User (Standard Access)")
        template_combo = ttk.Combobox(
            main_frame,
            textvariable=self.template_var,
            values=["User (Standard Access)", "Admin (Full Access)", "Blank"],
            state="readonly"
        )
        template_combo.pack(fill="x", pady=(4, 20))

        # Buttons
        btn_bar = ttk.Frame(main_frame)
        btn_bar.pack(fill="x", side="bottom")

        save_btn = ttk.Button(btn_bar, text="Create Role", style="Success.TButton", width=12, command=self._save_role)
        save_btn.pack(side="right", padx=(10, 0))

        cancel_btn = ttk.Button(btn_bar, text="Cancel", style="Secondary.TButton", width=10, command=self.dialog.destroy)
        cancel_btn.pack(side="right")

        self.dialog.wait_window()
        return self.result

    def _save_role(self):
        name = self.name_var.get().strip()
        desc = self.desc_var.get().strip() or f"Custom role: {name}"

        if not name:
            messagebox.showwarning("Validation Error", "Please enter a role name.", parent=self.dialog)
            return

        ensure_rbac_tables(self.db_path)
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute(
                    "INSERT INTO roles (name, is_system_role, description) VALUES (?, 0, ?)",
                    (name, desc)
                )
                role_id = cursor.lastrowid

                # Copy permissions from template if selected
                template = self.template_var.get()
                template_name = "User" if "User" in template else ("Admin" if "Admin" in template else None)
                if template_name:
                    cursor.execute("SELECT id FROM roles WHERE name = ?", (template_name,))
                    trow = cursor.fetchone()
                    if trow:
                        template_role_id = trow[0]
                        cursor.execute("""
                            INSERT INTO role_permissions (role_id, permission_id)
                            SELECT ?, permission_id FROM role_permissions WHERE role_id = ?
                        """, (role_id, template_role_id))
                conn.commit()

            self.created_role_name = name
            self.result = True
            messagebox.showinfo("Success", f"Custom role '{name}' created successfully.", parent=self.dialog)
            self.dialog.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", f"A role named '{name}' already exists.", parent=self.dialog)
        except Exception as e:
            logger.error(f"Error creating custom role: {e}")
            messagebox.showerror("Error", f"Could not create custom role: {e}", parent=self.dialog)


class RolePermissionMatrixDialog:
    """Dialog for visual Role and Permission Matrix configuration."""

    def __init__(self, parent, users_db_path: str = "users.db"):
        self.parent = parent
        self.db_path = users_db_path
        self.result = False
        self.dialog = None

    def show(self):
        ensure_rbac_tables(self.db_path)
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Role & Permission Matrix Configuration")
        self.dialog.geometry("850x650")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        title = ttk.Label(
            header_frame,
            text="Role & Permission Matrix",
            font=("TkDefaultFont", 16, "bold"),
            style="Primary.TLabel"
        )
        title.pack(side="left")

        new_role_btn = ttk.Button(
            header_frame,
            text="+ Create Custom Role",
            style="Success.TButton",
            command=self._create_custom_role
        )
        new_role_btn.pack(side="right")

        # Content split: Left side role selector, Right side permission matrix
        split_frame = ttk.Frame(main_frame)
        split_frame.pack(fill="both", expand=True, pady=(0, 15))

        # Left: Roles List
        roles_box = ttk.Labelframe(split_frame, text="Application Roles", padding=10)
        roles_box.pack(side="left", fill="y", padx=(0, 15))

        self.roles_listbox = tk.Listbox(
            roles_box,
            font=("TkDefaultFont", 10),
            width=22,
            selectmode="single"
        )
        self.roles_listbox.pack(fill="both", expand=True)
        self.roles_listbox.bind("<<ListboxSelect>>", self._on_role_selected)

        # Right: Permissions Matrix
        self.perm_box = ttk.Labelframe(split_frame, text="Atomic Capability Permissions", padding=15)
        self.perm_box.pack(side="right", fill="both", expand=True)

        # Scrollable container for permissions
        canvas = tk.Canvas(self.perm_box, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.perm_box, orient="vertical", command=canvas.yview)
        self.matrix_inner = ttk.Frame(canvas)

        self.matrix_inner.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.matrix_inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Track checkbox variables: {permission_code: BooleanVar}
        self.check_vars: Dict[str, tk.BooleanVar] = {}

        # Build category-grouped permission checkbox matrix UI
        self._build_permission_checkboxes()

        # Load roles into left listbox
        self._load_roles()

        # Select first role by default
        if self.roles_listbox.size() > 0:
            self.roles_listbox.selection_set(0)
            self._on_role_selected()

        # Bottom Action Bar
        btn_bar = ttk.Frame(main_frame)
        btn_bar.pack(fill="x")

        save_btn = ttk.Button(
            btn_bar,
            text="Save Matrix",
            style="Primary.TButton",
            width=12,
            command=self._save_matrix
        )
        save_btn.pack(side="right", padx=(10, 0))

        cancel_btn = ttk.Button(
            btn_bar,
            text="Close",
            style="Secondary.TButton",
            width=10,
            command=self.dialog.destroy
        )
        cancel_btn.pack(side="right")

        self.dialog.wait_window()
        return self.result

    def _build_permission_checkboxes(self):
        # Group permissions by category
        categories: Dict[str, List[tuple]] = {}
        for code, category, desc in ATOMIC_PERMISSIONS:
            categories.setdefault(category, []).append((code, desc))

        row_idx = 0
        for category_name, perms in categories.items():
            cat_label = ttk.Label(
                self.matrix_inner,
                text=category_name.upper(),
                font=("TkDefaultFont", 10, "bold"),
                style="Primary.TLabel"
            )
            cat_label.grid(row=row_idx, column=0, columnspan=2, sticky="w", pady=(10, 4))
            row_idx += 1

            for code, desc in perms:
                var = tk.BooleanVar(value=False)
                self.check_vars[code] = var

                chk = ttk.Checkbutton(
                    self.matrix_inner,
                    text=f"{code} — {desc}",
                    variable=var
                )
                chk.grid(row=row_idx, column=0, columnspan=2, sticky="w", padx=15, pady=2)
                row_idx += 1

    def _load_roles(self):
        self.roles_listbox.delete(0, tk.END)
        self.role_data = []

        try:
            ensure_rbac_tables(self.db_path)
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute("SELECT id, name, is_system_role FROM roles ORDER BY id")
                for row in cursor.fetchall():
                    self.role_data.append(dict(row))
                    prefix = "[Sys] " if row['is_system_role'] else "[Custom] "
                    self.roles_listbox.insert(tk.END, f"{prefix}{row['name']}")
        except Exception as e:
            logger.error(f"Error loading roles: {e}")

    def _on_role_selected(self, event=None):
        sel = self.roles_listbox.curselection()
        if not sel:
            return

        role_info = self.role_data[sel[0]]
        role_id = role_info['id']

        # Clear all checkbox vars first
        for var in self.check_vars.values():
            var.set(False)

        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute("""
                    SELECT p.code
                    FROM permissions p
                    JOIN role_permissions rp ON p.id = rp.permission_id
                    WHERE rp.role_id = ?
                """, (role_id,))
                for row in cursor.fetchall():
                    code = row['code']
                    if code in self.check_vars:
                        self.check_vars[code].set(True)
        except Exception as e:
            logger.error(f"Error loading role permissions: {e}")

    def _save_matrix(self):
        sel = self.roles_listbox.curselection()
        if not sel:
            messagebox.showwarning("Select Role", "Please select a role to save permissions.")
            return

        role_info = self.role_data[sel[0]]
        role_id = role_info['id']
        role_name = role_info['name']

        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Fetch permission IDs
                cursor.execute("SELECT id, code FROM permissions")
                perm_id_map = {row['code']: row['id'] for row in cursor.fetchall()}

                # Clear current role_permissions for this role
                cursor.execute("DELETE FROM role_permissions WHERE role_id = ?", (role_id,))

                # Insert checked permissions
                for code, var in self.check_vars.items():
                    if var.get():
                        pid = perm_id_map.get(code)
                        if pid:
                            cursor.execute(
                                "INSERT INTO role_permissions (role_id, permission_id) VALUES (?, ?)",
                                (role_id, pid)
                            )
                conn.commit()

            messagebox.showinfo("Matrix Saved", f"Successfully updated permissions matrix for role '{role_name}'.")
            self.result = True
        except Exception as e:
            logger.error(f"Error saving role matrix: {e}")
            messagebox.showerror("Error", f"Failed to save role matrix: {e}")

    def _create_custom_role(self):
        dialog = CustomRoleCreationDialog(self.dialog, self.db_path)
        if dialog.show():
            self._load_roles()
            if hasattr(self, 'role_data') and self.role_data:
                for idx, rinfo in enumerate(self.role_data):
                    if rinfo['name'] == dialog.created_role_name:
                        self.roles_listbox.selection_clear(0, tk.END)
                        self.roles_listbox.selection_set(idx)
                        self._on_role_selected()
                        break


class UserPermissionGrantDialog:
    """Dialog for editing user-specific company permission grants."""

    def __init__(self, parent, username: str, users_db_path: str = "users.db"):
        self.parent = parent
        self.username = username
        self.db_path = users_db_path
        self.result = False

    def show(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title(f"Manage Permissions — {self.username}")
        dialog.geometry("650x500")
        dialog.transient(self.parent)
        dialog.grab_set()

        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(
            main_frame,
            text=f"Company Permissions for '{self.username}'",
            font=("TkDefaultFont", 14, "bold"),
            style="Primary.TLabel"
        ).pack(anchor="w", pady=(0, 15))

        # Instructions
        ttk.Label(
            main_frame,
            text="Assign specific capability overrides or general permission roles per company:",
            font=("TkDefaultFont", 9),
            style="Secondary.TLabel"
        ).pack(anchor="w", pady=(0, 10))

        # Table of company permissions
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill="both", expand=True, pady=(0, 15))

        columns = ("company_id", "company_name", "role_level")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=8)
        self.tree.heading("company_id", text="ID")
        self.tree.heading("company_name", text="Company Name")
        self.tree.heading("role_level", text="Permission Level")

        self.tree.column("company_id", width=50, anchor="center")
        self.tree.column("company_name", width=250, anchor="w")
        self.tree.column("role_level", width=150, anchor="center")

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self._load_user_companies()

        btn_bar = ttk.Frame(main_frame)
        btn_bar.pack(fill="x")

        close_btn = ttk.Button(btn_bar, text="Close", style="Primary.TButton", command=dialog.destroy)
        close_btn.pack(side="right")

        dialog.wait_window()
        return self.result

    def _load_user_companies(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute("SELECT id FROM users WHERE username = ?", (self.username,))
                user_row = cursor.fetchone()
                if not user_row:
                    return
                user_id = user_row['id']

                from model.company_registry import CompanyRegistry
                registry = CompanyRegistry(self.db_path)
                companies = registry.get_all_companies()

                for comp in companies:
                    cid = comp['id']
                    cname = comp['name']

                    cursor.execute("""
                        SELECT permission FROM user_companies
                        WHERE user_id = ? AND company_id = ?
                    """, (user_id, cid))
                    uc_row = cursor.fetchone()
                    perm_level = uc_row['permission'].title() if uc_row and uc_row['permission'] else "None"

                    self.tree.insert("", "end", values=(cid, cname, perm_level))
        except Exception as e:
            logger.error(f"Error loading user companies: {e}")


class SecurityAuditDialog:
    """Modal dialog displaying security audit events, status metrics, and log export."""

    def __init__(self, parent, db_path: str = "users.db"):
        self.parent = parent
        self.db_path = db_path

    def show(self):
        ensure_rbac_tables(self.db_path)
        dialog = create_modal_dialog(self.parent, "Security Audit Log", 880, 620)

        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        title = ttk.Label(
            header_frame,
            text="Security Audit Log & Capability Trail",
            font=("TkDefaultFont", 15, "bold"),
            style="Primary.TLabel"
        )
        title.pack(side="left")

        export_btn = ttk.Button(
            header_frame,
            text="Export Audit CSV",
            style="Success.TButton",
            command=self._export_csv
        )
        export_btn.pack(side="right")

        # Stat cards
        stat_frame = ttk.Frame(main_frame)
        stat_frame.pack(fill="x", pady=(0, 15))

        self.lbl_total = ttk.Label(stat_frame, text="Total: 0", font=("TkDefaultFont", 10, "bold"))
        self.lbl_total.pack(side="left", padx=(0, 20))

        self.lbl_granted = ttk.Label(stat_frame, text="Granted: 0", font=("TkDefaultFont", 10, "bold"), foreground="green")
        self.lbl_granted.pack(side="left", padx=(0, 20))

        self.lbl_denied = ttk.Label(stat_frame, text="Denied: 0", font=("TkDefaultFont", 10, "bold"), foreground="red")
        self.lbl_denied.pack(side="left")

        # Table
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill="both", expand=True, pady=(0, 15))

        columns = ("timestamp", "user", "action", "resource", "permission", "status", "details")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        self.tree.heading("timestamp", text="Timestamp")
        self.tree.heading("user", text="User")
        self.tree.heading("action", text="Action")
        self.tree.heading("resource", text="Resource")
        self.tree.heading("permission", text="Permission")
        self.tree.heading("status", text="Status")
        self.tree.heading("details", text="Details")

        self.tree.column("timestamp", width=140, anchor="w")
        self.tree.column("user", width=100, anchor="w")
        self.tree.column("action", width=100, anchor="w")
        self.tree.column("resource", width=110, anchor="w")
        self.tree.column("permission", width=140, anchor="w")
        self.tree.column("status", width=80, anchor="center")
        self.tree.column("details", width=180, anchor="w")

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self._load_logs()

        btn_bar = ttk.Frame(main_frame)
        btn_bar.pack(fill="x")

        close_btn = ttk.Button(btn_bar, text="Close", style="Secondary.TButton", width=10, command=dialog.destroy)
        close_btn.pack(side="right")

        dialog.wait_window()

    def _load_logs(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            from security.security_audit import get_recent_security_audits
            records = get_recent_security_audits(limit=100, db_path=self.db_path)

            granted_cnt = sum(1 for r in records if r.get('granted'))
            denied_cnt = sum(1 for r in records if not r.get('granted'))

            self.lbl_total.config(text=f"Total Events: {len(records)}")
            self.lbl_granted.config(text=f"Granted: {granted_cnt}")
            self.lbl_denied.config(text=f"Denied: {denied_cnt}")

            for r in records:
                status_text = "GRANTED" if r.get('granted') else "DENIED"
                self.tree.insert("", "end", values=(
                    r.get('timestamp', ''),
                    r.get('username', 'System'),
                    r.get('action', ''),
                    r.get('resource', ''),
                    r.get('permission_checked', ''),
                    status_text,
                    r.get('details', '')
                ))
        except Exception as e:
            logger.error(f"Error loading security audit logs for dialog: {e}")

    def _export_csv(self):
        try:
            from tkinter import filedialog, messagebox
            import csv
            file_path = filedialog.asksaveasfilename(
                title="Export Security Audit Logs to CSV",
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
            )
            if not file_path:
                return

            from security.security_audit import get_recent_security_audits
            records = get_recent_security_audits(limit=1000, db_path=self.db_path)

            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Username", "Action", "Resource", "Permission Checked", "Granted", "Details"])
                for r in records:
                    writer.writerow([
                        r.get('timestamp', ''),
                        r.get('username', ''),
                        r.get('action', ''),
                        r.get('resource', ''),
                        r.get('permission_checked', ''),
                        "YES" if r.get('granted') else "NO",
                        r.get('details', '')
                    ])
            messagebox.showinfo("Export Complete", f"Successfully exported {len(records)} audit records to:\n{file_path}")
        except Exception as e:
            logger.error(f"Error exporting security audit logs: {e}")
