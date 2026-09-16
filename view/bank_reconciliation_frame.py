"""
Enhanced Bank Reconciliation Frame with Professional UI/UX

Features:
- Modern card-based dashboard with live balance updates
- Step-by-step wizard workflow
- Color-coded transaction status (cleared/outstanding/matched)
- Search and filter functionality
- Quick adjustment entry panel
- Progress indicator showing reconciliation completion
- Outstanding items report
- Professional reconciliation statement generation
- Keyboard shortcuts for power users

Design Principles:
- Clean, uncluttered interface with clear visual hierarchy
- Consistent color coding: Green=matched, Yellow=pending, Red=exception
- Progressive disclosure - show details on demand
- Real-time feedback and validation
- Accessible design with proper contrast and focus states
"""
import os
import tkinter as tk
from datetime import datetime, date
from tkinter import filedialog, messagebox
import logging
logger = logging.getLogger(__name__)

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.bank_format_template import BankFormatTemplate
from model.bank_reconciliation import BankReconciliationSession
from utils.bank_reconciliation_manager import BankReconciliationManager


class BankReconciliationFrame(ttk.Frame):
    """
    Professional Bank Reconciliation interface with modern UX
    """

    # Color scheme for status indication
    COLORS = {
        'matched': '#28a745',      # Green
        'cleared': '#28a745',      # Green
        'pending': '#ffc107',      # Yellow/Amber
        'outstanding': '#fd7e14',  # Orange
        'exception': '#dc3545',    # Red
        'info': '#17a2b8',         # Cyan
        'muted': '#6c757d'         # Gray
    }

    def __init__(self, parent, company_name, db_path, close_callback=None,
                 user_role="admin"):
        super().__init__(parent)
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.user_role = user_role
        self.parent = parent

        from utils.currency_utils import get_currency_symbol
        self.currency_symbol = get_currency_symbol(db_path)

        # Initialize managers
        self.reconciliation_manager = BankReconciliationManager(db_path)
        self.reconciliation_session = BankReconciliationSession(db_path)
        self.account_manager = Account(db_path)
        self.template_manager = BankFormatTemplate(db_path)

        # Current session state
        self.current_session_id = None
        self.current_session_data = None
        self.current_account_id = None

        # UI state
        self.bank_transactions = []
        self.book_transactions = []
        self.selected_bank_items = set()
        self.selected_book_items = set()

        # Data storage
        self.accounts = {}
        self.templates = {}

        # Create UI
        self._create_widgets()
        self._load_accounts()
        self._load_templates()
        self._bind_shortcuts()

    def _create_widgets(self):
        """Create the main UI structure"""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header with title, company name, and close button
        self._create_header()

        # Main content area with notebook
        self._create_main_content()

        # Status bar
        self._create_status_bar()

    def _create_header(self):
        """Create header section"""
        header = ttk.Frame(self, padding=(15, 10))
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        # Title and company
        title_frame = ttk.Frame(header)
        title_frame.grid(row=0, column=0, sticky="w")

        ttk.Label(
            title_frame,
            text="Bank Reconciliation",
            font=("TkDefaultFont", 18, "bold")
        ).pack(side="left")

        if self.company_name:
            ttk.Label(
                title_frame,
                text=f" - {self.company_name}",
                font=("TkDefaultFont", 12),
                foreground=self.COLORS['muted']
            ).pack(side="left", padx=(10, 0))

        # Action buttons
        btn_frame = ttk.Frame(header)
        btn_frame.grid(row=0, column=2, sticky="e")

        ttk.Button(
            btn_frame,
            text="Help",
            command=self._show_help,
            bootstyle="info-outline",
            width=8
        ).pack(side="left", padx=5)

        if self.close_callback:
            ttk.Button(
                btn_frame,
                text="Close",
                command=self.close_callback,
                bootstyle=DANGER,
                width=8
            ).pack(side="left")

    def _create_main_content(self):
        """Create main content with tabbed interface"""
        main_frame = ttk.Frame(self, padding=10)
        main_frame.grid(row=1, column=0, sticky="nsew")
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(0, weight=1)

        # Notebook with styled tabs
        self.notebook = ttk.Notebook(main_frame, bootstyle="primary")
        self.notebook.grid(row=0, column=0, sticky="nsew")

        # Tab 1: Start New Reconciliation
        self.start_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.start_frame, text="  Start New  ")
        self._create_start_tab()

        # Tab 2: Active Reconciliation (Workspace)
        self.workspace_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.workspace_frame, text="  Workspace  ")
        self._create_workspace_tab()

        # Tab 3: Adjustments
        self.adjustments_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.adjustments_frame, text="  Adjustments  ")
        self._create_adjustments_tab()

        # Tab 4: Outstanding Items
        self.outstanding_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.outstanding_frame, text="  Outstanding Items  ")
        self._create_outstanding_tab()

        # Tab 5: History & Reports
        self.history_frame = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.history_frame, text="  History & Reports  ")
        self._create_history_tab()

        # Initially disable workspace tabs until session starts
        self.notebook.tab(1, text="  Workspace (start session first)  ", state="disabled")
        self.notebook.tab(2, text="  Adjustments (start session first)  ", state="disabled")

    def _create_start_tab(self):
        """Create the Start New Reconciliation tab"""
        self.start_frame.grid_columnconfigure(0, weight=1)

        # Instructions card
        intro_card = ttk.Labelframe(
            self.start_frame,
            text="Getting Started",
            padding=15,
            bootstyle="info"
        )
        intro_card.grid(row=0, column=0, sticky="ew", pady=(0, 15))

        intro_text = (
            "Bank reconciliation matches your book records against your bank statement "
            "to identify discrepancies. Follow these steps:\n\n"
            "1. Select the bank account to reconcile\n"
            "2. Enter the statement ending date and balance\n"
            "3. Upload your bank statement (CSV format)\n"
            "4. Match transactions and record any adjustments\n"
            "5. Complete the reconciliation when balanced"
        )
        ttk.Label(
            intro_card,
            text=intro_text,
            wraplength=700,
            justify="left"
        ).pack(anchor="w")

        # Previous reconciliation info (if any)
        self.prev_recon_frame = ttk.Labelframe(
            self.start_frame,
            text="Previous Reconciliation",
            padding=15
        )
        self.prev_recon_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))

        self.prev_recon_label = ttk.Label(
            self.prev_recon_frame,
            text="Select an account to see previous reconciliation details",
            foreground=self.COLORS['muted']
        )
        self.prev_recon_label.pack(anchor="w")

        # Account and statement details
        details_frame = ttk.Labelframe(
            self.start_frame,
            text="Reconciliation Details",
            padding=20
        )
        details_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        details_frame.grid_columnconfigure(1, weight=1)

        # Account selection
        ttk.Label(
            details_frame,
            text="Bank Account:",
            font=("TkDefaultFont", 10, "bold")
        ).grid(row=0, column=0, sticky="w", pady=5)

        self.account_var = tk.StringVar()
        self.account_combo = ttk.Combobox(
            details_frame,
            textvariable=self.account_var,
            state="readonly",
            width=40
        )
        self.account_combo.grid(row=0, column=1, sticky="w", pady=5, padx=(10, 0))
        self.account_combo.bind("<<ComboboxSelected>>", self._on_account_selected)

        # Statement date
        ttk.Label(
            details_frame,
            text="Statement Date:",
            font=("TkDefaultFont", 10, "bold")
        ).grid(row=1, column=0, sticky="w", pady=5)

        self.date_entry = ttk.DateEntry(
            details_frame,
            dateformat="%Y-%m-%d",
            width=15
        )
        self.date_entry.grid(row=1, column=1, sticky="w", pady=5, padx=(10, 0))

        # Statement ending balance
        ttk.Label(
            details_frame,
            text="Statement Ending Balance:",
            font=("TkDefaultFont", 10, "bold")
        ).grid(row=2, column=0, sticky="w", pady=5)

        balance_frame = ttk.Frame(details_frame)
        balance_frame.grid(row=2, column=1, sticky="w", pady=5, padx=(10, 0))

        ttk.Label(balance_frame, text=self.currency_symbol, font=("TkDefaultFont", 11)).pack(side="left")
        self.balance_var = tk.StringVar()
        self.balance_entry = ttk.Entry(
            balance_frame,
            textvariable=self.balance_var,
            width=15,
            font=("TkDefaultFont", 11)
        )
        self.balance_entry.pack(side="left", padx=(2, 0))

        # File upload section
        upload_frame = ttk.Labelframe(
            self.start_frame,
            text="Bank Statement File",
            padding=20
        )
        upload_frame.grid(row=3, column=0, sticky="ew", pady=(0, 15))
        upload_frame.grid_columnconfigure(1, weight=1)

        # Template selection
        ttk.Label(
            upload_frame,
            text="Bank Format:",
            font=("TkDefaultFont", 10)
        ).grid(row=0, column=0, sticky="w", pady=5)

        self.template_var = tk.StringVar(value="Auto-detect / Generic CSV")
        self.template_combo = ttk.Combobox(
            upload_frame,
            textvariable=self.template_var,
            state="readonly",
            width=35
        )
        self.template_combo.grid(row=0, column=1, sticky="w", pady=5, padx=(10, 0))

        # File path
        ttk.Label(
            upload_frame,
            text="Statement File:",
            font=("TkDefaultFont", 10)
        ).grid(row=1, column=0, sticky="w", pady=5)

        file_frame = ttk.Frame(upload_frame)
        file_frame.grid(row=1, column=1, sticky="ew", pady=5, padx=(10, 0))
        file_frame.grid_columnconfigure(0, weight=1)

        self.file_var = tk.StringVar()
        ttk.Entry(
            file_frame,
            textvariable=self.file_var,
            state="readonly"
        ).grid(row=0, column=0, sticky="ew")

        ttk.Button(
            file_frame,
            text="Browse...",
            command=self._browse_file,
            bootstyle="outline",
            width=10
        ).grid(row=0, column=1, padx=(5, 0))

        # Action buttons
        btn_frame = ttk.Frame(self.start_frame)
        btn_frame.grid(row=4, column=0, pady=20)

        self.start_btn = ttk.Button(
            btn_frame,
            text="Start Reconciliation",
            command=self._start_reconciliation,
            bootstyle=SUCCESS,
            width=20
        )
        self.start_btn.pack(side="left", padx=5)

        ttk.Button(
            btn_frame,
            text="Clear Form",
            command=self._clear_start_form,
            bootstyle="secondary-outline",
            width=12
        ).pack(side="left", padx=5)

    def _create_workspace_tab(self):
        """Create the main reconciliation workspace"""
        self.workspace_frame.grid_columnconfigure(0, weight=1)
        self.workspace_frame.grid_rowconfigure(2, weight=1)

        # Dashboard summary cards
        self._create_dashboard_cards()

        # Progress bar
        self._create_progress_bar()

        # Transaction matching area
        self._create_transaction_panels()

        # Action toolbar
        self._create_workspace_toolbar()

    def _create_dashboard_cards(self):
        """Create summary dashboard cards"""
        cards_frame = ttk.Frame(self.workspace_frame)
        cards_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # Card 1: Statement Balance
        card1 = ttk.Frame(cards_frame, padding=10)
        card1.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        card1.configure(style="Card.TFrame")

        ttk.Label(
            card1,
            text="Statement Balance",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        ).pack(anchor="w")
        self.stmt_balance_label = ttk.Label(
            card1,
            text=f"{self.currency_symbol}0.00",
            font=("TkDefaultFont", 16, "bold"),
            foreground=self.COLORS['info']
        )
        self.stmt_balance_label.pack(anchor="w")

        # Card 2: Book Balance
        card2 = ttk.Frame(cards_frame, padding=10)
        card2.grid(row=0, column=1, sticky="ew", padx=5)

        ttk.Label(
            card2,
            text="Book Balance",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        ).pack(anchor="w")
        self.book_balance_label = ttk.Label(
            card2,
            text=f"{self.currency_symbol}0.00",
            font=("TkDefaultFont", 16, "bold")
        )
        self.book_balance_label.pack(anchor="w")

        # Card 3: Adjusted Balance
        card3 = ttk.Frame(cards_frame, padding=10)
        card3.grid(row=0, column=2, sticky="ew", padx=5)

        ttk.Label(
            card3,
            text="Adjusted Balance",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        ).pack(anchor="w")
        self.adjusted_balance_label = ttk.Label(
            card3,
            text=f"{self.currency_symbol}0.00",
            font=("TkDefaultFont", 16, "bold")
        )
        self.adjusted_balance_label.pack(anchor="w")

        # Card 4: Difference
        card4 = ttk.Frame(cards_frame, padding=10)
        card4.grid(row=0, column=3, sticky="ew", padx=(5, 0))

        ttk.Label(
            card4,
            text="Difference",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        ).pack(anchor="w")
        self.difference_label = ttk.Label(
            card4,
            text=f"{self.currency_symbol}0.00",
            font=("TkDefaultFont", 16, "bold"),
            foreground=self.COLORS['exception']
        )
        self.difference_label.pack(anchor="w")

    def _create_progress_bar(self):
        """Create reconciliation progress indicator"""
        progress_frame = ttk.Frame(self.workspace_frame)
        progress_frame.grid(row=1, column=0, sticky="ew", pady=5)
        progress_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(
            progress_frame,
            text="Progress:",
            font=("TkDefaultFont", 9)
        ).grid(row=0, column=0, sticky="w")

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            bootstyle="success-striped",
            length=300
        )
        self.progress_bar.grid(row=0, column=1, sticky="ew", padx=10)

        self.progress_label = ttk.Label(
            progress_frame,
            text="0% complete",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        )
        self.progress_label.grid(row=0, column=2, sticky="e")

    def _create_transaction_panels(self):
        """Create the dual transaction panels"""
        panels_frame = ttk.Frame(self.workspace_frame)
        panels_frame.grid(row=2, column=0, sticky="nsew")
        panels_frame.grid_columnconfigure((0, 1), weight=1)
        panels_frame.grid_rowconfigure(0, weight=1)

        # Left panel: Bank Statement Transactions
        bank_panel = ttk.Labelframe(
            panels_frame,
            text="Bank Statement Transactions",
            padding=5
        )
        bank_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        bank_panel.grid_columnconfigure(0, weight=1)
        bank_panel.grid_rowconfigure(1, weight=1)

        # Bank search
        bank_search = ttk.Frame(bank_panel)
        bank_search.grid(row=0, column=0, sticky="ew", pady=(0, 5))

        self.bank_search_var = tk.StringVar()
        self.bank_search_var.trace_add("write", self._filter_bank_transactions)
        ttk.Entry(
            bank_search,
            textvariable=self.bank_search_var,
            width=30
        ).pack(side="left", fill="x", expand=True)
        ttk.Label(bank_search, text="Search").pack(side="right", padx=5)

        # Bank transactions treeview
        bank_tree_frame = ttk.Frame(bank_panel)
        bank_tree_frame.grid(row=1, column=0, sticky="nsew")
        bank_tree_frame.grid_columnconfigure(0, weight=1)
        bank_tree_frame.grid_rowconfigure(0, weight=1)

        self.bank_tree = ttk.Treeview(
            bank_tree_frame,
            columns=("status", "date", "description", "amount"),
            show="headings",
            selectmode="extended"
        )
        self.bank_tree.grid(row=0, column=0, sticky="nsew")

        # Configure columns
        self.bank_tree.heading("status", text="")
        self.bank_tree.heading("date", text="Date")
        self.bank_tree.heading("description", text="Description")
        self.bank_tree.heading("amount", text="Amount")

        self.bank_tree.column("status", width=30, minwidth=30, stretch=False)
        self.bank_tree.column("date", width=90, minwidth=50, stretch=False)
        self.bank_tree.column("description", width=200, minwidth=80, stretch=True)
        self.bank_tree.column("amount", width=100, minwidth=50, anchor="e", stretch=False)

        # Scrollbar
        bank_scroll = ttk.Scrollbar(
            bank_tree_frame,
            orient="vertical",
            command=self.bank_tree.yview
        )
        bank_scroll.grid(row=0, column=1, sticky="ns")
        self.bank_tree.configure(yscrollcommand=bank_scroll.set)

        # Bank summary
        self.bank_summary = ttk.Label(
            bank_panel,
            text="0 transactions | 0 matched | 0 unmatched",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        )
        self.bank_summary.grid(row=2, column=0, sticky="w", pady=(5, 0))

        # Right panel: Book Transactions
        book_panel = ttk.Labelframe(
            panels_frame,
            text="Book Transactions",
            padding=5
        )
        book_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        book_panel.grid_columnconfigure(0, weight=1)
        book_panel.grid_rowconfigure(1, weight=1)

        # Book search
        book_search = ttk.Frame(book_panel)
        book_search.grid(row=0, column=0, sticky="ew", pady=(0, 5))

        self.book_search_var = tk.StringVar()
        self.book_search_var.trace_add("write", self._filter_book_transactions)
        ttk.Entry(
            book_search,
            textvariable=self.book_search_var,
            width=30
        ).pack(side="left", fill="x", expand=True)
        ttk.Label(book_search, text="Search").pack(side="right", padx=5)

        # Book transactions treeview
        book_tree_frame = ttk.Frame(book_panel)
        book_tree_frame.grid(row=1, column=0, sticky="nsew")
        book_tree_frame.grid_columnconfigure(0, weight=1)
        book_tree_frame.grid_rowconfigure(0, weight=1)

        self.book_tree = ttk.Treeview(
            book_tree_frame,
            columns=("status", "date", "description", "amount", "type"),
            show="headings",
            selectmode="extended"
        )
        self.book_tree.grid(row=0, column=0, sticky="nsew")

        # Configure columns
        self.book_tree.heading("status", text="")
        self.book_tree.heading("date", text="Date")
        self.book_tree.heading("description", text="Description")
        self.book_tree.heading("amount", text="Amount")
        self.book_tree.heading("type", text="Type")

        self.book_tree.column("status", width=30, minwidth=30, stretch=False)
        self.book_tree.column("date", width=90, minwidth=50, stretch=False)
        self.book_tree.column("description", width=180, minwidth=80, stretch=True)
        self.book_tree.column("amount", width=100, minwidth=50, anchor="e", stretch=False)
        self.book_tree.column("type", width=70, minwidth=50, anchor="center", stretch=False)

        # Scrollbar
        book_scroll = ttk.Scrollbar(
            book_tree_frame,
            orient="vertical",
            command=self.book_tree.yview
        )
        book_scroll.grid(row=0, column=1, sticky="ns")
        self.book_tree.configure(yscrollcommand=book_scroll.set)

        # Book summary
        self.book_summary = ttk.Label(
            book_panel,
            text="0 transactions | 0 cleared | 0 outstanding",
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['muted']
        )
        self.book_summary.grid(row=2, column=0, sticky="w", pady=(5, 0))

        # Alternating row colors
        self.bank_tree.tag_configure("oddrow", background="#f9f9f9")
        self.bank_tree.tag_configure("evenrow", background="#ffffff")
        self.book_tree.tag_configure("oddrow", background="#f9f9f9")
        self.book_tree.tag_configure("evenrow", background="#ffffff")

        # Configure tag colors (after row colors so foreground overrides)
        self.bank_tree.tag_configure("matched", foreground=self.COLORS['matched'])
        self.bank_tree.tag_configure("unmatched", foreground=self.COLORS['exception'])
        self.bank_tree.tag_configure("pending", foreground=self.COLORS['pending'])

        self.book_tree.tag_configure("cleared", foreground=self.COLORS['cleared'])
        self.book_tree.tag_configure("outstanding", foreground=self.COLORS['outstanding'])
        self.book_tree.tag_configure("pending", foreground=self.COLORS['pending'])

        # Bind events
        self.bank_tree.bind("<Double-1>", self._on_bank_double_click)
        self.book_tree.bind("<Double-1>", self._on_book_double_click)

    def _create_workspace_toolbar(self):
        """Create workspace action toolbar"""
        toolbar = ttk.Frame(self.workspace_frame)
        toolbar.grid(row=3, column=0, sticky="ew", pady=(10, 0))

        # Left side actions
        left_btns = ttk.Frame(toolbar)
        left_btns.pack(side="left")

        ttk.Button(
            left_btns,
            text="Auto Match",
            command=self._auto_match,
            bootstyle=SUCCESS,
            width=12
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            left_btns,
            text="Match Selected",
            command=self._match_selected,
            bootstyle=PRIMARY,
            width=14
        ).pack(side="left", padx=5)

        ttk.Button(
            left_btns,
            text="Clear Selected",
            command=self._mark_cleared,
            bootstyle="info-outline",
            width=14
        ).pack(side="left", padx=5)

        ttk.Button(
            left_btns,
            text="Unmatch",
            command=self._unmatch_selected,
            bootstyle="warning-outline",
            width=10
        ).pack(side="left", padx=5)

        ttk.Button(
            left_btns,
            text="Refresh",
            command=self._refresh_workspace,
            bootstyle="secondary-outline",
            width=10
        ).pack(side="left", padx=5)

        # Right side actions
        right_btns = ttk.Frame(toolbar)
        right_btns.pack(side="right")

        ttk.Button(
            right_btns,
            text="Cancel",
            command=self._cancel_reconciliation,
            bootstyle=DANGER,
            width=10
        ).pack(side="right", padx=(5, 0))

        ttk.Button(
            right_btns,
            text="Complete",
            command=self._complete_reconciliation,
            bootstyle=SUCCESS,
            width=12
        ).pack(side="right", padx=5)

    def _create_adjustments_tab(self):
        """Create the adjustments tab"""
        self.adjustments_frame.grid_columnconfigure(0, weight=1)
        self.adjustments_frame.grid_rowconfigure(1, weight=1)

        # Quick add adjustment form
        add_frame = ttk.Labelframe(
            self.adjustments_frame,
            text="Add Adjustment",
            padding=15
        )
        add_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        add_frame.grid_columnconfigure(1, weight=1)

        # Adjustment type
        ttk.Label(add_frame, text="Type:").grid(
            row=0, column=0, sticky="w", pady=5
        )
        self.adj_type_var = tk.StringVar()
        adj_types = [
            ("Bank Service Fee", "bank_fee"),
            ("Interest Earned", "interest_earned"),
            ("Interest Paid", "interest_paid"),
            ("NSF Check", "nsf_check"),
            ("Deposit Error", "deposit_error"),
            ("Withdrawal Error", "withdrawal_error"),
            ("Other", "other")
        ]
        self.adj_type_combo = ttk.Combobox(
            add_frame,
            textvariable=self.adj_type_var,
            values=[t[0] for t in adj_types],
            state="readonly",
            width=25
        )
        self.adj_type_combo.grid(row=0, column=1, sticky="w", pady=5, padx=(10, 0))
        self.adj_type_map = {t[0]: t[1] for t in adj_types}

        # Description
        ttk.Label(add_frame, text="Description:").grid(
            row=1, column=0, sticky="w", pady=5
        )
        self.adj_desc_var = tk.StringVar()
        ttk.Entry(
            add_frame,
            textvariable=self.adj_desc_var,
            width=40
        ).grid(row=1, column=1, sticky="w", pady=5, padx=(10, 0))

        # Amount
        ttk.Label(add_frame, text="Amount:").grid(
            row=2, column=0, sticky="w", pady=5
        )
        amount_frame = ttk.Frame(add_frame)
        amount_frame.grid(row=2, column=1, sticky="w", pady=5, padx=(10, 0))

        ttk.Label(amount_frame, text=self.currency_symbol).pack(side="left")
        self.adj_amount_var = tk.StringVar()
        ttk.Entry(
            amount_frame,
            textvariable=self.adj_amount_var,
            width=12
        ).pack(side="left", padx=2)

        self.adj_positive_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            amount_frame,
            text="Increase balance",
            variable=self.adj_positive_var
        ).pack(side="left", padx=10)

        # Create journal entry option
        self.adj_journal_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            add_frame,
            text="Create journal entry for this adjustment",
            variable=self.adj_journal_var
        ).grid(row=3, column=1, sticky="w", pady=5, padx=(10, 0))

        # Add button
        ttk.Button(
            add_frame,
            text="Add Adjustment",
            command=self._add_adjustment,
            bootstyle=SUCCESS,
            width=15
        ).grid(row=4, column=1, sticky="w", pady=(10, 0), padx=(10, 0))

        # Adjustments list
        list_frame = ttk.Labelframe(
            self.adjustments_frame,
            text="Current Adjustments",
            padding=10
        )
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        self.adj_tree = ttk.Treeview(
            list_frame,
            columns=("type", "description", "amount", "date"),
            show="headings"
        )
        self.adj_tree.grid(row=0, column=0, sticky="nsew")

        self.adj_tree.heading("type", text="Type")
        self.adj_tree.heading("description", text="Description")
        self.adj_tree.heading("amount", text="Amount")
        self.adj_tree.heading("date", text="Date")

        self.adj_tree.column("type", width=150, minwidth=50, stretch=False)
        self.adj_tree.column("description", width=250, minwidth=80, stretch=True)
        self.adj_tree.column("amount", width=100, minwidth=50, anchor="e", stretch=False)
        self.adj_tree.column("date", width=100, minwidth=50, stretch=False)

        adj_scroll = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.adj_tree.yview
        )
        adj_scroll.grid(row=0, column=1, sticky="ns")
        self.adj_tree.configure(yscrollcommand=adj_scroll.set)

        # Alternating row colors
        self.adj_tree.tag_configure("oddrow", background="#f9f9f9")
        self.adj_tree.tag_configure("evenrow", background="#ffffff")

        # Total and delete button
        adj_footer = ttk.Frame(list_frame)
        adj_footer.grid(row=1, column=0, sticky="ew", pady=(10, 0))

        self.adj_total_label = ttk.Label(
            adj_footer,
            text=f"Total Adjustments: {self.currency_symbol}0.00",
            font=("TkDefaultFont", 10, "bold")
        )
        self.adj_total_label.pack(side="left")

        ttk.Button(
            adj_footer,
            text="Delete Selected",
            command=self._delete_adjustment,
            bootstyle="danger-outline",
            width=15
        ).pack(side="right")

    def _create_outstanding_tab(self):
        """Create the outstanding items tab"""
        self.outstanding_frame.grid_columnconfigure(0, weight=1)
        self.outstanding_frame.grid_rowconfigure(1, weight=1)

        # Filters
        filter_frame = ttk.Frame(self.outstanding_frame)
        filter_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(filter_frame, text="Show:").pack(side="left")

        self.outstanding_filter_var = tk.StringVar(value="all")
        ttk.Radiobutton(
            filter_frame,
            text="All",
            variable=self.outstanding_filter_var,
            value="all",
            command=self._load_outstanding_items
        ).pack(side="left", padx=10)

        ttk.Radiobutton(
            filter_frame,
            text="Outstanding Checks",
            variable=self.outstanding_filter_var,
            value="checks",
            command=self._load_outstanding_items
        ).pack(side="left", padx=10)

        ttk.Radiobutton(
            filter_frame,
            text="Deposits in Transit",
            variable=self.outstanding_filter_var,
            value="deposits",
            command=self._load_outstanding_items
        ).pack(side="left", padx=10)

        ttk.Button(
            filter_frame,
            text="Refresh",
            command=self._load_outstanding_items,
            bootstyle="secondary-outline",
            width=10
        ).pack(side="right")

        ttk.Button(
            filter_frame,
            text="Print Report",
            command=self._print_outstanding_report,
            bootstyle="info-outline",
            width=12
        ).pack(side="right", padx=10)

        # Outstanding items list
        list_frame = ttk.Labelframe(
            self.outstanding_frame,
            text="Outstanding Items",
            padding=10
        )
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        self.outstanding_tree = ttk.Treeview(
            list_frame,
            columns=("type", "date", "description", "amount", "days", "reference"),
            show="headings"
        )
        self.outstanding_tree.grid(row=0, column=0, sticky="nsew")

        self.outstanding_tree.heading("type", text="Type")
        self.outstanding_tree.heading("date", text="Date")
        self.outstanding_tree.heading("description", text="Description")
        self.outstanding_tree.heading("amount", text="Amount")
        self.outstanding_tree.heading("days", text="Days Out")
        self.outstanding_tree.heading("reference", text="Reference")

        self.outstanding_tree.column("type", width=130, minwidth=50, stretch=False)
        self.outstanding_tree.column("date", width=100, minwidth=50, stretch=False)
        self.outstanding_tree.column("description", width=250, minwidth=80, stretch=True)
        self.outstanding_tree.column("amount", width=100, minwidth=50, anchor="e", stretch=False)
        self.outstanding_tree.column("days", width=80, minwidth=50, anchor="center", stretch=False)
        self.outstanding_tree.column("reference", width=100, minwidth=50, stretch=False)

        out_scroll = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.outstanding_tree.yview
        )
        out_scroll.grid(row=0, column=1, sticky="ns")
        self.outstanding_tree.configure(yscrollcommand=out_scroll.set)

        # Age buckets summary
        summary_frame = ttk.Frame(list_frame)
        summary_frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))

        self.outstanding_summary = ttk.Label(
            summary_frame,
            text="",
            font=("TkDefaultFont", 9)
        )
        self.outstanding_summary.pack(side="left")

        # Alternating row colors
        self.outstanding_tree.tag_configure("oddrow", background="#f9f9f9")
        self.outstanding_tree.tag_configure("evenrow", background="#ffffff")

        # Color code by age
        self.outstanding_tree.tag_configure("current", foreground="black")
        self.outstanding_tree.tag_configure("aged30", foreground=self.COLORS['pending'])
        self.outstanding_tree.tag_configure("aged60", foreground=self.COLORS['outstanding'])
        self.outstanding_tree.tag_configure("aged90", foreground=self.COLORS['exception'])

    def _create_history_tab(self):
        """Create the history and reports tab"""
        self.history_frame.grid_columnconfigure(0, weight=1)
        self.history_frame.grid_rowconfigure(1, weight=1)

        # Controls
        controls = ttk.Frame(self.history_frame)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ttk.Button(
            controls,
            text="Refresh",
            command=self._load_history,
            bootstyle="secondary-outline",
            width=10
        ).pack(side="left")

        ttk.Button(
            controls,
            text="View Report",
            command=self._view_reconciliation_report,
            bootstyle="info-outline",
            width=12
        ).pack(side="left", padx=10)

        ttk.Button(
            controls,
            text="Print Statement",
            command=self._print_reconciliation_statement,
            bootstyle="primary-outline",
            width=14
        ).pack(side="left", padx=5)

        # History list
        list_frame = ttk.Labelframe(
            self.history_frame,
            text="Reconciliation History",
            padding=10
        )
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        self.history_tree = ttk.Treeview(
            list_frame,
            columns=("account", "date", "stmt_balance", "difference",
                     "status", "created", "completed"),
            show="headings"
        )
        self.history_tree.grid(row=0, column=0, sticky="nsew")

        self.history_tree.heading("account", text="Account")
        self.history_tree.heading("date", text="Statement Date")
        self.history_tree.heading("stmt_balance", text="Stmt Balance")
        self.history_tree.heading("difference", text="Difference")
        self.history_tree.heading("status", text="Status")
        self.history_tree.heading("created", text="Created")
        self.history_tree.heading("completed", text="Completed")

        self.history_tree.column("account", width=150, minwidth=50, stretch=True)
        self.history_tree.column("date", width=100, minwidth=50, stretch=False)
        self.history_tree.column("stmt_balance", width=100, minwidth=50, anchor="e", stretch=False)
        self.history_tree.column("difference", width=100, minwidth=50, anchor="e", stretch=False)
        self.history_tree.column("status", width=100, minwidth=50, anchor="center", stretch=False)
        self.history_tree.column("created", width=120, minwidth=50, stretch=False)
        self.history_tree.column("completed", width=120, minwidth=50, stretch=False)

        history_scroll = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.history_tree.yview
        )
        history_scroll.grid(row=0, column=1, sticky="ns")
        self.history_tree.configure(yscrollcommand=history_scroll.set)

        # Alternating row colors
        self.history_tree.tag_configure("oddrow", background="#f9f9f9")
        self.history_tree.tag_configure("evenrow", background="#ffffff")

        # Status colors
        self.history_tree.tag_configure(
            "completed",
            foreground=self.COLORS['matched']
        )
        self.history_tree.tag_configure(
            "locked",
            foreground=self.COLORS['info']
        )
        self.history_tree.tag_configure(
            "pending",
            foreground=self.COLORS['pending']
        )
        self.history_tree.tag_configure(
            "cancelled",
            foreground=self.COLORS['muted']
        )

        # Double-click to view details
        self.history_tree.bind("<Double-1>", self._on_history_double_click)

    def _create_status_bar(self):
        """Create status bar"""
        status_frame = ttk.Frame(self, padding=(15, 5))
        status_frame.grid(row=2, column=0, sticky="ew")

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("TkDefaultFont", 9)
        ).pack(side="left")

        # Session info
        self.session_info_var = tk.StringVar()
        ttk.Label(
            status_frame,
            textvariable=self.session_info_var,
            font=("TkDefaultFont", 9),
            foreground=self.COLORS['info']
        ).pack(side="right")

    def _bind_shortcuts(self):
        """Bind keyboard shortcuts"""
        self.bind_all("<Control-m>", lambda e: self._match_selected())
        self.bind_all("<Control-a>", lambda e: self._auto_match())
        self.bind_all("<F5>", lambda e: self._refresh_workspace())

    # ==================== DATA LOADING ====================

    def _load_accounts(self):
        """Load available bank accounts"""
        try:
            accounts = self.account_manager.get_all_accounts()
            # Filter to bank/cash accounts only
            bank_accounts = [
                a for a in accounts
                if a.get('type', '').lower() in ('bank', 'cash', 'checking', 'savings')
                or a.get('classification', '').lower() == 'asset'
            ]

            self.accounts = {
                f"{acc['name']} ({acc.get('type', 'Account')})": acc['id']
                for acc in bank_accounts
            }

            self.account_combo['values'] = list(self.accounts.keys())
            if self.accounts:
                self.account_combo.current(0)
                self._on_account_selected(None)

        except Exception as e:
            logger.exception("Failed to load accounts")

            messagebox.showerror("Error", "Could not load accounts. Please try again.")

    def _load_templates(self):
        """Load bank statement templates"""
        try:
            self.template_manager.initialize_default_templates()
            templates = self.template_manager.get_all_templates()

            self.templates = {
                f"{t['bank_name']} - {t['name']}": t['id']
                for t in templates
            }

            template_names = ["Auto-detect / Generic CSV"] + list(self.templates.keys())
            self.template_combo['values'] = template_names

        except Exception as e:
            logger.warning(f"Warning: Could not load templates: {e}")

    def _on_account_selected(self, event):
        """Handle account selection - show last reconciliation info"""
        account_name = self.account_var.get()
        if not account_name or account_name not in self.accounts:
            return

        account_id = self.accounts[account_name]
        self.current_account_id = account_id

        try:
            last_recon = self.reconciliation_session.get_last_reconciled_balance(
                account_id
            )

            if last_recon:
                self.prev_recon_label.configure(
                    text=f"Last reconciled: {last_recon['date']} | "
                         f"Balance: {self.currency_symbol}{last_recon['balance']:,.2f}",
                    foreground=self.COLORS['matched']
                )
            else:
                self.prev_recon_label.configure(
                    text="No previous reconciliation found for this account",
                    foreground=self.COLORS['muted']
                )

        except Exception as e:
            self.prev_recon_label.configure(
                text="Could not load previous reconciliation info",
                foreground=self.COLORS['exception']
            )

    def _browse_file(self):
        """Browse for bank statement file"""
        file_path = filedialog.askopenfilename(
            title="Select Bank Statement",
            filetypes=[
                ("CSV Files", "*.csv"),
                ("QIF Files", "*.qif"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            self.file_var.set(file_path)

    def _clear_start_form(self):
        """Clear the start form"""
        self.balance_var.set("")
        self.file_var.set("")
        self.template_var.set("Auto-detect / Generic CSV")

    # ==================== RECONCILIATION WORKFLOW ====================

    def _start_reconciliation(self):
        """Start a new reconciliation session"""
        # Validate inputs
        account_name = self.account_var.get()
        if not account_name:
            messagebox.showerror("Error", "Please select a bank account")
            return

        account_id = self.accounts.get(account_name)
        if not account_id:
            messagebox.showerror("Error", "Invalid account selected")
            return

        statement_date = self.date_entry.entry.get()
        if not statement_date:
            messagebox.showerror("Error", "Please select a statement date")
            return

        try:
            statement_balance = float(self.balance_var.get() or "0")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid balance amount")
            return

        try:
            # Create reconciliation session
            session_id = self.reconciliation_manager.start_reconciliation(
                account_id,
                statement_date,
                statement_balance,
                "current_user"
            )

            self.current_session_id = session_id
            self.current_account_id = account_id

            # Upload statement if file provided
            file_path = self.file_var.get()
            if file_path and os.path.exists(file_path):
                template_name = self.template_var.get()
                template_id = None
                if template_name != "Auto-detect / Generic CSV":
                    template_id = self.templates.get(template_name)

                result = self.reconciliation_manager.upload_bank_statement(
                    session_id, file_path, template_id
                )

                self.status_var.set(
                    f"Session started. Imported {result['transactions_added']} "
                    "bank transactions."
                )
            else:
                self.status_var.set(
                    "Session started. Upload a bank statement to continue."
                )

            # Enable workspace tabs and restore original names
            self.notebook.tab(1, text="  Workspace  ", state="normal")
            self.notebook.tab(2, text="  Adjustments  ", state="normal")

            # Switch to workspace
            self.notebook.select(1)

            # Load workspace data
            self._refresh_workspace()

            # Update session info
            self.session_info_var.set(
                f"Session #{session_id} | {account_name} | {statement_date}"
            )

        except Exception as e:
            logger.exception("Failed to start reconciliatio")

            messagebox.showerror("Error", "Could not start reconciliation. Please try again.")

    def _refresh_workspace(self):
        """Refresh workspace data"""
        if not self.current_session_id:
            return

        try:
            dashboard = self.reconciliation_manager.get_reconciliation_dashboard(
                self.current_session_id
            )
            self.current_session_data = dashboard

            # Update summary cards
            session = dashboard['session']
            self.stmt_balance_label.configure(
                text=f"{self.currency_symbol}{session['statement_balance']:,.2f}"
            )
            self.book_balance_label.configure(
                text=f"{self.currency_symbol}{session['book_balance']:,.2f}"
            )

            # Get adjusted balance from adjustments
            adjustments = self.reconciliation_session.get_adjustments(
                self.current_session_id
            )
            adj_total = sum(a['amount'] for a in adjustments)
            adjusted = session['book_balance'] + adj_total
            self.adjusted_balance_label.configure(
                text=f"{self.currency_symbol}{adjusted:,.2f}"
            )

            difference = session['statement_balance'] - adjusted
            diff_color = (
                self.COLORS['matched']
                if abs(difference) < 0.01
                else self.COLORS['exception']
            )
            self.difference_label.configure(
                text=f"{self.currency_symbol}{difference:,.2f}",
                foreground=diff_color
            )

            # Update progress
            summary = dashboard['summary']
            total = summary['bank_transactions']['total']
            matched = summary['bank_transactions']['matched']
            if total > 0:
                progress = (matched / total) * 100
                self.progress_var.set(progress)
                self.progress_label.configure(text=f"{progress:.0f}% matched")
            else:
                self.progress_var.set(0)
                self.progress_label.configure(text="No transactions")

            # Update transaction lists
            self._update_bank_transactions(dashboard['unmatched_bank_transactions'])
            self._update_book_transactions(dashboard['unreconciled_book_transactions'])

            # Update summaries
            self.bank_summary.configure(
                text=f"{total} transactions | {matched} matched | "
                     f"{summary['bank_transactions']['unmatched']} unmatched"
            )

            book_total = summary['book_transactions']['total']
            self.book_summary.configure(
                text=f"{book_total} unreconciled transactions"
            )

            # Load adjustments
            self._load_adjustments()

        except Exception as e:
            logger.exception("Failed to refresh")

            messagebox.showerror("Error", "Could not refresh data. Please try again.")

    def _update_bank_transactions(self, transactions):
        """Update bank transactions treeview"""
        for item in self.bank_tree.get_children():
            self.bank_tree.delete(item)

        self.bank_transactions = transactions

        for i, trans in enumerate(transactions):
            status = "Yes" if trans.get('match_status') == 'matched' else "No"
            tag = "matched" if trans.get('match_status') == 'matched' else "unmatched"
            row_tag = "evenrow" if i % 2 == 0 else "oddrow"

            self.bank_tree.insert(
                "", "end",
                iid=str(trans['id']),
                values=(
                    status,
                    trans['date'],
                    trans['description'][:40],
                    f"{self.currency_symbol}{trans['amount']:,.2f}"
                ),
                tags=(row_tag, tag)
            )

        # Show/hide empty state
        if not self.bank_tree.get_children():
            if not hasattr(self, '_empty_label_bank') or not self._empty_label_bank:
                self._empty_label_bank = ttk.Label(
                    self.bank_tree.master,
                    text="No transactions to reconcile",
                    font=("", 11),
                    foreground="gray"
                )
            self._empty_label_bank.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if hasattr(self, '_empty_label_bank') and self._empty_label_bank:
                self._empty_label_bank.place_forget()

    def _update_book_transactions(self, transactions):
        """Update book transactions treeview"""
        for item in self.book_tree.get_children():
            self.book_tree.delete(item)

        self.book_transactions = transactions

        for i, trans in enumerate(transactions):
            status_code = trans.get('clearance_status', 'outstanding')
            status = "Yes" if status_code == 'cleared' else "No"
            tag = "cleared" if status_code == 'cleared' else "outstanding"
            row_tag = "evenrow" if i % 2 == 0 else "oddrow"

            trans_type = "Income" if trans['type'] == 'income' else "Expense"

            self.book_tree.insert(
                "", "end",
                iid=str(trans['id']),
                values=(
                    status,
                    trans['date'],
                    trans['description'][:35],
                    f"{self.currency_symbol}{trans['amount']:,.2f}",
                    trans_type
                ),
                tags=(row_tag, tag)
            )

        # Show/hide empty state
        if not self.book_tree.get_children():
            if not hasattr(self, '_empty_label_book') or not self._empty_label_book:
                self._empty_label_book = ttk.Label(
                    self.book_tree.master,
                    text="No transactions to reconcile",
                    font=("", 11),
                    foreground="gray"
                )
            self._empty_label_book.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if hasattr(self, '_empty_label_book') and self._empty_label_book:
                self._empty_label_book.place_forget()

    def _filter_bank_transactions(self, *args):
        """Filter bank transactions by search term"""
        search = self.bank_search_var.get().lower()

        for item in self.bank_tree.get_children():
            self.bank_tree.delete(item)

        row_counter = 0
        for trans in self.bank_transactions:
            if (search in trans['description'].lower() or
                search in str(trans['amount']) or
                    search in trans['date']):

                status = "Yes" if trans.get('match_status') == 'matched' else "No"
                tag = "matched" if trans.get('match_status') == 'matched' else "unmatched"
                row_tag = "evenrow" if row_counter % 2 == 0 else "oddrow"
                row_counter += 1

                self.bank_tree.insert(
                    "", "end",
                    iid=str(trans['id']),
                    values=(
                        status,
                        trans['date'],
                        trans['description'][:40],
                        f"{self.currency_symbol}{trans['amount']:,.2f}"
                    ),
                    tags=(row_tag, tag)
                )

        # Show/hide empty state
        if not self.bank_tree.get_children():
            if not hasattr(self, '_empty_label_bank') or not self._empty_label_bank:
                self._empty_label_bank = ttk.Label(
                    self.bank_tree.master,
                    text="No transactions to reconcile",
                    font=("", 11),
                    foreground="gray"
                )
            self._empty_label_bank.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if hasattr(self, '_empty_label_bank') and self._empty_label_bank:
                self._empty_label_bank.place_forget()

    def _filter_book_transactions(self, *args):
        """Filter book transactions by search term"""
        search = self.book_search_var.get().lower()

        for item in self.book_tree.get_children():
            self.book_tree.delete(item)

        row_counter = 0
        for trans in self.book_transactions:
            if (search in trans['description'].lower() or
                search in str(trans['amount']) or
                    search in trans['date']):

                status_code = trans.get('clearance_status', 'outstanding')
                status = "Yes" if status_code == 'cleared' else "No"
                tag = "cleared" if status_code == 'cleared' else "outstanding"
                row_tag = "evenrow" if row_counter % 2 == 0 else "oddrow"
                row_counter += 1

                trans_type = "Income" if trans['type'] == 'income' else "Expense"

                self.book_tree.insert(
                    "", "end",
                    iid=str(trans['id']),
                    values=(
                        status,
                        trans['date'],
                        trans['description'][:35],
                        f"{self.currency_symbol}{trans['amount']:,.2f}",
                        trans_type
                    ),
                    tags=(row_tag, tag)
                )

        # Show/hide empty state
        if not self.book_tree.get_children():
            if not hasattr(self, '_empty_label_book') or not self._empty_label_book:
                self._empty_label_book = ttk.Label(
                    self.book_tree.master,
                    text="No transactions to reconcile",
                    font=("", 11),
                    foreground="gray"
                )
            self._empty_label_book.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if hasattr(self, '_empty_label_book') and self._empty_label_book:
                self._empty_label_book.place_forget()

    # ==================== MATCHING OPERATIONS ====================

    def _auto_match(self):
        """Run automatic transaction matching"""
        if not self.current_session_id:
            return

        try:
            result = self.reconciliation_manager.auto_match_transactions(
                self.current_session_id
            )

            messagebox.showinfo(
                "Auto Match Complete",
                f"Matched {result['matches_made']} transactions automatically"
            )

            self._refresh_workspace()

        except Exception as e:
            logger.exception("Auto match failed")

            messagebox.showerror("Error", "Auto-matching failed. Please try again.")

    def _match_selected(self):
        """Match selected bank and book transactions"""
        bank_selection = self.bank_tree.selection()
        book_selection = self.book_tree.selection()

        if not bank_selection or not book_selection:
            messagebox.showwarning(
                "Selection Required",
                "Please select one bank transaction and one book transaction to match"
            )
            return

        if len(bank_selection) > 1 or len(book_selection) > 1:
            messagebox.showwarning(
                "Single Selection",
                "Please select only one transaction from each list"
            )
            return

        try:
            bank_id = int(bank_selection[0])
            book_id = int(book_selection[0])

            success = self.reconciliation_manager.create_manual_match(
                self.current_session_id,
                bank_id,
                book_id
            )

            if success:
                self.status_var.set("Match created successfully")
                self._refresh_workspace()
            else:
                messagebox.showerror("Error", "Failed to create match")

        except Exception as e:
            logger.exception("Match failed")

            messagebox.showerror("Error", "Could not match transactions. Please try again.")

    def _mark_cleared(self):
        """Mark selected book transactions as cleared"""
        selection = self.book_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Select transactions to mark as cleared")
            return

        try:
            for item_id in selection:
                self.reconciliation_session.mark_transaction_cleared(
                    int(item_id),
                    self.current_session_id
                )

            self.status_var.set(f"Marked {len(selection)} transactions as cleared")
            self._refresh_workspace()

        except Exception as e:
            logger.exception("Failed to mark cleared")

            messagebox.showerror("Error", "Could not mark as cleared. Please try again.")

    def _unmatch_selected(self):
        """Unmatch selected transactions"""
        bank_selection = self.bank_tree.selection()
        if not bank_selection:
            messagebox.showwarning("Warning", "Select bank transactions to unmatch")
            return

        try:
            for item_id in bank_selection:
                self.reconciliation_manager.remove_match(
                    self.current_session_id,
                    int(item_id)
                )

            self.status_var.set(f"Unmatched {len(bank_selection)} transactions")
            self._refresh_workspace()

        except Exception as e:
            logger.exception("Failed to unmatch")

            messagebox.showerror("Error", "Could not unmatch transactions. Please try again.")

    def _on_bank_double_click(self, event):
        """Handle double-click on bank transaction"""
        selection = self.bank_tree.selection()
        if not selection:
            return

        # Show potential matches dialog
        bank_id = int(selection[0])
        self._show_match_dialog(bank_id)

    def _on_book_double_click(self, event):
        """Handle double-click on book transaction"""
        selection = self.book_tree.selection()
        if not selection:
            return

        book_id = int(selection[0])
        # Toggle cleared status
        try:
            for trans in self.book_transactions:
                if trans['id'] == book_id:
                    if trans.get('clearance_status') == 'cleared':
                        self.reconciliation_session.mark_transaction_outstanding(
                            book_id, self.current_session_id
                        )
                    else:
                        self.reconciliation_session.mark_transaction_cleared(
                            book_id, self.current_session_id
                        )
                    break

            self._refresh_workspace()

        except Exception as e:
            logger.exception("Failed to toggle status")

            messagebox.showerror("Error", "Could not toggle status. Please try again.")

    def _show_match_dialog(self, bank_transaction_id):
        """Show dialog for selecting a matching book transaction"""
        try:
            matches = self.reconciliation_manager.find_potential_matches(
                self.current_session_id,
                bank_transaction_id
            )

            if not matches:
                messagebox.showinfo(
                    "No Matches",
                    "No potential matches found for this transaction"
                )
                return

            # Create dialog
            dialog = tk.Toplevel(self)
            dialog.title("Select Match")
            dialog.geometry("700x450")
            dialog.minsize(400, 300)
            dialog.transient(self)
            dialog.grab_set()

            def _close_match():
                self.focus_set()
                dialog.destroy()

            dialog.protocol("WM_DELETE_WINDOW", _close_match)
            dialog.bind("<Escape>", lambda e: _close_match())

            ttk.Label(
                dialog,
                text="Select a book transaction to match:",
                font=("TkDefaultFont", 11, "bold"),
                padding=10
            ).pack(anchor="w")

            # Matches treeview
            tree_frame = ttk.Frame(dialog)
            tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

            match_tree = ttk.Treeview(
                tree_frame,
                columns=("confidence", "date", "description", "amount"),
                show="headings"
            )
            match_tree.pack(fill="both", expand=True, side="left")

            match_tree.heading("confidence", text="Match %")
            match_tree.heading("date", text="Date")
            match_tree.heading("description", text="Description")
            match_tree.heading("amount", text="Amount")

            match_tree.column("confidence", width=80, minwidth=50, anchor="center", stretch=False)
            match_tree.column("date", width=100, minwidth=50, stretch=False)
            match_tree.column("description", width=300, minwidth=80, stretch=True)
            match_tree.column("amount", width=100, minwidth=50, anchor="e", stretch=False)

            scroll = ttk.Scrollbar(
                tree_frame,
                orient="vertical",
                command=match_tree.yview
            )
            scroll.pack(side="right", fill="y")
            match_tree.configure(yscrollcommand=scroll.set)

            for match in matches:
                trans = match['transaction']
                confidence = match['confidence'] * 100
                match_tree.insert(
                    "", "end",
                    iid=str(trans['id']),
                    values=(
                        f"{confidence:.0f}%",
                        trans['date'],
                        trans['description'][:45],
                        f"{self.currency_symbol}{trans['amount']:,.2f}"
                    )
                )

            # Buttons
            btn_frame = ttk.Frame(dialog)
            btn_frame.pack(fill="x", padx=10, pady=10)

            def do_match():
                sel = match_tree.selection()
                if not sel:
                    messagebox.showwarning("Warning", "Select a transaction")
                    return

                book_id = int(sel[0])
                try:
                    self.reconciliation_manager.create_manual_match(
                        self.current_session_id,
                        bank_transaction_id,
                        book_id
                    )
                    self.focus_set()
                    dialog.destroy()
                    self._refresh_workspace()
                except Exception as e:
                    logger.exception("Match failed")

                    messagebox.showerror("Error", "Could not match transactions. Please try again.")

            ttk.Button(
                btn_frame,
                text="Create Match",
                command=do_match,
                bootstyle=SUCCESS,
                width=12
            ).pack(side="left")

            ttk.Button(
                btn_frame,
                text="Cancel",
                command=_close_match,
                bootstyle=SECONDARY,
                width=10
            ).pack(side="left", padx=10)

        except Exception as e:
            logger.exception("Failed to find matches")

            messagebox.showerror("Error", "Could not find matches. Please try again.")

    # ==================== ADJUSTMENTS ====================

    def _add_adjustment(self):
        """Add a reconciliation adjustment"""
        if not self.current_session_id:
            messagebox.showwarning("Warning", "No active reconciliation session")
            return

        adj_type_display = self.adj_type_var.get()
        if not adj_type_display:
            messagebox.showerror("Error", "Please select an adjustment type")
            return

        description = self.adj_desc_var.get().strip()
        if not description:
            messagebox.showerror("Error", "Please enter a description")
            return

        try:
            amount = float(self.adj_amount_var.get() or "0")
            if not self.adj_positive_var.get():
                amount = -amount
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid amount")
            return

        try:
            adj_type = self.adj_type_map.get(adj_type_display, 'other')

            self.reconciliation_session.add_adjustment(
                self.current_session_id,
                adj_type,
                description,
                amount,
                create_journal=self.adj_journal_var.get(),
                created_by="current_user"
            )

            # Clear form
            self.adj_type_var.set("")
            self.adj_desc_var.set("")
            self.adj_amount_var.set("")
            self.adj_positive_var.set(False)
            self.adj_journal_var.set(False)

            self.status_var.set("Adjustment added successfully")
            self._load_adjustments()
            self._refresh_workspace()

        except Exception as e:
            logger.exception("Failed to add adjustment")

            messagebox.showerror("Error", "Could not add adjustment. Please try again.")

    def _load_adjustments(self):
        """Load adjustments for current session"""
        if not self.current_session_id:
            return

        try:
            for item in self.adj_tree.get_children():
                self.adj_tree.delete(item)

            adjustments = self.reconciliation_session.get_adjustments(
                self.current_session_id
            )

            total = 0
            for i, adj in enumerate(adjustments):
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.adj_tree.insert(
                    "", "end",
                    iid=str(adj['id']),
                    values=(
                        adj['type'].replace('_', ' ').title(),
                        adj['description'],
                        f"{self.currency_symbol}{adj['amount']:,.2f}",
                        adj['date']
                    ),
                    tags=(row_tag,)
                )
                total += adj['amount']

            self.adj_total_label.configure(
                text=f"Total Adjustments: {self.currency_symbol}{total:,.2f}"
            )

        except Exception as e:
            logger.error(f"Error loading adjustments: {e}")

    def _delete_adjustment(self):
        """Delete selected adjustment"""
        selection = self.adj_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Select an adjustment to delete")
            return

        from model.application_settings import SettingsManager
        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm", "Delete selected adjustment?"):
            return

        try:
            for item_id in selection:
                self.reconciliation_session.delete_adjustment(
                    int(item_id),
                    deleted_by="current_user"
                )

            self._load_adjustments()
            self._refresh_workspace()

        except Exception as e:
            logger.exception("Failed to delete")

            messagebox.showerror("Error", "Could not delete item. Please try again.")

    # ==================== OUTSTANDING ITEMS ====================

    def _load_outstanding_items(self):
        """Load outstanding items"""
        if not self.current_account_id:
            return

        try:
            for item in self.outstanding_tree.get_children():
                self.outstanding_tree.delete(item)

            items = self.reconciliation_session.get_outstanding_items(
                account_id=self.current_account_id
            )

            filter_type = self.outstanding_filter_var.get()
            if filter_type == "checks":
                items = [i for i in items if i['type'] == 'expense']
            elif filter_type == "deposits":
                items = [i for i in items if i['type'] == 'income']

            check_total = 0
            deposit_total = 0

            for i, item in enumerate(items):
                days = item['days_outstanding']
                if days <= 30:
                    tag = "current"
                elif days <= 60:
                    tag = "aged30"
                elif days <= 90:
                    tag = "aged60"
                else:
                    tag = "aged90"

                item_type = item['item_type']
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"

                self.outstanding_tree.insert(
                    "", "end",
                    iid=str(item['id']),
                    values=(
                        item_type,
                        item['date'],
                        item['description'][:40],
                        f"{self.currency_symbol}{item['amount']:,.2f}",
                        f"{days} days",
                        item.get('reference', '')
                    ),
                    tags=(row_tag, tag)
                )

                if item['type'] == 'expense':
                    check_total += item['amount']
                else:
                    deposit_total += item['amount']

            self.outstanding_summary.configure(
                text=f"Outstanding Checks: {self.currency_symbol}{check_total:,.2f} | "
                     f"Deposits in Transit: {self.currency_symbol}{deposit_total:,.2f} | "
                     f"Total Items: {len(items)}"
            )

        except Exception as e:
            logger.error(f"Error loading outstanding items: {e}")

    def _print_outstanding_report(self):
        """Generate and print outstanding items report"""
        if not self.current_account_id:
            messagebox.showwarning("Warning", "No account selected")
            return

        try:
            report = self.reconciliation_session.get_outstanding_items_report(
                self.current_account_id
            )

            # Create report window
            report_win = tk.Toplevel(self)
            report_win.title("Outstanding Items Report")
            report_win.geometry("800x600")
            report_win.minsize(600, 400)

            def _close_outstanding():
                self.focus_set()
                report_win.destroy()

            report_win.protocol("WM_DELETE_WINDOW", _close_outstanding)
            report_win.bind("<Escape>", lambda e: _close_outstanding())

            text = tk.Text(report_win, wrap="word", padx=20, pady=20)
            text.pack(fill="both", expand=True)

            # Format report
            content = f"""
OUTSTANDING ITEMS REPORT
========================
As of: {report['as_of_date']}

SUMMARY
-------
Outstanding Checks: {self.currency_symbol}{report['totals']['outstanding_checks']:,.2f}
Deposits in Transit: {self.currency_symbol}{report['totals']['deposits_in_transit']:,.2f}
Total Items: {report['totals']['total_items']}

AGING ANALYSIS
--------------
"""
            for bucket, data in report['buckets'].items():
                if data['items']:
                    content += f"\n{bucket}:\n"
                    content += f"  Checks: {self.currency_symbol}{data['outstanding_checks']:,.2f}\n"
                    content += f"  Deposits: {self.currency_symbol}{data['deposits_in_transit']:,.2f}\n"
                    content += f"  Count: {data['count']}\n"

            text.insert("1.0", content)
            text.configure(state="disabled")

            ttk.Button(
                report_win,
                text="Close",
                command=_close_outstanding,
                width=10
            ).pack(pady=10)

        except Exception as e:
            logger.exception("Failed to generate report")

            messagebox.showerror("Error", "Could not generate report. Please try again.")

    # ==================== COMPLETION ====================

    def _complete_reconciliation(self):
        """Complete the reconciliation"""
        if not self.current_session_id:
            return

        # Check if balanced
        if self.current_session_data:
            session = self.current_session_data['session']
            adjustments = self.reconciliation_session.get_adjustments(
                self.current_session_id
            )
            adj_total = sum(a['amount'] for a in adjustments)
            adjusted = session['book_balance'] + adj_total
            difference = session['statement_balance'] - adjusted

            if abs(difference) > 0.01:
                if not messagebox.askyesno(
                    "Unbalanced",
                    f"Reconciliation has a difference of {self.currency_symbol}{difference:,.2f}.\n\n"
                    "Complete anyway?"
                ):
                    return

        try:
            self.reconciliation_manager.complete_reconciliation(
                self.current_session_id
            )

            messagebox.showinfo("Success", "Reconciliation completed successfully!")

            # Reset state
            self.current_session_id = None
            self.current_session_data = None
            self.notebook.tab(1, state="disabled")
            self.notebook.tab(2, state="disabled")
            self.notebook.select(0)
            self.session_info_var.set("")

            # Refresh history
            self._load_history()

        except Exception as e:
            logger.exception("Failed to complete")

            messagebox.showerror("Error", "Could not complete reconciliation. Please try again.")

    def _cancel_reconciliation(self):
        """Cancel the current reconciliation"""
        if not self.current_session_id:
            return

        if not messagebox.askyesno(
            "Confirm Cancel",
            "Cancel this reconciliation? All progress will be lost."
        ):
            return

        try:
            self.reconciliation_manager.cancel_reconciliation(
                self.current_session_id
            )

            self.current_session_id = None
            self.current_session_data = None
            self.notebook.tab(1, state="disabled")
            self.notebook.tab(2, state="disabled")
            self.notebook.select(0)
            self.session_info_var.set("")
            self.status_var.set("Reconciliation cancelled")

        except Exception as e:
            logger.exception("Failed to cancel")

            messagebox.showerror("Error", "Could not cancel reconciliation. Please try again.")

    # ==================== HISTORY & REPORTS ====================

    def _load_history(self):
        """Load reconciliation history"""
        try:
            for item in self.history_tree.get_children():
                self.history_tree.delete(item)

            sessions = self.reconciliation_session.get_all_reconciliation_sessions()

            for i, session in enumerate(sessions):
                status = session['status']
                tag = status if status in ('completed', 'locked', 'pending', 'cancelled') else 'pending'
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"

                self.history_tree.insert(
                    "", "end",
                    iid=str(session['id']),
                    values=(
                        session['account_name'],
                        session['statement_date'],
                        f"{self.currency_symbol}{session['statement_balance']:,.2f}",
                        f"{self.currency_symbol}{session['difference']:,.2f}",
                        status.title(),
                        session['created_date'][:16] if session['created_date'] else '',
                        session.get('completed_date', '')[:16] if session.get('completed_date') else ''
                    ),
                    tags=(row_tag, tag)
                )

        except Exception as e:
            logger.error(f"Error loading history: {e}")

    def _on_history_double_click(self, event):
        """Handle double-click on history item"""
        selection = self.history_tree.selection()
        if selection:
            self._view_reconciliation_report()

    def _view_reconciliation_report(self):
        """View detailed reconciliation report"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Select a reconciliation to view")
            return

        session_id = int(selection[0])

        try:
            report = self.reconciliation_session.generate_reconciliation_report(
                session_id
            )

            # Create report window
            report_win = tk.Toplevel(self)
            report_win.title(f"Reconciliation Report - Session #{session_id}")
            report_win.geometry("900x700")
            report_win.minsize(600, 400)

            def _close_recon_report():
                self.focus_set()
                report_win.destroy()

            report_win.protocol("WM_DELETE_WINDOW", _close_recon_report)
            report_win.bind("<Escape>", lambda e: _close_recon_report())

            # Notebook for report sections
            notebook = ttk.Notebook(report_win)
            notebook.pack(fill="both", expand=True, padx=10, pady=10)

            # Summary tab
            summary_frame = ttk.Frame(notebook, padding=20)
            notebook.add(summary_frame, text="Summary")

            summary_text = tk.Text(summary_frame, wrap="word")
            summary_text.pack(fill="both", expand=True)

            recon = report['reconciliation']
            content = f"""
BANK RECONCILIATION STATEMENT
=============================
Account: {report['session']['account_name']}
Statement Date: {report['session']['statement_date']}
Report Generated: {report['report_date']}

RECONCILIATION
--------------
Bank Statement Balance:                    {self.currency_symbol}{recon['bank_balance']:>12,.2f}

Add: Deposits in Transit
  Total ({len(recon['deposits_in_transit']['items'])} items):  {self.currency_symbol}{recon['deposits_in_transit']['total']:>12,.2f}

Less: Outstanding Checks
  Total ({len(recon['outstanding_checks']['items'])} items):  {self.currency_symbol}{recon['outstanding_checks']['total']:>12,.2f}
                                           ____________
Adjusted Bank Balance:                     {self.currency_symbol}{recon['adjusted_bank_balance']:>12,.2f}


Book Balance:                              {self.currency_symbol}{recon['book_balance']:>12,.2f}

Add/Less: Adjustments
  Total ({len(recon['adjustments']['items'])} items):         {self.currency_symbol}{recon['adjustments']['total']:>12,.2f}
                                           ____________
Adjusted Book Balance:                     {self.currency_symbol}{recon['adjusted_book_balance']:>12,.2f}


DIFFERENCE:                                {self.currency_symbol}{recon['difference']:>12,.2f}

Status: {'RECONCILED' if recon['is_reconciled'] else 'NOT RECONCILED'}
"""

            summary_text.insert("1.0", content)
            summary_text.configure(state="disabled")

            # Close button
            ttk.Button(
                report_win,
                text="Close",
                command=_close_recon_report,
                width=10
            ).pack(pady=10)

        except Exception as e:
            logger.exception("Failed to load report")

            messagebox.showerror("Error", "Could not load report. Please try again.")

    def _print_reconciliation_statement(self):
        """Print formal reconciliation statement"""
        selection = self.history_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Select a reconciliation to print")
            return

        # For now, just view the report
        self._view_reconciliation_report()

    # ==================== HELP ====================

    def _show_help(self):
        """Show help dialog"""
        help_text = """
BANK RECONCILIATION HELP
========================

OVERVIEW
--------
Bank reconciliation matches your book records against your bank statement
to ensure accuracy and identify discrepancies.

WORKFLOW
--------
1. SELECT ACCOUNT: Choose the bank account to reconcile
2. ENTER DETAILS: Enter statement date and ending balance
3. UPLOAD STATEMENT: Import your bank statement CSV file
4. MATCH TRANSACTIONS: Match bank items to book entries
5. ADD ADJUSTMENTS: Record bank fees, interest, errors
6. COMPLETE: Finalize when balanced

MATCHING TRANSACTIONS
--------------------
- Auto Match: Automatically match similar transactions
- Manual Match: Select one bank + one book transaction, click Match
- Double-click: Show potential matches for a bank transaction
- Clear: Mark book transactions as cleared by bank

ADJUSTMENTS
-----------
Use adjustments for items on bank statement but not in books:
- Bank fees and charges
- Interest earned or paid
- NSF (bounced) checks
- Deposit/withdrawal errors

KEYBOARD SHORTCUTS
------------------
Ctrl+M: Match selected transactions
Ctrl+A: Auto match all
F5: Refresh workspace

TIPS
----
- Start with Auto Match for efficiency
- Review unmatched items carefully
- Add adjustments for bank charges
- The difference should be $0.00 when complete
        """

        dialog = tk.Toplevel(self)
        dialog.title("Bank Reconciliation Help")
        dialog.geometry("600x600")
        dialog.minsize(400, 300)
        dialog.transient(self)

        def _close_help():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_help)
        dialog.bind("<Escape>", lambda e: _close_help())

        text = tk.Text(dialog, wrap="word", padx=20, pady=20)
        text.pack(fill="both", expand=True)
        text.insert("1.0", help_text.strip())
        text.configure(state="disabled")

        ttk.Button(
            dialog,
            text="Close",
            command=_close_help
        ).pack(pady=10)
