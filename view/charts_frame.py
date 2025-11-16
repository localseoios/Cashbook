import datetime
import os
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from utils.visualization import ChartGenerator
from view.components.date_picker import DatePicker


class ChartsFrame(ttk.Frame):
    """Charts frame for displaying financial visualizations"""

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

        # Current chart
        self.current_chart_type = None
        self.chart_canvas = None

        # Create widgets
        self.create_widgets()

    def create_widgets(self):
        # Main frame with padding
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text="Financial Charts", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")

        if self.close_callback:
            close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
            close_button.pack(side="right")

        # Split into left and right panes
        paned_window = ttk.PanedWindow(main_frame, orient="horizontal")
        paned_window.pack(fill="both", expand=True)

        # Left pane: Chart selection and parameters
        left_frame = ttk.Frame(paned_window, padding=10)
        paned_window.add(left_frame, weight=1)

        # Right pane: Chart display
        right_frame = ttk.Frame(paned_window, padding=10)
        paned_window.add(right_frame, weight=3)

        # Chart selection
        chart_select_frame = ttk.Labelframe(left_frame, text="Chart Type", padding=10)
        chart_select_frame.pack(fill="x", pady=(0, 10))

        self.chart_type_var = tk.StringVar(value="income_vs_expenses")

        chart_types = [
            ("Income vs Expenses", "income_vs_expenses"),
            ("Category Breakdown", "category_breakdown"),
            ("Monthly Trends", "monthly_trends"),
            ("Balance History", "balance_history")
        ]

        for text, value in chart_types:
            ttk.Radiobutton(
                chart_select_frame,
                text=text,
                value=value,
                variable=self.chart_type_var,
                command=self.on_chart_type_changed
            ).pack(anchor="w", pady=2)

        # Chart parameters
        self.params_frame = ttk.Labelframe(left_frame, text="Chart Parameters", padding=10)
        self.params_frame.pack(fill="x", pady=(0, 10))

        # Date range
        date_frame = ttk.Frame(self.params_frame)
        date_frame.pack(fill="x", pady=5)

        ttk.Label(date_frame, text="Date Range:").grid(row=0, column=0, sticky="w", pady=5)

        date_range_frame = ttk.Frame(date_frame)
        date_range_frame.grid(row=0, column=1, sticky="w", pady=5)

        # Date range options
        self.date_range_var = tk.StringVar(value="last_12_months")

        date_ranges = [
            ("Last 30 Days", "last_30_days"),
            ("Last 3 Months", "last_3_months"),
            ("Last 6 Months", "last_6_months"),
            ("Last 12 Months", "last_12_months"),
            ("This Year", "this_year"),
            ("Last Year", "last_year"),
            ("Custom", "custom")
        ]

        date_range_combobox = ttk.Combobox(
            date_range_frame,
            textvariable=self.date_range_var,
            values=[text for text, _ in date_ranges],
            state="readonly",
            width=15
        )
        date_range_combobox.current(3)  # Default to "Last 12 Months"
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

        # Category type selection (for pie chart)
        self.category_type_frame = ttk.Frame(self.params_frame)

        ttk.Label(self.category_type_frame, text="Category Type:").grid(row=0, column=0, sticky="w")

        self.category_type_var = tk.StringVar(value="expense")

        ttk.Radiobutton(
            self.category_type_frame,
            text="Expense",
            value="expense",
            variable=self.category_type_var
        ).grid(row=0, column=1, sticky="w", padx=(0, 10))

        ttk.Radiobutton(
            self.category_type_frame,
            text="Income",
            value="income",
            variable=self.category_type_var
        ).grid(row=0, column=2, sticky="w")

        # Hide category type frame by default

        # Generate chart button
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill="x", pady=10)

        generate_button = ttk.Button(
            button_frame,
            text="Generate Chart",
            command=self.generate_chart,
            bootstyle=SUCCESS
        )
        generate_button.pack(side="left", padx=(0, 10))

        save_button = ttk.Button(
            button_frame,
            text="Save Chart",
            command=self.save_chart,
            bootstyle=INFO
        )
        save_button.pack(side="left")

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", side="bottom", pady=(10, 0))

        # Chart display frame
        self.chart_frame = ttk.Labelframe(right_frame, text="Chart", padding=10)
        self.chart_frame.pack(fill="both", expand=True)

        # Create placeholder for chart
        placeholder = ttk.Label(self.chart_frame, text="Select a chart type and click 'Generate Chart'")
        placeholder.pack(fill="both", expand=True)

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

        if date_range == "Last 30 Days":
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
            return self.date_from_picker.get_date(), self.date_to_picker.get_date()

        # Default to last 12 months
        start_date = today - datetime.timedelta(days=365)
        return start_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")

    def generate_chart(self):
        """Generate the selected chart"""
        chart_type = self.chart_type_var.get()

        try:
            # Get date range
            date_from, date_to = self.get_date_range()

            # Get account ID
            account_name = self.account_var.get()
            account_id = self.account_map.get(account_name)

            # Clear existing chart
            for widget in self.chart_frame.winfo_children():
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

            # Embed chart in frame
            self.chart_canvas = self.chart_generator.embed_chart(self.chart_frame)

            # Update status
            self.status_var.set("Chart generated successfully")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate chart: {str(e)}")
            self.status_var.set(f"Error: {str(e)}")

    def save_chart(self):
        """Save the current chart to a file"""
        if not self.chart_generator.figure:
            messagebox.showinfo("Save Chart", "Please generate a chart first")
            return

        try:
            # Get chart type for filename
            chart_type = self.chart_type_var.get()
            default_filename = f"{chart_type}_{datetime.datetime.now().strftime('%Y%m%d')}.png"

            # Save chart
            if self.chart_generator.save_chart(default_filename):
                self.status_var.set("Chart saved successfully")
            else:
                self.status_var.set("Chart save cancelled")

        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save chart: {str(e)}")
            self.status_var.set(f"Save error: {str(e)}")
