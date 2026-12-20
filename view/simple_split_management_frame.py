import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime
import logging
logger = logging.getLogger(__name__)

from model.split_transaction import SplitTransaction
from model.account import Account
from view.mixins.context_menu_mixin import ContextMenuMixin
from view.mixins.treeview_helpers import create_treeview
from utils.treeview_grid import apply_grid_style
from utils.currency_utils import get_currency_symbol


class SimpleSplitManagementFrame(ContextMenuMixin, ttk.Frame):
    """
    Split transaction management frame with parent/child display layout.
    Shows split transactions in a clean, easy-to-understand table.
    """

    def __init__(self, parent, db_path, user_role="admin", close_callback=None):
        # Matches every other full-screen view's outer margin (e.g.
        # CompanyFrame's padding=20) - this frame is packed edge-to-edge by
        # main_app.show_screen() with no padding of its own, so without this
        # its content sits flush against the window border.
        super().__init__(parent, padding=20)
        self.db_path = db_path
        self.user_role = user_role
        self.parent = parent
        self.close_callback = close_callback
        self.currency_symbol = get_currency_symbol(db_path)

        # Initialize models
        self.split_transaction_model = SplitTransaction(db_path)
        self.account_model = Account(db_path)

        # Data storage
        self.accounts = {}
        self.current_splits = []

        # Create widgets
        self.create_widgets()
        self.load_accounts()
        self.load_split_transactions()

    def create_widgets(self):
        """Create the main UI widgets with simple table layout"""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header frame with title and buttons
        header_frame = ttk.Frame(self)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.grid_columnconfigure(0, weight=1)

        title_label = ttk.Label(header_frame, text="Split Transactions",
                               font=("TkDefaultFont", 16, "bold"))
        title_label.grid(row=0, column=0, sticky="w")

        # Action buttons (right side of header)
        button_frame = ttk.Frame(header_frame)
        button_frame.grid(row=0, column=1, sticky="e")

        new_split_btn = ttk.Button(button_frame, text="New Split",
                                  command=self.create_new_split, bootstyle=SUCCESS)
        new_split_btn.pack(side="left", padx=(0, 5))

        delete_btn = ttk.Button(button_frame, text="Delete Split",
                                command=self.delete_selected_split, bootstyle=DANGER)
        delete_btn.pack(side="left", padx=(0, 5))

        refresh_btn = ttk.Button(button_frame, text="⟳ Refresh",
                                 command=self.load_split_transactions, bootstyle=SECONDARY)
        refresh_btn.pack(side="left", padx=(0, 5))

        if self.close_callback:
            close_btn = ttk.Button(button_frame, text="✕ Close",
                                  command=self.close_callback, bootstyle=DANGER)
            close_btn.pack(side="left")

        # Separator between header and table
        sep = ttk.Separator(self, orient="horizontal")
        sep.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(self, text="Blue rows summarize a split. Indented rows show its individual allocations.",
                  foreground="#53708f").grid(row=2, column=0, sticky="w", pady=(0, 8))

        # Main table frame
        table_frame = ttk.Frame(self)
        table_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        # Grid-like treeview style (bordercolor gives real grid lines on Windows)
        apply_grid_style("Grid.Treeview", row_height=32)

        # Create treeview
        self.tree, tree_inner = create_treeview(
            table_frame,
            columns={
                "id":          {"heading": "ID",          "width": 80,  "anchor": "center", "stretch": False, "minwidth": 70},
                "date":        {"heading": "Date",        "width": 120, "anchor": "center", "stretch": False, "minwidth": 100},
                "type":        {"heading": "Type",        "width": 150, "anchor": "center", "stretch": False, "minwidth": 120},
                "category":    {"heading": "Category",    "width": 180, "anchor": "w",      "stretch": True,  "minwidth": 150},
                "description": {"heading": "Description", "width": 300, "anchor": "w",      "stretch": True,  "minwidth": 200},
                "income":      {"heading": "Income",      "width": 120, "anchor": "e",      "stretch": False, "minwidth": 100},
                "expense":     {"heading": "Expense",     "width": 120, "anchor": "e",      "stretch": False, "minwidth": 100},
                "balance":     {"heading": "Balance",     "width": 140, "anchor": "e",      "stretch": False, "minwidth": 120},
            },
            height=15,
            style="Grid.Treeview",
            layout="grid",
        )
        tree_inner.grid(row=0, column=0, sticky="nsew")

        # A pale gap separates splits; each row has one background color.
        self.tree.tag_configure('oddrow', background='#ffffff')
        self.tree.tag_configure('evenrow', background='#f6f9fd')
        self.tree.tag_configure('split_header', background='#d8eafa',
                                foreground='#1e4975', font=("TkDefaultFont", 10, "bold"))
        self.tree.tag_configure('group_gap', background='#eef3f8')

        # Bind double-click for editing
        self.tree.bind("<Double-1>", self.on_double_click)

        # Keyboard shortcut for delete
        self.tree.bind("<Delete>", lambda e: self.delete_selected_split())

        # Context menu
        self.create_context_menu()
        self.tree.bind("<Button-3>", lambda e: self.show_context_menu(e, self.tree, self.context_menu))
        self.tree.bind("<Shift-F10>", lambda e: self.show_context_menu_keyboard(e, self.tree, self.context_menu))
        self.tree.bind("<Menu>", lambda e: self.show_context_menu_keyboard(e, self.tree, self.context_menu))

        # Status bar
        status_frame = ttk.Frame(self)
        status_frame.grid(row=4, column=0, sticky="ew")

        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side="left", padx=(0, 10))

    def create_context_menu(self):
        """Create context menu for split transactions"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Split", command=self.edit_selected_split)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Split", command=self.delete_selected_split)

    def on_double_click(self, event):
        """Handle double-click to edit split"""
        if self.tree.identify_row(event.y).startswith('gap_'):
            return
        self.edit_selected_split()

    def load_accounts(self):
        """Load accounts for filtering"""
        try:
            accounts = self.account_model.get_all_accounts()
            self.accounts = {acc['name']: acc['id'] for acc in accounts}
        except Exception as e:
            logger.error(f"Error loading accounts: {e}")

    def load_split_transactions(self):
        """Load split transactions and display as parent + child rows"""
        try:
            for item in self.tree.get_children():
                self.tree.delete(item)

            splits = self.split_transaction_model.get_all_split_transactions()
            self.current_splits = splits or []

            if not splits:
                self.status_var.set("No split transactions found")
                return

            row_index = 0
            for split_index, split in enumerate(splits):
                if split_index:
                    self.tree.insert('', 'end', iid=f"gap_{split['id']}",
                    values=('',) * 8, tags=('group_gap',))
                split_lines = split.get('lines', [])

                # Calculate totals from lines
                total_income = 0
                total_expense = 0
                categories = []
                for line in split_lines:
                    amt = float(line.get('amount', 0))
                    line_type = line.get('type', 'expense').lower()
                    if line_type == 'income':
                        total_income += amt
                    else:
                        total_expense += amt
                    cat = line.get('category_name', 'Uncategorized')
                    if cat not in categories:
                        categories.append(cat)

                # Parent row — split header with income/expense/balance
                cat_display = ', '.join(categories[:3])
                if len(categories) > 3:
                    cat_display += f" (+{len(categories) - 3})"

                income_display = f"{self.currency_symbol}{total_income:,.2f}" if total_income > 0 else ""
                expense_display = f"{self.currency_symbol}{total_expense:,.2f}" if total_expense > 0 else ""
                balance = total_income - total_expense
                balance_display = f"{self.currency_symbol}{balance:,.2f}"

                self.tree.insert("", "end", iid=f"split_{split['id']}", values=(
                    f"S{split['id']}",
                    split.get('date', ''),
                    "► Split Transaction",
                    cat_display or "Multiple Categories",
                    split.get('description', ''),
                    income_display,
                    expense_display,
                    balance_display
                ), tags=("split_header",))
                row_index += 1

                # Child rows — individual lines
                for i, line in enumerate(split_lines):
                    amt = float(line.get('amount', 0))
                    line_type = line.get('type', 'expense').lower()
                    inc = f"{self.currency_symbol}{amt:,.2f}" if line_type == 'income' else ""
                    exp = f"{self.currency_symbol}{amt:,.2f}" if line_type == 'expense' else ""

                    row_tag = 'evenrow' if row_index % 2 == 0 else 'oddrow'
                    desc = line.get('description', '')

                    self.tree.insert("", "end", values=(
                        f"  S{split['id']}.{i + 1}",
                        "",
                        f"↳ {line_type.capitalize()}",
                        line.get('category_name', 'Uncategorized'),
                        f"    {desc}" if desc else "",
                        inc,
                        exp,
                        ""
                    ), tags=(row_tag,))
                    row_index += 1

            self.status_var.set(f"Loaded {len(splits)} split transactions ({row_index} rows)")

        except Exception as e:
            logger.error(f"Error loading split transactions: {e}")
            messagebox.showerror("Error", "Could not load split transaction details. Please try again.")

    def create_new_split(self):
        """Create a new split transaction"""
        from view.simple_split_dialog import SimpleSplitDialog
        dialog = SimpleSplitDialog(
            parent=self,
            db_path=self.db_path,
            callback=self.load_split_transactions
        )

    def _get_selected_split_id(self):
        """Extract split ID from current selection. Returns int or None."""
        selection = self.tree.selection()
        if not selection:
            return None
        item_id = str(self.tree.item(selection[0], "values")[0]).strip()
        if item_id.startswith("S"):
            return int(item_id[1:].split(".")[0])
        return None

    def edit_selected_split(self):
        """Edit the selected split transaction"""
        split_id = self._get_selected_split_id()
        if split_id is None:
            messagebox.showwarning("Warning", "Please select a split transaction to edit")
            return
        try:
            from view.simple_split_dialog import SimpleSplitDialog
            SimpleSplitDialog(
                parent=self,
                db_path=self.db_path,
                split_transaction_id=split_id,
                callback=self.load_split_transactions
            )
        except Exception as e:
            logger.exception("Failed to edit split transactio")

            messagebox.showerror("Error", "Could not edit split transaction. Please try again.")

    def delete_selected_split(self):
        """Delete the selected split transaction"""
        split_id = self._get_selected_split_id()
        if split_id is None:
            messagebox.showwarning("Warning", "Please select a split transaction to delete")
            return

        from model.application_settings import SettingsManager
        result = not SettingsManager().should_confirm_delete() or messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete Split Transaction {split_id}?\n\nThis action cannot be undone.")

        if result:
            try:
                success = self.split_transaction_model.delete_split_transaction(split_id)
                if success:
                    messagebox.showinfo("Success", "Split transaction deleted successfully")
                    self.load_split_transactions()
                else:
                    messagebox.showerror("Error", "Failed to delete split transaction")
            except Exception as e:
                logger.exception("Failed to delete split transactio")

                messagebox.showerror("Error", "Could not delete split transaction. Please try again.")
