import datetime
import tkinter as tk
from tkinter import messagebox
import logging
log = logging.getLogger(__name__)

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from utils.visualization import ChartGenerator
from utils.chart_performance_optimizer import get_chart_optimizer
from utils.threaded_chart_generator import get_threaded_chart_generator
from utils.performance_logger import logger
from view.components.date_picker import DatePicker
from utils.db_utils import get_db_connection


class ChartsFrame(ttk.Frame):
    """Charts frame for displaying financial visualizations with modern UI"""

    # Chart type definitions with descriptions
    CHART_TYPES = [
        ("Income vs Expenses", "income_vs_expenses", "Compare monthly income and expenses with net profit line"),
        ("Monthly Trends", "monthly_trends", "Track income, expenses and net profit trends over time"),
        ("Category Breakdown", "category_breakdown", "Pie chart showing distribution by category"),
        ("Balance History", "balance_history", "Running balance over selected period"),
        ("Top Expenses", "top_expenses", "Horizontal bar chart of top expense categories"),
        ("Income Sources", "income_sources", "Horizontal bar chart of income sources"),
        ("Cash Flow", "cash_flow", "Operating, Investing, and Financing activities breakdown"),
        ("GST Summary", "gst_summary", "GST collected vs paid with net payable"),
        ("Profit Margin", "profit_margin", "Profitability analysis with margin percentages"),
    ]

    def __init__(self, parent, company_name, db_path, close_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Charts - {company_name}"

        # Create models
        self.account_model = Account(self.db_path)

        # Create chart generator
        self.chart_generator = ChartGenerator(self.db_path)

        # Initialize performance optimizer and create indexes
        self.chart_optimizer = get_chart_optimizer(self.db_path)
        self.chart_optimizer.ensure_chart_indexes()

        # Create threaded chart generator (wraps existing generator)
        self.threaded_generator = get_threaded_chart_generator(self.db_path, None)

        # Current chart state
        self.current_chart_type = None
        self.chart_canvas = None

        # Create widgets
        self.create_widgets()

    def create_widgets(self):
        # Main frame with padding
        main_frame = ttk.Frame(self, padding=15)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        title_label = ttk.Label(
            header_frame,
            text="Financial Charts",
            font=("TkDefaultFont", 18, "bold")
        )
        title_label.pack(side="left")

        if self.close_callback:
            close_button = ttk.Button(
                header_frame,
                text="Close",
                command=self.close_callback,
                bootstyle=SECONDARY,
                width=10
            )
            close_button.pack(side="right")

        # Split into left and right panes
        paned_window = ttk.Panedwindow(main_frame, orient="horizontal")
        paned_window.pack(fill="both", expand=True)

        # Left pane: Chart selection and parameters
        left_frame = ttk.Frame(paned_window, padding=10)
        paned_window.add(left_frame, weight=1)

        # Right pane: Chart display
        right_frame = ttk.Frame(paned_window, padding=10)
        paned_window.add(right_frame, weight=4)

        # Chart selection with descriptions
        chart_select_frame = ttk.Labelframe(left_frame, text="Chart Type", padding=10)
        chart_select_frame.pack(fill="x", pady=(0, 10))

        self.chart_type_var = tk.StringVar(value="income_vs_expenses")

        for text, value, description in self.CHART_TYPES:
            frame = ttk.Frame(chart_select_frame)
            frame.pack(fill="x", pady=2)

            rb = ttk.Radiobutton(
                frame,
                text=text,
                value=value,
                variable=self.chart_type_var,
                command=self.on_chart_type_changed
            )
            rb.pack(anchor="w")

        # Chart parameters
        self.params_frame = ttk.Labelframe(left_frame, text="Parameters", padding=10)
        self.params_frame.pack(fill="x", pady=(0, 10))

        # Date range section
        date_frame = ttk.Frame(self.params_frame)
        date_frame.pack(fill="x", pady=5)

        ttk.Label(date_frame, text="Date Range:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=5
        )

        date_range_frame = ttk.Frame(date_frame)
        date_range_frame.grid(row=0, column=1, sticky="w", pady=5)

        # Date range options
        self.date_range_var = tk.StringVar(value="All Time")

        date_ranges = [
            "All Time",
            "Last 30 Days",
            "Last 3 Months",
            "Last 6 Months",
            "Last 12 Months",
            "This Year",
            "Last Year",
            "Custom"
        ]

        date_range_combobox = ttk.Combobox(
            date_range_frame,
            textvariable=self.date_range_var,
            values=date_ranges,
            state="readonly",
            width=15
        )
        date_range_combobox.current(0)  # Default to "All Time"
        date_range_combobox.pack(side="left", padx=(0, 10))
        date_range_combobox.bind("<<ComboboxSelected>>", self.on_date_range_changed)

        # Custom date range
        self.custom_date_frame = ttk.Frame(date_frame)
        self.custom_date_frame.grid(row=1, column=0, columnspan=2, sticky="w", pady=5)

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

        ttk.Label(account_frame, text="Account:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="w"
        )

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
        account_combobox.grid(row=0, column=1, sticky="w", padx=(10, 0))

        # Map account names to IDs
        self.account_map = dict(zip(account_names, account_ids))

        # Category type selection (for pie chart)
        self.category_type_frame = ttk.Frame(self.params_frame)

        ttk.Label(self.category_type_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="w"
        )

        self.category_type_var = tk.StringVar(value="expense")

        ttk.Radiobutton(
            self.category_type_frame,
            text="Expenses",
            value="expense",
            variable=self.category_type_var
        ).grid(row=0, column=1, sticky="w", padx=(10, 10))

        ttk.Radiobutton(
            self.category_type_frame,
            text="Income",
            value="income",
            variable=self.category_type_var
        ).grid(row=0, column=2, sticky="w")

        # Action buttons frame
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill="x", pady=10)

        # Generate button with larger size
        generate_button = ttk.Button(
            button_frame,
            text="Generate Chart",
            command=self.generate_chart,
            bootstyle=SUCCESS,
            width=18
        )
        generate_button.pack(side="left", padx=(0, 5))

        # Refresh button
        refresh_button = ttk.Button(
            button_frame,
            text="Refresh",
            command=self.generate_chart,
            bootstyle=INFO,
            width=10
        )
        refresh_button.pack(side="left", padx=(0, 5))

        # Save button
        save_button = ttk.Button(
            button_frame,
            text="Save",
            command=self.save_chart,
            bootstyle=SECONDARY,
            width=8
        )
        save_button.pack(side="left")

        # Chart description panel
        self.description_frame = ttk.Labelframe(left_frame, text="Chart Info", padding=10)
        self.description_frame.pack(fill="x", pady=(10, 0))

        self.description_var = tk.StringVar(value="Select a chart type to see its description")
        description_label = ttk.Label(
            self.description_frame,
            textvariable=self.description_var,
            wraplength=200,
            font=("TkDefaultFont", 9),
            foreground="#555555"
        )
        description_label.pack(fill="x")

        # Status bar at bottom of left panel
        self.status_var = tk.StringVar(value="Ready - Select a chart type and click Generate")
        status_bar = ttk.Label(
            left_frame,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=(5, 3),
            font=("TkDefaultFont", 9)
        )
        status_bar.pack(fill="x", side="bottom", pady=(10, 0))

        # Chart display frame with border
        self.chart_frame = ttk.Labelframe(right_frame, text="Chart View", padding=10)
        self.chart_frame.pack(fill="both", expand=True)

        # Create placeholder for chart
        placeholder_frame = ttk.Frame(self.chart_frame)
        placeholder_frame.pack(fill="both", expand=True)

        placeholder_label = ttk.Label(
            placeholder_frame,
            text="Select a chart type and click 'Generate Chart'\n\nAvailable Charts:\n"
                 "- Income vs Expenses (Monthly comparison)\n"
                 "- Monthly Trends (Line chart over time)\n"
                 "- Category Breakdown (Pie chart)\n"
                 "- Balance History (Running balance)\n"
                 "- Top Expenses (Bar chart)\n"
                 "- Income Sources (Bar chart)\n"
                 "- Cash Flow Analysis\n"
                 "- GST Summary\n"
                 "- Profit Margin Analysis",
            font=("TkDefaultFont", 11),
            foreground="#777777",
            justify="center"
        )
        placeholder_label.pack(expand=True)

        # Summary statistics frame (below chart)
        self.stats_frame = ttk.Frame(right_frame)
        self.stats_frame.pack(fill="x", pady=(10, 0))

        # Initialize with default chart type
        self.on_chart_type_changed()

    def on_chart_type_changed(self):
        """Handle chart type change"""
        chart_type = self.chart_type_var.get()

        # Show/hide category type selection
        if chart_type == "category_breakdown":
            self.category_type_frame.pack(fill="x", pady=5)
        else:
            self.category_type_frame.pack_forget()

        # Update description
        for text, value, description in self.CHART_TYPES:
            if value == chart_type:
                self.description_var.set(description)
                break

        # Update current chart type
        self.current_chart_type = chart_type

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

        if date_range == "All Time":
            # Use a very early start date to capture all transactions
            start_date = datetime.date(2000, 1, 1)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last 30 Days":
            start_date = today - datetime.timedelta(days=29)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last 3 Months":
            start_date = today - datetime.timedelta(days=90)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last 6 Months":
            start_date = today - datetime.timedelta(days=180)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last 12 Months":
            start_date = today - datetime.timedelta(days=365)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "This Year":
            start_date = datetime.date(today.year, 1, 1)
            return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")
        elif date_range == "Last Year":
            start_date = datetime.date(today.year - 1, 1, 1)
            end_date = datetime.date(today.year - 1, 12, 31)
            return start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")
        elif date_range == "Custom":
            from_date = self.date_from_picker.get_date()
            to_date = self.date_to_picker.get_date()
            # Convert to string if datetime.date objects
            if hasattr(from_date, 'strftime'):
                from_date = from_date.strftime("%Y-%m-%d")
            if hasattr(to_date, 'strftime'):
                to_date = to_date.strftime("%Y-%m-%d")
            return from_date, to_date

        # Default to last 12 months
        start_date = today - datetime.timedelta(days=365)
        return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")

    def generate_chart_async(self):
        """Generate chart in background thread (prevents UI freezing)"""
        # Get chart parameters
        chart_type = self.chart_type_var.get()
        date_from, date_to = self.get_date_range()
        account_name = self.account_var.get()
        account_id = self.account_map.get(account_name)

        # Validate inputs
        if not chart_type or not date_from or not date_to:
            messagebox.showerror("Error", "Please select chart type and date range")
            return

        # Log chart generation
        logger.import_logger.info(f"Generating chart: {chart_type} ({date_from} to {date_to})")

        # Clear existing chart
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        # Clear stats
        for widget in self.stats_frame.winfo_children():
            widget.destroy()

        # Update status
        self.status_var.set("Generating chart...")
        self.update_idletasks()

        # Define callbacks
        def on_complete():
            try:
                # Embed chart in frame
                self.chart_canvas = self.chart_generator.embed_chart(self.chart_frame)

                # Update statistics panel
                self.update_statistics(chart_type, date_from, date_to, account_id)

                # Update status
                self.status_var.set(f"Chart generated: {date_from} to {date_to}")
                self.update_idletasks()
            except Exception as e:
                logger.log_error(
                    e,
                    context="generate_chart_async.on_complete",
                    chart_type=chart_type
                )

        def on_error(error_msg):
            self.status_var.set("Chart generation failed")
            logger.log_error(
                Exception(error_msg),
                context="generate_chart_async",
                chart_type=chart_type,
                date_from=date_from,
                date_to=date_to
            )
            messagebox.showerror("Chart Error", f"Failed to generate chart:\n\n{error_msg}")

        def on_progress(progress_data):
            stage = progress_data.get('stage', '')
            message = progress_data.get('message', 'Processing...')
            self.status_var.set(message)
            self.update_idletasks()

        # Start async generation
        success = self.threaded_generator.generate_chart_async(
            chart_type=chart_type,
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
            on_complete=on_complete,
            on_error=on_error,
            on_progress=on_progress
        )

        if success:
            # Check status periodically
            self.threaded_generator.check_generation_status(self)

    def generate_chart(self):
        """Generate the selected chart (uses async for better UX)"""
        # For large datasets, use async generation to prevent UI freezing
        transaction_count = self.chart_optimizer.get_transaction_count_estimate()

        if transaction_count > 1000:
            # Use async for large datasets
            self.generate_chart_async()
        else:
            # Use synchronous for small datasets (< 1 second)
            self.generate_chart_sync()

    def generate_chart_sync(self):
        """Generate chart synchronously (for small datasets)"""
        chart_type = self.chart_type_var.get()

        try:
            # Get date range
            date_from, date_to = self.get_date_range()

            # Debug output
            log.debug(f"[DEBUG] ChartsFrame db_path: {self.db_path}")
            log.debug(f"[DEBUG] Date range selected: {self.date_range_var.get()}")
            log.debug(f"[DEBUG] date_from={date_from}, date_to={date_to}")

            # Quick database check
            try:
                with get_db_connection(self.db_path) as (conn, cursor):
                    cursor.execute("SELECT COUNT(*) FROM transactions")
                    count = cursor.fetchone()[0]
                    cursor.execute("SELECT MIN(date), MAX(date) FROM transactions")
                    db_dates = cursor.fetchone()
                    log.debug(f"[DEBUG] DB has {count} transactions, dates: {db_dates}")
            except Exception as db_err:
                log.debug(f"[DEBUG] DB check error: {db_err}")

            # Get account ID
            account_name = self.account_var.get()
            account_id = self.account_map.get(account_name)

            # Clear existing chart
            for widget in self.chart_frame.winfo_children():
                widget.destroy()

            # Clear stats
            for widget in self.stats_frame.winfo_children():
                widget.destroy()

            # Set status
            self.status_var.set("Generating chart...")
            self.update_idletasks()

            # Generate chart based on type
            if chart_type == "income_vs_expenses":
                self.chart_generator.income_vs_expenses_bar_chart(date_from, date_to, account_id)
            elif chart_type == "category_breakdown":
                category_type = self.category_type_var.get()
                self.chart_generator.category_pie_chart(date_from, date_to, category_type, account_id)
            elif chart_type == "monthly_trends":
                self.chart_generator.monthly_trend_chart(date_from, date_to, account_id)
            elif chart_type == "balance_history":
                self.chart_generator.balance_history_chart(date_from, date_to, account_id)
            elif chart_type == "top_expenses":
                self.chart_generator.top_expenses_chart(date_from, date_to, account_id)
            elif chart_type == "income_sources":
                self.chart_generator.income_sources_chart(date_from, date_to, account_id)
            elif chart_type == "cash_flow":
                self.chart_generator.cash_flow_chart(date_from, date_to, account_id)
            elif chart_type == "gst_summary":
                self.chart_generator.gst_summary_chart(date_from, date_to, account_id)
            elif chart_type == "profit_margin":
                self.chart_generator.profit_margin_chart(date_from, date_to, account_id)

            # Embed chart in frame
            self.chart_canvas = self.chart_generator.embed_chart(self.chart_frame)

            # Update statistics panel
            self.update_statistics(chart_type, date_from, date_to, account_id)

            # Update status with date range
            self.status_var.set(f"Chart generated: {date_from} to {date_to}")

        except Exception as e:
            # Log error with full context
            logger.log_error(
                e,
                context="generate_chart_sync",
                chart_type=self.chart_type_var.get() if hasattr(self, 'chart_type_var') else 'unknown',
                date_from=date_from if 'date_from' in locals() else 'unknown',
                date_to=date_to if 'date_to' in locals() else 'unknown'
            )

            # Show error with log reference
            error_msg = f"Failed to generate chart: {str(e)}"
            if hasattr(self, 'chart_optimizer'):
                log_file = self.chart_optimizer.db_path.replace('.db', '') + '/logs/errors.log'
                error_msg += f"\n\nCheck log file:\n{log_file}"

            messagebox.showerror("Chart Error", error_msg)
            self.status_var.set(f"Error: {str(e)}")

    def update_statistics(self, chart_type, date_from, date_to, account_id):
        """Update summary statistics panel below the chart"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get summary data
                query = """
                SELECT
                    COUNT(*) as transaction_count,
                    SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as total_income,
                    SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as total_expense
                FROM transactions
                WHERE date >= ? AND date <= ?
                """
                params = [date_from, date_to]

                if account_id:
                    query += " AND account_id = ?"
                    params.append(account_id)

                cursor.execute(query, params)
                result = cursor.fetchone()

            if result:
                count, income, expense = result
                income = income or 0
                expense = expense or 0
                net = income - expense

                # Create statistics display
                stats_container = ttk.Frame(self.stats_frame)
                stats_container.pack(fill="x")

                # Period info
                period_label = ttk.Label(
                    stats_container,
                    text=f"Period: {date_from} to {date_to}",
                    font=("TkDefaultFont", 9),
                    foreground="#666666"
                )
                period_label.pack(side="left", padx=(0, 20))

                # Transaction count
                count_label = ttk.Label(
                    stats_container,
                    text=f"Transactions: {count:,}",
                    font=("TkDefaultFont", 9, "bold")
                )
                count_label.pack(side="left", padx=(0, 20))

                # Income
                income_label = ttk.Label(
                    stats_container,
                    text=f"Income: ${income:,.2f}",
                    font=("TkDefaultFont", 9, "bold"),
                    foreground="#27ae60"
                )
                income_label.pack(side="left", padx=(0, 20))

                # Expense
                expense_label = ttk.Label(
                    stats_container,
                    text=f"Expenses: ${expense:,.2f}",
                    font=("TkDefaultFont", 9, "bold"),
                    foreground="#e74c3c"
                )
                expense_label.pack(side="left", padx=(0, 20))

                # Net
                net_color = "#27ae60" if net >= 0 else "#e74c3c"
                net_label = ttk.Label(
                    stats_container,
                    text=f"Net: ${net:,.2f}",
                    font=("TkDefaultFont", 10, "bold"),
                    foreground=net_color
                )
                net_label.pack(side="left")

        except Exception as e:
            # Silently fail statistics update
            pass

    def save_chart(self):
        """Save the current chart to a file"""
        if not self.chart_generator.figure:
            messagebox.showinfo("Save Chart", "Please generate a chart first")
            return

        try:
            # Get chart type for filename
            chart_type = self.chart_type_var.get()
            default_filename = f"{chart_type}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

            # Save chart
            if self.chart_generator.save_chart(default_filename):
                self.status_var.set("Chart saved successfully")
            else:
                self.status_var.set("Chart save cancelled")

        except Exception as e:
            log.exception("Failed to save chart")

            messagebox.showerror("Save Error", "Could not save. Please try again.")
            self.status_var.set(f"Save error: {str(e)}")
