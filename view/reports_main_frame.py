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
from model.application_settings import SettingsManager
from model.reports import get_report_registry, create_report, get_report_categories
from model.account import Account
from utils.performance_logger import logger
from utils.chart_performance_optimizer import get_chart_optimizer
from utils.db_utils import get_db_connection
import threading
import sys
import logging
log = logging.getLogger(__name__)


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

        # Initialize performance optimizer for reports (creates indexes)
        self.chart_optimizer = get_chart_optimizer(self.db_path)
        self.chart_optimizer.ensure_chart_indexes()

        # Theme-aware colors
        try:
            from utils.theme_manager import get_theme_colors, is_dark_theme
            _tc = get_theme_colors()
            _dark = is_dark_theme()
        except Exception:
            _tc = {}
            _dark = False

        self.colors = {
            'primary': '#0d6efd',
            'success': '#198754',
            'info': '#0dcaf0',
            'warning': '#ffc107',
            'danger': '#8b0000',
            'dark': _tc.get('text', '#212529'),
            'secondary': _tc.get('text_secondary', '#6c757d'),
            'light': _tc.get('surface', '#f8f9fa'),
            'white': _tc.get('card', '#ffffff'),
            'text': _tc.get('text', '#2c3e50'),
            'text_muted': _tc.get('text_muted', '#6c757d'),
            'border': _tc.get('border', '#dee2e6'),
            'note_bg': '#fff3cd' if not _dark else '#3d3520',
            'note_border': '#ffc107',
            'canvas_bg': _tc.get('canvas_bg', '#e0e0e0'),
        }

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Detect transaction date range before creating widgets
        self._detect_transaction_date_range()

        self.create_widgets()
        self._load_report('gst_return')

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
                  font=("TkDefaultFont", 16, "bold")).pack(side="left")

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
                  font=("TkDefaultFont", 12, "bold")).pack(anchor="w")

        # Report type buttons with better visual hierarchy
        self.report_buttons = {}
        categories = get_report_categories()
        essential_reports = categories.get('essential', [])

        report_order = ['gst_return', 'profit_loss', 'trial_balance',
                        'detailed', 'audit_trail', 'chart_of_accounts',
                        'cash_flow']

        # Report descriptions for tooltips
        report_descriptions = {
            'gst_return': 'GST/VAT tax return summary',
            'profit_loss': 'Income vs expenses summary',
            'trial_balance': 'Debit/Credit balance check',
            'detailed': 'Transaction details by category',
            'audit_trail': 'Chronological transaction list',
            'chart_of_accounts': 'Category list with GST rates',
            'cash_flow': 'Cash inflows and outflows'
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
                      font=("TkDefaultFont", 8, "bold"),
                      foreground=self.colors['secondary']).pack(anchor="w")

            date_range_text = f"{self._format_date(min_date)} - {self._format_date(max_date)}"
            ttk.Label(range_frame, text=date_range_text,
                      font=("TkDefaultFont", 9),
                      foreground=self.colors['info']).pack(anchor="w")

    def _create_report_button(self, parent, report, description=""):
        """Create individual report button with description"""
        report_id = report['id']

        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill="x", pady=2)

        btn = ttk.Button(btn_frame, text=report['name'],
                         command=lambda rid=report_id: self._on_report_selected(rid),
                         bootstyle="light")
        btn.pack(fill="x")

        if description:
            ttk.Label(btn_frame, text=description,
                      font=("TkDefaultFont", 7),
                      foreground=self.colors['text_muted']).pack(anchor="w", padx=8)

        self.report_buttons[report_id] = btn
        btn._current_style = "light"

        def on_enter(e):
            if btn._current_style != 'primary':
                btn.configure(bootstyle="info-outline")

        def on_leave(e):
            if btn._current_style != 'primary':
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

        self.title_label = ttk.Label(title_row, text="GST Return Report",
                                     font=("TkDefaultFont", 14, "bold"))
        self.title_label.pack(side="left")

        # Action buttons on same row as title (right-aligned)
        btn_frame = ttk.Frame(title_row)
        btn_frame.pack(side="right")

        self.generate_btn = ttk.Button(btn_frame, text="Generate", command=self._generate_report,
                   bootstyle="primary", width=10)
        self.generate_btn.pack(side="left", padx=(0, 8))

        # Export dropdown with all options
        # Export dropdown - use regular Menu approach to avoid double arrow
        export_btn = ttk.Menubutton(btn_frame, text="Export", bootstyle="success-outline", width=8)
        export_btn.pack(side="left")

        export_menu = tk.Menu(export_btn, tearoff=0)
        export_btn.configure(menu=export_menu)
        export_menu.add_command(label="Print / PDF", command=lambda: self._export_report('pdf'))
        export_menu.add_separator()
        export_menu.add_command(label="Export to Excel", command=lambda: self._export_report('excel'))
        export_menu.add_command(label="Export to CSV", command=lambda: self._export_report('csv'))

        # Keyboard shortcuts for Generate/Export (bound to top-level, cleaned up on destroy)
        self._kb_bindings = []
        top = self.winfo_toplevel()
        for seq, cmd in [("<Control-g>", lambda e: self._generate_report()),
                         ("<F5>", lambda e: self._generate_report()),
                         ("<Control-e>", lambda e: self._export_report('pdf'))]:
            bid = top.bind(seq, cmd, add="+")
            self._kb_bindings.append((seq, bid))
        self.bind("<Destroy>", self._on_destroy_unbind, add="+")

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
        date_presets = ["All Time", "This FY", "Last FY", "This Month", "Last Month", "This Quarter", "Last Quarter",
                        "This Year", "Last Year", "YTD", "Custom"]

        self.date_combo = ttk.Combobox(period_inner, textvariable=self.date_preset_var,
                                       values=date_presets, state="readonly", width=14)
        self.date_combo.pack(side="left")
        self.date_combo.bind("<<ComboboxSelected>>", self._on_date_preset_changed)

        # Custom date fields (initially hidden)
        self.custom_date_frame = ttk.Frame(period_inner)

        ttk.Label(self.custom_date_frame, text="From:", font=("TkDefaultFont", 9)).pack(side="left", padx=(10, 3))

        self.date_from_var = tk.StringVar()
        self.date_from_entry = ttk.Entry(self.custom_date_frame, textvariable=self.date_from_var,
                                         width=12, font=("TkDefaultFont", 9))
        self.date_from_entry.pack(side="left")
        self.date_from_entry.bind("<FocusOut>", self._on_custom_date_changed)
        self.date_from_entry.bind("<Return>", self._on_custom_date_changed)

        # Date picker button for From
        self.from_picker_btn = ttk.Button(self.custom_date_frame, text="...", width=3,
                                          bootstyle="secondary-outline",
                                          command=lambda: self._show_date_picker('from'))
        self.from_picker_btn.pack(side="left", padx=(2, 0))

        ttk.Label(self.custom_date_frame, text="To:", font=("TkDefaultFont", 9)).pack(side="left", padx=(10, 3))

        self.date_to_var = tk.StringVar()
        self.date_to_entry = ttk.Entry(self.custom_date_frame, textvariable=self.date_to_var,
                                       width=12, font=("TkDefaultFont", 9))
        self.date_to_entry.pack(side="left")
        self.date_to_entry.bind("<FocusOut>", self._on_custom_date_changed)
        self.date_to_entry.bind("<Return>", self._on_custom_date_changed)

        # Date picker button for To
        self.to_picker_btn = ttk.Button(self.custom_date_frame, text="...", width=3,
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
                                          font=("TkDefaultFont", 9),
                                          foreground=self.colors['secondary'])
        self.date_range_label.pack(side="right", padx=(15, 0))

        # Initialize custom date fields if needed
        self._update_date_range_label()

    def _create_info_panel(self, parent):
        """Create info panel for report requirements and notes"""
        self.info_frame = ttk.Frame(parent)
        self.info_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        # This will be populated dynamically based on data validation
        self.info_label = ttk.Label(self.info_frame, text="", font=("TkDefaultFont", 9),
                                    foreground=self.colors['secondary'], wraplength=700)
        self.info_label.pack(anchor="w")

    def _create_report_display(self, parent):
        """Create report display area with PDF preview and text fallback"""
        display_frame = ttk.Labelframe(parent, text="Report Output", padding=10)
        display_frame.grid(row=2, column=0, sticky="nsew")

        display_frame.columnconfigure(0, weight=1)
        display_frame.rowconfigure(0, weight=1)

        # Container for both display modes (PDF canvas + text fallback)
        self._display_container = ttk.Frame(display_frame)
        self._display_container.grid(row=0, column=0, sticky="nsew")
        self._display_container.columnconfigure(0, weight=1)
        self._display_container.rowconfigure(0, weight=1)

        # --- PDF Preview Canvas (primary display) ---
        self._pdf_frame = ttk.Frame(self._display_container)
        self._pdf_frame.grid(row=0, column=0, sticky="nsew")
        self._pdf_frame.columnconfigure(0, weight=1)
        self._pdf_frame.rowconfigure(0, weight=1)

        self._pdf_canvas = tk.Canvas(self._pdf_frame, bg=self.colors['canvas_bg'], highlightthickness=0)
        self._pdf_canvas.grid(row=0, column=0, sticky="nsew")

        def _on_pdf_scroll(*args):
            self._pdf_canvas.yview(*args)
            self.after(10, self._render_visible_pdf_pages)

        pdf_v_scroll = ttk.Scrollbar(self._pdf_frame, orient="vertical",
                                      command=_on_pdf_scroll)
        pdf_v_scroll.grid(row=0, column=1, sticky="ns")
        self._pdf_canvas.configure(yscrollcommand=pdf_v_scroll.set)

        # Mousewheel scrolling
        self._pdf_canvas.bind("<MouseWheel>",
                              lambda e: self._pdf_canvas.yview_scroll(
                                  int(-1 * e.delta) if sys.platform == 'darwin'
                                  else int(-1 * (e.delta / 120)), "units"))
        self._pdf_canvas.bind("<Button-4>",
                              lambda e: self._pdf_canvas.yview_scroll(-3, "units"))
        self._pdf_canvas.bind("<Button-5>",
                              lambda e: self._pdf_canvas.yview_scroll(3, "units"))

        # Track page images to prevent garbage collection
        self._pdf_page_images = []
        self._pdf_page_cache = {}  # Lazy rendering cache: page_num -> PhotoImage
        self._pdf_doc_ref = None   # fitz document reference for lazy rendering
        self._pdf_page_positions = []  # (y_start, height) for each page
        self._pdf_render_zoom = 1.5
        self._pdf_canvas_width = 700
        self._pdf_available = False
        try:
            import fitz  # PyMuPDF
            self._pdf_available = True
        except ImportError:
            pass

        # --- Text Fallback (hidden by default when PDF is available) ---
        text_frame = ttk.Frame(self._display_container)
        self._text_frame = text_frame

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

        # Show PDF frame by default if available, text otherwise
        if not self._pdf_available:
            self._pdf_frame.grid_remove()
            self._text_frame.grid(row=0, column=0, sticky="nsew")

    def _configure_text_tags(self):
        """Configure text styling tags"""
        self.report_text.tag_configure("title", font=("TkDefaultFont", 13, "bold"),
                                       foreground=self.colors['dark'], spacing3=5)
        self.report_text.tag_configure("header", font=("TkDefaultFont", 10),
                                       foreground=self.colors['text_muted'], spacing3=3)
        self.report_text.tag_configure("section", font=("Consolas", 11, "bold"),
                                       foreground=self.colors['dark'],
                                       spacing1=10, spacing3=3)
        self.report_text.tag_configure("section_underline",
                                       font=("Consolas", 11, "bold underline"),
                                       foreground=self.colors['dark'],
                                       spacing1=8, spacing3=3)
        self.report_text.tag_configure("subtotal", font=("Consolas", 10, "bold"),
                                       foreground=self.colors['text'],
                                       spacing1=2)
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
        self.report_text.tag_configure("footer", font=("TkDefaultFont", 9),
                                       foreground=self.colors['text_muted'], spacing1=15)
        self.report_text.tag_configure("note", font=("TkDefaultFont", 9, "italic"),
                                       foreground=self.colors['warning'], spacing1=10)
        self.report_text.tag_configure("company", font=("TkDefaultFont", 12, "bold"),
                                       foreground=self.colors['dark'], spacing3=3)


    def _on_report_selected(self, report_id: str):
        """Handle report selection"""
        self._load_report(report_id)

    def _load_report(self, report_id: str):
        """Load and display a report"""
        self.current_report_id = report_id

        for rid, btn in self.report_buttons.items():
            style = "primary" if rid == report_id else "light"
            btn.configure(bootstyle=style)
            btn._current_style = style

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
                self.date_from_var.set(SettingsManager().format_date(first_of_month))
                self.date_to_var.set(SettingsManager().format_date(today))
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

        _display_fmt = SettingsManager().get_date_format()
        from_valid = True
        to_valid = True

        try:
            if from_str:
                self._custom_date_from = datetime.strptime(from_str, _display_fmt).strftime('%Y-%m-%d')
        except ValueError:
            from_valid = False

        try:
            if to_str:
                self._custom_date_to = datetime.strptime(to_str, _display_fmt).strftime('%Y-%m-%d')
        except ValueError:
            to_valid = False

        # Visual feedback on entries
        self.date_from_entry.configure(bootstyle="danger" if not from_valid else "default")
        self.date_to_entry.configure(bootstyle="danger" if not to_valid else "default")

        if from_valid and to_valid:
            self._update_date_range_label()
            self._generate_report()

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
                from model.application_settings import SettingsManager
                fmt_map = {'DD/MM/YYYY': '%d/%m/%Y', 'MM/DD/YYYY': '%m/%d/%Y',
                           'YYYY-MM-DD': '%Y-%m-%d', 'DD-MM-YYYY': '%d-%m-%Y'}
                date_fmt = fmt_map.get(SettingsManager().get('date_format', 'DD/MM/YYYY'), '%d/%m/%Y')
            except Exception:
                date_fmt = '%d/%m/%Y'
            try:
                if current:
                    initial_date = datetime.strptime(current, date_fmt)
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
                formatted = SettingsManager().format_date(selected_date)
                if field == 'from':
                    self.date_from_var.set(formatted)
                else:
                    self.date_to_var.set(formatted)
                self._on_custom_date_changed()

        except ImportError:
            # Fallback: simple entry-based date selection
            try:
                display_fmt = SettingsManager().get('date_format', 'DD/MM/YYYY')
            except Exception:
                display_fmt = 'DD/MM/YYYY'
            messagebox.showinfo("Date Picker",
                                f"Enter date in {display_fmt} format\n(e.g., 01/04/2024)")

    def _detect_transaction_date_range(self):
        """Detect the date range of transactions in the database"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("""
                    SELECT MIN(date), MAX(date)
                    FROM transactions
                    WHERE date IS NOT NULL AND date != ''
                """)

                result = cursor.fetchone()

            if result and result[0] and result[1]:
                self._transaction_date_range = (result[0], result[1])
            else:
                self._transaction_date_range = None

        except Exception as e:
            log.error(f"Error detecting transaction date range: {e}")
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
            log.error(f"Error loading accounts: {e}")
            # Keep default "All Accounts" only
            self.account_combo['values'] = ["All Accounts"]

    def _on_account_changed(self, event=None):
        """Handle account selection change"""
        selected = self.account_var.get()
        self._selected_account_id = self._account_map.get(selected)
        self._generate_report()

    def _on_destroy_unbind(self, event=None):
        """Remove keyboard bindings when frame is destroyed"""
        if event and event.widget is not self:
            return
        try:
            top = self.winfo_toplevel()
            for seq, bid in getattr(self, '_kb_bindings', []):
                top.unbind(seq, bid)
        except Exception:
            pass

    def _generate_report(self):
        """Generate and display current report in a background thread"""
        if not self.current_report_id:
            return

        # Disable Generate button and show loading state
        self.generate_btn.configure(text="Generating...", state="disabled")

        # Capture parameters on the main thread before spawning background work
        date_from, date_to = self._get_date_range()
        self._current_date_from = date_from
        self._current_date_to = date_to
        account_id = self._selected_account_id
        report_id = self.current_report_id
        db_path = self.db_path

        def _background_generate():
            """Run heavy report generation off the main thread"""
            import time
            report_start_time = time.time()
            try:
                logger.import_logger.info(
                    f"Generating report: {report_id} | "
                    f"Date range: {date_from} to {date_to} | "
                    f"Account: {account_id or 'All'}"
                )

                report = create_report(
                    report_id, db_path,
                    date_from=date_from, date_to=date_to, account_id=account_id
                )

                results = report.generate()
                if results and not report.results:
                    report.results = results

                report_duration = time.time() - report_start_time
                logger.performance_logger.info(
                    f"Report generated: {report_id} in {report_duration:.2f}s"
                )

                # Schedule UI update on the main thread
                self.after(0, lambda: self._on_report_generated(report, results))

            except Exception as e:
                report_duration = time.time() - report_start_time
                logger.log_error(
                    e,
                    context="generate_report",
                    report_id=report_id,
                    date_from=date_from,
                    date_to=date_to,
                    account_id=account_id,
                    duration=report_duration
                )
                # Schedule error display on the main thread
                self.after(0, lambda: self._on_report_error(e))

        thread = threading.Thread(target=_background_generate, daemon=True)
        thread.start()

    def _on_report_generated(self, report, results):
        """Handle successful report generation (called on main thread)"""
        if not self.winfo_exists():
            return
        self.current_report = report
        self._display_report(results)
        self.generate_btn.configure(text="Generate", state="normal")

    def _on_report_error(self, error):
        """Handle report generation error (called on main thread)"""
        if not self.winfo_exists():
            return
        self.generate_btn.configure(text="Generate", state="normal")

        self.report_text.configure(state="normal")
        self.report_text.delete("1.0", "end")

        error_msg = f"Error generating report:\n\n{str(error)}"
        if hasattr(self, 'chart_optimizer'):
            log_file = self.chart_optimizer.db_path.replace('.db', '') + '/logs/errors.log'
            error_msg += f"\n\nCheck log file for details:\n{log_file}"

        self.report_text.insert("1.0", error_msg)
        self.report_text.configure(state="disabled")
        self.info_label.configure(text=f"Error: {str(error)}", foreground=self.colors['danger'])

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

        elif preset in ("This FY", "This Year"):
            from model.application_settings import SettingsManager
            return SettingsManager().get_financial_year_dates(today)

        elif preset in ("Last FY", "Last Year"):
            from model.application_settings import SettingsManager
            # Date in previous FY
            fy_start_m = SettingsManager().get_financial_year_start_month()
            start_str, _ = SettingsManager().get_financial_year_dates(today)
            prev_fy_date = datetime.strptime(start_str, '%Y-%m-%d') - timedelta(days=1)
            return SettingsManager().get_financial_year_dates(prev_fy_date)

        elif preset == "YTD":
            from model.application_settings import SettingsManager
            start_str, _ = SettingsManager().get_financial_year_dates(today)
            return start_str, today.strftime('%Y-%m-%d')

        else:
            # Default fallback
            date_from = today.replace(day=1)
            if today.month == 12:
                date_to = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                date_to = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

        return date_from.strftime('%Y-%m-%d'), date_to.strftime('%Y-%m-%d')

    def _display_report(self, results: dict):
        """Display formatted report — PDF preview if available, text fallback otherwise"""
        if not results or (isinstance(results, dict) and 'error' in results):
            self._show_text_fallback()
            self.report_text.configure(state="normal")
            self.report_text.delete("1.0", "end")
            error_msg = results.get('error', '') if isinstance(results, dict) else ''
            if error_msg:
                self.report_text.insert("end", f"Error generating report:\n\n{error_msg}")
                self.info_label.configure(text=f"Report generation failed: {error_msg[:100]}",
                                          foreground=self.colors['danger'])
            else:
                self.report_text.insert("end", "No data available for the selected period.")
                self.info_label.configure(text="No transactions found for the selected date range.",
                                          foreground=self.colors['warning'])
            self.report_text.configure(state="disabled")
            return

        # Try PDF preview first (industry standard — identical to export)
        if self._pdf_available:
            try:
                if self._render_pdf_preview(results):
                    return  # PDF preview successful
            except Exception as e:
                import traceback
                log.warning(f"PDF preview failed, falling back to text: {e}")
                log.warning(traceback.format_exc())

        # Fallback to text display
        self._show_text_fallback()
        self.report_text.configure(state="normal")
        self.report_text.delete("1.0", "end")

        formatters = {
            'gst_return': self._format_gst_return,
            'profit_loss': self._format_profit_loss,
            'trial_balance': self._format_trial_balance,
            'detailed': self._format_detailed_report,
            'audit_trail': self._format_audit_trail,
            'chart_of_accounts': self._format_chart_of_accounts,
            'cash_flow': self._format_cash_flow
        }

        formatter = formatters.get(self.current_report_id, self._format_generic)
        formatter(results)

        self.report_text.configure(state="disabled")

    def _show_pdf_preview(self):
        """Switch display to PDF preview mode"""
        self._text_frame.grid_remove()
        self._pdf_frame.grid(row=0, column=0, sticky="nsew")

    def _show_text_fallback(self):
        """Switch display to text fallback mode"""
        self._pdf_frame.grid_remove()
        self._text_frame.grid(row=0, column=0, sticky="nsew")

    def _render_pdf_preview(self, results: dict) -> bool:
        """Generate PDF in memory and render as image preview in the canvas.

        Returns True on success, False if fallback should be used.
        """
        import io
        import fitz  # PyMuPDF
        from PIL import Image, ImageTk
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_LEFT

        # Generate PDF to memory buffer
        pdf_buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            pdf_buffer,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=20 * mm
        )

        elements = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'CustomTitle', parent=styles['Heading1'],
            fontSize=14, spaceAfter=6, alignment=TA_LEFT
        )
        header_style = ParagraphStyle(
            'CustomHeader', parent=styles['Normal'],
            fontSize=10, spaceAfter=3
        )

        # Route to the same PDF builders used for export
        builders = {
            'profit_loss': self._build_pdf_profit_loss,
            'gst_return': self._build_pdf_gst_return,
            'trial_balance': self._build_pdf_trial_balance,
            'detailed': self._build_pdf_detailed,
            'audit_trail': self._build_pdf_audit_trail,
            'chart_of_accounts': self._build_pdf_chart_of_accounts,
            'cash_flow': self._build_pdf_cash_flow,
        }

        builder = builders.get(self.current_report_id)
        if not builder:
            return False

        elements = builder(results, elements, title_style, header_style, styles)

        NumberedCanvas = self._create_numbered_canvas()
        doc.build(elements, canvasmaker=NumberedCanvas)

        # Render PDF pages lazily - only render visible pages on scroll
        pdf_buffer.seek(0)
        pdf_bytes = pdf_buffer.read()
        pdf_buffer.close()
        del elements  # Release reportlab objects

        # Close previous document if any
        if self._pdf_doc_ref:
            try:
                self._pdf_doc_ref.close()
            except Exception:
                pass

        pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        self._pdf_doc_ref = pdf_doc
        self._pdf_page_cache.clear()
        self._pdf_page_images.clear()
        self._pdf_canvas.delete("all")

        # Calculate scale to fit canvas width (DPI-aware)
        canvas_width = self._pdf_canvas.winfo_width()
        if canvas_width < 100:
            canvas_width = 700  # Default before layout
        self._pdf_canvas_width = canvas_width
        self._pdf_render_zoom = 1.5

        # Pre-calculate page positions without rendering pixels
        y_offset = 10  # Top padding
        page_gap = 15
        self._pdf_page_positions = []
        mat = fitz.Matrix(self._pdf_render_zoom, self._pdf_render_zoom)
        target_width = max(canvas_width - 40, 400)

        for page_num in range(len(pdf_doc)):
            page = pdf_doc[page_num]
            # Get page dimensions at zoom without full pixel render
            rect = page.rect
            w = rect.width * self._pdf_render_zoom
            h = rect.height * self._pdf_render_zoom
            # Account for fit-to-width scaling
            if w > target_width:
                ratio = target_width / w
                h = int(h * ratio)
                w = target_width
            else:
                w = int(w)
                h = int(h)

            self._pdf_page_positions.append((y_offset, w, h))

            # Draw placeholder shadow and background
            x_center = max(canvas_width // 2, w // 2 + 20)
            self._pdf_canvas.create_rectangle(
                x_center - w // 2 + 3, y_offset + 3,
                x_center + w // 2 + 3, y_offset + h + 3,
                fill="#cccccc", outline="", tags=f"shadow_{page_num}"
            )
            self._pdf_canvas.create_rectangle(
                x_center - w // 2, y_offset,
                x_center + w // 2, y_offset + h,
                fill="white", outline="#999999", tags=f"bg_{page_num}"
            )

            y_offset += h + page_gap

        # Set scroll region
        self._pdf_canvas.configure(scrollregion=(0, 0, canvas_width, y_offset + 20))

        # Bind scroll events for lazy rendering
        self._pdf_canvas.bind("<Configure>", lambda e: self._render_visible_pdf_pages())
        # Override mousewheel to also trigger lazy render
        self._pdf_canvas.bind("<MouseWheel>",
                              lambda e: (self._pdf_canvas.yview_scroll(
                                  int(-1 * e.delta) if sys.platform == 'darwin'
                                  else int(-1 * (e.delta / 120)), "units"),
                                  self.after(10, self._render_visible_pdf_pages)))
        self._pdf_canvas.bind("<Button-4>",
                              lambda e: (self._pdf_canvas.yview_scroll(-3, "units"),
                                         self.after(10, self._render_visible_pdf_pages)))
        self._pdf_canvas.bind("<Button-5>",
                              lambda e: (self._pdf_canvas.yview_scroll(3, "units"),
                                         self.after(10, self._render_visible_pdf_pages)))

        # Render initially visible pages
        self.after(50, self._render_visible_pdf_pages)

        # Show PDF frame
        self._show_pdf_preview()
        return True

    def _render_visible_pdf_pages(self):
        """Lazily render only the PDF pages currently visible in the canvas viewport."""
        if not self._pdf_doc_ref or not self._pdf_page_positions:
            return

        try:
            import fitz
            from PIL import Image, ImageTk
        except ImportError:
            return

        # Determine visible Y range from scroll position
        canvas_height = self._pdf_canvas.winfo_height()
        if canvas_height < 10:
            canvas_height = 600
        scroll_region = self._pdf_canvas.cget("scrollregion")
        if not scroll_region:
            return
        sr_parts = scroll_region.split()
        total_height = float(sr_parts[3]) if len(sr_parts) >= 4 else 1

        yview = self._pdf_canvas.yview()
        visible_top = yview[0] * total_height
        visible_bottom = yview[1] * total_height

        # Add a buffer of one page height above/below for smoother scrolling
        buffer = canvas_height * 0.5
        render_top = visible_top - buffer
        render_bottom = visible_bottom + buffer

        canvas_width = self._pdf_canvas_width
        target_width = max(canvas_width - 40, 400)
        mat = fitz.Matrix(self._pdf_render_zoom, self._pdf_render_zoom)

        for page_num, (y_start, w, h) in enumerate(self._pdf_page_positions):
            page_bottom = y_start + h

            # Check if page is in the visible+buffer range
            if page_bottom < render_top or y_start > render_bottom:
                continue

            # Skip already rendered pages
            if page_num in self._pdf_page_cache:
                continue

            # Render this page
            page = self._pdf_doc_ref[page_num]
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Scale to fit canvas width
            if img.width > target_width:
                ratio = target_width / img.width
                new_height = int(img.height * ratio)
                img = img.resize((target_width, new_height), Image.LANCZOS)

            photo = ImageTk.PhotoImage(img)
            self._pdf_page_images.append(photo)  # Prevent GC
            self._pdf_page_cache[page_num] = photo

            # Place page image on canvas
            x_center = max(canvas_width // 2, w // 2 + 20)
            self._pdf_canvas.create_image(x_center, y_start, anchor="n", image=photo,
                                          tags=f"page_{page_num}")

    def _format_date(self, date_str: str) -> str:
        """Format date from YYYY-MM-DD to admin-configured display format"""
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            return SettingsManager().format_date(dt)
        except Exception:
            return date_str

    def _format_currency(self, amount: float, show_negative_brackets: bool = True) -> str:
        """Format currency with proper negative display"""
        if amount < 0 and show_negative_brackets:
            return f"({abs(amount):,.2f})"
        return f"{amount:,.2f}"

    def _fmt_amount(self, value, show_brackets=True):
        """Unified currency formatting for preview and PDF alignment.
        No $ prefix, brackets for negatives."""
        if value is None:
            value = 0
        return self._format_currency(float(value), show_brackets)

    def _estimate_page_count(self, line_count):
        """Estimate page count based on line count (approx 50 lines per page)"""
        if line_count <= 0:
            return 1
        return max(1, (line_count + 49) // 50)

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
        """Format Profit & Loss Report with clean, professional layout using tabs"""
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

        # Configure tab stops for perfect alignment (in pixels)
        # Category(0), %(250), Nett Income(320), Nett Expense(420), GST Amount(520)
        self.report_text.configure(tabs=('250', '330', '440', '550'))

        # === HEADER ===
        self.report_text.insert("end", f"{title}\n", "title")
        self.report_text.insert("end", f"Account: {account}\n", "header")
        self.report_text.insert("end", f"Period:  {date_from} to {date_to}\n", "header")
        self.report_text.insert("end", "\n")

        # === COLUMN HEADERS ===
        self.report_text.insert("end", "Category\t%\tNett Income\tNett Expense\tGST Amount\n", "column_header")
        self.report_text.insert("end", "-" * 80 + "\n", "separator")

        # === INCOME SECTION ===
        self.report_text.insert("end", "\nINCOME\n", "section")

        income_items = results.get('income', [])
        income_total = results.get('income_total', 0)
        income_gst = results.get('income_gst_total', 0)

        if income_items:
            for item in income_items:
                cat = (item.get('category_name') or 'Uncategorized')[:30]
                pct = f"{item.get('percentage', 0):.1f}%" if item.get('percentage', 0) > 0 else ""
                net = self._fmt_amount(item.get('net_income', 0))
                gst = self._fmt_amount(item.get('gst_amount', 0))
                row = f"  {cat}\t{pct}\t{net}\t\t{gst}\n"
                self.report_text.insert("end", row, "data")

        # Income Total row
        self.report_text.insert("end", f"  {'─' * 76}\n", "separator")
        row = f"  Income Total\t\t{self._fmt_amount(income_total)}\t\t{self._fmt_amount(income_gst)}\n"
        self.report_text.insert("end", row, "total")

        # === EXPENSE SECTION ===
        self.report_text.insert("end", "\nEXPENSE\n", "section")

        expense_items = results.get('expense', [])
        expense_total = results.get('expense_total', 0)
        expense_gst = results.get('expense_gst_total', 0)

        if expense_items:
            for item in expense_items:
                cat = (item.get('category_name') or 'Uncategorized')[:30]
                pct = f"{item.get('percentage', 0):.1f}%"
                net = self._fmt_amount(item.get('net_expense', 0))
                gst = item.get('gst_amount', 0)
                gst_str = f"({gst:,.2f})" if gst > 0 else "0.00"
                row = f"  {cat}\t{pct}\t\t{net}\t{gst_str}\n"
                self.report_text.insert("end", row, "data")

        # Expense Total row
        exp_gst_str = f"({expense_gst:,.2f})" if expense_gst > 0 else "0.00"
        self.report_text.insert("end", f"  {'─' * 76}\n", "separator")
        row = f"  Expense Total\t\t\t{self._fmt_amount(expense_total)}\t{exp_gst_str}\n"
        self.report_text.insert("end", row, "total")

        # === GRAND TOTAL ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "=" * 80 + "\n", "separator")

        grand_income = results.get('grand_total_income', income_total)
        grand_expense = results.get('grand_total_expense', expense_total)
        grand_gst = results.get('grand_total_gst', income_gst - expense_gst)

        row = f"Grand Total:\t\t{self._fmt_amount(grand_income)}\t{self._fmt_amount(grand_expense)}\t{self._fmt_amount(grand_gst)}\n"
        self.report_text.insert("end", row, "grand_total")
        self.report_text.insert("end", "=" * 80 + "\n", "separator")

        # === CASH PROFIT / LOSS ===
        cash_pl = results.get('cash_profit_loss', grand_income - grand_expense)
        pl_tag = "profit" if cash_pl >= 0 else "loss"

        self.report_text.insert("end", "\n")
        row = f"CASH PROFIT / (LOSS):\t\t{self._fmt_amount(cash_pl)}\n"
        self.report_text.insert("end", row, pl_tag)

        # === FOOTER ===
        self.report_text.insert("end", "\n\n")
        self.report_text.insert("end", "-" * 80 + "\n", "separator")
        printed = SettingsManager().format_date(datetime.now())
        line_count = len(income_items) + len(expense_items) + 15
        pages = self._estimate_page_count(line_count)
        self.report_text.insert("end", f"Page 1 of {pages}\t\t\t\tPrinted: {printed}\n", "footer")

    def _format_gst_return(self, results: dict):
        """Format GST Return Report matching NZ IR372 format exactly"""
        summary = results.get('summary', {})
        boxes = summary.get('boxes', {})
        period = results.get('period', {})
        company = results.get('company_info', {})
        account = results.get('account_display', '*** ALL ***')

        self.info_label.configure(
            text="GST Return based on NZ IR372 format.",
            foreground=self.colors['info']
        )

        # Configure tabs for Page 1 summary (label | box-num | value)
        self.report_text.configure(tabs=('280', '330', '420'))

        # === PAGE 1 HEADER - matches reference image layout ===
        self.report_text.insert("end", "GST Return\n", "title")
        self.report_text.insert("end", "\n")

        company_name = company.get('company_name', 'Company Name')
        gst_number   = company.get('gst_number', '')
        gst_basis    = company.get('gst_basis', 'Payments')

        self.report_text.insert("end", f"{company_name}\n", "company")
        self.report_text.insert("end", f"Account: {account}\n", "header")

        date_from = self._format_date(period.get('from', ''))
        date_to   = self._format_date(period.get('to', ''))
        self.report_text.insert(
            "end", f"For the period {date_from} to {date_to}\n", "header"
        )
        if gst_number:
            self.report_text.insert(
                "end", f"Registration number {gst_number}\n", "header"
            )
        self.report_text.insert("end", "\n")

        # === PAYMENTS BASIS ===
        self.report_text.insert(
            "end", f"{gst_basis.upper()} BASIS\n", "section"
        )
        self.report_text.insert("end", "-" * 70 + "\n", "separator")

        # === GOODS AND SERVICES TAX ON SALES AND INCOME ===
        self.report_text.insert("end", "GOODS AND SERVICES TAX ON YOUR SALES AND INCOME\n", "section")
        self.report_text.insert("end", "\n")

        # Box descriptions - one line per box: description TAB box_num TAB value
        b5 = boxes.get('box_5', 0)
        self.report_text.insert(
            "end",
            f"Total sales and income for the period (incl. GST and zero-rated)\t5\t{b5:,.2f}\n",
            "data"
        )

        b6 = boxes.get('box_6', 0)
        self.report_text.insert(
            "end",
            f"Zero rated supplies included in Box 5\t6\t{b6:,.2f}\n",
            "data"
        )

        b7 = boxes.get('box_7', 0)
        self.report_text.insert(
            "end",
            f"Subtract Box 6 from Box 5 (Box 5 minus Box 6)\t7\t{b7:,.2f}\n",
            "data"
        )

        b8 = boxes.get('box_8', 0)
        self.report_text.insert(
            "end",
            f"Multiply Box 7 by three (3) then divide by twenty-three (23)\t8\t{b8:,.2f}\n",
            "data"
        )

        b9 = boxes.get('box_9', 0)
        self.report_text.insert(
            "end",
            f"Adjustments from your calculation sheet\t9\t{b9:,.2f}\n",
            "data"
        )

        b10 = boxes.get('box_10', 0)
        self.report_text.insert(
            "end",
            f"Add Box 8 and Box 9 (total GST collected on sales and income)\t10\t{b10:,.2f}\n",
            "data"
        )

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 70 + "\n", "separator")

        # === GOODS AND SERVICES TAX ON PURCHASES AND EXPENSES ===
        self.report_text.insert("end", "GOODS AND SERVICES TAX ON YOUR PURCHASES AND EXPENSES\n", "section")
        self.report_text.insert("end", "\n")

        b11 = boxes.get('box_11', 0)
        self.report_text.insert(
            "end",
            f"Total purchases and expenses (incl. GST, excl. imported goods)\t11\t{b11:,.2f}\n",
            "data"
        )

        b12 = boxes.get('box_12', 0)
        self.report_text.insert(
            "end",
            f"Multiply Box 11 by three (3) then divide by twenty-three (23)\t12\t{b12:,.2f}\n",
            "data"
        )

        b13 = boxes.get('box_13', 0)
        self.report_text.insert(
            "end",
            f"Credit adjustments from your calculation sheet\t13\t{b13:,.2f}\n",
            "data"
        )

        b14 = boxes.get('box_14', 0)
        self.report_text.insert(
            "end",
            f"Add Box 12 and Box 13 (total GST credit for purchases and expenses)\t14\t{b14:,.2f}\n",
            "data"
        )

        b15 = boxes.get('box_15', 0)
        self.report_text.insert(
            "end",
            f"Difference between Box 10 and Box 14\t15\t{abs(b15):,.2f}\n",
            "data"
        )

        # GST Status
        if b15 > 0:
            gst_status = "GST to pay"
            tag = "loss"
        elif b15 < 0:
            gst_status = "GST refund"
            tag = "profit"
        else:
            gst_status = "Nil"
            tag = "total"
        self.report_text.insert("end", f"\t\t\t{gst_status}\n", tag)

        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 70 + "\n", "separator")

        # === PAGE 2 - DETAILED REPORT ===
        # Reset tabs for 7-column detail layout: Date|Details|Category|Rate|IncGST|ExpGST|Zero
        self.report_text.configure(tabs=('80', '290', '390', '445', '510', '575', '640'))
        self.report_text.insert("end", "\n\n")
        self.report_text.insert(
            "end",
            f"{gst_basis} Basis GST Return - Detailed Report\n",
            "title"
        )
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "\n")
        self.report_text.insert(
            "end", f"Account: {account}\n", "header"
        )
        self.report_text.insert(
            "end", f"Period:  {date_from} to {date_to}\n", "header"
        )
        self.report_text.insert("end", "\n")

        # Column headers for detailed report
        self.report_text.insert("end", "-" * 85 + "\n", "separator")
        self.report_text.insert(
            "end",
            "Date\tDetails\tCategory\tGST\tIncome GST\tExpense GST\tZero Rated\n",
            "column_header"
        )
        self.report_text.insert(
            "end",
            "\t\t\tRate\t(Box 8)\t(Box 12)\tInc (Box 6)\n",
            "column_header"
        )
        self.report_text.insert("end", "-" * 85 + "\n", "separator")

        # Transaction details
        detailed = results.get('detailed_report', [])
        for row in detailed:
            date_str = self._format_date(row.get('date', ''))
            details = (row.get('details', '') or '')[:30]
            category = (row.get('category', '') or 'Uncategorized')[:20]
            gst_rate = row.get('gst_rate', '15%')
            income_gst = row.get('income_gst', 0)
            expense_gst = row.get('expense_gst', 0)
            zero_rated = row.get('zero_rated', 0)

            inc_str = f"{income_gst:,.2f}" if income_gst else "0.00"
            exp_str = f"{expense_gst:,.2f}" if expense_gst else "0.00"
            zero_str = f"{zero_rated:,.2f}" if zero_rated else "0.00"

            self.report_text.insert(
                "end",
                f"{date_str}\t{details}\t{category}\t{gst_rate}\t{inc_str}\t{exp_str}"
                f"\t{zero_str}\n",
                "data"
            )

        # Totals row
        self.report_text.insert("end", "-" * 85 + "\n", "separator")
        totals = results.get('detailed_totals', {})
        t_income = totals.get('income_gst', b8)
        t_expense = totals.get('expense_gst', b12)
        t_zero = totals.get('zero_rated', b6)

        self.report_text.insert(
            "end",
            f"Totals\t\t\t\t{t_income:,.2f}\t{t_expense:,.2f}\t{t_zero:,.2f}\n",
            "total"
        )
        self.report_text.insert("end", "=" * 75 + "\n", "separator")

        # Notes
        self.report_text.insert("end", "\n")
        self.report_text.insert(
            "end",
            "Only those items which affect the GST return are shown.\n",
            "footer"
        )
        self.report_text.insert(
            "end",
            "All the other values shown on the GST return are derived "
            "from these values.\n",
            "footer"
        )

        # === GST BY CATEGORY SECTION ===
        by_category = results.get('by_category', [])
        if by_category:
            self.report_text.insert("end", "\n\n")
            self.report_text.insert(
                "end", "GST Breakdown by Category\n", "title"
            )
            self.report_text.insert("end", "\n")

            self.report_text.configure(
                tabs=('50', '250', '310', '380', '450', '520')
            )
            self.report_text.insert("end", "-" * 75 + "\n", "separator")
            self.report_text.insert(
                "end",
                "Category\tType\tCount\tGross\tGST\tNet\n",
                "column_header"
            )
            self.report_text.insert("end", "-" * 75 + "\n", "separator")

            for cat in by_category:
                cat_name = (cat.get('category_name') or 'Uncategorized')[:28]
                cat_type = cat.get('type', '')
                count = cat.get('transaction_count', 0) or 0
                gross = cat.get('total_gross', 0) or 0
                gst = cat.get('total_gst', 0) or 0
                net = cat.get('total_net', 0) or 0

                self.report_text.insert(
                    "end",
                    f"{cat_name}\t{cat_type}\t{count}\t"
                    f"{gross:,.2f}\t{gst:,.2f}\t{net:,.2f}\n",
                    "data"
                )

            self.report_text.insert("end", "=" * 75 + "\n", "separator")

        # === FOOTER ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 75 + "\n", "separator")
        printed = SettingsManager().format_date(datetime.now())
        company_name = results.get('company_info', {}).get('company_name', '')
        if company_name:
            footer_text = f"GST return  |  {company_name}  |  Finalised  |  {printed}"
        else:
            footer_text = f"Printed: {printed}"
        self.report_text.insert(
            "end", f"{footer_text}\n", "footer"
        )

    def _format_trial_balance(self, results: dict):
        """Format Trial Balance Report matching reference PDF format"""
        header = results.get('header', {})

        self.info_label.configure(
            text="Cash Trial Balance showing transactions through bank account.",
            foreground=self.colors['info']
        )

        # Configure tabs for Trial Balance - matching reference layout
        self.report_text.configure(tabs=('40', '350', '450'))

        # === HEADER - matching reference format ===
        title = header.get('title', 'Cash Trial Balance')
        account = header.get('account', '*** ALL ***')
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        # Title with horizontal line above
        self.report_text.insert("end", "─" * 70 + "\n", "separator")
        self.report_text.insert("end", f"{title}\n", "title")
        self.report_text.insert("end", "\n")

        # Account and dates layout like reference
        self.report_text.insert("end", f"Account:\t{account}\t", "header")
        self.report_text.insert("end", f"From :\t{date_from}\n", "header")
        self.report_text.insert("end", f"\t\tTo :\t{date_to}\n", "header")
        self.report_text.insert("end", "\n")

        # === COLUMN HEADERS ===
        self.report_text.insert("end", "─" * 70 + "\n", "separator")
        self.report_text.insert("end", "\tCategory\tDebits\tCredits\n", "column_header")
        self.report_text.insert("end", "─" * 70 + "\n", "separator")

        # === INCOME (Credits) ===
        self.report_text.insert("end", "\nIncome\n", "section_underline")

        for item in results.get('income', []):
            cat_name = (item.get('category_name') or 'Uncategorized')[:30]
            credit = item.get('net_income', 0)
            self.report_text.insert("end", f"\t{cat_name}\t\t{credit:,.2f}\n", "data")

        income_total = results.get('income_total', 0)
        self.report_text.insert("end", f"\tIncome Total\t\t{income_total:,.2f}\n", "subtotal")

        # === EXPENSES (Debits) ===
        self.report_text.insert("end", "\nExpense\n", "section_underline")

        for item in results.get('expense', []):
            cat_name = (item.get('category_name') or 'Uncategorized')[:30]
            debit = item.get('net_expense', 0)
            self.report_text.insert("end", f"\t{cat_name}\t{debit:,.2f}\n", "data")

        expense_total = results.get('expense_total', 0)
        self.report_text.insert("end", f"\tExpense Total\t{expense_total:,.2f}\n", "subtotal")

        # === BALANCE SHEET (if any) ===
        balance_sheet = results.get('balance_sheet', [])
        if balance_sheet:
            self.report_text.insert("end", "\nBalance Sheet\n", "section_underline")

            for item in balance_sheet:
                cat_name = (item.get('category_name') or 'Uncategorized')[:30]
                debit = item.get('debit', 0) or 0
                credit = item.get('credit', 0) or 0
                if debit or credit:
                    debit_str = f"{debit:,.2f}" if debit else ""
                    credit_str = f"{credit:,.2f}" if credit else ""
                    self.report_text.insert(
                        "end", f"\t{cat_name}\t{debit_str}\t{credit_str}\n", "data"
                    )

            bs_debit_total = results.get('balance_sheet_total', 0)
            bs_credit_total = results.get('balance_sheet_credit_total', 0)
            if bs_debit_total or bs_credit_total:
                debit_str = f"{bs_debit_total:,.2f}" if bs_debit_total else ""
                credit_str = f"{bs_credit_total:,.2f}" if bs_credit_total else ""
                self.report_text.insert(
                    "end", f"\tBalance Sheet Total\t{debit_str}\t{credit_str}\n", "subtotal"
                )

        # === GST AND BANK MOVEMENT ===
        self.report_text.insert("end", "\n")

        gst_on_sales = results.get('gst_on_sales', 0)
        gst_on_expenses = results.get('gst_on_expenses', 0)
        bank_movement = results.get('bank_movement', 0)

        # GST on Sales / Income (Credit)
        if gst_on_sales:
            self.report_text.insert(
                "end", f"\tGST on Sales / Income\t\t{gst_on_sales:,.2f}\n", "data"
            )

        # GST on Expenses (Debit)
        if gst_on_expenses:
            self.report_text.insert(
                "end", f"\tGST on Expenses\t{gst_on_expenses:,.2f}\n", "data"
            )

        # Movement in Bank Balance (Debit) - added straight into
        # total_debits below regardless of sign, so it must stay visible
        # (and in this column) whenever non-zero, negative included, or the
        # printed lines stop summing to the Grand Total.
        if bank_movement:
            self.report_text.insert(
                "end", f"\tMovement in Bank Balance\t{bank_movement:,.2f}\n", "data"
            )

        # === GRAND TOTAL ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "\t\t─────────\t─────────\n", "separator")

        total_debits = results.get('total_debits', 0)
        total_credits = results.get('total_credits', 0)

        self.report_text.insert(
            "end",
            f"\tGrand Total:\t{total_debits:,.2f}\t{total_credits:,.2f}\n",
            "grand_total"
        )
        self.report_text.insert("end", "\t\t═════════\t═════════\n", "separator")

        # === BALANCE STATUS ===
        is_balanced = results.get('is_balanced', False)
        diff = abs(total_debits - total_credits)
        if is_balanced:
            self.report_text.insert(
                "end", "\n\tBalance Status: BALANCED\n", "subtotal"
            )
        else:
            self.report_text.insert(
                "end",
                f"\n\tBalance Status: OUT OF BALANCE by {diff:,.2f}\n",
                "loss"
            )

        # === FOOTER NOTE ===
        self.report_text.insert("end", "\n")
        self.report_text.insert(
            "end",
            "Note: This is a cash trial balance report showing transactions "
            "through the bank account in the selected period.\n",
            "footer"
        )

        # === FOOTER ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "─" * 70 + "\n", "separator")
        printed = SettingsManager().format_date(datetime.now())
        total_items = len(results.get('income', [])) + len(results.get('expense', [])) + len(balance_sheet) + 15
        pages = self._estimate_page_count(total_items)
        self.report_text.insert("end", f"Page 1 of {pages}\t\tPrinted: {printed}\n", "footer")

    def _format_detailed_report(self, results: dict):
        """Format Detailed Transaction Report with clean tab-based layout"""
        header = results.get('header', {})

        self.info_label.configure(
            text="Detailed report shows all transactions grouped by category.",
            foreground=self.colors['info'])

        # Configure tabs for Detailed Report
        self.report_text.configure(tabs=('100', '300', '400', '480', '560'))

        # === HEADER ===
        account = header.get('account', '*** ALL ***')
        date_from = self._format_date(header.get('date_from', self._current_date_from))
        date_to = self._format_date(header.get('date_to', self._current_date_to))

        self.report_text.insert("end", "Detailed Transaction Report\n", "title")
        self.report_text.insert("end", f"Account: {account}\n", "header")
        self.report_text.insert("end", f"Period:  {date_from} to {date_to}\n", "header")
        self.report_text.insert("end", "\n")

        grouped = results.get('grouped_transactions', {})
        grand_totals = results.get('grand_totals', {})

        for trans_type, type_label in [('income', 'INCOME'), ('expense', 'EXPENSE')]:
            categories = grouped.get(trans_type, {})
            if not categories:
                continue

            self.report_text.insert("end", f"{type_label}\n", "section")
            self.report_text.insert("end", "=" * 75 + "\n", "separator")

            for category_name, transactions in categories.items():
                cat_display = category_name or 'Uncategorized'
                self.report_text.insert("end", f"\n  {cat_display}\n", "total")
                self.report_text.insert("end", "  " + "-" * 73 + "\n", "separator")
                self.report_text.insert("end", "  Date\tDescription\tNet Amount\tGST\tGross\n", "column_header")
                self.report_text.insert("end", "  " + "-" * 73 + "\n", "separator")

                category_total = 0
                category_gst = 0
                category_gross = 0

                for trans in transactions:
                    date = self._format_date(trans.get('date', ''))
                    desc = (trans.get('description', '') or '')[:30]
                    net = trans.get('net_amount', 0)
                    gst = trans.get('gst_amount', 0)
                    gross = trans.get('gross_amount', 0)

                    category_total += net
                    category_gst += gst
                    category_gross += gross

                    self.report_text.insert("end", f"  {date}\t{desc}\t{net:,.2f}\t{gst:,.2f}\t{gross:,.2f}\n", "data")

                self.report_text.insert("end", f"  {'─' * 73}\n", "separator")
                self.report_text.insert(
                    "end", f"  Subtotal\t\t{category_total:,.2f}\t{category_gst:,.2f}\t{category_gross:,.2f}\n", "total")

            self.report_text.insert("end", "\n")

        # === SUMMARY ===
        self.report_text.insert("end", "=" * 75 + "\n", "separator")
        self.report_text.insert("end", "SUMMARY\n", "section")
        self.report_text.insert("end", "-" * 75 + "\n", "separator")

        total_income = grand_totals.get('total_income', 0)
        total_expense = grand_totals.get('total_expense', 0)
        total_gst = grand_totals.get('total_gst', 0)
        net_movement = grand_totals.get('net_movement', 0)

        self.report_text.insert("end", f"  Total Income\t\t{total_income:,.2f}\n", "data")
        self.report_text.insert("end", f"  Total Expense\t\t{total_expense:,.2f}\n", "data")
        self.report_text.insert("end", f"  Total GST\t\t{total_gst:,.2f}\n", "data")
        self.report_text.insert("end", "-" * 75 + "\n", "separator")

        tag = "profit" if net_movement >= 0 else "loss"
        label = "Net Profit" if net_movement >= 0 else "Net Loss"
        self.report_text.insert("end", f"  {label}\t\t{abs(net_movement):,.2f}\n", tag)

        # === FOOTER ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "-" * 75 + "\n", "separator")
        printed = SettingsManager().format_date(datetime.now())
        total_lines = sum(len(txns) for cats in grouped.values() for txns in cats.values()) + 20
        pages = self._estimate_page_count(total_lines)
        self.report_text.insert("end", f"Page 1 of {pages}\t\tPrinted: {printed}\n", "footer")

    def _format_audit_trail(self, results: dict):
        """Format Audit Trial / Transaction Report matching reference format"""
        header = results.get('header', {})

        self.info_label.configure(
            text="Transaction report with running bank balance.",
            foreground=self.colors['info']
        )

        # Configure tabs for full transaction report
        self.report_text.configure(
            tabs=('70', '110', '200', '340', '410', '470', '520', '580', '660')
        )

        # === HEADER - matching reference format ===
        title = header.get('title', 'Transaction Report')
        account = header.get('account', '*** ALL ***')
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        self.report_text.insert("end", "─" * 95 + "\n", "separator")
        self.report_text.insert("end", f"{title}\n", "title")
        self.report_text.insert("end", "\n")

        # Account and dates layout
        self.report_text.insert("end", f"Account:\t{account}\t\t\t", "header")
        self.report_text.insert("end", f"From :\t{date_from}\n", "header")
        self.report_text.insert("end", f"\t\t\t\t\tTo :\t{date_to}\n", "header")
        self.report_text.insert("end", "\n")

        # === COLUMN HEADERS ===
        self.report_text.insert("end", "─" * 95 + "\n", "separator")
        self.report_text.insert(
            "end",
            "Date\tRef\tCategory\tNotes\tIncome\tExpense\tGST\t"
            "GST Amt\tNet Amt\tBank Balance\n",
            "column_header"
        )
        self.report_text.insert("end", "─" * 95 + "\n", "separator")

        # === RECONCILED TRANSACTIONS ===
        self.report_text.insert(
            "end", "\nReconciled Transactions\n", "section_underline"
        )

        # === TRANSACTIONS ===
        transactions = results.get('transactions', [])
        for trans in transactions:
            date = self._format_date(trans.get('date', ''))
            ref = (trans.get('ref', '') or '')[:6]
            cat = (trans.get('category_name', '') or '')[:15]
            notes = (trans.get('notes', '') or '')[:20]
            income = trans.get('income', 0) or 0
            expense = trans.get('expense', 0) or 0
            gst_rate = trans.get('gst_rate', 0) or 0
            gst_amt = trans.get('gst_amount', 0) or 0
            net_amt = trans.get('net_amount', 0) or 0
            balance = trans.get('bank_balance', 0) or 0

            # Format values - show parentheses for expenses
            income_str = f"{income:,.2f}" if income > 0 else ""
            expense_str = f"{expense:,.2f}" if expense > 0 else ""
            gst_str = f"{int(gst_rate)}%"

            # GST and Net amounts in parentheses for expenses
            if expense > 0:
                gst_amt_str = f"({abs(gst_amt):,.2f})"
                net_amt_str = f"({abs(net_amt):,.2f})"
            else:
                gst_amt_str = f"{gst_amt:,.2f}" if gst_amt > 0 else "0.00"
                net_amt_str = f"{net_amt:,.2f}"

            # Balance formatting - negative in parentheses
            if balance < 0:
                bal_str = f"({abs(balance):,.2f})"
            else:
                bal_str = f"{balance:,.2f}"

            self.report_text.insert(
                "end",
                f"{date}\t{ref}\t{cat}\t{notes}\t{income_str}\t"
                f"{expense_str}\t{gst_str}\t{gst_amt_str}\t"
                f"{net_amt_str}\t{bal_str}\n",
                "data"
            )

        # === GRAND TOTALS ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "\t\t\t\t─────────\t─────────\t\t"
                                "─────────\t─────────\t─────────\n", "separator")

        totals = results.get('totals', {})
        total_income = totals.get('total_income', 0)
        total_expense = totals.get('total_expense', 0)
        income_gst = totals.get('income_gst', 0)
        expense_gst = totals.get('expense_gst', 0)
        income_net = totals.get('income_net', 0)
        expense_net = totals.get('expense_net', 0)
        ending = results.get('ending_balance', 0)

        # Format expense GST and net in parentheses
        exp_gst_str = f"({expense_gst:,.2f})" if expense_gst > 0 else "0.00"
        exp_net_str = f"({expense_net:,.2f})" if expense_net > 0 else "0.00"
        end_str = f"({abs(ending):,.2f})" if ending < 0 else f"{ending:,.2f}"

        self.report_text.insert(
            "end",
            f"Grand Totals\t\t\t\t{total_income:,.2f}\t{total_expense:,.2f}\t\t"
            f"{income_gst:,.2f}\t{income_net:,.2f}\t{end_str}\n",
            "grand_total"
        )
        # Second line for expense totals
        self.report_text.insert(
            "end",
            f"\t\t\t\t\t\t\t{exp_gst_str}\t{exp_net_str}\n",
            "grand_total"
        )
        self.report_text.insert("end", "\t\t\t\t─────────\t─────────\t\t"
                                "─────────\t─────────\t─────────\n", "separator")

        # === FOOTER ===
        self.report_text.insert("end", "\n")
        printed = SettingsManager().format_date(datetime.now())
        pages = self._estimate_page_count(len(transactions) + 15)
        self.report_text.insert(
            "end", f"Page 1 of {pages}\t\t\t\t\t\t\t\tPrinted: {printed}\n", "footer"
        )

    def _format_chart_of_accounts(self, results: dict):
        """Format Chart of Accounts Report with comprehensive layout"""
        header = results.get('header', {})

        self.info_label.configure(
            text="Chart of Accounts shows categories with codes, GST rates, "
                 "and usage statistics.",
            foreground=self.colors['info']
        )

        # Configure tabs for Chart of Accounts
        # Code | Name | GST | Trans | Amount | Status
        self.report_text.configure(tabs=('60', '280', '330', '390', '480'))

        # === HEADER ===
        title = header.get('title', 'Chart of Accounts')
        account = header.get('account', '*** ALL ***')
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        self.report_text.insert("end", "─" * 75 + "\n", "separator")
        self.report_text.insert("end", f"{title}\n", "title")
        self.report_text.insert("end", "\n")

        # Account and dates if provided
        self.report_text.insert("end", f"Account:\t{account}\n", "header")
        if date_from and date_to:
            self.report_text.insert(
                "end", f"Statistics Period:\t{date_from} to {date_to}\n", "header"
            )
        self.report_text.insert("end", "\n")

        # === COLUMN HEADERS ===
        self.report_text.insert("end", "─" * 75 + "\n", "separator")
        self.report_text.insert(
            "end",
            "Code\tCategory Name\tGST\tTrans\tAmount\tStatus\n",
            "column_header"
        )
        self.report_text.insert("end", "─" * 75 + "\n", "separator")

        # === INCOME CATEGORIES ===
        income_cats = results.get('income', [])
        income_stats = results.get('income_stats', {})
        if income_cats:
            self.report_text.insert(
                "end", "\nINCOME ACCOUNTS (4000-4999)\n", "section_underline"
            )

            for cat in income_cats:
                code = cat.get('account_code', '')
                name = cat['name'][:30]
                gst = f"{cat['gst_percentage']:.0f}%"
                trans = cat.get('transaction_count', 0) or 0
                amount = self._format_currency(
                    cat.get('total_amount', 0) or 0, False
                )
                status = cat.get('status', 'Inactive')
                self.report_text.insert(
                    "end",
                    f"{code}\t{name}\t{gst}\t{trans}\t{amount}\t{status}\n",
                    "data"
                )

            # Section subtotal
            self.report_text.insert(
                "end",
                f"\tIncome Total ({income_stats.get('category_count', 0)} "
                f"categories)\t\t{income_stats.get('transaction_count', 0)}\t"
                f"{self._format_currency(income_stats.get('total_amount', 0), False)}\n",
                "subtotal"
            )

        # === EXPENSE CATEGORIES ===
        expense_cats = results.get('expense', [])
        expense_stats = results.get('expense_stats', {})
        if expense_cats:
            self.report_text.insert(
                "end", "\nEXPENSE ACCOUNTS (5000-5999)\n", "section_underline"
            )

            for cat in expense_cats:
                code = cat.get('account_code', '')
                name = cat['name'][:30]
                gst = f"{cat['gst_percentage']:.0f}%"
                trans = cat.get('transaction_count', 0) or 0
                amount = self._format_currency(
                    cat.get('total_amount', 0) or 0, False
                )
                status = cat.get('status', 'Inactive')
                self.report_text.insert(
                    "end",
                    f"{code}\t{name}\t{gst}\t{trans}\t{amount}\t{status}\n",
                    "data"
                )

            # Section subtotal
            self.report_text.insert(
                "end",
                f"\tExpense Total ({expense_stats.get('category_count', 0)} "
                f"categories)\t\t{expense_stats.get('transaction_count', 0)}\t"
                f"{self._format_currency(expense_stats.get('total_amount', 0), False)}\n",
                "subtotal"
            )

        # === BALANCE SHEET CATEGORIES ===
        bs_cats = results.get('balance_sheet', [])
        bs_stats = results.get('balance_sheet_stats', {})
        if bs_cats:
            self.report_text.insert(
                "end", "\nBALANCE SHEET ACCOUNTS\n", "section_underline"
            )

            for cat in bs_cats:
                code = cat.get('account_code', '')
                name = cat['name'][:30]
                gst = f"{cat['gst_percentage']:.0f}%"
                trans = cat.get('transaction_count', 0) or 0
                amount = self._format_currency(
                    cat.get('total_amount', 0) or 0, False
                )
                status = cat.get('status', 'Inactive')
                self.report_text.insert(
                    "end",
                    f"{code}\t{name}\t{gst}\t{trans}\t{amount}\t{status}\n",
                    "data"
                )

            # Section subtotal
            self.report_text.insert(
                "end",
                f"\tBalance Sheet Total ({bs_stats.get('category_count', 0)} "
                f"categories)\t\t{bs_stats.get('transaction_count', 0)}\t"
                f"{self._format_currency(bs_stats.get('total_amount', 0), False)}\n",
                "subtotal"
            )

        # === GRAND TOTAL ===
        total = results.get('total_categories', 0)
        total_trans = (
            income_stats.get('transaction_count', 0) +
            expense_stats.get('transaction_count', 0) +
            bs_stats.get('transaction_count', 0)
        )
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "═" * 75 + "\n", "separator")
        self.report_text.insert(
            "end",
            f"\tGrand Total: {total} Categories\t\t{total_trans}\n",
            "grand_total"
        )
        self.report_text.insert("end", "═" * 75 + "\n", "separator")

        # === LEGEND ===
        self.report_text.insert("end", "\n")
        active_total = (
            income_stats.get('active_count', 0) +
            expense_stats.get('active_count', 0) +
            bs_stats.get('active_count', 0)
        )
        inactive_total = total - active_total
        self.report_text.insert(
            "end",
            f"Active: {active_total} categories | "
            f"Inactive: {inactive_total} categories\n",
            "footer"
        )

        # === FOOTER ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "─" * 75 + "\n", "separator")
        printed = SettingsManager().format_date(datetime.now())
        total_cats = len(income_cats) + len(expense_cats) + len(bs_cats)
        pages = self._estimate_page_count(total_cats + 20)
        self.report_text.insert(
            "end", f"Page 1 of {pages}\t\t\tPrinted: {printed}\n", "footer"
        )

    def _format_cash_flow(self, results: dict):
        """Format Cash Flow Statement matching professional format"""
        header = results.get('header', {})

        self.info_label.configure(
            text="Cash Flow Statement shows cash movements by activity type.",
            foreground=self.colors['info']
        )

        # Configure tabs for cash flow report
        self.report_text.configure(tabs=('350', '450'))

        # === HEADER ===
        title = header.get('title', 'Cash Flow Statement')
        account = header.get('account', '*** ALL ***')
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        self.report_text.insert("end", "─" * 65 + "\n", "separator")
        self.report_text.insert("end", f"{title}\n", "title")
        self.report_text.insert("end", "\n")

        # Account and dates
        self.report_text.insert("end", f"Account:\t{account}\n", "header")
        self.report_text.insert("end", f"Period:\t{date_from} to {date_to}\n", "header")
        self.report_text.insert("end", "\n")

        # === OPENING BALANCE ===
        self.report_text.insert("end", "─" * 65 + "\n", "separator")
        opening = results.get('opening_balance', 0)
        self.report_text.insert(
            "end", f"Opening Cash Balance\t{self._format_currency(opening)}\n",
            "subtotal"
        )
        self.report_text.insert("end", "─" * 65 + "\n", "separator")

        # === OPERATING ACTIVITIES ===
        self.report_text.insert(
            "end", "\nCash Flows from Operating Activities\n", "section_underline"
        )

        operating = results.get('operating', {})

        # Income items
        income_by_cat = operating.get('income_by_category', {})
        if income_by_cat:
            self.report_text.insert("end", "  Cash Received:\n", "section")
            for cat, amount in sorted(income_by_cat.items()):
                self.report_text.insert(
                    "end", f"    {cat[:35]}\t{self._format_currency(amount)}\n",
                    "data"
                )
            total_income = operating.get('total_income', 0)
            self.report_text.insert(
                "end",
                f"  Total Cash Received\t{self._format_currency(total_income)}\n",
                "subtotal"
            )

        # Expense items
        expense_by_cat = operating.get('expense_by_category', {})
        if expense_by_cat:
            self.report_text.insert("end", "\n  Cash Paid:\n", "section")
            for cat, amount in sorted(expense_by_cat.items()):
                self.report_text.insert(
                    "end",
                    f"    {cat[:35]}\t({self._format_currency(amount, False)})\n",
                    "data"
                )
            total_expense = operating.get('total_expense', 0)
            self.report_text.insert(
                "end",
                f"  Total Cash Paid\t({self._format_currency(total_expense, False)})\n",
                "subtotal"
            )

        # Net Operating
        net_operating = results.get('net_operating', 0)
        self.report_text.insert("end", "\n")
        self.report_text.insert(
            "end",
            f"Net Cash from Operating Activities\t"
            f"{self._format_currency(net_operating)}\n",
            "total"
        )

        # === INVESTING ACTIVITIES ===
        self.report_text.insert(
            "end", "\nCash Flows from Investing Activities\n", "section_underline"
        )

        investing = results.get('investing', {})
        inflow_by_cat = investing.get('inflow_by_category', {})
        outflow_by_cat = investing.get('outflow_by_category', {})

        if inflow_by_cat:
            for cat, amount in sorted(inflow_by_cat.items()):
                self.report_text.insert(
                    "end", f"  {cat[:38]}\t{self._format_currency(amount)}\n",
                    "data"
                )
        if outflow_by_cat:
            for cat, amount in sorted(outflow_by_cat.items()):
                self.report_text.insert(
                    "end",
                    f"  {cat[:38]}\t({self._format_currency(amount, False)})\n",
                    "data"
                )

        if not inflow_by_cat and not outflow_by_cat:
            self.report_text.insert("end", "  (No investing activities)\n", "data")

        net_investing = results.get('net_investing', 0)
        self.report_text.insert(
            "end",
            f"Net Cash from Investing Activities\t"
            f"{self._format_currency(net_investing)}\n",
            "total"
        )

        # === FINANCING ACTIVITIES ===
        self.report_text.insert(
            "end", "\nCash Flows from Financing Activities\n", "section_underline"
        )

        financing = results.get('financing', {})
        fin_inflow = financing.get('inflow_by_category', {})
        fin_outflow = financing.get('outflow_by_category', {})

        if fin_inflow:
            for cat, amount in sorted(fin_inflow.items()):
                self.report_text.insert(
                    "end", f"  {cat[:38]}\t{self._format_currency(amount)}\n",
                    "data"
                )
        if fin_outflow:
            for cat, amount in sorted(fin_outflow.items()):
                self.report_text.insert(
                    "end",
                    f"  {cat[:38]}\t({self._format_currency(amount, False)})\n",
                    "data"
                )

        if not fin_inflow and not fin_outflow:
            self.report_text.insert("end", "  (No financing activities)\n", "data")

        net_financing = results.get('net_financing', 0)
        self.report_text.insert(
            "end",
            f"Net Cash from Financing Activities\t"
            f"{self._format_currency(net_financing)}\n",
            "total"
        )

        # === SUMMARY ===
        self.report_text.insert("end", "\n")
        self.report_text.insert("end", "═" * 65 + "\n", "separator")

        total_net = results.get('total_net_cash_flow', 0)
        self.report_text.insert(
            "end",
            f"Net Increase/(Decrease) in Cash\t{self._format_currency(total_net)}\n",
            "subtotal"
        )

        self.report_text.insert(
            "end", f"Opening Cash Balance\t{self._format_currency(opening)}\n",
            "data"
        )

        closing = results.get('closing_balance', 0)
        self.report_text.insert("end", "─" * 65 + "\n", "separator")
        self.report_text.insert(
            "end", f"Closing Cash Balance\t{self._format_currency(closing)}\n",
            "grand_total"
        )
        self.report_text.insert("end", "═" * 65 + "\n", "separator")

        # === FOOTER ===
        self.report_text.insert("end", "\n")
        printed = SettingsManager().format_date(datetime.now())
        total_items = len(income_by_cat) + len(expense_by_cat) + len(inflow_by_cat) + len(outflow_by_cat) + len(fin_inflow) + len(fin_outflow) + 25
        pages = self._estimate_page_count(total_items)
        self.report_text.insert(
            "end", f"Page 1 of {pages}\t\tPrinted: {printed}\n", "footer"
        )

    def _format_generic(self, results: dict):
        """Format generic report"""
        self.info_label.configure(text="", foreground=self.colors['info'])
        self.report_text.insert("end", "Report Generated\n\n", "title")
        self.report_text.insert(tk.END, "Report preview not available for this report type.\n", "data")
        self.report_text.insert(tk.END, "Please use the Export button to generate a PDF or CSV.\n", "data")

    def _generate_export_filename(self, format: str) -> str:
        """
        Generate auto-filename for report export
        Format: {ReportName}_{CompanyName}_{ShortDateFrom}-{ShortDateTo}.{extension}
        Example: GST_Return_MyCompany_01Jan24-31Mar24.pdf
        """
        # Report name mappings
        report_names = {
            'gst_return': 'GST_Return',
            'profit_loss': 'Profit_Loss',
            'trial_balance': 'Trial_Balance',
            'detailed': 'Detailed_Report',
            'audit_trail': 'Audit_Trail',
            'chart_of_accounts': 'Chart_of_Accounts',
            'cash_flow': 'Cash_Flow'
        }

        report_name = report_names.get(self.current_report_id, 'Report')

        # Get company name from report results
        results = (self.current_report.results or {}) if self.current_report else {}
        company_info = results.get('company_info', {}) if isinstance(results, dict) else {}
        company_name = company_info.get('company_name', '')

        # Clean company name for filename (remove special chars, replace spaces)
        if company_name:
            import re
            company_name = re.sub(r'[^\w\s-]', '', company_name)
            company_name = company_name.replace(' ', '_')
        else:
            company_name = 'Company'

        # Get date range and format as short dates (01Jan24)
        date_from = results.get('date_from', self._current_date_from or '')
        date_to = results.get('date_to', self._current_date_to or '')

        def format_short_date(date_str):
            """Convert YYYY-MM-DD to DDMonYY format"""
            if not date_str:
                return ''
            try:
                dt = datetime.strptime(date_str, '%Y-%m-%d')
                return dt.strftime('%d%b%y')  # e.g., 01Jan24
            except ValueError:
                return date_str.replace('-', '')

        short_from = format_short_date(date_from)
        short_to = format_short_date(date_to)

        # Build filename
        if short_from and short_to:
            filename = f"{report_name}_{company_name}_{short_from}-{short_to}"
        elif short_from:
            filename = f"{report_name}_{company_name}_from_{short_from}"
        elif short_to:
            filename = f"{report_name}_{company_name}_to_{short_to}"
        else:
            # Fallback with timestamp
            timestamp = datetime.now().strftime('%d%b%y')
            filename = f"{report_name}_{company_name}_{timestamp}"

        extensions = {'pdf': '.pdf', 'excel': '.xlsx', 'csv': '.csv'}
        return filename + extensions.get(format, '.pdf')

    def _export_report(self, format: str):
        """Export current report with auto-generated filename"""
        if not self.current_report or not self.current_report.results:
            messagebox.showwarning("Warning", "Please generate a report first.")
            return

        extensions = {'pdf': '.pdf', 'excel': '.xlsx', 'csv': '.csv'}
        filetypes = {
            'pdf': [("PDF files", "*.pdf")],
            'excel': [("Excel files", "*.xlsx")],
            'csv': [("CSV files", "*.csv")]
        }

        # Generate auto-filename
        default_filename = self._generate_export_filename(format)

        file_path = filedialog.asksaveasfilename(
            defaultextension=extensions[format],
            filetypes=filetypes[format],
            initialfile=default_filename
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
            log.exception("Export failed")

            error_msg = str(e)
            if isinstance(e, PermissionError):
                error_msg = "File may be open in another application. Close it and try again."
            messagebox.showerror("Export Error", f"Could not export report:\n{error_msg}")

    def _create_numbered_canvas(self):
        """Create a canvas class that tracks total pages for 'Page X of Y' format"""
        from reportlab.pdfgen import canvas as pdf_canvas

        outer_self = self  # Capture frame reference for footer closure

        class NumberedCanvas(pdf_canvas.Canvas):
            def __init__(self, *args, **kwargs):
                pdf_canvas.Canvas.__init__(self, *args, **kwargs)
                self._saved_page_states = []

            def showPage(self):
                self._saved_page_states.append(dict(self.__dict__))
                self._startPage()

            def save(self):
                num_pages = len(self._saved_page_states)
                for state in self._saved_page_states:
                    self.__dict__.update(state)
                    self._draw_page_footer(num_pages)
                    pdf_canvas.Canvas.showPage(self)
                pdf_canvas.Canvas.save(self)

            def _draw_page_footer(self, total_pages):
                self.saveState()
                page_width = self._pagesize[0]
                bottom_margin = 10 * 2.83465   # 10mm in points
                left_margin  = 15 * 2.83465    # 15mm in points
                print_date = SettingsManager().format_date(datetime.now())

                # Get report context from outer frame
                report_id  = getattr(outer_self, 'current_report_id', '')
                company    = getattr(outer_self, '_pdf_footer_company', '')
                report_ttl = getattr(outer_self, '_pdf_footer_title', 'Report')

                self.setFont('Helvetica', 8)
                self.setFillColorRGB(0.45, 0.45, 0.45)

                # Thin separator line above footer
                self.setStrokeColorRGB(0.75, 0.75, 0.75)
                self.setLineWidth(0.5)
                self.line(left_margin, bottom_margin + 10,
                          page_width - left_margin, bottom_margin + 10)

                if company:
                    footer_left = f"{report_ttl}  |  {company}  |  {print_date}"
                else:
                    footer_left = f"{report_ttl}  |  {print_date}"

                page_label = f"{self._pageNumber}/{total_pages}"
                self.drawString(left_margin, bottom_margin, footer_left)
                self.drawRightString(page_width - left_margin,
                                    bottom_margin, page_label)
                self.restoreState()

        return NumberedCanvas

    def get_report_company_info(self) -> dict:
        """Fetch company info from DB for use in PDF headers."""
        try:
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                cursor.execute("SELECT key, value FROM metadata")
                meta = {r['key']: r['value'] for r in cursor.fetchall()}
                return {
                    'company_name': meta.get('company_name', ''),
                    'trd_no': meta.get('trd_no', ''),
                }
        except Exception as e:
            logger.log_error(e, context="get_report_company_info", db_path=self.db_path)
            return {'company_name': '', 'trd_no': ''}

    def _build_pdf_report_header(self, elements, styles,
                                 report_title,
                                 company_name='',
                                 date_from='', date_to='',
                                 gst_number='',
                                 subtitle=''):
        """Build a clean, consistent PDF report header matching the GST return reference image.

        Layout (reference image):
          GST return                ← 26pt bold
          [20pt spacer]
          STERLING TECH HUB LIMITED ← 13pt bold
          For the period ... to ... ← 13pt regular
          Registration number ...   ← 10pt muted grey
        """
        from reportlab.platypus import Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib import colors

        dark_text   = colors.Color(0.08, 0.08, 0.08)
        subtle_text = colors.Color(0.25, 0.25, 0.25)
        muted_text  = colors.Color(0.50, 0.50, 0.50)

        # ── Styles matching reference image exactly ────────────────
        title_st = ParagraphStyle('RH_Title', parent=styles['Normal'],
            fontName='Helvetica-Bold', fontSize=26,
            textColor=dark_text, leading=30,
            spaceAfter=0, spaceBefore=0, alignment=TA_LEFT)

        company_st = ParagraphStyle('RH_Company', parent=styles['Normal'],
            fontName='Helvetica-Bold', fontSize=13,
            textColor=dark_text, leading=18,
            spaceAfter=2, spaceBefore=0, alignment=TA_LEFT)

        period_st = ParagraphStyle('RH_Period', parent=styles['Normal'],
            fontName='Helvetica', fontSize=13,
            textColor=subtle_text, leading=18,
            spaceAfter=8, alignment=TA_LEFT)

        reg_st = ParagraphStyle('RH_Reg', parent=styles['Normal'],
            fontName='Helvetica', fontSize=10,
            textColor=muted_text, leading=14,
            spaceAfter=0, alignment=TA_LEFT)

        sub_st = ParagraphStyle('RH_Sub', parent=styles['Normal'],
            fontName='Helvetica', fontSize=11,
            textColor=subtle_text, leading=16,
            spaceAfter=2, alignment=TA_LEFT)

        # Store footer attributes for the NumberedCanvas
        self._pdf_footer_company = company_name
        self._pdf_footer_title   = report_title
        if report_title == 'GST return':
            self._gst_footer_company = company_name

        # ── Header elements ────────────────────────────────────────
        elements.append(Paragraph(report_title, title_st))
        elements.append(Spacer(1, 20))          # Clear gap between title and company

        if company_name:
            elements.append(Paragraph(company_name, company_st))
        if date_from and date_to:
            elements.append(Paragraph(
                f"For the period {date_from} to {date_to}", period_st))
        if subtitle:
            elements.append(Paragraph(subtitle, sub_st))
        if gst_number:
            elements.append(Paragraph(
                f"Registration number {gst_number}", reg_st))

        return elements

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
                leftMargin=15 * mm,
                rightMargin=15 * mm,
                topMargin=15 * mm,
                bottomMargin=20 * mm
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
            elif self.current_report_id == 'cash_flow':
                elements = self._build_pdf_cash_flow(results, elements, title_style, header_style, styles)
            else:
                elements.append(Paragraph("Report data not available for PDF export", styles['Normal']))

            # Build PDF with numbered canvas for proper "Page X of Y" footer
            NumberedCanvas = self._create_numbered_canvas()
            doc.build(elements, canvasmaker=NumberedCanvas)
            return True

        except ImportError:
            messagebox.showerror("Error", "ReportLab library not installed. Install with: pip install reportlab")
            return False
        except Exception as e:
            log.error(f"PDF export error: {e}")
            return False

    def _build_pdf_profit_loss(self, results, elements, title_style, header_style, styles):
        """Build Profit & Loss PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        header = results.get('header', {})
        company_info = self.get_report_company_info()

        # ── Header using shared builder ────────────────────────────
        self._build_pdf_report_header(
            elements, styles,
            report_title='Profit and Loss',
            company_name=company_info.get('company_name', ''),
            date_from=self._format_date(results.get('date_from', '')),
            date_to=self._format_date(results.get('date_to', '')),
            gst_number=company_info.get('trd_no', ''),
        )
        elements.append(Spacer(1, 16))

        # Build table data
        data = [['Category', '%', 'Nett Income', 'Nett Expense', 'GST Amount']]

        # Income section header
        data.append(['Income', '', '', '', ''])

        income_items = results.get('income', [])
        for item in income_items:
            cat = item.get('category_name') or 'Uncategorized'
            pct = f"{item.get('percentage', 0):.1f}%" if item.get('percentage', 0) > 0 else ""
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
            pct = f"{item.get('percentage', 0):.1f}%"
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
        grand_gst = results.get('grand_total_gst', income_gst - expense_gst)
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
            ('FONTNAME', (0, len(income_items) + len(expense_items) + 5),
             (-1, len(income_items) + len(expense_items) + 5), 'Helvetica-Bold'),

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
        """Build GST Return PDF content matching professional reference format"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER

        summary = results.get('summary', {})
        boxes = summary.get('boxes', {})
        period = results.get('period', {})
        company = results.get('company_info', {})

        company_name = company.get('company_name', 'Company Name')
        gst_number = company.get('gst_number', '')
        gst_basis = company.get('gst_basis', 'Payments')

        date_from = self._format_date(period.get('from', ''))
        date_to = self._format_date(period.get('to', ''))

        # Store company info for footer (accessed by _create_numbered_canvas)
        from datetime import datetime
        self._gst_footer_company = company_name
        self._gst_footer_date = SettingsManager().format_date(datetime.now())

        # ── Colour palette (matches reference image) ───────────────
        dark_text   = colors.Color(0.10, 0.10, 0.10)
        dark_blue   = colors.Color(0.15, 0.22, 0.35)
        border_grey = colors.Color(0.80, 0.80, 0.80)
        light_grey  = colors.Color(0.96, 0.96, 0.96)
        refund_green = colors.Color(0.85, 0.95, 0.88)
        refund_green_text = colors.Color(0.06, 0.50, 0.20)
        topay_red    = colors.Color(0.97, 0.88, 0.88)
        topay_red_text = colors.Color(0.72, 0.08, 0.08)
        nil_grey_bg  = colors.Color(0.92, 0.92, 0.92)

        # ── Shared page width (usable) ─────────────────────────────
        PAGE_W = 510   # points (A4 minus 15mm left + right margins)

        # ── Custom styles ──────────────────────────────────────────
        def _style(name, **kw):
            return ParagraphStyle(name, parent=styles['Normal'], **kw)

        big_title = _style('GSTBigTitle',
            fontName='Helvetica-Bold', fontSize=22,
            textColor=dark_text, spaceAfter=6, alignment=TA_LEFT)

        company_style = _style('GSTCompany',
            fontName='Helvetica-Bold', fontSize=12,
            textColor=dark_text, spaceAfter=2, alignment=TA_LEFT)

        period_style = _style('GSTPeriod',
            fontName='Helvetica', fontSize=10,
            textColor=colors.Color(0.30, 0.30, 0.30),
            spaceAfter=2, alignment=TA_LEFT)

        reg_style = _style('GSTReg',
            fontName='Helvetica', fontSize=9,
            textColor=colors.Color(0.45, 0.45, 0.45),
            spaceAfter=0, alignment=TA_LEFT)

        section_hdr = _style('GSTSecHdr',
            fontName='Helvetica-Bold', fontSize=10,
            textColor=dark_text, spaceBefore=12, spaceAfter=4,
            alignment=TA_LEFT)

        box_num_style = _style('BoxNum',
            fontName='Helvetica-Bold', fontSize=9,
            textColor=dark_text, alignment=TA_LEFT)

        box_desc_style = _style('BoxDesc',
            fontName='Helvetica', fontSize=9,
            textColor=dark_text, alignment=TA_LEFT)

        box_desc_bold = _style('BoxDescBold',
            fontName='Helvetica-Bold', fontSize=9,
            textColor=dark_text, alignment=TA_LEFT)

        box_val_style = _style('BoxVal',
            fontName='Helvetica', fontSize=9,
            textColor=dark_text, alignment=TA_RIGHT)

        box_val_bold = _style('BoxValBold',
            fontName='Helvetica-Bold', fontSize=9,
            textColor=dark_text, alignment=TA_RIGHT)

        detail_label = _style('DetailLbl',
            fontName='Helvetica', fontSize=9,
            textColor=dark_text, alignment=TA_LEFT)

        detail_val = _style('DetailVal',
            fontName='Helvetica', fontSize=9,
            textColor=dark_text, alignment=TA_RIGHT)

        txn_title_style = _style('TxnTitle',
            fontName='Helvetica-Bold', fontSize=14,
            textColor=dark_blue, spaceAfter=4, alignment=TA_LEFT)

        group_title_style = _style('GroupTitle',
            fontName='Helvetica-Bold', fontSize=10,
            textColor=dark_blue, spaceBefore=12, spaceAfter=1,
            alignment=TA_LEFT)

        group_subtitle_style = _style('GroupSub',
            fontName='Helvetica', fontSize=9,
            textColor=colors.Color(0.45, 0.45, 0.45),
            spaceAfter=4, alignment=TA_LEFT)

        note_style = _style('GSTNote',
            fontName='Helvetica', fontSize=8,
            textColor=colors.Color(0.55, 0.55, 0.55))

        # ── Helper: format money ───────────────────────────────────
        def fmt(val):
            v = val if val else 0
            if v < 0:
                return f"({abs(v):,.2f})"
            return f"{v:,.2f}"

        # Box values
        b5  = boxes.get('box_5',  0)
        b6  = boxes.get('box_6',  0)
        b7  = boxes.get('box_7',  0)
        b8  = boxes.get('box_8',  0)
        b9  = boxes.get('box_9',  0)
        b10 = boxes.get('box_10', 0)
        b11 = boxes.get('box_11', 0)
        b12 = boxes.get('box_12', 0)
        b13 = boxes.get('box_13', 0)
        b14 = boxes.get('box_14', 0)
        b15 = boxes.get('box_15', 0)

        # ══════════════════════════════════════════════════════════
        # PAGE 1 — SUMMARY
        # ══════════════════════════════════════════════════════════

        # Shared header — explicit params from known GST result structure
        self._build_pdf_report_header(
            elements, styles,
            report_title='GST return',
            company_name=company_name,
            date_from=date_from,
            date_to=date_to,
            gst_number=gst_number,
        )
        elements.append(Spacer(1, 18))

        # ── Result banner (filled background like reference) ───────
        if b15 > 0:
            banner_label_text = "GST to pay"
            banner_bg = topay_red
            banner_fg = topay_red_text
        elif b15 < 0:
            banner_label_text = "GST refund"
            banner_bg = refund_green
            banner_fg = refund_green_text
        else:
            banner_label_text = "Nil"
            banner_bg = nil_grey_bg
            banner_fg = dark_text

        banner_lbl_st = _style('BannerLbl',
            fontName='Helvetica-Bold', fontSize=13,
            textColor=banner_fg, alignment=TA_LEFT)
        banner_amt_st = _style('BannerAmt',
            fontName='Helvetica-Bold', fontSize=16,
            textColor=banner_fg, alignment=TA_RIGHT)

        banner_data = [[
            Paragraph(banner_label_text, banner_lbl_st),
            Paragraph(fmt(abs(b15)), banner_amt_st),
        ]]
        banner_tbl = Table(banner_data, colWidths=[PAGE_W * 0.6, PAGE_W * 0.4])
        banner_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), banner_bg),
            ('VALIGN',     (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('LEFTPADDING',  (0, 0), (0, 0), 10),
            ('RIGHTPADDING', (-1, 0), (-1, 0), 10),
            ('ROUNDEDCORNERS', [3]),
        ]))
        elements.append(banner_tbl)
        elements.append(Spacer(1, 14))

        # ── Return details mini-table ──────────────────────────────
        elements.append(Paragraph("Return details", section_hdr))
        detail_data = [
            [Paragraph("Tax basis",   detail_label),
             Paragraph(f"{gst_basis} basis", detail_val)],
            [Paragraph("Late claims", detail_label),
             Paragraph("No transactions in this period", detail_val)],
        ]
        detail_tbl = Table(detail_data, colWidths=[PAGE_W * 0.55, PAGE_W * 0.45])
        detail_tbl.setStyle(TableStyle([
            ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING',    (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LINEABOVE',     (0, 0), (-1, 0),  0.5, border_grey),
            ('LINEBELOW',     (0, 0), (-1, -1), 0.5, border_grey),
        ]))
        elements.append(detail_tbl)
        elements.append(Spacer(1, 10))

        # ── Helper: build a box-row table section ──────────────────
        # rows = list of (box_str, description, value, is_bold)
        def _box_section(section_title, rows):
            out = []
            out.append(Paragraph(section_title, section_hdr))
            # Top separator line
            sep = Table([['']], colWidths=[PAGE_W])
            sep.setStyle(TableStyle([
                ('LINEABOVE', (0, 0), (-1, 0), 0.75, border_grey),
                ('TOPPADDING',    (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]))
            out.append(sep)

            for box_str, desc, value, bold in rows:
                ns = box_num_style
                ds = box_desc_bold if bold else box_desc_style
                vs = box_val_bold  if bold else box_val_style
                row_data = [[
                    Paragraph(box_str, ns),
                    Paragraph(desc, ds),
                    Paragraph(fmt(value), vs),
                ]]
                # Column widths: Box | Description | Value
                row_tbl = Table(row_data,
                                colWidths=[PAGE_W * 0.12,
                                           PAGE_W * 0.65,
                                           PAGE_W * 0.23])
                bg = light_grey if bold else colors.white
                row_tbl.setStyle(TableStyle([
                    ('BACKGROUND',    (0, 0), (-1, -1), bg),
                    ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING',    (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('LEFTPADDING',   (0, 0), (0, 0),   6),
                    ('LINEBELOW',     (0, 0), (-1, 0),  0.5, border_grey),
                ]))
                out.append(row_tbl)
            return out

        # ── Sales and Income (Boxes 5-10) ──────────────────────────
        elements.extend(_box_section("Sales and Income", [
            ("Box 5",  "Total sales and income",                         b5,  False),
            ("Box 6",  "Zero-rated supplies",                            b6,  False),
            ("Box 7",  "Net GST sales and income",                       b7,  False),
            ("Box 8",  "Total GST collected on sales and income",        b8,  False),
            ("Box 9",  "Any debit adjustments",                          b9,  False),
            ("Box 10", "Total GST collected for the period",             b10, True),
        ]))
        elements.append(Spacer(1, 6))

        # ── Purchases and Expenses (Boxes 11-15) ──────────────────
        elements.extend(_box_section("Purchases and Expenses", [
            ("Box 11", "Total purchases and expenses",                   b11, False),
            ("Box 12", "Total GST credits on purchases and expenses",    b12, False),
            ("Box 13", "Any credit adjustments",                         b13, False),
            ("Box 14", "Total GST credit",                               b14, False),
            ("Box 15", "GST Refund" if b15 <= 0 else "GST to Pay",      abs(b15), True),
        ]))

        # ══════════════════════════════════════════════════════════
        # PAGE 2+ — TRANSACTIONS
        # ══════════════════════════════════════════════════════════

        elements.append(PageBreak())
        elements.append(Paragraph("Transactions", txn_title_style))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph(company_name, company_style))
        elements.append(Paragraph(
            f"For the period {date_from} to {date_to}", period_style))
        elements.append(Spacer(1, 14))

        detailed = results.get('detailed_report', [])
        totals = results.get('detailed_totals', {})

        # Group transactions by type
        income_rows = []
        zero_rated_rows = []
        expense_rows = []
        no_gst_rows = []

        for row in detailed:
            income_gst  = row.get('income_gst', 0) or 0
            expense_gst = row.get('expense_gst', 0) or 0
            zero_rated  = row.get('zero_rated', 0) or 0

            if income_gst > 0:
                income_rows.append(row)
            elif zero_rated > 0:
                zero_rated_rows.append(row)
            elif expense_gst > 0:
                expense_rows.append(row)
            else:
                no_gst_rows.append(row)

        # Column widths: Date | Category | Details | Gross | Net | GST
        col_w = [58, 90, 170, 65, 65, 62]

        header_row_style = [
            ('FONTNAME',      (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE',      (0, 0), (-1, 0), 8),
            ('TEXTCOLOR',     (0, 0), (-1, 0), colors.Color(0.35, 0.35, 0.35)),
            ('BACKGROUND',    (0, 0), (-1, 0), colors.Color(0.93, 0.93, 0.93)),
            ('LINEBELOW',     (0, 0), (-1, 0), 0.75, border_grey),
            ('TOPPADDING',    (0, 0), (-1, 0), 5),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        ]

        def _build_txn_section(section_title, section_subtitle, rows):
            """Build a grouped transaction section and return flowables."""
            out = []
            out.append(Paragraph(section_title, group_title_style))
            out.append(Paragraph(section_subtitle, group_subtitle_style))

            data = [['Date', 'Category', 'Details', 'Gross', 'Net', 'GST']]

            sec_gross = sec_net = sec_gst = 0

            for row in rows:
                date_str = self._format_date(row.get('date', ''))
                category = (row.get('category', '') or 'Uncategorized')[:20]
                detail_text = (row.get('details', '') or '')[:38]

                gross = row.get('gross_amount', 0) or 0
                net   = row.get('net_amount',   0) or 0
                row_gst = (row.get('income_gst', 0) or 0) + \
                          (row.get('expense_gst', 0) or 0)

                sec_gross += gross
                sec_net   += net
                sec_gst   += row_gst

                data.append([date_str, category, detail_text,
                              fmt(gross), fmt(net), fmt(row_gst)])

            # Section total row
            data.append(['', '', 'Total',
                         fmt(sec_gross), fmt(sec_net), fmt(sec_gst)])

            tbl = Table(data, colWidths=col_w)
            tbl_style = list(header_row_style)
            tbl_style.extend([
                ('FONTNAME',      (0, 1), (-1, -2), 'Helvetica'),
                ('FONTSIZE',      (0, 1), (-1, -1), 8),
                ('ALIGN',         (3, 0), (-1, -1), 'RIGHT'),
                ('VALIGN',        (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING',    (0, 1), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 3),
                # Total row
                ('FONTNAME',      (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('LINEABOVE',     (0, -1), (-1, -1), 0.75, border_grey),
                ('LINEBELOW',     (0, -1), (-1, -1), 1.0,  dark_blue),
                ('BACKGROUND',    (0, -1), (-1, -1), light_grey),
            ])
            # Alternating row shading
            for i in range(1, len(data) - 1):
                if i % 2 == 0:
                    tbl_style.append(
                        ('BACKGROUND', (0, i), (-1, i), light_grey))
            tbl.setStyle(TableStyle(tbl_style))
            out.append(tbl)
            return out

        income_gst_total  = totals.get('income_gst',  b8)
        expense_gst_total = totals.get('expense_gst', b12)
        zero_rated_total  = totals.get('zero_rated',  b6)

        # Zero-rated income section (income with no GST)
        if zero_rated_rows:
            elements.extend(_build_txn_section(
                "Zero-Rated Income",
                f"Total zero-rated: {fmt(zero_rated_total)}",
                zero_rated_rows))

        # Standard GST income
        if income_rows:
            elements.extend(_build_txn_section(
                "15% GST on Income",
                f"Total GST collected: {fmt(income_gst_total)}",
                income_rows))

        # Expenses
        if expense_rows:
            elements.extend(_build_txn_section(
                "15% GST on Expenses",
                f"Total GST credits: {fmt(expense_gst_total)}",
                expense_rows))

        # No-GST transactions
        if no_gst_rows:
            elements.extend(_build_txn_section(
                "No GST",
                "Total GST 0.00",
                no_gst_rows))

        # GST Breakdown by Category - matches the on-screen
        # _format_gst_return's equivalent section, previously silently
        # dropped from the PDF (#453).
        by_category = results.get('by_category', [])
        if by_category:
            elements.append(Spacer(1, 16))
            elements.append(Paragraph("GST Breakdown by Category", section_hdr))

            cat_data = [['Category', 'Type', 'Count', 'Gross', 'GST', 'Net']]
            for cat in by_category:
                cat_name = (cat.get('category_name') or 'Uncategorized')[:28]
                cat_data.append([
                    cat_name,
                    cat.get('type', ''),
                    str(cat.get('transaction_count', 0) or 0),
                    fmt(cat.get('total_gross', 0) or 0),
                    fmt(cat.get('total_gst', 0) or 0),
                    fmt(cat.get('total_net', 0) or 0),
                ])

            cat_col_w = [140, 90, 50, 75, 75, 75]
            cat_table = Table(cat_data, colWidths=cat_col_w)
            cat_style = list(header_row_style)
            cat_style.extend([
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 1), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 3),
            ])
            for i in range(1, len(cat_data)):
                if i % 2 == 0:
                    cat_style.append(
                        ('BACKGROUND', (0, i), (-1, i), light_grey))
            cat_table.setStyle(TableStyle(cat_style))
            elements.append(cat_table)

        elements.append(Spacer(1, 16))
        elements.append(Paragraph(
            "Only transactions which affect the GST return are shown.",
            note_style))

        return elements

    def _build_pdf_trial_balance(self, results, elements,
                                 title_style, header_style, styles):
        """Build Trial Balance PDF content matching reference format"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle

        header = results.get('header', {})
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        # ── Header using shared builder ────────────────────────────
        company_info = self.get_report_company_info()
        self._build_pdf_report_header(
            elements, styles,
            report_title='Cash Trial Balance',
            company_name=company_info.get('company_name', ''),
            date_from=date_from,
            date_to=date_to,
            gst_number=company_info.get('trd_no', ''),
        )
        elements.append(Spacer(1, 16))

        # Main table data
        data = [['Category', 'Debits', 'Credits']]

        # Income section
        income_start = len(data)
        data.append(['Income', '', ''])
        for item in results.get('income', []):
            cat = (item.get('category_name') or 'Uncategorized')[:30]
            credit = item.get('net_income', 0)
            data.append([f"    {cat}", '', f"{credit:,.2f}"])
        income_total = results.get('income_total', 0)
        income_total_row = len(data)
        data.append(['    Income Total', '', f"{income_total:,.2f}"])

        # Expense section
        expense_start = len(data)
        data.append(['Expense', '', ''])
        for item in results.get('expense', []):
            cat = (item.get('category_name') or 'Uncategorized')[:30]
            debit = item.get('net_expense', 0)
            data.append([f"    {cat}", f"{debit:,.2f}", ''])
        expense_total = results.get('expense_total', 0)
        expense_total_row = len(data)
        data.append(['    Expense Total', f"{expense_total:,.2f}", ''])

        # Balance Sheet section (if any)
        balance_sheet = results.get('balance_sheet', [])
        bs_start = -1
        bs_total_row = -1
        if balance_sheet:
            bs_start = len(data)
            data.append(['Balance Sheet', '', ''])
            for item in balance_sheet:
                cat = (item.get('category_name') or 'Uncategorized')[:30]
                debit = item.get('debit', 0) or 0
                credit = item.get('credit', 0) or 0
                if debit or credit:
                    debit_str = f"{debit:,.2f}" if debit else ''
                    credit_str = f"{credit:,.2f}" if credit else ''
                    data.append([f"    {cat}", debit_str, credit_str])
            bs_debit_total = results.get('balance_sheet_total', 0)
            bs_credit_total = results.get('balance_sheet_credit_total', 0)
            if bs_debit_total or bs_credit_total:
                bs_total_row = len(data)
                debit_str = f"{bs_debit_total:,.2f}" if bs_debit_total else ''
                credit_str = f"{bs_credit_total:,.2f}" if bs_credit_total else ''
                data.append(['    Balance Sheet Total', debit_str, credit_str])

        # GST and Bank Movement rows - shown whenever non-zero (not just
        # positive): all three feed straight into total_debits/total_credits
        # below regardless of sign, so hiding a negative value here means
        # the printed lines silently stop reconciling against Grand Total.
        gst_sales = results.get('gst_on_sales', 0)
        gst_expenses = results.get('gst_on_expenses', 0)
        bank_movement = results.get('bank_movement', 0)

        if gst_sales:
            data.append(['GST on Sales / Income', '', f"{gst_sales:,.2f}"])
        if gst_expenses:
            data.append(['GST on Expenses', f"{gst_expenses:,.2f}", ''])
        if bank_movement:
            data.append(['Movement in Bank Balance', f"{bank_movement:,.2f}", ''])

        # Grand Total
        total_debits = results.get('total_debits', 0)
        total_credits = results.get('total_credits', 0)
        grand_total_row = len(data)
        data.append(['Grand Total:', f"{total_debits:,.2f}", f"{total_credits:,.2f}"])

        # Build table
        table = Table(data, colWidths=[250, 100, 100])

        style_commands = [
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),

            # Default font
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),

            # Section headers (Income, Expense, Balance Sheet) - bold underline
            ('FONTNAME', (0, income_start), (0, income_start), 'Helvetica-Bold'),
            ('FONTNAME', (0, expense_start), (0, expense_start), 'Helvetica-Bold'),

            # Section totals - bold with line above
            ('FONTNAME', (0, income_total_row), (-1, income_total_row),
             'Helvetica-Bold'),
            ('LINEABOVE', (2, income_total_row), (2, income_total_row),
             0.5, colors.black),
            ('FONTNAME', (0, expense_total_row), (-1, expense_total_row),
             'Helvetica-Bold'),
            ('LINEABOVE', (1, expense_total_row), (1, expense_total_row),
             0.5, colors.black),

            # Grand total row
            ('FONTNAME', (0, grand_total_row), (-1, grand_total_row),
             'Helvetica-Bold'),
            ('LINEABOVE', (1, grand_total_row), (-1, grand_total_row),
             0.5, colors.black),
            ('LINEBELOW', (1, grand_total_row), (-1, grand_total_row),
             1.5, colors.black),
        ]

        # Add balance sheet styling if present
        if bs_start > 0:
            style_commands.append(
                ('FONTNAME', (0, bs_start), (0, bs_start), 'Helvetica-Bold'))
            if bs_total_row > 0:
                style_commands.append(
                    ('FONTNAME', (0, bs_total_row), (-1, bs_total_row),
                     'Helvetica-Bold'))
                style_commands.append(
                    ('LINEABOVE', (1, bs_total_row), (1, bs_total_row),
                     0.5, colors.black))

        table.setStyle(TableStyle(style_commands))
        elements.append(table)
        elements.append(Spacer(1, 15))

        # Balance Status - matches the on-screen _format_trial_balance
        # (the single most important line of this report: whether the
        # books actually balance).
        is_balanced = results.get('is_balanced', False)
        diff = abs(total_debits - total_credits)
        if is_balanced:
            status_text = "Balance Status: BALANCED"
            status_color = colors.black
        else:
            status_text = f"Balance Status: OUT OF BALANCE by {diff:,.2f}"
            status_color = colors.HexColor('#8b0000')
        status_style = ParagraphStyle(
            'BalanceStatus', parent=styles['Normal'], fontSize=11,
            fontName='Helvetica-Bold', textColor=status_color,
        )
        elements.append(Paragraph(status_text, status_style))
        elements.append(Spacer(1, 12))

        # Footer note
        footer_style = ParagraphStyle(
            'Footer', parent=styles['Normal'], fontSize=8, textColor=colors.grey
        )
        elements.append(Paragraph(
            "Note: This is a cash trial balance report showing transactions "
            "through the bank account in the selected period.",
            footer_style
        ))

        return elements

    def _build_pdf_detailed(self, results, elements, title_style, header_style, styles):
        """Build Detailed Report PDF content"""
        from reportlab.platypus import Paragraph, Spacer

        # ── Header using shared builder ────────────────────────────
        company_info = self.get_report_company_info()
        header = results.get('header', {})
        self._build_pdf_report_header(
            elements, styles,
            report_title='Detailed Transaction Report',
            company_name=company_info.get('company_name', ''),
            date_from=self._format_date(header.get('date_from',
                       getattr(self, '_current_date_from', ''))),
            date_to=self._format_date(header.get('date_to',
                     getattr(self, '_current_date_to', ''))),
            gst_number=company_info.get('trd_no', ''),
        )
        elements.append(Spacer(1, 16))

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
                cat_total = cat_gst = cat_gross = 0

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
                    cat_gross += trans.get('gross_amount', 0)

                data.append(['Subtotal', '', f"{cat_total:,.2f}", f"{cat_gst:,.2f}", f"{cat_gross:,.2f}"])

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
        net_movement = grand_totals.get('net_movement', 0)
        net_label = "Net Profit" if net_movement >= 0 else "Net Loss"
        summary_data = [
            ['Total Income', f"{grand_totals.get('total_income', 0):,.2f}"],
            ['Total Expense', f"{grand_totals.get('total_expense', 0):,.2f}"],
            ['Total GST', f"{grand_totals.get('total_gst', 0):,.2f}"],
            [net_label, f"{abs(net_movement):,.2f}"]
        ]
        summary_table = Table(summary_data, colWidths=[150, 100])
        summary_table.setStyle(TableStyle([
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        elements.append(summary_table)
        return elements

    def _build_pdf_audit_trail(self, results, elements,
                               title_style, header_style, styles):
        """Build Audit Trial PDF content matching reference format"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle

        header = results.get('header', {})
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        # ── Header using shared builder ────────────────────────────
        company_info = self.get_report_company_info()
        _co_name = (results.get('company_info', {}).get('company_name') or
                    company_info.get('company_name', ''))
        _gst_no  = (results.get('company_info', {}).get('trd_no') or
                    company_info.get('trd_no', ''))
        self._build_pdf_report_header(
            elements, styles,
            report_title='Audit Trail',
            company_name=_co_name,
            date_from=date_from,
            date_to=date_to,
            gst_number=_gst_no,
        )
        elements.append(Spacer(1, 16))

        # Column headers matching reference
        data = [[
            'Date', 'Ref', 'Category', 'Notes',
            'Income', 'Expense', 'GST', 'GST Amt', 'Net Amt', 'Bank Balance'
        ]]

        # Reconciled Transactions section header
        data.append(['Reconciled Transactions', '', '', '', '', '', '', '', '', ''])

        transactions = results.get('transactions', [])
        for trans in transactions:
            income = trans.get('income', 0) or 0
            expense = trans.get('expense', 0) or 0
            gst_rate = trans.get('gst_rate', 0) or 0
            gst_amt = trans.get('gst_amount', 0) or 0
            net_amt = trans.get('net_amount', 0) or 0
            balance = trans.get('bank_balance', 0) or 0

            # Format values
            income_str = f"{income:,.2f}" if income > 0 else ""
            expense_str = f"{expense:,.2f}" if expense > 0 else ""
            gst_str = f"{int(gst_rate)}%"

            # Expense amounts in parentheses
            if expense > 0:
                gst_amt_str = f"({abs(gst_amt):,.2f})"
                net_amt_str = f"({abs(net_amt):,.2f})"
            else:
                gst_amt_str = f"{gst_amt:,.2f}" if gst_amt else "0.00"
                net_amt_str = f"{net_amt:,.2f}"

            bal_str = f"({abs(balance):,.2f})" if balance < 0 else f"{balance:,.2f}"

            data.append([
                self._format_date(trans.get('date', '')),
                (trans.get('ref', '') or '')[:6],
                (trans.get('category_name', '') or '')[:15],
                (trans.get('notes', '') or '')[:20],
                income_str,
                expense_str,
                gst_str,
                gst_amt_str,
                net_amt_str,
                bal_str
            ])

        # Grand Totals row
        totals = results.get('totals', {})
        total_income = totals.get('total_income', 0)
        total_expense = totals.get('total_expense', 0)
        income_gst = totals.get('income_gst', 0)
        expense_gst = totals.get('expense_gst', 0)
        income_net = totals.get('income_net', 0)
        expense_net = totals.get('expense_net', 0)
        ending = results.get('ending_balance', 0)

        end_str = f"({abs(ending):,.2f})" if ending < 0 else f"{ending:,.2f}"

        # Two rows, matching the on-screen layout exactly: income GST/Net on
        # the Grand Totals row, expense GST/Net (parenthesized) on a second
        # row directly below it. Netting these into one figure (as before)
        # made the PDF disagree with the screen preview of the same report.
        exp_gst_str = f"({expense_gst:,.2f})" if expense_gst > 0 else "0.00"
        exp_net_str = f"({expense_net:,.2f})" if expense_net > 0 else "0.00"

        data.append([
            'Grand Totals', '', '', '',
            f"{total_income:,.2f}",
            f"{total_expense:,.2f}",
            '',
            f"{income_gst:,.2f}",
            f"{income_net:,.2f}",
            end_str
        ])
        data.append(['', '', '', '', '', '', '', exp_gst_str, exp_net_str, ''])

        # Build table with narrower columns
        col_widths = [50, 35, 60, 80, 50, 50, 30, 45, 50, 55]
        table = Table(data, colWidths=col_widths)

        style_commands = [
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),

            # Section header row
            ('FONTNAME', (0, 1), (0, 1), 'Helvetica-Bold'),
            ('SPAN', (0, 1), (3, 1)),

            # Default formatting
            ('FONTNAME', (0, 2), (-1, -2), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('ALIGN', (4, 0), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),

            # Grand total rows (income GST/Net, then expense GST/Net below)
            ('FONTNAME', (0, -2), (-1, -1), 'Helvetica-Bold'),
            ('LINEABOVE', (4, -2), (-1, -2), 0.5, colors.black),
            ('LINEBELOW', (4, -1), (-1, -1), 1.5, colors.black),
        ]

        table.setStyle(TableStyle(style_commands))
        elements.append(table)
        elements.append(Spacer(1, 10))

        # No inline page-count footer here: NumberedCanvas (see
        # _create_numbered_canvas, applied to every PDF report by the
        # shared build() call) already draws an accurate "page/total" and
        # print-date footer on every physical page. A hardcoded "Page 1 of
        # 1" Paragraph duplicated that and was wrong on any multi-page
        # audit trail.

        return elements

    def _build_pdf_chart_of_accounts(self, results, elements,
                                     title_style, header_style, styles):
        """Build Chart of Accounts PDF content with comprehensive layout"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

        header = results.get('header', {})
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        # ── Header using shared builder ────────────────────────────
        company_info = self.get_report_company_info()
        self._build_pdf_report_header(
            elements, styles,
            report_title='Chart of Accounts',
            company_name=(results.get('company_info', {}).get('company_name') or
                          company_info.get('company_name', '')),
            date_from=date_from,
            date_to=date_to,
            gst_number=(results.get('company_info', {}).get('trd_no') or
                        company_info.get('trd_no', '')),
        )
        elements.append(Spacer(1, 16))

        # Column headers
        data = [['Code', 'Category Name', 'GST', 'Trans', 'Amount', 'Status']]

        # Track section header rows for styling
        section_rows = []
        subtotal_rows = []

        # Income categories
        income_cats = results.get('income', [])
        income_stats = results.get('income_stats', {})
        if income_cats:
            section_rows.append(len(data))
            data.append(['', 'INCOME ACCOUNTS (4000-4999)', '', '', '', ''])
            for cat in income_cats:
                data.append([
                    str(cat.get('account_code', '')),
                    cat['name'][:30],
                    f"{cat['gst_percentage']:.0f}%",
                    str(cat.get('transaction_count', 0) or 0),
                    self._format_currency(cat.get('total_amount', 0) or 0, False),
                    cat.get('status', 'Inactive')
                ])
            subtotal_rows.append(len(data))
            data.append([
                '',
                f"Income Total ({income_stats.get('category_count', 0)})",
                '',
                str(income_stats.get('transaction_count', 0)),
                self._format_currency(income_stats.get('total_amount', 0), False),
                ''
            ])

        # Expense categories
        expense_cats = results.get('expense', [])
        expense_stats = results.get('expense_stats', {})
        if expense_cats:
            section_rows.append(len(data))
            data.append(['', 'EXPENSE ACCOUNTS (5000-5999)', '', '', '', ''])
            for cat in expense_cats:
                data.append([
                    str(cat.get('account_code', '')),
                    cat['name'][:30],
                    f"{cat['gst_percentage']:.0f}%",
                    str(cat.get('transaction_count', 0) or 0),
                    self._format_currency(cat.get('total_amount', 0) or 0, False),
                    cat.get('status', 'Inactive')
                ])
            subtotal_rows.append(len(data))
            data.append([
                '',
                f"Expense Total ({expense_stats.get('category_count', 0)})",
                '',
                str(expense_stats.get('transaction_count', 0)),
                self._format_currency(expense_stats.get('total_amount', 0), False),
                ''
            ])

        # Balance sheet categories
        bs_cats = results.get('balance_sheet', [])
        bs_stats = results.get('balance_sheet_stats', {})
        if bs_cats:
            section_rows.append(len(data))
            data.append(['', 'BALANCE SHEET ACCOUNTS', '', '', '', ''])
            for cat in bs_cats:
                data.append([
                    str(cat.get('account_code', '')),
                    cat['name'][:30],
                    f"{cat['gst_percentage']:.0f}%",
                    str(cat.get('transaction_count', 0) or 0),
                    self._format_currency(cat.get('total_amount', 0) or 0, False),
                    cat.get('status', 'Inactive')
                ])
            subtotal_rows.append(len(data))
            data.append([
                '',
                f"Balance Sheet Total ({bs_stats.get('category_count', 0)})",
                '',
                str(bs_stats.get('transaction_count', 0)),
                self._format_currency(bs_stats.get('total_amount', 0), False),
                ''
            ])

        # Grand total
        total = results.get('total_categories', 0)
        total_trans = (
            income_stats.get('transaction_count', 0) +
            expense_stats.get('transaction_count', 0) +
            bs_stats.get('transaction_count', 0)
        )
        data.append(['', '', '', '', '', ''])
        grand_total_row = len(data)
        data.append([
            '', f'Grand Total: {total} Categories', '', str(total_trans), '', ''
        ])

        # Create table
        table = Table(data, colWidths=[40, 180, 40, 45, 80, 55])

        style_commands = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
            ('ALIGN', (2, 0), (3, -1), 'CENTER'),
            ('ALIGN', (4, 0), (4, -1), 'RIGHT'),
            ('ALIGN', (5, 0), (5, -1), 'CENTER'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            # Grand total styling
            ('LINEABOVE', (0, grand_total_row), (-1, grand_total_row),
             0.5, colors.black),
            ('LINEBELOW', (0, grand_total_row), (-1, grand_total_row),
             1.5, colors.black),
            ('FONTNAME', (0, grand_total_row), (-1, grand_total_row),
             'Helvetica-Bold'),
        ]

        # Style section headers
        for row_idx in section_rows:
            style_commands.append(
                ('FONTNAME', (1, row_idx), (1, row_idx), 'Helvetica-Bold')
            )
            style_commands.append(
                ('BACKGROUND', (0, row_idx), (-1, row_idx),
                 colors.Color(0.95, 0.95, 0.95))
            )

        # Style subtotal rows
        for row_idx in subtotal_rows:
            style_commands.append(
                ('FONTNAME', (0, row_idx), (-1, row_idx), 'Helvetica-Bold')
            )
            style_commands.append(
                ('LINEABOVE', (0, row_idx), (-1, row_idx), 0.5, colors.grey)
            )

        table.setStyle(TableStyle(style_commands))
        elements.append(table)

        # Legend
        elements.append(Spacer(1, 10))
        active_total = (
            income_stats.get('active_count', 0) +
            expense_stats.get('active_count', 0) +
            bs_stats.get('active_count', 0)
        )
        inactive_total = total - active_total
        legend_style = styles['Normal']
        elements.append(Paragraph(
            f"Active: {active_total} categories | "
            f"Inactive: {inactive_total} categories",
            legend_style
        ))

        return elements

    def _build_pdf_cash_flow(self, results, elements,
                             title_style, header_style, styles):
        """Build Cash Flow Statement PDF content"""
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle

        header = results.get('header', {})
        date_from = self._format_date(header.get('date_from', ''))
        date_to = self._format_date(header.get('date_to', ''))

        # ── Header using shared builder ────────────────────────────
        company_info = self.get_report_company_info()
        self._build_pdf_report_header(
            elements, styles,
            report_title='Cash Flow Statement',
            company_name=(results.get('company_info', {}).get('company_name') or
                          company_info.get('company_name', '')),
            date_from=date_from,
            date_to=date_to,
            gst_number=(results.get('company_info', {}).get('trd_no') or
                        company_info.get('trd_no', '')),
        )
        elements.append(Spacer(1, 16))

        # Build main cash flow table
        data = [['Description', 'Amount']]

        # Opening balance
        opening = results.get('opening_balance', 0)
        data.append(['Opening Cash Balance', self._format_currency(opening)])

        # Operating Activities section
        data.append(['', ''])
        data.append(['Cash Flows from Operating Activities', ''])

        operating = results.get('operating', {})
        income_by_cat = operating.get('income_by_category', {})
        expense_by_cat = operating.get('expense_by_category', {})

        if income_by_cat:
            data.append(['  Cash Received:', ''])
            for cat, amount in sorted(income_by_cat.items()):
                data.append([f'    {cat[:40]}', self._format_currency(amount)])
            total_income = operating.get('total_income', 0)
            data.append([
                '  Total Cash Received',
                self._format_currency(total_income)
            ])

        if expense_by_cat:
            data.append(['  Cash Paid:', ''])
            for cat, amount in sorted(expense_by_cat.items()):
                data.append([
                    f'    {cat[:40]}',
                    f'({self._format_currency(amount, False)})'
                ])
            total_expense = operating.get('total_expense', 0)
            data.append([
                '  Total Cash Paid',
                f'({self._format_currency(total_expense, False)})'
            ])

        net_operating = results.get('net_operating', 0)
        data.append([
            'Net Cash from Operating Activities',
            self._format_currency(net_operating)
        ])

        # Investing Activities section
        data.append(['', ''])
        data.append(['Cash Flows from Investing Activities', ''])

        investing = results.get('investing', {})
        inflow_by_cat = investing.get('inflow_by_category', {})
        outflow_by_cat = investing.get('outflow_by_category', {})

        if inflow_by_cat:
            for cat, amount in sorted(inflow_by_cat.items()):
                data.append([f'  {cat[:42]}', self._format_currency(amount)])
        if outflow_by_cat:
            for cat, amount in sorted(outflow_by_cat.items()):
                data.append([
                    f'  {cat[:42]}',
                    f'({self._format_currency(amount, False)})'
                ])

        if not inflow_by_cat and not outflow_by_cat:
            data.append(['  (No investing activities)', ''])

        net_investing = results.get('net_investing', 0)
        data.append([
            'Net Cash from Investing Activities',
            self._format_currency(net_investing)
        ])

        # Financing Activities section
        data.append(['', ''])
        data.append(['Cash Flows from Financing Activities', ''])

        financing = results.get('financing', {})
        fin_inflow = financing.get('inflow_by_category', {})
        fin_outflow = financing.get('outflow_by_category', {})

        if fin_inflow:
            for cat, amount in sorted(fin_inflow.items()):
                data.append([f'  {cat[:42]}', self._format_currency(amount)])
        if fin_outflow:
            for cat, amount in sorted(fin_outflow.items()):
                data.append([
                    f'  {cat[:42]}',
                    f'({self._format_currency(amount, False)})'
                ])

        if not fin_inflow and not fin_outflow:
            data.append(['  (No financing activities)', ''])

        net_financing = results.get('net_financing', 0)
        data.append([
            'Net Cash from Financing Activities',
            self._format_currency(net_financing)
        ])

        # Summary section
        data.append(['', ''])
        total_net = results.get('total_net_cash_flow', 0)
        data.append([
            'Net Increase/(Decrease) in Cash',
            self._format_currency(total_net)
        ])
        data.append(['Opening Cash Balance', self._format_currency(opening)])

        closing = results.get('closing_balance', 0)
        data.append(['Closing Cash Balance', self._format_currency(closing)])

        # Create table
        table = Table(data, colWidths=[350, 100])

        # Find section header rows for styling
        section_rows = []
        subtotal_rows = []
        summary_start = len(data) - 3

        for i, row in enumerate(data):
            if row[0].startswith('Cash Flows from'):
                section_rows.append(i)
            if row[0].startswith('Net Cash from') or row[0] == 'Net Increase/(Decrease) in Cash':
                subtotal_rows.append(i)

        style_commands = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            ('LINEBELOW', (0, 1), (-1, 1), 0.5, colors.grey),
            # Closing balance double line
            ('LINEABOVE', (0, -1), (-1, -1), 0.5, colors.black),
            ('LINEBELOW', (0, -1), (-1, -1), 1.5, colors.black),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            # Summary block (Net Increase/(Decrease), Opening, Closing
            # Balance) - shaded as one unit, matching section headers'
            # background treatment elsewhere in this table.
            ('BACKGROUND', (0, summary_start), (-1, -1),
             colors.Color(0.95, 0.95, 0.95)),
        ]

        # Style section headers
        for row_idx in section_rows:
            style_commands.append(
                ('FONTNAME', (0, row_idx), (0, row_idx), 'Helvetica-Bold')
            )
            style_commands.append(
                ('BACKGROUND', (0, row_idx), (-1, row_idx),
                 colors.Color(0.95, 0.95, 0.95))
            )

        # Style subtotal rows
        for row_idx in subtotal_rows:
            style_commands.append(
                ('FONTNAME', (0, row_idx), (-1, row_idx), 'Helvetica-Bold')
            )
            style_commands.append(
                ('LINEABOVE', (0, row_idx), (-1, row_idx), 0.5, colors.grey)
            )

        table.setStyle(TableStyle(style_commands))
        elements.append(table)
        return elements

    def _go_back(self):
        """Return to previous screen"""
        if self.return_callback:
            self.return_callback()
        else:
            self.destroy()
