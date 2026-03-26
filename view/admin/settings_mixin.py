"""System Settings section mixin for AdminFrame."""
import logging
import os
import threading
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import (
    INFO,
    SECONDARY,
    SUCCESS,
    WARNING,
)

from model.application_settings import SettingsManager
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class SettingsMixin:
    """System-settings methods extracted from AdminFrame."""

    def _mark_settings_dirty(self, *args):
        """Mark settings as modified (dirty) whenever a settings variable changes"""
        self._settings_dirty = True

    def create_system_settings(self):
        """Create system settings interface with sub-sections"""
        # Guard: content_frame must exist before building the notebook.
        if not hasattr(self, 'content_frame') or not self.content_frame.winfo_exists():
            logger.info("create_system_settings: content_frame not available, skipping")
            return

        # Reset dirty flag when entering settings (treat current state as "saved baseline")
        self._settings_dirty = False

        # Attach write-traces to all settings variables so any change marks dirty
        _settings_vars = [
            self.autosave_var, self.retention_var, self.currency_var,
            self.date_format_var, self.auto_save_var, self.confirm_delete_var,
            self.show_tooltips_var, self.theme_var, self.font_size_var,
            self.font_family_var, self.display_tooltips_var,
            self.show_status_bar_var, self.animated_transitions_var,
            self.button_style_var, self.session_timeout_var,
            self.password_complexity_var, self.enable_2fa,
            self.backup_auto_enabled_var, self.backup_frequency_var,
            self.backup_retention_var, self.backup_location_var,
            self.auto_optimize_var, self.auto_vacuum_var,
            self.cache_size_var, self.memory_limit_var,
            self.lazy_loading_var, self.compression_var,
            self.parallel_processing_var, self.debug_mode,
            self.performance_monitoring, self.auto_updates,
            self.deleted_account_recovery, self.show_tips,
            self.require_strong_passwords,
        ]
        self._settings_trace_ids = []
        for var in _settings_vars:
            try:
                trace_id = var.trace_add('write', self._mark_settings_dirty)
                self._settings_trace_ids.append((var, trace_id))
            except Exception:
                pass

        # Create notebook for settings tabs
        self.settings_notebook = ttk.Notebook(self.content_frame)
        self.settings_notebook.pack(fill="both", expand=True, padx=20, pady=20)

        # Create settings tabs — each is guarded inside its own method
        tab_creators = [
            self.create_general_settings_tab,
            self.create_display_settings_tab,
            self.create_security_settings_tab,
            self.create_backup_settings_tab,
            self.create_database_settings_tab,
            self.create_performance_settings_tab,
            self.create_cloud_settings_tab,
            self.create_advanced_settings_tab,
        ]
        for creator in tab_creators:
            try:
                creator()
            except Exception as e:
                logger.error(f"Error creating settings tab ({creator.__name__}): {e}")

        # Save settings button at the bottom
        self.create_save_settings_button()

    def on_theme_changed(self, event=None):
        """Handle theme change — reconfigure styles and refresh UI"""
        new_theme = self.theme_var.get()
        try:
            # Apply the new theme via the root window's style
            self.winfo_toplevel().style.theme_use(new_theme)

            # Reconfigure custom styles with theme-aware colors
            self.configure_styles()

            # Update canvas background
            colors = self._get_theme_colors()
            if hasattr(self, 'content_canvas') and self.content_canvas.winfo_exists():
                self.content_canvas.configure(bg=colors['canvas_bg'])

            # Rebuild the entire admin frame to apply new colors everywhere
            self._rebuild_admin_ui()

            messagebox.showinfo("Theme Changed", f"Theme changed to {new_theme}.")
        except Exception as e:
            logger.exception("Failed to apply theme")

            messagebox.showerror("Theme Error", "Could not apply theme. Please try again.")

    def _rebuild_admin_ui(self):
        """Rebuild the admin UI after a theme change to apply new colors"""
        try:
            # Destroy all children and rebuild
            for widget in self.winfo_children():
                widget.destroy()

            # Reinitialize the layout
            self.grid_rowconfigure(0, weight=1)
            self.grid_columnconfigure(1, weight=1)

            # Main layout
            main_container = ttk.Frame(self)
            main_container.grid(row=0, column=0, sticky="nsew", columnspan=2)
            main_container.grid_rowconfigure(0, weight=1)
            main_container.grid_columnconfigure(1, weight=1)

            # Recreate sidebar and content area
            self.create_modern_sidebar(main_container)
            self.create_modern_content_area(main_container)

            # Show the current section (or default to overview)
            current = self.current_section
            self.current_section = None  # Reset so show_section doesn't skip it
            self.show_section(current or "overview")
        except Exception as e:
            logger.error(f"Error rebuilding admin UI: {e}")

    def optimize_database(self):
        """Optimize database (runs in background thread)"""
        try:
            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to optimize.")
                return

            # Confirm optimization
            if not messagebox.askyesno("Confirm Optimization",
                                       f"This will optimize {len(db_files)} database(s).\n"
                                       "This may take a few minutes. Continue?"):
                return

            def _optimize_worker():
                optimized_count = 0
                for db_file in db_files:
                    try:
                        with get_db_connection(db_file) as (conn, cursor):
                            cursor.execute("ANALYZE")
                            cursor.execute("REINDEX")
                            conn.commit()
                            optimized_count += 1
                    except Exception as e:
                        logger.error(f"Failed to optimize {db_file}: {e}")

                def _schedule_optimize_complete(count=optimized_count, total=len(db_files)):
                    try:
                        if self.winfo_exists():
                            self._on_optimize_complete(count, total)
                    except Exception:
                        pass
                self.after(0, _schedule_optimize_complete)

            thread = threading.Thread(target=_optimize_worker, daemon=True)
            thread.start()

        except Exception as e:
            logger.exception("Failed to optimize databases")

            messagebox.showerror("Optimization Error", "Could not optimize databases. Please try again.")

    def _on_optimize_complete(self, optimized_count, total_count):
        """Handle optimization completion on main thread"""
        messagebox.showinfo("Optimization Complete",
                            f"Successfully optimized {optimized_count} of {total_count} databases.")
        self.update_database_info()

    def vacuum_database(self):
        """Vacuum database (runs in background thread)"""
        try:
            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to vacuum.")
                return

            # Confirm vacuum operation
            if not messagebox.askyesno("Confirm Vacuum",
                                       f"This will vacuum {len(db_files)} database(s) to reclaim space.\n"
                                       "This may take a few minutes. Continue?"):
                return

            def _vacuum_worker():
                vacuumed_count = 0
                total_space_saved = 0

                for db_file in db_files:
                    try:
                        # Get file size before vacuum
                        size_before = os.path.getsize(db_file)

                        with get_db_connection(db_file) as (conn, cursor):

                            # Run vacuum command
                            cursor.execute("VACUUM")

                            conn.commit()

                        # Get file size after vacuum
                        size_after = os.path.getsize(db_file)
                        space_saved = size_before - size_after
                        total_space_saved += space_saved

                        vacuumed_count += 1

                    except Exception as e:
                        logger.error(f"Failed to vacuum {db_file}: {e}")

                def _schedule_vacuum_complete(count=vacuumed_count, total=len(db_files), saved=total_space_saved):
                    try:
                        if self.winfo_exists():
                            self._on_vacuum_complete(count, total, saved)
                    except Exception:
                        pass
                self.after(0, _schedule_vacuum_complete)

            thread = threading.Thread(target=_vacuum_worker, daemon=True)
            thread.start()

        except Exception as e:
            logger.exception("Failed to vacuum databases")

            messagebox.showerror("Vacuum Error", "Could not vacuum databases. Please try again.")

    def _on_vacuum_complete(self, vacuumed_count, total_count, total_space_saved):
        """Handle vacuum completion on main thread"""
        # Format space saved
        if total_space_saved > 1024 * 1024:
            space_str = f"{total_space_saved / (1024 * 1024):.1f} MB"
        elif total_space_saved > 1024:
            space_str = f"{total_space_saved / 1024:.1f} KB"
        else:
            space_str = f"{total_space_saved} bytes"

        messagebox.showinfo("Vacuum Complete",
                            f"Successfully vacuumed {vacuumed_count} of {total_count} databases.\n"
                            f"Space reclaimed: {space_str}")

        # Update database info display
        self.update_database_info()

    def repair_database(self):
        """Repair database (runs in background thread)"""
        try:
            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to repair.")
                return

            # Confirm repair operation
            if not messagebox.askyesno("Confirm Repair",
                                       f"This will attempt to repair {len(db_files)} database(s).\n"
                                       "This operation will check for corruption and fix issues. Continue?"):
                return

            def _repair_worker():
                repaired_count = 0
                issues_found = 0

                for db_file in db_files:
                    try:
                        with get_db_connection(db_file) as (conn, cursor):

                            # Check database integrity
                            cursor.execute("PRAGMA integrity_check")
                            integrity_result = cursor.fetchall()

                            if integrity_result and integrity_result[0][0] != "ok":
                                issues_found += 1

                                # Attempt to repair by rebuilding indexes
                                cursor.execute("REINDEX")

                                # Re-check integrity
                                cursor.execute("PRAGMA integrity_check")
                                new_result = cursor.fetchall()

                                if new_result and new_result[0][0] == "ok":
                                    repaired_count += 1

                            conn.commit()

                    except Exception as e:
                        logger.error(f"Failed to repair {db_file}: {e}")

                def _schedule_repair_complete(repaired=repaired_count, issues=issues_found, total=len(db_files)):
                    try:
                        if self.winfo_exists():
                            self._on_repair_complete(repaired, issues, total)
                    except Exception:
                        pass
                self.after(0, _schedule_repair_complete)

            thread = threading.Thread(target=_repair_worker, daemon=True)
            thread.start()

        except Exception as e:
            logger.exception("Failed to repair databases")

            messagebox.showerror("Repair Error", "Could not repair databases. Please try again.")

    def _on_repair_complete(self, repaired_count, issues_found, total_count):
        """Handle repair completion on main thread"""
        if issues_found == 0:
            messagebox.showinfo("Repair Complete",
                                f"All {total_count} databases are healthy. No repairs needed.")
        else:
            messagebox.showinfo("Repair Complete",
                                f"Found issues in {issues_found} database(s).\n"
                                f"Successfully repaired {repaired_count} database(s).")

        # Update database info display
        self.update_database_info()

    def update_database_info(self):
        """Update database information display"""
        try:
            total_size = 0
            total_tables = 0
            total_records = 0

            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            for db_file in db_files:
                try:
                    # Get file size
                    total_size += os.path.getsize(db_file)

                    # Get table and record counts
                    with get_db_connection(db_file) as (conn, cursor):

                        # Count tables
                        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
                        result = cursor.fetchone()
                        table_count = result[0] if result else 0
                        total_tables += table_count

                        # Count records in all tables
                        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                        tables = cursor.fetchall()

                        for table in tables:
                            table_name = table[0]
                            if not table_name.startswith('sqlite_'):  # Skip system tables
                                try:
                                    cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
                                    result = cursor.fetchone()
                                    record_count = result[0] if result else 0
                                    total_records += record_count
                                except Exception:
                                    pass  # Skip if table access fails

                except Exception as e:
                    logger.error(f"Failed to analyze {db_file}: {e}")

            # Format size
            if total_size > 1024 * 1024:
                size_str = f"{total_size / (1024 * 1024):.1f} MB"
            elif total_size > 1024:
                size_str = f"{total_size / 1024:.1f} KB"
            else:
                size_str = f"{total_size} bytes"

            # Update labels if they exist
            if hasattr(self, 'db_size_label'):
                self.db_size_label.config(text=f"Database size: {size_str}")
            if hasattr(self, 'db_tables_label'):
                self.db_tables_label.config(text=f"Tables: {total_tables}")
            if hasattr(self, 'db_records_label'):
                self.db_records_label.config(text=f"Records: {total_records:,}")
            if hasattr(self, 'last_optimize_label'):
                self.last_optimize_label.config(text="Last optimization: Just completed")

        except Exception as e:
            if hasattr(self, 'db_size_label'):
                self.db_size_label.config(text="Database size: Error calculating")
            if hasattr(self, 'last_optimize_label'):
                self.last_optimize_label.config(text="Last optimization: Error")
            logger.error(f"Failed to update database info: {e}")

    def create_save_settings_button(self):
        """Create save settings button"""
        save_frame = ttk.Frame(self.content_frame)
        save_frame.pack(fill="x", pady=20)

        save_button = ttk.Button(save_frame, text="Save All Settings",
                                 command=self.save_all_settings, bootstyle="success")
        save_button.pack(side="right", padx=20)

        reset_button = ttk.Button(save_frame, text="Reset to Defaults",
                                  command=self.reset_to_defaults, bootstyle="warning")
        reset_button.pack(side="right", padx=(0, 10))

    def save_all_settings(self):
        """Save all settings to configuration file"""
        try:
            # --- Input validation ---
            font_size_str = self.font_size_var.get().strip()
            try:
                font_size_val = int(font_size_str)
                if not (8 <= font_size_val <= 24):
                    raise ValueError("out of range")
            except (ValueError, TypeError):
                messagebox.showerror(
                    "Invalid Setting",
                    "Font size must be a number between 8 and 24."
                )
                return

            session_timeout_str = self.session_timeout_var.get().strip()
            if not session_timeout_str:
                messagebox.showerror(
                    "Invalid Setting",
                    "Session timeout cannot be empty."
                )
                return

            backup_location_str = self.backup_location_var.get().strip()
            invalid_chars = set('<>"|?*')
            if any(ch in invalid_chars for ch in backup_location_str):
                messagebox.showerror(
                    "Invalid Setting",
                    "Backup location contains invalid path characters: < > \" | ? *"
                )
                return
            # --- End validation ---

            settings = {
                # Application settings
                'autosave_interval': self.autosave_var.get(),
                'backup_retention': self.retention_var.get(),
                'base_currency': self.currency_var.get().split(' - ')[0].strip() or 'NZD',
                'date_format': self.date_format_var.get(),
                'auto_save': self.auto_save_var.get(),
                'confirm_delete': self.confirm_delete_var.get(),
                'show_tooltips': self.show_tooltips_var.get(),

                # Display settings
                'theme': self.theme_var.get(),
                'font_size': self.font_size_var.get(),
                'font_family': self.font_family_var.get(),
                'show_status_bar': self.show_status_bar_var.get(),
                'animated_transitions': self.animated_transitions_var.get(),
                'toolbar_style': self.button_style_var.get(),

                # Security settings
                'session_timeout': self.session_timeout_var.get(),
                'password_complexity': self.password_complexity_var.get(),
                'enable_2fa': self.enable_2fa.get(),

                # Backup settings
                'backup_auto_enabled': self.backup_auto_enabled_var.get(),
                'backup_frequency': self.backup_frequency_var.get(),
                'backup_retention_period': self.backup_retention_var.get(),
                'backup_location': self.backup_location_var.get(),

                # Database settings
                'auto_optimize': self.auto_optimize_var.get(),
                'auto_vacuum': self.auto_vacuum_var.get(),

                # Performance settings
                'cache_size': self.cache_size_var.get(),
                'memory_limit': self.memory_limit_var.get(),
                'lazy_loading': self.lazy_loading_var.get(),
                'compression': self.compression_var.get(),
                'parallel_processing': self.parallel_processing_var.get(),

                # Advanced settings
                'debug_mode': self.debug_mode.get(),
                'performance_monitoring': self.performance_monitoring.get(),
                'auto_updates': self.auto_updates.get(),
                'deleted_account_recovery': self.deleted_account_recovery.get(),

                # Additional settings
                # show_tips mapped to show_tooltips (already saved above)
                'require_strong_passwords': self.require_strong_passwords.get(),

                # Cloud settings
                'cloud_provider': self.cloud_provider_var.get(),
                'dropbox_key': self.dropbox_key_var.get(),
                'dropbox_secret': self.dropbox_secret_var.get(),
                'dropbox_token': self.dropbox_token_var.get(),
                'google_client_id': self.google_client_id_var.get(),
                'google_client_secret': self.google_client_secret_var.get(),
                'google_creds': self.google_creds_var.get(),
                'onedrive_client_id': self.onedrive_client_id_var.get(),
                'onedrive_client_secret': self.onedrive_client_secret_var.get(),
                'aws_access_key': self.aws_access_key_var.get(),
                'aws_secret_key': self.aws_secret_key_var.get(),
                'aws_bucket': self.aws_bucket_var.get(),
                'aws_region': self.aws_region_var.get(),
            }

            # Save to settings.db database instead of JSON

            settings_manager = SettingsManager()

            # Save all settings to the database (booleans as lowercase strings)
            for key, value in settings.items():
                if isinstance(value, bool):
                    settings_manager.set(key, str(value).lower())
                else:
                    settings_manager.set(key, value)

            self._settings_dirty = False
            messagebox.showinfo("Settings Saved", "All settings have been saved successfully to settings.db!")

        except Exception as e:
            logger.exception("Failed to save settings")

            messagebox.showerror("Error", "Could not save settings. Please try again.")

    def reset_to_defaults(self):
        """Reset all settings to default values"""
        if messagebox.askyesno("Reset Settings",
                               "Are you sure you want to reset all settings to defaults?\n\n"
                               "This will lose all your current preferences."):
            try:
                # Reset all variables to default values
                self.autosave_var.set("5 minutes")
                self.retention_var.set("30 days")
                self.currency_var.set("NZD")
                self.date_format_var.set("DD/MM/YYYY")
                self.auto_save_var.set(True)
                self.confirm_delete_var.set(True)
                self.show_tooltips_var.set(True)

                # Display settings
                self.theme_var.set("litera")
                self.font_size_var.set("10")
                self.font_family_var.set("TkDefaultFont")
                self.display_tooltips_var.set(True)
                self.show_status_bar_var.set(True)
                self.animated_transitions_var.set(True)
                self.button_style_var.set("icon_text")

                # Security settings
                self.session_timeout_var.set("30 minutes")
                self.password_complexity_var.set("Medium")
                self.enable_2fa.set(False)

                # Backup settings
                self.backup_auto_enabled_var.set(True)
                self.backup_frequency_var.set("Daily")
                self.backup_retention_var.set("30 days")
                self.backup_location_var.set(os.path.join(".", "backups"))

                # Database settings
                self.auto_optimize_var.set(True)
                self.auto_vacuum_var.set(True)

                # Performance settings
                self.cache_size_var.set("100 MB")
                self.memory_limit_var.set("512 MB")
                self.lazy_loading_var.set(True)
                self.compression_var.set(True)
                self.parallel_processing_var.set(True)

                # Advanced settings
                self.debug_mode.set(False)
                self.performance_monitoring.set(True)
                self.auto_updates.set(True)
                self.deleted_account_recovery.set(True)
                self.show_tips.set(True)

                # Cloud settings
                self.cloud_provider_var.set("none")
                self.dropbox_key_var.set("")
                self.dropbox_secret_var.set("")
                self.dropbox_token_var.set("")
                self.google_client_id_var.set("")
                self.google_client_secret_var.set("")
                self.google_creds_var.set("")
                self.onedrive_client_id_var.set("")
                self.onedrive_client_secret_var.set("")
                self.aws_access_key_var.set("")
                self.aws_secret_key_var.set("")
                self.aws_bucket_var.set("")
                self.aws_region_var.set("us-east-1")

                # Persist the reset to database
                self.save_all_settings()

            except Exception as e:
                logger.exception("Failed to reset settings")

                messagebox.showerror("Error", "Could not reset settings. Please try again.")

    def load_saved_settings(self):
        """Load saved settings from settings.db database"""
        try:

            settings_manager = SettingsManager()

            # Load settings from database with fallback to defaults

            # Apply loaded settings to variables using settings manager
            self.autosave_var.set(settings_manager.get('autosave_interval', '5 minutes'))
            self.retention_var.set(settings_manager.get('backup_retention', '30 days'))
            self.currency_var.set(settings_manager.get('base_currency', 'NZD'))
            self.date_format_var.set(settings_manager.get('date_format', 'DD/MM/YYYY'))
            self.theme_var.set(settings_manager.get('theme', 'litera'))
            self.font_size_var.set(settings_manager.get('font_size', '10'))
            self.font_family_var.set(settings_manager.get('font_family', 'TkDefaultFont'))
            self.auto_save_var.set(settings_manager.get('auto_save', 'true') == 'true')
            self.confirm_delete_var.set(settings_manager.get('confirm_delete', 'true') == 'true')
            self.show_tooltips_var.set(settings_manager.get('show_tooltips', 'true') == 'true')
            self.display_tooltips_var.set(settings_manager.get('show_tooltips', 'true') == 'true')
            self.show_status_bar_var.set(settings_manager.get('show_status_bar', 'true') == 'true')
            self.animated_transitions_var.set(settings_manager.get('animated_transitions', 'true') == 'true')
            self.button_style_var.set(settings_manager.get('toolbar_style', 'icon_text'))
            self.session_timeout_var.set(settings_manager.get('session_timeout', '30 minutes'))
            self.password_complexity_var.set(settings_manager.get('password_complexity', 'Medium'))
            self.enable_2fa.set(settings_manager.get('enable_2fa', 'false') == 'true')
            self.backup_auto_enabled_var.set(settings_manager.get('backup_auto_enabled', 'true') == 'true')
            self.backup_frequency_var.set(settings_manager.get('backup_frequency', 'Daily'))
            self.backup_retention_var.set(settings_manager.get('backup_retention_period', '30 days'))
            self.backup_location_var.set(settings_manager.get('backup_location', './backups'))
            self.auto_optimize_var.set(settings_manager.get('auto_optimize', 'true') == 'true')
            self.auto_vacuum_var.set(settings_manager.get('auto_vacuum', 'true') == 'true')
            self.cache_size_var.set(settings_manager.get('cache_size', '100 MB'))
            self.memory_limit_var.set(settings_manager.get('memory_limit', '512 MB'))
            self.lazy_loading_var.set(settings_manager.get('lazy_loading', 'true') == 'true')
            self.compression_var.set(settings_manager.get('compression', 'true') == 'true')
            self.parallel_processing_var.set(settings_manager.get('parallel_processing', 'true') == 'true')
            self.debug_mode.set(settings_manager.get('debug_mode', 'false') == 'true')
            self.performance_monitoring.set(settings_manager.get('performance_monitoring', 'true') == 'true')
            self.auto_updates.set(settings_manager.get('auto_updates', 'true') == 'true')
            self.deleted_account_recovery.set(settings_manager.get('deleted_account_recovery', 'true') == 'true')
            self.show_tips.set(settings_manager.get('show_tips', 'true') == 'true')
            self.require_strong_passwords.set(settings_manager.get('require_strong_passwords', 'true') == 'true')

            # Cloud settings
            self.cloud_provider_var.set(settings_manager.get('cloud_provider', 'none'))
            self.dropbox_key_var.set(settings_manager.get('dropbox_key', ''))
            self.dropbox_secret_var.set(settings_manager.get('dropbox_secret', ''))
            self.dropbox_token_var.set(settings_manager.get('dropbox_token', ''))
            self.google_client_id_var.set(settings_manager.get('google_client_id', ''))
            self.google_client_secret_var.set(settings_manager.get('google_client_secret', ''))
            self.google_creds_var.set(settings_manager.get('google_creds', ''))
            self.onedrive_client_id_var.set(settings_manager.get('onedrive_client_id', ''))
            self.onedrive_client_secret_var.set(settings_manager.get('onedrive_client_secret', ''))
            self.aws_access_key_var.set(settings_manager.get('aws_access_key', ''))
            self.aws_secret_key_var.set(settings_manager.get('aws_secret_key', ''))
            self.aws_bucket_var.set(settings_manager.get('aws_bucket', ''))
            self.aws_region_var.set(settings_manager.get('aws_region', 'us-east-1'))

        except Exception as e:
            logger.error(f"Error loading settings from database: {e}")
            # Use default values if database loading fails

    def create_general_settings_tab(self):
        """Create general settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        general_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(general_frame, text="General")

        # Create content frame with padding
        content_frame = ttk.Frame(general_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create general settings content
        self.create_app_settings_content(content_frame)

    def create_display_settings_tab(self):
        """Create display settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        display_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(display_frame, text="Display")

        # Create content frame with padding
        content_frame = ttk.Frame(display_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create display settings content
        self.create_display_settings_content(content_frame)

    def create_security_settings_tab(self):
        """Create security settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        security_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(security_frame, text="Security")

        # Create content frame with padding
        content_frame = ttk.Frame(security_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create security settings content
        self.create_security_settings_content(content_frame)

    def create_backup_settings_tab(self):
        """Create backup settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        backup_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(backup_frame, text="Backup")

        # Create content frame with padding
        content_frame = ttk.Frame(backup_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create backup settings content
        self.create_backup_settings_content(content_frame)

    def create_database_settings_tab(self):
        """Create database settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        database_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(database_frame, text="Database")

        # Create content frame with padding
        content_frame = ttk.Frame(database_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create database settings content
        self.create_database_settings_content(content_frame)

    def create_performance_settings_tab(self):
        """Create performance settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        performance_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(performance_frame, text="Performance")

        # Create content frame with padding
        content_frame = ttk.Frame(performance_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create performance settings content
        self.create_performance_settings_content(content_frame)

    def create_cloud_settings_tab(self):
        """Create cloud settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        cloud_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(cloud_frame, text="Cloud")

        # Create content frame with padding
        content_frame = ttk.Frame(cloud_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create cloud settings content
        self.create_cloud_settings_content(content_frame)

    def create_advanced_settings_tab(self):
        """Create advanced settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        advanced_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(advanced_frame, text="Advanced")

        # Create content frame with padding
        content_frame = ttk.Frame(advanced_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create advanced settings content
        self.create_advanced_settings_content(content_frame)

    def create_app_settings_content(self, parent):
        """Create application settings content"""
        # Application settings
        app_frame = ttk.Labelframe(parent, text="Application Settings", padding=15)
        app_frame.pack(fill="x", pady=(0, 20))

        # Settings grid
        settings_grid = ttk.Frame(app_frame)
        settings_grid.pack(fill="x")

        # Auto-save settings
        auto_save_frame = ttk.Frame(settings_grid)
        auto_save_frame.pack(fill="x", pady=5)

        ttk.Label(auto_save_frame, text="Auto-save interval:").pack(side="left")

        autosave_combo = ttk.Combobox(auto_save_frame, textvariable=self.autosave_var,
                                      values=["1 minute", "5 minutes", "10 minutes", "30 minutes"],
                                      state="readonly", width=15)
        autosave_combo.pack(side="right")

        # Backup retention
        retention_frame = ttk.Frame(settings_grid)
        retention_frame.pack(fill="x", pady=5)

        ttk.Label(retention_frame, text="Backup retention:").pack(side="left")

        retention_combo = ttk.Combobox(retention_frame, textvariable=self.retention_var,
                                       values=["7 days", "30 days", "90 days", "1 year"],
                                       state="readonly", width=15)
        retention_combo.pack(side="right")

        # Regional Settings
        regional_frame = ttk.Frame(app_frame)
        regional_frame.pack(fill="x", pady=(15, 0))

        regional_label = ttk.Label(regional_frame, text="Regional Settings",
                                   font=("TkDefaultFont", 11, "bold"))
        regional_label.pack(anchor="w", pady=(0, 10))

        # Currency Management Section
        currency_section = ttk.Labelframe(regional_frame, text="Currency Management", padding=10)
        currency_section.pack(fill="x", pady=5)

        # Default currency setting
        currency_frame = ttk.Frame(currency_section)
        currency_frame.pack(fill="x", pady=2)

        ttk.Label(currency_frame, text="Default Currency:").pack(side="left")
        self.currency_combo = ttk.Combobox(currency_frame, textvariable=self.currency_var,
                                           state="readonly", width=20)
        self.currency_combo.pack(side="right")

        # Currency management buttons
        currency_buttons = ttk.Frame(currency_section)
        currency_buttons.pack(fill="x", pady=(10, 0))

        manage_btn = ttk.Button(currency_buttons, text="Manage Currencies",
                                command=self.open_currency_management, bootstyle=INFO,
                                width=18)
        manage_btn.pack(side="left", padx=(0, 10))

        refresh_btn = ttk.Button(currency_buttons, text="Refresh",
                                 command=self.refresh_currency_list, bootstyle=SECONDARY,
                                 width=12)
        refresh_btn.pack(side="left")

        # Currency status
        self.currency_status_label = ttk.Label(currency_section, text="Loading currency info...",
                                               font=("TkDefaultFont", 9), bootstyle="secondary")
        self.currency_status_label.pack(anchor="w", pady=(5, 0))

        # Load currencies
        self.refresh_currency_list()

        # Date format setting
        date_frame = ttk.Frame(regional_frame)
        date_frame.pack(fill="x", pady=2)

        ttk.Label(date_frame, text="Date Format:").pack(side="left")
        date_combo = ttk.Combobox(date_frame, textvariable=self.date_format_var,
                                  values=["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD", "DD-MM-YYYY"],
                                  state="readonly", width=15)
        date_combo.pack(side="right")

        # Application Behavior
        behavior_frame = ttk.Frame(app_frame)
        behavior_frame.pack(fill="x", pady=(15, 0))

        behavior_label = ttk.Label(behavior_frame, text="Application Behavior",
                                   font=("TkDefaultFont", 11, "bold"))
        behavior_label.pack(anchor="w", pady=(0, 10))

        # Auto-save option
        auto_save_check = ttk.Checkbutton(behavior_frame, text="Auto-save forms and data",
                                          variable=self.auto_save_var)
        auto_save_check.pack(anchor="w", pady=2)

        # Confirm delete option
        confirm_delete_check = ttk.Checkbutton(behavior_frame, text="Confirm before deleting items",
                                               variable=self.confirm_delete_var)
        confirm_delete_check.pack(anchor="w", pady=2)

        # Show tooltips option
        tooltips_check = ttk.Checkbutton(behavior_frame, text="Show helpful tooltips",
                                         variable=self.show_tooltips_var)
        tooltips_check.pack(anchor="w", pady=2)

    def create_display_settings_content(self, parent):
        """Create display settings content"""
        display_frame = ttk.Labelframe(parent, text="Display Settings", padding=15)
        display_frame.pack(fill="x", pady=(0, 20))

        # Theme Settings
        theme_section = ttk.Frame(display_frame)
        theme_section.pack(fill="x", pady=(0, 15))

        theme_label = ttk.Label(theme_section, text="Theme Settings",
                                font=("TkDefaultFont", 11, "bold"))
        theme_label.pack(anchor="w", pady=(0, 10))

        # Application theme
        theme_frame = ttk.Frame(theme_section)
        theme_frame.pack(fill="x", pady=2)

        ttk.Label(theme_frame, text="Application Theme:").pack(side="left")
        theme_combo = ttk.Combobox(theme_frame, textvariable=self.theme_var,
                                   values=[
                                       "litera",
                                       "flatly",
                                       "darkly",
                                       "superhero",
                                       "solar",
                                       "cosmo",
                                       "minty",
                                       "lumen"],
                                   state="readonly", width=15)
        theme_combo.pack(side="right")
        theme_combo.bind('<<ComboboxSelected>>', self.on_theme_changed)

        # Font Settings
        font_section = ttk.Frame(display_frame)
        font_section.pack(fill="x", pady=(0, 15))

        font_label = ttk.Label(font_section, text="Font Settings",
                               font=("TkDefaultFont", 11, "bold"))
        font_label.pack(anchor="w", pady=(0, 10))

        # Font size
        font_frame = ttk.Frame(font_section)
        font_frame.pack(fill="x", pady=2)

        ttk.Label(font_frame, text="Font Size:").pack(side="left")
        font_combo = ttk.Combobox(font_frame, textvariable=self.font_size_var,
                                  values=["8", "9", "10", "11", "12", "14", "16"],
                                  state="readonly", width=15)
        font_combo.pack(side="right")

        # Font family
        font_family_frame = ttk.Frame(font_section)
        font_family_frame.pack(fill="x", pady=2)

        ttk.Label(font_family_frame, text="Font Family:").pack(side="left")
        font_family_combo = ttk.Combobox(font_family_frame, textvariable=self.font_family_var,
                                         values=["TkDefaultFont", "Arial", "Helvetica", "Times New Roman", "Courier New"],
                                         state="readonly", width=15)
        font_family_combo.pack(side="right")

        # Display Options
        display_section = ttk.Frame(display_frame)
        display_section.pack(fill="x", pady=(0, 15))

        display_label = ttk.Label(display_section, text="Display Options",
                                  font=("TkDefaultFont", 11, "bold"))
        display_label.pack(anchor="w", pady=(0, 10))

        # Show tooltips option
        tooltips_check = ttk.Checkbutton(display_section, text="Show helpful tooltips",
                                         variable=self.display_tooltips_var)
        tooltips_check.pack(anchor="w", pady=2)

        # Show status bar
        status_bar_check = ttk.Checkbutton(display_section, text="Show status bar",
                                           variable=self.show_status_bar_var)
        status_bar_check.pack(anchor="w", pady=2)

        # Animated transitions
        animations_check = ttk.Checkbutton(display_section, text="Enable animated transitions",
                                           variable=self.animated_transitions_var)
        animations_check.pack(anchor="w", pady=2)

        # Button Style Options
        button_section = ttk.Frame(display_frame)
        button_section.pack(fill="x", pady=(0, 15))

        button_label = ttk.Label(button_section, text="Button Style",
                                 font=("TkDefaultFont", 11, "bold"))
        button_label.pack(anchor="w", pady=(0, 10))

        # Button style selection

        icon_text_radio = ttk.Radiobutton(button_section, text="Icon + Text",
                                          variable=self.button_style_var, value="icon_text")
        icon_text_radio.pack(anchor="w", pady=2)

        icon_only_radio = ttk.Radiobutton(button_section, text="Icon Only",
                                          variable=self.button_style_var, value="icon_only")
        icon_only_radio.pack(anchor="w", pady=2)

        text_only_radio = ttk.Radiobutton(button_section, text="Text Only",
                                          variable=self.button_style_var, value="text_only")
        text_only_radio.pack(anchor="w", pady=2)

    def create_security_settings_content(self, parent):
        """Create security settings content"""
        security_frame = ttk.Labelframe(parent, text="Security Settings", padding=15)
        security_frame.pack(fill="x", pady=(0, 20))

        # Security options
        security_grid = ttk.Frame(security_frame)
        security_grid.pack(fill="x")

        # Session timeout
        timeout_frame = ttk.Frame(security_grid)
        timeout_frame.pack(fill="x", pady=5)

        ttk.Label(timeout_frame, text="Session timeout:").pack(side="left")

        timeout_combo = ttk.Combobox(timeout_frame, textvariable=self.session_timeout_var,
                                     values=["15 minutes", "30 minutes", "1 hour", "2 hours"],
                                     state="readonly", width=15)
        timeout_combo.pack(side="right")

        # Password requirements
        password_frame = ttk.Frame(security_grid)
        password_frame.pack(fill="x", pady=5)

        ttk.Label(password_frame, text="Password complexity:").pack(side="left")

        password_combo = ttk.Combobox(password_frame, textvariable=self.password_complexity_var,
                                      values=["Low", "Medium", "High", "Very High"],
                                      state="readonly", width=15)
        password_combo.pack(side="right")

        # Strong password requirement
        strong_password_frame = ttk.Frame(security_grid)
        strong_password_frame.pack(fill="x", pady=5)

        ttk.Checkbutton(strong_password_frame, text="Require strong passwords",
                        variable=self.require_strong_passwords).pack(anchor="w")

        # Two-factor authentication
        ttk.Checkbutton(security_grid, text="Enable two-factor authentication (coming soon)",
                        variable=self.enable_2fa, state="disabled").pack(anchor="w", pady=5)

    def create_backup_settings_content(self, parent):
        """Create backup settings content"""
        backup_frame = ttk.Labelframe(parent, text="Backup Settings", padding=15)
        backup_frame.pack(fill="x", pady=(0, 20))

        # Auto Backup Settings
        auto_backup_section = ttk.Frame(backup_frame)
        auto_backup_section.pack(fill="x", pady=(0, 15))

        auto_backup_label = ttk.Label(auto_backup_section, text="Automatic Backup",
                                      font=("TkDefaultFont", 11, "bold"))
        auto_backup_label.pack(anchor="w", pady=(0, 10))

        # Enable auto backup
        auto_backup_check = ttk.Checkbutton(auto_backup_section, text="Enable automatic backups",
                                            variable=self.backup_auto_enabled_var)
        auto_backup_check.pack(anchor="w", pady=2)

        # Backup frequency
        freq_frame = ttk.Frame(auto_backup_section)
        freq_frame.pack(fill="x", pady=2)

        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")
        freq_combo = ttk.Combobox(freq_frame, textvariable=self.backup_frequency_var,
                                  values=["Hourly", "Daily", "Weekly", "Monthly"],
                                  state="readonly", width=15)
        freq_combo.pack(side="right")

        # Backup retention
        retention_frame = ttk.Frame(auto_backup_section)
        retention_frame.pack(fill="x", pady=2)

        ttk.Label(retention_frame, text="Keep backups for:").pack(side="left")
        retention_combo = ttk.Combobox(retention_frame, textvariable=self.backup_retention_var,
                                       values=["7 days", "30 days", "90 days", "1 year", "Forever"],
                                       state="readonly", width=15)
        retention_combo.pack(side="right")

        # Backup location
        location_frame = ttk.Frame(auto_backup_section)
        location_frame.pack(fill="x", pady=2)

        ttk.Label(location_frame, text="Backup location:").pack(anchor="w")
        location_entry = ttk.Entry(location_frame, textvariable=self.backup_location_var)
        location_entry.pack(fill="x", pady=(5, 0))

        # Manual Backup
        manual_backup_section = ttk.Frame(backup_frame)
        manual_backup_section.pack(fill="x", pady=(0, 15))

        manual_backup_label = ttk.Label(manual_backup_section, text="Manual Backup",
                                        font=("TkDefaultFont", 11, "bold"))
        manual_backup_label.pack(anchor="w", pady=(0, 10))

        # Backup buttons
        backup_buttons_frame = ttk.Frame(manual_backup_section)
        backup_buttons_frame.pack(fill="x")

        backup_now_btn = ttk.Button(backup_buttons_frame, text="Backup Now",
                                    command=self.backup_now, bootstyle="success")
        backup_now_btn.pack(side="left", padx=(0, 10))

        restore_btn = ttk.Button(backup_buttons_frame, text="Restore from Backup",
                                 command=self.restore_backup, bootstyle="info")
        restore_btn.pack(side="left", padx=(0, 10))

        cleanup_btn = ttk.Button(backup_buttons_frame, text="Clean Old Backups",
                                 command=self.cleanup_old_backups, bootstyle="warning")
        cleanup_btn.pack(side="left")

    def create_database_settings_content(self, parent):
        """Create database settings content"""
        database_frame = ttk.Labelframe(parent, text="Database Settings", padding=15)
        database_frame.pack(fill="x", pady=(0, 20))

        # Database Maintenance
        maintenance_section = ttk.Frame(database_frame)
        maintenance_section.pack(fill="x", pady=(0, 15))

        maintenance_label = ttk.Label(maintenance_section, text="Database Maintenance",
                                      font=("TkDefaultFont", 11, "bold"))
        maintenance_label.pack(anchor="w", pady=(0, 10))

        # Auto-optimize
        auto_optimize_check = ttk.Checkbutton(maintenance_section, text="Auto-optimize database weekly",
                                              variable=self.auto_optimize_var)
        auto_optimize_check.pack(anchor="w", pady=2)

        # Auto-vacuum
        auto_vacuum_check = ttk.Checkbutton(maintenance_section, text="Auto-vacuum database",
                                            variable=self.auto_vacuum_var)
        auto_vacuum_check.pack(anchor="w", pady=2)

        # Database Actions
        actions_section = ttk.Frame(database_frame)
        actions_section.pack(fill="x", pady=(0, 15))

        actions_label = ttk.Label(actions_section, text="Database Actions",
                                  font=("TkDefaultFont", 11, "bold"))
        actions_label.pack(anchor="w", pady=(0, 10))

        # Database action buttons
        db_buttons_frame = ttk.Frame(actions_section)
        db_buttons_frame.pack(fill="x")

        optimize_btn = ttk.Button(db_buttons_frame, text="Optimize Database",
                                  command=self.optimize_database, bootstyle="info")
        optimize_btn.pack(side="left", padx=(0, 10))

        vacuum_btn = ttk.Button(db_buttons_frame, text="Vacuum Database",
                                command=self.vacuum_database, bootstyle="info")
        vacuum_btn.pack(side="left", padx=(0, 10))

        repair_btn = ttk.Button(db_buttons_frame, text="Repair Database",
                                command=self.repair_database, bootstyle="warning")
        repair_btn.pack(side="left")

        # Database Info
        info_section = ttk.Frame(database_frame)
        info_section.pack(fill="x", pady=(0, 15))

        info_label = ttk.Label(info_section, text="Database Information",
                               font=("TkDefaultFont", 11, "bold"))
        info_label.pack(anchor="w", pady=(0, 10))

        # Database size info
        self.db_size_label = ttk.Label(info_section, text="Database size: Calculating...")
        self.db_size_label.pack(anchor="w", pady=2)

        # Last optimization info
        self.last_optimize_label = ttk.Label(info_section, text="Last optimization: Never")
        self.last_optimize_label.pack(anchor="w", pady=2)

        # Update database info
        self.update_database_info()

    def create_performance_settings_content(self, parent):
        """Create performance settings content"""
        performance_frame = ttk.Labelframe(parent, text="Performance Settings", padding=15)
        performance_frame.pack(fill="x", pady=(0, 20))

        # Cache Settings
        cache_section = ttk.Frame(performance_frame)
        cache_section.pack(fill="x", pady=(0, 15))

        cache_label = ttk.Label(cache_section, text="Cache Settings",
                                font=("TkDefaultFont", 11, "bold"))
        cache_label.pack(anchor="w", pady=(0, 10))

        # Cache size
        cache_size_frame = ttk.Frame(cache_section)
        cache_size_frame.pack(fill="x", pady=2)

        ttk.Label(cache_size_frame, text="Cache size:").pack(side="left")
        cache_size_combo = ttk.Combobox(cache_size_frame, textvariable=self.cache_size_var,
                                        values=["50 MB", "100 MB", "200 MB", "500 MB", "1 GB"],
                                        state="readonly", width=15)
        cache_size_combo.pack(side="right")

        # Memory Settings
        memory_section = ttk.Frame(performance_frame)
        memory_section.pack(fill="x", pady=(0, 15))

        memory_label = ttk.Label(memory_section, text="Memory Settings",
                                 font=("TkDefaultFont", 11, "bold"))
        memory_label.pack(anchor="w", pady=(0, 10))

        # Memory usage limit
        memory_limit_frame = ttk.Frame(memory_section)
        memory_limit_frame.pack(fill="x", pady=2)

        ttk.Label(memory_limit_frame, text="Memory usage limit:").pack(side="left")
        memory_limit_combo = ttk.Combobox(memory_limit_frame, textvariable=self.memory_limit_var,
                                          values=["256 MB", "512 MB", "1 GB", "2 GB", "4 GB"],
                                          state="readonly", width=15)
        memory_limit_combo.pack(side="right")

        # Performance Options
        options_section = ttk.Frame(performance_frame)
        options_section.pack(fill="x", pady=(0, 15))

        options_label = ttk.Label(options_section, text="Performance Options",
                                  font=("TkDefaultFont", 11, "bold"))
        options_label.pack(anchor="w", pady=(0, 10))

        # Enable lazy loading
        lazy_loading_check = ttk.Checkbutton(options_section, text="Enable lazy loading",
                                             variable=self.lazy_loading_var)
        lazy_loading_check.pack(anchor="w", pady=2)

        # Enable compression
        compression_check = ttk.Checkbutton(options_section, text="Enable data compression",
                                            variable=self.compression_var)
        compression_check.pack(anchor="w", pady=2)

        # Parallel processing
        parallel_check = ttk.Checkbutton(options_section, text="Enable parallel processing",
                                         variable=self.parallel_processing_var)
        parallel_check.pack(anchor="w", pady=2)

    def create_cloud_settings_content(self, parent):
        """Create cloud settings content"""
        cloud_frame = ttk.Labelframe(parent, text="Cloud Integration Settings", padding=15)
        cloud_frame.pack(fill="x", pady=(0, 20))

        # Load current cloud settings
        self.load_cloud_settings()

        # Provider selection
        provider_frame = ttk.Frame(cloud_frame)
        provider_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(provider_frame, text="Default Cloud Provider:").pack(side="left")

        provider_combo = ttk.Combobox(provider_frame, textvariable=self.cloud_provider_var,
                                      values=["None", "Dropbox", "Google Drive", "OneDrive", "AWS S3"],
                                      state="readonly", width=15)
        provider_combo.pack(side="right")
        provider_combo.bind('<<ComboboxSelected>>', self.on_provider_changed)

        # Provider configuration sections
        self.create_dropbox_config(cloud_frame)
        self.create_google_drive_config(cloud_frame)
        self.create_onedrive_config(cloud_frame)
        self.create_aws_s3_config(cloud_frame)

        # Connection test and save buttons
        button_frame = ttk.Frame(cloud_frame)
        button_frame.pack(fill="x", pady=(15, 0))

        test_button = ttk.Button(button_frame, text="Test Connection",
                                 command=self.test_cloud_connection)
        test_button.pack(side="left", padx=(0, 10))

        save_button = ttk.Button(button_frame, text="Save Settings",
                                 command=self.save_cloud_settings)
        save_button.pack(side="left")

        # Status label
        self.cloud_status_label = ttk.Label(button_frame, text="")
        self.cloud_status_label.pack(side="right")

        # Show/hide configuration sections based on current provider
        self.update_cloud_config_visibility()

    def create_dropbox_config(self, parent):
        """Create Dropbox configuration section"""
        self.dropbox_frame = ttk.Labelframe(parent, text="Dropbox Configuration", padding=10)
        self.dropbox_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("App Key:", self.dropbox_key_var),
                                ("App Secret:", self.dropbox_secret_var),
                                ("Access Token:", self.dropbox_token_var)]:
            row = ttk.Frame(self.dropbox_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            ttk.Entry(row, textvariable=var, show="*", width=40).pack(side="right", expand=True, fill="x")

    def create_google_drive_config(self, parent):
        """Create Google Drive configuration section"""
        self.google_frame = ttk.Labelframe(parent, text="Google Drive Configuration", padding=10)
        self.google_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("Client ID:", self.google_client_id_var),
                                ("Client Secret:", self.google_client_secret_var),
                                ("Credentials File:", self.google_creds_var)]:
            row = ttk.Frame(self.google_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            ttk.Entry(row, textvariable=var, show="*" if "Secret" in label_text else "", width=40).pack(side="right", expand=True, fill="x")

    def create_onedrive_config(self, parent):
        """Create OneDrive configuration section"""
        self.onedrive_frame = ttk.Labelframe(parent, text="OneDrive Configuration", padding=10)
        self.onedrive_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("Client ID:", self.onedrive_client_id_var),
                                ("Client Secret:", self.onedrive_client_secret_var)]:
            row = ttk.Frame(self.onedrive_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            ttk.Entry(row, textvariable=var, show="*" if "Secret" in label_text else "", width=40).pack(side="right", expand=True, fill="x")

    def create_aws_s3_config(self, parent):
        """Create AWS S3 configuration section"""
        self.aws_frame = ttk.Labelframe(parent, text="AWS S3 Configuration", padding=10)
        self.aws_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("Access Key:", self.aws_access_key_var),
                                ("Secret Key:", self.aws_secret_key_var),
                                ("Bucket Name:", self.aws_bucket_var),
                                ("Region:", self.aws_region_var)]:
            row = ttk.Frame(self.aws_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            show_char = "*" if "Secret" in label_text else ""
            ttk.Entry(row, textvariable=var, show=show_char, width=40).pack(side="right", expand=True, fill="x")

    def on_provider_changed(self, event=None):
        """Handle cloud provider selection change"""
        self.update_cloud_config_visibility()

    def update_cloud_config_visibility(self):
        """Show/hide cloud config sections based on selected provider"""
        provider = self.cloud_provider_var.get().lower()

        frames = {
            'dropbox': getattr(self, 'dropbox_frame', None),
            'google drive': getattr(self, 'google_frame', None),
            'onedrive': getattr(self, 'onedrive_frame', None),
            'aws s3': getattr(self, 'aws_frame', None),
        }

        for key, frame in frames.items():
            if frame and frame.winfo_exists():
                if key == provider:
                    frame.pack(fill="x", pady=(5, 0))
                else:
                    frame.pack_forget()

    def save_cloud_settings(self):
        """Save cloud settings to database"""
        try:
            self.save_all_settings()
            if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
                self.cloud_status_label.config(text="Settings saved.", foreground="green")
        except Exception as e:
            if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
                self.cloud_status_label.config(text=f"Save failed: {e}", foreground="red")

    def load_cloud_settings(self):
        """Load cloud settings from database (delegates to load_saved_settings)"""
        # Cloud settings are already loaded in load_saved_settings()
        pass

    def test_cloud_connection(self):
        """Test cloud provider connection"""
        provider = self.cloud_provider_var.get()
        if not provider or provider.lower() == "none":
            if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
                self.cloud_status_label.config(text="No provider selected.", foreground="orange")
            return

        if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
            self.cloud_status_label.config(text=f"Testing {provider} connection...", foreground="blue")
            # In a real implementation, this would test the actual connection
            self.cloud_status_label.after(
                1000,
                lambda: self.cloud_status_label.config(
                    text=f"{provider} connection test: not yet implemented.", foreground="orange"
                ) if self.cloud_status_label.winfo_exists() else None
            )

    def create_advanced_settings_content(self, parent):
        """Create advanced settings content"""
        advanced_frame = ttk.Labelframe(parent, text="Advanced Settings", padding=15)
        advanced_frame.pack(fill="x", pady=(0, 20))

        # Advanced options
        advanced_grid = ttk.Frame(advanced_frame)
        advanced_grid.pack(fill="x")

        # Debug mode
        ttk.Checkbutton(advanced_grid, text="Enable debug logging",
                        variable=self.debug_mode).pack(anchor="w", pady=2)

        # Performance monitoring
        ttk.Checkbutton(advanced_grid, text="Enable performance monitoring",
                        variable=self.performance_monitoring).pack(anchor="w", pady=2)

        # Auto-updates
        ttk.Checkbutton(advanced_grid, text="Automatically check for updates",
                        variable=self.auto_updates).pack(anchor="w", pady=2)

        # Deleted account recovery
        ttk.Checkbutton(advanced_grid, text="Enable deleted account recovery (30 days)",
                        variable=self.deleted_account_recovery).pack(anchor="w", pady=2)

        # Show helpful tips
        ttk.Checkbutton(advanced_grid, text="Show helpful tips",
                        variable=self.show_tips).pack(anchor="w", pady=2)

    def reset_settings(self):
        """Reset all settings to defaults — delegates to reset_to_defaults()"""
        self.reset_to_defaults()
