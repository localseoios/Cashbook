import logging
import tkinter as tk
from tkinter import messagebox
import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.transaction import TransactionManager
from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack

logger = logging.getLogger(__name__)


class AccountDashboardFrame(ResponsiveFrame):
    """Account dashboard frame for viewing account summaries and recent transactions"""

    def __init__(self, parent, company_name, db_path, close_callback, open_account_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.open_account_callback = open_account_callback
        self.title = f"Account Dashboard - {company_name}"

        from utils.currency_utils import get_currency_symbol
        self.currency_symbol = get_currency_symbol(self.db_path)

        # Create account model
        self.account_model = Account(self.db_path)
        self.transaction_manager = TransactionManager(self.db_path)

        # Colors for UI elements
        self.colors = {
            "primary": "#007bff",
            "success": "#28a745",
            "danger": "#dc3545",
            "warning": "#ffc107",
            "info": "#17a2b8",
            "light": "#f8f9fa",
            "dark": "#343a40",
            "white": "#ffffff",
            "transparent": "transparent"
        }

        self.create_widgets()
        self.status_var.set("Loading accounts...")
        self.after_idle(self.load_accounts)

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text="Account Dashboard", font=("TkDefaultFont", 18, "bold"))
        title_label.pack(side="left")

        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")

        # Account summary section
        summary_frame = ttk.Labelframe(main_frame, text="Account Summaries", padding=10)
        summary_frame.pack(fill="x", pady=(0, 20))

        # Create a frame for the account cards
        self.accounts_frame = ttk.Frame(summary_frame)
        self.accounts_frame.pack(fill="x", expand=True)

        # Recent transactions section
        transactions_frame = ttk.Labelframe(main_frame, text="Recent Transactions", padding=10)
        transactions_frame.pack(fill="both", expand=True)

        # Create treeview for transactions
        columns = ("id", "date", "description", "amount", "category", "type", "account")
        self.tree = ttk.Treeview(transactions_frame, columns=columns, show="headings")

        # Define headings with proper alignment
        self.tree.heading("id", text="ID", anchor="center")
        self.tree.heading("date", text="Date", anchor="center")
        self.tree.heading("description", text="Description", anchor="w")
        self.tree.heading("amount", text="Amount", anchor="e")
        self.tree.heading("category", text="Category", anchor="w")
        self.tree.heading("type", text="Type", anchor="center")
        self.tree.heading("account", text="Account", anchor="w")

        # Define columns with better alignment and sizing
        self.tree.column("id", width=60, minwidth=50, anchor="center", stretch=False)
        self.tree.column("date", width=120, minwidth=100, anchor="center", stretch=False)
        self.tree.column("description", width=250, minwidth=200, anchor="w", stretch=True)
        self.tree.column("amount", width=120, minwidth=100, anchor="e", stretch=False)
        self.tree.column("category", width=140, minwidth=120, anchor="w", stretch=True)
        self.tree.column("type", width=100, minwidth=80, anchor="center", stretch=False)
        self.tree.column("account", width=140, minwidth=120, anchor="w", stretch=True)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(transactions_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(transactions_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        # Configure row colors
        self.tree.tag_configure("income", foreground="green")
        self.tree.tag_configure("expense", foreground="red")

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(10, 0))

    def load_accounts(self):
        """Load accounts and create summary cards"""
        try:
            # Clear existing account cards
            for widget in self.accounts_frame.winfo_children():
                widget.destroy()

            # Get all accounts
            accounts = self.account_model.get_all_accounts()

            if not accounts:
                # No accounts found
                no_accounts_label = ttk.Label(
                    self.accounts_frame,
                    text="No accounts found. Please create an account first.",
                    font=("TkDefaultFont", 12)
                )
                no_accounts_label.pack(pady=20)
                self.status_var.set("No accounts found")
                return

            # Create account cards
            for i, account in enumerate(accounts):
                self.create_account_card(account, i)

            # Load recent transactions
            self.load_recent_transactions()

            self.status_var.set(f"Loaded {len(accounts)} accounts")

        except Exception as e:
            logger.exception("Failed to load accounts")

            messagebox.showerror("Error", "Could not load accounts. Please try again.")
            self.status_var.set("Error loading accounts")

    def create_account_card(self, account, index):
        """Create a card for an account"""
        # Determine card color based on account type
        card_colors = {
            "Checking": self.colors["primary"],
            "Savings": self.colors["success"],
            "Credit Card": self.colors["danger"],
            "Cash": self.colors["warning"],
            "Investment": self.colors["info"],
            "Other": self.colors["dark"]
        }

        card_color = card_colors.get(account["type"], self.colors["primary"])

        # Create card frame
        card_frame = ttk.Frame(self.accounts_frame, bootstyle=DEFAULT)

        # Determine grid position (3 cards per row)
        row = index // 3
        col = index % 3

        card_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

        # Account name and type
        header_frame = ttk.Frame(card_frame)
        header_frame.pack(fill="x", padx=10, pady=(10, 5))

        name_label = ttk.Label(
            header_frame,
            text=account["name"],
            font=("TkDefaultFont", 12, "bold"),
            foreground=card_color
        )
        name_label.pack(side="left")

        type_label = ttk.Label(
            header_frame,
            text=account["type"],
            font=("TkDefaultFont", 10),
            foreground=self.colors["dark"]
        )
        type_label.pack(side="right")

        # Balance
        balance_frame = ttk.Frame(card_frame)
        balance_frame.pack(fill="x", padx=10, pady=5)

        balance_label = ttk.Label(
            balance_frame,
            text=f"{account['currency']} {account['current_balance']:.2f}",
            font=("TkDefaultFont", 14, "bold"),
            foreground="green" if account["current_balance"] >= 0 else "red"
        )
        balance_label.pack(side="left")

        # Performance indicator (simple up/down arrow based on recent transactions)
        performance = self.get_account_performance(account["id"])

        if performance > 0:
            indicator = "↑"
            indicator_color = "green"
        elif performance < 0:
            indicator = "↓"
            indicator_color = "red"
        else:
            indicator = "→"
            indicator_color = "gray"

        indicator_label = ttk.Label(
            balance_frame,
            text=indicator,
            font=("TkDefaultFont", 14, "bold"),
            foreground=indicator_color
        )
        indicator_label.pack(side="right")

        # View account button
        button_frame = ttk.Frame(card_frame)
        button_frame.pack(fill="x", padx=10, pady=(5, 10))

        view_button = ttk.Button(
            button_frame,
            text="View Transactions",
            command=lambda acc_id=account["id"], acc_name=account["name"]: self.open_account_callback(acc_id, acc_name),
            bootstyle=OUTLINE
        )
        view_button.pack(fill="x")

        # Make the entire card clickable
        for widget in [card_frame, header_frame, name_label, type_label, balance_frame, balance_label]:
            widget.bind(
                "<Button-1>",
                lambda e,
                acc_id=account["id"],
                acc_name=account["name"]: self.open_account_callback(
                    acc_id,
                    acc_name))
            widget.configure(cursor="hand2")

        # Configure grid weights for the accounts frame
        self.accounts_frame.columnconfigure(0, weight=1)
        self.accounts_frame.columnconfigure(1, weight=1)
        self.accounts_frame.columnconfigure(2, weight=1)

    def get_account_performance(self, account_id):
        """Calculate account performance based on recent transactions"""
        try:
            # Get recent transactions for this account
            transactions = self.transaction_manager.get_transactions(account_id=account_id, limit=10)

            # Calculate net change
            net_change = 0
            for transaction in transactions:
                if transaction["type"] == "income":
                    net_change += transaction["amount"]
                elif transaction["type"] == "expense":
                    net_change -= transaction["amount"]

            return net_change

        except Exception as e:
            logger.debug(f"Suppressed: {e}")
            return 0

    def load_recent_transactions(self):
        """Load recent transactions across all accounts"""
        try:
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)

            # Get recent transactions
            transactions = self.transaction_manager.get_transactions(limit=20)

            # Add to treeview
            for transaction in transactions:
                # Determine transaction type
                transaction_type = transaction.get('type', '')

                # Format amount with currency symbol
                amount = f"{self.currency_symbol}{transaction['amount']:.2f}"

                # Get category name
                category = transaction.get('category_name', 'Uncategorized')

                # Get account name
                account = transaction.get('account_name', 'Unknown')

                # Insert into treeview
                self.tree.insert(
                    "", "end",
                    values=(
                        transaction['id'],
                        transaction['date'],
                        transaction['description'],
                        amount,
                        category,
                        transaction_type,
                        account
                    ),
                    tags=(transaction_type,)
                )

            self.status_var.set(f"Loaded {len(transactions)} recent transactions")

        except Exception as e:
            logger.exception("Failed to load transactions")

            messagebox.showerror("Error", "Could not load transactions. Please try again.")
            self.status_var.set("Error loading transactions")
