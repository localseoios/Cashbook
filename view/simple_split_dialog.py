import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime, date

from model.split_transaction import SplitTransaction
from model.account import Account
from model.category import Category


class SimpleSplitDialog:
    """
    Simple split transaction dialog matching the reference image
    Uses the same table format as the company frame transaction table
    """

    def __init__(self, parent, db_path, transaction_data=None, split_transaction_id=None, callback=None):
        self.parent = parent
        self.db_path = db_path
        self.transaction_data = transaction_data
        self.split_transaction_id = split_transaction_id
        self.callback = callback

        # Initialize models
        self.split_transaction_model = SplitTransaction(db_path)
        self.account_model = Account(db_path)
        self.category_model = Category(db_path)

        # Data storage
        self.split_lines = []
        self.categories = {}
        self.accounts = {}

        # UI variables
        self.date_var = tk.StringVar()
        self.ref_var = tk.StringVar()
        self.total_amount = 0.0

        # Currency support
        self.currency_symbol = self.get_currency_symbol()

        # Create and show dialog
        self.create_dialog()
        self.load_data()

        if self.split_transaction_id:
            self.load_existing_split()
        elif self.transaction_data:
            self.load_from_transaction()

    def get_currency_symbol(self):
        """Get currency symbol for this company"""
        try:
            from utils.currency_utils import get_currency_symbol
            return get_currency_symbol(self.db_path)
        except Exception:
            return "$"  # Fallback

    def create_dialog(self):
        """Create the split transaction dialog with improved UX design"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Split Transaction Entry")

        # Set minimum size to ensure all buttons are visible
        self.dialog.minsize(900, 700)

        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        self.dialog.configure(bg='#f8f9fa')

        # Center the dialog — cap size to screen bounds
        self.dialog.update_idletasks()
        screen_w = self.dialog.winfo_screenwidth()
        screen_h = self.dialog.winfo_screenheight()
        width = min(1050, screen_w - 100)
        height = min(900, screen_h - 100)
        x = (screen_w // 2) - (width // 2)
        y = (screen_h // 2) - (height // 2)
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")

        # Main container with better padding
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title section with visual hierarchy
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(title_frame, text="Split Transaction Entry",
                                font=("TkDefaultFont", 16, "bold"), foreground="#2c3e50")
        title_label.pack(side="left")

        # Action buttons (top right) with better styling
        action_frame = ttk.Frame(title_frame)
        action_frame.pack(side="right")

        help_btn = ttk.Button(action_frame, text="Help", width=10,
                              command=self.show_help, bootstyle="info-outline")
        help_btn.pack(side="left", padx=(0, 10))

        exit_btn = ttk.Button(action_frame, text="Close", width=10,
                              command=self.close_dialog, bootstyle="danger-outline")
        exit_btn.pack(side="left")

        # Transaction details section with improved layout
        details_frame = ttk.Labelframe(main_frame, text="Transaction Details", padding=15)
        details_frame.pack(fill="x", pady=(0, 20))

        # Configure grid for better alignment
        details_frame.columnconfigure(1, weight=1)
        details_frame.columnconfigure(3, weight=1)

        # Date field with better styling
        ttk.Label(details_frame, text="Date:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        date_entry = ttk.Entry(details_frame, textvariable=self.date_var, width=15, font=("TkDefaultFont", 10))
        date_entry.grid(row=0, column=1, sticky="w", padx=(0, 30), pady=5)

        # Reference field with better styling
        ttk.Label(details_frame, text="Reference:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=2, sticky="w", padx=(0, 10), pady=5)
        ref_entry = ttk.Entry(details_frame, textvariable=self.ref_var, width=25, font=("TkDefaultFont", 10))
        ref_entry.grid(row=0, column=3, sticky="ew", pady=5)

        # Split lines section with improved design
        split_frame = ttk.Labelframe(main_frame, text="Split Transaction Lines", padding=15)
        split_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Create treeview with essential accounting columns and improved styling with grid lines
        columns = ("category", "notes", "income", "expense")

        # Configure style for grid lines
        style = ttk.Style()
        style.configure("Grid.Treeview",
                        rowheight=25,
                        borderwidth=1,
                        relief="solid")
        style.configure("Grid.Treeview.Heading",
                        font=("TkDefaultFont", 10, "bold"),
                        background="#e0e0e0",
                        foreground="#000000")

        self.tree = ttk.Treeview(split_frame, columns=columns, show="headings", height=10,
                                 style="Grid.Treeview")

        # Configure columns for essential accounting elements (removed GST as not needed yet)
        self.tree.heading("category", text="Category", anchor="w")
        self.tree.heading("notes", text="Notes", anchor="w")
        self.tree.heading("income", text="Income", anchor="e")
        self.tree.heading("expense", text="Expense", anchor="e")

        # Column widths (redistributed space from removed GST column)
        self.tree.column("category", width=220, anchor="w", stretch=True, minwidth=180)
        self.tree.column("notes", width=350, anchor="w", stretch=True, minwidth=250)
        self.tree.column("income", width=150, anchor="e", stretch=False, minwidth=130)
        self.tree.column("expense", width=150, anchor="e", stretch=False, minwidth=130)

        # Add alternating row colors for better grid visibility
        self.tree.tag_configure('oddrow', background='#ffffff')
        self.tree.tag_configure('evenrow', background='#f0f0f0')

        # Scrollbar with better styling
        scrollbar = ttk.Scrollbar(split_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Pack treeview and scrollbar with improved layout
        self.tree.pack(side="left", fill="both", expand=True, pady=(10, 0))
        scrollbar.pack(side="right", fill="y", pady=(10, 0))

        # Enable double-click for inline editing
        self.tree.bind("<Double-1>", self.on_double_click_edit)

        # Totals section with improved visual design - REDESIGNED for clarity
        totals_frame = ttk.Labelframe(main_frame, text="Transaction Totals", padding=15)
        totals_frame.pack(fill="x", pady=(0, 15))

        # Create totals grid with better alignment and spacing
        totals_grid = ttk.Frame(totals_frame)
        totals_grid.pack(expand=True, fill="x")

        # Configure grid columns for proper alignment
        totals_grid.columnconfigure(0, weight=0)  # Label
        totals_grid.columnconfigure(1, weight=1)  # Value
        totals_grid.columnconfigure(2, weight=0)  # Spacer
        totals_grid.columnconfigure(3, weight=0)  # Label
        totals_grid.columnconfigure(4, weight=1)  # Value

        # Income row - NO COLORS, clear alignment
        ttk.Label(totals_grid, text="Income Total:",
                  font=("TkDefaultFont", 11, "bold")).grid(row=0, column=0, sticky="e", padx=(0, 10), pady=5)

        self.total_income_var = tk.StringVar(value="$0.00")
        ttk.Label(totals_grid, textvariable=self.total_income_var,
                  font=("TkDefaultFont", 12, "bold")).grid(row=0, column=1, sticky="w", pady=5)

        # Spacer
        ttk.Label(totals_grid, text="").grid(row=0, column=2, padx=30)

        # Expense row - NO COLORS, clear alignment
        ttk.Label(totals_grid, text="Expense Total:",
                  font=("TkDefaultFont", 11, "bold")).grid(row=0, column=3, sticky="e", padx=(0, 10), pady=5)

        self.total_expense_var = tk.StringVar(value="$0.00")
        ttk.Label(totals_grid, textvariable=self.total_expense_var,
                  font=("TkDefaultFont", 12, "bold")).grid(row=0, column=4, sticky="w", pady=5)

        # Separator line
        separator = ttk.Separator(totals_frame, orient="horizontal")
        separator.pack(fill="x", pady=(10, 10))

        # Balance indicator - with color only for status
        self.balance_var = tk.StringVar(value="Balanced ✓")
        self.balance_label = ttk.Label(totals_frame, textvariable=self.balance_var,
                                       font=("TkDefaultFont", 11, "bold"), foreground="#27ae60")
        self.balance_label.pack(pady=(0, 5))

        # Action buttons with improved design and layout
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill="x", pady=(0, 10))

        # Left side buttons (line management)
        left_buttons = ttk.Frame(action_frame)
        left_buttons.pack(side="left")

        add_btn = ttk.Button(left_buttons, text="Add Line", command=self.add_split_line,
                             bootstyle="success", width=12)
        add_btn.pack(side="left", padx=(0, 10))

        remove_btn = ttk.Button(left_buttons, text="Remove Line", command=self.remove_split_line,
                                bootstyle="warning", width=12)
        remove_btn.pack(side="left", padx=(0, 10))

        edit_btn = ttk.Button(left_buttons, text="Edit Line", command=self.edit_split_line,
                              bootstyle="info", width=12)
        edit_btn.pack(side="left", padx=(0, 10))

        duplicate_btn = ttk.Button(left_buttons, text="Duplicate", command=self.duplicate_split_line,
                                   bootstyle="secondary", width=12)
        duplicate_btn.pack(side="left")

        # Right side buttons (main actions)
        right_buttons = ttk.Frame(action_frame)
        right_buttons.pack(side="right")

        cancel_btn = ttk.Button(right_buttons, text="Cancel", command=self.close_dialog,
                                bootstyle="secondary", width=12)
        cancel_btn.pack(side="left", padx=(0, 10))

        save_btn = ttk.Button(right_buttons, text="Save Split", command=self.save_split_transaction,
                              bootstyle="primary", width=12)
        save_btn.pack(side="left")

        # Setup keyboard shortcuts
        self._setup_keyboard_shortcuts()

    def _insert_tree_row(self, values):
        """Helper method to insert row with alternating colors"""
        row_count = len(self.tree.get_children())
        tag = 'evenrow' if row_count % 2 == 0 else 'oddrow'
        return self.tree.insert("", "end", values=values, tags=(tag,))

        # Add keyboard shortcuts and UX improvements
        self._setup_keyboard_shortcuts()
        self._setup_tooltips()

        # Add initial line if we have transaction data
        if self.transaction_data:
            self.add_initial_line()

        # Initial totals calculation
        self.update_totals()

    def load_data(self):
        """Load categories and accounts with enhanced organization"""
        try:
            # Load categories with type information - FIXED: use get_all_categories()
            categories = self.category_model.get_all_categories()
            self.categories = {}
            self.income_categories = []
            self.expense_categories = []

            for cat in categories:
                cat_name = cat['name']
                cat_type = cat.get('type', 'Expense')
                self.categories[cat_name] = cat['id']

                # Organize by type for better UX
                # Revenue type categories are income categories
                if cat_type == 'Revenue':
                    self.income_categories.append(cat_name)
                elif cat_type == 'Expense':
                    self.expense_categories.append(cat_name)
                else:
                    # Asset, Liability, Equity categories go to expense list by default
                    self.expense_categories.append(cat_name)

            # Sort categories alphabetically
            self.income_categories.sort()
            self.expense_categories.sort()

            # Create combined sorted list for general use
            self.all_categories = sorted(self.categories.keys())

            # Load accounts
            accounts = self.account_model.get_all_accounts()
            self.accounts = {acc['name']: acc['id'] for acc in accounts}

            # Build grouped category cache for enhanced selection
            self._build_grouped_category_cache()

        except Exception as e:
            print(f"Error loading data: {e}")
            # Fallback data
            self.categories = {"Uncategorized": 1}
            self.all_categories = ["Uncategorized"]
            self.income_categories = []
            self.expense_categories = ["Uncategorized"]
            self.accounts = {"Default": 1}
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def _build_grouped_category_cache(self):
        """Build category cache grouped by type (Income, Expense, Balance Sheet)"""
        try:
            # Get all categories with type info
            categories = self.category_model.get_all_categories()

            # Group categories into 3 main types
            income_cats = []
            expense_cats = []
            balance_sheet_cats = []

            for cat in categories:
                if not cat or 'name' not in cat:
                    continue
                cat_type = cat.get('type', '').lower()
                cat_name = cat['name']

                # Map category types to 3 groups
                if cat_type in ('income', 'revenue', 'sales', 'other income'):
                    income_cats.append(cat_name)
                elif cat_type == 'expense':
                    expense_cats.append(cat_name)
                else:
                    # Everything else goes to Balance Sheet (Assets, Liabilities, Equity)
                    balance_sheet_cats.append(cat_name)

            # Sort each group alphabetically
            income_cats.sort(key=str.lower)
            expense_cats.sort(key=str.lower)
            balance_sheet_cats.sort(key=str.lower)

            # Store grouped structure
            self._cached_categories_grouped = {
                'income': income_cats,
                'expense': expense_cats,
                'balance_sheet': balance_sheet_cats
            }

            # Build flat list with group headers for display
            self._cached_categories_flat = []
            self._cached_categories_selectable = []

            if income_cats:
                self._cached_categories_flat.append("-- Income --")
                for cat in income_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            if expense_cats:
                self._cached_categories_flat.append("-- Expense --")
                for cat in expense_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            if balance_sheet_cats:
                self._cached_categories_flat.append("-- Balance Sheet --")
                for cat in balance_sheet_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            # Fallback if no categories
            if not self._cached_categories_flat:
                self._cached_categories_flat = ["Uncategorized"]
                self._cached_categories_selectable = ["Uncategorized"]

        except Exception as e:
            print(f"Error building category cache: {e}")
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def _fuzzy_match_score(self, query: str, target: str) -> int:
        """
        Calculate fuzzy match score between query and target string.
        Higher score = better match.
        """
        # Exact match
        if query == target:
            return 1000

        # Starts with query
        if target.startswith(query):
            return 500 + len(query) * 10

        # Contains query as substring
        if query in target:
            # Earlier position is better
            pos = target.find(query)
            return 300 - pos + len(query) * 5

        # Word boundary match (query matches start of a word)
        words = target.split()
        for i, word in enumerate(words):
            if word.startswith(query):
                return 200 - i * 10 + len(query) * 3

        # Character sequence match (all chars appear in order)
        query_idx = 0
        for char in target:
            if query_idx < len(query) and char == query[query_idx]:
                query_idx += 1
        if query_idx == len(query):
            return 100 + len(query) * 2

        return 0

    def _filter_categories_by_text(self, combo_widget, typed_text, cursor_pos=None):
        """Filter categories based on typed text using fuzzy matching"""
        try:
            if not typed_text:
                # Reset to full grouped list
                combo_widget['values'] = self._cached_categories_flat
                return

            typed_lower = typed_text.lower()

            # Use fuzzy matching with scoring
            scored_matches = []
            for cat in self._cached_categories_selectable:
                score = self._fuzzy_match_score(typed_lower, cat.lower())
                if score > 0:
                    scored_matches.append((cat, score))

            # Sort by score (highest first)
            scored_matches.sort(key=lambda x: x[1], reverse=True)

            # Extract category names
            matching = [cat for cat, score in scored_matches]

            if matching:
                combo_widget['values'] = matching
            else:
                # No matches, show all
                combo_widget['values'] = self._cached_categories_flat

            # Restore typed text and cursor position (dropdown may have overwritten it)
            try:
                if combo_widget.winfo_exists():
                    combo_widget.set(typed_text)
                    combo_widget.icursor(cursor_pos if cursor_pos is not None else len(typed_text))
            except Exception:
                pass

        except Exception as e:
            print(f"Error filtering categories: {e}")

    def _on_grouped_category_keypress(self, event, combo_widget):
        """Handle keyboard input for grouped category search with fuzzy matching"""
        # Ignore special keys
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Return', 'Tab', 'Escape',
                            'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
            return

        # Capture typed text NOW before dropdown can overwrite it
        try:
            typed = combo_widget.get()
            cursor_pos = combo_widget.index(tk.INSERT)
        except Exception:
            typed = combo_widget.get()
            cursor_pos = len(typed)

        # For BackSpace/Delete, capture after keystroke processes
        if event.keysym in ('BackSpace', 'Delete'):
            def _capture_and_filter():
                try:
                    t = combo_widget.get()
                    cp = combo_widget.index(tk.INSERT) if combo_widget.winfo_exists() else len(t)
                except Exception:
                    t = ""
                    cp = 0
                self._filter_categories_by_text(combo_widget, t.strip(), cp)
            self.dialog.after(10, _capture_and_filter)
            return

        # Store and schedule filter with typed text
        def _do_filter():
            self._filter_categories_by_text(combo_widget, typed.strip(), cursor_pos)
        self.dialog.after(10, _do_filter)

    def _on_grouped_category_selected(self, event, combo_widget, category_var):
        """Handle category selection from dropdown - ignore headers"""
        selected = combo_widget.get()
        # Ignore header selections
        if selected.startswith("-- ") and selected.endswith(" --"):
            category_var.set("")
            return

    def _on_grouped_category_focus(self, combo_widget):
        """Reset category list when focused"""
        combo_widget['values'] = self._cached_categories_flat

    def load_from_transaction(self):
        """Load data from the original transaction with enhanced validation setup"""
        if self.transaction_data:
            # Set date and reference
            self.date_var.set(self.transaction_data.get('date', ''))
            self.ref_var.set(self.transaction_data.get('description', '')[:20])

            # Store original amount and type for balance validation
            self.original_amount = abs(float(self.transaction_data.get('amount', 0)))
            self.original_transaction_type = self.transaction_data.get('type', 'expense').lower()
            self.is_balanced = False  # Initialize balance state

            # Add original amount display to UI
            if hasattr(self, 'dialog'):
                self.add_original_amount_display()

    def add_initial_line(self):
        """Add the first line with the original transaction amount"""
        if self.transaction_data:
            amount = abs(float(self.transaction_data.get('amount', 0)))
            transaction_type = self.transaction_data.get('type', 'expense').lower()

            # Determine if it's income or expense
            income_amount = f"{amount:.2f}" if transaction_type == 'income' else ""
            expense_amount = f"{amount:.2f}" if transaction_type == 'expense' else ""

            # Add to tree with alternating row colors
            self._insert_tree_row((
                self.transaction_data.get('category_name', 'Uncategorized'),
                self.transaction_data.get('description', ''),
                income_amount,
                expense_amount
            ))

            self.update_totals()

    def load_existing_split(self):
        """Load data from an existing split transaction"""
        try:
            split_data = self.split_transaction_model.get_split_transaction(self.split_transaction_id)
            if not split_data:
                messagebox.showerror("Error", "Split transaction not found")
                return

            # Set date and reference
            self.date_var.set(split_data.get('date', ''))
            self.ref_var.set(split_data.get('description', ''))

            # Load split lines
            lines = split_data.get('lines', [])
            for line in lines:
                amount = float(line.get('amount', 0))
                line_type = line.get('type', 'expense')

                # Determine income/expense columns
                income_amount = f"{amount:.2f}" if line_type == 'income' else ""
                expense_amount = f"{amount:.2f}" if line_type == 'expense' else ""

                # Add to tree with alternating row colors
                self._insert_tree_row((
                    line.get('category_name', 'Uncategorized'),
                    line.get('description', ''),
                    income_amount,
                    expense_amount
                ))

            self.update_totals()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load split transaction: {str(e)}")

    def add_split_line(self):
        """Add a new split line with enhanced user-friendly interface"""
        # Create clean dialog with professional styling
        line_dialog = tk.Toplevel(self.dialog)
        line_dialog.title("Add Split Line")
        line_dialog.transient(self.dialog)
        line_dialog.grab_set()
        line_dialog.resizable(False, False)

        # Professional styling
        line_dialog.configure(bg='#ffffff')

        # Center the dialog with increased size for better visibility
        line_dialog.update_idletasks()
        width = 600
        height = 500
        x = (line_dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (line_dialog.winfo_screenheight() // 2) - (height // 2)
        line_dialog.geometry(f"{width}x{height}+{x}+{y}")

        # Variables
        category_var = tk.StringVar()
        notes_var = tk.StringVar()
        amount_var = tk.StringVar()
        type_var = tk.StringVar(value="expense")

        # Main container with clean styling
        main_container = ttk.Frame(line_dialog, padding=20)
        main_container.pack(fill="both", expand=True)

        # Header section
        header_frame = ttk.Frame(main_container)
        header_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(header_frame, text="Add New Split Line",
                  font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        ttk.Label(header_frame, text="Enter the details for this split transaction line",
                  font=("TkDefaultFont", 9), foreground="gray").pack(anchor="w", pady=(3, 0))

        # Form container with clean spacing
        form_frame = ttk.Labelframe(main_container, text="Transaction Details", padding=15)
        form_frame.pack(fill="both", expand=True, pady=(0, 10))

        # Configure form grid
        form_frame.columnconfigure(1, weight=1)

        # Row 0: Transaction Type
        type_label = ttk.Label(form_frame, text="Type:", font=("TkDefaultFont", 10, "bold"))
        type_label.grid(row=0, column=0, sticky="w", pady=(0, 10), padx=(0, 10))

        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=0, column=1, sticky="ew", pady=(0, 10))

        # Clean radio buttons with command to auto-filter categories
        income_radio = ttk.Radiobutton(type_frame, text="Income", variable=type_var,
                                       value="income", command=lambda: self._update_category_filter_on_type_change(category_combo, type_var))
        income_radio.pack(side="left", padx=(0, 15))

        expense_radio = ttk.Radiobutton(type_frame, text="Expense", variable=type_var,
                                        value="expense", command=lambda: self._update_category_filter_on_type_change(category_combo, type_var))
        expense_radio.pack(side="left")

        # Row 1: Amount
        amount_label = ttk.Label(form_frame, text="Amount:", font=("TkDefaultFont", 10, "bold"))
        amount_label.grid(row=1, column=0, sticky="w", pady=(0, 10), padx=(0, 10))

        amount_frame = ttk.Frame(form_frame)
        amount_frame.grid(row=1, column=1, sticky="ew", pady=(0, 10))

        amount_entry = ttk.Entry(amount_frame, textvariable=amount_var, font=("TkDefaultFont", 10),
                                 width=20, justify="right")
        amount_entry.pack(side="left")

        # Amount validation hint
        ttk.Label(amount_frame, text="(e.g., 123.45)", font=("TkDefaultFont", 8),
                  foreground="gray").pack(side="left", padx=(10, 0))

        # Row 2: Category selection with grouped categories
        category_label = ttk.Label(form_frame, text="Category:", font=("TkDefaultFont", 10, "bold"))
        category_label.grid(row=2, column=0, sticky="w", pady=(0, 10), padx=(0, 10))

        category_frame = ttk.Frame(form_frame)
        category_frame.grid(row=2, column=1, sticky="ew", pady=(0, 10))
        category_frame.columnconfigure(0, weight=1)

        # Category combobox with grouped categories (Income, Expense, Balance Sheet)
        category_combo = ttk.Combobox(category_frame, textvariable=category_var,
                                      values=self._cached_categories_flat, font=("TkDefaultFont", 10),
                                      width=30, state="normal")
        category_combo.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        # Bind events for fuzzy search and header ignoring
        category_combo.bind('<KeyRelease>', lambda e: self._on_grouped_category_keypress(e, category_combo))
        category_combo.bind('<FocusIn>', lambda e: self._on_grouped_category_focus(category_combo))
        category_combo.bind(
            '<<ComboboxSelected>>',
            lambda e: self._on_grouped_category_selected(
                e,
                category_combo,
                category_var))

        # Category hint
        cat_hint = ttk.Label(category_frame, text="Type to search (grouped by type)",
                             font=("TkDefaultFont", 8), foreground="#999999")
        cat_hint.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Add new category button
        add_cat_btn = ttk.Button(category_frame, text="+ New", width=8,
                                 command=lambda: self.add_new_category(category_var),
                                 bootstyle="outline")
        add_cat_btn.grid(row=0, column=1)

        # Row 3: Notes/Description
        notes_label = ttk.Label(form_frame, text="Notes:", font=("TkDefaultFont", 10, "bold"))
        notes_label.grid(row=3, column=0, sticky="w", pady=(0, 10), padx=(0, 10))

        notes_frame = ttk.Frame(form_frame)
        notes_frame.grid(row=3, column=1, sticky="ew", pady=(0, 10))

        notes_entry = ttk.Entry(notes_frame, textvariable=notes_var, font=("TkDefaultFont", 10),
                                width=30)
        notes_entry.pack(fill="x", expand=True)

        # Notes hint
        ttk.Label(notes_frame, text="Optional description",
                  font=("TkDefaultFont", 8), foreground="gray").pack(anchor="w", pady=(2, 0))

        # Action buttons
        button_frame = ttk.Frame(main_container)
        button_frame.pack(fill="x", pady=(15, 0))

        # Button container for right alignment
        btn_container = ttk.Frame(button_frame)
        btn_container.pack(side="right")

        def add_line():
            """Add split line with enhanced validation and user feedback"""
            # Get and clean input data
            category = category_var.get().strip()
            notes = notes_var.get().strip()
            amount = amount_var.get().strip()
            transaction_type = type_var.get()

            # Enhanced validation
            errors = self.validate_split_line_data(category, notes, amount, transaction_type)
            if errors:
                messagebox.showerror("Validation Error",
                                     "Please fix the following issues:\n\n• " + "\n• ".join(errors))
                return

            try:
                amount_float = float(amount)

                # Ensure positive amount
                if amount_float <= 0:
                    messagebox.showerror("Invalid Amount", "Amount must be greater than zero.")
                    return

                # Determine income/expense columns
                income_amount = f"{amount_float:.2f}" if transaction_type == "income" else ""
                expense_amount = f"{amount_float:.2f}" if transaction_type == "expense" else ""

                # Add to tree with proper formatting
                self._insert_tree_row((
                    category or "Uncategorized",
                    notes or f"{transaction_type.title()} transaction",
                    income_amount,
                    expense_amount
                ))

                # Update totals and close dialog
                self.update_totals()
                line_dialog.destroy()

                # Success feedback
                messagebox.showinfo("Success",
                                    f"Split line added successfully!\n\n"
                                    f"Amount: ${amount_float:.2f}\n"
                                    f"Type: {transaction_type.title()}\n"
                                    f"Category: {category or 'Uncategorized'}")

            except ValueError:
                messagebox.showerror("Invalid Amount",
                                     "Please enter a valid numeric amount (e.g., 123.45)")

        def cancel_dialog():
            """Cancel dialog with confirmation if data entered"""
            if any([category_var.get().strip(), notes_var.get().strip(), amount_var.get().strip()]):
                result = messagebox.askyesno("Confirm Cancel",
                                             "You have entered some data. Are you sure you want to cancel?")
                if not result:
                    return
            line_dialog.destroy()

        # Action buttons
        ttk.Button(btn_container, text="Add Split Line", command=add_line,
                   bootstyle="success", width=15).pack(side="right", padx=(10, 0))
        ttk.Button(btn_container, text="Cancel", command=cancel_dialog,
                   bootstyle="secondary", width=10).pack(side="right")

        # Keyboard shortcuts
        line_dialog.bind('<Return>', lambda e: add_line())
        line_dialog.bind('<Escape>', lambda e: cancel_dialog())

        # Focus on amount field for quick entry
        amount_entry.focus_set()
        amount_entry.select_range(0, tk.END)

        # Help text
        help_frame = ttk.Frame(main_container)
        help_frame.pack(fill="x", pady=(8, 0))

        ttk.Label(help_frame, text="Tip: Use Tab to navigate, Enter to add, Escape to cancel",
                  font=("TkDefaultFont", 8), foreground="gray").pack(anchor="w")

    def remove_split_line(self):
        """Remove selected split line"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to remove")
            return

        # Check if selected item is a totals row - prevent deletion
        selected_item = selection[0]
        values = self.tree.item(selected_item, "values")
        if len(values) > 0 and values[0] in ["TOTAL:", "═══════"]:
            messagebox.showwarning("Warning", "Cannot delete totals row. Please select a data row.")
            return

        self.tree.delete(selected_item)
        self.update_totals()

    def on_double_click_edit(self, event):
        """Handle double-click for inline editing"""
        self.edit_split_line()

    def edit_line(self, event):
        """Enhanced edit functionality for split lines"""
        self.edit_split_line()

    def edit_split_line(self):
        """Edit selected split line"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to edit")
            return

        item = selection[0]
        values = self.tree.item(item, "values")

        # Check if selected item is a totals row - prevent editing
        if len(values) > 0 and values[0] in ["TOTAL:", "═══════"]:
            messagebox.showwarning("Warning", "Cannot edit totals row. Please select a data row.")
            return

        # Create enhanced edit dialog - INCREASED HEIGHT for buttons
        line_dialog = tk.Toplevel(self.dialog)
        line_dialog.title("Edit Split Line")
        line_dialog.transient(self.dialog)
        line_dialog.grab_set()

        # Center the dialog with increased height
        line_dialog.update_idletasks()
        width = 520
        height = 480
        x = (line_dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (line_dialog.winfo_screenheight() // 2) - (height // 2)
        line_dialog.geometry(f"{width}x{height}+{x}+{y}")

        # Variables with current values
        category_var = tk.StringVar(value=values[0])
        notes_var = tk.StringVar(value=values[1])

        # Determine amount and type from income/expense columns with better logic
        income_val = values[2] if values[2] else ""
        expense_val = values[3] if values[3] else ""

        if income_val and float(income_val) > 0:
            amount_var = tk.StringVar(value=income_val)
            type_var = tk.StringVar(value="income")
        elif expense_val and float(expense_val) > 0:
            amount_var = tk.StringVar(value=expense_val)
            type_var = tk.StringVar(value="expense")
        else:
            amount_var = tk.StringVar(value="0.00")
            type_var = tk.StringVar(value="expense")

        # Form (same as add_split_line)
        form_frame = ttk.Frame(line_dialog, padding=20)
        form_frame.pack(fill="both", expand=True)

        # Category with grouped selection (Income, Expense, Balance Sheet)
        ttk.Label(form_frame, text="Category:", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)

        cat_frame = ttk.Frame(form_frame)
        cat_frame.grid(row=0, column=1, sticky="ew", pady=5, padx=(10, 0))
        cat_frame.columnconfigure(0, weight=1)

        category_combo = ttk.Combobox(cat_frame, textvariable=category_var,
                                      values=self._cached_categories_flat, width=30)
        category_combo.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        # Bind events for fuzzy search
        category_combo.bind('<KeyRelease>', lambda e: self._on_grouped_category_keypress(e, category_combo))
        category_combo.bind('<FocusIn>', lambda e: self._on_grouped_category_focus(category_combo))
        category_combo.bind(
            '<<ComboboxSelected>>',
            lambda e: self._on_grouped_category_selected(
                e,
                category_combo,
                category_var))

        # New category button
        ttk.Button(cat_frame, text="+ New", width=6,
                   command=lambda: self.add_new_category(category_var),
                   bootstyle="outline").grid(row=0, column=1)

        # Notes
        ttk.Label(form_frame, text="Notes:").grid(row=1, column=0, sticky="w", pady=5)
        notes_entry = ttk.Entry(form_frame, textvariable=notes_var)
        notes_entry.grid(row=1, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Amount
        ttk.Label(form_frame, text="Amount:").grid(row=2, column=0, sticky="w", pady=5)
        amount_entry = ttk.Entry(form_frame, textvariable=amount_var)
        amount_entry.grid(row=2, column=1, sticky="ew", pady=5, padx=(10, 0))

        # Type
        ttk.Label(form_frame, text="Type:").grid(row=3, column=0, sticky="w", pady=5)
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=3, column=1, sticky="ew", pady=5, padx=(10, 0))

        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")
        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(10, 0))

        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)

        def update_line():
            try:
                amount = float(amount_var.get())
                transaction_type = type_var.get()

                # Determine income/expense columns
                income_amount = f"{amount:.2f}" if transaction_type == "income" else ""
                expense_amount = f"{amount:.2f}" if transaction_type == "expense" else ""

                # Update tree item
                self.tree.item(item, values=(
                    category_var.get() or "Uncategorized",
                    notes_var.get(),
                    income_amount,
                    expense_amount
                ))

                self.update_totals()
                line_dialog.destroy()

            except ValueError:
                messagebox.showerror("Error", "Please enter a valid amount")

        ttk.Button(button_frame, text="Update", command=update_line, bootstyle=SUCCESS).pack(side="left", padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=line_dialog.destroy, bootstyle=SECONDARY).pack(side="left")

    def update_totals(self):
        """Update the totals display with enhanced formatting and balance validation"""
        total_income = 0.0
        total_expense = 0.0

        # Remove existing totals rows first
        self._remove_totals_rows()

        # Calculate totals from data rows only (not totals rows)
        for item in self.tree.get_children():
            values = self.tree.item(item, "values")

            # Skip if this is a totals row
            if len(values) > 0 and values[0] in ["TOTAL:", "═══════"]:
                continue

            # Income column
            if values[2]:  # Income column
                try:
                    total_income += float(values[2])
                except ValueError:
                    pass

            # Expense column
            if values[3]:  # Expense column
                try:
                    total_expense += float(values[3])
                except ValueError:
                    pass

        # Add totals rows directly in the tree (like traditional accounting)
        self._add_totals_rows(total_income, total_expense)

        # Update totals with currency formatting
        self.total_income_var.set(f"{self.currency_symbol}{total_income:,.2f}")
        self.total_expense_var.set(f"{self.currency_symbol}{total_expense:,.2f}")

        # Calculate NET amount (Income - Expense) - This is the key change!
        net_amount = total_income - total_expense

        # Enhanced balance validation with original transaction amount
        if hasattr(self, 'balance_var'):
            # Check if we have an original transaction amount to compare against
            if hasattr(self, 'original_amount') and self.original_amount > 0:
                original_amount = self.original_amount

                # Determine expected net based on original transaction type
                if hasattr(self, 'original_transaction_type'):
                    if self.original_transaction_type == 'income':
                        # For income transactions: net should be positive and equal to original
                        expected_net = original_amount
                        transaction_type_label = "Income"
                    else:
                        # For expense transactions: net should be negative and equal to -original
                        expected_net = -original_amount
                        transaction_type_label = "Expense"
                else:
                    # Fallback: assume based on net amount sign
                    if net_amount >= 0:
                        expected_net = original_amount
                        transaction_type_label = "Income"
                    else:
                        expected_net = -original_amount
                        transaction_type_label = "Expense"

                # Calculate difference
                difference = abs(net_amount - expected_net)

                # Build calculation display string
                calc_display = f"{self.currency_symbol}{total_income:,.2f} - {self.currency_symbol}{total_expense:,.2f} = {self.currency_symbol}{net_amount:,.2f}"

                if difference < 0.01:  # Essentially balanced (accounting for floating point precision)
                    self.balance_var.set(f"Perfectly Balanced | {calc_display}")
                    self.is_balanced = True
                else:
                    # Show unbalanced warning with calculation
                    if abs(net_amount) > original_amount:
                        self.balance_var.set(
                            f"Net exceeds original by {self.currency_symbol}{difference:,.2f} | {calc_display}")
                    else:
                        self.balance_var.set(f"Net is {self.currency_symbol}{difference:,.2f} short | {calc_display}")
                    self.is_balanced = False

                # Add visual feedback to the balance label
                if hasattr(self, 'balance_label'):
                    if self.is_balanced:
                        self.balance_label.configure(foreground="#27ae60")  # Green for balanced
                    else:
                        self.balance_label.configure(foreground="#e74c3c")  # Red for unbalanced
            else:
                # No original amount to compare against, just check income vs expense balance
                balance_diff = abs(total_income - total_expense)
                calc_display = f"{self.currency_symbol}{total_income:,.2f} - {self.currency_symbol}{total_expense:,.2f} = {self.currency_symbol}{net_amount:,.2f}"

                if balance_diff < 0.01:
                    self.balance_var.set(f"Income and Expense Balanced | {calc_display}")
                    self.is_balanced = True
                else:
                    if net_amount > 0:
                        self.balance_var.set(f"Income exceeds Expense | {calc_display}")
                    else:
                        self.balance_var.set(f"Expense exceeds Income | {calc_display}")
                    self.is_balanced = False

        # Store net amount for validation (changed from split_total)
        self.current_net_amount = net_amount

    def _remove_totals_rows(self):
        """Remove existing totals rows from the tree"""
        items_to_remove = []
        for item in self.tree.get_children():
            values = self.tree.item(item, "values")
            if len(values) > 0 and values[0] in ["TOTAL:", "═══════"]:
                items_to_remove.append(item)

        for item in items_to_remove:
            self.tree.delete(item)

    def _add_totals_rows(self, total_income, total_expense):
        """Add totals rows directly under the Income and Expense columns"""
        # Add separator line
        separator_item = self.tree.insert("", "end", values=(
            "═══════", "═══════", "═══════", "═══════"
        ))
        self.tree.set(separator_item, "category", "═══════")
        self.tree.set(separator_item, "notes", "═══════")
        self.tree.set(separator_item, "income", "═══════")
        self.tree.set(separator_item, "expense", "═══════")

        # Configure separator row style
        self.tree.tag_configure('separator', background='#e0e0e0', font=("TkDefaultFont", 9, "bold"))
        self.tree.item(separator_item, tags=('separator',))

        # Add totals row
        totals_item = self.tree.insert("", "end", values=(
            "TOTAL:", "",
            f"{total_income:,.2f}" if total_income > 0 else "",
            f"{total_expense:,.2f}" if total_expense > 0 else ""
        ))

        # Configure totals row style
        self.tree.tag_configure('totals', background='#f5f5f5', font=("TkDefaultFont", 10, "bold"))
        self.tree.item(totals_item, tags=('totals',))

    def _on_category_search(self, combo_widget, type_var):
        """Handle category search with case-insensitive matching and type filtering"""
        try:
            search_text = combo_widget.get().strip()
            transaction_type = type_var.get()

            # Get categories based on transaction type
            if transaction_type == "income":
                available_categories = self.income_categories
            elif transaction_type == "expense":
                available_categories = self.expense_categories
            else:
                available_categories = self.all_categories

            if not search_text:
                # Show all categories of the selected type if search is empty
                combo_widget['values'] = available_categories
            else:
                # Case-insensitive search
                search_lower = search_text.lower()
                filtered = []

                # First: Exact matches (case-insensitive)
                for cat in available_categories:
                    if cat.lower() == search_lower:
                        filtered.append(cat)

                # Second: Starts with matches (case-insensitive)
                for cat in available_categories:
                    if cat.lower().startswith(search_lower) and cat not in filtered:
                        filtered.append(cat)

                # Third: Contains matches (case-insensitive)
                for cat in available_categories:
                    if search_lower in cat.lower() and cat not in filtered:
                        filtered.append(cat)

                combo_widget['values'] = filtered

                # Auto-select if only one match
                if len(filtered) == 1:
                    combo_widget.set(filtered[0])
        except Exception as e:
            print(f"Error in category search: {e}")

    def _on_category_dropdown_click(self, combo_widget, type_var):
        """Handle category dropdown click to show filtered categories"""
        try:
            transaction_type = type_var.get()

            # Show categories based on transaction type
            if transaction_type == "income":
                combo_widget['values'] = self.income_categories
            elif transaction_type == "expense":
                combo_widget['values'] = self.expense_categories
            else:
                combo_widget['values'] = self.all_categories
        except Exception as e:
            print(f"Error in category dropdown click: {e}")

    def _update_category_filter_on_type_change(self, combo_widget, type_var):
        """Update category filter when transaction type is changed"""
        try:
            transaction_type = type_var.get()

            # Clear current selection
            combo_widget.set("")

            # Update available categories based on type
            if transaction_type == "income":
                combo_widget['values'] = self.income_categories
            elif transaction_type == "expense":
                combo_widget['values'] = self.expense_categories
            else:
                combo_widget['values'] = self.all_categories

            # Focus on category field for user convenience
            combo_widget.focus()
        except Exception as e:
            print(f"Error updating category filter: {e}")

    def add_new_category(self, category_var):
        """Add a new category on the fly with GST support and proper validation"""
        # Create a professional dialog for adding new category
        cat_dialog = tk.Toplevel(self.dialog)
        cat_dialog.title("Add New Category")
        cat_dialog.transient(self.dialog)
        cat_dialog.grab_set()
        cat_dialog.resizable(False, False)

        # Center the dialog with increased height for GST field
        cat_dialog.update_idletasks()
        width = 550
        height = 380
        x = (cat_dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (cat_dialog.winfo_screenheight() // 2) - (height // 2)
        cat_dialog.geometry(f"{width}x{height}+{x}+{y}")

        # Main frame with padding
        main_frame = ttk.Frame(cat_dialog, padding=30)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(main_frame, text="Create New Category",
                                 font=("TkDefaultFont", 14, "bold"), foreground="#2c3e50")
        header_label.pack(anchor="w", pady=(0, 20))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(main_frame, textvariable=error_var,
                                foreground="red", font=("TkDefaultFont", 10, "bold"))
        error_label.pack(anchor="w", pady=(0, 10))

        # Form frame
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill="x", pady=(0, 20))
        form_frame.columnconfigure(1, weight=1)

        # Category name
        ttk.Label(form_frame, text="Category Name:", font=("TkDefaultFont", 11, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12), padx=(0, 15))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=name_var, font=("TkDefaultFont", 11))
        name_entry.grid(row=0, column=1, sticky="ew", pady=(0, 12))
        name_entry.focus()

        # Category type with all options
        ttk.Label(form_frame, text="Category Type:", font=("TkDefaultFont", 11, "bold")).grid(
            row=1, column=0, sticky="w", pady=(0, 12), padx=(0, 15))
        type_var = tk.StringVar(value="Expense")

        category_types = [
            "Current Asset", "Non-Current Asset", "Current Liability",
            "Current/Non-Current Liability", "Equity", "Revenue", "Expense"
        ]
        type_combo = ttk.Combobox(form_frame, textvariable=type_var, values=category_types,
                                  state="readonly", font=("TkDefaultFont", 11))
        type_combo.grid(row=1, column=1, sticky="ew", pady=(0, 12))

        # GST Percentage
        ttk.Label(form_frame, text="GST %:", font=("TkDefaultFont", 11, "bold")).grid(
            row=2, column=0, sticky="w", pady=(0, 12), padx=(0, 15))
        gst_var = tk.StringVar(value="0")
        gst_entry = ttk.Entry(form_frame, textvariable=gst_var, font=("TkDefaultFont", 11))
        gst_entry.grid(row=2, column=1, sticky="ew", pady=(0, 12))

        # Help text for GST
        help_text = ttk.Label(form_frame, text="Enter GST percentage (0-100)",
                              font=("TkDefaultFont", 9), foreground="gray")
        help_text.grid(row=3, column=1, sticky="w", pady=(0, 10))

        # Buttons frame
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x", pady=(10, 0))

        def save_category():
            """Save the new category with GST validation"""
            error_var.set("")
            name = name_var.get().strip()
            category_type = type_var.get()
            gst_str = gst_var.get().strip()

            # Validation
            if not name:
                error_var.set("Category name is required")
                name_entry.focus()
                return

            if len(name) > 100:
                error_var.set("Category name must be less than 100 characters")
                return

            # Check for duplicates (case-insensitive)
            if any(cat.lower() == name.lower() for cat in self.categories.keys()):
                error_var.set(f"Category '{name}' already exists")
                name_entry.focus()
                return

            # Validate GST percentage
            try:
                gst_percentage = float(gst_str) if gst_str else 0.0
                if gst_percentage < 0 or gst_percentage > 100:
                    error_var.set("GST percentage must be between 0 and 100")
                    gst_entry.focus()
                    return
            except ValueError:
                error_var.set("GST percentage must be a valid number")
                gst_entry.focus()
                return

            try:
                # Create the category using the Category model with GST
                cat_id = self.category_model.create_category(name, category_type, gst_percentage)

                # Update local data structures
                self.categories[name] = cat_id

                # Add to appropriate category list based on type
                if category_type == "Revenue":
                    self.income_categories.append(name)
                    self.income_categories.sort()
                elif category_type == "Expense":
                    self.expense_categories.append(name)
                    self.expense_categories.sort()
                else:
                    # Asset, Liability, Equity go to expense list by default
                    self.expense_categories.append(name)
                    self.expense_categories.sort()

                # Update all categories list
                self.all_categories = sorted(self.categories.keys())

                # Rebuild grouped category cache
                self._build_grouped_category_cache()

                # Set the new category as selected
                category_var.set(name)

                # Close dialog
                cat_dialog.destroy()

                # Show success message
                messagebox.showinfo("Success",
                                    f"Category '{name}' created successfully!\nType: {category_type}\nGST: {gst_percentage}%")

            except Exception as e:
                error_var.set(f"Error creating category: {str(e)}")
                print(f"Category creation error: {e}")

        def cancel_dialog():
            """Cancel without saving"""
            cat_dialog.destroy()

        # Professional buttons
        save_btn = ttk.Button(btn_frame, text="Save", command=save_category,
                              bootstyle="success", width=15)
        save_btn.pack(side="right", padx=(8, 0))

        # Cancel button
        cancel_btn = ttk.Button(btn_frame, text="Cancel", command=cancel_dialog,
                                bootstyle="secondary", width=15)
        cancel_btn.pack(side="right")

        # Keyboard shortcuts
        cat_dialog.bind('<Return>', lambda e: save_category())
        cat_dialog.bind('<Escape>', lambda e: cancel_dialog())

    def validate_split_line_data(self, category, notes, amount, line_type):
        """Validate split line data with enhanced checks"""
        errors = []

        # Category validation
        if not category or category.strip() == "":
            errors.append("Category is required")

        # Amount validation
        try:
            amount_float = float(amount)
            if amount_float <= 0:
                errors.append("Amount must be greater than zero")
        except ValueError:
            errors.append("Amount must be a valid number")

        # Type validation
        if line_type not in ["income", "expense"]:
            errors.append("Transaction type must be either income or expense")

        return errors

    def duplicate_split_line(self):
        """Duplicate selected split line for quick entry"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to duplicate")
            return

        item = selection[0]
        values = self.tree.item(item, "values")

        # Check if selected item is a totals row - prevent duplication
        if len(values) > 0 and values[0] in ["TOTAL:", "═══════"]:
            messagebox.showwarning("Warning", "Cannot duplicate totals row. Please select a data row.")
            return

        # Create new line with same values but zero amount
        self._insert_tree_row((
            values[0],  # category
            f"{values[1]} (Copy)",  # notes with copy indicator
            "",  # income (empty)
            "0.00"  # expense with zero amount for user to edit
        ))

        self.update_totals()
        messagebox.showinfo("Success", "Line duplicated! Please edit the amount.")

    def _determine_transaction_type(self, split_lines, original_type):
        """Intelligently determine transaction type based on split lines - FIXED: Use split_lines data"""
        total_income = 0.0
        total_expense = 0.0

        # FIXED: Use split_lines parameter instead of tree data
        for line in split_lines:
            line_type = line.get('type', 'expense').lower()
            amount = float(line.get('amount', 0))

            if line_type == 'income':
                total_income += amount
            else:  # expense
                total_expense += amount

        # Calculate net amount to determine overall transaction type
        net_amount = total_income - total_expense

        # Determine type based on net amount
        if net_amount > 0:
            return "income"  # Net positive = income transaction
        elif net_amount < 0:
            return "expense"  # Net negative = expense transaction
        else:
            # If net is zero, use original type
            return original_type

    def _validate_data_consistency(self, split_lines):
        """Validate data consistency before saving"""
        errors = []

        # Check for duplicate categories (warning, not error)
        categories = [line.get('category_id') for line in split_lines]
        if len(categories) != len(set(categories)):
            errors.append("Warning: Duplicate categories detected. This may be intentional.")

        # Check for zero amounts
        zero_amounts = [i for i, line in enumerate(split_lines) if line.get('amount', 0) == 0]
        if zero_amounts:
            errors.append(f"Error: Lines {', '.join(str(i+1) for i in zero_amounts)} have zero amounts")

        # Check for missing descriptions on large amounts (warning)
        large_amounts = [i for i, line in enumerate(split_lines)
                         if line.get('amount', 0) > 1000 and not line.get('description', '').strip()]
        if large_amounts:
            errors.append(
                f"Warning: Large amounts on lines {', '.join(str(i+1) for i in large_amounts)} have no description")

        return errors

    def _setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts for better user experience"""
        # Bind keyboard shortcuts to the dialog with event propagation control
        # IMPORTANT: Return "break" to prevent event from propagating to parent (company_frame)

        def handle_save(e):
            self.save_split_transaction()
            return "break"  # Stop propagation

        def handle_add_line(e):
            self.add_split_line()
            return "break"  # Stop propagation - prevents opening "Add New Transaction" dialog

        def handle_delete(e):
            self.remove_split_line()
            return "break"  # Stop propagation

        def handle_edit(e):
            self.edit_split_line()
            return "break"  # Stop propagation

        def handle_duplicate(e):
            self.duplicate_split_line()
            return "break"  # Stop propagation

        def handle_close(e):
            self.close_dialog()
            return "break"  # Stop propagation

        def handle_help(e):
            self.show_help()
            return "break"  # Stop propagation

        # Bind with event handlers that stop propagation
        self.dialog.bind('<Control-s>', handle_save)
        self.dialog.bind('<Control-n>', handle_add_line)
        self.dialog.bind('<Delete>', handle_delete)
        self.dialog.bind('<F2>', handle_edit)
        self.dialog.bind('<Control-d>', handle_duplicate)
        self.dialog.bind('<Escape>', handle_close)
        self.dialog.bind('<F1>', handle_help)

        # Focus management
        self.dialog.focus_set()

    def _setup_tooltips(self):
        """Setup tooltips for better user guidance"""
        try:
            # Create tooltip helper function
            def create_tooltip(widget, text):
                def on_enter(event):
                    tooltip = tk.Toplevel()
                    tooltip.wm_overrideredirect(True)
                    tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
                    label = ttk.Label(tooltip, text=text, background="#ffffe0",
                                      relief="solid", borderwidth=1, font=("TkDefaultFont", 9))
                    label.pack()
                    widget.tooltip = tooltip

                def on_leave(event):
                    if hasattr(widget, 'tooltip'):
                        widget.tooltip.destroy()
                        del widget.tooltip

                widget.bind("<Enter>", on_enter)
                widget.bind("<Leave>", on_leave)

            # Add tooltips to key elements
            # Find and add tooltips to buttons and important elements
            for widget in self.dialog.winfo_children():
                self._add_tooltips_recursive(widget, create_tooltip)

        except Exception as e:
            print(f"Error setting up tooltips: {e}")

    def _add_tooltips_recursive(self, widget, create_tooltip):
        """Recursively add tooltips to widgets"""
        try:
            widget_text = ""
            if hasattr(widget, 'cget'):
                try:
                    widget_text = widget.cget('text')
                except Exception:
                    pass

            # Add tooltips based on widget text
            if "Add Line" in widget_text:
                create_tooltip(widget, "Add a new split line (Ctrl+N)")
            elif "Remove Line" in widget_text:
                create_tooltip(widget, "Remove selected split line (Delete)")
            elif "Edit Line" in widget_text:
                create_tooltip(widget, "Edit selected split line (F2)")
            elif "Duplicate" in widget_text:
                create_tooltip(widget, "Duplicate selected split line (Ctrl+D)")
            elif "Save Split" in widget_text:
                create_tooltip(widget, "Save split transaction (Ctrl+S)")
            elif "Help" in widget_text:
                create_tooltip(widget, "Show help information (F1)")
            elif "Close" in widget_text or "Cancel" in widget_text:
                create_tooltip(widget, "Close dialog (Escape)")

            # Recursively process children
            for child in widget.winfo_children():
                self._add_tooltips_recursive(child, create_tooltip)

        except Exception as e:
            pass  # Ignore errors in tooltip setup

    def show_help(self):
        """Show help dialog with user guidance"""
        help_dialog = tk.Toplevel(self.dialog)
        help_dialog.title("Split Transaction Help")
        help_dialog.geometry("600x500")
        help_dialog.transient(self.dialog)
        help_dialog.grab_set()

        # Center the dialog
        help_dialog.update_idletasks()
        x = (help_dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (help_dialog.winfo_screenheight() // 2) - (500 // 2)
        help_dialog.geometry(f"600x500+{x}+{y}")

        # Create scrollable text widget
        main_frame = ttk.Frame(help_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Split Transaction Help",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 20))

        # Create text widget with scrollbar
        text_frame = ttk.Frame(main_frame)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", font=("TkDefaultFont", 10),
                              bg="#f8f9fa", relief="flat", padx=10, pady=10)
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        # Help content
        help_content = """
