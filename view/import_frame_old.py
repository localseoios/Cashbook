import csv
import datetime
import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.bank_format_template import BankFormatTemplate
from model.transaction import TransactionManager
from utils.bank_statement_importer import BankStatementImporter
from utils.duplicate_detector import DuplicateDetector
from utils.responsive_utils import ResponsiveFrame, responsive_pack


class ImportFrame(ResponsiveFrame):
    """Frame for importing transactions from CSV files with responsive design"""

    def __init__(self, parent, company_name, db_path, close_callback, refresh_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.refresh_callback = refresh_callback  # Callback to refresh transactions in company frame
        self.title = f"Import Transactions - {company_name}"

        # Create transaction manager
        self.transaction_manager = TransactionManager(self.db_path)

        # Create bank import components
        self.bank_template_manager = BankFormatTemplate(self.db_path)
        self.bank_importer = BankStatementImporter(self.db_path)
        self.duplicate_detector = DuplicateDetector(self.db_path)

        # Import data
        self.file_path = None
        self.csv_data = []
        self.headers = []
        self.preview_data = []
        self.mapping = {}
        self.mapping_profiles = {}
        self.bank_templates = {}
        self.selected_template_id = None
        self.detected_format = None
        self.detected_delimiter = None
        self.detected_template = None

        # Create widgets
        self.create_widgets()

        # Initialize bank templates
        self.load_bank_templates()

    def create_widgets(self):
        # Configure main grid for full screen support
        self.grid_rowconfigure(0, weight=0)  # Header
        self.grid_rowconfigure(1, weight=1)  # Content
        self.grid_rowconfigure(2, weight=0)  # Actions
        self.grid_columnconfigure(0, weight=1)
        
        # Header section
        header_frame = ttk.Frame(self, padding=(20, 15, 20, 10))
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Title and company info
        title_label = ttk.Label(header_frame, text="📥 Import Transactions", 
                               font=("Segoe UI", 16, "bold"))
        title_label.grid(row=0, column=0, sticky="w")
        
        company_label = ttk.Label(header_frame, text=f"Company: {self.company_name}", 
                                 font=("Segoe UI", 10), bootstyle="secondary")
        company_label.grid(row=1, column=0, sticky="w", pady=(5, 0))
        
        # Close button
        close_button = ttk.Button(header_frame, text="✕ Close", 
                                 command=self.close_callback, bootstyle="danger-outline")
        close_button.grid(row=0, column=2, sticky="e")
        
        # Content section with notebook for better organization
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 10))
        
        # Create tabs
        self.create_file_selection_tab()
        self.create_preview_tab()
        self.create_mapping_tab()
        
        # Action buttons section
        action_frame = ttk.Frame(self, padding=(20, 10, 20, 15))
        action_frame.grid(row=2, column=0, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1)
        
        # Progress and status
        self.status_frame = ttk.Frame(action_frame)
        self.status_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        self.status_label = ttk.Label(self.status_frame, text="Ready to import")
        self.status_label.pack(side="left")
        
        self.progress_bar = ttk.Progressbar(self.status_frame, mode='determinate')
        self.progress_bar.pack(side="right", fill="x", expand=True, padx=(20, 0))
        
        # Main action buttons
        button_frame = ttk.Frame(action_frame)
        button_frame.grid(row=1, column=0, sticky="ew")
        
        # Back button
        self.back_button = ttk.Button(button_frame, text="← Back", 
                                     command=self.previous_step, state="disabled")
        self.back_button.pack(side="left")
        
        # Next/Import button
        self.next_button = ttk.Button(button_frame, text="Next →", 
                                     command=self.next_step, bootstyle="primary")
        self.next_button.pack(side="right")
        
        # Cancel button
        cancel_button = ttk.Button(button_frame, text="Cancel", 
                                  command=self.close_callback, bootstyle="secondary")
        cancel_button.pack(side="right", padx=(0, 10))
        
        # Current step tracking
        self.current_step = 0
        self.total_steps = 3

        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text="📥 Import Transactions")
        title_label.pack(side="left")

        close_button = ttk.Button(header_frame, text="✕ Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")

        # Instructions
        instructions_frame = ttk.Frame(main_frame)
        instructions_frame.pack(fill="x", pady=(0, 20))

        instructions_text = "Simply select your bank statement file (CSV or QIF) and we'll automatically detect the format and import your transactions."
        instructions_label = ttk.Label(instructions_frame, text=instructions_text)
        instructions_label.pack(anchor="w")

        # File selection frame - simplified
        file_frame = ttk.LabelFrame(main_frame, text="📁 Select Your Bank Statement", padding=15)
        file_frame.pack(fill="x", pady=(0, 20))

        # Drag and drop area
        self.drop_frame = ttk.Frame(file_frame, style="Card.TFrame")
        self.drop_frame.pack(fill="x", pady=(0, 15))

        # Create a styled drop area
        self.drop_area = ttk.Frame(self.drop_frame, relief="solid", borderwidth=2)
        self.drop_area.pack(fill="x", padx=10, pady=10)

        self.drop_label = ttk.Label(self.drop_area, text="📂 Drag & Drop your file here\nor click Browse to select",
                                   anchor="center")
        self.drop_label.pack(pady=30)

        # Enable drag and drop
        self.setup_drag_drop()

        # File path entry - responsive layout
        file_path_frame = ttk.Frame(file_frame)
        file_path_frame.pack(fill="x", pady=(0, 10))
        
        # Configure grid for responsive layout
        file_path_frame.grid_columnconfigure(0, weight=1)
        file_path_frame.grid_columnconfigure(1, weight=0)
        
        self.file_path_var = tk.StringVar()
        file_path_entry = ttk.Entry(file_path_frame, textvariable=self.file_path_var,
                                   state="readonly")
        file_path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        browse_button = ttk.Button(file_path_frame, text="📁 Browse Files",
                                  command=self.browse_file, bootstyle=PRIMARY)
        browse_button.grid(row=0, column=1, sticky="e")

        # Auto-detected info frame (initially hidden)
        self.auto_info_frame = ttk.Frame(file_frame)

        self.auto_info_label = ttk.Label(self.auto_info_frame, text="")
        self.auto_info_label.pack(anchor="w")

        # Advanced options (initially hidden)
        self.advanced_frame = ttk.LabelFrame(main_frame, text="⚙️ Advanced Options", padding=10)

        # Bank template selection - responsive layout
        template_frame = ttk.Frame(self.advanced_frame)
        template_frame.pack(fill="x", pady=5)
        
        template_frame.grid_columnconfigure(1, weight=1)
        
        ttk.Label(template_frame, text="Bank Template:").grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.template_var = tk.StringVar()
        self.template_combo = ttk.Combobox(template_frame, textvariable=self.template_var,
                                          state="readonly")
        self.template_combo.grid(row=0, column=1, sticky="ew")
        self.template_combo.bind('<<ComboboxSelected>>', self.on_template_selected)

        # File format options (moved to advanced)
        format_frame = ttk.Frame(self.advanced_frame)
        format_frame.pack(fill="x", pady=5)

        ttk.Label(format_frame, text="File Format:").pack(side="left", padx=5)
        self.format_var = tk.StringVar(value="Auto-detect")
        format_combo = ttk.Combobox(format_frame, textvariable=self.format_var,
                                   values=["Auto-detect", "CSV", "QIF"], width=15, state="readonly")
        format_combo.pack(side="left", padx=5)

        # Delimiter options - responsive layout
        ttk.Label(format_frame, text="Delimiter:").pack(side="left", padx=5)
        self.delimiter_var = tk.StringVar(value="Auto-detect")
        delimiter_combo = ttk.Combobox(format_frame, textvariable=self.delimiter_var,
                                      values=["Auto-detect", ",", ";", "Tab", "|"])
        delimiter_combo.pack(side="left", padx=5, fill="x", expand=True)

        # Has header row (moved to advanced)
        self.header_var = tk.BooleanVar(value=True)
        header_check = ttk.Checkbutton(format_frame, text="First row contains headers", variable=self.header_var)
        header_check.pack(side="left", padx=15)

        # Advanced toggle button
        self.advanced_visible = False
        self.toggle_advanced_btn = ttk.Button(main_frame, text="⚙️ Show Advanced Options",
                                             command=self.toggle_advanced_options, bootstyle=SECONDARY)
        self.toggle_advanced_btn.pack(pady=(0, 10))

        # Transaction Preview frame - shows how data will look in the system
        self.preview_frame = ttk.LabelFrame(main_frame, text="📊 Transaction Preview", padding=15)
        self.preview_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Set minimum height to prevent buttons from being hidden
        self.preview_frame.configure(height=300)

        # Preview info
        preview_info_frame = ttk.Frame(self.preview_frame)
        preview_info_frame.pack(fill="x", pady=(0, 10))

        preview_info_label = ttk.Label(preview_info_frame,
                                      text="Preview shows how your transactions will appear in the system:")
        preview_info_label.pack(anchor="w")

        # Transaction preview treeview - responsive design
        preview_tree_frame = ttk.Frame(self.preview_frame)
        preview_tree_frame.pack(fill="both", expand=True)

        # Create columns matching the main transaction table
        self.preview_columns = ["selected", "id", "date", "type", "category", "description", "income", "expense", "balance"]
        # Remove fixed height for responsive design
        self.preview_tree = ttk.Treeview(preview_tree_frame, columns=self.preview_columns, show="headings")

        # Define headings with icons (matching main transaction table)
        self.preview_tree.heading("selected", text="☑", anchor="center")
        self.preview_tree.heading("id", text="🆔 ID", anchor="center")
        self.preview_tree.heading("date", text="📅 Date", anchor="center")
        self.preview_tree.heading("type", text="🔄 Type", anchor="center")
        self.preview_tree.heading("category", text="📂 Category", anchor="w")
        self.preview_tree.heading("description", text="📝 Notes", anchor="w")
        self.preview_tree.heading("income", text="💰 Income", anchor="e")
        self.preview_tree.heading("expense", text="💸 Expense", anchor="e")
        self.preview_tree.heading("balance", text="💳 Balance", anchor="e")

        # Define columns with responsive widths
        self.preview_tree.column("selected", width=50, minwidth=40, stretch=False)
        self.preview_tree.column("id", width=60, minwidth=50, stretch=False)
        self.preview_tree.column("date", width=100, minwidth=80, stretch=False)
        self.preview_tree.column("type", width=80, minwidth=60, stretch=False)
        self.preview_tree.column("category", width=120, minwidth=80, stretch=True)
        self.preview_tree.column("description", width=200, minwidth=100, stretch=True)
        self.preview_tree.column("income", width=100, minwidth=70, stretch=False)
        self.preview_tree.column("expense", width=100, minwidth=70, stretch=False)
        self.preview_tree.column("balance", width=100, minwidth=70, stretch=False)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(preview_tree_frame, orient="vertical", command=self.preview_tree.yview)
        scrollbar_x = ttk.Scrollbar(preview_tree_frame, orient="horizontal", command=self.preview_tree.xview)
        self.preview_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Grid layout for better control
        self.preview_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        
        # Configure grid weights
        preview_tree_frame.grid_rowconfigure(0, weight=1)
        preview_tree_frame.grid_columnconfigure(0, weight=1)

        # Field mapping frame (moved to advanced)
        self.mapping_frame = ttk.LabelFrame(self.advanced_frame, text="Field Mapping", padding=10)

        # Mapping profile
        profile_frame = ttk.Frame(self.mapping_frame)
        profile_frame.pack(fill="x", pady=5)

        ttk.Label(profile_frame, text="Mapping Profile:").pack(side="left", padx=5)
        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(profile_frame, textvariable=self.profile_var, width=20)
        self.profile_combo.pack(side="left", padx=5)
        self.profile_combo.bind("<<ComboboxSelected>>", self.load_mapping_profile)

        save_profile_button = ttk.Button(profile_frame, text="Save Profile", command=self.save_mapping_profile)
        save_profile_button.pack(side="left", padx=5)

        delete_profile_button = ttk.Button(profile_frame, text="Delete Profile", command=self.delete_mapping_profile)
        delete_profile_button.pack(side="left", padx=5)

        # Mapping fields
        self.mapping_fields_frame = ttk.Frame(self.mapping_frame)
        self.mapping_fields_frame.pack(fill="x", pady=5)

        # Duplicate handling - responsive layout
        duplicate_frame = ttk.Frame(self.advanced_frame)
        duplicate_frame.pack(fill="x", pady=5)
        
        duplicate_frame.grid_columnconfigure(1, weight=1)
        
        ttk.Label(duplicate_frame, text="Duplicate Handling:").grid(row=0, column=0, sticky="w", padx=5)
        self.duplicate_var = tk.StringVar(value="Skip duplicates")
        duplicate_combo = ttk.Combobox(duplicate_frame, textvariable=self.duplicate_var,
                                       values=["Skip duplicates", "Replace duplicates", "Import all"],
                                       state="readonly")
        duplicate_combo.grid(row=0, column=1, sticky="ew", padx=5)

        # Simple import options frame
        options_frame = ttk.LabelFrame(main_frame, text="💳 Import Settings", padding=15)
        options_frame.pack(fill="x", pady=(0, 20))

        # Account selection - responsive layout
        account_frame = ttk.Frame(options_frame)
        account_frame.pack(fill="x", pady=(0, 10))

        account_label = ttk.Label(account_frame, text="Select Account:")
        account_label.pack(anchor="w", pady=(0, 5))

        # Get accounts
        accounts = self.transaction_manager.get_accounts()
        account_names = [account["name"] for account in accounts]
        self.account_map = {account["name"]: account["id"] for account in accounts}

        self.account_var = tk.StringVar()
        # Remove fixed width for responsive design
        account_combo = ttk.Combobox(account_frame, textvariable=self.account_var,
                                    values=account_names, state="readonly")
        account_combo.pack(anchor="w", fill="x")

        # Auto-categorization info
        auto_cat_frame = ttk.Frame(options_frame)
        auto_cat_frame.pack(fill="x", pady=(10, 0))

        auto_cat_label = ttk.Label(auto_cat_frame, text="✨ Smart categorization will automatically assign categories based on transaction descriptions")
        auto_cat_label.pack(anchor="w")

        # Import button section with responsive layout
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(0, 15))
        
        # Configure grid for responsive layout
        button_frame.grid_columnconfigure(0, weight=1)  # Left side expands
        button_frame.grid_columnconfigure(1, weight=0)  # Right side fixed
        
        # Left side - advanced options
        left_buttons = ttk.Frame(button_frame)
        left_buttons.grid(row=0, column=0, sticky="w", padx=(0, 10))
        
        # Manage Rules button (moved to advanced area)
        self.rules_button = ttk.Button(left_buttons, text="📋 Manage Rules",
                                      command=self.open_rules_manager, bootstyle=SECONDARY)
        
        # Right side - main action
        right_buttons = ttk.Frame(button_frame)
        right_buttons.grid(row=0, column=1, sticky="e")
        
        self.import_button = ttk.Button(right_buttons, text="📥 Import Transactions",
                                        command=self.smart_import_transactions,
                                        bootstyle=SUCCESS, state="disabled")
        self.import_button.pack(padx=5)

        # Status bar with better styling
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill="x", pady=(10, 0))

        self.status_var = tk.StringVar(value="📁 Select a bank statement file to get started")
        status_bar = ttk.Label(status_frame, textvariable=self.status_var)
        status_bar.pack(anchor="w")

        # Initialize UI state
        self.initialize_ui_state()

    def initialize_ui_state(self):
        """Initialize the UI state and hide advanced options"""
        # Hide advanced options initially
        self.advanced_frame.pack_forget()
        self.mapping_frame.pack_forget()
        self.rules_button.pack_forget()

        # Hide auto-info initially
        self.auto_info_frame.pack_forget()

        # Set default account if only one exists
        if len(self.account_map) == 1:
            self.account_var.set(list(self.account_map.keys())[0])

    def setup_drag_drop(self):
        """Setup clickable drop area and visual improvements"""
        # Make the drop area clickable as primary method
        self.drop_area.bind("<Button-1>", lambda e: self.browse_file())
        self.drop_label.bind("<Button-1>", lambda e: self.browse_file())

        # Add hover effects for better UX
        self.drop_area.bind("<Enter>", self.on_hover_enter)
        self.drop_area.bind("<Leave>", self.on_hover_leave)
        self.drop_label.bind("<Enter>", self.on_hover_enter)
        self.drop_label.bind("<Leave>", self.on_hover_leave)

        # Change cursor to hand when hovering
        self.drop_area.configure(cursor="hand2")
        self.drop_label.configure(cursor="hand2")

    def on_hover_enter(self, event):
        """Visual feedback when hovering over drop area"""
        self.drop_area.configure(relief="raised", borderwidth=3)
        self.drop_label.configure(foreground="blue")

    def on_hover_leave(self, event):
        """Reset visual feedback when hover leaves drop area"""
        self.drop_area.configure(relief="solid", borderwidth=2)
        self.drop_label.configure(foreground="black")

    def toggle_advanced_options(self):
        """Toggle visibility of advanced options"""
        if self.advanced_visible:
            # Hide advanced options
            self.advanced_frame.pack_forget()
            self.rules_button.pack_forget()
            self.toggle_advanced_btn.configure(text="⚙️ Show Advanced Options")
            self.advanced_visible = False
        else:
            # Show advanced options
            self.advanced_frame.pack(fill="x", pady=(0, 20), before=self.preview_frame)
            self.rules_button.pack(side="left", padx=5)
            self.toggle_advanced_btn.configure(text="⚙️ Hide Advanced Options")
            self.advanced_visible = True

    def auto_detect_file_format(self, file_path):
        """Automatically detect file format, delimiter, and template"""
        try:
            # Detect file type
            if file_path.lower().endswith('.qif'):
                self.detected_format = "QIF"
                self.detected_delimiter = None
                return True
            elif file_path.lower().endswith('.csv'):
                self.detected_format = "CSV"
                # Detect delimiter
                self.detected_delimiter = self.detect_csv_delimiter(file_path)
                return True
            else:
                return False
        except Exception as e:
            print(f"Error detecting file format: {e}")
            return False

    def detect_csv_delimiter(self, file_path):
        """Detect the most likely delimiter for a CSV file"""
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as file:
                sample = file.read(1024)

            # Count occurrences of common delimiters
            delimiters = {',': sample.count(','), ';': sample.count(';'),
                         '\t': sample.count('\t'), '|': sample.count('|')}

            # Return the delimiter with the highest count
            return max(delimiters, key=delimiters.get) if max(delimiters.values()) > 0 else ','
        except:
            return ','

    def smart_import_transactions(self):
        """Smart import with automatic detection and minimal user input"""
        if not self.file_path or not os.path.exists(self.file_path):
            messagebox.showerror("Error", "Please select a valid file")
            return

        # Get selected account
        account_name = self.account_var.get()
        if not account_name:
            messagebox.showerror("Error", "Please select an account")
            return

        account_id = self.account_map.get(account_name)
        if not account_id:
            messagebox.showerror("Error", "Invalid account selected")
            return

        try:
            # Show progress
            self.status_var.set("🔄 Importing transactions...")
            self.import_button.configure(state="disabled")
            self.update()

            # Use the enhanced import method
            import_result = self.enhanced_import_transactions()

        except Exception as e:
            messagebox.showerror("Import Error", f"Failed to import transactions: {str(e)}")
            self.status_var.set("❌ Import failed")
        finally:
            self.import_button.configure(state="normal")

    def browse_file(self):
        """Open file dialog to select a file with smart detection"""
        file_types = [("Bank Statements", "*.csv;*.qif"), ("CSV Files", "*.csv"), ("QIF Files", "*.qif"), ("All Files", "*.*")]

        file_path = filedialog.askopenfilename(
            title="Select Bank Statement File",
            filetypes=file_types
        )

        if file_path:
            self.file_path_var.set(file_path)
            self.file_path = file_path

            # Auto-detect file format
            if self.auto_detect_file_format(file_path):
                self.process_selected_file()
            else:
                messagebox.showerror("Unsupported File",
                                   "Please select a CSV or QIF file.\n\nSupported formats:\n• CSV (Comma-separated values)\n• QIF (Quicken Interchange Format)")

    def process_selected_file(self):
        """Process the selected file with automatic detection"""
        try:
            # Update UI with detection results
            if self.detected_format == "QIF":
                self.format_var.set("QIF")
                info_text = f"✅ QIF file detected: {os.path.basename(self.file_path)}"
            else:
                self.format_var.set("CSV")
                delimiter_name = {"," : "comma", ";" : "semicolon", "\t" : "tab", "|" : "pipe"}.get(self.detected_delimiter, "comma")
                info_text = f"✅ CSV file detected with {delimiter_name} delimiter: {os.path.basename(self.file_path)}"
                self.delimiter_var.set(self.detected_delimiter)

            # Show auto-detection info
            self.auto_info_label.configure(text=info_text)
            self.auto_info_frame.pack(fill="x", pady=(10, 0))

            # Auto-load the file
            self.auto_load_file()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to process file: {str(e)}")
            self.status_var.set("❌ Error processing file")

    def auto_load_file(self):
        """Automatically load and preview the file"""
        try:
            if self.detected_format == "QIF":
                # For QIF files, show preview directly
                self.load_qif_preview()
            else:
                # For CSV files, load with detected settings
                self.load_csv_preview()

            # Enable import button
            self.import_button.configure(state="normal")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {str(e)}")
            self.status_var.set("❌ Error loading file")

    def load_csv_preview(self):
        """Load CSV file and show transaction preview"""
        try:
            # Get delimiter
            delimiter = self.detected_delimiter or self.delimiter_var.get()
            if delimiter == "\\t":
                delimiter = '\t'

            # Read CSV file
            with open(self.file_path, 'r', newline='', encoding='utf-8-sig') as file:
                reader = csv.reader(file, delimiter=delimiter)
                self.csv_data = list(reader)

            if not self.csv_data:
                messagebox.showerror("Error", "The file is empty")
                return

            # Get headers
            if self.header_var.get() and len(self.csv_data) > 0:
                self.headers = self.csv_data[0]
                data_rows = self.csv_data[1:]
            else:
                # Generate column names
                self.headers = [f"Column {i+1}" for i in range(len(self.csv_data[0]))]
                data_rows = self.csv_data

            # Try to auto-detect template or create mapping
            self.auto_detect_template()

            # Create transaction preview
            self.create_transaction_preview(data_rows[:10])  # Preview first 10 rows

            # Update status
            total_rows = len(data_rows)
            self.status_var.set(f"📊 Ready to import {total_rows} transactions")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV file: {str(e)}")
            self.status_var.set("❌ Error loading CSV file")

    def load_qif_preview(self):
        """Load QIF file and show transaction preview"""
        try:
            # Parse QIF file using the bank importer
            transactions = self.bank_importer.parse_qif_file(self.file_path)

            if not transactions:
                messagebox.showerror("Error", "No transactions found in QIF file")
                return

            # Create transaction preview
            self.create_transaction_preview_from_qif(transactions[:10])  # Preview first 10

            # Update status
            self.status_var.set(f"📊 Ready to import {len(transactions)} transactions from QIF file")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load QIF file: {str(e)}")
            self.status_var.set("❌ Error loading QIF file")

    def auto_detect_template(self):
        """Try to automatically detect the best bank template"""
        try:
            if not self.headers:
                return

            # Get all available templates
            templates = self.bank_template_manager.get_all_templates()

            best_match = None
            best_score = 0

            for template in templates:
                if template['file_type'] != 'CSV':
                    continue

                # Calculate match score based on column names
                score = self.calculate_template_match_score(template)
                if score > best_score:
                    best_score = score
                    best_match = template

            # If we found a good match (>60% confidence), use it
            if best_match and best_score > 0.6:
                self.selected_template_id = best_match['id']
                self.template_var.set(best_match['name'])
                self.detected_template = best_match['name']

                # Update auto-info
                current_text = self.auto_info_label.cget("text")
                self.auto_info_label.configure(text=f"{current_text}\n✨ Auto-detected template: {best_match['name']}")

        except Exception as e:
            print(f"Error in auto-detect template: {e}")

    def calculate_template_match_score(self, template):
        """Calculate how well a template matches the current file headers"""
        try:
            mapping = json.loads(template['field_mapping'])
            template_columns = set(mapping.values())
            file_columns = set([h.lower().strip() for h in self.headers])

            # Calculate similarity
            matches = len(template_columns.intersection(file_columns))
            total = len(template_columns)

            return matches / total if total > 0 else 0
        except:
            return 0

    def create_transaction_preview(self, data_rows):
        """Create transaction table preview from CSV data"""
        # Clear existing preview
        for item in self.preview_tree.get_children():
            self.preview_tree.delete(item)

        # Get current account for balance calculation
        account_name = self.account_var.get()
        current_balance = 0.0

        if account_name and account_name in self.account_map:
            # Get current account balance
            account_id = self.account_map[account_name]
            accounts = self.transaction_manager.get_accounts()
            for account in accounts:
                if account['id'] == account_id:
                    current_balance = account.get('current_balance', 0.0)
                    break

        # Process each row
        for i, row in enumerate(data_rows):
            if len(row) < len(self.headers):
                continue

            try:
                # Create transaction data based on template or basic mapping
                transaction_data = self.map_row_to_transaction(row, i + 1)

                if transaction_data:
                    # Calculate running balance
                    if transaction_data['type'] == 'income':
                        current_balance += transaction_data['amount']
                        income_amount = f"${transaction_data['amount']:.2f}"
                        expense_amount = ""
                    else:
                        current_balance -= transaction_data['amount']
                        income_amount = ""
                        expense_amount = f"${transaction_data['amount']:.2f}"

                    # Insert into preview tree
                    self.preview_tree.insert("", "end", values=(
                        "☑",  # selected
                        f"NEW-{i+1}",  # id (will be assigned on import)
                        transaction_data['date'],  # date
                        transaction_data['type'].capitalize(),  # type
                        transaction_data.get('category', 'Auto-categorize'),  # category
                        transaction_data['description'],  # description
                        income_amount,  # income
                        expense_amount,  # expense
                        f"${current_balance:.2f}"  # balance
                    ))

            except Exception as e:
                print(f"Error processing row {i}: {e}")
                continue

    def create_transaction_preview_from_qif(self, transactions):
        """Create transaction table preview from QIF transactions"""
        # Clear existing preview
        for item in self.preview_tree.get_children():
            self.preview_tree.delete(item)

        # Get current account for balance calculation
        account_name = self.account_var.get()
        current_balance = 0.0

        if account_name and account_name in self.account_map:
            # Get current account balance
            account_id = self.account_map[account_name]
            accounts = self.transaction_manager.get_accounts()
            for account in accounts:
                if account['id'] == account_id:
                    current_balance = account.get('current_balance', 0.0)
                    break

        # Process each transaction
        for i, transaction in enumerate(transactions):
            try:
                # Calculate running balance
                amount = abs(transaction.get('amount', 0))
                transaction_type = transaction.get('type', 'expense')

                if transaction_type == 'income':
                    current_balance += amount
                    income_amount = f"${amount:.2f}"
                    expense_amount = ""
                else:
                    current_balance -= amount
                    income_amount = ""
                    expense_amount = f"${amount:.2f}"

                # Insert into preview tree
                self.preview_tree.insert("", "end", values=(
                    "☑",  # selected
                    f"NEW-{i+1}",  # id (will be assigned on import)
                    transaction.get('date', ''),  # date
                    transaction_type.capitalize(),  # type
                    transaction.get('category', 'Auto-categorize'),  # category
                    transaction.get('description', ''),  # description
                    income_amount,  # income
                    expense_amount,  # expense
                    f"${current_balance:.2f}"  # balance
                ))

            except Exception as e:
                print(f"Error processing QIF transaction {i}: {e}")
                continue

    def map_row_to_transaction(self, row, row_num):
        """Map a CSV row to transaction data"""
        try:
            if self.selected_template_id:
                # Use template mapping
                template = self.bank_template_manager.get_template_by_id(self.selected_template_id)
                if template:
                    mapping = json.loads(template['field_mapping'])
                    return self.apply_template_mapping_to_row(row, mapping)

            # Basic auto-mapping for common patterns
            return self.auto_map_row_to_transaction(row)

        except Exception as e:
            print(f"Error mapping row {row_num}: {e}")
            return None

    def auto_map_row_to_transaction(self, row):
        """Automatically map row to transaction using common patterns"""
        transaction = {
            'date': '',
            'description': '',
            'amount': 0.0,
            'type': 'expense',
            'category': 'Uncategorized'
        }

        # Try to find date, amount, and description columns
        for i, (header, value) in enumerate(zip(self.headers, row)):
            header_lower = header.lower().strip()

            # Date detection
            if any(word in header_lower for word in ['date', 'transaction date', 'posting date']):
                transaction['date'] = value.strip()

            # Amount detection
            elif any(word in header_lower for word in ['amount', 'debit', 'credit', 'value']):
                try:
                    # Clean amount string
                    amount_str = value.replace('$', '').replace(',', '').strip()
                    if amount_str:
                        amount = abs(float(amount_str))
                        transaction['amount'] = amount
                        # Determine type based on sign or column name
                        if 'credit' in header_lower or (amount_str.startswith('+') or float(value.replace('$', '').replace(',', '')) > 0):
                            transaction['type'] = 'income'
                except:
                    pass

            # Description detection
            elif any(word in header_lower for word in ['description', 'memo', 'payee', 'reference', 'details']):
                transaction['description'] = value.strip()

        return transaction if transaction['date'] and transaction['amount'] > 0 else None

    def apply_template_mapping_to_row(self, row, mapping):
        """Apply template mapping to a row"""
        transaction = {
            'date': '',
            'description': '',
            'amount': 0.0,
            'type': 'expense',
            'category': 'Uncategorized'
        }

        try:
            for field, column_name in mapping.items():
                if column_name in self.headers:
                    col_index = self.headers.index(column_name)
                    if col_index < len(row):
                        value = row[col_index].strip()

                        if field == 'date':
                            transaction['date'] = value
                        elif field == 'amount':
                            amount_str = value.replace('$', '').replace(',', '').strip()
                            if amount_str:
                                transaction['amount'] = abs(float(amount_str))
                        elif field == 'description':
                            transaction['description'] = value
                        elif field == 'type':
                            transaction['type'] = 'income' if 'credit' in value.lower() else 'expense'
                        elif field == 'category':
                            transaction['category'] = value

            return transaction if transaction['date'] and transaction['amount'] > 0 else None

        except Exception as e:
            print(f"Error applying template mapping: {e}")
            return None

    def detect_file_format(self):
        """Detect file format and delimiter"""
        if not self.file_path or not os.path.exists(self.file_path):
            return

        # Read first few lines to detect format
        with open(self.file_path, 'r', newline='', encoding='utf-8-sig') as file:
            sample = file.read(1024)

            # Count delimiters
            comma_count = sample.count(',')
            semicolon_count = sample.count(';')
            tab_count = sample.count('\\t')
            pipe_count = sample.count('|')

            # Set delimiter based on count
            if semicolon_count > comma_count and semicolon_count > tab_count and semicolon_count > pipe_count:
                self.delimiter_var.set(";")
            elif tab_count > comma_count and tab_count > semicolon_count and tab_count > pipe_count:
                self.delimiter_var.set("\\t")
            elif pipe_count > comma_count and pipe_count > semicolon_count and pipe_count > tab_count:
                self.delimiter_var.set("|")
            else:
                self.delimiter_var.set(",")

    def load_file(self):
        """Load the selected file and display preview"""
        if not self.file_path or not os.path.exists(self.file_path):
            messagebox.showerror("Error", "Please select a valid file")
            return

        try:
            # Get delimiter
            delimiter = self.delimiter_var.get()
            if delimiter == "\\t":
                delimiter = '\t'

            # Read CSV file
            with open(self.file_path, 'r', newline='', encoding='utf-8-sig') as file:
                reader = csv.reader(file, delimiter=delimiter)
                self.csv_data = list(reader)

            if not self.csv_data:
                messagebox.showerror("Error", "The file is empty")
                return

            # Get headers
            if self.header_var.get() and len(self.csv_data) > 0:
                self.headers = self.csv_data[0]
                self.preview_data = self.csv_data[1:11]  # First 10 rows for preview
            else:
                # Generate column names
                self.headers = [f"Column {i+1}" for i in range(len(self.csv_data[0]))]
                self.preview_data = self.csv_data[:10]  # First 10 rows for preview

            # Update preview
            self.update_preview()

            # Create mapping fields
            self.create_mapping_fields()

            # Enable import button
            self.import_button.configure(state="normal")

            # Update status
            self.status_var.set(f"Loaded {len(self.csv_data) - (1 if self.header_var.get() else 0)} rows from {os.path.basename(self.file_path)}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {str(e)}")
            self.status_var.set("Error loading file")

    def update_preview(self):
        """Update the preview treeview with loaded data"""
        # Clear existing items
        for item in self.preview_tree.get_children():
            self.preview_tree.delete(item)

        # Update columns
        self.preview_tree.configure(columns=["row_num"] + [f"col_{i}" for i in range(len(self.headers))])

        # Update headings
        self.preview_tree.heading("row_num", text="#")
        for i, header in enumerate(self.headers):
            self.preview_tree.heading(f"col_{i}", text=header)
            self.preview_tree.column(f"col_{i}", width=100, stretch=True)

        # Add preview data
        for i, row in enumerate(self.preview_data):
            values = [i + 1 + (1 if self.header_var.get() else 0)]
            values.extend(row)

            # Pad row if needed
            while len(values) < len(self.headers) + 1:
                values.append("")

            self.preview_tree.insert("", "end", values=values)

    def create_mapping_fields(self):
        """Create mapping fields for each column"""
        # Clear existing mapping fields
        for widget in self.mapping_fields_frame.winfo_children():
            widget.destroy()

        # Create mapping grid
        mapping_grid = ttk.Frame(self.mapping_fields_frame)
        mapping_grid.pack(fill="x", padx=10, pady=5)
        
        # Configure grid columns for responsiveness
        mapping_grid.grid_columnconfigure(0, weight=1)  # CSV field
        mapping_grid.grid_columnconfigure(1, weight=1)  # Transaction field
        mapping_grid.grid_columnconfigure(2, weight=2)  # Sample value (more space)

        # Column headers
        ttk.Label(mapping_grid, text="CSV Field").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        ttk.Label(mapping_grid, text="Transaction Field").grid(row=0, column=1, sticky="w", padx=5, pady=2)
        ttk.Label(mapping_grid, text="Sample Value").grid(row=0, column=2, sticky="w", padx=5, pady=2)

        # Transaction fields
        transaction_fields = [
            "Date", "Description", "Amount", "Type (income/expense)",
            "Category", "Notes", "Ignore"
        ]

        # Create mapping for each column
        self.mapping_vars = {}
        for i, header in enumerate(self.headers):
            # CSV field name
            ttk.Label(mapping_grid, text=header).grid(row=i+1, column=0, sticky="w", padx=5, pady=2)

            # Transaction field dropdown - responsive width
            self.mapping_vars[header] = tk.StringVar(value="Ignore")
            field_combo = ttk.Combobox(mapping_grid, textvariable=self.mapping_vars[header],
                                       values=transaction_fields, state="readonly")
            field_combo.grid(row=i+1, column=1, sticky="ew", padx=5, pady=2)

            # Sample value
            sample_value = self.preview_data[0][i] if self.preview_data and i < len(self.preview_data[0]) else ""
            ttk.Label(mapping_grid, text=sample_value).grid(row=i+1, column=2, sticky="w", padx=5, pady=2)

            # Try to auto-detect field type
            self.auto_detect_field_type(header, sample_value)

        # Load mapping profiles
        self.load_mapping_profiles()

    def auto_detect_field_type(self, header, sample_value):
        """Auto-detect field type based on header name and sample value"""
        header_lower = header.lower()

        # Date detection
        if any(date_term in header_lower for date_term in ["date", "time", "day", "month", "year"]):
            self.mapping_vars[header].set("Date")
            return

        # Amount detection
        if any(amount_term in header_lower for amount_term in ["amount", "sum", "total", "price", "cost", "value"]):
            self.mapping_vars[header].set("Amount")
            return

        # Description detection
        if any(desc_term in header_lower for desc_term in ["desc", "narration", "particular", "detail", "memo", "note"]):
            self.mapping_vars[header].set("Description")
            return

        # Type detection
        if any(type_term in header_lower for type_term in ["type", "transaction type", "tr type", "direction"]):
            self.mapping_vars[header].set("Type (income/expense)")
            return

        # Category detection
        if any(cat_term in header_lower for cat_term in ["category", "cat", "classification", "group"]):
            self.mapping_vars[header].set("Category")
            return

        # Notes detection
        if any(note_term in header_lower for note_term in ["note", "comment", "additional", "extra"]):
            self.mapping_vars[header].set("Notes")
            return

    def load_mapping_profiles(self):
        """Load mapping profiles from the database"""
        try:
            # Connect to database
            import sqlite3
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Create table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mapping_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    mapping TEXT NOT NULL
                )
            """)

            # Get profiles
            cursor.execute("SELECT name, mapping FROM mapping_profiles")
            profiles = cursor.fetchall()

            # Close connection
            conn.close()

            # Update profiles
            self.mapping_profiles = {}
            profile_names = []

            for name, mapping in profiles:
                self.mapping_profiles[name] = eval(mapping)  # Convert string to dict
                profile_names.append(name)

            # Update combobox
            self.profile_combo.configure(values=profile_names)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load mapping profiles: {str(e)}")

    def save_mapping_profile(self):
        """Save the current mapping as a profile"""
        # Get profile name
        profile_name = self.profile_var.get().strip()
        if not profile_name:
            profile_name = simpledialog.askstring("Profile Name", "Enter a name for this mapping profile:")
            if not profile_name:
                return

        # Create mapping
        mapping = {header: self.mapping_vars[header].get() for header in self.headers}

        try:
            # Connect to database
            import sqlite3
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Create table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mapping_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    mapping TEXT NOT NULL
                )
            """)

            # Check if profile exists
            cursor.execute("SELECT id FROM mapping_profiles WHERE name = ?", (profile_name,))
            profile = cursor.fetchone()

            if profile:
                # Update existing profile
                cursor.execute("UPDATE mapping_profiles SET mapping = ? WHERE name = ?",
                              (str(mapping), profile_name))
            else:
                # Insert new profile
                cursor.execute("INSERT INTO mapping_profiles (name, mapping) VALUES (?, ?)",
                              (profile_name, str(mapping)))

            # Commit changes
            conn.commit()

            # Close connection
            conn.close()

            # Update profiles
            self.load_mapping_profiles()

            # Set current profile
            self.profile_var.set(profile_name)

            # Show success message
            messagebox.showinfo("Success", f"Mapping profile '{profile_name}' saved successfully")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save mapping profile: {str(e)}")

    def load_mapping_profile(self, event=None):
        """Load the selected mapping profile"""
        profile_name = self.profile_var.get()
        if not profile_name or profile_name not in self.mapping_profiles:
            return

        # Get mapping
        mapping = self.mapping_profiles[profile_name]

        # Apply mapping
        for header, field in mapping.items():
            if header in self.mapping_vars:
                self.mapping_vars[header].set(field)

    def delete_mapping_profile(self):
        """Delete the selected mapping profile"""
        profile_name = self.profile_var.get()
        if not profile_name or profile_name not in self.mapping_profiles:
            messagebox.showerror("Error", "Please select a mapping profile to delete")
            return

        # Confirm deletion
        if not messagebox.askyesno("Confirm", f"Are you sure you want to delete the mapping profile '{profile_name}'?"):
            return

        try:
            # Connect to database
            import sqlite3
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Delete profile
            cursor.execute("DELETE FROM mapping_profiles WHERE name = ?", (profile_name,))

            # Commit changes
            conn.commit()

            # Close connection
            conn.close()

            # Update profiles
            self.load_mapping_profiles()

            # Clear current profile
            self.profile_var.set("")

            # Show success message
            messagebox.showinfo("Success", f"Mapping profile '{profile_name}' deleted successfully")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete mapping profile: {str(e)}")

    def open_rules_manager(self):
        """Open the rules management screen"""
        # Get the main application container
        main_app = self.parent

        # Create rules frame
        from view.rules_frame import RulesFrame
        rules_key = f"rules_{self.company_name}"

        if rules_key in main_app.screens:
            # Remove existing rules frame
            main_app.remove_screen(rules_key)

        # Create new rules frame
        rules_frame = RulesFrame(
            main_app,
            self.company_name,
            self.db_path,
            lambda: main_app.show_screen(f"import_{self.company_name}")
        )
        main_app.add_screen(rules_key, rules_frame)

        # Show rules frame
        main_app.show_screen(rules_key)

    def import_transactions(self):
        """Import transactions based on mapping"""
        # Check if account is selected
        account_name = self.account_var.get()
        if not account_name:
            messagebox.showerror("Error", "Please select an account to import transactions to")
            return

        account_id = self.account_map.get(account_name)
        if not account_id:
            messagebox.showerror("Error", "Invalid account selected")
            return

        # Get mapping
        mapping = {header: self.mapping_vars[header].get() for header in self.headers}

        # Check required fields
        required_fields = ["Date", "Amount"]
        for field in required_fields:
            if field not in mapping.values():
                messagebox.showerror("Error", f"Required field '{field}' is not mapped")
                return

        # Get data to import
        data_to_import = self.csv_data[1:] if self.header_var.get() else self.csv_data

        # Start import
        self.status_var.set("Importing transactions...")

        # Create index mapping
        index_mapping = {}
        for i, header in enumerate(self.headers):
            field = mapping[header]
            if field != "Ignore":
                index_mapping[field] = i

        # Import transactions
        imported_count = 0
        skipped_count = 0
        error_count = 0

        try:
            # Begin transaction
            self.transaction_manager.begin_transaction()

            for row in data_to_import:
                try:
                    # Skip empty rows
                    if not any(row):
                        continue

                    # Get transaction data
                    transaction = {
                        "account_id": account_id,
                        "date": None,
                        "amount": 0.0,
                        "description": "",
                        "type": "expense",  # Default type
                        "category_id": None,
                        "notes": ""
                    }

                    # Parse date
                    if "Date" in index_mapping and index_mapping["Date"] < len(row):
                        date_str = row[index_mapping["Date"]]
                        try:
                            # Try different date formats
                            date_formats = [
                                "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y",
                                "%d-%m-%Y", "%m-%d-%Y", "%d.%m.%Y", "%m.%d.%Y"
                            ]

                            for date_format in date_formats:
                                try:
                                    date = datetime.datetime.strptime(date_str, date_format).date()
                                    transaction["date"] = date.strftime("%Y-%m-%d")
                                    break
                                except ValueError:
                                    continue

                            if not transaction["date"]:
                                raise ValueError(f"Could not parse date: {date_str}")

                        except Exception as e:
                            raise ValueError(f"Invalid date format: {date_str}")

                    # Parse amount
                    if "Amount" in index_mapping and index_mapping["Amount"] < len(row):
                        amount_str = row[index_mapping["Amount"]]
                        try:
                            # Remove currency symbols and commas
                            amount_str = amount_str.replace("$", "").replace("€", "").replace("£", "").replace(",", "")
                            transaction["amount"] = abs(float(amount_str))

                            # Determine type based on amount sign
                            if float(amount_str) < 0:
                                transaction["type"] = "expense"
                            else:
                                transaction["type"] = "income"
                        except Exception as e:
                            raise ValueError(f"Invalid amount format: {amount_str}")

                    # Parse description
                    if "Description" in index_mapping and index_mapping["Description"] < len(row):
                        transaction["description"] = row[index_mapping["Description"]]

                    # Parse type
                    if "Type (income/expense)" in index_mapping and index_mapping["Type (income/expense)"] < len(row):
                        type_str = row[index_mapping["Type (income/expense)"]].lower()
                        if any(income_term in type_str for income_term in ["income", "credit", "deposit", "in", "+"]):
                            transaction["type"] = "income"
                        elif any(expense_term in type_str for expense_term in ["expense", "debit", "withdrawal", "out", "-"]):
                            transaction["type"] = "expense"

                    # Parse category
                    if "Category" in index_mapping and index_mapping["Category"] < len(row):
                        category_name = row[index_mapping["Category"]]
                        if category_name:
                            # Try to find category by name
                            category = self.transaction_manager.get_category_by_name(category_name)
                            if category:
                                transaction["category_id"] = category["id"]

                    # Parse notes
                    if "Notes" in index_mapping and index_mapping["Notes"] < len(row):
                        transaction["notes"] = row[index_mapping["Notes"]]

                    # Check for duplicates
                    duplicate_handling = self.duplicate_var.get()
                    is_duplicate = self.transaction_manager.is_duplicate_transaction(
                        transaction["date"],
                        transaction["amount"],
                        transaction["description"],
                        transaction["account_id"]
                    )

                    if is_duplicate and duplicate_handling == "Skip":
                        skipped_count += 1
                        continue
                    elif is_duplicate and duplicate_handling == "Replace":
                        # Delete existing transaction
                        self.transaction_manager.delete_duplicate_transaction(
                            transaction["date"],
                            transaction["amount"],
                            transaction["description"],
                            transaction["account_id"]
                        )

                    # Add transaction
                    self.transaction_manager.add_transaction(
                        transaction["date"],
                        transaction["amount"],
                        transaction["account_id"],
                        transaction["description"],
                        transaction["category_id"],
                        transaction["type"],
                        notes=transaction.get("notes", "")
                    )

                    imported_count += 1

                except Exception as e:
                    error_count += 1
                    print(f"Error importing row: {str(e)}")

            # Commit transaction
            self.transaction_manager.commit_transaction()

            # Show success message
            messagebox.showinfo("Import Complete",
                               f"Import completed successfully.\n\n"
                               f"Imported: {imported_count}\n"
                               f"Skipped: {skipped_count}\n"
                               f"Errors: {error_count}")

            # Update status
            self.status_var.set(f"Import completed. Imported: {imported_count}, Skipped: {skipped_count}, Errors: {error_count}")

            # Refresh the company frame transactions if callback is available and transactions were imported
            if self.refresh_callback and imported_count > 0:
                try:
                    self.refresh_callback()
                except Exception as e:
                    print(f"Warning: Failed to refresh transactions view: {str(e)}")

        except Exception as e:
            # Rollback transaction
            self.transaction_manager.rollback_transaction()

            # Show error message
            messagebox.showerror("Error", f"Failed to import transactions: {str(e)}")
            self.status_var.set("Error importing transactions")

    def load_bank_templates(self):
        """Load available bank format templates"""
        try:
            # Initialize default templates if needed
            self.bank_template_manager.initialize_default_templates()

            # Get all templates
            templates = self.bank_template_manager.get_all_templates()

            # Update templates dictionary
            self.bank_templates = {f"{template['bank_name']} - {template['name']}": template['id']
                                 for template in templates}

            # Update combobox
            template_names = list(self.bank_templates.keys())
            template_names.insert(0, "Manual Mapping")  # Add manual option
            self.template_combo.configure(values=template_names)

            if template_names:
                self.template_var.set("Manual Mapping")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load bank templates: {str(e)}")

    def on_template_selected(self, event=None):
        """Handle bank template selection"""
        selected_template = self.template_var.get()

        if selected_template == "Manual Mapping":
            self.selected_template_id = None
            # Enable manual field mapping
            self.enable_manual_mapping()
        elif selected_template in self.bank_templates:
            self.selected_template_id = self.bank_templates[selected_template]
            # Load template and apply mapping
            self.apply_template_mapping()

    def enable_manual_mapping(self):
        """Enable manual field mapping interface"""
        # Show mapping frame
        self.mapping_frame.pack(fill="x", pady=(0, 20))

        # Update file type filter
        self.browse_file_types = [("CSV Files", "*.csv"), ("QIF Files", "*.qif"), ("All Files", "*.*")]

    def apply_template_mapping(self):
        """Apply bank template mapping automatically"""
        if not self.selected_template_id:
            return

        try:
            template = self.bank_template_manager.get_template_by_id(self.selected_template_id)
            if not template:
                return

            # Hide manual mapping frame for template-based import
            self.mapping_frame.pack_forget()

            # Update file format settings based on template
            if template['file_type'] == 'CSV':
                self.format_var.set("CSV")
                if template['delimiter']:
                    self.delimiter_var.set(template['delimiter'])
                self.header_var.set(template['has_header'])
            elif template['file_type'] == 'QIF':
                self.format_var.set("QIF")

            # Update file type filter
            if template['file_type'] == 'QIF':
                self.browse_file_types = [("QIF Files", "*.qif"), ("All Files", "*.*")]
            else:
                self.browse_file_types = [("CSV Files", "*.csv"), ("All Files", "*.*")]

        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply template mapping: {str(e)}")

    def enhanced_import_transactions(self):
        """Enhanced import with bank template and duplicate detection"""
        if not self.file_path or not os.path.exists(self.file_path):
            messagebox.showerror("Error", "Please select a valid file")
            return

        # Get selected account
        account_name = self.account_var.get()
        if not account_name:
            messagebox.showerror("Error", "Please select an account")
            return

        account_id = self.account_map.get(account_name)
        if not account_id:
            messagebox.showerror("Error", "Invalid account selected")
            return

        try:
            # Show progress
            self.status_var.set("Importing transactions...")
            self.import_button.configure(state="disabled")

            # Determine duplicate handling
            duplicate_setting = self.duplicate_var.get()
            skip_duplicates = "Skip" in duplicate_setting

            # Determine import method
            if self.selected_template_id:
                # Use template-based import
                import_result = self.bank_importer.import_with_duplicate_check(
                    self.file_path,
                    account_id,
                    template_id=self.selected_template_id,
                    auto_categorize=True,
                    skip_duplicates=skip_duplicates
                )
            elif self.file_path.lower().endswith('.qif'):
                # For QIF files without template, use direct QIF import
                import_result = self.bank_importer.import_with_duplicate_check(
                    self.file_path,
                    account_id,
                    template_id=None,  # QIF doesn't need template
                    auto_categorize=True,
                    skip_duplicates=skip_duplicates
                )
            else:
                # Use manual mapping import (existing functionality)
                self.import_transactions()
                return

            # Show detailed import results
            self.show_import_results(import_result)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to import transactions: {str(e)}")
        finally:
            self.import_button.configure(state="normal")

    def show_import_results(self, import_result):
        """Show detailed import results with duplicate information"""
        result_message = f"""Import Results:

Total Transactions: {import_result['total_transactions']}
Successfully Imported: {import_result['imported_count']}
Duplicates Skipped: {import_result['duplicate_count']}
Errors: {import_result['error_count']}
Requiring Review: {import_result['review_count']}"""

        if import_result['duplicates']:
            result_message += f"\n\nDuplicate Details:"
            for i, dup in enumerate(import_result['duplicates'][:5]):  # Show first 5
                trans = dup['transaction']
                result_message += f"\n- {trans['date']}: {trans.get('description', 'N/A')} (${trans['amount']:.2f})"

            if len(import_result['duplicates']) > 5:
                result_message += f"\n... and {len(import_result['duplicates']) - 5} more"

        if import_result['errors']:
            result_message += f"\n\nError Details:"
            for i, error in enumerate(import_result['errors'][:3]):  # Show first 3
                result_message += f"\n- {error['error']}"

            if len(import_result['errors']) > 3:
                result_message += f"\n... and {len(import_result['errors']) - 3} more"

        messagebox.showinfo("Import Complete", result_message)

        # Update status
        self.status_var.set(f"Import completed. Imported: {import_result['imported_count']}, "
                           f"Duplicates: {import_result['duplicate_count']}, "
                           f"Errors: {import_result['error_count']}")

        # Refresh the company frame transactions if callback is available and transactions were imported
        if self.refresh_callback and import_result['imported_count'] > 0:
            try:
                self.refresh_callback()
            except Exception as e:
                print(f"Warning: Failed to refresh transactions view: {str(e)}")
