#!/usr/bin/env python3
"""
Share Frame - Central hub for sharing company data
Professional implementation with database-backed history and cloud integration
"""

import logging
import tkinter as tk
from tkinter import messagebox, filedialog
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from utils.tooltip_utils import add_tooltip
import datetime
import os
import hashlib
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

from utils.cloud_storage import CloudStorageManager
from model.share_history import ShareHistory
from model.application_settings import SettingsManager
from utils.error_handling import BusinessLogicError, CashbookError


class ShareFrame(ttk.Frame):
    """
    Professional Share Frame for company data sharing with cloud integration
    Features:
    - Cloud upload with multiple providers (Dropbox, Google Drive, OneDrive, AWS S3)
    - Direct export to local files
    - Database-backed share history with audit trail
    - Automatic and manual cloud backup
    - Share link management with revocation
    """

    def __init__(self, parent, company_name: str, db_path: str, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback

        # Initialize cloud storage manager
        self.cloud_manager = CloudStorageManager()
        self.cloud_manager.load_settings()

        # Initialize share history model
        self.share_history = ShareHistory(db_path)

        # Initialize variables
        self.setup_variables()

        # Create the UI
        self.create_widgets()

        # Load initial data
        self.load_share_history()
        self.load_backup_settings()

        # Update cloud connection status
        self.update_cloud_status()

    def setup_variables(self):
        """Initialize tkinter variables"""
        self.status_var = tk.StringVar(value="Ready to share company data")
        self.selected_cloud_var = tk.StringVar(value="dropbox")
        self.share_expiry_var = tk.StringVar(value="30")
        self.include_documents_var = tk.BooleanVar(value=True)
        self.password_protect_var = tk.BooleanVar(value=False)
        self.export_format_var = tk.StringVar(value="cbx")
        self.backup_enabled_var = tk.BooleanVar(value=False)
        self.backup_frequency_var = tk.StringVar(value="daily")

    def create_widgets(self):
        """Create the main UI widgets"""
        # Configure grid weights
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Main container
        main_frame = ttk.Frame(self)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Header
        self.create_header(main_frame)

        # Notebook for different sharing methods
        self.create_notebook(main_frame)

        # Status bar
        self.create_status_bar(main_frame)

    def create_header(self, parent):
        """Create the header section"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        header_frame.grid_columnconfigure(0, weight=1)

        # Title row
        title_row = ttk.Frame(header_frame)
        title_row.pack(fill="x")

        title_label = ttk.Label(
            title_row,
            text=f"Share Company Data - {self.company_name}",
            font=("TkDefaultFont", 18, "bold")
        )
        title_label.pack(side="left")

        # Close button on the right (red)
        close_btn = ttk.Button(
            title_row,
            text="Close",
            command=self.close_callback,
            bootstyle=DANGER,
            width=12
        )
        close_btn.pack(side="right", padx=(10, 0))

        # Help button
        help_btn = ttk.Button(
            title_row,
            text="Help",
            command=self.show_help,
            bootstyle="info-outline",
            width=10
        )
        help_btn.pack(side="right")

        # Subtitle
        subtitle_label = ttk.Label(
            header_frame,
            text="Share your company data securely with collaborators using cloud storage or direct export",
            font=("TkDefaultFont", 10),
            foreground="gray"
        )
        subtitle_label.pack(anchor="w", pady=(8, 0))

    def create_notebook(self, parent):
        """Create the main notebook with different sharing tabs"""
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=1, column=0, sticky="nsew", pady=(0, 10))

        # Cloud Upload Tab
        self.create_cloud_upload_tab()

        # Direct Export Tab
        self.create_direct_export_tab()

        # Share History Tab
        self.create_share_history_tab()

        # Cloud Backup Tab
        self.create_cloud_backup_tab()

        # Statistics Tab
        self.create_statistics_tab()

    def create_cloud_upload_tab(self):
        """Create the cloud upload tab"""
        cloud_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(cloud_frame, text="  Cloud Upload  ")

        cloud_frame.grid_columnconfigure(0, weight=1)
        cloud_frame.grid_rowconfigure(2, weight=1)

        # Cloud provider selection
        provider_frame = ttk.Labelframe(cloud_frame, text="Cloud Storage Provider", padding=15)
        provider_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        provider_frame.grid_columnconfigure(1, weight=1)

        # Provider options
        providers = [
            ("Dropbox", "dropbox", "Professional file hosting"),
            ("Google Drive", "gdrive", "Google cloud storage"),
            ("OneDrive", "onedrive", "Microsoft cloud storage"),
            ("AWS S3", "s3", "Amazon Web Services")
        ]

        provider_selection_frame = ttk.Frame(provider_frame)
        provider_selection_frame.grid(row=0, column=0, columnspan=3, sticky="w")

        for i, (text, value, desc) in enumerate(providers):
            radio = ttk.Radiobutton(
                provider_selection_frame,
                text=text,
                variable=self.selected_cloud_var,
                value=value,
                command=self.on_provider_changed
            )
            radio.grid(row=0, column=i, sticky="w", padx=(0, 25))
            add_tooltip(radio, desc)

        # Connection status row
        status_row = ttk.Frame(provider_frame)
        status_row.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(15, 0))

        self.connection_status_label = ttk.Label(
            status_row,
            text="Not connected",
            font=("TkDefaultFont", 10, "bold"),
            foreground="red"
        )
        self.connection_status_label.pack(side="left")

        connect_button = ttk.Button(
            status_row,
            text="Connect",
            command=self.connect_to_cloud,
            bootstyle=PRIMARY,
            width=12
        )
        connect_button.pack(side="right")

        # Share options
        options_frame = ttk.Labelframe(cloud_frame, text="Share Options", padding=15)
        options_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        options_frame.grid_columnconfigure(1, weight=1)

        # Expiry setting
        ttk.Label(options_frame, text="Link expires in:", font=("TkDefaultFont", 10)).grid(
            row=0, column=0, sticky="w", pady=5
        )
        expiry_frame = ttk.Frame(options_frame)
        expiry_frame.grid(row=0, column=1, sticky="w", padx=(15, 0))

        expiry_spinbox = ttk.Spinbox(
            expiry_frame,
            from_=1,
            to=365,
            textvariable=self.share_expiry_var,
            width=8
        )
        expiry_spinbox.pack(side="left")
        ttk.Label(expiry_frame, text="days").pack(side="left", padx=(8, 0))

        # Include documents option
        include_docs_check = ttk.Checkbutton(
            options_frame,
            text="Include attached documents and receipts",
            variable=self.include_documents_var
        )
        include_docs_check.grid(row=1, column=0, columnspan=2, sticky="w", pady=5)

        # Password protection option
        password_check = ttk.Checkbutton(
            options_frame,
            text="Password protect the shared file",
            variable=self.password_protect_var
        )
        password_check.grid(row=2, column=0, columnspan=2, sticky="w", pady=5)

        # Upload section
        upload_frame = ttk.Frame(cloud_frame)
        upload_frame.grid(row=2, column=0, sticky="ew", pady=20)
        upload_frame.grid_columnconfigure(0, weight=1)

        # Upload button (centered)
        button_container = ttk.Frame(upload_frame)
        button_container.pack()

        self.upload_button = ttk.Button(
            button_container,
            text="Upload & Share to Cloud",
            command=self.upload_to_cloud,
            bootstyle=SUCCESS,
            width=25
        )
        self.upload_button.pack(pady=10)
        self.upload_button.configure(state="disabled")

        # Progress bar
        self.upload_progress = ttk.Progressbar(
            button_container,
            mode='determinate',
            length=350
        )

        # Progress label
        self.upload_progress_label = ttk.Label(
            button_container,
            text="",
            font=("TkDefaultFont", 9)
        )

    def create_direct_export_tab(self):
        """Create the direct export tab"""
        export_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(export_frame, text="  Direct Export  ")

        export_frame.grid_columnconfigure(0, weight=1)

        # Export options
        options_frame = ttk.Labelframe(export_frame, text="Export Options", padding=15)
        options_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        # Description
        desc_label = ttk.Label(
            options_frame,
            text="Export company data to a file that you can share manually via email, USB drive, or other methods.",
            wraplength=550,
            justify="left",
            font=("TkDefaultFont", 10)
        )
        desc_label.pack(anchor="w", pady=(0, 15))

        # Export format options
        format_frame = ttk.Frame(options_frame)
        format_frame.pack(fill="x", pady=5)

        ttk.Label(format_frame, text="Export Format:", font=("TkDefaultFont", 10, "bold")).pack(side="left")

        cbx_radio = ttk.Radiobutton(
            format_frame,
            text="CBX (Cashbook Export)",
            variable=self.export_format_var,
            value="cbx"
        )
        cbx_radio.pack(side="left", padx=(20, 0))
        add_tooltip(cbx_radio, "Native Cashbook format with full data integrity")

        zip_radio = ttk.Radiobutton(
            format_frame,
            text="ZIP Archive",
            variable=self.export_format_var,
            value="zip"
        )
        zip_radio.pack(side="left", padx=(20, 0))
        add_tooltip(zip_radio, "Compressed archive format")

        # Export button
        export_button = ttk.Button(
            export_frame,
            text="Export Company Data",
            command=self.export_company_direct,
            bootstyle=INFO,
            width=25
        )
        export_button.grid(row=1, column=0, pady=25)

        # Recent exports info
        recent_frame = ttk.Labelframe(export_frame, text="Recent Exports", padding=15)
        recent_frame.grid(row=2, column=0, sticky="ew")

        self.recent_exports_label = ttk.Label(
            recent_frame,
            text="No recent exports",
            font=("TkDefaultFont", 9),
            foreground="gray"
        )
        self.recent_exports_label.pack(anchor="w")

    def create_share_history_tab(self):
        """Create the share history tab"""
        history_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(history_frame, text="  Share History  ")

        history_frame.grid_rowconfigure(1, weight=1)
        history_frame.grid_columnconfigure(0, weight=1)

        # Header with controls
        header_frame = ttk.Frame(history_frame)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.grid_columnconfigure(0, weight=1)

        ttk.Label(
            header_frame,
            text="All Shares and Cloud Uploads",
            font=("TkDefaultFont", 12, "bold")
        ).pack(side="left")

        # Filter controls
        filter_frame = ttk.Frame(header_frame)
        filter_frame.pack(side="right")

        ttk.Label(filter_frame, text="Filter:").pack(side="left", padx=(0, 8))

        self.history_filter_var = tk.StringVar(value="all")
        filter_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.history_filter_var,
            values=["all", "active", "expired", "revoked", "cloud_upload", "direct_export", "cloud_backup"],
            state="readonly",
            width=15
        )
        filter_combo.pack(side="left")
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.load_share_history())

        # History treeview
        tree_frame = ttk.Frame(history_frame)
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        columns = ("id", "date", "method", "provider", "status", "file", "expires", "downloads")
        self.history_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            height=12
        )

        # Configure columns
        self.history_tree.heading("id", text="ID")
        self.history_tree.heading("date", text="Date")
        self.history_tree.heading("method", text="Method")
        self.history_tree.heading("provider", text="Provider")
        self.history_tree.heading("status", text="Status")
        self.history_tree.heading("file", text="File Name")
        self.history_tree.heading("expires", text="Expires")
        self.history_tree.heading("downloads", text="Downloads")

        self.history_tree.column("id", width=50, anchor="center")
        self.history_tree.column("date", width=100, anchor="center")
        self.history_tree.column("method", width=100, anchor="center")
        self.history_tree.column("provider", width=80, anchor="center")
        self.history_tree.column("status", width=80, anchor="center")
        self.history_tree.column("file", width=180, anchor="w")
        self.history_tree.column("expires", width=100, anchor="center")
        self.history_tree.column("downloads", width=70, anchor="center")

        # Scrollbars
        y_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.history_tree.yview)
        x_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.history_tree.xview)
        self.history_tree.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)

        self.history_tree.grid(row=0, column=0, sticky="nsew")
        y_scrollbar.grid(row=0, column=1, sticky="ns")
        x_scrollbar.grid(row=1, column=0, sticky="ew")

        # Bind double-click for details
        self.history_tree.bind("<Double-1>", self.show_share_details)

        # Action buttons
        button_frame = ttk.Frame(history_frame)
        button_frame.grid(row=2, column=0, pady=(15, 0))

        ttk.Button(
            button_frame,
            text="Refresh",
            command=self.load_share_history,
            bootstyle="secondary-outline",
            width=12
        ).pack(side="left", padx=5)

        ttk.Button(
            button_frame,
            text="Copy Link",
            command=self.copy_share_link,
            bootstyle=PRIMARY,
            width=12
        ).pack(side="left", padx=5)

        ttk.Button(
            button_frame,
            text="View Details",
            command=lambda: self.show_share_details(None),
            bootstyle=INFO,
            width=12
        ).pack(side="left", padx=5)

        ttk.Button(
            button_frame,
            text="Revoke Access",
            command=self.revoke_share_access,
            bootstyle=DANGER,
            width=12
        ).pack(side="left", padx=5)

    def create_cloud_backup_tab(self):
        """Create the cloud backup tab"""
        backup_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(backup_frame, text="  Cloud Backup  ")

        backup_frame.grid_columnconfigure(0, weight=1)

        # Backup settings
        settings_frame = ttk.Labelframe(backup_frame, text="Automatic Backup Settings", padding=15)
        settings_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        settings_frame.grid_columnconfigure(1, weight=1)

        # Enable backup checkbox
        backup_check = ttk.Checkbutton(
            settings_frame,
            text="Enable automatic cloud backup",
            variable=self.backup_enabled_var,
            command=self.toggle_backup_settings
        )
        backup_check.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 15))

        # Backup frequency
        ttk.Label(settings_frame, text="Backup frequency:", font=("TkDefaultFont", 10)).grid(
            row=1, column=0, sticky="w", pady=5
        )

        freq_combo = ttk.Combobox(
            settings_frame,
            textvariable=self.backup_frequency_var,
            values=["daily", "weekly", "monthly"],
            state="readonly",
            width=15
        )
        freq_combo.grid(row=1, column=1, sticky="w", padx=(15, 0), pady=5)

        # Last backup info
        self.last_backup_label = ttk.Label(
            settings_frame,
            text="Last backup: Never",
            font=("TkDefaultFont", 10),
            foreground="gray"
        )
        self.last_backup_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(15, 5))

        # Next backup info
        self.next_backup_label = ttk.Label(
            settings_frame,
            text="Next scheduled backup: Not configured",
            font=("TkDefaultFont", 10),
            foreground="gray"
        )
        self.next_backup_label.grid(row=3, column=0, columnspan=2, sticky="w", pady=5)

        # Save settings button
        save_settings_btn = ttk.Button(
            settings_frame,
            text="Save Settings",
            command=self.save_backup_settings,
            bootstyle=SUCCESS,
            width=15
        )
        save_settings_btn.grid(row=4, column=0, columnspan=2, pady=(15, 0))

        # Manual backup section
        manual_frame = ttk.Labelframe(backup_frame, text="Manual Backup", padding=15)
        manual_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))

        ttk.Label(
            manual_frame,
            text="Create an immediate backup of your company data to the cloud.",
            font=("TkDefaultFont", 10)
        ).pack(anchor="w", pady=(0, 15))

        self.manual_backup_button = ttk.Button(
            manual_frame,
            text="Backup Now",
            command=self.manual_backup,
            bootstyle=WARNING,
            width=20
        )
        self.manual_backup_button.pack()

        # Backup progress
        self.backup_progress = ttk.Progressbar(
            manual_frame,
            mode='determinate',
            length=300
        )

        self.backup_progress_label = ttk.Label(
            manual_frame,
            text="",
            font=("TkDefaultFont", 9)
        )

        # Backup history
        history_frame = ttk.Labelframe(backup_frame, text="Recent Backups", padding=15)
        history_frame.grid(row=2, column=0, sticky="ew")

        self.backup_history_text = ttk.Label(
            history_frame,
            text="No backup history available",
            font=("TkDefaultFont", 9),
            foreground="gray"
        )
        self.backup_history_text.pack(anchor="w")

    def create_statistics_tab(self):
        """Create the statistics tab"""
        stats_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(stats_frame, text="  Statistics  ")

        stats_frame.grid_columnconfigure(0, weight=1)
        stats_frame.grid_columnconfigure(1, weight=1)

        # Summary statistics
        summary_frame = ttk.Labelframe(stats_frame, text="Sharing Summary", padding=15)
        summary_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 15))

        # Stats will be populated by load_statistics
        self.stats_labels = {}

        stats_items = [
            ("total_shares", "Total Shares:"),
            ("active_shares", "Active Shares:"),
            ("total_downloads", "Total Downloads:"),
            ("total_data", "Total Data Shared:")
        ]

        for i, (key, label) in enumerate(stats_items):
            row = i // 2
            col = (i % 2) * 2

            ttk.Label(summary_frame, text=label, font=("TkDefaultFont", 10, "bold")).grid(
                row=row, column=col, sticky="w", padx=(0, 10), pady=5
            )
            self.stats_labels[key] = ttk.Label(
                summary_frame, text="0", font=("TkDefaultFont", 10)
            )
            self.stats_labels[key].grid(row=row, column=col + 1, sticky="w", padx=(0, 30), pady=5)

        # By method breakdown
        method_frame = ttk.Labelframe(stats_frame, text="By Method", padding=15)
        method_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=(0, 15))

        self.method_stats_text = ttk.Label(
            method_frame,
            text="Loading...",
            font=("TkDefaultFont", 10),
            justify="left"
        )
        self.method_stats_text.pack(anchor="w")

        # By provider breakdown
        provider_frame = ttk.Labelframe(stats_frame, text="By Provider", padding=15)
        provider_frame.grid(row=1, column=1, sticky="nsew", padx=(10, 0), pady=(0, 15))

        self.provider_stats_text = ttk.Label(
            provider_frame,
            text="Loading...",
            font=("TkDefaultFont", 10),
            justify="left"
        )
        self.provider_stats_text.pack(anchor="w")

        # Refresh button
        ttk.Button(
            stats_frame,
            text="Refresh Statistics",
            command=self.load_statistics,
            bootstyle="info-outline",
            width=18
        ).grid(row=2, column=0, columnspan=2, pady=10)

        # Load initial statistics
        self.load_statistics()

    def create_status_bar(self, parent):
        """Create the status bar"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=2, column=0, sticky="ew")

        status_label = ttk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("TkDefaultFont", 9),
            foreground="gray"
        )
        status_label.pack(side="left")

        # Cloud availability indicator
        available = self.cloud_manager.get_available_providers()
        available_count = sum(1 for v in available.values() if v)

        availability_label = ttk.Label(
            status_frame,
            text=f"Cloud providers available: {available_count}/4",
            font=("TkDefaultFont", 9),
            foreground="gray"
        )
        availability_label.pack(side="right")

    # Cloud storage methods
    def connect_to_cloud(self):
        """Connect to selected cloud storage provider using admin settings"""
        provider = self.selected_cloud_var.get()
        self.status_var.set(f"Connecting to {provider}...")

        try:
            import json
            if not os.path.exists('cloud_settings.json'):
                messagebox.showerror(
                    "Configuration Missing",
                    "Cloud storage not configured.\n\nPlease ask your administrator to configure cloud settings in the Admin panel."
                )
                self.status_var.set("Cloud not configured")
                return

            with open('cloud_settings.json', 'r') as f:
                settings = json.load(f)

            provider_settings = settings.get(provider, {})
            if not provider_settings.get('enabled', False):
                messagebox.showerror(
                    "Provider Disabled",
                    f"{provider.title()} is not enabled.\n\nPlease ask your administrator to enable it in the Admin panel."
                )
                self.status_var.set(f"{provider.title()} not enabled")
                return

            # Build credentials based on provider
            credentials = self._build_credentials(provider, provider_settings)

            if self.cloud_manager.connect_provider(provider, credentials):
                provider_display = self._get_provider_display_name(provider)
                self.connection_status_label.configure(
                    text=f"Connected to {provider_display}",
                    foreground="green"
                )
                self.upload_button.configure(state="normal")
                self.status_var.set(f"Successfully connected to {provider_display}")
                messagebox.showinfo("Success", f"Connected to {provider_display} successfully!")
            else:
                self.status_var.set(f"Failed to connect to {provider}")
                messagebox.showerror("Error", f"Failed to connect. Please check admin configuration.")

        except Exception as e:
            self.status_var.set("Connection error")
            logger.exception("Failed to connect")

            messagebox.showerror("Connection Error", "Could not connect. Please check your connection settings.")

    def _build_credentials(self, provider: str, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Build credentials dictionary based on provider"""
        if provider == "dropbox":
            return {
                'app_key': settings.get('app_key', ''),
                'app_secret': settings.get('app_secret', ''),
                'access_token': settings.get('access_token', '')
            }
        elif provider == "gdrive":
            return {
                'client_id': settings.get('client_id', ''),
                'client_secret': settings.get('client_secret', ''),
                'credentials_file': settings.get('credentials_file', '')
            }
        elif provider == "onedrive":
            return {
                'client_id': settings.get('client_id', ''),
                'client_secret': settings.get('client_secret', ''),
                'tenant_id': settings.get('tenant_id', 'common')
            }
        elif provider == "s3":
            return {
                'access_key': settings.get('access_key', ''),
                'secret_key': settings.get('secret_key', ''),
                'bucket': settings.get('bucket', ''),
                'region': settings.get('region', 'us-east-1')
            }
        return {}

    def _get_provider_display_name(self, provider: str) -> str:
        """Get display name for provider"""
        names = {
            'dropbox': 'Dropbox',
            'gdrive': 'Google Drive',
            'onedrive': 'OneDrive',
            's3': 'AWS S3'
        }
        return names.get(provider, provider.title())

    def on_provider_changed(self):
        """Handle provider selection change"""
        provider = self.selected_cloud_var.get()
        provider_display = self._get_provider_display_name(provider)
        self.status_var.set(f"Selected {provider_display}")

        # Reset connection status
        self.connection_status_label.configure(text="Not connected", foreground="red")
        self.upload_button.configure(state="disabled")

        # Check if provider is configured
        try:
            import json
            if os.path.exists('cloud_settings.json'):
                with open('cloud_settings.json', 'r') as f:
                    settings = json.load(f)

                provider_settings = settings.get(provider, {})
                if provider_settings.get('enabled', False):
                    self.status_var.set(f"{provider_display} is configured - click Connect to proceed")
                else:
                    self.status_var.set(f"{provider_display} is not configured by administrator")
            else:
                self.status_var.set("Cloud storage not configured by administrator")
        except Exception as e:
            logger.debug(f"Suppressed: {e}")

    def update_cloud_status(self):
        """Update cloud connection status display"""
        status = self.cloud_manager.get_connection_status()

        for provider_name, provider_status in status.items():
            if provider_status['connected'] and provider_status['active']:
                provider_display = self._get_provider_display_name(provider_name)
                self.connection_status_label.configure(
                    text=f"Connected to {provider_display}",
                    foreground="green"
                )
                self.upload_button.configure(state="normal")
                self.selected_cloud_var.set(provider_name)
                return

        self.connection_status_label.configure(text="Not connected", foreground="red")
        self.upload_button.configure(state="disabled")

    def upload_to_cloud(self):
        """Upload company data to cloud storage with progress tracking (threaded)"""
        # Disable upload button during process
        self.upload_button.configure(state="disabled")
        self.status_var.set("Preparing upload...")

        # Show progress bar
        self.upload_progress.pack(pady=(10, 5))
        self.upload_progress_label.pack()

        self.update_progress(10, "Preparing export...")

        import threading
        thread = threading.Thread(target=self._upload_to_cloud_worker, daemon=True)
        thread.start()

    def _upload_to_cloud_worker(self):
        """Background worker for cloud upload"""
        try:
            from utils.company_export_import import CompanyExportImport
            import tempfile

            with tempfile.NamedTemporaryFile(suffix='.cbx', delete=False) as temp_file:
                temp_export_path = temp_file.name

            self.after(0, lambda: self.update_progress(30, "Exporting company data..."))

            exporter = CompanyExportImport(self.db_path)
            export_result = exporter.export_company(temp_export_path)

            if not export_result['success']:
                self.after(0, lambda: self._upload_error(f"Failed to export: {export_result['message']}"))
                return

            self.after(0, lambda: self.update_progress(60, "Uploading to cloud storage..."))

            expires_in_days = int(self.share_expiry_var.get())

            def upload_progress_callback(bytes_uploaded, total_bytes):
                if total_bytes > 0:
                    progress = 60 + (30 * bytes_uploaded / total_bytes)
                    self.after(0, lambda p=progress, b=bytes_uploaded, t=total_bytes:
                               self.update_progress(p, f"Uploading... {b:,}/{t:,} bytes"))

            upload_result = self.cloud_manager.upload_company_export(
                temp_export_path, self.company_name, expires_in_days,
                progress_callback=upload_progress_callback
            )

            self.after(0, lambda: self.update_progress(95, "Finalizing..."))

            file_size = os.path.getsize(temp_export_path)
            with open(temp_export_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()

            try:
                os.unlink(temp_export_path)
            except Exception as e:
                logger.debug(f"Suppressed: {e}")

            if upload_result['success']:
                self.after(0, lambda: self.update_progress(100, "Upload completed!"))

                self.share_history.create_share_record(
                    company_name=self.company_name,
                    share_method=ShareHistory.METHOD_CLOUD_UPLOAD,
                    provider=self.selected_cloud_var.get(),
                    file_name=os.path.basename(upload_result.get('remote_path', '')),
                    file_size=file_size,
                    remote_path=upload_result.get('remote_path', ''),
                    share_link=upload_result.get('share_link', ''),
                    password_protected=self.password_protect_var.get(),
                    expires_in_days=expires_in_days,
                    records_count=export_result['metadata'].get('total_records', 0),
                    tables_count=export_result['metadata'].get('total_tables', 0),
                    data_hash=file_hash
                )

                self.after(0, lambda: self._upload_success(upload_result, export_result))
            else:
                self.after(0, lambda: self._upload_error(
                    f"Failed to upload: {upload_result.get('error', 'Unknown error')}"))

        except Exception as e:
            self.after(0, lambda: self._upload_error(f"An error occurred: {str(e)}"))

    def _upload_success(self, upload_result, export_result):
        """Handle successful upload on main thread"""
        if not self.winfo_exists():
            return
        self.show_upload_success_dialog(upload_result, export_result)
        self.load_share_history()
        self.load_statistics()
        self.upload_button.configure(state="normal")
        self.after(2000, self.hide_progress)

    def _upload_error(self, message):
        """Handle upload error on main thread"""
        if not self.winfo_exists():
            return
        self.hide_progress()
        self.upload_button.configure(state="normal")
        messagebox.showerror("Upload Error", message)

    def update_progress(self, value, text):
        """Update progress bar and label"""
        if not self.winfo_exists():
            return
        self.upload_progress['value'] = value
        self.upload_progress_label.configure(text=text)
        self.status_var.set(text)
        self.update_idletasks()

    def hide_progress(self):
        """Hide progress bar and label"""
        self.upload_progress.pack_forget()
        self.upload_progress_label.pack_forget()

    def show_upload_success_dialog(self, upload_result: Dict, export_result: Dict):
        """Show enhanced success dialog"""
        dialog = tk.Toplevel(self)
        dialog.title("Upload Successful")
        dialog.geometry("520x420")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        def _close_upload():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_upload)
        dialog.bind("<Escape>", lambda e: _close_upload())

        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 260
        y = (dialog.winfo_screenheight() // 2) - 210
        dialog.geometry(f"520x420+{x}+{y}")

        main_frame = ttk.Frame(dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Success title
        ttk.Label(
            main_frame,
            text="Upload Successful!",
            font=("TkDefaultFont", 16, "bold"),
            foreground="green"
        ).pack(pady=(0, 20))

        # Details frame
        details_frame = ttk.Frame(main_frame)
        details_frame.pack(fill="x", pady=(0, 20))

        details = [
            ("File:", os.path.basename(upload_result.get('remote_path', 'N/A'))),
            ("Size:", f"{upload_result.get('file_size', 0):,} bytes"),
            ("Records:", f"{export_result['metadata'].get('total_records', 0):,}"),
            ("Tables:", f"{export_result['metadata'].get('total_tables', 0)}"),
            ("Provider:", self._get_provider_display_name(self.selected_cloud_var.get())),
            ("Expires:", f"{self.share_expiry_var.get()} days")
        ]

        for label, value in details:
            row = ttk.Frame(details_frame)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label, font=("TkDefaultFont", 10, "bold"), width=12).pack(side="left")
            ttk.Label(row, text=value, font=("TkDefaultFont", 10)).pack(side="left")

        # Share link section
        share_link = upload_result.get('share_link', '')
        if share_link:
            link_frame = ttk.Labelframe(main_frame, text="Share Link", padding=10)
            link_frame.pack(fill="x", pady=(0, 20))

            link_entry = ttk.Entry(link_frame, font=("TkDefaultFont", 9))
            link_entry.pack(fill="x", pady=(0, 10))
            link_entry.insert(0, share_link)
            link_entry.configure(state="readonly")

            ttk.Button(
                link_frame,
                text="Copy Link",
                command=lambda: self.copy_to_clipboard(share_link, dialog),
                bootstyle=PRIMARY,
                width=15
            ).pack()

        # Close button
        ttk.Button(
            main_frame,
            text="Close",
            command=_close_upload,
            bootstyle=SECONDARY,
            width=15
        ).pack(pady=(10, 0))

    def copy_to_clipboard(self, text, dialog=None):
        """Copy text to clipboard"""
        target = dialog if dialog else self
        target.clipboard_clear()
        target.clipboard_append(text)
        self.status_var.set("Link copied to clipboard")
        if dialog:
            messagebox.showinfo("Copied", "Share link copied to clipboard!", parent=dialog)

    def export_company_direct(self):
        """Export company data directly to file"""
        from utils.company_export_import import CompanyExportImport

        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = ".cbx" if self.export_format_var.get() == "cbx" else ".zip"
            default_filename = f"{self.company_name}_{timestamp}{ext}"

            export_path = filedialog.asksaveasfilename(
                title="Export Company Data",
                defaultextension=ext,
                filetypes=[
                    ("Cashbook Export Files", "*.cbx"),
                    ("ZIP Files", "*.zip"),
                    ("All Files", "*.*")
                ],
                initialfile=default_filename
            )

            if export_path:
                self.status_var.set("Exporting company data...")

                exporter = CompanyExportImport(self.db_path)
                result = exporter.export_company(export_path)

                if result['success']:
                    file_size = os.path.getsize(export_path)

                    # Calculate file hash
                    with open(export_path, 'rb') as f:
                        file_hash = hashlib.sha256(f.read()).hexdigest()

                    # Record in share history
                    self.share_history.create_share_record(
                        company_name=self.company_name,
                        share_method=ShareHistory.METHOD_DIRECT_EXPORT,
                        provider=ShareHistory.PROVIDER_LOCAL,
                        file_name=os.path.basename(export_path),
                        file_size=file_size,
                        file_path=export_path,
                        records_count=result['metadata'].get('total_records', 0),
                        tables_count=result['metadata'].get('total_tables', 0),
                        data_hash=file_hash
                    )

                    self.status_var.set(f"Export successful: {os.path.basename(export_path)}")

                    # Update recent exports label
                    self.recent_exports_label.configure(
                        text=f"Last export: {os.path.basename(export_path)} ({file_size:,} bytes)",
                        foreground="black"
                    )

                    # Refresh history
                    self.load_share_history()
                    self.load_statistics()

                    messagebox.showinfo(
                        "Export Successful",
                        f"Company data exported successfully!\n\n"
                        f"File: {export_path}\n"
                        f"Size: {file_size:,} bytes\n"
                        f"Records: {result['metadata'].get('total_records', 0):,}"
                    )
                else:
                    self.status_var.set("Export failed")
                    messagebox.showerror("Export Failed", f"Failed to export: {result['message']}")

        except Exception as e:
            self.status_var.set("Export error")
            logger.exception("An error occurred")

            messagebox.showerror("Export Error", "An unexpected error occurred. Please try again.")

    def load_share_history(self):
        """Load share history from database"""
        # Clear existing items
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        try:
            # Get filter value
            filter_value = self.history_filter_var.get()

            # Build query parameters
            status = None
            method = None

            if filter_value in ['active', 'expired', 'revoked']:
                status = filter_value
            elif filter_value in ['cloud_upload', 'direct_export', 'cloud_backup']:
                method = filter_value

            # Get history from database
            history = self.share_history.get_share_history(
                company_name=self.company_name,
                status=status,
                method=method,
                limit=100
            )

            for record in history:
                # Format date
                created_at = record.get('created_at', '')
                if created_at:
                    try:
                        dt = datetime.datetime.fromisoformat(created_at)
                        date_str = dt.strftime("%Y-%m-%d %H:%M")
                    except Exception as e:
                        logger.debug(f"Suppressed: {e}")
                        date_str = created_at[:16] if len(created_at) > 16 else created_at
                else:
                    date_str = "N/A"

                # Format expiry
                expires_at = record.get('expires_at', '')
                if expires_at:
                    try:
                        dt = datetime.datetime.fromisoformat(expires_at)
                        expires_str = dt.strftime("%Y-%m-%d")
                    except Exception as e:
                        logger.debug(f"Suppressed: {e}")
                        expires_str = "N/A"
                else:
                    expires_str = "N/A"

                # Format method display
                method_display = {
                    'cloud_upload': 'Cloud Upload',
                    'direct_export': 'Direct Export',
                    'cloud_backup': 'Cloud Backup',
                    'email_share': 'Email'
                }.get(record.get('share_method', ''), record.get('share_method', ''))

                # Format provider display
                provider_display = self._get_provider_display_name(record.get('provider', 'local'))

                # Format status with color tag
                status_display = record.get('status', '').title()

                self.history_tree.insert("", "end", values=(
                    record.get('id', ''),
                    date_str,
                    method_display,
                    provider_display,
                    status_display,
                    record.get('file_name', 'N/A'),
                    expires_str,
                    record.get('download_count', 0)
                ), tags=(record.get('status', ''),))

            # Configure tags for status colors
            self.history_tree.tag_configure('active', foreground='green')
            self.history_tree.tag_configure('expired', foreground='orange')
            self.history_tree.tag_configure('revoked', foreground='red')
            self.history_tree.tag_configure('completed', foreground='blue')

            self.status_var.set(f"Loaded {len(history)} share records")

        except Exception as e:
            self.status_var.set("Error loading history")
            logger.exception("Failed to load share history")

            messagebox.showerror("Error", "Could not load share history. Please try again.")

    def show_share_details(self, event):
        """Show detailed information about selected share"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a share record to view details.")
            return

        item = selection[0]
        values = self.history_tree.item(item, "values")

        if not values or not values[0]:
            return

        share_id = int(values[0])

        try:
            # Get full record from database
            history = self.share_history.get_share_history(company_name=self.company_name)
            record = next((r for r in history if r['id'] == share_id), None)

            if not record:
                messagebox.showerror("Error", "Share record not found.")
                return

            # Create details dialog
            dialog = tk.Toplevel(self)
            dialog.title(f"Share Details - ID {share_id}")
            dialog.geometry("500x500")
            dialog.transient(self)
            dialog.grab_set()

            def _close_details():
                self.focus_set()
                dialog.destroy()

            dialog.protocol("WM_DELETE_WINDOW", _close_details)
            dialog.bind("<Escape>", lambda e: _close_details())

            # Center dialog
            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() // 2) - 250
            y = (dialog.winfo_screenheight() // 2) - 250
            dialog.geometry(f"500x500+{x}+{y}")

            main_frame = ttk.Frame(dialog, padding=20)
            main_frame.pack(fill="both", expand=True)

            ttk.Label(
                main_frame,
                text=f"Share Record #{share_id}",
                font=("TkDefaultFont", 14, "bold")
            ).pack(pady=(0, 20))

            # Details in a scrollable frame
            details_frame = ttk.Frame(main_frame)
            details_frame.pack(fill="both", expand=True)

            details = [
                ("Company:", record.get('company_name', 'N/A')),
                ("Method:", record.get('share_method', 'N/A')),
                ("Provider:", self._get_provider_display_name(record.get('provider', 'local'))),
                ("Status:", record.get('status', 'N/A').title()),
                ("File Name:", record.get('file_name', 'N/A')),
                ("File Size:", f"{record.get('file_size', 0):,} bytes"),
                ("Records:", f"{record.get('records_count', 0):,}"),
                ("Tables:", record.get('tables_count', 0)),
                ("Created:", record.get('created_at', 'N/A')[:19] if record.get('created_at') else 'N/A'),
                ("Expires:", record.get('expires_at', 'N/A')[:10] if record.get('expires_at') else 'Never'),
                ("Downloads:", record.get('download_count', 0)),
                ("Last Accessed:", record.get('last_accessed_at', 'Never')[:19] if record.get('last_accessed_at') else 'Never'),
                ("Password Protected:", "Yes" if record.get('password_protected') else "No"),
            ]

            for label, value in details:
                row = ttk.Frame(details_frame)
                row.pack(fill="x", pady=3)
                ttk.Label(row, text=label, font=("TkDefaultFont", 10, "bold"), width=18, anchor="w").pack(side="left")
                ttk.Label(row, text=str(value), font=("TkDefaultFont", 10), wraplength=300, anchor="w").pack(side="left", fill="x")

            # Share link if available
            share_link = record.get('share_link', '')
            if share_link:
                ttk.Separator(main_frame).pack(fill="x", pady=15)
                link_frame = ttk.Frame(main_frame)
                link_frame.pack(fill="x")

                ttk.Label(link_frame, text="Share Link:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
                link_entry = ttk.Entry(link_frame, font=("TkDefaultFont", 9))
                link_entry.pack(fill="x", pady=5)
                link_entry.insert(0, share_link)
                link_entry.configure(state="readonly")

                ttk.Button(
                    link_frame,
                    text="Copy Link",
                    command=lambda: self.copy_to_clipboard(share_link, dialog),
                    bootstyle=PRIMARY,
                    width=12
                ).pack(pady=5)

            # Close button
            ttk.Button(
                main_frame,
                text="Close",
                command=_close_details,
                bootstyle=SECONDARY,
                width=12
            ).pack(pady=(15, 0))

        except Exception as e:
            logger.exception("Failed to load share details")

            messagebox.showerror("Error", "Could not load share details. Please try again.")

    def copy_share_link(self):
        """Copy the share link of selected item"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a share record.")
            return

        item = selection[0]
        values = self.history_tree.item(item, "values")

        if not values or not values[0]:
            return

        share_id = int(values[0])

        try:
            history = self.share_history.get_share_history(company_name=self.company_name)
            record = next((r for r in history if r['id'] == share_id), None)

            if record and record.get('share_link'):
                self.copy_to_clipboard(record['share_link'])
                messagebox.showinfo("Copied", "Share link copied to clipboard!")
            else:
                messagebox.showwarning("No Link", "This share record does not have a share link.")

        except Exception as e:
            logger.exception("Failed to copy link")

            messagebox.showerror("Error", "Could not copy link. Please try again.")

    def revoke_share_access(self):
        """Revoke access to a shared file"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a share to revoke.")
            return

        item = selection[0]
        values = self.history_tree.item(item, "values")

        if not values or not values[0]:
            return

        share_id = int(values[0])
        status = values[4] if len(values) > 4 else ''

        if status.lower() != 'active':
            messagebox.showwarning("Cannot Revoke", "Only active shares can be revoked.")
            return

        if not messagebox.askyesno("Confirm Revocation",
                                    f"Are you sure you want to revoke share #{share_id}?\n\n"
                                    "This will invalidate the share link and prevent further access."):
            return

        try:
            if self.share_history.revoke_share(share_id):
                self.status_var.set(f"Share #{share_id} has been revoked")
                self.load_share_history()
                self.load_statistics()
                messagebox.showinfo("Success", f"Share #{share_id} has been revoked successfully.")
            else:
                messagebox.showerror("Error", "Failed to revoke share. It may already be revoked or expired.")

        except Exception as e:
            logger.exception("Failed to revoke share")

            messagebox.showerror("Error", "Could not revoke share. Please try again.")

    # Backup methods
    def load_backup_settings(self):
        """Load backup settings from database"""
        try:
            schedule = self.share_history.get_backup_schedule(self.company_name)

            if schedule:
                self.backup_enabled_var.set(schedule.get('enabled', False))
                self.backup_frequency_var.set(schedule.get('frequency', 'daily'))

                last_backup = schedule.get('last_backup_at')
                if last_backup:
                    try:
                        dt = datetime.datetime.fromisoformat(last_backup)
                        self.last_backup_label.configure(
                            text=f"Last backup: {dt.strftime('%Y-%m-%d %H:%M')}",
                            foreground="black"
                        )
                    except Exception as e:
                        logger.debug(f"Suppressed: {e}")
                        self.last_backup_label.configure(text=f"Last backup: {last_backup[:16]}")

                next_backup = schedule.get('next_backup_at')
                if next_backup and schedule.get('enabled'):
                    try:
                        dt = datetime.datetime.fromisoformat(next_backup)
                        self.next_backup_label.configure(
                            text=f"Next scheduled backup: {dt.strftime('%Y-%m-%d %H:%M')}",
                            foreground="blue"
                        )
                    except Exception as e:
                        logger.debug(f"Suppressed: {e}")
                        self.next_backup_label.configure(text=f"Next scheduled backup: {next_backup[:16]}")
                else:
                    self.next_backup_label.configure(
                        text="Next scheduled backup: Disabled",
                        foreground="gray"
                    )

            # Load recent backup history
            backups = self.share_history.get_share_history(
                company_name=self.company_name,
                method=ShareHistory.METHOD_CLOUD_BACKUP,
                limit=5
            )

            if backups:
                backup_text = []
                for backup in backups[:5]:
                    created = backup.get('created_at', '')[:16] if backup.get('created_at') else 'N/A'
                    status = backup.get('status', 'unknown')
                    provider = self._get_provider_display_name(backup.get('provider', 'unknown'))
                    backup_text.append(f"{created} - {provider} ({status})")

                self.backup_history_text.configure(
                    text="\n".join(backup_text),
                    foreground="black"
                )
            else:
                self.backup_history_text.configure(
                    text="No backup history available",
                    foreground="gray"
                )

        except Exception as e:
            self.status_var.set("Error loading backup settings")

    def save_backup_settings(self):
        """Save backup settings to database"""
        try:
            provider = self.selected_cloud_var.get()

            self.share_history.set_backup_schedule(
                company_name=self.company_name,
                provider=provider,
                frequency=self.backup_frequency_var.get(),
                enabled=self.backup_enabled_var.get()
            )

            self.status_var.set("Backup settings saved")
            self.load_backup_settings()
            messagebox.showinfo("Success", "Backup settings saved successfully.")

        except Exception as e:
            logger.exception("Failed to save backup settings")

            messagebox.showerror("Error", "Could not save backup settings. Please try again.")

    def toggle_backup_settings(self):
        """Toggle backup settings based on checkbox"""
        enabled = self.backup_enabled_var.get()
        if enabled:
            self.status_var.set("Automatic backup enabled")
        else:
            self.status_var.set("Automatic backup disabled")

    def manual_backup(self):
        """Perform manual backup to cloud"""
        provider = self.cloud_manager.get_active_provider()
        if not provider:
            messagebox.showwarning(
                "Not Connected",
                "Please connect to a cloud provider first.\n\n"
                "Go to the Cloud Upload tab and click Connect."
            )
            return

        if not messagebox.askyesno("Confirm Backup",
                                    f"Create a backup of {self.company_name} to cloud?\n\n"
                                    f"Provider: {self._get_provider_display_name(self.selected_cloud_var.get())}"):
            return

        try:
            self.manual_backup_button.configure(state="disabled")
            self.backup_progress.pack(pady=(15, 5))
            self.backup_progress_label.pack()

            # Step 1: Prepare
            self.backup_progress['value'] = 10
            self.backup_progress_label.configure(text="Preparing backup...")
            self.update_idletasks()

            from utils.company_export_import import CompanyExportImport
            import tempfile

            with tempfile.NamedTemporaryFile(suffix='.cbx', delete=False) as temp_file:
                temp_export_path = temp_file.name

            # Step 2: Export
            self.backup_progress['value'] = 30
            self.backup_progress_label.configure(text="Exporting company data...")
            self.update_idletasks()

            exporter = CompanyExportImport(self.db_path)
            export_result = exporter.export_company(temp_export_path)

            if not export_result['success']:
                raise BusinessLogicError(f"Export failed: {export_result['message']}")

            # Step 3: Upload
            self.backup_progress['value'] = 60
            self.backup_progress_label.configure(text="Uploading to cloud...")
            self.update_idletasks()

            def progress_callback(bytes_uploaded, total_bytes):
                if total_bytes > 0:
                    progress = 60 + (30 * bytes_uploaded / total_bytes)
                    self.backup_progress['value'] = progress
                    self.update_idletasks()

            upload_result = self.cloud_manager.upload_company_export(
                temp_export_path,
                self.company_name,
                expires_in_days=365,  # Backups don't expire quickly
                progress_callback=progress_callback
            )

            file_size = os.path.getsize(temp_export_path)

            # Calculate hash
            with open(temp_export_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()

            # Cleanup
            try:
                os.unlink(temp_export_path)
            except Exception as e:
                logger.debug(f"Suppressed: {e}")

            if upload_result['success']:
                self.backup_progress['value'] = 100
                self.backup_progress_label.configure(text="Backup completed!")
                self.update_idletasks()

                # Record in history
                self.share_history.create_share_record(
                    company_name=self.company_name,
                    share_method=ShareHistory.METHOD_CLOUD_BACKUP,
                    provider=self.selected_cloud_var.get(),
                    file_name=os.path.basename(upload_result.get('remote_path', '')),
                    file_size=file_size,
                    remote_path=upload_result.get('remote_path', ''),
                    share_link=upload_result.get('share_link', ''),
                    expires_in_days=365,
                    records_count=export_result['metadata'].get('total_records', 0),
                    tables_count=export_result['metadata'].get('total_tables', 0),
                    data_hash=file_hash,
                    notes="Manual backup"
                )

                # Update backup schedule
                self.share_history.update_backup_completed(
                    self.company_name,
                    self.selected_cloud_var.get()
                )

                self.status_var.set("Backup completed successfully")
                self.load_backup_settings()
                self.load_share_history()
                self.load_statistics()

                messagebox.showinfo("Backup Complete",
                                    f"Company data backed up successfully!\n\n"
                                    f"Provider: {self._get_provider_display_name(self.selected_cloud_var.get())}\n"
                                    f"Size: {file_size:,} bytes\n"
                                    f"Records: {export_result['metadata'].get('total_records', 0):,}")

            else:
                raise CashbookError(upload_result.get('error', 'Upload failed'))

        except Exception as e:
            self.status_var.set("Backup failed")
            logger.exception("Backup failed")

            messagebox.showerror("Backup Error", "Backup failed. Please try again.")

        finally:
            self.manual_backup_button.configure(state="normal")
            self.after(2000, lambda: (
                self.backup_progress.pack_forget(),
                self.backup_progress_label.pack_forget()
            ))

    def load_statistics(self):
        """Load and display sharing statistics"""
        try:
            stats = self.share_history.get_share_statistics(self.company_name)

            # Update summary labels
            self.stats_labels['total_shares'].configure(text=str(stats.get('total_shares', 0)))
            self.stats_labels['active_shares'].configure(text=str(stats.get('active_shares', 0)))
            self.stats_labels['total_downloads'].configure(text=str(stats.get('total_downloads', 0)))
            self.stats_labels['total_data'].configure(
                text=f"{stats.get('total_mb_shared', 0):.2f} MB"
            )

            # Update by method breakdown
            by_method = stats.get('by_method', {})
            method_lines = []
            for method, count in by_method.items():
                method_display = {
                    'cloud_upload': 'Cloud Upload',
                    'direct_export': 'Direct Export',
                    'cloud_backup': 'Cloud Backup',
                    'email_share': 'Email'
                }.get(method, method)
                method_lines.append(f"{method_display}: {count}")

            self.method_stats_text.configure(
                text="\n".join(method_lines) if method_lines else "No data yet"
            )

            # Update by provider breakdown
            by_provider = stats.get('by_provider', {})
            provider_lines = []
            for provider, count in by_provider.items():
                provider_display = self._get_provider_display_name(provider)
                provider_lines.append(f"{provider_display}: {count}")

            self.provider_stats_text.configure(
                text="\n".join(provider_lines) if provider_lines else "No data yet"
            )

        except Exception as e:
            self.status_var.set("Error loading statistics")

    def show_help(self):
        """Show help information"""
        help_text = """SHARE FRAME HELP

This module provides multiple ways to share your company data:

CLOUD UPLOAD
- Upload company data to cloud storage (Dropbox, Google Drive, OneDrive, AWS S3)
- Generate shareable links with configurable expiration
- Track all uploads with audit trail

DIRECT EXPORT
- Export company data to a local file (CBX or ZIP format)
- Share manually via email, USB drive, or other methods

SHARE HISTORY
- View all shares, uploads, and exports
- Filter by status (active, expired, revoked)
- Copy share links
- Revoke access to active shares

CLOUD BACKUP
- Configure automatic scheduled backups
- Perform manual backups on demand
- Track backup history

STATISTICS
- View sharing statistics and trends
- Monitor data usage by method and provider

CONFIGURATION
Cloud storage must be configured by your administrator in the Admin panel before use.

For support, contact your system administrator."""

        # Create help dialog
        dialog = tk.Toplevel(self)
        dialog.title("Share Frame Help")
        dialog.geometry("550x500")
        dialog.transient(self)

        def _close_share_help():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_share_help)
        dialog.bind("<Escape>", lambda e: _close_share_help())

        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 275
        y = (dialog.winfo_screenheight() // 2) - 250
        dialog.geometry(f"550x500+{x}+{y}")

        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Scrollable text
        text_widget = tk.Text(
            main_frame,
            wrap="word",
            font=("TkDefaultFont", 10),
            padx=10,
            pady=10
        )
        text_widget.pack(fill="both", expand=True)
        text_widget.insert("1.0", help_text)
        text_widget.configure(state="disabled")

        # Close button
        ttk.Button(
            main_frame,
            text="Close",
            command=_close_share_help,
            bootstyle=SECONDARY,
            width=12
        ).pack(pady=(15, 0))
