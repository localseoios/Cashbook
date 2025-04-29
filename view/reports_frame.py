import datetime
import os
import tkinter as tk
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.category import Category
from model.financial_reports import (CashFlowReport, CategoryBreakdownReport,
                                     IncomeStatementReport,
                                     MonthlyComparisonReport,
                                     TaxRelatedTransactionsReport)
from model.report_framework import ReportManager
from model.transaction_reports import (CustomTransactionReport,
                                       TransactionRegisterReport,
                                       TransactionSummaryReport)
from view.components.date_picker import DatePicker


class ReportsFrame(ttk.Frame):
    """Reports frame for generating and viewing reports"""

    def __init__(self, parent, company_name, db_path, close_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Reports - {company_name}"

        # Create models
        self.account_model = Account(self.db_path)
        self.category_model = Category(self.db_path)
        self.report_manager = ReportManager(self.db_path)

        # Register transaction report types
        self.report_manager.register_report(TransactionRegisterReport, "transaction_register")
        self.report_manager.register_report(TransactionSummaryReport, "transaction_summary")
        self.report_manager.register_report(CustomTransactionReport, "custom_transaction")

        # Register financial report types
        self.report_manager.register_report(IncomeStatementReport, "income_statement")
        self.report_manager.register_report(CashFlowReport, "cash_flow")
        self.report_manager.register_report(MonthlyComparisonReport, "monthly_comparison")
        self.report_manager.register_report(CategoryBreakdownReport, "category_breakdown")
        self.report_manager.register_report(TaxRelatedTransactionsReport, "tax_related")

        # Current report
        self.current_report = None
        self.current_report_type = None

        # Create widgets
        self.create_widgets()

    def create_widgets(self):
        # Main frame with padding
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text="Reports", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")

        if self.close_callback:
            close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
            close_button.pack(side="right")

        # Split into left and right panes
        paned_window = ttk.PanedWindow(main_frame, orient="horizontal")
        paned_window.pack(fill="both", expand=True)

        # Left pane: Report selection and parameters
        left_frame = ttk.Frame(paned_window, padding=10)
        paned_window.add(left_frame, weight=1)

        # Right pane: Report results
        right_frame = ttk.Frame(paned_window, padding=10)
        paned_window.add(right_frame, weight=2)

        # Report selection
        report_select_frame = ttk.LabelFrame(left_frame, text="Report Type", padding=10)
        report_select_frame.pack(fill="x", pady=(0, 10))

        self.report_type_var = tk.StringVar(value="transaction_register")

        # Create a notebook for report categories
        report_notebook = ttk.Notebook(report_select_frame)
        report_notebook.pack(fill="both", expand=True, pady=5)

        # Transaction Reports tab
        transaction_frame = ttk.Frame(report_notebook, padding=5)
        report_notebook.add(transaction_frame, text="Transaction")

        transaction_types = [
            ("Transaction Register", "transaction_register"),
            ("Transaction Summary by Category", "transaction_summary"),
            ("Custom Transaction Report", "custom_transaction")
        ]

        for text, value in transaction_types:
            ttk.Radiobutton(
                transaction_frame,
                text=text,
                value=value,
                variable=self.report_type_var,
                command=self.on_report_type_changed
            ).pack(anchor="w", pady=2)

        # Financial Reports tab
        financial_frame = ttk.Frame(report_notebook, padding=5)
        report_notebook.add(financial_frame, text="Financial")

        financial_types = [
            ("Income/Expense Summary", "income_statement"),
            ("Cash Flow", "cash_flow"),
            ("Monthly Comparison", "monthly_comparison"),
            ("Category Breakdown", "category_breakdown"),
            ("Tax-Related Transactions", "tax_related")
        ]

        for text, value in financial_types:
            ttk.Radiobutton(
                financial_frame,
                text=text,
                value=value,
                variable=self.report_type_var,
                command=self.on_report_type_changed
            ).pack(anchor="w", pady=2)

        # Report parameters
        self.params_frame = ttk.LabelFrame(left_frame, text="Report Parameters", padding=10)
        self.params_frame.pack(fill="x", pady=(0, 10))

        # Date range
        date_frame = ttk.Frame(self.params_frame)
        date_frame.pack(fill="x", pady=5)

        ttk.Label(date_frame, text="Date Range:").grid(row=0, column=0, sticky="w", pady=5)

        date_range_frame = ttk.Frame(date_frame)
        date_range_frame.grid(row=0, column=1, sticky="w", pady=5)

        # Date range options
        self.date_range_var = tk.StringVar(value="last_30_days")

        date_ranges = [
            ("Today", "today"),
            ("Yesterday", "yesterday"),
            ("Last 7 Days", "last_7_days"),
            ("Last 30 Days", "last_30_days"),
            ("This Month", "this_month"),
            ("Last Month", "last_month"),
            ("This Year", "this_year"),
            ("Custom", "custom")
        ]

        date_range_combobox = ttk.Combobox(
            date_range_frame,
            textvariable=self.date_range_var,
            values=[text for text, _ in date_ranges],
            state="readonly",
            width=15
        )
        date_range_combobox.current(3)  # Default to "Last 30 Days"
        date_range_combobox.pack(side="left", padx=(0, 10))
        date_range_combobox.bind("<<ComboboxSelected>>", self.on_date_range_changed)

        # Custom date range
        self.custom_date_frame = ttk.Frame(date_frame)
        self.custom_date_frame.grid(row=1, column=1, sticky="w", pady=5)

        ttk.Label(self.custom_date_frame, text="From:").pack(side="left", padx=(0, 5))
        self.date_from_picker = DatePicker(self.custom_date_frame)
        self.date_from_picker.pack(side="left", padx=(0, 10))

        ttk.Label(self.custom_date_frame, text="To:").pack(side="left", padx=(0, 5))
        self.date_to_picker = DatePicker(self.custom_date_frame)
        self.date_to_picker.pack(side="left")

        # Hide custom date range by default
        self.custom_date_frame.grid_remove()

        # Account selection
        account_frame = ttk.Frame(self.params_frame)
        account_frame.pack(fill="x", pady=5)

        ttk.Label(account_frame, text="Account:").grid(row=0, column=0, sticky="w")

        # Get accounts
        accounts = self.account_model.get_all_accounts()
        account_names = ["All Accounts"] + [account["name"] for account in accounts]
        account_ids = [None] + [account["id"] for account in accounts]

        self.account_var = tk.StringVar(value="All Accounts")
        account_combobox = ttk.Combobox(
            account_frame,
            textvariable=self.account_var,
            values=account_names,
            state="readonly",
            width=20
        )
        account_combobox.grid(row=0, column=1, sticky="w")

        # Map account names to IDs
        self.account_map = dict(zip(account_names, account_ids))

        # Category selection (for transaction summary)
        self.category_frame = ttk.Frame(self.params_frame)
        self.category_frame.pack(fill="x", pady=5)

        ttk.Label(self.category_frame, text="Category:").grid(row=0, column=0, sticky="w")

        # Get categories
        categories = self.category_model.get_all_categories()
        category_names = ["All Categories"] + [category["name"] for category in categories]
        category_ids = [None] + [category["id"] for category in categories]

        self.category_var = tk.StringVar(value="All Categories")
        category_combobox = ttk.Combobox(
            self.category_frame,
            textvariable=self.category_var,
            values=category_names,
            state="readonly",
            width=20
        )
        category_combobox.grid(row=0, column=1, sticky="w")

        # Map category names to IDs
        self.category_map = dict(zip(category_names, category_ids))

        # Transaction type selection
        type_frame = ttk.Frame(self.params_frame)
        type_frame.pack(fill="x", pady=5)

        ttk.Label(type_frame, text="Type:").grid(row=0, column=0, sticky="w")

        type_names = ["All Types", "Income", "Expense", "Transfer"]
        type_values = [None, "income", "expense", "transfer"]

        self.type_var = tk.StringVar(value="All Types")
        type_combobox = ttk.Combobox(
            type_frame,
            textvariable=self.type_var,
            values=type_names,
            state="readonly",
            width=20
        )
        type_combobox.grid(row=0, column=1, sticky="w")

        # Map type names to values
        self.type_map = dict(zip(type_names, type_values))

        # Tax year selection (for tax-related report)
        self.tax_year_frame = ttk.Frame(self.params_frame)

        ttk.Label(self.tax_year_frame, text="Tax Year:").grid(row=0, column=0, sticky="w")

        current_year = datetime.datetime.now().year
        years = list(range(current_year - 5, current_year + 1))

        self.tax_year_var = tk.StringVar(value=str(current_year))
        tax_year_combobox = ttk.Combobox(
            self.tax_year_frame,
            textvariable=self.tax_year_var,
            values=years,
            state="readonly",
            width=10
        )
        tax_year_combobox.grid(row=0, column=1, sticky="w")

        # Hide tax year frame by default

        # Custom report options (initially hidden)
        self.custom_options_frame = ttk.LabelFrame(left_frame, text="Custom Report Options", padding=10)

        # Group by options
        group_frame = ttk.Frame(self.custom_options_frame)
        group_frame.pack(fill="x", pady=5)

        ttk.Label(group_frame, text="Group By:").grid(row=0, column=0, sticky="w")

        self.group_by_var = tk.StringVar(value="None")
        group_options = ["None", "Date", "Month", "Category", "Account", "Type"]

        group_combobox = ttk.Combobox(
            group_frame,
            textvariable=self.group_by_var,
            values=group_options,
            state="readonly",
            width=20
        )
        group_combobox.grid(row=0, column=1, sticky="w")

        # Sort by options
        sort_frame = ttk.Frame(self.custom_options_frame)
        sort_frame.pack(fill="x", pady=5)

        ttk.Label(sort_frame, text="Sort By:").grid(row=0, column=0, sticky="w")

        self.sort_by_var = tk.StringVar(value="Date")
        sort_options = ["Date", "Amount", "Description", "Category", "Account", "Type"]

        sort_combobox = ttk.Combobox(
            sort_frame,
            textvariable=self.sort_by_var,
            values=sort_options,
            state="readonly",
            width=20
        )
        sort_combobox.grid(row=0, column=1, sticky="w")

        # Sort order
        self.sort_order_var = tk.StringVar(value="DESC")

        sort_order_frame = ttk.Frame(sort_frame)
        sort_order_frame.grid(row=1, column=1, sticky="w", pady=5)

        ttk.Radiobutton(
            sort_order_frame,
            text="Descending",
            value="DESC",
            variable=self.sort_order_var
        ).pack(side="left", padx=(0, 10))

        ttk.Radiobutton(
            sort_order_frame,
            text="Ascending",
            value="ASC",
            variable=self.sort_order_var
        ).pack(side="left")

        # Generate report button
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill="x", pady=10)

        generate_button = ttk.Button(
            button_frame,
            text="Generate Report",
            command=self.generate_report,
            bootstyle=SUCCESS
        )
        generate_button.pack(side="left", padx=(0, 10))

        export_button = ttk.Button(
            button_frame,
            text="Export Report",
            command=self.export_report,
            bootstyle=INFO
        )
        export_button.pack(side="left")

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", side="bottom", pady=(10, 0))

        # Report results frame
        self.results_frame = ttk.LabelFrame(right_frame, text="Report Results", padding=10)
        self.results_frame.pack(fill="both", expand=True)

        # Create treeview for results
        self.create_results_treeview()

        # Initialize with default report type
        self.on_report_type_changed()

    def create_results_treeview(self):
        """Create treeview for displaying report results"""
        # Clear existing widgets
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        # Create scrollable frame
        results_scroll = ttk.Frame(self.results_frame)
        results_scroll.pack(fill="both", expand=True)

        # Create treeview with scrollbars
        columns = self.get_columns_for_report_type()

        self.tree = ttk.Treeview(results_scroll, columns=columns, show="headings", bootstyle=PRIMARY)

        # Add column headings
        for col in columns:
            self.tree.heading(col, text=col.capitalize())

            # Set column width based on content
            if col in ["id", "reconciled"]:
                self.tree.column(col, width=80, stretch=False)
            elif col in ["date", "type"]:
                self.tree.column(col, width=100, stretch=False)
            elif col in ["amount"]:
                self.tree.column(col, width=120, stretch=False)
            else:
                self.tree.column(col, width=150)

        # Add scrollbars
        vsb = ttk.Scrollbar(results_scroll, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(results_scroll, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Grid layout for treeview and scrollbars
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        # Configure grid weights
        results_scroll.grid_rowconfigure(0, weight=1)
        results_scroll.grid_columnconfigure(0, weight=1)

        # Configure row colors
        self.tree.tag_configure("income", foreground="green")
        self.tree.tag_configure("expense", foreground="red")
        self.tree.tag_configure("transfer", foreground="blue")

    def get_columns_for_report_type(self):
        """Get columns based on report type"""
        report_type = self.report_type_var.get()

        # Transaction reports
        if report_type == "transaction_register":
            return ["id", "date", "description", "amount", "category_name", "account_name", "type", "reconciled"]
        elif report_type == "transaction_summary":
            return ["category_name", "type", "transaction_count", "total_amount"]
        elif report_type == "custom_transaction":
            # Custom report columns depend on group_by selection
            group_by = self.group_by_var.get().lower()

            if group_by == "none":
                return ["id", "date", "description", "amount", "category_name", "account_name", "type"]
            elif group_by in ["date", "month"]:
                return [group_by, "transaction_count", "total_amount"]
            else:
                return [group_by, "transaction_count", "total_amount"]

        # Financial reports
        elif report_type == "income_statement":
            return ["category", "amount", "percentage"]
        elif report_type == "cash_flow":
            return ["month", "inflow", "outflow", "net_flow"]
        elif report_type == "monthly_comparison":
            return ["month", "income", "expense", "net"]
        elif report_type == "category_breakdown":
            return ["category_name", "transaction_count", "total_amount", "percentage"]
        elif report_type == "tax_related":
            return ["date", "description", "amount", "category_name", "account_name", "type"]

        # Default columns
        return ["id", "date", "description", "amount", "category_name", "account_name", "type"]

    def on_report_type_changed(self):
        """Handle report type change"""
        report_type = self.report_type_var.get()

        # Show/hide custom options
        if report_type == "custom_transaction":
            self.custom_options_frame.pack(fill="x", pady=(0, 10), after=self.params_frame)
        else:
            self.custom_options_frame.pack_forget()

        # Show/hide tax year selector
        if report_type == "tax_related":
            self.tax_year_frame.pack(fill="x", pady=5)
        else:
            self.tax_year_frame.pack_forget()

        # Update results treeview
        self.create_results_treeview()

        # Clear results
        self.clear_results()

    def on_date_range_changed(self, event=None):
        """Handle date range change"""
        date_range = self.date_range_var.get()

        if date_range == "Custom":
            self.custom_date_frame.grid()
        else:
            self.custom_date_frame.grid_remove()

    def get_date_range(self):
        """Get date range based on selection"""
        date_range = self.date_range_var.get()
        today = datetime.date.today()

        if date_range == "Today":
            return today.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Yesterday":
            yesterday = today - datetime.timedelta(days=1)
            return yesterday.strftime("%Y-%m-%d"), yesterday.strftime("%Y-%m-%d")
        elif date_range == "Last 7 Days":
            start_date = today - datetime.timedelta(days=6)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last 30 Days":
            start_date = today - datetime.timedelta(days=29)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "This Month":
            start_date = today.replace(day=1)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last Month":
            last_month = today.month - 1
            last_month_year = today.year
            if last_month == 0:
                last_month = 12
                last_month_year -= 1

            start_date = datetime.date(last_month_year, last_month, 1)
            if last_month == 12:
                end_date = datetime.date(last_month_year, last_month, 31)
            else:
                end_date = datetime.date(last_month_year, last_month + 1, 1) - datetime.timedelta(days=1)

            return start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")
        elif date_range == "This Year":
            start_date = datetime.date(today.year, 1, 1)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Custom":
            return self.date_from_picker.get_date(), self.date_to_picker.get_date()

        # Default to last 30 days
        start_date = today - datetime.timedelta(days=29)
        return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")

    def generate_report(self):
        """Generate the selected report"""
        report_type = self.report_type_var.get()

        try:
            # Get date range
            date_from, date_to = self.get_date_range()

            # Get account ID
            account_name = self.account_var.get()
            account_id = self.account_map.get(account_name)

            # Get category ID
            category_name = self.category_var.get()
            category_id = self.category_map.get(category_name)

            # Get transaction type
            type_name = self.type_var.get()
            transaction_type = self.type_map.get(type_name)

            # Create report based on type
            if report_type == "transaction_register":
                self.current_report = self.report_manager.get_report("transaction_register")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)
                self.current_report.set_parameter("category_id", category_id)
                self.current_report.set_parameter("transaction_type", transaction_type)

            elif report_type == "transaction_summary":
                self.current_report = self.report_manager.get_report("transaction_summary")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)
                self.current_report.set_parameter("transaction_type", transaction_type)

            elif report_type == "custom_transaction":
                self.current_report = self.report_manager.get_report("custom_transaction")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)
                self.current_report.set_parameter("category_id", category_id)
                self.current_report.set_parameter("transaction_type", transaction_type)

                # Add custom parameters
                group_by = self.group_by_var.get().lower()
                if group_by != "none":
                    self.current_report.set_parameter("group_by", [group_by])

                self.current_report.set_parameter("sort_by", self.sort_by_var.get().lower())
                self.current_report.set_parameter("sort_order", self.sort_order_var.get())

            # Financial reports
            elif report_type == "income_statement":
                self.current_report = self.report_manager.get_report("income_statement")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)

            elif report_type == "cash_flow":
                self.current_report = self.report_manager.get_report("cash_flow")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)

            elif report_type == "monthly_comparison":
                self.current_report = self.report_manager.get_report("monthly_comparison")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)

            elif report_type == "category_breakdown":
                self.current_report = self.report_manager.get_report("category_breakdown")
                self.current_report.set_parameter("date_from", date_from)
                self.current_report.set_parameter("date_to", date_to)
                self.current_report.set_parameter("account_id", account_id)

            elif report_type == "tax_related":
                self.current_report = self.report_manager.get_report("tax_related")
                self.current_report.set_parameter("tax_year", int(self.tax_year_var.get()))
                self.current_report.set_parameter("account_id", account_id)

            # Generate report
            self.status_var.set("Generating report...")
            self.update_idletasks()

            results = self.current_report.generate()

            if results:
                self.display_results(results)

                # Set status message based on report type
                if isinstance(results, list):
                    self.status_var.set(f"Report generated with {len(results)} rows")
                else:
                    self.status_var.set("Report generated successfully")
            else:
                self.clear_results()
                self.status_var.set("No results found for the selected criteria")

            self.current_report_type = report_type

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate report: {str(e)}")
            self.status_var.set(f"Error: {str(e)}")

    def display_results(self, results):
        """Display report results in treeview"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        report_type = self.report_type_var.get()

        # Handle different report types
        if report_type == "income_statement":
            self._display_income_statement(results)
        elif report_type == "cash_flow":
            self._display_cash_flow(results)
        elif report_type == "monthly_comparison":
            self._display_monthly_comparison(results)
        elif report_type == "category_breakdown":
            self._display_category_breakdown(results)
        elif report_type == "tax_related":
            self._display_tax_related(results)
        else:
            # Standard transaction reports (list of dictionaries)
            self._display_transaction_report(results)

    def _display_transaction_report(self, results):
        """Display transaction report results"""
        for row in results:
            # Format amount if present
            if "amount" in row:
                row["amount"] = f"${row['amount']:.2f}"
            elif "total_amount" in row:
                row["total_amount"] = f"${row['total_amount']:.2f}"

            # Get values in column order
            columns = self.get_columns_for_report_type()
            values = [row.get(col, "") for col in columns]

            # Determine row tag for coloring
            tag = row.get("type", "")

            # Insert into treeview
            self.tree.insert("", "end", values=values, tags=(tag,))

    def _display_income_statement(self, results):
        """Display income statement report"""
        # Add income categories
        income_parent = self.tree.insert("", "end", values=["Income", "", ""], open=True)

        for category in results["income_categories"]:
            amount = f"${category['total_amount']:.2f}"
            percentage = f"{category['percentage']:.1f}%" if "percentage" in category else ""
            self.tree.insert(income_parent, "end", values=[category["category_name"], amount, percentage], tags=("income",))

        # Add total income
        total_income = f"${results['total_income']:.2f}"
        self.tree.insert("", "end", values=["Total Income", total_income, "100%"], tags=("income",))

        # Add expense categories
        expense_parent = self.tree.insert("", "end", values=["Expenses", "", ""], open=True)

        for category in results["expense_categories"]:
            amount = f"${category['total_amount']:.2f}"
            percentage = f"{category['percentage']:.1f}%" if "percentage" in category else ""
            self.tree.insert(expense_parent, "end", values=[category["category_name"], amount, percentage], tags=("expense",))

        # Add total expenses
        total_expenses = f"${results['total_expenses']:.2f}"
        self.tree.insert("", "end", values=["Total Expenses", total_expenses, "100%"], tags=("expense",))

        # Add net income
        net_income = f"${results['net_income']:.2f}"
        tag = "income" if results["net_income"] >= 0 else "expense"
        self.tree.insert("", "end", values=["Net Income", net_income, ""], tags=(tag,))

    def _display_cash_flow(self, results):
        """Display cash flow report"""
        # Add monthly flows
        for month_data in results["monthly_flows"]:
            inflow = f"${month_data['inflow']:.2f}"
            outflow = f"${month_data['outflow']:.2f}"
            net_flow = f"${month_data['net_flow']:.2f}"

            tag = "income" if month_data["net_flow"] >= 0 else "expense"
            self.tree.insert("", "end", values=[month_data["month"], inflow, outflow, net_flow], tags=(tag,))

        # Add totals
        total_inflow = f"${results['total_inflow']:.2f}"
        total_outflow = f"${results['total_outflow']:.2f}"
        total_net_flow = f"${results['total_net_flow']:.2f}"

        tag = "income" if results["total_net_flow"] >= 0 else "expense"
        self.tree.insert("", "end", values=["TOTAL", total_inflow, total_outflow, total_net_flow], tags=(tag,))

    def _display_monthly_comparison(self, results):
        """Display monthly comparison report"""
        # Add monthly data
        for month_data in results["monthly_data"]:
            income = f"${month_data['income']:.2f}"
            expense = f"${month_data['expense']:.2f}"
            net = f"${month_data['net']:.2f}"

            tag = "income" if month_data["net"] >= 0 else "expense"
            self.tree.insert("", "end", values=[month_data["month_name"], income, expense, net], tags=(tag,))

        # Add totals
        total_income = f"${results['total_income']:.2f}"
        total_expense = f"${results['total_expense']:.2f}"
        total_net = f"${results['total_net']:.2f}"

        tag = "income" if results["total_net"] >= 0 else "expense"
        self.tree.insert("", "end", values=["TOTAL", total_income, total_expense, total_net], tags=(tag,))

        # Add averages
        avg_income = f"${results['avg_income']:.2f}"
        avg_expense = f"${results['avg_expense']:.2f}"
        avg_net = f"${results['avg_net']:.2f}"

        tag = "income" if results["avg_net"] >= 0 else "expense"
        self.tree.insert("", "end", values=["AVERAGE", avg_income, avg_expense, avg_net], tags=(tag,))

    def _display_category_breakdown(self, results):
        """Display category breakdown report"""
        # Add income categories
        income_parent = self.tree.insert("", "end", values=["Income Categories", "", "", ""], open=True)

        for category in results["income_categories"]:
            count = str(category["transaction_count"])
            amount = f"${category['total_amount']:.2f}"
            percentage = f"{category['percentage']:.1f}%"

            self.tree.insert(income_parent, "end", values=[category["category_name"], count, amount, percentage], tags=("income",))

        # Add expense categories
        expense_parent = self.tree.insert("", "end", values=["Expense Categories", "", "", ""], open=True)

        for category in results["expense_categories"]:
            count = str(category["transaction_count"])
            amount = f"${category['total_amount']:.2f}"
            percentage = f"{category['percentage']:.1f}%"

            self.tree.insert(expense_parent, "end", values=[category["category_name"], count, amount, percentage], tags=("expense",))

        # Add totals
        total_income = f"${results['total_income']:.2f}"
        total_expense = f"${results['total_expense']:.2f}"
        net_income = f"${results['net_income']:.2f}"

        self.tree.insert("", "end", values=["Total Income", "", total_income, "100%"], tags=("income",))
        self.tree.insert("", "end", values=["Total Expenses", "", total_expense, "100%"], tags=("expense",))

        tag = "income" if results["net_income"] >= 0 else "expense"
        self.tree.insert("", "end", values=["Net Income", "", net_income, ""], tags=(tag,))

    def _display_tax_related(self, results):
        """Display tax-related transactions report"""
        # Add income transactions
        if results["income_transactions"]:
            income_parent = self.tree.insert("", "end", values=[f"Tax-Related Income ({results['tax_year']})", "", "", "", "", ""], open=True)

            for tx in results["income_transactions"]:
                values = [
                    tx["date"],
                    tx["description"],
                    f"${tx['amount']:.2f}",
                    tx["category_name"],
                    tx["account_name"],
                    tx["type"]
                ]
                self.tree.insert(income_parent, "end", values=values, tags=("income",))

            # Add income total
            self.tree.insert("", "end", values=["Total Income", "", f"${results['total_income']:.2f}", "", "", ""], tags=("income",))

        # Add expense transactions
        if results["expense_transactions"]:
            expense_parent = self.tree.insert("", "end", values=[f"Tax-Related Expenses ({results['tax_year']})", "", "", "", "", ""], open=True)

            for tx in results["expense_transactions"]:
                values = [
                    tx["date"],
                    tx["description"],
                    f"${tx['amount']:.2f}",
                    tx["category_name"],
                    tx["account_name"],
                    tx["type"]
                ]
                self.tree.insert(expense_parent, "end", values=values, tags=("expense",))

            # Add expense total
            self.tree.insert("", "end", values=["Total Expenses", "", f"${results['total_expenses']:.2f}", "", "", ""], tags=("expense",))

        # Add net income
        tag = "income" if results["net_income"] >= 0 else "expense"
        self.tree.insert("", "end", values=["Net Income", "", f"${results['net_income']:.2f}", "", "", ""], tags=(tag,))

    def clear_results(self):
        """Clear report results"""
        for item in self.tree.get_children():
            self.tree.delete(item)

    def export_report(self):
        """Export the current report"""
        if not self.current_report:
            messagebox.showinfo("Export Report", "Please generate a report first")
            return

        # Ask for export format
        export_formats = [
            ("PDF Files", "*.pdf"),
            ("CSV Files", "*.csv"),
            ("Excel Files", "*.xlsx")
        ]

        file_path = filedialog.asksaveasfilename(
            title="Export Report",
            filetypes=export_formats,
            defaultextension=".pdf"
        )

        if not file_path:
            return

        try:
            # Determine export format based on file extension
            ext = os.path.splitext(file_path)[1].lower()

            if ext == ".pdf":
                success = self.current_report.export_to_pdf(file_path)
            elif ext == ".csv":
                success = self.current_report.export_to_csv(file_path)
            elif ext == ".xlsx":
                success = self.current_report.export_to_excel(file_path)
            else:
                messagebox.showerror("Export Error", "Unsupported file format")
                return

            if success:
                messagebox.showinfo("Export Complete", f"Report exported to {file_path}")
                self.status_var.set(f"Report exported to {file_path}")
            else:
                messagebox.showerror("Export Error", "Failed to export report")
                self.status_var.set("Export failed")

        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export report: {str(e)}")
            self.status_var.set(f"Export error: {str(e)}")
