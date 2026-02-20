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
from model.category import Category
from model.transaction import TransactionManager


class SmartCategorizationFrame(ResponsiveFrame):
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

        # Use tkinter Combobox for white background (ttkbootstrap doesn't support bg color)
        from tkinter import ttk as tk_ttk

        self.category_var = tk.StringVar()
        self.category_combo = tk_ttk.Combobox(
            right_frame,
            textvariable=self.category_var,
            state="normal",  # Allow typing for search
            width=28
        )
        self.category_combo.pack(fill="x", pady=(0, 20))

        # Force white background on combobox entry and dropdown
        try:
            # Configure the combobox style for white background
            combo_style = ttk.Style()
            combo_style.map('TCombobox',
                            fieldbackground=[('readonly', 'white'), ('!readonly', 'white')],
                            background=[('readonly', 'white'), ('!readonly', 'white')],
                            foreground=[('readonly', 'black'), ('!readonly', 'black')]
                            )

            # Access the dropdown listbox and set white background
            self.category_combo.option_add('*TCombobox*Listbox.background', 'white')
            self.category_combo.option_add('*TCombobox*Listbox.foreground', 'black')
            self.category_combo.option_add('*TCombobox*Listbox.selectBackground', '#0078d7')
            self.category_combo.option_add('*TCombobox*Listbox.selectForeground', 'white')

            # Force update
            self.update_idletasks()
        except Exception as e:
            print(f"Warning: Could not set combobox colors: {e}")

        # Bind events for category search and filtering
        self.category_combo.bind("<KeyRelease>", self._on_category_keypress)
        self.category_combo.bind("<Up>", self._on_category_arrow)
        self.category_combo.bind("<Down>", self._on_category_arrow)
        self.category_combo.bind("<Return>", self._on_category_enter)

        # Load grouped categories
        self.load_categories()

        # Apply white background to dropdown after loading (must be done after pack)
        self.after(100, self._configure_combobox_colors)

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
        """Load categories into combobox with grouping"""
        self._build_grouped_category_cache()

        # Set values to flat list with headers
        self.category_combo['values'] = self._cached_categories_flat

    def _configure_combobox_colors(self):
        """Configure combobox dropdown listbox to have white background"""
        try:
            # Get the popdown listbox widget
            # The combobox creates a toplevel with a listbox inside
            popdown = self.category_combo.tk.eval(f'ttk::combobox::PopdownWindow {self.category_combo}')
            if popdown:
                # Configure the listbox inside the popdown
                listbox = f'{popdown}.f.l'
                self.category_combo.tk.call(listbox, 'configure',
                                            '-background', 'white',
                                            '-foreground', 'black',
                                            '-selectbackground', '#0078d7',
                                            '-selectforeground', 'white'
                                            )
        except Exception as e:
            # Fallback: try to access children directly
            try:
                for child in self.category_combo.winfo_children():
                    if 'Listbox' in str(child):
                        child.configure(
                            background='white',
                            foreground='black',
                            selectbackground='#0078d7',
                            selectforeground='white'
                        )
            except Exception as e2:
                print(f"Could not configure combobox colors: {e}, {e2}")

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
        self.category_combo['values'] = self._cached_categories_flat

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
        try:
            # Ignore special keys
            if event.keysym in ('Return', 'Escape', 'Up', 'Down', 'Left', 'Right', 'Tab',
                                'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
                return

            # For BackSpace/Delete, the widget text is updated only after the key is fully
            # processed, so defer capture to ensure we read the post-deletion text.
            if event.keysym in ('BackSpace', 'Delete'):
                def _capture_and_filter():
                    try:
                        t = self.category_combo.get()
                        cp = self.category_combo.index(tk.INSERT)
                    except Exception:
                        t = self.category_var.get()
                        cp = len(t)
                    self._last_typed_category_text = t
                    self._last_typed_cursor_pos = cp
                    self._filter_categories_by_text()
                self.after(10, _capture_and_filter)
                return

            # For all other printable keys, capture the widget text immediately
            # BEFORE the after() delay so the dropdown cannot overwrite _last_typed_category_text.
            # At KeyRelease time the new character is already in the widget.
            try:
                typed = self.category_combo.get()
                cursor_pos = self.category_combo.index(tk.INSERT)
            except Exception:
                typed = self.category_var.get()
                cursor_pos = len(typed)

            self._last_typed_category_text = typed
            self._last_typed_cursor_pos = cursor_pos
            self.after(10, self._filter_categories_by_text)

        except Exception as e:
            print(f"Error in category keypress: {e}")

    def _filter_categories_by_text(self):
        """Filter categories based on current text in combobox using fuzzy matching"""
        try:
            # Always use the tracked typed text — never call widget.get() here because
            # the dropdown may have replaced the entry field with a highlighted item name.
            raw_typed = getattr(self, '_last_typed_category_text', '')
            typed_text = raw_typed.strip().lower()
            cursor_pos = getattr(self, '_last_typed_cursor_pos', None)

            if not typed_text:
                # Reset to full list with headers
                self.category_combo['values'] = self._cached_categories_flat
                # Restore empty typed text so the entry stays blank
                try:
                    if self.category_combo.winfo_exists():
                        self.category_combo.set(raw_typed)
                except Exception:
                    pass
                return

            # Use fuzzy matching with scoring
            scored_matches = []

            for cat in self._cached_categories_selectable:
                score = self._fuzzy_match_score(typed_text, cat.lower())
                if score > 0:
                    scored_matches.append((cat, score))

            # Sort by score (highest first)
            scored_matches.sort(key=lambda x: x[1], reverse=True)

            # Extract just the category names
            filtered = [cat for cat, score in scored_matches]

            # Update combobox values (no headers when filtering)
            self.category_combo['values'] = filtered if filtered else ["No matches"]

            # Always restore the user's actual typed text and cursor position
            # after updating values, because setting ['values'] can reset the entry.
            try:
                if self.category_combo.winfo_exists():
                    self.category_combo.set(raw_typed)
                    self.category_combo.icursor(cursor_pos if cursor_pos is not None else len(raw_typed))
            except Exception:
                pass

        except Exception as e:
            print(f"Error filtering categories: {e}")

    def _fuzzy_match_score(self, query: str, target: str) -> int:
        """
        Calculate fuzzy match score between query and target string.
        Higher score = better match.
        """
        if not query or not target:
            return 0

        # Exact match
        if query == target:
            return 1000

        # Starts with query (prefix match)
        if target.startswith(query):
            return 500 + len(query) * 10

        # Contains query as substring
        if query in target:
            pos = target.index(query)
            # Earlier position = higher score
            return 300 + (100 - min(pos, 100))

        # Fuzzy matching: check if all characters appear in order
        query_idx = 0
        target_idx = 0
        consecutive_bonus = 0
        last_match_idx = -2
        word_boundary_bonus = 0

        while query_idx < len(query) and target_idx < len(target):
            if query[query_idx] == target[target_idx]:
                # Check for word boundary (start of word)
                if target_idx == 0 or target[target_idx - 1] in ' -_':
                    word_boundary_bonus += 20

                # Consecutive character bonus
                if target_idx == last_match_idx + 1:
                    consecutive_bonus += 15

                last_match_idx = target_idx
                query_idx += 1
            target_idx += 1

        # All query characters found in order
        if query_idx == len(query):
            base_score = 100
            length_bonus = max(0, 50 - (len(target) - len(query)))
            return base_score + consecutive_bonus + word_boundary_bonus + length_bonus

        return 0

    def _on_category_arrow(self, event):
        """Handle arrow key navigation in category dropdown"""
        try:
            current = self.category_var.get()
            values = list(self.category_combo['values'])

            if not values:
                return

            # Find current index
            try:
                current_idx = values.index(current)
            except ValueError:
                current_idx = -1

            # Calculate new index
            if event.keysym == 'Down':
                new_idx = current_idx + 1
                # Skip header lines
                while new_idx < len(values) and values[new_idx].startswith("──"):
                    new_idx += 1
                if new_idx >= len(values):
                    new_idx = 0
                    while new_idx < len(values) and values[new_idx].startswith("──"):
                        new_idx += 1
            else:  # Up
                new_idx = current_idx - 1
                # Skip header lines
                while new_idx >= 0 and values[new_idx].startswith("──"):
                    new_idx -= 1
                if new_idx < 0:
                    new_idx = len(values) - 1
                    while new_idx >= 0 and values[new_idx].startswith("──"):
                        new_idx -= 1

            if 0 <= new_idx < len(values) and not values[new_idx].startswith("──"):
                self.category_var.set(values[new_idx])

            return "break"  # Prevent default behavior

        except Exception as e:
            print(f"Error in category arrow navigation: {e}")

    def _on_category_enter(self, event):
        """Handle Enter key in category dropdown"""
        try:
            selected = self.category_var.get().strip()

            # Don't allow selecting header lines
            if selected.startswith("──"):
                return "break"

            # If text was typed, try to find the best matching category
            if selected and selected not in self._cached_categories_selectable:
                typed_lower = selected.lower()

                # First try prefix match (starts with)
                best_match = None
                for cat in self._cached_categories_selectable:
                    if cat.lower().startswith(typed_lower):
                        best_match = cat
                        break

                # If no prefix match, try contains match
                if not best_match:
                    for cat in self._cached_categories_selectable:
                        if typed_lower in cat.lower():
                            best_match = cat
                            break

                if best_match:
                    self.category_var.set(best_match)

            return "break"

        except Exception as e:
            print(f"Error in category enter: {e}")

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