WHAT IS A SPLIT TRANSACTION?
A split transaction allows you to divide a single transaction across multiple categories. For example, a $100 grocery bill might be split into $70 for Food and $30 for Household Supplies.

HOW TO USE:
1. Fill in the Date and Reference fields
2. Click "Add Line" to create split entries
3. For each line:
   - Select a category from the dropdown
   - Add descriptive notes
   - Enter the amount
   - Choose Income or Expense type
4. Ensure the total matches your original transaction
5. Click "Save Split" when done

KEYBOARD SHORTCUTS:
- Ctrl+N: Add new split line
- F2: Edit selected line
- Delete: Remove selected line
- Ctrl+D: Duplicate selected line
- Ctrl+S: Save split transaction
- F1: Show this help
- Escape: Close dialog

TIPS:
- The balance indicator shows if your split totals match
- Green means balanced, Red means unbalanced
- Use the category filter buttons to find categories quickly
- Add new categories on-the-fly with the [+] button
- Double-click any line to edit it quickly
- Use descriptive notes to remember what each split is for

CATEGORY MANAGEMENT:
- Income categories: For money coming in
- Expense categories: For money going out
- Click "All" to see all categories
- Create new categories as needed

BALANCE VALIDATION:
- Your split lines should add up to the original transaction amount
- The system will warn you if totals don't match
- You can save unbalanced splits, but it's not recommended

