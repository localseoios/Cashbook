"""
Smart Categorization Frame
Shows all similarity groups and allows user to categorize them
Opens as a proper frame like Import, Dashboard, etc.
"""
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame
from utils.responsive_utils import ResponsiveFrame
from utils.autocomplete_mixin import CategoryAutocompleteMixin
from utils.treeview_grid import apply_grid_style
from model.category import Category
from model.transaction import TransactionManager
import logging
logger = logging.getLogger(__name__)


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

        from utils.currency_utils import get_currency_symbol
        self.currency_symbol = get_currency_symbol(db_path)

        # Load models
        self.category_model = Category(db_path)
        self.transaction_manager = TransactionManager(db_path)

        # Track current group index
        self.current_group_index = 0
        self.applied_count = 0
        self.skipped_count = 0

        # Create UI — any unhandled error here surfaces clearly in exe
        try:
            self.create_widgets()
            self.load_current_group()
        except Exception as e:
            logger.error(f"SmartCategorizationFrame init failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise

    def create_widgets(self):
        """Create the frame UI"""
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(
            header_frame,
            text="Smart Categorization",
            font=("TkDefaultFont", 20, "bold")
        ).pack(side="left")

        # Close button
        ttk.Button(
            header_frame,
            text="Close",
            command=self.close_frame,
            style="danger.TButton"
        ).pack(side="right")

        # Progress info - a bar alongside the "Group X of Y" text, matching
        # the visual step-through-progress convention the import screen
        # and duplicate-review dialog already use elsewhere in the app.
        self.progress_bar = ttk.Progressbar(
            header_frame, mode="determinate", length=150, bootstyle="success"
        )
        self.progress_bar.pack(side="right", padx=(0, 10))

        self.progress_label = ttk.Label(
            header_frame,
            text="",
            font=("TkDefaultFont", 12)
        )
        self.progress_label.pack(side="right", padx=(20, 10))

        # Content area
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)

        # Left: Transaction details
        left_frame = ttk.LabelFrame(content_frame, text="Similar Transactions")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10), ipadx=15, ipady=15)

        # Transaction list with Type column
        tree_scroll = ttk.Scrollbar(left_frame, orient="vertical")

        # Grid-style borders (matches the reference implementation already
        # used by company_frame.py's ledger) instead of a bare rowheight
        # with no border.
        try:
            apply_grid_style("Smart.Treeview", row_height=25)
            tree_style = "Smart.Treeview"
        except Exception as e:
            logger.debug(f"Suppressed: {e}")
            tree_style = "Treeview"

        # height is set dynamically per-group in load_current_group() to
        # match the actual transaction count (min 3, max 15) - a fixed
        # height=15 here would always reserve room for 15 rows even when
        # a group only has 2 or 3, producing a large dead area below them.
        self.transaction_tree = ttk.Treeview(
            left_frame,
            columns=("date", "type", "description", "amount"),
            show="headings",
            height=15,
            yscrollcommand=tree_scroll.set,
            style=tree_style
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

        # Alternating row colors
        self.transaction_tree.tag_configure("oddrow", background="#f9f9f9")
        self.transaction_tree.tag_configure("evenrow", background="#ffffff")

        self.transaction_tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        # Allow selecting transactions to remove - support both Mac and Windows/Linux
        self.transaction_tree.bind("<Button-3>", self._show_transaction_context_menu)  # Right-click (Windows/Linux)
        self.transaction_tree.bind("<Button-2>", self._show_transaction_context_menu)  # Middle-click (Mac)
        self.transaction_tree.bind("<Control-Button-1>", self._show_transaction_context_menu)  # Ctrl+Click (Mac)
        self.transaction_tree.bind("<Shift-F10>", self._show_transaction_context_menu_keyboard)
        self.transaction_tree.bind("<Menu>", self._show_transaction_context_menu_keyboard)

        # Store transactions for current group
        self.current_group_transactions = []

        # Right: Categorization (scrollable for small screens)
        right_frame = ttk.LabelFrame(content_frame, text="Categorization")
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0), ipadx=15, ipady=15)

        right_scrolled = ScrolledFrame(right_frame, autohide=True)
        right_scrolled.pack(fill="both", expand=True)

        # Category selection with white background and grouped categories
        ttk.Label(
            right_scrolled,
            text="Select Category:",
            font=(
                "TkDefaultFont",
                11,
                "bold")).pack(
            anchor="w",
            pady=(
                0,
                5))

        # Search icon beside the field, matching the app's one existing
        # convention for "this is an interactive search field" (e.g.
        # client_management_frame.py's search box) - there is no
        # border/bootstyle precedent anywhere in this codebase for
        # signaling that on the field itself.
        category_entry_frame = ttk.Frame(right_scrolled)
        category_entry_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(category_entry_frame, text="🔍", font=("TkDefaultFont", 11)
                  ).pack(side="left", padx=(0, 5))

        self.category_var = tk.StringVar()
        self.category_combo = ttk.Entry(
            category_entry_frame,
            textvariable=self.category_var,
            width=28
        )
        self.category_combo.pack(side="left", fill="x", expand=True)

        self._setup_category_placeholder()

        # Bind events for category search and filtering
        self.category_combo.bind("<KeyRelease>", self._on_category_keypress)
        self.category_combo.bind("<Up>", self._on_category_arrow)
        self.category_combo.bind("<Down>", self._on_category_arrow)
        self.category_combo.bind("<Return>", self._on_category_enter)
        self.category_combo.bind("<Escape>", lambda e: self._on_escape())

        # Load grouped categories
        self.load_categories()

        # Create rule checkbox
        self.create_rule_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            right_scrolled,
            text="Create auto-rule for future imports",
            variable=self.create_rule_var,
            style="success.TCheckbutton"
        ).pack(anchor="w", pady=(0, 20))

        # Action buttons. width= is dropped - fill="x" already stretches
        # every button to the container width, making a fixed character
        # width redundant/dead configuration.
        #
        # "Apply & Next"/"Skip Group" (single-group actions, used on
        # nearly every group) are grouped together; "Apply All Remaining"
        # (recategorizes every remaining group at once) gets a divider and
        # an outline style so it doesn't carry the same visual weight as
        # the two routine actions above it, even though it already has its
        # own confirmation dialog.
        button_frame = ttk.Frame(right_scrolled)
        button_frame.pack(fill="x", pady=(10, 0))

        ttk.Button(
            button_frame,
            text="Apply & Next",
            command=self.apply_and_next,
            style="success.TButton",
        ).pack(fill="x", pady=5)

        ttk.Button(
            button_frame,
            text="Skip Group",
            command=self.skip_group,
            style="secondary.TButton",
        ).pack(fill="x", pady=5)

        ttk.Separator(button_frame, orient="horizontal").pack(fill="x", pady=(10, 10))

        ttk.Button(
            button_frame,
            text="Apply All Remaining",
            command=self.apply_all_remaining,
            style="info.Outline.TButton",
        ).pack(fill="x", pady=5)

        # Mixed income/expense warning - a bordered accent card (left
        # color bar + icon + message), matching the visual language
        # view/components/notification_system.py's ToastNotification
        # already establishes for warnings elsewhere in this app, instead
        # of a bare label with no visual weight. Shown/hidden per-group in
        # load_current_group() via pack/pack_forget (not just clearing
        # the text), since an empty label inside a bordered box would
        # still show as an empty box.
        self.mixed_type_warning_frame = tk.Frame(
            button_frame, bg="#fff3e0", highlightbackground="#e65100",
            highlightthickness=1, bd=0
        )
        tk.Frame(self.mixed_type_warning_frame, bg="#e65100", width=4
                 ).pack(side="left", fill="y")
        tk.Label(
            self.mixed_type_warning_frame, text="⚠", bg="#fff3e0",
            fg="#e65100", font=("TkDefaultFont", 16, "bold")
        ).pack(side="left", padx=(8, 6), pady=6)
        self.mixed_type_warning_var = tk.StringVar(value="")
        tk.Label(
            self.mixed_type_warning_frame, textvariable=self.mixed_type_warning_var,
            bg="#fff3e0", fg="#7a3b00", font=("TkDefaultFont", 9),
            wraplength=190, justify="left", anchor="w"
        ).pack(side="left", fill="both", expand=True, pady=6, padx=(0, 8))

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
            (self._cached_categories_flat,
             self._cached_categories_selectable,
             self._cached_categories_grouped) = self.build_grouped_category_cache(
                categories, skip_uncategorized=True)
            self.category_map = {cat['name']: cat['id'] for cat in categories}
        except Exception as e:
            logger.error(f"Error building category cache: {e}")
            self._cached_categories_flat = []
            self._cached_categories_selectable = []
            self._cached_categories_grouped = {}
            self.category_map = {}

    def _setup_category_placeholder(self):
        """Build the "Type to search categories..." hint overlay.

        This is a plain ttk.Entry (unlike company_frame.py's inline
        editor, which uses a real Combobox with a native dropdown arrow),
        so nothing on the field itself signals it drives a fuzzy-search
        popup. Shown as a separate overlaid label (not put into
        category_var itself, which would corrupt the real "is a category
        selected" checks elsewhere) whenever the field is empty, hidden
        the instant it isn't.
        """
        self._category_placeholder = ttk.Label(
            self.category_combo, text="Type to search categories...",
            font=("TkDefaultFont", 10), foreground="#999999", background="white",
            padding=(6, 0)
        )
        # Cover the entry's full area (not just a left-anchored strip) so
        # none of the entry's own border/focus-ring peeks out from behind
        # the placeholder on one side but not the other - a partial
        # overlay is what made this look visually broken instead of like
        # native placeholder text. Internal left padding is handled by the
        # label's own `padding`, not a guessed x-offset into the entry.
        self._category_placeholder.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        # The label sits on top of the entry - forward clicks through to
        # it so clicking the placeholder text still focuses the field.
        self._category_placeholder.bind("<Button-1>", lambda e: self.category_combo.focus_set())

        def _sync_category_placeholder(*_args):
            if self.category_var.get():
                self._category_placeholder.place_forget()
            else:
                self._category_placeholder.place(x=0, y=0, relwidth=1.0, relheight=1.0)

        # Content-driven only (not tied to focus) - load_current_group()
        # auto-focuses this field on every new group via _restore_focus(),
        # so a focus-hides-placeholder rule would mean it almost never
        # shows at all.
        self.category_var.trace_add("write", _sync_category_placeholder)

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
        total_groups = len(self.groups)
        self.progress_bar.configure(maximum=max(total_groups, 1))
        self.progress_bar['value'] = self.current_group_index

        # Reset category selection and autocomplete state for new group
        self.category_var.set("")
        self.hide_autocomplete()
        # Reset internal autocomplete state so it doesn't interfere
        self._ac_entry = None
        self._ac_arrow_original = None

        # Re-focus category entry — use after() to let tkinter finish layout
        def _restore_focus():
            try:
                if self.winfo_exists() and self.category_combo.winfo_exists():
                    self.category_combo.focus_set()
                    self.category_combo.icursor("end")
            except Exception as e:
                logger.debug(f"Suppressed: {e}")
        self.after(150, _restore_focus)

        # Clear transaction tree
        for item in self.transaction_tree.get_children():
            self.transaction_tree.delete(item)

        # Size the tree to the actual number of transactions in this group
        # (min 3 so tiny groups don't look cramped, max 15 to cap the
        # dialog's height) instead of always reserving room for 15 rows -
        # a 3-transaction group used to leave a large dead area below the
        # real rows with no visual distinction from "still loading."
        row_count = max(3, min(group.get_total_count(), 15))
        self.transaction_tree.configure(height=row_count)

        # Reset current group transactions
        self.current_group_transactions = []

        # Add representative transaction
        rep = group.representative
        transaction_type = self._determine_transaction_type(rep)
        # Format amount with padding for right-alignment (Treeview doesn't support cell alignment)
        try:
            amount = float(rep.get('amount', 0))
        except (ValueError, TypeError):
            amount = 0.0
        amount_str = f"{self.currency_symbol}{amount:,.2f}".rjust(12)  # Right-pad to 12 characters

        item_id = self.transaction_tree.insert(
            "",
            "end",
            values=(
                rep.get('date', ''),
                transaction_type,
                "  " + rep.get('description', ''),  # Left-pad description for left alignment
                amount_str
            ),
            tags=("evenrow", "representative",)
        )
        self.current_group_transactions.append({
            'item_id': item_id,
            'transaction': rep,
            'is_representative': True
        })

        # Add similar transactions
        for si, t in enumerate(group.similar_transactions):
            transaction_type = self._determine_transaction_type(t)
            # Format amount with padding for right-alignment
            try:
                amount = float(t.get('amount', 0))
            except (ValueError, TypeError):
                amount = 0.0
            amount_str = f"{self.currency_symbol}{amount:,.2f}".rjust(12)  # Right-pad to 12 characters

            row_tag = "evenrow" if (si + 1) % 2 == 0 else "oddrow"
            item_id = self.transaction_tree.insert(
                "",
                "end",
                values=(
                    t.get('date', ''),
                    transaction_type,
                    "  " + t.get('description', ''),  # Left-pad description for left alignment
                    amount_str
                ),
                tags=(row_tag,)
            )
            self.current_group_transactions.append({
                'item_id': item_id,
                'transaction': t,
                'is_representative': False
            })

        # Warn if this group mixes Income and Expense transactions -
        # grouping is purely description-based (see similarity_engine.py),
        # so two transactions can end up grouped together despite being
        # opposite types (e.g. a charge and its refund sharing
        # near-identical description text). Applying one category to the
        # whole group in that case miscategorizes whichever type doesn't
        # match - non-blocking, Skip Group is the existing way around it.
        group_types = {self._determine_transaction_type(e['transaction'])
                       for e in self.current_group_transactions}
        if len(group_types) > 1:
            self.mixed_type_warning_var.set("This group mixes Income and Expense transactions")
            self.mixed_type_warning_frame.pack(fill="x", pady=(10, 0))
        else:
            self.mixed_type_warning_frame.pack_forget()

        # Highlight representative
        self.transaction_tree.tag_configure("representative", background="#e8f5e9")

        # Show/hide empty state
        if not self.transaction_tree.get_children():
            if not hasattr(self, '_empty_label') or not self._empty_label:
                self._empty_label = ttk.Label(
                    self.transaction_tree.master,
                    text="No suggestions",
                    font=("", 11),
                    foreground="gray"
                )
            self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if hasattr(self, '_empty_label') and self._empty_label:
                self._empty_label.place_forget()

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
        try:
            amount = float(transaction.get('amount', 0))
        except (ValueError, TypeError):
            amount = 0.0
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
        except Exception as e:
            logger.debug(f"Suppressed: {e}")
            typed_text = self.category_var.get()
        self.filter_and_show(typed_text, self._cached_categories_selectable,
                             self.category_combo, self.category_var)

    def _on_category_arrow(self, event):
        """Handle arrow key navigation in category autocomplete popup"""
        return self.autocomplete_arrow(event, self.category_combo, self.category_var)

    def _on_category_enter(self, event):
        """Handle Enter key — select from autocomplete, then apply & next."""
        # First let autocomplete handle popup selection / fuzzy match
        self.autocomplete_enter(event, self._cached_categories_selectable,
                                self.category_combo, self.category_var)
        # If a valid category is now selected, auto-trigger Apply & Next
        category_name = self.category_var.get().strip()
        if category_name and not category_name.startswith("──"):
            category_id = self.category_map.get(category_name)
            if category_id:
                self.after(50, self.apply_and_next)
        return "break"

    def _on_escape(self):
        """Escape key — dismiss autocomplete popup if open, otherwise skip group."""
        try:
            if hasattr(self, '_ac_popup') and self._ac_popup and self._ac_popup.winfo_exists():
                self.hide_autocomplete()
                return
        except (tk.TclError, Exception):
            pass
        self.skip_group()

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

            # Destroy previous context menu if it exists
            if hasattr(self, '_context_menu') and self._context_menu:
                self._context_menu.destroy()
            self._context_menu = tk.Menu(self, tearoff=0)
            context_menu = self._context_menu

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

            # Clamp to screen bounds
            x, y = event.x_root, event.y_root
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            menu_w, menu_h = 200, 200
            if x + menu_w > screen_w:
                x = screen_w - menu_w
            if y + menu_h > screen_h:
                y = screen_h - menu_h
            context_menu.tk_popup(x, y)

        except Exception as e:
            logger.error(f"Error showing context menu: {e}")

    def _show_transaction_context_menu_keyboard(self, event=None):
        """Show transaction context menu via keyboard (Shift+F10 / Menu key)."""
        try:
            selection = self.transaction_tree.selection()
            if not selection:
                return "break"

            item = selection[0]
            self.transaction_tree.focus(item)

            item_data = next((t for t in self.current_group_transactions if t['item_id'] == item), None)
            if not item_data:
                return "break"

            if hasattr(self, '_context_menu') and self._context_menu:
                self._context_menu.destroy()
            self._context_menu = tk.Menu(self, tearoff=0)
            context_menu = self._context_menu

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

            bbox = self.transaction_tree.bbox(item)
            if bbox:
                x = self.transaction_tree.winfo_rootx() + bbox[0] + bbox[2] // 2
                y = self.transaction_tree.winfo_rooty() + bbox[1] + bbox[3]
            else:
                x = self.transaction_tree.winfo_rootx() + 40
                y = self.transaction_tree.winfo_rooty() + 40

            # Clamp to screen bounds
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            menu_w, menu_h = 200, 200
            if x + menu_w > screen_w:
                x = screen_w - menu_w
            if y + menu_h > screen_h:
                y = screen_h - menu_h
            context_menu.tk_popup(x, y)
        except Exception as e:
            logger.error(f"Error showing context menu via keyboard: {e}")
        return "break"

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
            logger.error(f"Error removing transaction: {e}")
            messagebox.showerror("Error", "Could not remove transaction. Please try again.")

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
        transaction_ids = [t['transaction'].get('id') for t in self.current_group_transactions if t['transaction'].get('id') is not None]

        try:
            # Update transactions
            for tid in transaction_ids:
                self.transaction_manager.update_transaction_category(tid, category_id)

            # Create rule if requested (use original group representative)
            if self.create_rule_var.get():
                group = self.groups[self.current_group_index]
                self.create_categorization_rule(group, category_id)
        except Exception as e:
            logger.error(f"Error applying category: {e}")
            messagebox.showerror("Error", f"Could not apply category: {e}")
            # Don't advance - restore focus so the user can retry
            self.category_combo.focus_set()
            self.category_combo.icursor("end")
            return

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
        if not category_id:
            messagebox.showerror("Error", "Invalid category selected.")
            return

        # Apply to all remaining groups
        try:
            while self.current_group_index < len(self.groups):
                group = self.groups[self.current_group_index]
                transaction_ids = group.get_transaction_ids()

                for tid in transaction_ids:
                    if tid is not None:
                        self.transaction_manager.update_transaction_category(tid, category_id)

                if self.create_rule_var.get():
                    self.create_categorization_rule(group, category_id)

                self.applied_count += 1
                self.current_group_index += 1
        except Exception as e:
            logger.error(f"Error applying category to all remaining groups: {e}")
            messagebox.showerror(
                "Error",
                f"Could not apply category to all remaining groups: {e}\n\n"
                "Some groups may have already been updated before this error occurred."
            )

        # Always refresh - restores focus even if the loop above failed partway
        self.load_current_group()

    def create_categorization_rule(self, group, category_id):
        """Create auto-categorization rule from group pattern"""
        try:
            from model.rules_engine import RulesEngine
            rules_engine = RulesEngine(self.db_path)

            # Extract pattern from representative transaction
            description = group.representative.get('description', '').strip()
            if not description:
                return

            # Use the full description as pattern for exact matching
            # Trim to 50 chars max for readability
            pattern = description[:50].strip() if len(description) > 50 else description

            rule_name = f"Auto: {pattern[:30]}"

            # Check if a similar rule already exists
            existing_rules = rules_engine.get_all_rules()
            pattern_lower = pattern.lower()
            for rule in existing_rules:
                if rule['pattern'].lower() == pattern_lower:
                    logger.info(f"Rule already exists for pattern: '{pattern}'")
                    return

            rules_engine.add_rule(
                name=rule_name,
                pattern=pattern,
                category_id=category_id,
                is_regex=False,
                is_case_sensitive=False,
                priority=5
            )
            logger.info(f"Created rule: '{pattern}' -> Category {category_id}")

        except Exception as e:
            logger.error(f"Error creating rule: {e}")

    def show_completion_summary(self):
        """Show summary when all groups are processed"""
        total_processed = self.applied_count + self.skipped_count

        messagebox.showinfo(
            "Smart Categorization Complete",
            f"Finished processing {total_processed} groups!\n\n"
            f"Applied: {self.applied_count} groups\n"
            f"Skipped: {self.skipped_count} groups\n\n"
            "Transactions have been updated."
        )

        # Show the company screen first, THEN refresh it. Calling
        # refresh_callback (which reconfigures the transaction tree's
        # column widths) while this frame is still the current, visible
        # screen runs that reconfigure before the company screen has
        # become the real, current geometry - reproducing the same
        # first-load column-stretch gap (see company_frame.py's
        # _create_transaction_tree) every time all groups finish.
        self.close_frame()
        if self.refresh_callback:
            self.after_idle(self.refresh_callback)

    def close_frame(self):
        """Close the frame and return to company view"""
        if self.close_callback:
            self.close_callback()
