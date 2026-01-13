"""
Financial Reports Frame - Professional Reporting System
Core reports: GST Return, Profit & Loss, Trial Balance, Detailed Report, Audit Trail, Chart of Accounts
Matches industry-standard PDF report formats
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime, timedelta
from model.reports import get_report_registry, create_report, get_report_categories
from model.account import Account


class ReportsMainFrame(ttk.Frame):
    """
    Financial Reports Frame with professional UI
    Supports 6 core financial reports with accurate data display
    """

    def __init__(self, parent, db_path, return_callback=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.db_path = db_path
        self.return_callback = return_callback
        self.current_report = None
        self.current_report_id = None
        self._current_date_from = None
        self._current_date_to = None
        self._account_map = {}  # Maps display name to account_id
        self._selected_account_id = None
        self._transaction_date_range = None  # Will store (min_date, max_date)
        self._custom_date_from = None
        self._custom_date_to = None

        # Colors matching system theme
        self.colors = {
            'primary': '#0d6efd',
            'success': '#198754',
            'info': '#0dcaf0',
            'warning': '#ffc107',
            'danger': '#dc3545',
            'dark': '#212529',
            'secondary': '#6c757d',
            'light': '#f8f9fa',
            'white': '#ffffff',
            'text': '#2c3e50',
            'text_muted': '#6c757d',
            'border': '#dee2e6',
            'note_bg': '#fff3cd',
            'note_border': '#ffc107'
        }

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Detect transaction date range before creating widgets
        self._detect_transaction_date_range()

        self.create_widgets()
        self._load_report('profit_loss')

    def create_widgets(self):
        """Create all UI widgets"""
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True)

        self._create_header(main_frame)

        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        content_frame.columnconfigure(0, weight=0, minsize=200)
        content_frame.columnconfigure(1, weight=1)
        content_frame.rowconfigure(0, weight=1)

        self._create_sidebar(content_frame)
        self._create_content_area(content_frame)

    def _create_header(self, parent):
        """Create header with title and close button"""
        header_frame = ttk.Frame(parent, padding=(15, 12))
        header_frame.pack(fill="x")

        title_frame = ttk.Frame(header_frame)
        title_frame.pack(side="left", fill="x")

        ttk.Label(title_frame, text="Financial Reports",
                  font=("Segoe UI", 16, "bold"),
                  foreground=self.colors['dark']).pack(side="left")

        ttk.Button(header_frame, text="Close", command=self._go_back,
                   bootstyle="secondary-outline", width=10).pack(side="right")

        ttk.Separator(parent, orient="horizontal").pack(fill="x")

    def _create_sidebar(self, parent):
        """Create left sidebar with report navigation - improved UI"""
        sidebar_container = ttk.Frame(parent, padding=(0, 0, 15, 0))
        sidebar_container.grid(row=0, column=0, sticky="nsew")

        # Sidebar with subtle background
        sidebar_frame = ttk.Frame(sidebar_container)
        sidebar_frame.pack(fill="both", expand=True)

        # Header
        header_frame = ttk.Frame(sidebar_frame)
        header_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(header_frame, text="Reports",
                  font=("Segoe UI", 12, "bold"),
                  foreground=self.colors['dark']).pack(anchor="w")

        # Report type buttons with better visual hierarchy
        self.report_buttons = {}
        categories = get_report_categories()
        essential_reports = categories.get('essential', [])

        report_order = ['gst_return', 'profit_loss', 'trial_balance',
                        'detailed', 'audit_trail', 'chart_of_accounts']

        # Report descriptions for tooltips
        report_descriptions = {
            'gst_return': 'GST/VAT tax return summary',
            'profit_loss': 'Income vs expenses summary',
            'trial_balance': 'Debit/Credit balance check',
            'detailed': 'Transaction details by category',
            'audit_trail': 'Chronological transaction list',
            'chart_of_accounts': 'Category list with GST rates'
        }

        for report_id in report_order:
            report = next((r for r in essential_reports if r['id'] == report_id), None)
            if report:
                self._create_report_button(sidebar_frame, report, report_descriptions.get(report_id, ''))

        # Transaction date range indicator at bottom
        if self._transaction_date_range:
            min_date, max_date = self._transaction_date_range
            ttk.Separator(sidebar_frame, orient="horizontal").pack(fill="x", pady=(15, 10))

            range_frame = ttk.Frame(sidebar_frame)
            range_frame.pack(fill="x")

            ttk.Label(range_frame, text="Data Available:",
                      font=("Segoe UI", 8, "bold"),
                      foreground=self.colors['secondary']).pack(anchor="w")

            date_range_text = f"{self._format_date(min_date)} - {self._format_date(max_date)}"
            ttk.Label(range_frame, text=date_range_text,
                      font=("Segoe UI", 9),
                      foreground=self.colors['info']).pack(anchor="w")

    def _create_report_button(self, parent, report, description=""):
        """Create individual report button with improved styling"""
        report_id = report['id']

        # Button frame for better layout
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill="x", pady=3)

        btn = ttk.Button(btn_frame, text=report['name'],
                         command=lambda rid=report_id: self._on_report_selected(rid),
                         bootstyle="light", width=24)
        btn.pack(fill="x")

        # Store button reference
        self.report_buttons[report_id] = btn

        # Bind hover events for visual feedback
        def on_enter(e):
            if btn.cget('bootstyle') != 'primary':
                btn.configure(bootstyle="info-outline")

        def on_leave(e):
            if btn.cget('bootstyle') != 'primary':
                btn.configure(bootstyle="light")

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)

    def _create_content_area(self, parent):
        """Create main content area"""
        content_frame = ttk.Frame(parent)
        content_frame.grid(row=0, column=1, sticky="nsew")

        content_frame.columnconfigure(0, weight=1)
        content_frame.rowconfigure(2, weight=1)

        self._create_parameters_panel(content_frame)
        self._create_info_panel(content_frame)
        self._create_report_display(content_frame)

    def _create_parameters_panel(self, parent):
        """Create report parameters panel with improved layout"""
        params_frame = ttk.Frame(parent, padding=(0, 0, 0, 10))
        params_frame.grid(row=0, column=0, sticky="ew")

        # Title row
        title_row = ttk.Frame(params_frame)
        title_row.pack(fill="x")

        self.title_label = ttk.Label(title_row, text="Profit & Loss Report",
                                      font=("Segoe UI", 14, "bold"),
                                      foreground=self.colors['dark'])
        self.title_label.pack(side="left")

        # Action buttons on same row as title (right-aligned)
        btn_frame = ttk.Frame(title_row)
        btn_frame.pack(side="right")

        ttk.Button(btn_frame, text="Generate", command=self._generate_report,
                   bootstyle="primary", width=10).pack(side="left", padx=(0, 8))

        # Export dropdown with all options
        export_btn = ttk.Menubutton(btn_frame, text="Export \u25bc", bootstyle="success-outline", width=10)
        export_btn.pack(side="left")

        export_menu = tk.Menu(export_btn, tearoff=0)
        export_btn["menu"] = export_menu
        export_menu.add_command(label="Print / PDF", command=lambda: self._export_report('pdf'))
        export_menu.add_separator()
        export_menu.add_command(label="Export to Excel", command=lambda: self._export_report('excel'))
        export_menu.add_command(label="Export to CSV", command=lambda: self._export_report('csv'))

        # Controls row (period, account) - better visual grouping
        controls_frame = ttk.Frame(params_frame)
        controls_frame.pack(fill="x", pady=(12, 0))

        # Period selector group
        period_group = ttk.Labelframe(controls_frame, text="Period", padding=(8, 5))
        period_group.pack(side="left")

        period_inner = ttk.Frame(period_group)
        period_inner.pack(fill="x")

        # Default to "All Time" if we have transaction data, otherwise "This Month"
        default_period = "All Time" if self._transaction_date_range else "This Month"
        self.date_preset_var = tk.StringVar(value=default_period)
        date_presets = ["All Time", "This Month", "Last Month", "This Quarter", "Last Quarter",
                        "This Year", "Last Year", "YTD", "Custom"]

        self.date_combo = ttk.Combobox(period_inner, textvariable=self.date_preset_var,
                                       values=date_presets, state="readonly", width=14)
        self.date_combo.pack(side="left")
        self.date_combo.bind("<<ComboboxSelected>>", self._on_date_preset_changed)

        # Custom date fields (initially hidden)
        self.custom_date_frame = ttk.Frame(period_inner)

        ttk.Label(self.custom_date_frame, text="From:", font=("Segoe UI", 9)).pack(side="left", padx=(10, 3))

        self.date_from_var = tk.StringVar()
        self.date_from_entry = ttk.Entry(self.custom_date_frame, textvariable=self.date_from_var,
                                          width=12, font=("Segoe UI", 9))
        self.date_from_entry.pack(side="left")
        self.date_from_entry.bind("<FocusOut>", self._on_custom_date_changed)
        self.date_from_entry.bind("<Return>", self._on_custom_date_changed)

        # Date picker button for From
        self.from_picker_btn = ttk.Button(self.custom_date_frame, text="\U0001F4C5", width=3,
                                           bootstyle="secondary-outline",
                                           command=lambda: self._show_date_picker('from'))
        self.from_picker_btn.pack(side="left", padx=(2, 0))

        ttk.Label(self.custom_date_frame, text="To:", font=("Segoe UI", 9)).pack(side="left", padx=(10, 3))

        self.date_to_var = tk.StringVar()
        self.date_to_entry = ttk.Entry(self.custom_date_frame, textvariable=self.date_to_var,
                                        width=12, font=("Segoe UI", 9))
        self.date_to_entry.pack(side="left")
        self.date_to_entry.bind("<FocusOut>", self._on_custom_date_changed)
        self.date_to_entry.bind("<Return>", self._on_custom_date_changed)

        # Date picker button for To
        self.to_picker_btn = ttk.Button(self.custom_date_frame, text="\U0001F4C5", width=3,
                                         bootstyle="secondary-outline",
                                         command=lambda: self._show_date_picker('to'))
        self.to_picker_btn.pack(side="left", padx=(2, 0))

        # Account selector group
        account_group = ttk.Labelframe(controls_frame, text="Account", padding=(8, 5))
        account_group.pack(side="left", padx=(15, 0))

        self.account_var = tk.StringVar(value="All Accounts")
        self.account_combo = ttk.Combobox(account_group, textvariable=self.account_var,
                                          values=["All Accounts"], state="readonly", width=20)
        self.account_combo.pack(side="left")
        self.account_combo.bind("<<ComboboxSelected>>", self._on_account_changed)

        # Load accounts into combobox
        self._load_accounts()

        # Date range indicator label
        self.date_range_label = ttk.Label(controls_frame, text="",
                                           font=("Segoe UI", 9),
                                           foreground=self.colors['secondary'])
        self.date_range_label.pack(side="right", padx=(15, 0))

        # Initialize custom date fields if needed
        self._update_date_range_label()

    def _create_info_panel(self, parent):
        """Create info panel for report requirements and notes"""
        self.info_frame = ttk.Frame(parent)
        self.info_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        # This will be populated dynamically based on data validation
        self.info_label = ttk.Label(self.info_frame, text="", font=("Segoe UI", 9),
                                     foreground=self.colors['secondary'], wraplength=700)
        self.info_label.pack(anchor="w")

    def _create_report_display(self, parent):
        """Create report display area"""
        display_frame = ttk.Labelframe(parent, text="Report Output", padding=10)
        display_frame.grid(row=2, column=0, sticky="nsew")

        display_frame.columnconfigure(0, weight=1)
        display_frame.rowconfigure(0, weight=1)

        text_frame = ttk.Frame(display_frame)
        text_frame.grid(row=0, column=0, sticky="nsew")

        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)

        self.report_text = tk.Text(text_frame, wrap="none", font=("Consolas", 10),
                                   bg=self.colors['white'], fg=self.colors['text'],
                                   relief="flat", padx=15, pady=12, cursor="arrow")
        self.report_text.grid(row=0, column=0, sticky="nsew")

        v_scroll = ttk.Scrollbar(text_frame, orient="vertical", command=self.report_text.yview)
        v_scroll.grid(row=0, column=1, sticky="ns")

        h_scroll = ttk.Scrollbar(text_frame, orient="horizontal", command=self.report_text.xview)
        h_scroll.grid(row=1, column=0, sticky="ew")

        self.report_text.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        self._configure_text_tags()

    def _configure_text_tags(self):
        """Configure text styling tags"""
        self.report_text.tag_configure("title", font=("Segoe UI", 13, "bold"),
                                       foreground=self.colors['dark'], spacing3=5)
        self.report_text.tag_configure("header", font=("Segoe UI", 10),
                                       foreground=self.colors['text_muted'], spacing3=3)
        self.report_text.tag_configure("section", font=("Consolas", 11, "bold"),
                                       foreground=self.colors['dark'], spacing1=10, spacing3=3)
        self.report_text.tag_configure("column_header", font=("Consolas", 10, "bold"),
                                       foreground=self.colors['secondary'], underline=True)
        self.report_text.tag_configure("data", font=("Consolas", 10),
                                       foreground=self.colors['text'])
        self.report_text.tag_configure("total", font=("Consolas", 10, "bold"),
                                       foreground=self.colors['primary'], spacing1=3)
        self.report_text.tag_configure("grand_total", font=("Consolas", 11, "bold"),
                                       foreground=self.colors['dark'], spacing1=5)
        self.report_text.tag_configure("profit", font=("Consolas", 11, "bold"),
                                       foreground=self.colors['success'], spacing1=5)
        self.report_text.tag_configure("loss", font=("Consolas", 11, "bold"),
                                       foreground=self.colors['danger'], spacing1=5)
        self.report_text.tag_configure("separator", foreground=self.colors['border'])
        self.report_text.tag_configure("footer", font=("Segoe UI", 9),
                                       foreground=self.colors['text_muted'], spacing1=15)
        self.report_text.tag_configure("note", font=("Segoe UI", 9, "italic"),
                                       foreground=self.colors['warning'], spacing1=10)

    def _on_report_selected(self, report_id: str):
        """Handle report selection"""
        for rid, btn in self.report_buttons.items():
            btn.configure(bootstyle="primary" if rid == report_id else "light")
        self._load_report(report_id)

    def _load_report(self, report_id: str):
        """Load and display a report"""
        self.current_report_id = report_id

        for rid, btn in self.report_buttons.items():
            btn.configure(bootstyle="primary" if rid == report_id else "light")

        registry = get_report_registry()
        if report_id not in registry:
            return

        report_info = registry[report_id]
        self.title_label.configure(text=report_info['name'])
        self._generate_report()

    def _on_date_preset_changed(self, event=None):
        """Handle date preset change - show/hide custom date fields"""
        preset = self.date_preset_var.get()

        if preset == "Custom":
            # Show custom date fields
            self.custom_date_frame.pack(side="left", padx=(5, 0))

            # Initialize with current date range or transaction range
            if self._transaction_date_range:
                min_date, max_date = self._transaction_date_range
                self.date_from_var.set(self._format_date(min_date))
                self.date_to_var.set(self._format_date(max_date))
            else:
                today = datetime.now()
                first_of_month = today.replace(day=1)
                self.date_from_var.set(first_of_month.strftime('%d/%m/%Y'))
                self.date_to_var.set(today.strftime('%d/%m/%Y'))
        else:
            # Hide custom date fields
            self.custom_date_frame.pack_forget()

        self._update_date_range_label()
        self._generate_report()

    def _on_custom_date_changed(self, event=None):
        """Handle custom date entry changes"""
        # Validate and parse dates
        from_str = self.date_from_var.get().strip()
        to_str = self.date_to_var.get().strip()

        try:
            # Parse DD/MM/YYYY format
            if from_str:
                self._custom_date_from = datetime.strptime(from_str, '%d/%m/%Y').strftime('%Y-%m-%d')
            if to_str:
                self._custom_date_to = datetime.strptime(to_str, '%d/%m/%Y').strftime('%Y-%m-%d')

            self._update_date_range_label()
            self._generate_report()
        except ValueError:
            # Invalid date format - show error
            pass

    def _update_date_range_label(self):
        """Update the date range indicator label"""
        try:
            date_from, date_to = self._get_date_range()
            self.date_range_label.configure(
                text=f"Showing: {self._format_date(date_from)} - {self._format_date(date_to)}"
            )
        except Exception:
            self.date_range_label.configure(text="")

    def _show_date_picker(self, field: str):
        """Show calendar date picker popup"""
        try:
            from ttkbootstrap.dialogs import DatePickerDialog

            # Get current value
            if field == 'from':
                current = self.date_from_var.get()
            else:
                current = self.date_to_var.get()

            # Parse current date
            try:
                if current:
                    initial_date = datetime.strptime(current, '%d/%m/%Y')
                else:
                    initial_date = datetime.now()
            except ValueError:
                initial_date = datetime.now()

            # Show date picker dialog
            dialog = DatePickerDialog(
                parent=self.winfo_toplevel(),
                title=f"Select {'Start' if field == 'from' else 'End'} Date",
                firstweekday=0,  # Monday
                startdate=initial_date
            )

            selected_date = dialog.date_selected

            if selected_date:
                formatted = selected_date.strftime('%d/%m/%Y')
                if field == 'from':
                    self.date_from_var.set(formatted)
                else:
                    self.date_to_var.set(formatted)
                self._on_custom_date_changed()

        except ImportError:
            # Fallback: simple entry-based date selection
            messagebox.showinfo("Date Picker",
                               "Enter date in DD/MM/YYYY format\n(e.g., 01/04/2024)")

    def _detect_transaction_date_range(self):
        """Detect the date range of transactions in the database"""
        try:
            import sqlite3
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT MIN(date), MAX(date)
                FROM transactions
                WHERE date IS NOT NULL AND date != ''
            """)

            result = cursor.fetchone()
            conn.close()

            if result and result[0] and result[1]:
                self._transaction_date_range = (result[0], result[1])
            else:
                self._transaction_date_range = None

        except Exception as e:
            print(f"Error detecting transaction date range: {e}")
            self._transaction_date_range = None

    def _load_accounts(self):
        """Load bank accounts into the account combobox"""
        try:
            account_model = Account(self.db_path)
            accounts = account_model.get_all_accounts()

            # Build account list with "All Accounts" as first option
            account_names = ["All Accounts"]
            self._account_map = {"All Accounts": None}

            for account in accounts:
                # Display format: "Account Name (Account Number)" or just "Account Name"
                acc_name = account.get('name', 'Unknown')
                acc_number = account.get('account_number', '')
                acc_id = account.get('id')

                if acc_number:
                    display_name = f"{acc_name} ({acc_number})"
                else:
                    display_name = acc_name

                account_names.append(display_name)
                self._account_map[display_name] = acc_id

            # Update combobox values
            self.account_combo['values'] = account_names
            self.account_var.set("All Accounts")
            self._selected_account_id = None

        except Exception as e:
            print(f"Error loading accounts: {e}")
            # Keep default "All Accounts" only
            self.account_combo['values'] = ["All Accounts"]

    def _on_account_changed(self, event=None):
        """Handle account selection change"""
        selected = self.account_var.get()
        self._selected_account_id = self._account_map.get(selected)
        self._generate_report()

    def _generate_report(self):
        """Generate and display current report"""
        if not self.current_report_id:
            return

        try:
            date_from, date_to = self._get_date_range()
            self._current_date_from = date_from
            self._current_date_to = date_to

            # Get selected account_id (None means all accounts)
            account_id = self._selected_account_id

            self.current_report = create_report(
                self.current_report_id, self.db_path,
                date_from=date_from, date_to=date_to, account_id=account_id
            )

            results = self.current_report.generate()
            self._display_report(results)

        except Exception as e:
            self.report_text.configure(state="normal")
            self.report_text.delete("1.0", "end")
            self.report_text.insert("1.0", f"Error generating report:\n\n{str(e)}")
            self.report_text.configure(state="disabled")
            self.info_label.configure(text=f"Error: {str(e)}", foreground=self.colors['danger'])

    def _get_date_range(self):
        """Get date range based on preset"""
        preset = self.date_preset_var.get()
        today = datetime.now()

        if preset == "All Time":
            # Use transaction date range if available
            if self._transaction_date_range:
                return self._transaction_date_range
            else:
                # Fallback: 10 years back to today
                date_from = today.replace(year=today.year - 10, month=1, day=1)
                date_to = today
                return date_from.strftime('%Y-%m-%d'), date_to.strftime('%Y-%m-%d')

        elif preset == "Custom":
            # Use custom date entries
            if self._custom_date_from and self._custom_date_to:
                return self._custom_date_from, self._custom_date_to
            elif self._transaction_date_range:
                return self._transaction_date_range
            else:
                # Default to this month
                date_from = today.replace(day=1)
                if today.month == 12:
                    date_to = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
                else:
                    date_to = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
                return date_from.strftime('%Y-%m-%d'), date_to.strftime('%Y-%m-%d')

        elif preset == "This Month":
            date_from = today.replace(day=1)
            if today.month == 12:
                date_to = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                date_to = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

        elif preset == "Last Month":
            first_of_this = today.replace(day=1)
            date_to = first_of_this - timedelta(days=1)
            date_from = date_to.replace(day=1)

        elif preset == "This Quarter":
            quarter = (today.month - 1) // 3
            date_from = today.replace(month=quarter * 3 + 1, day=1)
            if quarter == 3:
                date_to = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                date_to = today.replace(month=(quarter + 1) * 3 + 1, day=1) - timedelta(days=1)

        elif preset == "Last Quarter":
            quarter = (today.month - 1) // 3
            if quarter == 0:
                date_from = today.replace(year=today.year - 1, month=10, day=1)
                date_to = today.replace(year=today.year - 1, month=12, day=31)
            else:
                date_from = today.replace(month=(quarter - 1) * 3 + 1, day=1)
                date_to = today.replace(month=quarter * 3 + 1, day=1) - timedelta(days=1)

        elif preset == "This Year":
            date_from = today.replace(month=1, day=1)
            date_to = today.replace(month=12, day=31)

        elif preset == "Last Year":
            date_from = today.replace(year=today.year - 1, month=1, day=1)
            date_to = today.replace(year=today.year - 1, month=12, day=31)

        elif preset == "YTD":
            date_from = today.replace(month=1, day=1)
            date_to = today

        else:
            # Default fallback
            date_from = today.replace(day=1)
            if today.month == 12:
                date_to = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                date_to = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

        return date_from.strftime('%Y-%m-%d'), date_to.strftime('%Y-%m-%d')

    def _display_report(self, results: dict):
        """Display formatted report"""
        self.report_text.configure(state="normal")
        self.report_text.delete("1.0", "end")

        if not results:
            self.report_text.insert("end", "No data available for the selected period.")
            self.report_text.configure(state="disabled")
            self.info_label.configure(text="No transactions found for the selected date range.",
                                       foreground=self.colors['warning'])
            return

        formatters = {
            'gst_return': self._format_gst_return,
            'profit_loss': self._format_profit_loss,
            'trial_balance': self._format_trial_balance,
            'detailed': self._format_detailed_report,
            'audit_trail': self._format_audit_trail,
            'chart_of_accounts': self._format_chart_of_accounts
        }

        formatter = formatters.get(self.current_report_id, self._format_generic)
        formatter(results)

        self.report_text.configure(state="disabled")

    def _format_date(self, date_str: str) -> str:
        """Format date from YYYY-MM-DD to DD/MM/YYYY"""
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            return dt.strftime('%d/%m/%Y')
        except:
            return date_str

    def _format_currency(self, amount: float, show_negative_brackets: bool = True) -> str:
        """Format currency with proper negative display"""
        if amount < 0 and show_negative_brackets:
            return f"({abs(amount):,.2f})"
        return f"{amount:,.2f}"

    def _validate_report_data(self, results: dict, report_type: str) -> list:
        """Validate report data and return list of issues/notes"""
        notes = []

        if report_type == 'profit_loss':
            income = results.get('income', [])
            expense = results.get('expense', [])

            if not income and not expense:
                notes.append("No income or expense transactions found for this period.")
            elif not income:
                notes.append("No income transactions found. Ensure income is categorized correctly.")
            elif not expense:
                notes.append("No expense transactions found. Ensure expenses are categorized correctly.")

            # Check for uncategorized
            for item in income:
                if not item.get('category_name') or item.get('category_name') == 'None':
                    notes.append("Some income transactions are uncategorized. Categorize them for accurate reporting.")
                    break

            for item in expense:
                if not item.get('category_name') or item.get('category_name') == 'None':
                    notes.append("Some expense transactions are uncategorized. Categorize them for accurate reporting.")
                    break

        return notes

    def _format_profit_loss(self, results: dict):
        """Format Profit & Loss Report matching reference PDF exactly"""
        header = results.get('header', {})

        # Validate data and show notes
        notes = self._validate_report_data(results, 'profit_loss')
        if notes:
            self.info_label.configure(text=" | ".join(notes), foreground=self.colors['warning'])
        else:
            self.info_label.configure(text="Report generated successfully.", foreground=self.colors['success'])

        # Get data
        title = header.get('title', 'Profit And Loss Report')
        account = header.get('account', '*** ALL ***')
        date_from = self._format_date(results.get('date_from', self._current_date_from))
        date_to = self._format_date(results.get('date_to', self._current_date_to))

        # Build report with fixed-width columns for proper alignment
        # Using tab stops for consistent spacing
        W = 90  # Total width

        # === HEADER ===
        self.report_text.insert("end", f"{title}\n", "title")
        self.report_text.insert("end", f"Account:  {account:<25}  From :   {date_from}\n", "header")
        self.report_text.insert("end", f"{'':35}  To :    {date_to}\n", "header")
        self.report_text.insert("end", "\n")

        # === COLUMN HEADERS ===
        self.report_text.insert("end", "=" * W + "\n", "separator")
        # Fixed column widths: Category(30), %(8), Nett Income(15), Nett Expense(15), GST Amount(15)
        hdr = f"{'Category':<30}  {'%':>5}  {'Nett Income':>14}  {'Nett Expense':>14}  {'GST Amount':>14}\n"
        self.report_text.insert("end", hdr, "column_header")
        self.report_text.insert("end", "=" * W + "\n", "separator")

        # === INCOME SECTION ===
        self.report_text.insert("end", "\nIncome\n", "section")

        income_items = results.get('income', [])
        income_total = results.get('income_total', 0)
        income_gst = results.get('income_gst_total', 0)

        if income_items:
            for item in income_items:
                cat = (item.get('category_name') or 'Uncategorized')[:28]
                pct = f"{int(item.get('percentage', 0))}%" if item.get('percentage', 0) > 0 else ""
                net = item.get('net_income', 0)
                gst = item.get('gst_amount', 0)
                row = f"    {cat:<28}  {pct:>5}  {net:>14,.2f}  {'':>14}  {gst:>14,.2f}\n"
                self.report_text.insert("end", row, "data")

        # Income Total row
        row = f"    {'Income Total':<28}  {'':>5}  {income_total:>14,.2f}  {'':>14}  {income_gst:>14,.2f}\n"
        self.report_text.insert("end", row, "total")

        # === EXPENSE SECTION ===
        self.report_text.insert("end", "\n\nExpense\n", "section")

        expense_items = results.get('expense', [])
        expense_total = results.get('expense_total', 0)
        expense_gst = results.get('expense_gst_total', 0)

        if expense_items:
            for item in expense_items:
                cat = (item.get('category_name') or 'Uncategorized')[:28]
                pct = f"{int(item.get('percentage', 0))}%"
                net = item.get('net_expense', 0)
                gst = item.get('gst_amount', 0)
                # GST shown in brackets for expenses
                gst_str = f"({gst:,.2f})" if gst > 0 else "0.00"
                row = f"    {cat:<28}  {pct:>5}  {'':>14}  {net:>14,.2f}  {gst_str:>14}\n"
                self.report_text.insert("end", row, "data")

        # Expense Total row
        exp_gst_str = f"({expense_gst:,.2f})" if expense_gst > 0 else "0.00"
        row = f"    {'Expense Total':<28}  {'':>5}  {'':>14}  {expense_total:>14,.2f}  {exp_gst_str:>14}\n"
        self.report_text.insert("end", row, "total")

        # === GRAND TOTAL ===
        self.report_text.insert("end", "\n\n")
        self.report_text.insert("end", "-" * W + "\n", "separator")

        grand_income = results.get('grand_total_income', income_total)
        grand_expense = results.get('grand_total_expense', expense_total)
        grand_gst = income_gst - expense_gst

        row = f"{'Grand Total:':<32}  {'':>5}  {grand_income:>14,.2f}  {grand_expense:>14,.2f}  {grand_gst:>14,.2f}\n"
        self.report_text.insert("end", row, "grand_total")
        self.report_text.insert("end", "-" * W + "\n", "separator")

        # === CASH PROFIT / (LOSS) ===
        cash_pl = results.get('cash_profit_loss', grand_income - grand_expense)
        pl_tag = "profit" if cash_pl >= 0 else "loss"

        self.report_text.insert("end", "\n")
        row = f"{'CASH PROFIT / (LOSS) :':<32}  {'':>5}  {cash_pl:>14,.2f}\n"
        self.report_text.insert("end", row, pl_tag)

        # === FOOTER ===
        self.report_text.insert("end", "\n\n\n")
        self.report_text.insert("end", "-" * W + "\n", "separator")
        printed = datetime.now().strftime('%d/%m/%Y')
        footer = f"{'Page 1 of 1':<45}{'Printed ' + printed:>45}\n"
        self.report_text.insert("end", footer, "footer")

    def _format_gst_return(self, results: dict):
        """Format GST Return Report"""
        summary = results.get('summary', {})
        boxes = summary.get('boxes', {})
        period = results.get('period', {})

        self.info_label.configure(text="GST Return based on NZ IR372 format.", foreground=self.colors['info'])

        self.report_text.insert("end", "GST Return Report\n", "title")
        self.report_text.insert("end", f"Period: {self._format_date(period.get('from', ''))} to {self._format_date(period.get('to', ''))}\n\n", "header")

        self.report_text.insert("end", "GOODS AND SERVICES TAX ON SALES AND INCOME\n", "section")
        self.report_text.insert("end", "-" * 70 + "\n", "separator")

        box_data = [
            ("Box 5", "Total sales and income (including GST)", boxes.get('box_5', 0)),
            ("Box 6", "Zero rated supplies", boxes.get('box_6', 0)),
            ("Box 7", "Subtract Box 6 from Box 5", boxes.get('box_7', 0)),
            ("Box 8", "GST on sales (Box 7 x 3/23)", boxes.get('box_8', 0)),
            ("Box 9", "Adjustments", boxes.get('box_9', 0)),
            ("Box 10", "Total GST collected", boxes.get('box_10', 0)),
        ]

        for box_num, desc, value in box_data:
            line = f"  {box_num:<8} {desc:<45} ${value:>12,.2f}\n"
            self.report_text.insert("end", line, "data")

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "GOODS AND SERVICES TAX ON PURCHASES AND EXPENSES\n", "section")
        self.report_text.insert("end", "-" * 70 + "\n", "separator")

        box_data = [
            ("Box 11", "Total purchases and expenses (including GST)", boxes.get('box_11', 0)),
            ("Box 12", "GST on purchases (Box 11 x 3/23)", boxes.get('box_12', 0)),
            ("Box 13", "Credit adjustments", boxes.get('box_13', 0)),
            ("Box 14", "Total GST credit", boxes.get('box_14', 0)),
        ]

        for box_num, desc, value in box_data:
            line = f"  {box_num:<8} {desc:<45} ${value:>12,.2f}\n"
            self.report_text.insert("end", line, "data")

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "GST RESULT\n", "section")
        self.report_text.insert("end", "=" * 70 + "\n", "separator")

        gst_amount = boxes.get('box_15', 0)
        gst_status = summary.get('summary', {}).get('gst_status', 'Net GST')

        line = f"  Box 15   {gst_status:<45} ${abs(gst_amount):>12,.2f}\n"
        tag = "profit" if gst_amount <= 0 else "loss"
        self.report_text.insert("end", line, tag)

        by_category = results.get('by_category', [])
        if by_category:
            self.report_text.insert("end", "\n\nGST BY CATEGORY\n", "section")
            self.report_text.insert("end", "-" * 70 + "\n", "separator")
            self.report_text.insert("end", f"  {'Category':<30} {'Type':<10} {'GST %':<8} {'Total GST':>15}\n", "column_header")
            self.report_text.insert("end", "-" * 70 + "\n", "separator")

            for cat in by_category:
                line = f"  {(cat['category_name'] or 'Uncategorized')[:28]:<30} {cat['type']:<10} {cat['gst_percentage']:>5.0f}%   ${cat['total_gst']:>12,.2f}\n"
                self.report_text.insert("end", line, "data")

        # Footer
        self.report_text.insert("end", "\n\n")
        self.report_text.insert("end", "-" * 70 + "\n", "separator")
        footer_line = f"{'Page 1 of 1':<35} {'Printed ' + datetime.now().strftime('%d/%m/%Y'):>34}\n"
        self.report_text.insert("end", footer_line, "footer")

    def _format_trial_balance(self, results: dict):
        """Format Trial Balance Report"""
        header = results.get('header', {})

        self.info_label.configure(text="Trial Balance shows debits and credits for the period.", foreground=self.colors['info'])

        self.report_text.insert("end", f"{header.get('title', 'Trial Balance')}\n", "title")
        self.report_text.insert("end", f"Account: {header.get('account', '*** ALL ***')}\n", "header")
        self.report_text.insert("end", f"Period: {self._format_date(results.get('date_from', ''))} to {self._format_date(results.get('date_to', ''))}\n\n", "header")

        self.report_text.insert("end", "=" * 80 + "\n", "separator")
        header_line = f"{'Account':<40} {'Debit':>18} {'Credit':>18}\n"
        self.report_text.insert("end", header_line, "column_header")
        self.report_text.insert("end", "=" * 80 + "\n", "separator")

        self.report_text.insert("end", "\nINCOME (Credits)\n", "section")
        self.report_text.insert("end", "-" * 80 + "\n", "separator")

        for item in results.get('income', []):
            cat_name = item.get('category_name', 'Uncategorized') or 'Uncategorized'
            line = f"  {cat_name[:38]:<38} {'':<18} {self._format_currency(item.get('net_income', 0)):>18}\n"
            self.report_text.insert("end", line, "data")

        income_total = results.get('income_total', 0)
        self.report_text.insert("end", f"  {'Income Total':<38} {'':<18} {self._format_currency(income_total):>18}\n", "total")

        self.report_text.insert("end", "\nEXPENSES (Debits)\n", "section")
        self.report_text.insert("end", "-" * 80 + "\n", "separator")

        for item in results.get('expense', []):
            cat_name = item.get('category_name', 'Uncategorized') or 'Uncategorized'
            line = f"  {cat_name[:38]:<38} {self._format_currency(item.get('net_expense', 0)):>18} {'':<18}\n"
            self.report_text.insert("end", line, "data")

        expense_total = results.get('expense_total', 0)
        self.report_text.insert("end", f"  {'Expense Total':<38} {self._format_currency(expense_total):>18} {'':<18}\n", "total")

        self.report_text.insert("end", "\n" + "=" * 80 + "\n", "separator")

        total_debits = results.get('total_debits', expense_total)
        total_credits = results.get('total_credits', income_total)

        self.report_text.insert("end", f"{'TOTALS':<40} {self._format_currency(total_debits):>18} {self._format_currency(total_credits):>18}\n", "grand_total")
        self.report_text.insert("end", "=" * 80 + "\n", "separator")

        is_balanced = results.get('is_balanced', abs(total_debits - total_credits) < 0.01)
        if is_balanced:
            self.report_text.insert("end", "\nTrial Balance is BALANCED\n", "profit")
        else:
            diff = total_debits - total_credits
            self.report_text.insert("end", f"\nTrial Balance is NOT BALANCED (Difference: ${diff:,.2f})\n", "loss")

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 80 + "\n", "separator")
        footer_line = f"{'Page 1 of 1':<40} {'Printed ' + datetime.now().strftime('%d/%m/%Y'):>39}\n"
        self.report_text.insert("end", footer_line, "footer")

    def _format_detailed_report(self, results: dict):
        """Format Detailed Transaction Report"""
        header = results.get('header', {})

        self.info_label.configure(text="Detailed report shows all transactions grouped by category.", foreground=self.colors['info'])

        self.report_text.insert("end", "Detailed Transaction Report\n", "title")
        self.report_text.insert("end", f"Account: {header.get('account', '*** ALL ***')}\n", "header")
        self.report_text.insert("end", f"Period: {self._format_date(header.get('date_from', self._current_date_from))} to {self._format_date(header.get('date_to', self._current_date_to))}\n\n", "header")

        grouped = results.get('grouped_transactions', {})
        grand_totals = results.get('grand_totals', {})

        col_header = f"{'Date':<12} {'Description':<30} {'Net Amount':>14} {'GST':>12} {'Gross':>14}\n"

        for trans_type, type_label in [('income', 'INCOME'), ('expense', 'EXPENSE')]:
            categories = grouped.get(trans_type, {})
            if not categories:
                continue

            self.report_text.insert("end", f"{type_label}\n", "section")
            self.report_text.insert("end", "=" * 85 + "\n", "separator")

            for category_name, transactions in categories.items():
                cat_display = category_name or 'Uncategorized'
                self.report_text.insert("end", f"\n  {cat_display}\n", "total")
                self.report_text.insert("end", "  " + "-" * 83 + "\n", "separator")
                self.report_text.insert("end", "  " + col_header, "column_header")
                self.report_text.insert("end", "  " + "-" * 83 + "\n", "separator")

                category_total = 0
                category_gst = 0

                for trans in transactions:
                    date = self._format_date(trans.get('date', ''))
                    desc = (trans.get('description', '') or '')[:28]
                    net = trans.get('net_amount', 0)
                    gst = trans.get('gst_amount', 0)
                    gross = trans.get('gross_amount', 0)

                    category_total += net
                    category_gst += gst

                    line = f"  {date:<12} {desc:<30} {self._format_currency(net):>14} {self._format_currency(gst):>12} {self._format_currency(gross):>14}\n"
                    self.report_text.insert("end", line, "data")

                gross_total = category_total + category_gst
                subtotal = f"  {'Subtotal':<42} {self._format_currency(category_total):>14} {self._format_currency(category_gst):>12} {self._format_currency(gross_total):>14}\n"
                self.report_text.insert("end", subtotal, "total")

            self.report_text.insert("end", "\n")

        self.report_text.insert("end", "=" * 85 + "\n", "separator")
        self.report_text.insert("end", "SUMMARY\n", "section")
        self.report_text.insert("end", "-" * 85 + "\n", "separator")

        total_income = grand_totals.get('total_income', 0)
        total_expense = grand_totals.get('total_expense', 0)
        total_gst = grand_totals.get('total_gst', 0)
        net_movement = grand_totals.get('net_movement', 0)

        self.report_text.insert("end", f"  {'Total Income':<40} {self._format_currency(total_income):>18}\n", "data")
        self.report_text.insert("end", f"  {'Total Expense':<40} {self._format_currency(total_expense):>18}\n", "data")
        self.report_text.insert("end", f"  {'Total GST':<40} {self._format_currency(total_gst):>18}\n", "data")
        self.report_text.insert("end", "-" * 85 + "\n", "separator")

        tag = "profit" if net_movement >= 0 else "loss"
        self.report_text.insert("end", f"  {'Net Movement':<40} {self._format_currency(net_movement):>18}\n", tag)

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 85 + "\n", "separator")
        footer_line = f"{'Page 1 of 1':<42} {'Printed ' + datetime.now().strftime('%d/%m/%Y'):>42}\n"
        self.report_text.insert("end", footer_line, "footer")

    def _format_audit_trail(self, results: dict):
        """Format Audit Trail / Transaction Report"""
        header = results.get('header', {})

        self.info_label.configure(text="Audit trail shows chronological transactions with running balance.", foreground=self.colors['info'])

        self.report_text.insert("end", "Transaction Report (Audit Trail)\n", "title")
        self.report_text.insert("end", f"Account: {header.get('account', '*** ALL ***')}\n", "header")
        self.report_text.insert("end", f"Period: {self._format_date(header.get('date_from', self._current_date_from))} to {self._format_date(header.get('date_to', self._current_date_to))}\n\n", "header")

        opening = results.get('opening_balance', 0)
        self.report_text.insert("end", f"Opening Balance: ${self._format_currency(opening)}\n\n", "total")

        self.report_text.insert("end", "=" * 100 + "\n", "separator")
        header_line = f"{'Date':<12} {'Reference':<25} {'Category':<18} {'Income':>12} {'Expense':>12} {'Balance':>15}\n"
        self.report_text.insert("end", header_line, "column_header")
        self.report_text.insert("end", "=" * 100 + "\n", "separator")

        transactions = results.get('transactions', [])
        for trans in transactions:
            date = self._format_date(trans.get('date', ''))
            ref = (trans.get('reference', '') or '')[:23]
            cat = (trans.get('category_name', '') or '')[:16]
            income = trans.get('income', 0)
            expense = trans.get('expense', 0)
            balance = trans.get('bank_balance', 0)

            income_str = self._format_currency(income) if income > 0 else ""
            expense_str = self._format_currency(expense) if expense > 0 else ""

            line = f"{date:<12} {ref:<25} {cat:<18} {income_str:>12} {expense_str:>12} {self._format_currency(balance):>15}\n"
            self.report_text.insert("end", line, "data")

        self.report_text.insert("end", "=" * 100 + "\n", "separator")

        totals = results.get('totals', {})
        total_income = totals.get('total_income', 0)
        total_expense = totals.get('total_expense', 0)
        ending = results.get('ending_balance', 0)

        self.report_text.insert("end", f"{'TOTALS':<55} {self._format_currency(total_income):>12} {self._format_currency(total_expense):>12} {self._format_currency(ending):>15}\n", "grand_total")
        self.report_text.insert("end", "=" * 100 + "\n", "separator")

        self.report_text.insert("end", f"\nEnding Balance: ${self._format_currency(ending)}\n", "total")
        net = total_income - total_expense
        tag = "profit" if net >= 0 else "loss"
        self.report_text.insert("end", f"Net Movement:   ${self._format_currency(net)}\n", tag)

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 100 + "\n", "separator")
        footer_line = f"{'Page 1 of 1':<50} {'Printed ' + datetime.now().strftime('%d/%m/%Y'):>49}\n"
        self.report_text.insert("end", footer_line, "footer")

    def _format_chart_of_accounts(self, results: dict):
        """Format Chart of Accounts Report"""
        company = results.get('company_name', 'Company')

        self.info_label.configure(text="Chart of Accounts shows all categories with their GST rates.", foreground=self.colors['info'])

        self.report_text.insert("end", f"{company} - Chart of Accounts\n", "title")
        self.report_text.insert("end", "Category List with GST Rates\n\n", "header")

        self.report_text.insert("end", "=" * 60 + "\n", "separator")
        header_line = f"{'Category Name':<45} {'GST Rate':>12}\n"
        self.report_text.insert("end", header_line, "column_header")
        self.report_text.insert("end", "=" * 60 + "\n", "separator")

        income_cats = results.get('income', [])
        if income_cats:
            self.report_text.insert("end", "\nINCOME CATEGORIES\n", "section")
            self.report_text.insert("end", "-" * 60 + "\n", "separator")

            for cat in income_cats:
                line = f"  {cat['name'][:43]:<43} {cat['gst_percentage']:>10.1f}%\n"
                self.report_text.insert("end", line, "data")

        expense_cats = results.get('expense', [])
        if expense_cats:
            self.report_text.insert("end", "\nEXPENSE CATEGORIES\n", "section")
            self.report_text.insert("end", "-" * 60 + "\n", "separator")

            for cat in expense_cats:
                line = f"  {cat['name'][:43]:<43} {cat['gst_percentage']:>10.1f}%\n"
                self.report_text.insert("end", line, "data")

        bs_cats = results.get('balance_sheet', [])
        if bs_cats:
            self.report_text.insert("end", "\nBALANCE SHEET CATEGORIES\n", "section")
            self.report_text.insert("end", "-" * 60 + "\n", "separator")

            for cat in bs_cats:
                line = f"  {cat['name'][:43]:<43} {cat['gst_percentage']:>10.1f}%\n"
                self.report_text.insert("end", line, "data")

        total = len(income_cats) + len(expense_cats) + len(bs_cats)
        self.report_text.insert("end", "\n" + "=" * 60 + "\n", "separator")
        self.report_text.insert("end", f"Total Categories: {total}\n", "total")

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 60 + "\n", "separator")
        footer_line = f"{'Page 1 of 1':<30} {'Printed ' + datetime.now().strftime('%d/%m/%Y'):>29}\n"
        self.report_text.insert("end", footer_line, "footer")

    def _format_generic(self, results: dict):
        """Format generic report"""
        self.info_label.configure(text="", foreground=self.colors['info'])
        self.report_text.insert("end", "Report Generated\n\n", "title")
        self.report_text.insert("end", str(results), "data")

    def _export_report(self, format: str):
        """Export current report"""
        if not self.current_report:
            messagebox.showwarning("Warning", "Please generate a report first.")
            return

        extensions = {'pdf': '.pdf', 'excel': '.xlsx', 'csv': '.csv'}
        filetypes = {
            'pdf': [("PDF files", "*.pdf")],
            'excel': [("Excel files", "*.xlsx")],
            'csv': [("CSV files", "*.csv")]
        }

        file_path = filedialog.asksaveasfilename(
            defaultextension=extensions[format],
            filetypes=filetypes[format]
        )

        if not file_path:
            return

        try:
            if format == 'pdf':
                # Use custom PDF export for professional formatting
                success = self._export_to_pdf_formatted(file_path)
            else:
                exporters = {
                    'excel': self.current_report.export_to_excel,
                    'csv': self.current_report.export_to_csv
                }
                success = exporters[format](file_path)

            if success:
                messagebox.showinfo("Success", f"Report exported to:\n{file_path}")
            else:
                messagebox.showerror("Error", "Failed to export report.")

        except Exception as e:
            messagebox.showerror("Error", f"Export failed: {str(e)}")

    def _export_to_pdf_formatted(self, file_path: str) -> bool:
        """Export report to PDF with professional formatting matching reference"""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.units import mm
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER

            results = self.current_report.results
            if not results:
                return False

            # Set up PDF document
            doc = SimpleDocTemplate(
                file_path,
                pagesize=A4,
                leftMargin=15*mm,
                rightMargin=15*mm,
                topMargin=15*mm,
                bottomMargin=20*mm
            )

            elements = []
            styles = getSampleStyleSheet()

            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=14,
                spaceAfter=6,
                alignment=TA_LEFT
            )
            header_style = ParagraphStyle(
                'CustomHeader',
                parent=styles['Normal'],
                fontSize=10,
                spaceAfter=3
            )
            footer_style = ParagraphStyle(
                'CustomFooter',
                parent=styles['Normal'],
                fontSize=9,
                textColor=colors.grey
            )

            # Route to specific formatter based on report type
            if self.current_report_id == 'profit_loss':
                elements = self._build_pdf_profit_loss(results, elements, title_style, header_style, styles)
            elif self.current_report_id == 'gst_return':
                elements = self._build_pdf_gst_return(results, elements, title_style, header_style, styles)
            elif self.current_report_id == 'trial_balance':
                elements = self._build_pdf_trial_balance(results, elements, title_style, header_style, styles)
            elif self.current_report_id == 'detailed':
                elements = self._build_pdf_detailed(results, elements, title_style, header_style, styles)
            elif self.current_report_id == 'audit_trail':
                elements = self._build_pdf_audit_trail(results, elements, title_style, header_style, styles)
            elif self.current_report_id == 'chart_of_accounts':
                elements = self._build_pdf_chart_of_accounts(results, elements, title_style, header_style, styles)
            else:
                elements.append(Paragraph("Report data not available for PDF export", styles['Normal']))

            # Add footer with page number and print date
            elements.append(Spacer(1, 20))
            footer_text = f"Page 1 of 1                                                                     Printed {datetime.now().strftime('%d/%m/%Y')}"
            elements.append(Paragraph(footer_text, footer_style))

            doc.build(elements)
            return True

        except ImportError:
            messagebox.showerror("Error", "ReportLab library not installed. Install with: pip install reportlab")
            return False
        except Exception as e:
            print(f"PDF export error: {e}")
            return False

    def _build_pdf_profit_loss(self, results, elements, title_style, header_style, styles):
        """Build Profit & Loss PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        header = results.get('header', {})

        # Title and header
        elements.append(Paragraph(header.get('title', 'Profit And Loss Report'), title_style))
        elements.append(Paragraph(f"Account: {header.get('account', '*** ALL ***')}", header_style))
        elements.append(Paragraph(f"From: {self._format_date(results.get('date_from', ''))}  To: {self._format_date(results.get('date_to', ''))}", header_style))
        elements.append(Spacer(1, 12))

        # Build table data
        data = [['Category', '%', 'Nett Income', 'Nett Expense', 'GST Amount']]

        # Income section header
        data.append(['Income', '', '', '', ''])

        income_items = results.get('income', [])
        for item in income_items:
            cat = item.get('category_name') or 'Uncategorized'
            pct = f"{int(item.get('percentage', 0))}%" if item.get('percentage', 0) > 0 else ""
            net = f"{item.get('net_income', 0):,.2f}"
            gst = f"{item.get('gst_amount', 0):,.2f}"
            data.append([f"  {cat}", pct, net, '', gst])

        # Income total
        income_total = results.get('income_total', 0)
        income_gst = results.get('income_gst_total', 0)
        data.append(['  Income Total', '', f"{income_total:,.2f}", '', f"{income_gst:,.2f}"])

        # Blank row
        data.append(['', '', '', '', ''])

        # Expense section header
        data.append(['Expense', '', '', '', ''])

        expense_items = results.get('expense', [])
        for item in expense_items:
            cat = item.get('category_name') or 'Uncategorized'
            pct = f"{int(item.get('percentage', 0))}%"
            net = f"{item.get('net_expense', 0):,.2f}"
            gst = item.get('gst_amount', 0)
            gst_str = f"({gst:,.2f})" if gst > 0 else "0.00"
            data.append([f"  {cat}", pct, '', net, gst_str])

        # Expense total
        expense_total = results.get('expense_total', 0)
        expense_gst = results.get('expense_gst_total', 0)
        exp_gst_str = f"({expense_gst:,.2f})" if expense_gst > 0 else "0.00"
        data.append(['  Expense Total', '', '', f"{expense_total:,.2f}", exp_gst_str])

        # Blank row
        data.append(['', '', '', '', ''])

        # Grand Total
        grand_income = results.get('grand_total_income', income_total)
        grand_expense = results.get('grand_total_expense', expense_total)
        grand_gst = income_gst - expense_gst
        data.append(['Grand Total:', '', f"{grand_income:,.2f}", f"{grand_expense:,.2f}", f"{grand_gst:,.2f}"])

        # Blank row
        data.append(['', '', '', '', ''])

        # Cash Profit/Loss
        cash_pl = results.get('cash_profit_loss', grand_income - grand_expense)
        data.append(['CASH PROFIT / (LOSS):', '', f"{cash_pl:,.2f}", '', ''])

        # Create table
        col_widths = [140, 40, 90, 90, 90]
        table = Table(data, colWidths=col_widths)

        # Style the table
        style = TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (1, 0), (-1, 0), 'RIGHT'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),

            # All data cells
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 1), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 3),

            # Section headers (Income, Expense) - bold
            ('FONTNAME', (0, 1), (0, 1), 'Helvetica-Bold'),
            ('FONTNAME', (0, len(income_items) + 4), (0, len(income_items) + 4), 'Helvetica-Bold'),

            # Total rows - bold
            ('FONTNAME', (0, len(income_items) + 2), (-1, len(income_items) + 2), 'Helvetica-Bold'),
            ('FONTNAME', (0, len(income_items) + len(expense_items) + 6), (-1, len(income_items) + len(expense_items) + 6), 'Helvetica-Bold'),

            # Grand Total row
            ('FONTNAME', (0, -3), (-1, -3), 'Helvetica-Bold'),
            ('LINEABOVE', (0, -3), (-1, -3), 1, colors.black),

            # Cash Profit/Loss row
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 10),

            # Grid lines
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            ('LINEBELOW', (0, -1), (-1, -1), 1, colors.black),
        ])
        table.setStyle(style)

        elements.append(table)
        return elements

    def _build_pdf_gst_return(self, results, elements, title_style, header_style, styles):
        """Build GST Return PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        summary = results.get('summary', {})
        boxes = summary.get('boxes', {})
        period = results.get('period', {})

        elements.append(Paragraph("GST Return Report", title_style))
        elements.append(Paragraph(f"Period: {self._format_date(period.get('from', ''))} to {self._format_date(period.get('to', ''))}", header_style))
        elements.append(Spacer(1, 12))

        # Build table data
        data = [
            ['GOODS AND SERVICES TAX ON SALES AND INCOME', ''],
            ['Box 5: Total sales and income (including GST)', f"${boxes.get('box_5', 0):,.2f}"],
            ['Box 6: Zero rated supplies', f"${boxes.get('box_6', 0):,.2f}"],
            ['Box 7: Subtract Box 6 from Box 5', f"${boxes.get('box_7', 0):,.2f}"],
            ['Box 8: GST on sales (Box 7 x 3/23)', f"${boxes.get('box_8', 0):,.2f}"],
            ['Box 9: Adjustments', f"${boxes.get('box_9', 0):,.2f}"],
            ['Box 10: Total GST collected', f"${boxes.get('box_10', 0):,.2f}"],
            ['', ''],
            ['GOODS AND SERVICES TAX ON PURCHASES AND EXPENSES', ''],
            ['Box 11: Total purchases and expenses (including GST)', f"${boxes.get('box_11', 0):,.2f}"],
            ['Box 12: GST on purchases (Box 11 x 3/23)', f"${boxes.get('box_12', 0):,.2f}"],
            ['Box 13: Credit adjustments', f"${boxes.get('box_13', 0):,.2f}"],
            ['Box 14: Total GST credit', f"${boxes.get('box_14', 0):,.2f}"],
            ['', ''],
            ['GST RESULT', ''],
            ['Box 15: Net GST', f"${abs(boxes.get('box_15', 0)):,.2f}"],
        ]

        table = Table(data, colWidths=[350, 100])
        style = TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 8), (0, 8), 'Helvetica-Bold'),
            ('FONTNAME', (0, 14), (0, 14), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ])
        table.setStyle(style)
        elements.append(table)
        return elements

    def _build_pdf_trial_balance(self, results, elements, title_style, header_style, styles):
        """Build Trial Balance PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        header = results.get('header', {})

        elements.append(Paragraph(header.get('title', 'Trial Balance'), title_style))
        elements.append(Paragraph(f"Account: {header.get('account', '*** ALL ***')}", header_style))
        elements.append(Paragraph(f"Period: {self._format_date(results.get('date_from', ''))} to {self._format_date(results.get('date_to', ''))}", header_style))
        elements.append(Spacer(1, 12))

        data = [['Account', 'Debit', 'Credit']]

        # Income
        data.append(['INCOME (Credits)', '', ''])
        for item in results.get('income', []):
            data.append([f"  {item.get('category_name', 'Uncategorized')}", '', f"{item.get('net_income', 0):,.2f}"])
        data.append(['  Income Total', '', f"{results.get('income_total', 0):,.2f}"])

        # Expenses
        data.append(['EXPENSES (Debits)', '', ''])
        for item in results.get('expense', []):
            data.append([f"  {item.get('category_name', 'Uncategorized')}", f"{item.get('net_expense', 0):,.2f}", ''])
        data.append(['  Expense Total', f"{results.get('expense_total', 0):,.2f}", ''])

        # Totals
        data.append(['TOTALS', f"{results.get('total_debits', results.get('expense_total', 0)):,.2f}", f"{results.get('total_credits', results.get('income_total', 0)):,.2f}"])

        table = Table(data, colWidths=[250, 100, 100])
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            ('LINEBELOW', (0, -1), (-1, -1), 1, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ])
        table.setStyle(style)
        elements.append(table)
        return elements

    def _build_pdf_detailed(self, results, elements, title_style, header_style, styles):
        """Build Detailed Report PDF content"""
        from reportlab.platypus import Paragraph, Spacer

        header = results.get('header', {})
        elements.append(Paragraph("Detailed Transaction Report", title_style))
        elements.append(Paragraph(f"Account: {header.get('account', '*** ALL ***')}", header_style))
        elements.append(Paragraph(f"Period: {self._format_date(header.get('date_from', self._current_date_from))} to {self._format_date(header.get('date_to', self._current_date_to))}", header_style))
        elements.append(Spacer(1, 12))

        grouped = results.get('grouped_transactions', {})
        grand_totals = results.get('grand_totals', {})

        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle

        for trans_type, type_label in [('income', 'INCOME'), ('expense', 'EXPENSE')]:
            categories = grouped.get(trans_type, {})
            if not categories:
                continue

            elements.append(Paragraph(type_label, styles['Heading3']))

            for category_name, transactions in categories.items():
                cat_display = category_name or 'Uncategorized'
                elements.append(Paragraph(f"  {cat_display}", styles['Normal']))

                data = [['Date', 'Description', 'Net Amount', 'GST', 'Gross']]
                cat_total = cat_gst = 0

                for trans in transactions:
                    data.append([
                        self._format_date(trans.get('date', '')),
                        (trans.get('description', '') or '')[:30],
                        f"{trans.get('net_amount', 0):,.2f}",
                        f"{trans.get('gst_amount', 0):,.2f}",
                        f"{trans.get('gross_amount', 0):,.2f}"
                    ])
                    cat_total += trans.get('net_amount', 0)
                    cat_gst += trans.get('gst_amount', 0)

                data.append(['Subtotal', '', f"{cat_total:,.2f}", f"{cat_gst:,.2f}", f"{cat_total + cat_gst:,.2f}"])

                table = Table(data, colWidths=[70, 150, 70, 60, 70])
                style = TableStyle([
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
                    ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.grey),
                    ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ])
                table.setStyle(style)
                elements.append(table)
                elements.append(Spacer(1, 8))

        # Summary
        elements.append(Spacer(1, 12))
        elements.append(Paragraph("SUMMARY", styles['Heading3']))
        summary_data = [
            ['Total Income', f"{grand_totals.get('total_income', 0):,.2f}"],
            ['Total Expense', f"{grand_totals.get('total_expense', 0):,.2f}"],
            ['Net Movement', f"{grand_totals.get('net_movement', 0):,.2f}"]
        ]
        summary_table = Table(summary_data, colWidths=[150, 100])
        summary_table.setStyle(TableStyle([
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        elements.append(summary_table)
        return elements

    def _build_pdf_audit_trail(self, results, elements, title_style, header_style, styles):
        """Build Audit Trail PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        header = results.get('header', {})
        elements.append(Paragraph("Transaction Report (Audit Trail)", title_style))
        elements.append(Paragraph(f"Account: {header.get('account', '*** ALL ***')}", header_style))
        elements.append(Paragraph(f"Period: {self._format_date(header.get('date_from', self._current_date_from))} to {self._format_date(header.get('date_to', self._current_date_to))}", header_style))
        elements.append(Spacer(1, 12))

        data = [['Date', 'Reference', 'Category', 'Income', 'Expense', 'Balance']]

        transactions = results.get('transactions', [])
        for trans in transactions:
            income = trans.get('income', 0)
            expense = trans.get('expense', 0)
            data.append([
                self._format_date(trans.get('date', '')),
                (trans.get('reference', '') or '')[:20],
                (trans.get('category_name', '') or '')[:15],
                f"{income:,.2f}" if income > 0 else '',
                f"{expense:,.2f}" if expense > 0 else '',
                f"{trans.get('bank_balance', 0):,.2f}"
            ])

        totals = results.get('totals', {})
        data.append(['TOTALS', '', '', f"{totals.get('total_income', 0):,.2f}", f"{totals.get('total_expense', 0):,.2f}", f"{results.get('ending_balance', 0):,.2f}"])

        table = Table(data, colWidths=[60, 100, 80, 70, 70, 80])
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (3, 0), (-1, -1), 'RIGHT'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            ('LINEABOVE', (0, -1), (-1, -1), 1, colors.black),
        ])
        table.setStyle(style)
        elements.append(table)
        return elements

    def _build_pdf_chart_of_accounts(self, results, elements, title_style, header_style, styles):
        """Build Chart of Accounts PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        company = results.get('company_name', 'Company')
        elements.append(Paragraph(f"{company} - Chart of Accounts", title_style))
        elements.append(Paragraph("Category List with GST Rates", header_style))
        elements.append(Spacer(1, 12))

        data = [['Category Name', 'GST Rate']]

        # Income categories
        income_cats = results.get('income', [])
        if income_cats:
            data.append(['INCOME CATEGORIES', ''])
            for cat in income_cats:
                data.append([f"  {cat['name']}", f"{cat['gst_percentage']:.1f}%"])

        # Expense categories
        expense_cats = results.get('expense', [])
        if expense_cats:
            data.append(['EXPENSE CATEGORIES', ''])
            for cat in expense_cats:
                data.append([f"  {cat['name']}", f"{cat['gst_percentage']:.1f}%"])

        # Balance sheet categories
        bs_cats = results.get('balance_sheet', [])
        if bs_cats:
            data.append(['BALANCE SHEET CATEGORIES', ''])
            for cat in bs_cats:
                data.append([f"  {cat['name']}", f"{cat['gst_percentage']:.1f}%"])

        total = len(income_cats) + len(expense_cats) + len(bs_cats)
        data.append(['', ''])
        data.append([f'Total Categories: {total}', ''])

        table = Table(data, colWidths=[350, 100])
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
        ])
        table.setStyle(style)
        elements.append(table)
        return elements

    def _go_back(self):
        """Return to previous screen"""
        if self.return_callback:
            self.return_callback()
        else:
            self.destroy()
