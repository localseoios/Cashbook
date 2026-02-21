"""
Smart Categorization Frame
Shows all similarity groups and allows user to categorize them
Opens as a proper frame like Import, Dashboard, etc.
"""
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from utils.responsive_utils import ResponsiveFrame
from utils.autocomplete_mixin import CategoryAutocompleteMixin
from model.category import Category
from model.transaction import TransactionManager


class SmartCategorizationFrame(CategoryAutocompleteMixin, ResponsiveFrame):
    """Frame for categorizing all similarity groups"""

    def __init__(self, parent, groups, db_path, company_name, close_callback, refresh_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.groups = groups
        self.db_path = db_path
        self.company_name = company_name
        self.close_callback = close_callback
        self.refresh_callback = refresh_callback
        self.title = f"Smart Categorization - {company_name}"

        # Load models
        self.category_model = Category(db_path)
        self.transaction_manager = TransactionManager(db_path)

        # Track current group index
        self.current_group_index = 0
        self.applied_count = 0
        self.skipped_count = 0

        # Create UI
        self.create_widgets()
        self.load_current_group()

    def create_widgets(self):
        """Create the frame UI"""
        # Main container
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(
            header_frame,
            text="🎯 Smart Categorization",
            font=("TkDefaultFont", 20, "bold")
        ).pack(side="left")

        # Close button
        ttk.Button(
            header_frame,
            text="✕ Close",
            command=self.close_frame,
            style="danger.TButton"
        ).pack(side="right")

        # Progress info
        self.progress_label = ttk.Label(
            header_frame,
            text="",
            font=("TkDefaultFont", 12)
        )
        self.progress_label.pack(side="right", padx=20)

        # Content area
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)

        # Left: Transaction details
        left_frame = ttk.LabelFrame(content_frame, text="Similar Transactions", padding=15)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Transaction list with Type column
        tree_scroll = ttk.Scrollbar(left_frame, orient="vertical")

        # Create style for the treeview
        style = ttk.Style()
        style.configure("Smart.Treeview", rowheight=25)

        self.transaction_tree = ttk.Treeview(
            left_frame,
            columns=("date", "type", "description", "amount"),
            show="headings",
            height=15,
            yscrollcommand=tree_scroll.set,
            style="Smart.Treeview"
        )
        tree_scroll.config(command=self.transaction_tree.yview)

        # Configure headings with explicit alignment
        self.transaction_tree.heading("date", text="Date", anchor="center")
        self.transaction_tree.heading("type", text="Type", anchor="center")
        self.transaction_tree.heading("description", text="Description", anchor="w")
        self.transaction_tree.heading("amount", text="Amount", anchor="e")

        # Configure columns - Note: anchor only affects headers, not cell content in Treeview
        self.transaction_tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
        self.transaction_tree.column("type", width=100, anchor="center", stretch=False, minwidth=80)
        self.transaction_tree.column("description", width=350, anchor="w", stretch=True, minwidth=250)
        self.transaction_tree.column("amount", width=120, anchor="e", stretch=False, minwidth=100)

        self.transaction_tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        # Allow selecting transactions to remove - support both Mac and Windows/Linux
        self.transaction_tree.bind("<Button-3>", self._show_transaction_context_menu)  # Right-click (Windows/Linux)
        self.transaction_tree.bind("<Button-2>", self._show_transaction_context_menu)  # Middle-click (Mac)
        self.transaction_tree.bind("<Control-Button-1>", self._show_transaction_context_menu)  # Ctrl+Click (Mac)

        # Store transactions for current group
        self.current_group_transactions = []

        # Right: Categorization
        right_frame = ttk.LabelFrame(content_frame, text="Categorization", padding=15)
        right_frame.pack(side="right", fill="both", padx=(10, 0))

        # Category selection with white background and grouped categories
        ttk.Label(
            right_frame,
            text="Select Category:",
            font=(
                "TkDefaultFont",
                11,
                "bold")).pack(
            anchor="w",
            pady=(
                0,
                5))

        self.category_var = tk.StringVar()
        self.category_combo = ttk.Entry(
            right_frame,
            textvariable=self.category_var,
            width=28
        )
        self.category_combo.pack(fill="x", pady=(0, 20))

        # Bind events for category search and filtering
        self.category_combo.bind("<KeyRelease>", self._on_category_keypress)
        self.category_combo.bind("<Up>", self._on_category_arrow)
        self.category_combo.bind("<Down>", self._on_category_arrow)
        self.category_combo.bind("<Return>", self._on_category_enter)

        # Load grouped categories
        self.load_categories()

        # Create rule checkbox
        self.create_rule_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            right_frame,
            text="Create auto-rule for future imports",
            variable=self.create_rule_var,
            style="success.TCheckbutton"
        ).pack(anchor="w", pady=(0, 20))

        # Action buttons
        button_frame = ttk.Frame(right_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        ttk.Button(
            button_frame,
            text="✓ Apply & Next",
            command=self.apply_and_next,
            style="success.TButton",
            width=20
        ).pack(fill="x", pady=5)

        ttk.Button(
            button_frame,
            text="→ Skip Group",
            command=self.skip_group,
            style="secondary.TButton",
            width=20
        ).pack(fill="x", pady=5)

        ttk.Button(
            button_frame,
            text="✓ Apply All Remaining",
            command=self.apply_all_remaining,
            style="info.TButton",
            width=20
        ).pack(fill="x", pady=5)

        # Statistics at bottom
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill="x", pady=(20, 0))

        self.stats_label = ttk.Label(
            stats_frame,
            text="",
            font=("TkDefaultFont", 10)
        )
        self.stats_label.pack()

    def load_categories(self):
        """Load categories into cache for autocomplete"""
        self._build_grouped_category_cache()

    def _build_grouped_category_cache(self):
        """Build category cache grouped by type (Income, Expense, Balance Sheet)"""
        try:
            categories = self.category_model.get_all_categories()

            # Group categories into 3 main types
            income_cats = []        # Revenue/Income types
            expense_cats = []       # Expense types
            balance_sheet_cats = []  # Assets, Liabilities, Equity

            for cat in categories:
                if not cat or 'name' not in cat or cat['id'] == 1:  # Skip Uncategorized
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
            self._cached_categories_selectable = []  # Only selectable items (not headers)

            if income_cats:
                self._cached_categories_flat.append("── Income ──")
                for cat in income_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            if expense_cats:
                self._cached_categories_flat.append("── Expense ──")
                for cat in expense_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            if balance_sheet_cats:
                self._cached_categories_flat.append("── Balance Sheet ──")
                for cat in balance_sheet_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            # Store category mapping for quick lookup (all categories)
            self.category_map = {cat['name']: cat['id'] for cat in categories}

            # Fallback if no categories
            if not self._cached_categories_flat:
                self._cached_categories_flat = []
                self._cached_categories_selectable = []

        except Exception as e:
            print(f"Error building category cache: {e}")
            self._cached_categories_flat = []
            self._cached_categories_selectable = []
            self._cached_categories_grouped = {}
            self.category_map = {}

    def load_current_group(self):
        """Load the current similarity group"""
        if self.current_group_index >= len(self.groups):
            # All groups processed
            self.show_completion_summary()
            return

        group = self.groups[self.current_group_index]

        # Update progress
        self.progress_label.config(
            text=f"Group {self.current_group_index + 1} of {len(self.groups)}"
        )

        # Reset category selection for new group
        self.category_var.set("")
        self.hide_autocomplete()

        # Focus the combobox for immediate typing
        self.after(100, lambda: self.category_combo.focus_set())

        # Clear transaction tree
        for item in self.transaction_tree.get_children():
            self.transaction_tree.delete(item)

        # Reset current group transactions
        self.current_group_transactions = []

        # Add representative transaction
        rep = group.representative
        transaction_type = self._determine_transaction_type(rep)
        # Format amount with padding for right-alignment (Treeview doesn't support cell alignment)
        amount = float(rep.get('amount', 0))
        amount_str = f"${amount:,.2f}".rjust(12)  # Right-pad to 12 characters

        item_id = self.transaction_tree.insert(
            "",
            "end",
            values=(
                rep.get('date', ''),
                transaction_type,
                "  " + rep.get('description', ''),  # Left-pad description for left alignment
                amount_str
            ),
            tags=("representative",)
        )
        self.current_group_transactions.append({
            'item_id': item_id,
            'transaction': rep,
            'is_representative': True
        })

        # Add similar transactions
        for t in group.similar_transactions:
            transaction_type = self._determine_transaction_type(t)
            # Format amount with padding for right-alignment
            amount = float(t.get('amount', 0))
            amount_str = f"${amount:,.2f}".rjust(12)  # Right-pad to 12 characters

            item_id = self.transaction_tree.insert(
                "",
                "end",
                values=(
                    t.get('date', ''),
                    transaction_type,
                    "  " + t.get('description', ''),  # Left-pad description for left alignment
                    amount_str
                )
            )
            self.current_group_transactions.append({
                'item_id': item_id,
                'transaction': t,
                'is_representative': False
            })

        # Highlight representative
        self.transaction_tree.tag_configure("representative", background="#e8f5e9")

        # Update stats
        total_transactions = len(self.current_group_transactions)
        self.stats_label.config(
            text=f"Applied: {self.applied_count} groups | Skipped: {self.skipped_count} | "
                 f"This group: {total_transactions} transactions"
        )

    def _determine_transaction_type(self, transaction):
        """Determine if transaction is Income or Expense"""
        # Check if transaction has type field
        trans_type = transaction.get('type', '').lower()
        if trans_type in ('income', 'revenue', 'deposit'):
            return "Income"
        elif trans_type in ('expense', 'payment', 'withdrawal'):
            return "Expense"

        # Fallback: check amount (negative = expense, positive = income)
        amount = float(transaction.get('amount', 0))
        if amount < 0:
            return "Expense"
        else:
            return "Income"

    def _on_category_keypress(self, event):
        """Handle keyboard input for category search/filter"""
        self.autocomplete_keypress(event, self.category_combo, self._filter_categories_by_text)

    def _filter_categories_by_text(self):
        """Filter categories based on current text using fuzzy matching"""
        try:
            typed_text = self.category_combo.get()
        except Exception:
            typed_text = self.category_var.get()
        self.filter_and_show(typed_text, self._cached_categories_selectable,
                             self.category_combo, self.category_var)

    def _on_category_arrow(self, event):
        """Handle arrow key navigation in category autocomplete popup"""
        return self.autocomplete_arrow(event, self.category_combo, self.category_var)

    def _on_category_enter(self, event):
        """Handle Enter key in category editor"""
        return self.autocomplete_enter(event, self._cached_categories_selectable,
                                       self.category_combo, self.category_var)

    def _show_transaction_context_menu(self, event):
        """Show context menu for removing transactions from group"""
        try:
            # Get selected item
            item = self.transaction_tree.identify_row(event.y)
            if not item:
                return

            # Select the item
            self.transaction_tree.selection_set(item)

            # Check if it's the representative (can't remove)
            item_data = next((t for t in self.current_group_transactions if t['item_id'] == item), None)
            if not item_data:
                return

            # Create context menu
            context_menu = tk.Menu(self, tearoff=0)

            if item_data['is_representative']:
                context_menu.add_command(
                    label="Cannot remove representative transaction",
                    state="disabled"
                )
            else:
                context_menu.add_command(
                    label="Remove from group",
                    command=lambda: self._remove_transaction_from_group(item)
                )

            context_menu.post(event.x_root, event.y_root)

        except Exception as e:
            print(f"Error showing context menu: {e}")

    def _remove_transaction_from_group(self, item_id):
        """Remove a transaction from the current group"""
        try:
            # Find and remove from current_group_transactions
            self.current_group_transactions = [
                t for t in self.current_group_transactions if t['item_id'] != item_id
            ]

            # Remove from tree
            self.transaction_tree.delete(item_id)

            # Update stats
            total_transactions = len(self.current_group_transactions)
            self.stats_label.config(
                text=f"Applied: {self.applied_count} groups | Skipped: {self.skipped_count} | "
                     f"This group: {total_transactions} transactions"
            )

        except Exception as e:
            print(f"Error removing transaction: {e}")
            messagebox.showerror("Error", f"Failed to remove transaction: {str(e)}")

    def apply_and_next(self):
        """Apply category to current group and move to next"""
        category_name = self.category_var.get()
        if not category_name:
            messagebox.showwarning("No Category", "Please select a category first.")
            return

        # Don't allow selecting header lines
        if category_name.startswith("──"):
            messagebox.showwarning("Invalid Selection", "Please select a category, not a header.")
            return

        category_id = self.category_map.get(category_name)
        if not category_id:
            messagebox.showerror("Error", "Invalid category selected.")
            return

        # Apply category to all transactions currently in the group (after any removals)
        transaction_ids = [t['transaction']['id'] for t in self.current_group_transactions]

        # Update transactions
        for tid in transaction_ids:
            self.transaction_manager.update_transaction_category(tid, category_id)

        # Create rule if requested (use original group representative)
        if self.create_rule_var.get():
            group = self.groups[self.current_group_index]
            self.create_categorization_rule(group, category_id)

        self.applied_count += 1

        # Move to next group
        self.current_group_index += 1
        self.load_current_group()

    def skip_group(self):
        """Skip current group"""
        self.skipped_count += 1
        self.current_group_index += 1
        self.load_current_group()

    def apply_all_remaining(self):
        """Apply selected category to all remaining groups"""
        category_name = self.category_var.get()
        if not category_name:
            messagebox.showwarning("No Category", "Please select a category first.")
            return

        remaining = len(self.groups) - self.current_group_index
        response = messagebox.askyesno(
            "Apply to All",
            f"Apply '{category_name}' to all {remaining} remaining groups?\n\n"
            "This will categorize all similar transactions at once."
        )

        if not response:
            return

        category_id = self.category_map.get(category_name)

        # Apply to all remaining groups
        while self.current_group_index < len(self.groups):
            group = self.groups[self.current_group_index]
            transaction_ids = [group.representative['id']] + [t['id'] for t in group.similar_transactions]

            for tid in transaction_ids:
                self.transaction_manager.update_transaction_category(tid, category_id)

            if self.create_rule_var.get():
                self.create_categorization_rule(group, category_id)

            self.applied_count += 1
            self.current_group_index += 1

        self.load_current_group()

    def create_categorization_rule(self, group, category_id):
        """Create auto-categorization rule from group pattern"""
        try:
            # Extract pattern from representative transaction
            description = group.representative.get('description', '')

            # Simple pattern: use first 20 characters or first word
            pattern = description[:20].strip() if len(description) > 20 else description.strip()

            # Create rule using transaction manager
            # Note: You may need to add this method to TransactionManager or use a RuleManager
            print(f"Creating rule: '{pattern}' -> Category {category_id}")
            # TODO: Implement rule creation

        except Exception as e:
            print(f"Error creating rule: {e}")

    def show_completion_summary(self):
        """Show summary when all groups are processed"""
        total_processed = self.applied_count + self.skipped_count

        messagebox.showinfo(
            "Smart Categorization Complete",
            f"Finished processing {total_processed} groups!\n\n"
            f"✓ Applied: {self.applied_count} groups\n"
            f"→ Skipped: {self.skipped_count} groups\n\n"
            "Transactions have been updated."
        )

        # Refresh parent view and close
        if self.refresh_callback:
            self.refresh_callback()
        self.close_frame()

    def close_frame(self):
        """Close the frame and return to company view"""
        if self.close_callback:
            self.close_callback()
