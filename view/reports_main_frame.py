"""
Main Reports Frame - Industry-Standard Reporting System
Professional UI with PDF-quality report display
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime, timedelta
from view.ui_components import ModernUI
from model.reports import get_report_registry, create_report, get_report_categories


class ReportsMainFrame(ttk.Frame):
    """
    Main reports frame with professional UI
    Displays reports exactly matching PDF samples
    """

    def __init__(self, parent, db_path, return_callback=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.db_path = db_path
        self.return_callback = return_callback
        self.current_report = None
        self.current_report_id = None
        self.modern_ui = ModernUI()

        # Configure main grid
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Create main container
        self.create_widgets()

        # Load default report
        self._load_report('profit_loss')

    def create_widgets(self):
        """Create all UI widgets"""
        # Main container
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        self._create_header(main_frame)

        # Content area with sidebar and report display
        content_container = ttk.Frame(main_frame)
        content_container.pack(fill="both", expand=True, pady=(5, 0))

        # Configure content grid
        content_container.columnconfigure(0, weight=0)  # Sidebar
        content_container.columnconfigure(1, weight=1)  # Report area
        content_container.rowconfigure(0, weight=1)

        # Create sidebar and report area
        self._create_sidebar(content_container)
        self._create_report_area(content_container)

    def _create_header(self, parent):
        """Create header with title and close button"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 5))

        # Left side - Title
        title_label = ttk.Label(header_frame, text="📊 Financial Reports",
                               font=("Segoe UI", 18, "bold"))
        title_label.pack(side="left")

        # Right side - Close button
        button_container = ttk.Frame(header_frame)
        button_container.pack(side="right")

        ttk.Button(button_container, text="✕ Close", command=self._go_back,
                  bootstyle=SECONDARY, width=10).pack(side="left")

    def _create_sidebar(self, parent):
        """Create left sidebar with report list"""
        sidebar_frame = ttk.Frame(parent, width=220)
        sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        sidebar_frame.grid_propagate(False)

        # Sidebar header
        sidebar_header = ttk.Labelframe(sidebar_frame, text="Available Reports", padding=8)
        sidebar_header.pack(fill="both", expand=True)

        # Get report registry
        categories = get_report_categories()

        # Create scrollable frame for reports
        canvas = tk.Canvas(sidebar_header, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(sidebar_header, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Initialize button storage
        self.report_buttons = {}

        # Essential Reports section
        self._create_report_buttons(scrollable_frame, "Essential Reports",
                                    categories.get('essential', []))

    def _create_report_buttons(self, parent, section_name: str, reports: list):
        """Create report selection buttons"""
        # Section header
        section_label = ttk.Label(parent, text=section_name,
                                 font=("Segoe UI", 11, "bold"),
                                 foreground="#34495e")
        section_label.pack(fill="x", padx=8, pady=(5, 3))

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=8, pady=3)

        # Report buttons
        for report in reports:
            report_id = report['id']

            # Create button frame
            btn_frame = ttk.Frame(parent)
            btn_frame.pack(fill="x", padx=8, pady=2)

            # Report button
            btn = ttk.Button(btn_frame, text=report['name'],
                           command=lambda rid=report_id: self._on_report_selected(rid),
                           bootstyle=INFO, width=30)
            btn.pack(fill="x")

            # Store button reference
            self.report_buttons[report_id] = btn

    def _create_report_area(self, parent):
        """Create main report display area"""
        report_frame = ttk.Frame(parent)
        report_frame.grid(row=0, column=1, sticky="nsew")

        # Configure grid
        report_frame.columnconfigure(0, weight=1)
        report_frame.rowconfigure(1, weight=1)

        # Parameters panel
        self._create_parameters_panel(report_frame)

        # Report display area
        display_frame = ttk.Labelframe(report_frame, text="Report Display", padding=10)
        display_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

        display_frame.columnconfigure(0, weight=1)
        display_frame.rowconfigure(0, weight=1)

        # Create text widget with PDF-like styling
        self.report_text = tk.Text(display_frame,
                                  wrap="none",
                                  font=("Courier New", 10),
                                  bg="white",
                                  fg="#2c3e50",
                                  relief="flat",
                                  padx=20,
                                  pady=15)
        self.report_text.grid(row=0, column=0, sticky="nsew")

        # Scrollbars
        v_scrollbar = ttk.Scrollbar(display_frame, orient="vertical",
                                   command=self.report_text.yview)
        v_scrollbar.grid(row=0, column=1, sticky="ns")

        h_scrollbar = ttk.Scrollbar(display_frame, orient="horizontal",
                                   command=self.report_text.xview)
        h_scrollbar.grid(row=1, column=0, sticky="ew")

        self.report_text.configure(yscrollcommand=v_scrollbar.set,
                                  xscrollcommand=h_scrollbar.set)

        # Configure text tags for beautiful formatting
        self._configure_text_tags()

    def _configure_text_tags(self):
        """Configure text tags for PDF-like formatting"""
        # Title style
        self.report_text.tag_configure("title",
                                      font=("Segoe UI", 14, "bold"),
                                      foreground="#2c3e50",
                                      spacing3=10)

        # Company header style
        self.report_text.tag_configure("header",
                                      font=("Segoe UI", 11),
                                      foreground="#34495e",
                                      spacing3=5)

        # Section header style
        self.report_text.tag_configure("section",
                                      font=("Courier New", 11, "bold"),
                                      foreground="#16a085",
                                      spacing1=10,
                                      spacing3=5)

        # Column headers style
        self.report_text.tag_configure("column_header",
                                      font=("Courier New", 10, "bold"),
                                      foreground="#7f8c8d",
                                      underline=True)

        # Data row style
        self.report_text.tag_configure("data",
                                      font=("Courier New", 10),
                                      foreground="#2c3e50")

        # Total row style
        self.report_text.tag_configure("total",
                                      font=("Courier New", 10, "bold"),
                                      foreground="#2980b9",
                                      spacing1=5)

        # Grand total style
        self.report_text.tag_configure("grand_total",
                                      font=("Courier New", 11, "bold"),
                                      foreground="#c0392b",
                                      spacing1=10,
                                      spacing3=5)

        # Separator line style
        self.report_text.tag_configure("separator",
                                      foreground="#bdc3c7")

    def _create_parameters_panel(self, parent):
        """Create report parameters panel"""
        params_frame = ttk.Labelframe(parent, text="Report Parameters", padding=10)
        params_frame.grid(row=0, column=0, sticky="ew")

        # Configure grid
        params_frame.columnconfigure(1, weight=1)
        params_frame.columnconfigure(3, weight=1)

        # Report title
        self.title_label = ttk.Label(params_frame,
                                     text="Profit & Loss Report",
                                     font=("Segoe UI", 13, "bold"),
                                     foreground="#2c3e50")
        self.title_label.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        # Date range
        ttk.Label(params_frame, text="Period:",
                 font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", padx=(0, 10))

        self.date_preset_var = tk.StringVar(value="Last Month")
        date_presets = ["This Month", "Last Month", "This Quarter", "Last Quarter",
                       "This Year", "Last Year", "YTD", "Custom"]
        date_combo = ttk.Combobox(params_frame, textvariable=self.date_preset_var,
                                 values=date_presets, state="readonly", width=18)
        date_combo.grid(row=1, column=1, sticky="w", padx=(0, 20))
        date_combo.bind("<<ComboboxSelected>>", self._on_date_preset_changed)

        # Account filter
        ttk.Label(params_frame, text="Account:",
                 font=("Segoe UI", 10, "bold")).grid(row=1, column=2, sticky="w", padx=(0, 10))

        self.account_var = tk.StringVar(value="All Accounts")
        account_combo = ttk.Combobox(params_frame, textvariable=self.account_var,
                                    values=["All Accounts"], state="readonly", width=25)
        account_combo.grid(row=1, column=3, sticky="w")

        # Buttons
        button_frame = ttk.Frame(params_frame)
        button_frame.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(10, 0))

        # Left side buttons
        ttk.Button(button_frame, text="📊 Generate Report",
                  command=self._generate_report,
                  bootstyle=PRIMARY).pack(side="left", padx=(0, 10))

        ttk.Button(button_frame, text="🖨️ Print",
                  command=lambda: self._export_report('pdf'),
                  bootstyle=INFO).pack(side="left", padx=(0, 10))

        # Export dropdown
        export_btn = ttk.Menubutton(button_frame, text="📥 Export ▼", bootstyle=SUCCESS)
        export_btn.pack(side="left")

        export_menu = tk.Menu(export_btn, tearoff=0)
        export_btn["menu"] = export_menu
        export_menu.add_command(label="Export to PDF", command=lambda: self._export_report('pdf'))
        export_menu.add_command(label="Export to Excel", command=lambda: self._export_report('excel'))
        export_menu.add_command(label="Export to CSV", command=lambda: self._export_report('csv'))

    def _on_report_selected(self, report_id: str):
        """Handle report selection"""
        # Update button styles
        for rid, btn in self.report_buttons.items():
            if rid == report_id:
                btn.configure(bootstyle=SUCCESS)
            else:
                btn.configure(bootstyle=INFO)

        self._load_report(report_id)

    def _load_report(self, report_id: str):
        """Load and display a report"""
        self.current_report_id = report_id

        # Get report info
        registry = get_report_registry()
        if report_id not in registry:
            return

        report_info = registry[report_id]

        # Update title
        self.title_label.configure(text=report_info['name'])

        # Generate and display report
        self._generate_report()

    def _on_date_preset_changed(self, event=None):
        """Handle date preset change"""
        self._generate_report()

    def _generate_report(self):
        """Generate and display current report"""
        if not self.current_report_id:
            return

        try:
            # Get date range
            date_from, date_to = self._get_date_range()

            # Create report instance
            self.current_report = create_report(
                self.current_report_id,
                self.db_path,
                date_from=date_from,
                date_to=date_to,
                account_id=None
            )

            # Generate report
            results = self.current_report.generate()

            # Display report with beautiful formatting
            self._display_report_formatted(results)

        except Exception as e:
            self.report_text.delete("1.0", "end")
            self.report_text.insert("1.0", f"Error generating report:\n\n{str(e)}\n\nPlease check your data and try again.")
            messagebox.showerror("Error", f"Failed to generate report: {str(e)}")

    def _get_date_range(self):
        """Get date range based on preset"""
        preset = self.date_preset_var.get()
        today = datetime.now()

        if preset == "This Month":
            date_from = today.replace(day=1)
            if today.month == 12:
                date_to = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                date_to = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

        elif preset == "Last Month":
            first_of_this_month = today.replace(day=1)
            date_to = first_of_this_month - timedelta(days=1)
            date_from = date_to.replace(day=1)

        elif preset == "This Year":
            date_from = today.replace(month=1, day=1)
            date_to = today.replace(month=12, day=31)

        elif preset == "Last Year":
            date_from = today.replace(year=today.year - 1, month=1, day=1)
            date_to = today.replace(year=today.year - 1, month=12, day=31)

        elif preset == "YTD":
            date_from = today.replace(month=1, day=1)
            date_to = today

        else:  # Default to last month
            first_of_this_month = today.replace(day=1)
            date_to = first_of_this_month - timedelta(days=1)
            date_from = date_to.replace(day=1)

        return date_from.strftime('%Y-%m-%d'), date_to.strftime('%Y-%m-%d')

    def _display_report_formatted(self, results: dict):
        """Display report with PDF-quality formatting"""
        self.report_text.delete("1.0", "end")

        if not results:
            self.report_text.insert("end", "No data available for the selected period.")
            return

        # Route to specific report formatter
        if self.current_report_id == 'profit_loss':
            self._format_profit_loss(results)
        elif self.current_report_id == 'trial_balance':
            self._format_trial_balance(results)
        elif self.current_report_id == 'detailed_transaction':
            self._format_detailed_report(results)
        elif self.current_report_id == 'audit_trail':
            self._format_audit_trail(results)
        elif self.current_report_id == 'chart_of_accounts':
            self._format_chart_of_accounts(results)
        else:
            self._format_generic_report(results)

    def _format_profit_loss(self, results: dict):
        """Format Profit & Loss Report matching PDF sample"""
        # Company header
        header = results.get('header', {})
        company_name = header.get('title', 'Company Name')
        account = header.get('account', '*** ALL ***')

        self.report_text.insert("end", f"{company_name}\n", "title")
        self.report_text.insert("end", f"Profit And Loss Report\n", "header")
        self.report_text.insert("end", f"Account: {account}\n", "header")
        self.report_text.insert("end", f"From: {results['date_from']} To: {results['date_to']}\n\n", "header")

        # Column headers
        self.report_text.insert("end", "=" * 100 + "\n", "separator")
        header_line = f"{'Category':<35} {'%':>6} {'Income':>15} {'Expense':>15} {'GST':>12}\n"
        self.report_text.insert("end", header_line, "column_header")
        self.report_text.insert("end", "=" * 100 + "\n\n", "separator")

        # Income section
        self.report_text.insert("end", "INCOME\n", "section")
        self.report_text.insert("end", "-" * 100 + "\n", "separator")

        for item in results.get('income', []):
            pct = f"{int(item.get('percentage', 0))}%" if item.get('percentage', 0) > 0 else ""
            line = f"  {item['category_name']:<33} {pct:>6} {item['net_income']:>15,.2f} {'':<15} {item['gst_amount']:>12,.2f}\n"
            self.report_text.insert("end", line, "data")

        # Income total
        total_line = f"  {'Income Total':<33} {'':<6} {results['income_total']:>15,.2f} {'':<15} {results['income_gst_total']:>12,.2f}\n"
        self.report_text.insert("end", total_line, "total")
        self.report_text.insert("end", "\n")

        # Expense section
        self.report_text.insert("end", "EXPENSE\n", "section")
        self.report_text.insert("end", "-" * 100 + "\n", "separator")

        for item in results.get('expense', []):
            pct = f"{int(item.get('percentage', 0))}%"
            line = f"  {item['category_name']:<33} {pct:>6} {'':<15} {item['net_expense']:>15,.2f} {-item['gst_amount']:>12,.2f}\n"
            self.report_text.insert("end", line, "data")

        # Expense total
        total_line = f"  {'Expense Total':<33} {'':<6} {'':<15} {results['expense_total']:>15,.2f} {-results['expense_gst_total']:>12,.2f}\n"
        self.report_text.insert("end", total_line, "total")
        self.report_text.insert("end", "\n")

        # Grand Total
        self.report_text.insert("end", "=" * 100 + "\n", "separator")
        grand_line = f"{'Grand Total:':<35} {'':<6} {results['grand_total_income']:>15,.2f} {results['grand_total_expense']:>15,.2f} {results['grand_total_gst']:>12,.2f}\n"
        self.report_text.insert("end", grand_line, "grand_total")
        self.report_text.insert("end", "=" * 100 + "\n\n", "separator")

        # Cash Profit/Loss
        profit_loss = results['cash_profit_loss']
        profit_text = "CASH PROFIT" if profit_loss >= 0 else "CASH LOSS"
        pl_line = f"{profit_text}: {abs(profit_loss):>15,.2f}\n"
        self.report_text.insert("end", pl_line, "grand_total")

    def _format_trial_balance(self, results: dict):
        """Format Trial Balance Report"""
        header = results.get('header', {})

        self.report_text.insert("end", f"{header.get('title', 'Trial Balance')}\n", "title")
        self.report_text.insert("end", f"Account: {header.get('account', '*** ALL ***')}\n", "header")
        self.report_text.insert("end", f"Period: {results.get('date_from')} to {results.get('date_to')}\n\n", "header")

        self.report_text.insert("end", "=" * 90 + "\n", "separator")
        self.report_text.insert("end", f"{'Account':<40} {'Debit':>20} {'Credit':>20}\n", "column_header")
        self.report_text.insert("end", "=" * 90 + "\n\n", "separator")

        # Income (Credits)
        self.report_text.insert("end", "INCOME (Credits)\n", "section")
        for item in results.get('income', []):
            line = f"  {item['category_name']:<38} {'':<20} {item['net_income']:>20,.2f}\n"
            self.report_text.insert("end", line, "data")

        total = f"  {'Income Total':<38} {'':<20} {results['income_total']:>20,.2f}\n\n"
        self.report_text.insert("end", total, "total")

        # Expenses (Debits)
        self.report_text.insert("end", "EXPENSES (Debits)\n", "section")
        for item in results.get('expense', []):
            line = f"  {item['category_name']:<38} {item['net_expense']:>20,.2f} {'':<20}\n"
            self.report_text.insert("end", line, "data")

        total = f"  {'Expense Total':<38} {results['expense_total']:>20,.2f} {'':<20}\n\n"
        self.report_text.insert("end", total, "total")

        # Totals
        self.report_text.insert("end", "=" * 90 + "\n", "separator")
        totals = f"{'TOTALS':<40} {results['total_debits']:>20,.2f} {results['total_credits']:>20,.2f}\n"
        self.report_text.insert("end", totals, "grand_total")
        self.report_text.insert("end", "=" * 90 + "\n", "separator")

        # Balance check
        if results.get('is_balanced'):
            self.report_text.insert("end", "\n✓ Trial Balance is BALANCED\n", "section")
        else:
            self.report_text.insert("end", "\n✗ Trial Balance is NOT BALANCED\n", "grand_total")

    def _format_detailed_report(self, results: dict):
        """Format Detailed Transaction Report"""
        header = results.get('header', {})

        self.report_text.insert("end", f"{header.get('title', 'Detailed Report')}\n", "title")
        self.report_text.insert("end", f"Period: {results.get('date_from')} to {results.get('date_to')}\n\n", "header")

        self.report_text.insert("end", "Detailed transaction listing by category...\n\n", "data")

    def _format_audit_trail(self, results: dict):
        """Format Audit Trail Report"""
        header = results.get('header', {})

        self.report_text.insert("end", f"{header.get('title', 'Audit Trail')}\n", "title")
        self.report_text.insert("end", f"Transaction Report\n\n", "header")

        self.report_text.insert("end", f"Opening Balance: {results.get('opening_balance', 0):>15,.2f}\n\n", "data")

    def _format_chart_of_accounts(self, results: dict):
        """Format Chart of Accounts Report"""
        self.report_text.insert("end", f"{results.get('company_name', 'Company')} - Category List\n", "title")
        self.report_text.insert("end", "Chart of Accounts\n\n", "header")

        self.report_text.insert("end", "=" * 70 + "\n", "separator")
        self.report_text.insert("end", f"{'Category':<50} {'GST Rate':>15}\n", "column_header")
        self.report_text.insert("end", "=" * 70 + "\n\n", "separator")

        # Income categories
        if results.get('income'):
            self.report_text.insert("end", "INCOME\n", "section")
            for cat in results['income']:
                line = f"  {cat['name']:<48} {cat['gst_percentage']:>13.1f}%\n"
                self.report_text.insert("end", line, "data")
            self.report_text.insert("end", "\n")

        # Expense categories
        if results.get('expense'):
            self.report_text.insert("end", "EXPENSE\n", "section")
            for cat in results['expense']:
                line = f"  {cat['name']:<48} {cat['gst_percentage']:>13.1f}%\n"
                self.report_text.insert("end", line, "data")
            self.report_text.insert("end", "\n")

        # Balance sheet categories
        if results.get('balance_sheet'):
            self.report_text.insert("end", "BALANCE SHEET\n", "section")
            for cat in results['balance_sheet']:
                line = f"  {cat['name']:<48} {cat['gst_percentage']:>13.1f}%\n"
                self.report_text.insert("end", line, "data")

    def _format_generic_report(self, results: dict):
        """Format generic report"""
        self.report_text.insert("end", "Report Generated Successfully\n\n", "title")
        self.report_text.insert("end", str(results), "data")

    def _export_report(self, format: str):
        """Export current report"""
        if not self.current_report:
            messagebox.showwarning("Warning", "Please generate a report first.")
            return

        # Ask for save location
        if format == 'pdf':
            file_path = filedialog.asksaveasfilename(defaultextension=".pdf",
                                                     filetypes=[("PDF files", "*.pdf")])
        elif format == 'excel':
            file_path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                                     filetypes=[("Excel files", "*.xlsx")])
        else:  # csv
            file_path = filedialog.asksaveasfilename(defaultextension=".csv",
                                                     filetypes=[("CSV files", "*.csv")])

        if not file_path:
            return

        try:
            # Export using report's built-in methods
            if format == 'pdf':
                success = self.current_report.export_to_pdf(file_path)
            elif format == 'excel':
                success = self.current_report.export_to_excel(file_path)
            else:
                success = self.current_report.export_to_csv(file_path)

            if success:
                messagebox.showinfo("Success", f"Report exported to {file_path}")
            else:
                messagebox.showerror("Error", "Failed to export report.")

        except Exception as e:
            messagebox.showerror("Error", f"Export failed: {str(e)}")

    def _go_back(self):
        """Go back to company frame"""
        if self.return_callback:
            self.return_callback()
        else:
            self.destroy()
