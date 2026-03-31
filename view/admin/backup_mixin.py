"""Backup management section mixin for AdminFrame."""
import glob
import hashlib
import json
import logging
import os
import shutil
import zipfile
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, filedialog

import ttkbootstrap as ttk

from model.application_settings import SettingsManager
from utils.tooltip_utils import add_tooltip

logger = logging.getLogger(__name__)


def _format_size(size_bytes):
    """Format byte size to human-readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def _hash_file(path):
    """Return SHA256 hex digest for a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class BackupMixin:
    """Backup management methods extracted from AdminFrame."""

    # ------------------------------------------------------------------
    # UI creation
    # ------------------------------------------------------------------

    def create_backup_management(self):
        """Create backup management interface."""
        self.create_backup_status()
        self.create_backup_actions()
        self.create_backup_history()
        self.create_restore_options()
        self._create_backup_settings()
        self._create_db_maintenance()

    def create_backup_status(self):
        """Create backup status section."""
        status_frame = ttk.Labelframe(self.content_frame, text="Backup Status",
                                      padding=15)
        status_frame.pack(fill="x", pady=(0, 20))

        status_grid = ttk.Frame(status_frame)
        status_grid.pack(fill="x")
        for i in range(3):
            status_grid.grid_columnconfigure(i, weight=1)

        backup_dir = self.get_backup_directory()
        last_backup = "Never"
        backup_size = "0 B"
        try:
            if os.path.exists(backup_dir):
                zips = sorted(
                    glob.glob(os.path.join(backup_dir, "cashbook_backup_*.zip")),
                    key=os.path.getmtime, reverse=True,
                )
                if zips:
                    mod_time = datetime.fromtimestamp(os.path.getmtime(zips[0]))
                    last_backup = mod_time.strftime("%Y-%m-%d %H:%M")
                    total_size = sum(os.path.getsize(z) for z in zips)
                    backup_size = _format_size(total_size)
        except Exception:
            pass

        self.create_mini_stat(status_grid, "Last Backup", last_backup, 0, 0)
        self.create_mini_stat(status_grid, "Backup Size", backup_size, 0, 1)
        backup_location = backup_dir if os.path.exists(backup_dir) else "Not configured"
        self.create_mini_stat(status_grid, "Location", backup_location, 0, 2)

    def create_backup_actions(self):
        """Create backup action buttons."""
        actions_frame = ttk.Labelframe(self.content_frame, text="Backup Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        btn_grid = ttk.Frame(actions_frame)
        btn_grid.pack(fill="x")
        for i in range(3):
            btn_grid.grid_columnconfigure(i, weight=1)

        backup_btn = ttk.Button(btn_grid, text="Create Backup Now",
                                command=self.create_backup_now,
                                bootstyle="success", width=20)
        backup_btn.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        schedule_btn = ttk.Button(btn_grid, text="Schedule Backup",
                                  command=self.schedule_backup,
                                  bootstyle="info-outline", width=20)
        schedule_btn.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        export_btn = ttk.Button(btn_grid, text="Export Backup",
                                command=self.export_backup,
                                bootstyle="secondary-outline", width=20)
        export_btn.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        add_tooltip(backup_btn, "Create an immediate backup of all data")
        add_tooltip(schedule_btn, "Set up automatic backup schedule")
        add_tooltip(export_btn, "Export backup to external location")

    def create_backup_history(self):
        """Create backup history section."""
        history_frame = ttk.Labelframe(self.content_frame, text="Backup History",
                                       padding=15)
        history_frame.pack(fill="both", expand=True, pady=(0, 20))

        columns = ("date", "size", "type", "status")
        self.backup_tree = ttk.Treeview(history_frame, columns=columns,
                                        show="headings", height=8)

        self.backup_tree.heading("date", text="Date & Time", anchor="w")
        self.backup_tree.heading("size", text="Size", anchor="w")
        self.backup_tree.heading("type", text="Type", anchor="w")
        self.backup_tree.heading("status", text="Status", anchor="w")

        self.backup_tree.column("date", width=200, anchor="w")
        self.backup_tree.column("size", width=120, anchor="w")
        self.backup_tree.column("type", width=120, anchor="w")
        self.backup_tree.column("status", width=120, anchor="w")

        backup_scroll = ttk.Scrollbar(history_frame, orient="vertical",
                                      command=self.backup_tree.yview)
        self.backup_tree.configure(yscrollcommand=backup_scroll.set)
        self.backup_tree.pack(side="left", fill="both", expand=True)
        backup_scroll.pack(side="right", fill="y")

        self.load_backup_history()

    def create_restore_options(self):
        """Create restore options section."""
        restore_frame = ttk.Labelframe(self.content_frame, text="Restore Options",
                                       padding=15)
        restore_frame.pack(fill="x")

        instruction_text = (
            "Select a backup from the history above and click 'Restore' to "
            "recover your data. Warning: This will replace current data."
        )
        instruction_label = ttk.Label(restore_frame, text=instruction_text,
                                      font=("TkDefaultFont", 10), wraplength=600)
        instruction_label.pack(pady=(0, 15))

        restore_btn_frame = ttk.Frame(restore_frame)
        restore_btn_frame.pack(fill="x")

        restore_btn = ttk.Button(restore_btn_frame, text="Restore Selected",
                                 command=self.restore_backup,
                                 bootstyle="warning", width=20)
        restore_btn.pack(side="left", padx=(0, 10))

        import_backup_btn = ttk.Button(restore_btn_frame, text="Import Backup File",
                                       command=self.import_backup_file,
                                       bootstyle="info-outline", width=20)
        import_backup_btn.pack(side="left", padx=(0, 10))

        delete_backup_btn = ttk.Button(restore_btn_frame, text="Delete Old Backups",
                                       command=self.delete_old_backups,
                                       bootstyle="danger-outline", width=20)
        delete_backup_btn.pack(side="left")

        add_tooltip(restore_btn, "Restore the selected backup (WARNING: replaces current data)")
        add_tooltip(import_backup_btn, "Import a backup file from external source")
        add_tooltip(delete_backup_btn, "Delete old backup files to free up space")

    # ------------------------------------------------------------------
    # Backup history
    # ------------------------------------------------------------------

    def load_backup_history(self):
        """Load backup history into treeview."""
        if not hasattr(self, 'backup_tree') or not self.backup_tree.winfo_exists():
            return
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)

        backup_history = self._scan_backup_files()

        if not backup_history:
            self.backup_tree.insert("", "end", values=("No backups found", "-", "-", "Ready"))
        else:
            for file_path, date_str, size_str, backup_type, status in backup_history:
                # Store the file path in tags so we can retrieve it on restore
                self.backup_tree.insert(
                    "", "end",
                    values=(date_str, size_str, backup_type, status),
                    tags=(file_path,),
                )

    def _scan_backup_files(self):
        """Scan backup directory and return list of (path, date, size, type, status)."""
        results = []
        try:
            backup_dir = self.get_backup_directory()
            if not os.path.exists(backup_dir):
                return results

            backup_files = sorted(
                glob.glob(os.path.join(backup_dir, "cashbook_backup_*.zip")),
                key=os.path.getmtime, reverse=True,
            )

            for fp in backup_files:
                try:
                    stat = os.stat(fp)
                    date_str = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    size_str = _format_size(stat.st_size)

                    # Check if metadata is present inside the zip
                    status = "Completed"
                    backup_type = "Full"
                    try:
                        with zipfile.ZipFile(fp, "r") as zf:
                            if "backup_metadata.json" in zf.namelist():
                                meta = json.loads(zf.read("backup_metadata.json"))
                                backup_type = meta.get("backup_type", "Full")
                            else:
                                status = "Legacy"
                    except zipfile.BadZipFile:
                        status = "Corrupt"

                    results.append((fp, date_str, size_str, backup_type, status))
                except Exception as e:
                    logger.error(f"Error processing backup file {fp}: {e}")
        except Exception as e:
            logger.error(f"Error scanning backup directory: {e}")

        return results

    # ------------------------------------------------------------------
    # Backup directory
    # ------------------------------------------------------------------

    def get_backup_directory(self):
        """Get backup directory from settings."""
        try:
            if hasattr(self, 'backup_location_var') and self.backup_location_var.get():
                return self.backup_location_var.get()
            try:
                backup_dir = SettingsManager().get('backup_location', '')
                if backup_dir and os.path.exists(backup_dir):
                    return backup_dir
            except Exception:
                pass
            default_backup_dir = os.path.join(os.getcwd(), "backups")
            os.makedirs(default_backup_dir, exist_ok=True)
            return default_backup_dir
        except Exception as e:
            logger.error(f"Error getting backup directory: {e}")
            return os.path.join(os.getcwd(), "backups")

    # ------------------------------------------------------------------
    # Backup operations
    # ------------------------------------------------------------------

    def create_backup_now(self):
        """Create an immediate backup after user confirmation."""
        if not messagebox.askyesno("Create Backup",
                                   "This will create a backup of all your data. Continue?"):
            return
        try:
            backup_path = self.perform_backup()
            if backup_path:
                size_str = _format_size(os.path.getsize(backup_path))
                messagebox.showinfo(
                    "Backup Complete",
                    f"Backup created successfully!\n\n"
                    f"File: {os.path.basename(backup_path)}\n"
                    f"Size: {size_str}\n"
                    f"Location: {os.path.dirname(backup_path)}")
                self.load_backup_history()
            else:
                messagebox.showerror("Backup Failed",
                                     "No database files found to back up.")
        except OSError as e:
            logger.exception("Backup failed")
            messagebox.showerror("Backup Failed", f"Could not create backup:\n{e}")
        except Exception as e:
            logger.exception("Backup failed")
            messagebox.showerror("Backup Failed", f"Unexpected error:\n{e}")

    def perform_backup(self):
        """Create a timestamped ZIP backup of all database files with metadata.

        Returns the path to the created ZIP file, or None if no files to backup.
        Raises OSError on disk space or permission issues.
        """
        backup_dir = self.get_backup_directory()
        os.makedirs(backup_dir, exist_ok=True)

        # Collect all database files
        db_files = self._collect_db_files()
        if not db_files:
            logger.info("No database files found to backup")
            return None

        # Disk space check
        total_db_size = sum(os.path.getsize(f) for f in db_files)
        free_space = shutil.disk_usage(backup_dir).free
        if free_space < total_db_size * 2:
            raise OSError(
                f"Not enough disk space for backup. "
                f"Need ~{_format_size(total_db_size * 2)}, "
                f"available: {_format_size(free_space)}"
            )

        # Close database connections to avoid locked files
        self._close_db_connections()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(backup_dir, f"cashbook_backup_{timestamp}.zip")

        # Build metadata
        file_sizes = {}
        integrity_parts = []
        for db_file in sorted(db_files):
            file_sizes[os.path.basename(db_file)] = os.path.getsize(db_file)
            integrity_parts.append(_hash_file(db_file))

        integrity_hash = hashlib.sha256(
            "".join(integrity_parts).encode()
        ).hexdigest()

        metadata = {
            "version": self._get_app_version(),
            "created_at": datetime.now().isoformat(),
            "created_by": getattr(self, "current_username", "admin"),
            "backup_type": "Full",
            "files": [os.path.basename(f) for f in db_files],
            "file_sizes": file_sizes,
            "integrity_hash": integrity_hash,
        }

        # Create ZIP archive
        with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for db_file in db_files:
                zf.write(db_file, os.path.basename(db_file))
            zf.writestr("backup_metadata.json", json.dumps(metadata, indent=2))

        logger.info(f"Backup created: {backup_path} ({len(db_files)} files)")
        self._log_backup("create", "success", backup_path)
        return backup_path

    def backup_now(self):
        """Legacy entry point — delegates to create_backup_now."""
        self.create_backup_now()

    # ------------------------------------------------------------------
    # Restore operations
    # ------------------------------------------------------------------

    def restore_backup(self):
        """Restore the backup selected in the history treeview."""
        if not hasattr(self, 'backup_tree') or not self.backup_tree.winfo_exists():
            messagebox.showwarning("Not Available", "Please navigate to Data & Backup first.")
            return
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a backup to restore.")
            return

        # Retrieve file path from tags
        tags = self.backup_tree.item(selection[0], "tags")
        if not tags:
            messagebox.showerror("Error", "Could not determine backup file path.")
            return

        backup_file = tags[0]
        if not os.path.exists(backup_file):
            messagebox.showerror("File Not Found",
                                 f"Backup file not found:\n{backup_file}")
            return

        self._confirm_and_restore(backup_file)

    def import_backup_file(self):
        """Import and restore from a user-selected backup file."""
        filename = filedialog.askopenfilename(
            title="Select Backup File",
            filetypes=[("Zip backups", "*.zip"), ("All files", "*.*")],
        )
        if not filename:
            return
        self._confirm_and_restore(filename)

    def _confirm_and_restore(self, backup_file):
        """Validate, confirm, and restore from a backup ZIP."""
        # Validate the ZIP first
        try:
            validation = self._validate_backup_zip(backup_file)
        except Exception as e:
            messagebox.showerror("Invalid Backup", f"Backup validation failed:\n{e}")
            return

        file_list = "\n".join(f"  - {f}" for f in validation["files"])
        if not messagebox.askyesno(
            "Confirm Restore",
            f"WARNING: This will replace ALL current data.\n\n"
            f"Backup: {os.path.basename(backup_file)}\n"
            f"Created: {validation.get('created_at', 'Unknown')}\n"
            f"Version: {validation.get('version', 'Unknown')}\n"
            f"Files:\n{file_list}\n\n"
            f"This action cannot be undone. Continue?",
        ):
            return

        try:
            self._close_db_connections()
            self._perform_restore(backup_file)
            self._log_backup("restore", "success", backup_file)
            messagebox.showinfo(
                "Restore Complete",
                "Backup restored successfully.\n\n"
                "Please restart the application for changes to take effect.",
            )
        except zipfile.BadZipFile:
            messagebox.showerror("Restore Failed",
                                 "The backup file is corrupt or not a valid ZIP archive.")
        except PermissionError as e:
            messagebox.showerror("Restore Failed",
                                 f"Permission denied — a database file may be locked:\n{e}")
        except Exception as e:
            logger.exception("Failed to restore backup")
            messagebox.showerror("Restore Failed", f"Could not restore backup:\n{e}")

    def _validate_backup_zip(self, backup_file):
        """Validate a backup ZIP and return its metadata.

        Raises ValueError on integrity failure.
        """
        if not zipfile.is_zipfile(backup_file):
            raise ValueError("Not a valid ZIP file")

        with zipfile.ZipFile(backup_file, "r") as zf:
            names = zf.namelist()

            if "backup_metadata.json" not in names:
                # Legacy backup without metadata — allow but warn
                db_names = [n for n in names if n.endswith(".db")]
                return {"files": db_names, "version": "Unknown",
                        "created_at": "Unknown", "legacy": True}

            meta = json.loads(zf.read("backup_metadata.json"))

            # Verify integrity hash
            integrity_parts = []
            for fname in sorted(meta.get("files", [])):
                if fname in names:
                    h = hashlib.sha256(zf.read(fname)).hexdigest()
                    integrity_parts.append(h)

            expected_hash = meta.get("integrity_hash", "")
            actual_hash = hashlib.sha256(
                "".join(integrity_parts).encode()
            ).hexdigest()

            if expected_hash and actual_hash != expected_hash:
                raise ValueError(
                    "Integrity check failed — backup may be corrupted. "
                    f"Expected {expected_hash[:12]}..., got {actual_hash[:12]}..."
                )

            return meta

    def _perform_restore(self, backup_file):
        """Extract validated backup ZIP into the working directory."""
        with zipfile.ZipFile(backup_file, "r") as zf:
            for name in zf.namelist():
                if name.endswith(".db"):
                    # Strip any path prefix (e.g. "company_*.db" → original name)
                    target_name = name
                    # Handle legacy naming: company_foo.db → foo.db
                    if name.startswith("company_") and name != "company.db":
                        target_name = name[len("company_"):]
                    # Handle legacy naming: users_backup.db → users.db
                    if name.endswith("_backup.db"):
                        target_name = name.replace("_backup.db", ".db")
                    zf.extract(name, ".")
                    if target_name != name:
                        extracted = os.path.join(".", name)
                        final = os.path.join(".", target_name)
                        if os.path.exists(final):
                            os.remove(final)
                        os.rename(extracted, final)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_backup(self):
        """Export a fresh backup to a user-chosen external location."""
        try:
            backup_file = self.perform_backup()
        except Exception as e:
            messagebox.showerror("Export Failed", f"Could not create backup:\n{e}")
            return

        if not backup_file:
            messagebox.showwarning("Export Failed", "No database files to export.")
            return

        dest = filedialog.asksaveasfilename(
            title="Export Backup",
            defaultextension=".zip",
            initialfile=os.path.basename(backup_file),
            filetypes=[("Zip files", "*.zip"), ("All files", "*.*")],
        )
        if not dest:
            return

        try:
            shutil.copy2(backup_file, dest)
            messagebox.showinfo("Export Complete", f"Backup exported to:\n{dest}")
        except Exception as e:
            logger.exception("Failed to export backup")
            messagebox.showerror("Export Failed", f"Could not export:\n{e}")

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def cleanup_old_backups(self):
        """Clean up old backups keeping only the most recent."""
        backup_dir = self.get_backup_directory()
        if not os.path.exists(backup_dir):
            messagebox.showinfo("No Backups", "No backup directory found.")
            return

        zips = sorted(
            glob.glob(os.path.join(backup_dir, "cashbook_backup_*.zip")),
            key=os.path.getmtime, reverse=True,
        )
        if len(zips) <= 1:
            messagebox.showinfo("No Backups", "No old backups to clean up.")
            return

        if messagebox.askyesno(
            "Cleanup Backups",
            f"Found {len(zips)} backup(s).\n\nDelete all except the most recent?",
        ):
            deleted = 0
            for z in zips[1:]:
                try:
                    os.remove(z)
                    deleted += 1
                except Exception as e:
                    logger.error(f"Failed to delete {z}: {e}")
            messagebox.showinfo("Cleanup Complete",
                                f"Deleted {deleted} old backup(s). Kept most recent.")
            self.load_backup_history()

    def _create_backup_settings(self):
        """Create backup configuration section."""
        section = ttk.Labelframe(self.content_frame, text="Backup Settings", padding=15)
        section.pack(fill="x", pady=(0, 20))

        grid = ttk.Frame(section)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        ttk.Checkbutton(grid, text="Enable automatic backups",
                         variable=self.backup_auto_enabled_var).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=4)

        ttk.Label(grid, text="Backup Frequency:").grid(row=1, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(grid, textvariable=self.backup_frequency_var,
                      values=["Hourly", "Daily", "Weekly", "Monthly"],
                      state="readonly", width=20).grid(row=1, column=1, sticky="e", pady=6)

        ttk.Label(grid, text="Keep Backups For:").grid(row=2, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(grid, textvariable=self.backup_retention_var,
                      values=["7 days", "30 days", "90 days", "1 year", "Forever"],
                      state="readonly", width=20).grid(row=2, column=1, sticky="e", pady=6)

        ttk.Label(grid, text="Backup Location:").grid(row=3, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Entry(grid, textvariable=self.backup_location_var, width=30).grid(
            row=3, column=1, sticky="ew", pady=6)

    def _create_db_maintenance(self):
        """Create database maintenance section."""
        section = ttk.Labelframe(self.content_frame, text="Database Maintenance", padding=15)
        section.pack(fill="x", pady=(0, 20))

        grid = ttk.Frame(section)
        grid.pack(fill="x")

        ttk.Checkbutton(grid, text="Auto-optimize database weekly",
                         variable=self.auto_optimize_var).pack(anchor="w", pady=3)
        ttk.Checkbutton(grid, text="Auto-vacuum database",
                         variable=self.auto_vacuum_var).pack(anchor="w", pady=3)

        ttk.Separator(section).pack(fill="x", pady=8)

        btn_frame = ttk.Frame(section)
        btn_frame.pack(fill="x")

        for text, cmd, style in [
            ("Optimize", self.optimize_database, "info-outline"),
            ("Vacuum", self.vacuum_database, "info-outline"),
            ("Repair", self.repair_database, "warning-outline"),
        ]:
            ttk.Button(btn_frame, text=text, command=cmd, bootstyle=style).pack(
                side="left", padx=(0, 8))

        self.db_size_label = ttk.Label(section, text="Database size: Calculating...")
        self.db_size_label.pack(anchor="w", pady=(8, 1))
        self.last_optimize_label = ttk.Label(section, text="Last optimization: Never")
        self.last_optimize_label.pack(anchor="w", pady=1)

        self.update_database_info()

    def get_actual_backup_history(self):
        """Return backup history as (date, size, type, status) tuples for dialogs."""
        scan = self._scan_backup_files()
        return [(date, size, btype, status) for _path, date, size, btype, status in scan]

    def delete_old_backups(self):
        """Delete old backup files to free up space."""
        delete_dialog = BackupDeletionDialog(self)
        delete_dialog.show()
        if hasattr(delete_dialog, 'deletions_made') and delete_dialog.deletions_made:
            self.load_backup_history()

    def schedule_backup(self):
        """Schedule automatic backups."""
        dialog = BackupScheduleDialog(self)
        dialog.show()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _collect_db_files(self):
        """Collect all database files that should be backed up."""
        db_files = []
        for name in ("users.db", "settings.db"):
            if os.path.exists(name):
                db_files.append(name)

        # Company databases
        for f in glob.glob("*.db"):
            if f not in ("users.db", "settings.db", "qif_patterns.db"):
                db_files.append(f)

        return db_files

    def _close_db_connections(self):
        """Attempt to close open database connections before backup/restore."""
        try:
            from utils.db_utils import close_all_connections
            close_all_connections()
        except (ImportError, AttributeError):
            pass
        # Also try WAL checkpoint to flush pending writes
        try:
            import sqlite3
            for db_file in self._collect_db_files():
                try:
                    conn = sqlite3.connect(db_file)
                    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                    conn.close()
                except Exception:
                    pass
        except Exception:
            pass

    def _get_app_version(self):
        """Get current application version string."""
        try:
            from version_info import get_version_string
            return get_version_string()
        except Exception:
            return "unknown"

    def _log_backup(self, action, status, path):
        """Log backup activity if activity logger is available."""
        try:
            from utils.activity_logger import ActivityLogger
            username = getattr(self, "current_username", "admin")
            # Use users.db for audit logging, not the backup file path
            db = getattr(self, 'db', None)
            audit_db = db.users_db if db else None
            ActivityLogger().log_backup_activity(
                user_id=username,
                backup_type=action,
                status=status,
                db_path=audit_db,
            )
        except Exception:
            pass


# Late imports to avoid circular dependencies
try:
    from view.admin.dialogs import BackupScheduleDialog, BackupDeletionDialog
except ImportError:
    pass
