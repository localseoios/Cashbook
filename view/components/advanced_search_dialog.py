"""
Advanced Search Dialog for Cashbook Application
Provides comprehensive search with multiple criteria, filters, and advanced options
"""
import logging
import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

logger = logging.getLogger(__name__)
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from view.components.date_picker import DatePicker
from utils.global_search import GlobalSearchManager, SearchResult


class AdvancedSearchDialog(ttk.Toplevel):
    """
    Advanced search dialog with multiple criteria and filters
    """

    def __init__(self, parent, db_path: str, on_search_complete: callable = None):
        super().__init__(parent)
        self.db_path = db_path
        self.on_search_complete = on_search_complete
        self.search_manager = GlobalSearchManager(db_path)
        self.search_criteria = {}

        self.setup_dialog()
        self.setup_ui()
        self.load_filter_options()
        self.search_entry.focus_set()

    def setup_dialog(self):
        """Setup dialog properties"""
        self.title("Advanced Search")
        self.geometry("800x700")
        self.minsize(600, 400)
        self.resizable(True, True)
        self.transient(self.master)
        self.grab_set()

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda e: self._close())
        self.bind("<F1>", lambda e: self._show_help())

        # Center the dialog
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def setup_ui(self):
        """Setup the user interface"""
        # Main container with scrolling
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Title
        title_label = ttk.Label(
            main_frame,
            text="Advanced Search",
            font=("TkDefaultFont", 16, "bold")
        )
        title_label.pack(pady=(0, 20))

        # Create notebook for different search categories
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill="both", expand=True, pady=(0, 10))

        # Setup tabs
        self.setup_general_tab()
        self.setup_financial_tab()
        self.setup_date_range_tab()
        self.setup_advanced_tab()

        # Buttons frame
        self.setup_buttons(main_frame)

    def setup_general_tab(self):
        """Setup general search criteria tab"""
        general_frame = ttk.Frame(self.notebook)
        self.notebook.add(general_frame, text="General")

        # Search text
        text_frame = ttk.Labelframe(general_frame, text="Search Text", padding=10)
        text_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(text_frame, text="Search for:").grid(row=0, column=0, sticky="w", pady=5)
        self.search_text_var = tk.StringVar()
        self.search_entry = ttk.Entry(text_frame, textvariable=self.search_text_var, width=50)
        self.search_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        text_frame.columnconfigure(1, weight=1)

        # Search options
        options_frame = ttk.Labelframe(general_frame, text="Search Options", padding=10)
        options_frame.pack(fill="x", pady=(0, 10))

        self.case_sensitive_var = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="Case sensitive",
            variable=self.case_sensitive_var
        ).grid(row=0, column=0, sticky="w", pady=2)

        self.whole_words_var = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="Whole words only",
            variable=self.whole_words_var
        ).grid(row=1, column=0, sticky="w", pady=2)

        self.regex_search_var = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="Use regular expressions",
            variable=self.regex_search_var
        ).grid(row=2, column=0, sticky="w", pady=2)

        # Data types to search
        types_frame = ttk.Labelframe(general_frame, text="Search In", padding=10)
        types_frame.pack(fill="both", expand=True)

        self.search_types = {
            'transactions': tk.BooleanVar(value=True),
            'clients': tk.BooleanVar(value=True),
            'accounts': tk.BooleanVar(value=True),
            'categories': tk.BooleanVar(value=True),
            'invoices': tk.BooleanVar(value=True),
            'bills': tk.BooleanVar(value=True)
        }

        type_labels = {
            'transactions': 'Transactions',
            'clients': 'Clients',
            'accounts': 'Accounts',
            'categories': 'Categories',
            'invoices': 'Invoices',
            'bills': 'Bills'
        }

        row = 0
        col = 0
        for search_type, var in self.search_types.items():
            cb = ttk.Checkbutton(
                types_frame,
                text=type_labels[search_type],
                variable=var
            )
            cb.grid(row=row, column=col, sticky="w", padx=10, pady=5)
            col += 1
            if col > 2:
                col = 0
                row += 1

    def setup_financial_tab(self):
        """Setup financial criteria tab"""
        financial_frame = ttk.Frame(self.notebook)
        self.notebook.add(financial_frame, text="Financial")

        # Amount range
        amount_frame = ttk.Labelframe(financial_frame, text="Amount Range", padding=10)
        amount_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(amount_frame, text="Minimum Amount:").grid(row=0, column=0, sticky="w", pady=5)
        self.min_amount_var = tk.StringVar()
        min_amount_entry = ttk.Entry(amount_frame, textvariable=self.min_amount_var, width=15)
        min_amount_entry.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)

        ttk.Label(amount_frame, text="Maximum Amount:").grid(row=1, column=0, sticky="w", pady=5)
        self.max_amount_var = tk.StringVar()
        max_amount_entry = ttk.Entry(amount_frame, textvariable=self.max_amount_var, width=15)
        max_amount_entry.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)

        # Account filter
        account_frame = ttk.Labelframe(financial_frame, text="Account Filter", padding=10)
        account_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(account_frame, text="Account:").grid(row=0, column=0, sticky="w", pady=5)
        self.account_var = tk.StringVar()
        self.account_combo = ttk.Combobox(
            account_frame,
            textvariable=self.account_var,
            state="readonly",
            width=30
        )
        self.account_combo.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        account_frame.columnconfigure(1, weight=1)

        # Category filter
        category_frame = ttk.Labelframe(financial_frame, text="Category Filter", padding=10)
        category_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(category_frame, text="Category:").grid(row=0, column=0, sticky="w", pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(
            category_frame,
            textvariable=self.category_var,
            state="readonly",
            width=30
        )
        self.category_combo.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        category_frame.columnconfigure(1, weight=1)

        # Transaction type
        type_frame = ttk.Labelframe(financial_frame, text="Transaction Type", padding=10)
        type_frame.pack(fill="x", pady=(0, 10))

        self.transaction_type_var = tk.StringVar()
        type_combo = ttk.Combobox(
            type_frame,
            textvariable=self.transaction_type_var,
            values=["All Types", "Income", "Expense", "Transfer"],
            state="readonly",
            width=20
        )
        type_combo.set("All Types")
        type_combo.pack(anchor="w")

        # Reconciliation status
        reconcile_frame = ttk.Labelframe(financial_frame, text="Reconciliation Status", padding=10)
        reconcile_frame.pack(fill="x")

        self.reconcile_status_var = tk.StringVar()
        reconcile_combo = ttk.Combobox(
            reconcile_frame,
            textvariable=self.reconcile_status_var,
            values=["All", "Reconciled", "Unreconciled"],
            state="readonly",
            width=20
        )
        reconcile_combo.set("All")
        reconcile_combo.pack(anchor="w")

    def setup_date_range_tab(self):
        """Setup date range criteria tab"""
        date_frame = ttk.Frame(self.notebook)
        self.notebook.add(date_frame, text="Date Range")

        # Date range selection
        range_frame = ttk.Labelframe(date_frame, text="Date Range", padding=10)
        range_frame.pack(fill="x", pady=(0, 10))

        # Quick date range buttons
        quick_frame = ttk.Frame(range_frame)
        quick_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(quick_frame, text="Quick Ranges:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")

        quick_buttons_frame = ttk.Frame(quick_frame)
        quick_buttons_frame.pack(fill="x", pady=5)

        quick_ranges = [
            ("Today", 0),
            ("Yesterday", 1),
            ("Last 7 Days", 7),
            ("Last 30 Days", 30),
            ("Last 90 Days", 90),
            ("This Year", 365)
        ]

        for text, days in quick_ranges:
            btn = ttk.Button(
                quick_buttons_frame,
                text=text,
                command=lambda d=days: self.set_quick_date_range(d),
                bootstyle="info-outline"
            )
            btn.pack(side="left", padx=2)

        # Custom date range
        custom_frame = ttk.Frame(range_frame)
        custom_frame.pack(fill="x", pady=10)

        ttk.Label(custom_frame, text="Custom Range:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")

        dates_frame = ttk.Frame(custom_frame)
        dates_frame.pack(fill="x", pady=5)

        # From date
        ttk.Label(dates_frame, text="From:").grid(row=0, column=0, sticky="w", pady=5)
        self.from_date_picker = DatePicker(dates_frame)
        self.from_date_picker.grid(row=0, column=1, sticky="w", padx=(10, 20), pady=5)

        # To date
        ttk.Label(dates_frame, text="To:").grid(row=0, column=2, sticky="w", pady=5)
        self.to_date_picker = DatePicker(dates_frame)
        self.to_date_picker.grid(row=0, column=3, sticky="w", padx=(10, 0), pady=5)

        # Date field selection
        field_frame = ttk.Labelframe(date_frame, text="Date Field", padding=10)
        field_frame.pack(fill="x")

        self.date_field_var = tk.StringVar(value="date")
        date_fields = [
            ("Transaction Date", "date"),
            ("Created Date", "created_date"),
            ("Modified Date", "modified_date"),
            ("Due Date", "due_date")
        ]

        for text, value in date_fields:
            rb = ttk.Radiobutton(
                field_frame,
                text=text,
                variable=self.date_field_var,
                value=value
            )
            rb.pack(anchor="w", pady=2)

    def setup_advanced_tab(self):
        """Setup advanced search options tab"""
        advanced_frame = ttk.Frame(self.notebook)
        self.notebook.add(advanced_frame, text="Advanced")

        # Result options
        result_frame = ttk.Labelframe(advanced_frame, text="Result Options", padding=10)
        result_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(result_frame, text="Maximum Results:").grid(row=0, column=0, sticky="w", pady=5)
        self.max_results_var = tk.StringVar(value="100")
        max_results_entry = ttk.Entry(result_frame, textvariable=self.max_results_var, width=10)
        max_results_entry.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)

        ttk.Label(result_frame, text="Minimum Relevance:").grid(row=1, column=0, sticky="w", pady=5)
        self.min_relevance_var = tk.StringVar(value="0.1")
        min_relevance_entry = ttk.Entry(result_frame, textvariable=self.min_relevance_var, width=10)
        min_relevance_entry.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)

        # Sort options
        sort_frame = ttk.Labelframe(advanced_frame, text="Sort Options", padding=10)
        sort_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(sort_frame, text="Sort by:").grid(row=0, column=0, sticky="w", pady=5)
        self.sort_by_var = tk.StringVar(value="relevance")
        sort_combo = ttk.Combobox(
            sort_frame,
            textvariable=self.sort_by_var,
            values=["relevance", "date", "amount", "name", "type"],
            state="readonly",
            width=15
        )
        sort_combo.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)

        ttk.Label(sort_frame, text="Order:").grid(row=1, column=0, sticky="w", pady=5)
        self.sort_order_var = tk.StringVar(value="desc")
        order_combo = ttk.Combobox(
            sort_frame,
            textvariable=self.sort_order_var,
            values=["desc", "asc"],
            state="readonly",
            width=15
        )
        order_combo.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)

        # Field-specific search
        fields_frame = ttk.Labelframe(advanced_frame, text="Field-Specific Search", padding=10)
        fields_frame.pack(fill="both", expand=True)

        ttk.Label(fields_frame, text="Search specific fields:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")

        # Create field search entries
        self.field_searches = {}
        field_names = [
            ("Description", "description"),
            ("Reference", "reference"),
            ("Notes", "notes"),
            ("Client Name", "client_name"),
            ("Invoice Number", "invoice_number")
        ]

        fields_grid_frame = ttk.Frame(fields_frame)
        fields_grid_frame.pack(fill="x", pady=5)

        row = 0
        for label, field in field_names:
            ttk.Label(fields_grid_frame, text=f"{label}:").grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            entry = ttk.Entry(fields_grid_frame, textvariable=var, width=25)
            entry.grid(row=row, column=1, sticky="ew", padx=(10, 0), pady=2)
            self.field_searches[field] = var
            row += 1

        fields_grid_frame.columnconfigure(1, weight=1)

    def setup_buttons(self, parent):
        """Setup dialog buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill="x", pady=10)

        # Left side buttons
        left_frame = ttk.Frame(button_frame)
        left_frame.pack(side="left")

        ttk.Button(
            left_frame,
            text="Clear All",
            command=self.clear_all_criteria,
            bootstyle="warning-outline"
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            left_frame,
            text="Save Search",
            command=self.save_search_criteria,
            bootstyle="info-outline"
        ).pack(side="left", padx=5)

        ttk.Button(
            left_frame,
            text="Load Search",
            command=self.load_search_criteria,
            bootstyle="secondary-outline"
        ).pack(side="left", padx=5)

        # Right side buttons
        right_frame = ttk.Frame(button_frame)
        right_frame.pack(side="right")

        ttk.Button(
            right_frame,
            text="Cancel",
            command=self._close,
            bootstyle="secondary"
        ).pack(side="right", padx=(5, 0))

        ttk.Button(
            right_frame,
            text="Search",
            command=self.perform_search,
            bootstyle="primary"
        ).pack(side="right")

    def load_filter_options(self):
        """Load filter options from database"""
        try:
            from utils.db_utils import get_db_connection
            with get_db_connection(self.db_path, row_factory=True) as (conn, cursor):
                # Load accounts
                cursor.execute("SELECT name FROM accounts ORDER BY name")
                accounts = ["All Accounts"] + [row[0] for row in cursor.fetchall()]
                self.account_combo['values'] = accounts
                self.account_combo.set("All Accounts")

                # Load categories
                cursor.execute("SELECT name FROM categories ORDER BY name")
                categories = ["All Categories"] + [row[0] for row in cursor.fetchall()]
                self.category_combo['values'] = categories
                self.category_combo.set("All Categories")

        except Exception as e:
            logger.error(f"Error loading filter options: {e}")

    def set_quick_date_range(self, days_back: int):
        """Set quick date range"""
        if days_back == 0:  # Today
            date = datetime.now().date()
            self.from_date_picker.set_date(date)
            self.to_date_picker.set_date(date)
        elif days_back == 1:  # Yesterday
            date = (datetime.now() - timedelta(days=1)).date()
            self.from_date_picker.set_date(date)
            self.to_date_picker.set_date(date)
        else:  # Last N days
            to_date = datetime.now().date()
            from_date = (datetime.now() - timedelta(days=days_back)).date()
            self.from_date_picker.set_date(from_date)
            self.to_date_picker.set_date(to_date)

    def clear_all_criteria(self):
        """Clear all search criteria"""
        # Clear text fields
        self.search_text_var.set("")
        self.min_amount_var.set("")
        self.max_amount_var.set("")

        # Reset dropdowns
        self.account_combo.set("All Accounts")
        self.category_combo.set("All Categories")
        self.transaction_type_var.set("All Types")
        self.reconcile_status_var.set("All")

        # Reset checkboxes
        for var in self.search_types.values():
            var.set(True)

        self.case_sensitive_var.set(False)
        self.whole_words_var.set(False)
        self.regex_search_var.set(False)

        # Clear date pickers
        self.from_date_picker.clear()
        self.to_date_picker.clear()

        # Clear field searches
        for var in self.field_searches.values():
            var.set("")

        # Reset advanced options
        self.max_results_var.set("100")
        self.min_relevance_var.set("0.1")
        self.sort_by_var.set("relevance")
        self.sort_order_var.set("desc")

    def build_search_criteria(self) -> Dict[str, Any]:
        """Build search criteria dictionary from form inputs"""
        criteria = {}

        # Basic search text
        if self.search_text_var.get().strip():
            criteria['query'] = self.search_text_var.get().strip()

        # Search types
        selected_types = [
            search_type for search_type, var in self.search_types.items()
            if var.get()
        ]
        if selected_types:
            criteria['types'] = selected_types

        # Amount range
        try:
            if self.min_amount_var.get().strip():
                criteria['amount_min'] = float(self.min_amount_var.get())
        except ValueError:
            pass

        try:
            if self.max_amount_var.get().strip():
                criteria['amount_max'] = float(self.max_amount_var.get())
        except ValueError:
            pass

        # Account filter
        if self.account_var.get() and self.account_var.get() != "All Accounts":
            criteria['account'] = self.account_var.get()

        # Category filter
        if self.category_var.get() and self.category_var.get() != "All Categories":
            criteria['category'] = self.category_var.get()

        # Transaction type
        if self.transaction_type_var.get() != "All Types":
            criteria['transaction_type'] = self.transaction_type_var.get()

        # Reconciliation status
        if self.reconcile_status_var.get() != "All":
            criteria['reconciled'] = self.reconcile_status_var.get() == "Reconciled"

        # Date range
        from_date = self.from_date_picker.get_date()
        to_date = self.to_date_picker.get_date()

        if from_date:
            criteria['date_from'] = from_date.strftime("%Y-%m-%d")
        if to_date:
            criteria['date_to'] = to_date.strftime("%Y-%m-%d")

        if self.date_field_var.get() != "date":
            criteria['date_field'] = self.date_field_var.get()

        # Search options
        criteria['case_sensitive'] = self.case_sensitive_var.get()
        criteria['whole_words'] = self.whole_words_var.get()
        criteria['regex_search'] = self.regex_search_var.get()

        # Advanced options
        try:
            criteria['max_results'] = int(self.max_results_var.get())
        except ValueError:
            criteria['max_results'] = 100

        try:
            criteria['min_relevance'] = float(self.min_relevance_var.get())
        except ValueError:
            criteria['min_relevance'] = 0.1

        criteria['sort_by'] = self.sort_by_var.get()
        criteria['sort_order'] = self.sort_order_var.get()

        # Field-specific searches
        field_searches = {}
        for field, var in self.field_searches.items():
            if var.get().strip():
                field_searches[field] = var.get().strip()

        if field_searches:
            criteria['field_searches'] = field_searches

        return criteria

    def validate_criteria(self, criteria: Dict[str, Any]) -> bool:
        """Validate search criteria"""
        # Check if at least one search criterion is provided
        has_criteria = (
            criteria.get('query') or
            criteria.get('amount_min') is not None or
            criteria.get('amount_max') is not None or
            criteria.get('account') or
            criteria.get('category') or
            criteria.get('date_from') or
            criteria.get('date_to') or
            criteria.get('field_searches')
        )

        if not has_criteria:
            messagebox.showerror("Error", "Please specify at least one search criterion.")
            return False

        # Validate amount range
        if (criteria.get('amount_min') is not None and
            criteria.get('amount_max') is not None and
            criteria['amount_min'] > criteria['amount_max']):
            messagebox.showerror("Error", "Minimum amount cannot be greater than maximum amount.")
            return False

        # Validate date range
        if (criteria.get('date_from') and criteria.get('date_to') and
            criteria['date_from'] > criteria['date_to']):
            messagebox.showerror("Error", "From date cannot be later than to date.")
            return False

        # Validate search types
        if not criteria.get('types'):
            messagebox.showerror("Error", "Please select at least one data type to search.")
            return False

        return True

    def perform_search(self):
        """Perform the advanced search"""
        try:
            # Build criteria
            criteria = self.build_search_criteria()

            # Validate criteria
            if not self.validate_criteria(criteria):
                return

            # Store criteria for potential saving
            self.search_criteria = criteria

            # Perform search using enhanced search manager
            results = self.search_manager.advanced_search(criteria)

            # Call completion callback
            if self.on_search_complete:
                self.on_search_complete(results, criteria)

            # Close dialog
            self.master.focus_set()
            self.destroy()

        except Exception as e:
            logger.exception("An error occurred during search")

            messagebox.showerror("Search Error", "Search failed. Please try again.")

    def _show_help(self):
        """Show context-sensitive help for advanced search"""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="advanced_search")
        except Exception:
            pass

    def _close(self):
        self.master.focus_set()
        self.destroy()

    def save_search_criteria(self):
        """Save current search criteria"""
        criteria = self.build_search_criteria()
        if not criteria:
            messagebox.showwarning("Warning", "No search criteria to save.")
            return

        # Simple implementation - could be enhanced with named searches
        import json
        try:
            with open("saved_search.json", "w") as f:
                json.dump(criteria, f, indent=2)
            messagebox.showinfo("Success", "Search criteria saved successfully.")
        except Exception as e:
            logger.exception("Failed to save search criteria")

            messagebox.showerror("Error", "Could not save search criteria. Please try again.")

    def load_search_criteria(self):
        """Load saved search criteria"""
        import json
        try:
            with open("saved_search.json", "r") as f:
                criteria = json.load(f)

            self.apply_search_criteria(criteria)
            messagebox.showinfo("Success", "Search criteria loaded successfully.")

        except FileNotFoundError:
            messagebox.showwarning("Warning", "No saved search criteria found.")
        except Exception as e:
            logger.exception("Failed to load search criteria")

            messagebox.showerror("Error", "Could not load search criteria. Please try again.")

    def apply_search_criteria(self, criteria: Dict[str, Any]):
        """Apply search criteria to form fields"""
        # Clear current criteria first
        self.clear_all_criteria()

        # Apply loaded criteria
        if criteria.get('query'):
            self.search_text_var.set(criteria['query'])

        if criteria.get('amount_min') is not None:
            self.min_amount_var.set(str(criteria['amount_min']))

        if criteria.get('amount_max') is not None:
            self.max_amount_var.set(str(criteria['amount_max']))

        if criteria.get('account'):
            self.account_var.set(criteria['account'])

        if criteria.get('category'):
            self.category_var.set(criteria['category'])

        if criteria.get('transaction_type'):
            self.transaction_type_var.set(criteria['transaction_type'])

        if 'reconciled' in criteria:
            self.reconcile_status_var.set("Reconciled" if criteria['reconciled'] else "Unreconciled")

        # Apply search types
        if criteria.get('types'):
            # First clear all
            for var in self.search_types.values():
                var.set(False)
            # Then set selected ones
            for search_type in criteria['types']:
                if search_type in self.search_types:
                    self.search_types[search_type].set(True)

        # Apply search options
        self.case_sensitive_var.set(criteria.get('case_sensitive', False))
        self.whole_words_var.set(criteria.get('whole_words', False))
        self.regex_search_var.set(criteria.get('regex_search', False))

        # Apply dates
        if criteria.get('date_from'):
            try:
                date = datetime.strptime(criteria['date_from'], "%Y-%m-%d").date()
                self.from_date_picker.set_date(date)
            except ValueError:
                pass

        if criteria.get('date_to'):
            try:
                date = datetime.strptime(criteria['date_to'], "%Y-%m-%d").date()
                self.to_date_picker.set_date(date)
            except ValueError:
                pass

        # Apply field searches
        if criteria.get('field_searches'):
            for field, value in criteria['field_searches'].items():
                if field in self.field_searches:
                    self.field_searches[field].set(value)

        # Apply advanced options
        if criteria.get('max_results'):
            self.max_results_var.set(str(criteria['max_results']))

        if criteria.get('min_relevance'):
            self.min_relevance_var.set(str(criteria['min_relevance']))

        if criteria.get('sort_by'):
            self.sort_by_var.set(criteria['sort_by'])

        if criteria.get('sort_order'):
            self.sort_order_var.set(criteria['sort_order'])