"""Backup management section mixin for AdminFrame."""
import glob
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


class BackupMixin:
    """Backup management methods extracted from AdminFrame."""

    def backup_now(self):
        """Perform immediate backup"""
        try:
            # Ask user where to save backup
            backup_path = filedialog.askdirectory(title="Select Backup Location")
            if not backup_path:
                return

            # Create backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"cashbook_backup_{timestamp}"
            full_backup_path = os.path.join(backup_path, backup_name)

            # Create backup directory
            os.makedirs(full_backup_path, exist_ok=True)

            # Copy all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to backup.")
                return

            # Copy files
            for db_file in db_files:
                try:
                    dest_file = os.path.join(full_backup_path, os.path.basename(db_file))
                    shutil.copy2(db_file, dest_file)
                except Exception as e:
                    logger.error(f"Failed to backup {db_file}: {e}")

            # Copy settings files
            settings_files = ['app_settings.json', 'user_preferences.json']
            for settings_file in settings_files:
                if os.path.exists(settings_file):
                    try:
                        shutil.copy2(settings_file, full_backup_path)
                    except Exception as e:
                        logger.error(f"Failed to backup {settings_file}: {e}")

            messagebox.showinfo("Backup Complete",
                                f"Backup completed successfully!\n\nLocation: {full_backup_path}\n"
                                f"Files backed up: {len(db_files)} databases + settings")

        except Exception as e:
            logger.exception("Failed to create backup")

            messagebox.showerror("Backup Error", "Could not create backup. Please try again.")

    def cleanup_old_backups(self):
        """Clean up old backups based on retention setting"""
        backup_location = self.backup_location_var.get() if hasattr(self, 'backup_location_var') else os.path.join(".", "backups")
        if not os.path.exists(backup_location):
            messagebox.showinfo("No Backups", "No backup directory found.")
            return

        # List backup folders
        backup_dirs = [d for d in os.listdir(backup_location)
                       if os.path.isdir(os.path.join(backup_location, d)) and d.startswith("cashbook_backup_")]

        if not backup_dirs:
            messagebox.showinfo("No Backups", "No backup folders found to clean up.")
            return

        if messagebox.askyesno("Cleanup Backups",
                               f"Found {len(backup_dirs)} backup(s) in {backup_location}.\n\n"
                               "Delete all except the most recent?"):
            try:
                backup_dirs.sort(reverse=True)
                deleted = 0
                for d in backup_dirs[1:]:  # Keep the most recent
                    shutil.rmtree(os.path.join(backup_location, d))
                    deleted += 1
                messagebox.showinfo("Cleanup Complete", f"Deleted {deleted} old backup(s). Kept most recent.")
            except Exception as e:
                logger.exception("Failed to clean up backups")

                messagebox.showerror("Cleanup Error", "Could not clean up old backups. Please try again.")

    def create_backup_management(self):
        """Create backup management interface"""
        # Backup status
        self.create_backup_status()

        # Backup actions
        self.create_backup_actions()

        # Backup history
        self.create_backup_history()

        # Restore options
        self.create_restore_options()

    def create_backup_status(self):
        """Create backup status section"""
        status_frame = ttk.Labelframe(self.content_frame, text="Backup Status",
                                      padding=15)
        status_frame.pack(fill="x", pady=(0, 20))

        # Status grid
        status_grid = ttk.Frame(status_frame)
        status_grid.pack(fill="x")

        # Configure grid
        for i in range(3):
            status_grid.grid_columnconfigure(i, weight=1)

        # Last backup — scan backup directory for most recent file
        backup_dir = self.backup_location_var.get() if hasattr(self, 'backup_location_var') else os.path.join(".", "backups")
        last_backup = "Never"
        backup_size = "0 B"
        try:
            if os.path.exists(backup_dir):
                backup_files = []
                for f in os.listdir(backup_dir):
                    fp = os.path.join(backup_dir, f)
                    if os.path.isfile(fp) or os.path.isdir(fp):
                        backup_files.append(fp)
                if backup_files:
                    newest = max(backup_files, key=os.path.getmtime)
                    mod_time = datetime.fromtimestamp(os.path.getmtime(newest))
                    last_backup = mod_time.strftime("%Y-%m-%d %H:%M")
                    # Calculate total backup size
                    total_size = sum(
                        os.path.getsize(os.path.join(dp, fn))
                        for dp, _, fns in os.walk(backup_dir)
                        for fn in fns
                    )
                    if total_size < 1024:
                        backup_size = f"{total_size} B"
                    elif total_size < 1024 * 1024:
                        backup_size = f"{total_size / 1024:.1f} KB"
                    else:
                        backup_size = f"{total_size / (1024 * 1024):.1f} MB"
        except Exception:
            pass

        self.create_mini_stat(status_grid, "Last Backup", last_backup, 0, 0)
        self.create_mini_stat(status_grid, "Backup Size", backup_size, 0, 1)

        # Backup location
        backup_location = backup_dir if os.path.exists(backup_dir) else "Not configured"
        self.create_mini_stat(status_grid, "Location", backup_location, 0, 2)

    def create_backup_actions(self):
        """Create backup action buttons"""
        actions_frame = ttk.Labelframe(self.content_frame, text="Backup Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        # Action buttons grid
        btn_grid = ttk.Frame(actions_frame)
        btn_grid.pack(fill="x")

        # Configure grid
        for i in range(3):
            btn_grid.grid_columnconfigure(i, weight=1)

        # Create backup button
        backup_btn = ttk.Button(btn_grid, text="Create Backup Now",
                                command=self.create_backup_now,
                                bootstyle="success", width=20)
        backup_btn.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        # Schedule backup button
        schedule_btn = ttk.Button(btn_grid, text="Schedule Backup",
                                  command=self.schedule_backup,
                                  bootstyle="info-outline", width=20)
        schedule_btn.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # Export backup button
        export_btn = ttk.Button(btn_grid, text="Export Backup",
                                command=self.export_backup,
                                bootstyle="secondary-outline", width=20)
        export_btn.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        add_tooltip(backup_btn, "Create an immediate backup of all data")
        add_tooltip(schedule_btn, "Set up automatic backup schedule")
        add_tooltip(export_btn, "Export backup to external location")

    def create_backup_history(self):
        """Create backup history section"""
        history_frame = ttk.Labelframe(self.content_frame, text="Backup History",
                                       padding=15)
        history_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Backup history treeview
        columns = ("date", "size", "type", "status")
        self.backup_tree = ttk.Treeview(history_frame, columns=columns, show="headings",
                                        height=8)

        # Configure columns
        self.backup_tree.heading("date", text="Date & Time")
        self.backup_tree.heading("size", text="Size")
        self.backup_tree.heading("type", text="Type")
        self.backup_tree.heading("status", text="Status")

        self.backup_tree.column("date", width=150)
        self.backup_tree.column("size", width=100)
        self.backup_tree.column("type", width=100)
        self.backup_tree.column("status", width=100)

        # Scrollbar
        backup_scroll = ttk.Scrollbar(history_frame, orient="vertical",
                                      command=self.backup_tree.yview)
        self.backup_tree.configure(yscrollcommand=backup_scroll.set)

        # Pack treeview
        self.backup_tree.pack(side="left", fill="both", expand=True)
        backup_scroll.pack(side="right", fill="y")

        # Load backup history
        self.load_backup_history()

    def create_restore_options(self):
        """Create restore options section"""
        restore_frame = ttk.Labelframe(self.content_frame, text="Restore Options",
                                       padding=15)
        restore_frame.pack(fill="x")

        # Restore instructions
        instruction_text = ("Select a backup from the history above and click 'Restore' to "
                            "recover your data. Warning: This will replace current data.")

        instruction_label = ttk.Label(restore_frame, text=instruction_text,
                                      font=("TkDefaultFont", 10), wraplength=600)
        instruction_label.pack(pady=(0, 15))

        # Restore buttons
        restore_btn_frame = ttk.Frame(restore_frame)
        restore_btn_frame.pack(fill="x")

        # Restore selected backup
        restore_btn = ttk.Button(restore_btn_frame, text="Restore Selected",
                                 command=self.restore_backup,
                                 bootstyle="warning", width=20)
        restore_btn.pack(side="left", padx=(0, 10))

        # Import backup from file
        import_backup_btn = ttk.Button(restore_btn_frame, text="Import Backup File",
                                       command=self.import_backup_file,
                                       bootstyle="info-outline", width=20)
        import_backup_btn.pack(side="left", padx=(0, 10))

        # Delete old backups button
        delete_backup_btn = ttk.Button(restore_btn_frame, text="Delete Old Backups",
                                       command=self.delete_old_backups,
                                       bootstyle="danger-outline", width=20)
        delete_backup_btn.pack(side="left")

        add_tooltip(restore_btn, "Restore the selected backup (WARNING: replaces current data)")
        add_tooltip(import_backup_btn, "Import a backup file from external source")
        add_tooltip(delete_backup_btn, "Delete old backup files to free up space")

    def load_backup_history(self):
        """Load backup history into treeview"""
        # Clear existing items
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)

        # Load actual backup files from backup directory
        backup_history = self.get_actual_backup_history()

        if not backup_history:
            # If no backups exist, show a message
            self.backup_tree.insert("", "end", values=("No backups found", "-", "-", "Ready"))
        else:
            for date, size, backup_type, status in backup_history:
                self.backup_tree.insert("", "end", values=(date, size, backup_type, status))

    def get_actual_backup_history(self):
        """Get actual backup files from backup directory"""
        backup_history = []

        try:
            # Get backup directory from settings
            backup_dir = self.get_backup_directory()

            if not os.path.exists(backup_dir):
                return backup_history

            # Look for backup files (*.db, *.backup, *.sql, *.zip)
            backup_patterns = [
                os.path.join(backup_dir, "*.db"),
                os.path.join(backup_dir, "*.backup"),
                os.path.join(backup_dir, "*.sql"),
                os.path.join(backup_dir, "*.zip"),
                os.path.join(backup_dir, "backup_*.db"),
                os.path.join(backup_dir, "*_backup.db"),
            ]

            backup_files = []
            for pattern in backup_patterns:
                backup_files.extend(glob.glob(pattern))

            # Sort by modification time (newest first)
            backup_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)

            for file_path in backup_files:
                try:
                    # Get file stats
                    stat = os.stat(file_path)
                    file_size = stat.st_size
                    mod_time = datetime.fromtimestamp(stat.st_mtime)

                    # Format file size
                    if file_size < 1024:
                        size_str = f"{file_size} B"
                    elif file_size < 1024 * 1024:
                        size_str = f"{file_size / 1024:.1f} KB"
                    else:
                        size_str = f"{file_size / (1024 * 1024):.1f} MB"

                    # Format date
                    date_str = mod_time.strftime("%Y-%m-%d %H:%M:%S")

                    # Determine backup type
                    file_name = os.path.basename(file_path).lower()
                    if "full" in file_name or file_name.endswith(".db"):
                        backup_type = "Full"
                    elif "incremental" in file_name:
                        backup_type = "Incremental"
                    else:
                        backup_type = "Auto"

                    backup_history.append((date_str, size_str, backup_type, "Completed"))

                except Exception as e:
                    logger.error(f"Error processing backup file {file_path}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error loading backup history: {e}")

        return backup_history

    def get_backup_directory(self):
        """Get backup directory from settings"""
        try:
            # Try to load from settings file
            if hasattr(self, 'backup_location_var') and self.backup_location_var.get():
                return self.backup_location_var.get()

            # Try to load from settings.db
            try:
                backup_dir = SettingsManager().get('backup_location', '')
                if backup_dir and os.path.exists(backup_dir):
                    return backup_dir
            except Exception:
                pass

            # Default backup directory
            default_backup_dir = os.path.join(os.getcwd(), "backups")
            if not os.path.exists(default_backup_dir):
                os.makedirs(default_backup_dir, exist_ok=True)
            return default_backup_dir

        except Exception as e:
            logger.error(f"Error getting backup directory: {e}")
            return os.path.join(os.getcwd(), "backups")

    def create_backup_now(self):
        """Create an immediate backup"""
        if messagebox.askyesno("Create Backup", "This will create a backup of all your data. Continue?"):
            try:
                # Create backup
                backup_result = self.perform_backup()
                if backup_result:
                    messagebox.showinfo("Backup Complete",
                                        f"Backup created successfully!\n\nLocation: {backup_result}")
                    # Reload backup history to show new backup
                    self.load_backup_history()
                else:
                    messagebox.showerror("Backup Failed", "Failed to create backup. Please check logs for details.")
            except Exception as e:
                logger.exception("Error creating backup")

                messagebox.showerror("Backup Error", "Could not create backup. Please try again.")

    def perform_backup(self):
        """Perform the actual backup operation"""
        try:
            # Get backup directory
            backup_dir = self.get_backup_directory()

            # Create backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"cashbook_backup_{timestamp}.db"
            backup_path = os.path.join(backup_dir, backup_filename)

            # Find all database files to backup
            db_files = []

            # Main databases
            if os.path.exists("users.db"):
                db_files.append(("users.db", "users_backup.db"))
            if os.path.exists("company.db"):
                db_files.append(("company.db", "company_backup.db"))
            if os.path.exists("settings.db"):
                db_files.append(("settings.db", "settings_backup.db"))

            # Company-specific databases
            company_dbs = glob.glob("*.db")
            for db_file in company_dbs:
                if db_file not in ["users.db", "company.db", "settings.db"]:
                    db_files.append((db_file, f"company_{db_file}"))

            if not db_files:
                logger.info("No database files found to backup")
                return None

            # Create a combined backup
            combined_backup_path = os.path.join(backup_dir, f"full_backup_{timestamp}.zip")

            with zipfile.ZipFile(combined_backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for source_file, archive_name in db_files:
                    if os.path.exists(source_file):
                        zipf.write(source_file, archive_name)

                # settings.db is already included in db_files above

            logger.info(f"Backup created: {combined_backup_path}")
            return combined_backup_path

        except Exception as e:
            logger.error(f"Error creating backup: {e}")
            return None

    def schedule_backup(self):
        """Schedule automatic backups"""
        dialog = BackupScheduleDialog(self)
        dialog.show()

    def export_backup(self):
        """Export backup to external location"""
        # Create a fresh backup first
        backup_file = self.create_full_backup()
        if not backup_file:
            messagebox.showwarning("Export Failed", "Could not create backup to export.")
            return

        # Ask user where to save
        dest = filedialog.asksaveasfilename(
            title="Export Backup",
            defaultextension=".zip",
            initialfile=os.path.basename(backup_file),
            filetypes=[("Zip files", "*.zip"), ("All files", "*.*")]
        )

        if dest:
            try:
                shutil.copy2(backup_file, dest)
                messagebox.showinfo("Export Complete", f"Backup exported to:\n{dest}")
            except Exception as e:
                logger.exception("Failed to export")

                messagebox.showerror("Export Error", "Could not export. Please try again.")

    def restore_backup(self):
        """Restore selected backup from the backup tree"""
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a backup to restore.")
            return

        # Get file path from tree item
        item_values = self.backup_tree.item(selection[0], 'values')
        if not item_values or len(item_values) < 4:
            messagebox.showerror("Error", "Could not determine backup file path.")
            return

        backup_file = item_values[3] if len(item_values) > 3 else item_values[0]

        if not os.path.exists(backup_file):
            messagebox.showerror("File Not Found", f"Backup file not found: {backup_file}")
            return

        if not messagebox.askyesno("Confirm Restore",
                                   f"WARNING: This will replace all current data with the selected backup.\n\n"
                                   f"File: {os.path.basename(backup_file)}\n\n"
                                   "This action cannot be undone. Continue?"):
            return

        try:
            self._perform_restore(backup_file)
            messagebox.showinfo("Restore Complete",
                                "Backup restored successfully.\n\nPlease restart the application for changes to take effect.")
        except Exception as e:
            logger.exception("Failed to restore backup")

            messagebox.showerror("Restore Error", "Could not restore backup. Please try again.")

    def _perform_restore(self, backup_file):
        """Perform the actual restore from a backup file"""
        if backup_file.endswith('.zip'):
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                for name in zipf.namelist():
                    # Only restore known file types
                    if name.endswith(('.db', '.sqlite', '.sqlite3', '.json')):
                        zipf.extract(name, ".")
        elif backup_file.endswith(('.db', '.sqlite', '.sqlite3')):
            # Single database file — try to match to existing
            base_name = os.path.basename(backup_file)
            if os.path.exists(base_name):
                shutil.copy2(backup_file, base_name)
            else:
                shutil.copy2(backup_file, ".")

    def import_backup_file(self):
        """Import backup from file"""
        filename = filedialog.askopenfilename(
            title="Select Backup File",
            filetypes=[("Zip backups", "*.zip"), ("Database files", "*.db"),
                       ("All files", "*.*")]
        )

        if not filename:
            return

        if not messagebox.askyesno("Import Backup",
                                   f"Import and restore from:\n{os.path.basename(filename)}?\n\n"
                                   "This will replace current data."):
            return

        try:
            self._perform_restore(filename)
            messagebox.showinfo("Import Complete",
                                "Backup imported successfully.\n\nPlease restart the application for changes to take effect.")
        except Exception as e:
            logger.exception("Failed to import backup")

            messagebox.showerror("Import Error", "Could not import backup. Please try again.")

    def delete_old_backups(self):
        """Delete old backup files to free up space"""
        # Create backup deletion dialog
        delete_dialog = BackupDeletionDialog(self)
        delete_dialog.show()

        # Refresh backup history if deletions were made
        if hasattr(delete_dialog, 'deletions_made') and delete_dialog.deletions_made:
            self.load_backup_history()


# Late imports to avoid circular dependencies — these classes are defined in admin_frame.py
# and will be available at runtime because admin_frame.py is always loaded first.
try:
    from view.admin.dialogs import BackupScheduleDialog, BackupDeletionDialog
except ImportError:
    pass
