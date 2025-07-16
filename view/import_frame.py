import csv
import datetime
import json
import os
import re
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
    """Modern, user-friendly transaction import frame with full screen support"""

    def __init__(self, parent, company_name, db_path, close_callback, refresh_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.refresh_callback = refresh_callback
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

        # Step tracking
        self.current_step = 0
        self.total_steps = 3

        # Create widgets
        self.create_widgets()

        # Initialize bank templates
        self.load_bank_templates()

    def create_widgets(self):
        """Create modern, user-friendly interface with full screen support"""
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
        
        self.status_label = ttk.Label(self.status_frame, text="Ready to import - Select a file to begin")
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
        self.next_button = ttk.Button(button_frame, text="Select File", 
                                     command=self.next_step, bootstyle="primary")
        self.next_button.pack(side="right")
        
        # Cancel button
        cancel_button = ttk.Button(button_frame, text="Cancel", 
                                  command=self.close_callback, bootstyle="secondary")
        cancel_button.pack(side="right", padx=(0, 10))

    def create_file_selection_tab(self):
        """Create file selection tab with drag & drop"""
        file_tab = ttk.Frame(self.notebook)
        self.notebook.add(file_tab, text="📁 Select File")
        
        # Main content frame
        content_frame = ttk.Frame(file_tab, padding=30)
        content_frame.pack(fill="both", expand=True)
        
        # Instructions
        instructions = ttk.Label(content_frame, 
                                text="Select your bank statement file to import transactions.\n" +
                                     "Supported formats: CSV, QIF, Excel (XLSX)\n" +
                                     "We'll automatically detect the format and map your data.",
                                font=("Segoe UI", 11), justify="center")
        instructions.pack(pady=(0, 30))
        
        # Large drag & drop area
        self.drop_frame = ttk.Frame(content_frame, relief="solid", borderwidth=2, 
                                   style="Card.TFrame", padding=50)
        self.drop_frame.pack(fill="both", expand=True, pady=(0, 30))
        
        # Drop area content
        drop_icon = ttk.Label(self.drop_frame, text="📂", font=("Segoe UI", 48))
        drop_icon.pack(pady=(0, 20))
        
        drop_title = ttk.Label(self.drop_frame, text="Drag & Drop Your File Here", 
                              font=("Segoe UI", 14, "bold"))
        drop_title.pack(pady=(0, 10))
        
        drop_subtitle = ttk.Label(self.drop_frame, text="or click the button below to browse", 
                                 font=("Segoe UI", 10), bootstyle="secondary")
        drop_subtitle.pack(pady=(0, 30))
        
        # Browse button
        browse_btn = ttk.Button(self.drop_frame, text="📁 Browse Files", 
                               command=self.browse_file, bootstyle="primary", 
                               style="Large.TButton")
        browse_btn.pack()
        
        # File info section
        self.file_info_frame = ttk.Frame(content_frame)
        self.file_info_frame.pack(fill="x")
        
        # Enable drag and drop
        self.setup_drag_drop()
        
        # Selected file display (initially hidden)
        self.selected_file_frame = ttk.LabelFrame(content_frame, text="Selected File", 
                                                 padding=15)
        
        self.file_path_var = tk.StringVar()
        self.file_name_label = ttk.Label(self.selected_file_frame, text="", 
                                        font=("Segoe UI", 11, "bold"))
        self.file_name_label.pack(anchor="w")
        
        self.file_details_label = ttk.Label(self.selected_file_frame, text="", 
                                           font=("Segoe UI", 9), bootstyle="secondary")
        self.file_details_label.pack(anchor="w", pady=(5, 0))

    def create_preview_tab(self):
        """Create preview tab to show file contents matching transaction table format"""
        preview_tab = ttk.Frame(self.notebook)
        self.notebook.add(preview_tab, text="👀 Preview", state="disabled")
        
        # Content frame
        content_frame = ttk.Frame(preview_tab, padding=20)
        content_frame.pack(fill="both", expand=True)
        content_frame.grid_rowconfigure(1, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)
        
        # Info section
        info_frame = ttk.Frame(content_frame)
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        info_label = ttk.Label(info_frame, text="Preview: How transactions will appear in your table", 
                              font=("Segoe UI", 12, "bold"))
        info_label.pack(anchor="w")
        
        self.preview_info_label = ttk.Label(info_frame, text="", 
                                           font=("Segoe UI", 10), bootstyle="secondary")
        self.preview_info_label.pack(anchor="w", pady=(5, 0))
        
        # Preview table with same styling as company frame
        self.preview_frame = ttk.Frame(content_frame, padding=5)
        self.preview_frame.grid(row=1, column=0, sticky="nsew")
        
        # Transaction table columns matching company frame exactly
        columns = ("selected", "id", "date", "type", "category", "description", "income", "expense", "balance")
        
        # Create custom style matching company frame
        style = ttk.Style()
        
        # Configure the custom Treeview style with striping and modern look
        style.configure("Preview.Treeview",
                       rowheight=28,
                       fieldbackground="white",
                       background="white",
                       foreground="#333333",
                       borderwidth=0)

        # Configure the heading style
        style.configure("Preview.Treeview.Heading",
                       font=("Segoe UI", 10, "bold"),
                       borderwidth=1,
                       relief="solid",
                       background="#f0f0f0",
                       foreground="#333333")

        # Configure selection colors
        style.map("Preview.Treeview",
                 background=[("selected", "#e6f2ff")],
                 foreground=[("selected", "#000000")])
        
        # Create the treeview with exact same style as company frame
        self.preview_tree = ttk.Treeview(self.preview_frame, columns=columns, show="headings",
                                       style="Preview.Treeview", selectmode="extended")
        
        # Define modern headings with icons exactly matching company frame
        self.preview_tree.heading("selected", text="☑", anchor="center")
        self.preview_tree.heading("id", text="🆔 ID", anchor="center")
        self.preview_tree.heading("date", text="📅 Date", anchor="center")
        self.preview_tree.heading("type", text="🔄 Type", anchor="center")
        self.preview_tree.heading("category", text="📂 Category", anchor="w")
        self.preview_tree.heading("description", text="📝 Notes", anchor="w")
        self.preview_tree.heading("income", text="💰 Income", anchor="e")
        self.preview_tree.heading("expense", text="💸 Expense", anchor="e")
        self.preview_tree.heading("balance", text="💳 Balance", anchor="e")

        # Define columns with exact same widths and alignment as company frame
        self.preview_tree.column("selected", width=60, anchor="center", stretch=False, minwidth=60)
        self.preview_tree.column("id", width=80, anchor="center", stretch=False, minwidth=70)
        self.preview_tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
        self.preview_tree.column("type", width=100, anchor="center", stretch=False, minwidth=80)
        self.preview_tree.column("category", width=180, anchor="w", stretch=True, minwidth=150)
        self.preview_tree.column("description", width=300, anchor="w", stretch=True, minwidth=200)
        self.preview_tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.preview_tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        self.preview_tree.column("balance", width=140, anchor="e", stretch=False, minwidth=120)
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(self.preview_frame, orient="vertical", 
                                   command=self.preview_tree.yview)
        h_scrollbar = ttk.Scrollbar(self.preview_frame, orient="horizontal", 
                                   command=self.preview_tree.xview)
        
        self.preview_tree.configure(yscrollcommand=v_scrollbar.set, 
                                   xscrollcommand=h_scrollbar.set)
        
        # Pack widgets
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        self.preview_tree.pack(fill="both", expand=True)
        
        self.preview_frame.grid_rowconfigure(0, weight=1)
        self.preview_frame.grid_columnconfigure(0, weight=1)

    def create_mapping_tab(self):
        """Create field mapping tab"""
        mapping_tab = ttk.Frame(self.notebook)
        self.notebook.add(mapping_tab, text="🔗 Field Mapping", state="disabled")
        
        # Content frame
        content_frame = ttk.Frame(mapping_tab, padding=20)
        content_frame.pack(fill="both", expand=True)
        content_frame.grid_rowconfigure(1, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)
        
        # Instructions
        instructions_frame = ttk.Frame(content_frame)
        instructions_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        instructions_label = ttk.Label(instructions_frame, 
                                      text="Map your file columns to transaction fields:", 
                                      font=("Segoe UI", 12, "bold"))
        instructions_label.pack(anchor="w")
        
        help_label = ttk.Label(instructions_frame, 
                              text="We've automatically detected most mappings. Adjust if needed.", 
                              font=("Segoe UI", 10), bootstyle="secondary")
        help_label.pack(anchor="w", pady=(5, 0))
        
        # Mapping frame
        self.mapping_frame = ttk.Frame(content_frame)
        self.mapping_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 15))
        
        # Template selection
        template_frame = ttk.LabelFrame(content_frame, text="Bank Template (Optional)", 
                                       padding=15)
        template_frame.grid(row=2, column=0, sticky="ew")
        template_frame.grid_columnconfigure(1, weight=1)
        
        ttk.Label(template_frame, text="Template:").grid(row=0, column=0, sticky="w", 
                                                         padx=(0, 10))
        
        self.template_var = tk.StringVar()
        self.template_combo = ttk.Combobox(template_frame, textvariable=self.template_var,
                                          state="readonly")
        self.template_combo.grid(row=0, column=1, sticky="ew")
        self.template_combo.bind('<<ComboboxSelected>>', self.on_template_selected)

    def setup_drag_drop(self):
        """Setup drag and drop functionality"""
        # Enable drag and drop on the drop frame
        self.drop_frame.bind("<Button-1>", lambda e: self.browse_file())
        
        # Add hover effects
        def on_enter(event):
            self.drop_frame.configure(relief="raised")
        
        def on_leave(event):
            self.drop_frame.configure(relief="solid")
        
        self.drop_frame.bind("<Enter>", on_enter)
        self.drop_frame.bind("<Leave>", on_leave)
        
        # Make all child widgets in drop frame clickable
        for child in self.drop_frame.winfo_children():
            child.bind("<Button-1>", lambda e: self.browse_file())
            child.bind("<Enter>", on_enter)
            child.bind("<Leave>", on_leave)

    def browse_file(self):
        """Browse for file to import"""
        file_types = [
            ("All Supported", "*.csv;*.qif;*.xlsx;*.xls"),
            ("CSV files", "*.csv"),
            ("QIF files", "*.qif"), 
            ("Excel files", "*.xlsx;*.xls"),
            ("All files", "*.*")
        ]
        
        filename = filedialog.askopenfilename(
            title="Select Bank Statement File",
            filetypes=file_types
        )
        
        if filename:
            self.process_selected_file(filename)

    def process_selected_file(self, filename):
        """Process the selected file"""
        self.file_path = filename
        self.file_path_var.set(filename)
        
        # Update file info
        file_name = os.path.basename(filename)
        file_size = os.path.getsize(filename)
        file_size_str = f"{file_size:,} bytes"
        
        if file_size > 1024:
            file_size_str = f"{file_size/1024:.1f} KB"
        if file_size > 1024*1024:
            file_size_str = f"{file_size/(1024*1024):.1f} MB"
        
        self.file_name_label.config(text=file_name)
        self.file_details_label.config(text=f"Size: {file_size_str}")
        
        # Show selected file frame
        self.selected_file_frame.pack(fill="x", pady=(20, 0))
        
        # Update status and enable next step
        self.status_label.config(text=f"File selected: {file_name}")
        self.next_button.config(text="Preview →")
        
        # Auto-detect format and load preview
        self.auto_detect_and_preview()

    def auto_detect_and_preview(self):
        """Auto-detect file format and load preview"""
        try:
            # Detect format
            ext = os.path.splitext(self.file_path)[1].lower()
            
            if ext == '.csv':
                self.detected_format = 'CSV'
                self.load_csv_preview()
            elif ext == '.qif':
                self.detected_format = 'QIF'
                self.load_qif_preview()
            elif ext in ['.xlsx', '.xls']:
                self.detected_format = 'Excel'
                self.load_excel_preview()
            
            # Enable preview tab
            self.notebook.tab(1, state="normal")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error reading file: {str(e)}")

    def load_csv_preview(self):
        """Load CSV file preview"""
        try:
            with open(self.file_path, 'r', newline='', encoding='utf-8') as file:
                # Auto-detect delimiter
                sample = file.read(1024)
                file.seek(0)
                
                delimiter = ','
                for test_delimiter in [',', ';', '\t', '|']:
                    if sample.count(test_delimiter) > sample.count(delimiter):
                        delimiter = test_delimiter
                
                self.detected_delimiter = delimiter
                
                # Read CSV
                reader = csv.reader(file, delimiter=delimiter)
                rows = list(reader)
                
                if not rows:
                    raise ValueError("File appears to be empty")
                
                # Assume first row contains headers
                self.headers = rows[0]
                self.csv_data = rows[1:20]  # Preview first 20 rows
                
                self.update_preview_display()
                
        except Exception as e:
            messagebox.showerror("Error", f"Error reading CSV file: {str(e)}")

    def load_qif_preview(self):
        """Load QIF file preview - simplified for now"""
        try:
            # For QIF files, we'll show a simple message for now
            self.headers = ["Date", "Description", "Amount", "Category"]
            self.csv_data = [["QIF Preview", "File format detected", "Will be processed", "on import"]]
            self.update_preview_display()
            
        except Exception as e:
            messagebox.showerror("Error", f"Error reading QIF file: {str(e)}")

    def load_excel_preview(self):
        """Load Excel file preview"""
        try:
            import pandas as pd
            
            # Read first sheet
            df = pd.read_excel(self.file_path, nrows=20)
            
            self.headers = list(df.columns)
            self.csv_data = df.values.tolist()
            
            self.update_preview_display()
            
        except ImportError:
            messagebox.showerror("Error", "Excel support requires pandas. Please install pandas or use CSV format.")
        except Exception as e:
            messagebox.showerror("Error", f"Error reading Excel file: {str(e)}")

    def update_preview_display(self):
        """Update the preview display to match transaction table format"""
        # Clear existing data
        for item in self.preview_tree.get_children():
            self.preview_tree.delete(item)
        
        # Process data to match transaction table format
        running_balance = 0.0
        preview_rows = []
        
        for i, row in enumerate(self.csv_data[:20]):  # Limit to first 20 rows for preview
            # Try to auto-detect and format transaction data
            transaction_row = self.format_row_as_transaction(row, i + 1, running_balance)
            if transaction_row:
                preview_rows.append(transaction_row)
                # Update running balance
                income_amt = float(transaction_row[6].replace(',', '')) if transaction_row[6] else 0  # income
                expense_amt = float(transaction_row[7].replace(',', '')) if transaction_row[7] else 0  # expense
                
                # Income adds to balance, expense subtracts from balance
                amount = income_amt - expense_amt
                running_balance += amount
                # Update balance in the row
                transaction_row[8] = f"{running_balance:,.2f}"
        
        # Insert formatted data
        for i, row_data in enumerate(preview_rows):
            # Determine row styling based on transaction type
            if row_data[3] == "Income":  # type column
                tags = ("income_row",)
            else:
                tags = ("expense_row",)
            
            item_id = self.preview_tree.insert("", "end", values=row_data, tags=tags)
            
            # Apply alternating row colors
            if i % 2 == 0:
                self.preview_tree.set(item_id, "selected", "")
            else:
                self.preview_tree.set(item_id, "selected", "")
        
        # Configure row styling to match company frame
        self.preview_tree.tag_configure("income_row", background="#f0fff0")
        self.preview_tree.tag_configure("expense_row", background="#fff5f5")
        
        # Update info
        self.preview_info_label.config(
            text=f"Format: {self.detected_format} | Preview: {len(preview_rows)} transactions | Total in file: {len(self.csv_data)} rows"
        )
    
    def format_row_as_transaction(self, row, transaction_id, current_balance):
        """Format a data row to match transaction table structure"""
        try:
            # Auto-detect likely fields from the raw data
            date_val = self.detect_date_field(row)
            amount_val = self.detect_amount_field(row)
            desc_val = self.detect_description_field(row)
            
            if not date_val or not amount_val or not desc_val:
                return None
            
            # Determine if income or expense
            is_income = float(amount_val) > 0
            transaction_type = "Income" if is_income else "Expense"
            
            # Format amounts
            income_amount = f"{float(amount_val):,.2f}" if is_income else ""
            expense_amount = f"{abs(float(amount_val)):,.2f}" if not is_income else ""
            
            # Return transaction row in exact format:
            # (selected, id, date, type, category, description, income, expense, balance)
            return [
                "☐",  # selected checkbox (unchecked)
                str(transaction_id),  # transaction ID
                self.format_date(date_val),  # formatted date
                transaction_type,  # Income/Expense
                "Uncategorized",  # category (default)
                desc_val,  # description
                income_amount,  # income amount
                expense_amount,  # expense amount
                f"{current_balance:,.2f}"  # running balance (will be updated)
            ]
            
        except (ValueError, TypeError, IndexError):
            return None
    
    def detect_date_field(self, row):
        """Try to detect date field from row data"""
        date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # MM/DD/YYYY or DD/MM/YYYY
            r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',    # YYYY/MM/DD
            r'\d{1,2}\s+\w+\s+\d{4}',          # DD Month YYYY
        ]
        
        for field in row:
            if isinstance(field, str):
                for pattern in date_patterns:
                    if re.search(pattern, field):
                        return field
        return row[0] if row else ""  # Default to first column
    
    def detect_amount_field(self, row):
        """Try to detect amount/numeric field from row data"""
        for field in row:
            if isinstance(field, (int, float)):
                return field
            elif isinstance(field, str):
                # Remove currency symbols and try to parse
                cleaned = re.sub(r'[^\d.-]', '', field)
                try:
                    return float(cleaned)
                except ValueError:
                    continue
        return "0"  # Default amount
    
    def detect_description_field(self, row):
        """Try to detect description field (usually longest text field)"""
        text_fields = []
        for field in row:
            if isinstance(field, str) and len(field) > 3:
                # Skip if it looks like a date or amount
                if not re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', field) and \
                   not re.search(r'^\s*[\d.,]+\s*$', field):
                    text_fields.append(field)
        
        # Return longest text field, or first available field
        if text_fields:
            return max(text_fields, key=len)
        return row[1] if len(row) > 1 else "Imported Transaction"
    
    def format_date(self, date_str):
        """Format date string to consistent format"""
        try:
            # Try common date formats and convert to MM/DD/YYYY
            # Already in MM/DD/YYYY format
            if re.match(r'\d{1,2}/\d{1,2}/\d{4}', str(date_str)):
                return str(date_str)
            
            # Try to parse and reformat
            from datetime import datetime
            
            # Common formats to try
            formats = [
                '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%m-%d-%Y', '%d-%m-%Y',
                '%Y/%m/%d', '%m/%d/%y', '%d/%m/%y'
            ]
            
            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(str(date_str), fmt)
                    return parsed_date.strftime('%m/%d/%Y')
                except ValueError:
                    continue
            
            # If all parsing fails, return original
            return str(date_str)
            
        except Exception:
            return str(date_str)

    def next_step(self):
        """Handle next step button"""
        if self.current_step == 0:  # File selection
            if not self.file_path:
                self.browse_file()
            else:
                self.notebook.select(1)  # Go to preview tab
                self.current_step = 1
                self.back_button.config(state="normal")
                self.next_button.config(text="Configure →")
                
        elif self.current_step == 1:  # Preview
            self.notebook.select(2)  # Go to mapping tab
            self.current_step = 2
            self.next_button.config(text="Import Transactions")
            self.create_mapping_fields()
            self.notebook.tab(2, state="normal")
            
        elif self.current_step == 2:  # Mapping/Import
            self.import_transactions()

    def previous_step(self):
        """Handle back button"""
        if self.current_step == 1:
            self.notebook.select(0)
            self.current_step = 0
            self.back_button.config(state="disabled")
            self.next_button.config(text="Select File" if not self.file_path else "Preview →")
            
        elif self.current_step == 2:
            self.notebook.select(1)
            self.current_step = 1
            self.next_button.config(text="Configure →")

    def create_mapping_fields(self):
        """Create field mapping interface"""
        # Clear existing mapping widgets
        for widget in self.mapping_frame.winfo_children():
            widget.destroy()
        
        if not self.headers:
            return
        
        # Required transaction fields
        required_fields = {
            "Date": "Transaction date",
            "Amount": "Transaction amount", 
            "Description": "Transaction description"
        }
        
        optional_fields = {
            "Category": "Transaction category",
            "Account": "Account name",
            "Reference": "Reference number",
            "Notes": "Additional notes"
        }
        
        # Create mapping variables
        self.field_mappings = {}
        
        # Header
        header_frame = ttk.Frame(self.mapping_frame)
        header_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(header_frame, text="Transaction Field", 
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(header_frame, text="Your File Column", 
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w", padx=(150, 0))
        
        # Required fields
        req_frame = ttk.LabelFrame(self.mapping_frame, text="Required Fields", padding=15)
        req_frame.pack(fill="x", pady=(0, 10))
        
        for i, (field, description) in enumerate(required_fields.items()):
            self.create_mapping_row(req_frame, field, description, i, required=True)
        
        # Optional fields
        opt_frame = ttk.LabelFrame(self.mapping_frame, text="Optional Fields", padding=15)
        opt_frame.pack(fill="x")
        
        for i, (field, description) in enumerate(optional_fields.items()):
            self.create_mapping_row(opt_frame, field, description, i, required=False)

    def create_mapping_row(self, parent, field_name, description, row, required=False):
        """Create a mapping row"""
        # Field label
        field_frame = ttk.Frame(parent)
        field_frame.grid(row=row, column=0, sticky="ew", pady=5, padx=(0, 20))
        
        field_label = ttk.Label(field_frame, text=field_name, 
                               font=("Segoe UI", 10, "bold" if required else "normal"))
        field_label.pack(anchor="w")
        
        desc_label = ttk.Label(field_frame, text=description, 
                              font=("Segoe UI", 9), bootstyle="secondary")
        desc_label.pack(anchor="w")
        
        # Column selection
        self.field_mappings[field_name] = tk.StringVar()
        
        # Auto-detect mapping
        auto_value = "None"
        field_lower = field_name.lower()
        for header in self.headers:
            header_lower = header.lower()
            if (field_lower in header_lower or 
                (field_name == "Amount" and any(word in header_lower for word in ["amount", "value", "total", "sum"])) or
                (field_name == "Date" and any(word in header_lower for word in ["date", "time"])) or
                (field_name == "Description" and any(word in header_lower for word in ["desc", "details", "memo", "narration"]))):
                auto_value = header
                break
        
        self.field_mappings[field_name].set(auto_value)
        
        combo_values = ["None"] + self.headers
        combo = ttk.Combobox(parent, textvariable=self.field_mappings[field_name],
                           values=combo_values, state="readonly", width=30)
        combo.grid(row=row, column=1, sticky="w", pady=5)
        
        parent.grid_columnconfigure(0, weight=1)

    def import_transactions(self):
        """Import transactions with progress feedback"""
        try:
            # Validate mappings
            required_mappings = ["Date", "Amount", "Description"]
            missing_fields = []
            
            for field in required_mappings:
                if field not in self.field_mappings or self.field_mappings[field].get() == "None":
                    missing_fields.append(field)
            
            if missing_fields:
                messagebox.showerror("Missing Required Fields", 
                                   f"Please map the following required fields:\n" + 
                                   "\n".join(f"• {field}" for field in missing_fields))
                return
            
            # Update status
            self.status_label.config(text="Importing transactions...")
            self.progress_bar.config(mode="indeterminate")
            self.progress_bar.start()
            
            # Process transactions
            imported_count = 0
            duplicate_count = 0
            error_count = 0
            
            for i, row in enumerate(self.csv_data):
                try:
                    # Map row to transaction
                    transaction_data = {}
                    
                    for field, mapping_var in self.field_mappings.items():
                        column_name = mapping_var.get()
                        if column_name != "None" and column_name in self.headers:
                            column_index = self.headers.index(column_name)
                            if column_index < len(row):
                                transaction_data[field.lower()] = row[column_index]
                    
                    # Validate and format data
                    if self.validate_transaction_data(transaction_data):
                        # Add transaction
                        self.transaction_manager.add_transaction(
                            transaction_data.get('date', ''),
                            float(transaction_data.get('amount', 0)),
                            transaction_data.get('description', ''),
                            transaction_data.get('category', ''),
                            transaction_data.get('account', '')
                        )
                        imported_count += 1
                    else:
                        error_count += 1
                        
                except Exception as e:
                    print(f"Error processing row {i}: {e}")
                    error_count += 1
            
            # Stop progress and show results
            self.progress_bar.stop()
            self.progress_bar.config(mode="determinate", value=100)
            
            result_message = f"Import completed!\n\n"
            result_message += f"✅ Successfully imported: {imported_count} transactions\n"
            if duplicate_count > 0:
                result_message += f"⚠️ Duplicates skipped: {duplicate_count}\n"
            if error_count > 0:
                result_message += f"❌ Errors: {error_count}\n"
            
            messagebox.showinfo("Import Complete", result_message)
            
            # Refresh parent view if callback provided
            if self.refresh_callback:
                self.refresh_callback()
            
            # Close import frame
            self.close_callback()
            
        except Exception as e:
            self.progress_bar.stop()
            messagebox.showerror("Import Error", f"Error during import: {str(e)}")

    def validate_transaction_data(self, data):
        """Validate transaction data"""
        try:
            # Check required fields
            if not data.get('date') or not data.get('amount') or not data.get('description'):
                return False
            
            # Validate amount is numeric
            float(data.get('amount', 0))
            
            # Basic date validation - should be implemented more thoroughly
            date_str = data.get('date', '')
            if len(date_str) < 8:  # Basic check
                return False
            
            return True
            
        except (ValueError, TypeError):
            return False

    def load_bank_templates(self):
        """Load available bank templates"""
        try:
            self.bank_templates = self.bank_template_manager.get_all_templates()
            template_names = ["Auto-detect"] + list(self.bank_templates.keys())
            self.template_combo.config(values=template_names)
            self.template_var.set("Auto-detect")
        except Exception as e:
            print(f"Error loading bank templates: {e}")

    def on_template_selected(self, event=None):
        """Handle template selection"""
        template_name = self.template_var.get()
        if template_name and template_name != "Auto-detect" and template_name in self.bank_templates:
            template = self.bank_templates[template_name]
            # Apply template mappings
            self.apply_template_mappings(template)

    def apply_template_mappings(self, template):
        """Apply template mappings to field mappings"""
        if hasattr(template, 'mapping') and self.field_mappings:
            for field, column in template.mapping.items():
                if field in self.field_mappings and column in self.headers:
                    self.field_mappings[field].set(column)