NEED MORE HELP?
Contact your system administrator or refer to the user manual for additional assistance.
        """

        text_widget.insert("1.0", help_content.strip())
        text_widget.config(state="disabled")  # Make read-only

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Close button
        close_btn = ttk.Button(main_frame, text="Close",
                               command=help_dialog.destroy, bootstyle="success")
        close_btn.pack(pady=(20, 0))

    def _add_visual_feedback(self):
        """Add visual feedback for better user experience"""
        # Add status bar for user guidance
        status_frame = ttk.Frame(self.dialog)
        status_frame.pack(fill="x", side="bottom", padx=20, pady=(0, 10))

        self.status_var = tk.StringVar(value="Tip: Use Ctrl+N to add a new split line")
        status_label = ttk.Label(status_frame, textvariable=self.status_var,
                                 font=("TkDefaultFont", 9), foreground="#666666")
        status_label.pack(side="left")

        # Add progress indicator for balance
        self.progress_var = tk.StringVar(value="Ready")
        progress_label = ttk.Label(status_frame, textvariable=self.progress_var,
                                   font=("TkDefaultFont", 9, "bold"))
        progress_label.pack(side="right")

    def update_status_message(self, message):
        """Update status message for user guidance"""
        if hasattr(self, 'status_var'):
            self.status_var.set(message)

    def update_progress_indicator(self, status, color="#666666"):
        """Update progress indicator"""
        if hasattr(self, 'progress_var'):
            self.progress_var.set(status)

    def add_original_amount_display(self):
        """Add display of original transaction amount for reference"""
        if hasattr(self, 'original_amount') and self.original_amount > 0:
            # Find the totals frame and add original amount info
            for widget in self.dialog.winfo_children():
                if isinstance(widget, ttk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, ttk.Labelframe) and "Transaction Totals" in child.cget('text'):
                            # Add original amount display
                            orig_frame = ttk.Frame(child)
                            orig_frame.pack(fill="x", pady=(10, 0))

                            ttk.Label(orig_frame, text="Original Transaction Amount:",
                                      font=("TkDefaultFont", 10, "bold"), foreground="#3498db").pack(side="left")
                            ttk.Label(orig_frame, text=f"{self.currency_symbol}{self.original_amount:,.2f}",
                                      font=("TkDefaultFont", 12, "bold"), foreground="#3498db").pack(side="left", padx=(10, 0))
                            break

    def save_split_transaction(self):
        """Save the split transaction with enhanced validation"""
        try:
            # Validate we have lines
            if not self.tree.get_children():
                messagebox.showerror("Error", "Please add at least one split line")
                return

            # Enhanced balance validation before saving
            self.update_totals()  # Ensure totals are current

            if hasattr(self, 'original_amount') and self.original_amount > 0:
                if not self.is_balanced:
                    # Determine transaction type label for the warning message
                    if hasattr(self, 'original_transaction_type'):
                        type_label = "income" if self.original_transaction_type == 'income' else "expense"
                    else:
                        type_label = "amount"

                    # Get current net amount
                    current_net = getattr(self, 'current_net_amount', 0)

                    result = messagebox.askyesno(
                        "Balance Warning",
                        f"The system should check the net {type_label} is {self.currency_symbol}{self.original_amount:,.2f}\n\n"
                        f"Current net amount: {self.currency_symbol}{abs(current_net):,.2f}\n"
                        f"Expected: {self.currency_symbol}{self.original_amount:,.2f}\n\n"
                        "The split does not balance with the original transaction.\n"
                        "Do you want to save anyway?",
                        icon="warning"
                    )
                    if not result:
                        return

            # Get date and reference
            date_str = self.date_var.get()
            ref_str = self.ref_var.get()

            if not date_str:
                messagebox.showerror("Error", "Please enter a date")
                return

            # FIXED: Convert date to YYYY-MM-DD format for database validation
            try:
                from datetime import datetime
                # Try to parse common date formats and convert to YYYY-MM-DD
                for date_format in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y']:
                    try:
                        parsed_date = datetime.strptime(date_str, date_format)
                        date_str = parsed_date.strftime('%Y-%m-%d')  # Convert to YYYY-MM-DD
                        break
                    except ValueError:
                        continue
                else:
                    # If no format worked, show error
                    messagebox.showerror("Error", "Invalid date format. Please use DD/MM/YYYY or YYYY-MM-DD")
                    return
            except Exception as e:
                messagebox.showerror("Error", f"Date parsing error: {str(e)}")
                return

            # Collect split lines - FIXED: Skip totals rows and calculate net amount
            split_lines = []
            total_income = 0.0
            total_expense = 0.0

            for item in self.tree.get_children():
                values = self.tree.item(item, "values")
                category_name = values[0]
                notes = values[1]
                income_str = values[2]
                expense_str = values[3]

                # CRITICAL FIX: Skip totals rows to prevent float conversion error
                if category_name in ["TOTAL:", "═══════"]:
                    continue

                # Determine amount and type
                try:
                    if income_str and income_str.strip():
                        amount = float(income_str)
                        line_type = "income"
                        total_income += amount
                    elif expense_str and expense_str.strip():
                        amount = float(expense_str)
                        line_type = "expense"
                        total_expense += amount
                    else:
                        continue  # Skip empty lines
                except ValueError:
                    # Skip lines with invalid amounts (like separator lines)
                    continue

                # Get category ID
                category_id = self.categories.get(category_name, 1)  # Default to first category

                split_lines.append({
                    'category_id': category_id,
                    'amount': amount,
                    'description': notes,
                    'type': line_type
                })

            # FIXED: Calculate net amount (Income - Expense) for total_amount
            net_amount = total_income - total_expense
            total_amount = abs(net_amount)  # Use absolute value for the transaction amount

            # Save split transaction
            if self.split_transaction_id:
                # Update existing split transaction - FIXED: Don't add "Split:" prefix if already exists
                description = ref_str if ref_str.startswith("Split:") else f"Split: {ref_str}"
                success = self.split_transaction_model.update_split_transaction(
                    self.split_transaction_id,
                    date_str,
                    description,
                    total_amount,
                    split_lines,
                    f"Updated split transaction"
                )

                if success:
                    messagebox.showinfo("Success", "Split transaction updated successfully!")

                    # Call callback if provided
                    if self.callback:
                        self.callback()

                    self.close_dialog()
                else:
                    messagebox.showerror("Error", "Failed to update split transaction")
            else:
                # Create new split transaction with enhanced type handling
                if self.transaction_data:
                    parent_transaction_id = self.transaction_data.get('id')
                    account_id = self.transaction_data.get('account_id', 1)
                    # Determine transaction type from original transaction or split lines
                    original_type = self.transaction_data.get('type', 'expense')
                else:
                    parent_transaction_id = None
                    account_id = 1  # Default account
                    original_type = 'expense'  # Default

                # Intelligently determine transaction type based on split lines
                transaction_type = self._determine_transaction_type(split_lines, original_type)

                # FIXED: Don't add "Split:" prefix if already exists
                description = ref_str if ref_str.startswith("Split:") else f"Split: {ref_str}"

                split_id = self.split_transaction_model.create_split_transaction(
                    parent_transaction_id=parent_transaction_id,
                    date=date_str,
                    description=description,
                    total_amount=total_amount,
                    account_id=account_id,
                    transaction_type=transaction_type,
                    split_lines=split_lines,
                    created_by="current_user",
                    notes=f"Split from transaction {parent_transaction_id}" if parent_transaction_id else "New split transaction"
                )

                if split_id:
                    messagebox.showinfo("Success", "Split transaction saved successfully!")

                    # Call callback if provided
                    if self.callback:
                        self.callback()

                    self.close_dialog()
                else:
                    messagebox.showerror("Error", "Failed to save split transaction")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save split transaction: {str(e)}")

    def close_dialog(self):
        """Close the dialog"""
        self.dialog.destroy()
