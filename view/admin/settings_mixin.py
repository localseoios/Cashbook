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
        """Create system settings interface as a single scrollable page with sections"""
        # Guard: content_frame must exist before building the UI.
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

        # --- Scrollable canvas for the single-page layout ---
        canvas = tk.Canvas(self.content_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.content_frame, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Mouse wheel scrolling
        def _on_mousewheel(event):
            try:
                if canvas.winfo_exists():
                    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            except Exception:
                pass

        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-3, "units"))
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(3, "units"))

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=20)

        # Make scroll_frame expand to canvas width
        def _configure_canvas_width(event):
            canvas.itemconfig(canvas.find_all()[0], width=event.width)
        canvas.bind("<Configure>", _configure_canvas_width)

        # --- Build sections ---
        section_creators = [
            self._create_appearance_section,
            self._create_application_section,
            self._create_data_backup_section,
            self._create_advanced_section,
        ]
        for creator in section_creators:
            try:
                creator(scroll_frame)
            except Exception as e:
                logger.error(f"Error creating settings section ({creator.__name__}): {e}")

        # --- Save / Reset buttons at the bottom ---
        self._create_action_buttons(scroll_frame)

    # ------------------------------------------------------------------
    # Section 1: Appearance
    # ------------------------------------------------------------------
    def _create_appearance_section(self, parent):
        """Appearance settings: Theme, Font, Display options, Button style"""
        section = ttk.Labelframe(parent, text="Appearance", padding=15)
        section.pack(fill="x", padx=10, pady=(0, 16))

        grid = ttk.Frame(section)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        row = 0

        # Theme
        ttk.Label(grid, text="Application Theme:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        theme_combo = ttk.Combobox(
            grid, textvariable=self.theme_var,
            values=["litera", "flatly", "darkly", "superhero",
                    "solar", "cosmo", "minty", "lumen"],
            state="readonly", width=20)
        theme_combo.grid(row=row, column=1, sticky="e", pady=6)
        theme_combo.bind('<<ComboboxSelected>>', self.on_theme_changed)
        row += 1

        # Font Family
        ttk.Label(grid, text="Font Family:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.font_family_var,
            values=["TkDefaultFont", "Arial", "Helvetica",
                    "Times New Roman", "Courier New"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Font Size
        ttk.Label(grid, text="Font Size:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.font_size_var,
            values=["8", "9", "10", "11", "12", "14", "16"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Separator before checkbuttons
        ttk.Separator(grid, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1

        # Show Tooltips
        ttk.Checkbutton(grid, text="Show helpful tooltips",
                        variable=self.show_tooltips_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Show Status Bar
        ttk.Checkbutton(grid, text="Show status bar",
                        variable=self.show_status_bar_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Animated Transitions
        ttk.Checkbutton(grid, text="Enable animated transitions",
                        variable=self.animated_transitions_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Separator before button style
        ttk.Separator(grid, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1

        # Button Style
        ttk.Label(grid, text="Button Style:").grid(
            row=row, column=0, sticky="w", pady=4, padx=(0, 20))
        row += 1

        btn_frame = ttk.Frame(grid)
        btn_frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=4, padx=(16, 0))
        ttk.Radiobutton(btn_frame, text="Icon + Text",
                        variable=self.button_style_var, value="icon_text").pack(
            side="left", padx=(0, 16))
        ttk.Radiobutton(btn_frame, text="Icon Only",
                        variable=self.button_style_var, value="icon_only").pack(
            side="left", padx=(0, 16))
        ttk.Radiobutton(btn_frame, text="Text Only",
                        variable=self.button_style_var, value="text_only").pack(
            side="left")

    # ------------------------------------------------------------------
    # Section 2: Application
    # ------------------------------------------------------------------
    def _create_application_section(self, parent):
        """Application settings: Auto-save, Currency, Date, Behavior"""
        section = ttk.Labelframe(parent, text="Application", padding=15)
        section.pack(fill="x", padx=10, pady=(0, 16))

        grid = ttk.Frame(section)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        row = 0

        # Auto-save interval
        ttk.Label(grid, text="Auto-save interval:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.autosave_var,
            values=["1 minute", "5 minutes", "10 minutes", "30 minutes"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Default Currency
        ttk.Label(grid, text="Default Currency:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        currency_frame = ttk.Frame(grid)
        currency_frame.grid(row=row, column=1, sticky="e", pady=6)

        self.currency_combo = ttk.Combobox(
            currency_frame, textvariable=self.currency_var,
            state="readonly", width=12)
        self.currency_combo.pack(side="left", padx=(0, 8))

        ttk.Button(currency_frame, text="Manage Currencies",
                   command=self.open_currency_management,
                   bootstyle=INFO, width=18).pack(side="left")
        row += 1

        # Load currencies into the combo
        try:
            self.refresh_currency_list()
        except Exception:
            pass

        # Date Format
        ttk.Label(grid, text="Date Format:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.date_format_var,
            values=["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD", "DD-MM-YYYY"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Separator before checkbuttons
        ttk.Separator(grid, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1

        # Confirm Before Delete
        ttk.Checkbutton(grid, text="Confirm before deleting items",
                        variable=self.confirm_delete_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Auto-save Forms
        ttk.Checkbutton(grid, text="Auto-save forms and data",
                        variable=self.auto_save_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)

    # ------------------------------------------------------------------
    # Section 3: Data & Backup
    # ------------------------------------------------------------------
    def _create_data_backup_section(self, parent):
        """Data & Backup settings: Backup config, DB maintenance, DB actions"""
        section = ttk.Labelframe(parent, text="Data & Backup", padding=15)
        section.pack(fill="x", padx=10, pady=(0, 16))

        grid = ttk.Frame(section)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        row = 0

        # Backup Auto Enable
        ttk.Checkbutton(grid, text="Enable automatic backups",
                        variable=self.backup_auto_enabled_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Backup Frequency
        ttk.Label(grid, text="Backup Frequency:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.backup_frequency_var,
            values=["Hourly", "Daily", "Weekly", "Monthly"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Backup Retention
        ttk.Label(grid, text="Keep Backups For:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.backup_retention_var,
            values=["7 days", "30 days", "90 days", "1 year", "Forever"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Backup Location
        ttk.Label(grid, text="Backup Location:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Entry(grid, textvariable=self.backup_location_var, width=30).grid(
            row=row, column=1, sticky="ew", pady=6)
        row += 1

        # Separator
        ttk.Separator(grid, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1

        # Auto Optimize
        ttk.Checkbutton(grid, text="Auto-optimize database weekly",
                        variable=self.auto_optimize_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Auto Vacuum
        ttk.Checkbutton(grid, text="Auto-vacuum database",
                        variable=self.auto_vacuum_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Separator
        ttk.Separator(grid, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1

        # Manual Backup / Database action buttons
        btn_frame = ttk.Frame(grid)
        btn_frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=6)

        ttk.Button(btn_frame, text="Backup Now",
                   command=self.backup_now, bootstyle=SUCCESS).pack(
            side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Restore Backup",
                   command=self.restore_backup, bootstyle=INFO).pack(
            side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Clean Old Backups",
                   command=self.cleanup_old_backups, bootstyle=WARNING).pack(
            side="left", padx=(0, 8))
        row += 1

        btn_frame2 = ttk.Frame(grid)
        btn_frame2.grid(row=row, column=0, columnspan=2, sticky="w", pady=6)

        ttk.Button(btn_frame2, text="Optimize Database",
                   command=self.optimize_database, bootstyle=INFO).pack(
            side="left", padx=(0, 8))
        ttk.Button(btn_frame2, text="Vacuum Database",
                   command=self.vacuum_database, bootstyle=INFO).pack(
            side="left", padx=(0, 8))
        ttk.Button(btn_frame2, text="Repair Database",
                   command=self.repair_database, bootstyle=WARNING).pack(
            side="left")
        row += 1

        # Database Info
        info_frame = ttk.Frame(grid)
        info_frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=(8, 0))

        self.db_size_label = ttk.Label(info_frame, text="Database size: Calculating...")
        self.db_size_label.pack(anchor="w", pady=1)
        self.last_optimize_label = ttk.Label(info_frame, text="Last optimization: Never")
        self.last_optimize_label.pack(anchor="w", pady=1)

        # Kick off the info update
        self.update_database_info()

    # ------------------------------------------------------------------
    # Section 4: Advanced
    # ------------------------------------------------------------------
    def _create_advanced_section(self, parent):
        """Advanced settings: Session, Security, Cache, Debug, Monitoring, Updates"""
        section = ttk.Labelframe(parent, text="Advanced", padding=15)
        section.pack(fill="x", padx=10, pady=(0, 16))

        grid = ttk.Frame(section)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        row = 0

        # Session Timeout
        ttk.Label(grid, text="Session Timeout:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.session_timeout_var,
            values=["15 minutes", "30 minutes", "1 hour", "2 hours"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Password Complexity
        ttk.Label(grid, text="Password Complexity:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.password_complexity_var,
            values=["Low", "Medium", "High", "Very High"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Cache Size
        ttk.Label(grid, text="Cache Size:").grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 20))
        ttk.Combobox(
            grid, textvariable=self.cache_size_var,
            values=["50 MB", "100 MB", "200 MB", "500 MB", "1 GB"],
            state="readonly", width=20
        ).grid(row=row, column=1, sticky="e", pady=6)
        row += 1

        # Separator before checkbuttons
        ttk.Separator(grid, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1

        # Debug Mode
        ttk.Checkbutton(grid, text="Enable debug logging",
                        variable=self.debug_mode).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Performance Monitoring
        ttk.Checkbutton(grid, text="Enable performance monitoring",
                        variable=self.performance_monitoring).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Auto Updates
        ttk.Checkbutton(grid, text="Automatically check for updates",
                        variable=self.auto_updates).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Require Strong Passwords
        ttk.Checkbutton(grid, text="Require strong passwords",
                        variable=self.require_strong_passwords).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Two-factor authentication (disabled / coming soon)
        ttk.Checkbutton(grid, text="Enable two-factor authentication (coming soon)",
                        variable=self.enable_2fa, state="disabled").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Deleted account recovery
        ttk.Checkbutton(grid, text="Enable deleted account recovery (30 days)",
                        variable=self.deleted_account_recovery).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # Show helpful tips
        ttk.Checkbutton(grid, text="Show helpful tips",
                        variable=self.show_tips).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)

    # ------------------------------------------------------------------
    # Save / Reset action bar
    # ------------------------------------------------------------------
    def _create_action_buttons(self, parent):
        """Create Save and Reset buttons at the bottom of the page"""
        btn_bar = ttk.Frame(parent)
        btn_bar.pack(fill="x", padx=10, pady=(4, 20))

        ttk.Button(btn_bar, text="Save All Settings",
                   command=self.save_all_settings,
                   bootstyle="success").pack(side="right", padx=(8, 0))

        ttk.Button(btn_bar, text="Reset to Defaults",
                   command=self.reset_to_defaults,
                   bootstyle="warning").pack(side="right")

    # ==================================================================
    # Methods below are kept exactly as they were
    # ==================================================================

    def on_theme_changed(self, event=None):
        """Handle theme change -- reconfigure styles and refresh UI"""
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

    def reset_settings(self):
        """Reset all settings to defaults -- delegates to reset_to_defaults()"""
        self.reset_to_defaults()
