#!/usr/bin/env python3
"""
Share Frame - Central hub for sharing company data
Provides multiple sharing methods including cloud integration
"""

import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip
import datetime
import os
from typing import Dict, Any
from utils.cloud_storage import CloudStorageManager


class ShareFrame(ttk.Frame):
    """
    Share Frame for company data sharing with cloud integration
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

        # Initialize variables
        self.setup_variables()

        # Create the UI
        self.create_widgets()

        # Load initial data
        self.load_share_history()

        # Update cloud connection status
        self.update_cloud_status()
    
    def setup_variables(self):
        """Initialize tkinter variables"""
        self.status_var = tk.StringVar(value="Ready to share company data")
        self.selected_cloud_var = tk.StringVar(value="dropbox")
        self.share_expiry_var = tk.StringVar(value="30")  # days
        self.include_documents_var = tk.BooleanVar(value=True)
        self.password_protect_var = tk.BooleanVar(value=False)
    
    def create_widgets(self):
        """Create the main UI widgets"""
        # Configure grid weights
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        
        # Header
        self.create_header(main_frame)
        
        # Notebook for different sharing methods
        self.create_notebook(main_frame)
        
        # Status bar
        self.create_status_bar(main_frame)
        
        # Action buttons
        self.create_action_buttons(main_frame)
    
    def create_header(self, parent):
        """Create the header section"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(
            header_frame, 
            text=f"Share Company Data - {self.company_name}",
            font=("Segoe UI", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, sticky="w")
        
        # Subtitle
        subtitle_label = ttk.Label(
            header_frame,
            text="Share your company data securely with collaborators using cloud storage or direct export",
            font=("Segoe UI", 10),
            foreground="gray"
        )
        subtitle_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))
    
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
    
    def create_cloud_upload_tab(self):
        """Create the cloud upload tab"""
        cloud_frame = ttk.Frame(self.notebook)
        self.notebook.add(cloud_frame, text="☁️ Cloud Upload")
        
        # Configure grid
        cloud_frame.grid_columnconfigure(0, weight=1)
        
        # Cloud provider selection
        provider_frame = ttk.LabelFrame(cloud_frame, text="Cloud Storage Provider", padding=10)
        provider_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        provider_frame.grid_columnconfigure(1, weight=1)
        
        # Provider options in a grid
        providers = [
            ("📦 Dropbox", "dropbox"),
            ("📁 Google Drive", "gdrive"),
            ("☁️ OneDrive", "onedrive"),
            ("🪣 AWS S3", "s3")
        ]

        for i, (text, value) in enumerate(providers):
            radio = ttk.Radiobutton(
                provider_frame,
                text=text,
                variable=self.selected_cloud_var,
                value=value,
                command=self.on_provider_changed
            )
            row = i // 2
            col = i % 2
            radio.grid(row=row, column=col, sticky="w", padx=(0, 20), pady=2)
        
        # Connection status
        self.connection_status_label = ttk.Label(
            provider_frame,
            text="Not connected",
            foreground="red"
        )
        self.connection_status_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))
        
        # Connect button
        connect_button = ttk.Button(
            provider_frame,
            text="Connect to Cloud",
            command=self.connect_to_cloud,
            bootstyle=PRIMARY
        )
        connect_button.grid(row=1, column=2, sticky="e", pady=(5, 0))
        
        # Share options
        options_frame = ttk.LabelFrame(cloud_frame, text="Share Options", padding=10)
        options_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        options_frame.grid_columnconfigure(1, weight=1)
        
        # Expiry setting
        ttk.Label(options_frame, text="Link expires in:").grid(row=0, column=0, sticky="w")
        expiry_frame = ttk.Frame(options_frame)
        expiry_frame.grid(row=0, column=1, sticky="w", padx=(10, 0))
        
        expiry_spinbox = ttk.Spinbox(
            expiry_frame,
            from_=1,
            to=365,
            textvariable=self.share_expiry_var,
            width=10
        )
        expiry_spinbox.pack(side="left")
        ttk.Label(expiry_frame, text="days").pack(side="left", padx=(5, 0))
        
        # Include documents option
        include_docs_check = ttk.Checkbutton(
            options_frame,
            text="Include attached documents and receipts",
            variable=self.include_documents_var
        )
        include_docs_check.grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))
        
        # Password protection option
        password_check = ttk.Checkbutton(
            options_frame,
            text="Password protect the shared file",
            variable=self.password_protect_var
        )
        password_check.grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 0))
        
        # Upload section
        upload_section = ttk.Frame(cloud_frame)
        upload_section.grid(row=2, column=0, pady=20, sticky="ew")
        upload_section.grid_columnconfigure(0, weight=1)

        # Upload button
        upload_button = ttk.Button(
            upload_section,
            text="🚀 Upload & Share to Cloud",
            command=self.upload_to_cloud,
            bootstyle=SUCCESS,
            width=30
        )
        upload_button.pack(pady=(0, 10))

        # Progress bar (initially hidden)
        self.upload_progress = ttk.Progressbar(
            upload_section,
            mode='determinate',
            length=300
        )

        # Progress label
        self.upload_progress_label = ttk.Label(
            upload_section,
            text="",
            font=("Segoe UI", 9)
        )

        # Store references
        self.upload_button = upload_button
        self.upload_button.configure(state="disabled")  # Initially disabled
    
    def create_direct_export_tab(self):
        """Create the direct export tab"""
        export_frame = ttk.Frame(self.notebook)
        self.notebook.add(export_frame, text="📁 Direct Export")
        
        # Configure grid
        export_frame.grid_columnconfigure(0, weight=1)
        
        # Export options
        options_frame = ttk.LabelFrame(export_frame, text="Export Options", padding=10)
        options_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        
        # Description
        desc_label = ttk.Label(
            options_frame,
            text="Export company data to a file that you can manually share via email, USB, or other methods.",
            wraplength=500,
            justify="left"
        )
        desc_label.pack(anchor="w", pady=(0, 10))
        
        # Export format options
        format_frame = ttk.Frame(options_frame)
        format_frame.pack(fill="x", pady=5)
        
        ttk.Label(format_frame, text="Export Format:").pack(side="left")
        
        self.export_format_var = tk.StringVar(value="cbx")
        
        cbx_radio = ttk.Radiobutton(
            format_frame,
            text="CBX (Cashbook Export)",
            variable=self.export_format_var,
            value="cbx"
        )
        cbx_radio.pack(side="left", padx=(10, 0))
        
        zip_radio = ttk.Radiobutton(
            format_frame,
            text="ZIP Archive",
            variable=self.export_format_var,
            value="zip"
        )
        zip_radio.pack(side="left", padx=(10, 0))
        
        # Export button
        export_button = ttk.Button(
            export_frame,
            text="📦 Export Company Data",
            command=self.export_company_direct,
            bootstyle=INFO,
            width=30
        )
        export_button.grid(row=1, column=0, pady=20)
    
    def create_share_history_tab(self):
        """Create the share history tab"""
        history_frame = ttk.Frame(self.notebook)
        self.notebook.add(history_frame, text="📋 Share History")
        
        # Configure grid
        history_frame.grid_rowconfigure(1, weight=1)
        history_frame.grid_columnconfigure(0, weight=1)
        
        # Header
        header_label = ttk.Label(
            history_frame,
            text="Recent Shares and Cloud Uploads",
            font=("Segoe UI", 12, "bold")
        )
        header_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)
        
        # History treeview
        columns = ("Date", "Method", "Recipient", "Status", "Expires")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=10)
        
        # Configure columns
        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=120)
        
        # Scrollbar
        history_scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=history_scrollbar.set)
        
        # Grid the treeview and scrollbar
        self.history_tree.grid(row=1, column=0, sticky="nsew", padx=(10, 0), pady=(0, 10))
        history_scrollbar.grid(row=1, column=1, sticky="ns", pady=(0, 10))
        
        # Action buttons for history
        history_buttons_frame = ttk.Frame(history_frame)
        history_buttons_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        refresh_button = ttk.Button(
            history_buttons_frame,
            text="🔄 Refresh",
            command=self.load_share_history,
            bootstyle=SECONDARY
        )
        refresh_button.pack(side="left", padx=5)
        
        revoke_button = ttk.Button(
            history_buttons_frame,
            text="🚫 Revoke Access",
            command=self.revoke_share_access,
            bootstyle=DANGER
        )
        revoke_button.pack(side="left", padx=5)
    
    def create_cloud_backup_tab(self):
        """Create the cloud backup tab"""
        backup_frame = ttk.Frame(self.notebook)
        self.notebook.add(backup_frame, text="💾 Cloud Backup")
        
        # Configure grid
        backup_frame.grid_columnconfigure(0, weight=1)
        
        # Backup settings
        settings_frame = ttk.LabelFrame(backup_frame, text="Automatic Backup Settings", padding=10)
        settings_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        
        # Enable backup checkbox
        self.backup_enabled_var = tk.BooleanVar(value=False)
        backup_check = ttk.Checkbutton(
            settings_frame,
            text="Enable automatic cloud backup",
            variable=self.backup_enabled_var,
            command=self.toggle_backup_settings
        )
        backup_check.pack(anchor="w", pady=(0, 10))
        
        # Backup frequency
        freq_frame = ttk.Frame(settings_frame)
        freq_frame.pack(fill="x", pady=5)
        
        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")
        
        self.backup_frequency_var = tk.StringVar(value="daily")
        freq_combo = ttk.Combobox(
            freq_frame,
            textvariable=self.backup_frequency_var,
            values=["daily", "weekly", "monthly"],
            state="readonly",
            width=15
        )
        freq_combo.pack(side="left", padx=(10, 0))
        
        # Last backup info
        self.last_backup_label = ttk.Label(
            settings_frame,
            text="Last backup: Never",
            foreground="gray"
        )
        self.last_backup_label.pack(anchor="w", pady=(10, 0))
        
        # Manual backup button
        manual_backup_button = ttk.Button(
            backup_frame,
            text="🔄 Backup Now",
            command=self.manual_backup,
            bootstyle=WARNING,
            width=30
        )
        manual_backup_button.grid(row=1, column=0, pady=20)
        
        # Store reference
        self.manual_backup_button = manual_backup_button
    
    def create_status_bar(self, parent):
        """Create the status bar"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=2, column=0, sticky="ew", pady=(0, 5))
        status_frame.grid_columnconfigure(0, weight=1)
        
        status_label = ttk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            foreground="gray"
        )
        status_label.grid(row=0, column=0, sticky="w")
    
    def create_action_buttons(self, parent):
        """Create the main action buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=3, column=0, sticky="ew")
        
        # Close button
        close_button = ttk.Button(
            button_frame,
            text="Close",
            command=self.close_callback,
            bootstyle=SECONDARY,
            width=15
        )
        close_button.pack(side="right", padx=(5, 0))
        
        # Help button
        help_button = ttk.Button(
            button_frame,
            text="Help",
            command=self.show_help,
            bootstyle=INFO,
            width=15
        )
        help_button.pack(side="right")
    
    # Cloud storage methods
    def connect_to_cloud(self):
        """Connect to selected cloud storage provider using admin settings"""
        provider = self.selected_cloud_var.get()
        self.status_var.set(f"Connecting to {provider.title()}...")

        # Load admin cloud settings
        try:
            import json
            if not os.path.exists('cloud_settings.json'):
                messagebox.showerror(
                    "Configuration Missing",
                    "Cloud storage not configured.\n\nPlease ask your administrator to configure cloud settings in the Admin panel."
                )
                return

            with open('cloud_settings.json', 'r') as f:
                settings = json.load(f)

            provider_settings = settings.get(provider, {})
            if not provider_settings.get('enabled', False):
                messagebox.showerror(
                    "Provider Disabled",
                    f"{provider.title()} is not enabled.\n\nPlease ask your administrator to enable it in the Admin panel."
                )
                return

            # Connect using admin-configured credentials
            if provider == "dropbox":
                self.connect_to_dropbox_admin(provider_settings)
            elif provider == "gdrive":
                self.connect_to_google_drive_admin(provider_settings)
            elif provider == "onedrive":
                self.connect_to_onedrive_admin(provider_settings)
            elif provider == "s3":
                self.connect_to_s3_admin(provider_settings)

        except Exception as e:
            messagebox.showerror("Configuration Error", f"Failed to load cloud settings: {str(e)}")

    def connect_to_dropbox_admin(self, settings):
        """Connect to Dropbox using admin settings"""
        try:
            credentials = {
                'app_key': settings.get('app_key', ''),
                'app_secret': settings.get('app_secret', ''),
                'access_token': settings.get('access_token', '')
            }

            if not credentials['access_token']:
                messagebox.showerror("Configuration Error", "Dropbox access token not configured by administrator")
                return

            if self.cloud_manager.connect_provider('dropbox', credentials):
                self.connection_status_label.configure(text="✅ Connected to Dropbox", foreground="green")
                self.upload_button.configure(state="normal")
                self.status_var.set("Successfully connected to Dropbox")
                messagebox.showinfo("Success", "Connected to Dropbox successfully!")
            else:
                self.status_var.set("Failed to connect to Dropbox")
                messagebox.showerror("Error", "Failed to connect to Dropbox. Please check admin configuration.")

        except Exception as e:
            messagebox.showerror("Connection Error", f"Dropbox connection failed: {str(e)}")

    def connect_to_google_drive_admin(self, settings):
        """Connect to Google Drive using admin settings"""
        try:
            credentials = {
                'client_id': settings.get('client_id', ''),
                'client_secret': settings.get('client_secret', '')
            }

            if not credentials['client_id']:
                messagebox.showerror("Configuration Error", "Google Drive client ID not configured by administrator")
                return

            if self.cloud_manager.connect_provider('gdrive', credentials):
                self.connection_status_label.configure(text="✅ Connected to Google Drive", foreground="green")
                self.upload_button.configure(state="normal")
                self.status_var.set("Successfully connected to Google Drive")
                messagebox.showinfo("Success", "Connected to Google Drive successfully!")
            else:
                self.status_var.set("Failed to connect to Google Drive")
                messagebox.showerror("Error", "Failed to connect to Google Drive. Please check admin configuration.")

        except Exception as e:
            messagebox.showerror("Connection Error", f"Google Drive connection failed: {str(e)}")

    def connect_to_onedrive_admin(self, settings):
        """Connect to OneDrive using admin settings"""
        try:
            credentials = {
                'app_id': settings.get('app_id', ''),
                'tenant_id': settings.get('tenant_id', '')
            }

            if not credentials['app_id']:
                messagebox.showerror("Configuration Error", "OneDrive app ID not configured by administrator")
                return

            # OneDrive connection would be implemented here
            messagebox.showinfo("OneDrive", "OneDrive integration will be available in the next update")

        except Exception as e:
            messagebox.showerror("Connection Error", f"OneDrive connection failed: {str(e)}")

    def connect_to_s3_admin(self, settings):
        """Connect to AWS S3 using admin settings"""
        try:
            credentials = {
                'access_key': settings.get('access_key', ''),
                'secret_key': settings.get('secret_key', ''),
                'bucket': settings.get('bucket', ''),
                'region': settings.get('region', 'us-east-1')
            }

            if not all([credentials['access_key'], credentials['secret_key'], credentials['bucket']]):
                messagebox.showerror("Configuration Error", "AWS S3 credentials not fully configured by administrator")
                return

            # S3 connection would be implemented here
            messagebox.showinfo("AWS S3", "AWS S3 integration will be available in the next update")

        except Exception as e:
            messagebox.showerror("Connection Error", f"AWS S3 connection failed: {str(e)}")

    def on_provider_changed(self):
        """Handle provider selection change"""
        provider = self.selected_cloud_var.get()
        self.status_var.set(f"Selected {provider.title()} as cloud provider")

        # Reset connection status
        self.connection_status_label.configure(text="❌ Not connected", foreground="red")
        self.upload_button.configure(state="disabled")

        # Check if provider is configured
        try:
            import json
            if os.path.exists('cloud_settings.json'):
                with open('cloud_settings.json', 'r') as f:
                    settings = json.load(f)

                provider_settings = settings.get(provider, {})
                if provider_settings.get('enabled', False):
                    self.status_var.set(f"{provider.title()} is configured and ready to connect")
                else:
                    self.status_var.set(f"{provider.title()} is not configured by administrator")
            else:
                self.status_var.set("Cloud storage not configured by administrator")
        except:
            pass

    def update_cloud_status(self):
        """Update cloud connection status display"""
        status = self.cloud_manager.get_connection_status()

        for provider_name, provider_status in status.items():
            if provider_status['connected'] and provider_status['active']:
                provider_display = "Dropbox" if provider_name == "dropbox" else "Google Drive"
                self.connection_status_label.configure(
                    text=f"✅ Connected to {provider_display}",
                    foreground="green"
                )
                self.upload_button.configure(state="normal")
                self.selected_cloud_var.set(provider_name)
                break
        else:
            self.connection_status_label.configure(text="❌ Not connected", foreground="red")
            self.upload_button.configure(state="disabled")
    
    def upload_to_cloud(self):
        """Upload company data to cloud storage with progress tracking"""
        try:
            # Disable upload button during process
            self.upload_button.configure(state="disabled")

            # Show progress bar
            self.upload_progress.pack(pady=(0, 5))
            self.upload_progress_label.pack()

            # Step 1: Export preparation
            self.update_progress(10, "Preparing export...")

            from utils.company_export_import import CompanyExportImport
            import tempfile

            # Create temporary file
            with tempfile.NamedTemporaryFile(suffix='.cbx', delete=False) as temp_file:
                temp_export_path = temp_file.name

            # Step 2: Export company data
            self.update_progress(30, "Exporting company data...")

            exporter = CompanyExportImport(self.db_path)
            export_result = exporter.export_company(temp_export_path)

            if not export_result['success']:
                self.hide_progress()
                self.upload_button.configure(state="normal")
                messagebox.showerror("Export Error", f"Failed to export company data: {export_result['message']}")
                return

            # Step 3: Upload to cloud
            self.update_progress(60, "Uploading to cloud storage...")

            expires_in_days = int(self.share_expiry_var.get())

            # Create progress callback for upload
            def upload_progress_callback(bytes_uploaded, total_bytes):
                if total_bytes > 0:
                    progress = 60 + (30 * bytes_uploaded / total_bytes)  # 60-90% range
                    self.update_progress(progress, f"Uploading... {bytes_uploaded}/{total_bytes} bytes")

            upload_result = self.cloud_manager.upload_company_export(
                temp_export_path,
                self.company_name,
                expires_in_days,
                progress_callback=upload_progress_callback
            )

            # Step 4: Finalize
            self.update_progress(95, "Finalizing upload...")

            # Clean up temporary file
            try:
                os.unlink(temp_export_path)
            except:
                pass

            if upload_result['success']:
                self.update_progress(100, "Upload completed successfully!")

                # Show success dialog with share link
                share_info = (
                    f"🎉 Company data uploaded successfully!\n\n"
                    f"📁 File: {os.path.basename(upload_result.get('remote_path', 'N/A'))}\n"
                    f"📊 Records: {export_result['metadata']['total_records']}\n"
                    f"📋 Tables: {export_result['metadata']['total_tables']}\n"
                    f"💾 Size: {upload_result.get('file_size', 0):,} bytes\n"
                    f"🔗 Share Link: {upload_result.get('share_link', 'N/A')}\n"
                    f"⏰ Expires: {expires_in_days} days\n\n"
                    f"📤 Share this link with your collaborators!"
                )

                # Create a custom dialog with copy button
                self.show_upload_success_dialog(share_info, upload_result.get('share_link', ''))

                # Refresh share history
                self.load_share_history()

            else:
                self.hide_progress()
                messagebox.showerror("Upload Error", f"Failed to upload: {upload_result.get('error', 'Unknown error')}")

        except Exception as e:
            self.hide_progress()
            messagebox.showerror("Upload Error", f"An error occurred during upload: {str(e)}")
        finally:
            # Re-enable upload button
            self.upload_button.configure(state="normal")
            # Hide progress after a delay
            self.after(2000, self.hide_progress)

    def update_progress(self, value, text):
        """Update progress bar and label"""
        self.upload_progress['value'] = value
        self.upload_progress_label.configure(text=text)
        self.status_var.set(text)
        self.update_idletasks()

    def hide_progress(self):
        """Hide progress bar and label"""
        self.upload_progress.pack_forget()
        self.upload_progress_label.pack_forget()

    def show_upload_success_dialog(self, message, share_link):
        """Show enhanced success dialog with copy functionality"""
        dialog = tk.Toplevel(self)
        dialog.title("Upload Successful")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"500x400+{x}+{y}")

        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Success icon and title
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(
            title_frame,
            text="🎉 Upload Successful!",
            font=("Segoe UI", 16, "bold"),
            foreground="green"
        )
        title_label.pack()

        # Message text
        message_text = tk.Text(
            main_frame,
            height=12,
            wrap="word",
            font=("Segoe UI", 10),
            relief="flat",
            bg=dialog.cget('bg')
        )
        message_text.pack(fill="both", expand=True, pady=(0, 20))
        message_text.insert("1.0", message)
        message_text.configure(state="disabled")

        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        # Copy link button
        if share_link:
            copy_button = ttk.Button(
                button_frame,
                text="📋 Copy Share Link",
                command=lambda: self.copy_to_clipboard(share_link, dialog),
                bootstyle=PRIMARY
            )
            copy_button.pack(side="left", padx=(0, 10))

        # Close button
        close_button = ttk.Button(
            button_frame,
            text="Close",
            command=dialog.destroy,
            bootstyle=SECONDARY
        )
        close_button.pack(side="right")

    def copy_to_clipboard(self, text, dialog):
        """Copy text to clipboard"""
        dialog.clipboard_clear()
        dialog.clipboard_append(text)
        messagebox.showinfo("Copied", "Share link copied to clipboard!", parent=dialog)
    
    def export_company_direct(self):
        """Export company data directly to file"""
        from utils.company_export_import import CompanyExportImport
        
        try:
            # Use existing export functionality
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{self.company_name}_{timestamp}.cbx"
            
            export_path = filedialog.asksaveasfilename(
                title="Export Company Data",
                defaultextension=".cbx",
                filetypes=[
                    ("Cashbook Export Files", "*.cbx"),
                    ("ZIP Files", "*.zip"),
                    ("All Files", "*.*")
                ],
                initialfile=default_filename
            )
            
            if export_path:
                exporter = CompanyExportImport(self.db_path)
                result = exporter.export_company(export_path)
                
                if result['success']:
                    self.status_var.set(f"Export successful: {os.path.basename(export_path)}")
                    messagebox.showinfo(
                        "Export Successful",
                        f"Company data exported successfully!\n\n"
                        f"File: {export_path}\n"
                        f"Records exported: {result['metadata']['total_records']}"
                    )
                else:
                    self.status_var.set("Export failed")
                    messagebox.showerror("Export Failed", f"Failed to export: {result['message']}")
        
        except Exception as e:
            self.status_var.set("Export error")
            messagebox.showerror("Export Error", f"An error occurred: {str(e)}")
    
    def load_share_history(self):
        """Load share history data"""
        # TODO: Implement share history loading
        # For now, add some sample data
        sample_data = [
            ("2025-06-26", "Cloud Upload", "john@example.com", "Active", "2025-07-26"),
            ("2025-06-25", "Direct Export", "Local File", "Completed", "N/A"),
            ("2025-06-24", "Cloud Backup", "Auto Backup", "Completed", "N/A"),
        ]
        
        # Clear existing items
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        # Add sample data
        for data in sample_data:
            self.history_tree.insert("", "end", values=data)
    
    def revoke_share_access(self):
        """Revoke access to a shared file"""
        selection = self.history_tree.selection()
        if selection:
            messagebox.showinfo("Revoke Access", "Access revocation will be implemented in the next phase.")
        else:
            messagebox.showwarning("No Selection", "Please select a share to revoke.")
    
    def toggle_backup_settings(self):
        """Toggle backup settings based on checkbox"""
        # TODO: Implement backup settings toggle
        pass
    
    def manual_backup(self):
        """Perform manual backup"""
        self.status_var.set("Performing backup...")
        # TODO: Implement manual backup
        messagebox.showinfo("Manual Backup", "Manual backup functionality will be implemented in the next phase.")
    
    def show_help(self):
        """Show help information"""
        help_text = """
SHARE FRAME HELP

This frame provides multiple ways to share your company data:

1. CLOUD UPLOAD
   - Upload your company data to cloud storage
   - Generate shareable links with expiration dates
   - Password protect shared files

2. DIRECT EXPORT
   - Export company data to a local file
   - Share manually via email, USB, etc.

3. SHARE HISTORY
   - View all previous shares and uploads
   - Manage access and revoke permissions

4. CLOUD BACKUP
   - Set up automatic backups to cloud storage
   - Perform manual backups when needed

For support, contact your system administrator.
        """
        
        messagebox.showinfo("Help - Share Frame", help_text.strip())
