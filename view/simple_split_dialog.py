import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime, date
import logging
logger = logging.getLogger(__name__)

from model.split_transaction import SplitTransaction
from model.account import Account
from model.category import Category
from utils.autocomplete_mixin import CategoryAutocompleteMixin
from utils.tooltip_utils import add_tooltip
from utils.treeview_grid import apply_grid_style


class SimpleSplitDialog(CategoryAutocompleteMixin):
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
        self.category_gst = {}
        self.accounts = {}
        self._parent_description = ''

        # UI variables
        self.date_var = tk.StringVar()
        self.ref_var = tk.StringVar()
        self.total_amount = 0.0

        # Inline edit tracking
        self._editing_item = None

        # Currency support
        self.currency_symbol = self.get_currency_symbol()

        # Create and show dialog
        self.create_dialog()
        self.load_data()

        if self.split_transaction_id:
            self.load_existing_split()
        elif self.transaction_data:
            self.load_from_transaction()

    # ── grab-aware autocomplete overrides ─────────────────────────────

    def show_autocomplete(self, matches, entry_widget, string_var=None, on_select=None):
        """Release dialog grab so the popup Toplevel can receive events.

        If a re-grab from a very recent hide_autocomplete() is still
        pending, cancel it instead of releasing again - avoids cycling
        grab_release()/grab_set() on every keystroke while a user
        backspaces the field to empty and immediately types again
        (issue #525: rapid grab cycling was a candidate cause of the
        category field intermittently losing keyboard focus).
        """
        pending = getattr(self, '_regrab_after_id', None)
        if pending is not None:
            try:
                self.dialog.after_cancel(pending)
            except Exception:
                pass
            self._regrab_after_id = None
        else:
            try:
                self.dialog.grab_release()
            except Exception:
                pass
        super().show_autocomplete(matches, entry_widget, string_var, on_select)

    def hide_autocomplete(self):
        """Hide popup and re-grab the dialog after a short delay.

        Debouncing the re-grab (instead of doing it immediately) means a
        quick empty-then-retype - which calls hide_autocomplete() on every
        backspace down to an empty field - coalesces into a single
        eventual grab_set() instead of a grab_release()/grab_set() pair
        per keystroke.
        """
        super().hide_autocomplete()

        def _regrab():
            self._regrab_after_id = None
            try:
                if self.dialog.winfo_exists():
                    self.dialog.grab_set()
            except Exception:
                pass

        try:
            self._regrab_after_id = self.dialog.after(150, _regrab)
        except Exception:
            pass

    # ── helpers ────────────────────────────────────────────────────────

    def get_currency_symbol(self):
        """Get currency symbol for this company"""
        try:
            from utils.currency_utils import get_currency_symbol
            return get_currency_symbol(self.db_path)
        except Exception:
            return "$"

    def _get_gst_display(self, category_name):
        """Get GST% display string for a category"""
        gst = self.category_gst.get(category_name, 0)
        if gst and gst > 0:
            if gst == int(gst):
                return f"{int(gst)}%"
            return f"{gst:.1f}%"
        return ""

    # ── dialog creation ───────────────────────────────────────────────

    def create_dialog(self):
        """Create the split transaction dialog — clean, simple layout"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Cashbook Split Entry")
        self.dialog.minsize(850, 650)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        self.dialog.configure(bg='#f8f9fa')

        self.dialog.protocol("WM_DELETE_WINDOW", self.close_dialog)
        self.dialog.bind("<Escape>", lambda e: self.close_dialog())

        # Center
        self.dialog.update_idletasks()
        sw = self.dialog.winfo_screenwidth()
        sh = self.dialog.winfo_screenheight()
        x = (sw // 2) - (min(950, sw - 100) // 2)
        y = (sh // 2) - (min(750, sh - 100) // 2)
        self.dialog.geometry(f"+{x}+{y}")

        main = ttk.Frame(self.dialog, padding=15)
        main.pack(fill="both", expand=True)

        # ── Top bar: Date, Ref, Amount, Help, Exit ──
        top = ttk.Frame(main)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="Date", font=("TkDefaultFont", 10, "bold")).pack(side="left")
        date_entry = ttk.Entry(top, textvariable=self.date_var, width=12, font=("TkDefaultFont", 10))
        date_entry.pack(side="left", padx=(5, 15))

        ttk.Label(top, text="Ref.", font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ref_entry = ttk.Entry(top, textvariable=self.ref_var, width=15, font=("TkDefaultFont", 10))
        ref_entry.pack(side="left", padx=(5, 15))

        # Transaction Amount (from original transaction)
        ttk.Label(top, text="Amount", font=("TkDefaultFont", 10, "bold")).pack(side="left")
        self._amount_display_var = tk.StringVar(value=f"{self.currency_symbol}0.00")
        ttk.Label(top, textvariable=self._amount_display_var,
                  font=("TkDefaultFont", 11, "bold"), foreground="#2c3e50").pack(side="left", padx=(5, 0))

        # Right side: Help & Exit
        ttk.Button(top, text="Exit", command=self.close_dialog,
                   bootstyle="danger-outline", width=6).pack(side="right", padx=(5, 0))
        ttk.Button(top, text="Help", command=self.show_help,
                   bootstyle="info-outline", width=6).pack(side="right")

        # ── Separator ──
        ttk.Separator(main, orient="horizontal").pack(fill="x", pady=(0, 8))

        # ── Treeview table ──
        tree_frame = ttk.Frame(main)
        tree_frame.pack(fill="both", expand=True, pady=(0, 5))

        columns = ("category", "notes", "income", "expense", "gst")

        apply_grid_style("Split.Treeview", row_height=26)

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10,
                                 style="Split.Treeview")

        self.tree.heading("category", text="Category", anchor="w")
        self.tree.heading("notes", text="Notes", anchor="w")
        self.tree.heading("income", text="Income", anchor="e")
        self.tree.heading("expense", text="Expense", anchor="e")
        self.tree.heading("gst", text="GST", anchor="center")

        self.tree.column("category", width=200, anchor="w", stretch=True, minwidth=150)
        self.tree.column("notes", width=280, anchor="w", stretch=True, minwidth=200)
        self.tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("gst", width=60, anchor="center", stretch=False, minwidth=50)

        self.tree.tag_configure('oddrow', background='#ffffff')
        self.tree.tag_configure('evenrow', background='#f0f0f0')

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", self._on_double_click_edit)
        self.tree.bind("<Button-2>", self._show_tree_context_menu)
        self.tree.bind("<Button-3>", self._show_tree_context_menu)
        self.tree.bind("<Shift-F10>", self._show_tree_context_menu_keyboard)
        self.tree.bind("<Menu>", self._show_tree_context_menu_keyboard)

        # ── Totals row (below treeview) ──
        totals_bar = ttk.Frame(main, bootstyle="secondary", padding=(8, 5))
        totals_bar.pack(fill="x", pady=(0, 8))

        # Push totals to the right to align with Income/Expense columns
        ttk.Label(totals_bar, text="Totals", font=("TkDefaultFont", 10, "bold"),
                  bootstyle="inverse-secondary").pack(side="left")
        spacer = ttk.Frame(totals_bar, bootstyle="secondary")
        spacer.pack(side="left", fill="x", expand=True)

        self.total_income_var = tk.StringVar(value="0.00")
        self.total_expense_var = tk.StringVar(value="0.00")

        ttk.Label(totals_bar, textvariable=self.total_income_var,
                  font=("TkDefaultFont", 10, "bold"), width=14, anchor="e",
                  bootstyle="inverse-secondary").pack(side="left", padx=(0, 5))
        ttk.Label(totals_bar, textvariable=self.total_expense_var,
                  font=("TkDefaultFont", 10, "bold"), width=14, anchor="e",
                  bootstyle="inverse-secondary").pack(side="left", padx=(0, 5))
        # GST spacer
        ttk.Label(totals_bar, text="", width=6, bootstyle="inverse-secondary").pack(side="left")

        # ── Quick Add Line form ──
        self._build_inline_form(main)

        # ── "For" bar: account + income / expense / balance summary ──
        for_bar = ttk.Frame(main, padding=(5, 8))
        for_bar.pack(fill="x", pady=(0, 8))

        ttk.Label(for_bar, text="For", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))

        # Account selector
        self._for_account_var = tk.StringVar()
        self._for_account_combo = ttk.Combobox(for_bar, textvariable=self._for_account_var,
                                                width=18, state="readonly",
                                                font=("TkDefaultFont", 10))
        self._for_account_combo.pack(side="left", padx=(0, 15))

        # Net / balance display
        self._net_amount_var = tk.StringVar(value=f"{self.currency_symbol}0.00")
        self._net_label = ttk.Label(for_bar, textvariable=self._net_amount_var,
                  font=("TkDefaultFont", 12, "bold"), foreground="#2c3e50")
        self._net_label.pack(side="left", padx=(0, 15))

        ttk.Separator(for_bar, orient="vertical").pack(side="left", fill="y", padx=(0, 15))

        # Income / Expense / Balance summary
        self._for_summary_var = tk.StringVar(value="")
        ttk.Label(for_bar, textvariable=self._for_summary_var,
                  font=("TkDefaultFont", 9), foreground="#555555").pack(side="left")

        # ── Bottom action buttons ──
        bottom = ttk.Frame(main)
        bottom.pack(fill="x", pady=(5, 0))

        ttk.Button(bottom, text="Remove Line", command=self.remove_split_line,
                   bootstyle="warning", width=12).pack(side="left", padx=(0, 8))
        ttk.Button(bottom, text="Duplicate", command=self.duplicate_split_line,
                   bootstyle="secondary", width=10).pack(side="left")

        ttk.Button(bottom, text="Save Split", command=self.save_split_transaction,
                   bootstyle="primary", width=12).pack(side="right", padx=(8, 0))
        ttk.Button(bottom, text="Cancel", command=self.close_dialog,
                   bootstyle="secondary", width=10).pack(side="right")

        self._setup_keyboard_shortcuts()

    def _build_inline_form(self, parent):
        """Build the inline quick-add/edit form below the treeview"""
        form_frame = ttk.Labelframe(parent, text="Quick Add Line", padding=10)
        form_frame.pack(fill="x", pady=(0, 8))
        self._inline_form_frame = form_frame

        # Row 1: Type + Category + Amount
        row1 = ttk.Frame(form_frame)
        row1.pack(fill="x", pady=(0, 6))

        self._inline_type_var = tk.StringVar(value="expense")
        ttk.Radiobutton(row1, text="Expense", variable=self._inline_type_var,
                        value="expense", command=self._on_inline_type_change).pack(side="left", padx=(0, 8))
        ttk.Radiobutton(row1, text="Income", variable=self._inline_type_var,
                        value="income", command=self._on_inline_type_change).pack(side="left", padx=(0, 15))

        ttk.Label(row1, text="Category:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))
        self._inline_category_var = tk.StringVar()
        self._inline_category_entry = ttk.Entry(row1, textvariable=self._inline_category_var,
                                                 font=("TkDefaultFont", 10), width=20)
        self._inline_category_entry.pack(side="left", padx=(0, 2))

        self._inline_category_entry.bind('<KeyRelease>',
            lambda e: self._on_grouped_category_keypress(e, self._inline_category_entry))
        self._inline_category_entry.bind('<Up>',
            lambda e: self._on_grouped_category_arrow(e, self._inline_category_entry, self._inline_category_var))
        self._inline_category_entry.bind('<Down>',
            lambda e: self._on_grouped_category_arrow(e, self._inline_category_entry, self._inline_category_var))
        self._inline_category_entry.bind('<Return>',
            lambda e: self._on_inline_category_enter(e))

        ttk.Button(row1, text="▼", width=2,
                   command=self._toggle_category_dropdown,
                   bootstyle="outline").pack(side="left", padx=(0, 3))

        ttk.Button(row1, text="+ New", width=6,
                   command=lambda: self.add_new_category(self._inline_category_var),
                   bootstyle="outline").pack(side="left", padx=(0, 15))

        ttk.Label(row1, text="Amount:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))
        self._inline_amount_var = tk.StringVar()
        self._inline_amount_entry = ttk.Entry(row1, textvariable=self._inline_amount_var,
                                               font=("TkDefaultFont", 10), width=12, justify="right")
        self._inline_amount_entry.pack(side="left", padx=(0, 5))
        self._inline_amount_entry.bind('<Return>', lambda e: self._inline_submit())
        # Select all on focus so user can type to replace
        self._inline_amount_entry.bind('<FocusIn>', lambda e: e.widget.select_range(0, tk.END))
        # Tab from amount submits the line (skip Notes for rapid entry)
        self._inline_amount_entry.bind('<Tab>', lambda e: (self._inline_submit(), 'break')[-1])

        # "Use Remaining" button — fills amount with unallocated balance
        self._use_remaining_btn = ttk.Button(row1, text="Use Remaining",
                                              command=self._fill_remaining_amount,
                                              bootstyle="info-outline", width=13)
        self._use_remaining_btn.pack(side="left")

        ttk.Separator(form_frame, orient="horizontal").pack(fill="x", pady=(8, 6))

        # Row 2: Notes + Remaining indicator + Buttons
        row2 = ttk.Frame(form_frame)
        row2.pack(fill="x")

        ttk.Label(row2, text="Notes:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))
        self._inline_notes_var = tk.StringVar()
        self._inline_notes_entry = ttk.Entry(row2, textvariable=self._inline_notes_var,
                                              font=("TkDefaultFont", 10), width=25)
        self._inline_notes_entry.pack(side="left", padx=(0, 10), fill="x", expand=True)
        self._inline_notes_entry.bind('<Return>', lambda e: self._inline_submit())

        # Remaining balance + line count indicator
        info_frame = ttk.Frame(row2)
        info_frame.pack(side="left", padx=(0, 10))
        self._remaining_var = tk.StringVar(value="")
        self._remaining_label = ttk.Label(info_frame, textvariable=self._remaining_var,
                                           font=("TkDefaultFont", 9, "bold"))
        self._line_count_var = tk.StringVar(value="0 lines")
        ttk.Label(info_frame, textvariable=self._line_count_var,
                  font=("TkDefaultFont", 9), foreground="#666666").pack(side="left", padx=(8, 0))

        btn_frame = ttk.Frame(row2)
        btn_frame.pack(side="right")

        self._inline_add_btn = ttk.Button(btn_frame, text="+ Add Line  ⏎", command=self._inline_submit,
                                           bootstyle="success", width=22)
        self._inline_add_btn.pack(side="left", padx=(0, 5))

        self._inline_cancel_edit_btn = ttk.Button(btn_frame, text="Cancel Edit",
                                                    command=self._cancel_inline_edit,
                                                    bootstyle="secondary-outline", width=10)
        self._inline_cancel_edit_btn.pack(side="left")
        self._inline_cancel_edit_btn.pack_forget()

    # ── inline form handlers ──────────────────────────────────────────

    def _on_inline_type_change(self):
        try:
            self._inline_category_entry.delete(0, tk.END)
            self.hide_autocomplete()
            self._inline_category_entry.focus()
        except Exception as e:
            logger.error(f"Error on inline type change: {e}")

    def _on_inline_category_enter(self, event):
        result = self._on_grouped_category_enter(event, self._inline_category_entry, self._inline_category_var)
        self._inline_amount_entry.focus()
        self._inline_amount_entry.select_range(0, tk.END)
        return "break"

    def _inline_submit(self):
        category = self._inline_category_var.get().strip()
        notes = self._inline_notes_var.get().strip()
        amount_str = self._inline_amount_var.get().strip()
        transaction_type = self._inline_type_var.get()

        errors = self.validate_split_line_data(category, notes, amount_str, transaction_type)
        if errors:
            messagebox.showerror("Validation Error",
                                 "Please fix the following issues:\n\n• " + "\n• ".join(errors))
            return

        try:
            amount_float = float(amount_str)
            if amount_float <= 0:
                messagebox.showerror("Invalid Amount", "Amount must be greater than zero.")
                return
        except ValueError:
            messagebox.showerror("Invalid Amount", "Please enter a valid numeric amount (e.g., 123.45)")
            return

        income_amount = f"{amount_float:,.2f}" if transaction_type == "income" else ""
        expense_amount = f"{amount_float:,.2f}" if transaction_type == "expense" else ""
        gst_display = self._get_gst_display(category)

        # validate_split_line_data() above already hard-blocks an empty
        # category with an early return, so `category` is guaranteed
        # non-empty here - no fallback needed.
        row_values = (
            category,
            notes,
            income_amount,
            expense_amount,
            gst_display
        )

        if self._editing_item is not None:
            self.tree.item(self._editing_item, values=row_values)
            self._finish_inline_edit()
        else:
            self._insert_tree_row(row_values)

        self.update_totals()
        self._clear_inline_form()
        self._inline_category_entry.focus()

    def _clear_inline_form(self):
        self._inline_category_var.set("")
        # Pre-fill notes with parent transaction description so all lines inherit it
        self._inline_notes_var.set(getattr(self, '_parent_description', ''))
        self._inline_amount_var.set("")

    def _start_inline_edit(self, item):
        self._editing_item = item
        values = self.tree.item(item, "values")

        self._inline_category_var.set(values[0])
        self._inline_notes_var.set(values[1])

        income_val = values[2].strip().replace(",", "") if values[2] else ""
        expense_val = values[3].strip().replace(",", "") if values[3] else ""

        if income_val and float(income_val) > 0:
            self._inline_amount_var.set(income_val)
            self._inline_type_var.set("income")
        elif expense_val and float(expense_val) > 0:
            self._inline_amount_var.set(expense_val)
            self._inline_type_var.set("expense")
        else:
            self._inline_amount_var.set("0.00")
            self._inline_type_var.set("expense")

        self._inline_add_btn.configure(text="Update Line")
        self._inline_cancel_edit_btn.pack(side="left")
        self.tree.selection_set(item)
        self.tree.see(item)
        self._inline_form_frame.configure(text="Edit Line")

        self._inline_category_entry.focus()
        self._inline_category_entry.select_range(0, tk.END)

    def _finish_inline_edit(self):
        self._editing_item = None
        self._inline_add_btn.configure(text="+ Add Line  \u23ce")
        self._inline_cancel_edit_btn.pack_forget()
        self._inline_form_frame.configure(text="Quick Add Line")

    def _cancel_inline_edit(self):
        self._finish_inline_edit()
        self._clear_inline_form()
        self._inline_category_entry.focus()

    def _fill_remaining_amount(self):
        """Fill the amount field with the unallocated remaining balance."""
        original = getattr(self, 'original_amount', 0.0)
        if original <= 0:
            return
        total_income, total_expense = self._calculate_tree_totals()
        # If editing, subtract the current line's amount so it doesn't double-count
        if self._editing_item:
            values = self.tree.item(self._editing_item, "values")
            for col in (2, 3):  # income, expense columns
                if values[col]:
                    try:
                        total_income -= float(values[col].replace(",", "")) if col == 2 else 0
                        total_expense -= float(values[col].replace(",", "")) if col == 3 else 0
                    except ValueError:
                        pass
        # See update_totals() for why this nets rather than sums.
        allocated = abs(total_income - total_expense)
        remaining = original - allocated
        if remaining > 0.005:
            self._inline_amount_var.set(f"{remaining:.2f}")
            self._inline_amount_entry.focus()
            self._inline_amount_entry.select_range(0, tk.END)
        elif remaining < -0.005:
            messagebox.showwarning(
                "Over-Allocated",
                f"Split lines already exceed the original amount by "
                f"{self.currency_symbol}{abs(remaining):,.2f}.")
        else:
            messagebox.showinfo(
                "Fully Allocated",
                "The full amount has already been allocated across split lines.")

    def _on_double_click_edit(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        self._start_inline_edit(selection[0])

    def _show_tree_context_menu(self, event):
        """Show right-click context menu on treeview rows."""
        item = self.tree.identify_row(event.y)
        if not item:
            return
        self.tree.selection_set(item)
        menu = tk.Menu(self.tree, tearoff=0)
        menu.add_command(label="Edit", command=lambda: self._start_inline_edit(item))
        menu.add_command(label="Duplicate", command=self.duplicate_split_line)
        menu.add_separator()
        menu.add_command(label="Remove", command=self.remove_split_line)
        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = self.tree.winfo_screenwidth()
        screen_h = self.tree.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        menu.tk_popup(x, y)

    def _show_tree_context_menu_keyboard(self, event=None):
        """Show tree context menu via keyboard (Shift+F10 / Menu key)."""
        selection = self.tree.selection()
        if not selection:
            return "break"
        item = selection[0]
        menu = tk.Menu(self.tree, tearoff=0)
        menu.add_command(label="Edit", command=lambda: self._start_inline_edit(item))
        menu.add_command(label="Duplicate", command=self.duplicate_split_line)
        menu.add_separator()
        menu.add_command(label="Remove", command=self.remove_split_line)

        bbox = self.tree.bbox(item)
        if bbox:
            x = self.tree.winfo_rootx() + bbox[0] + bbox[2] // 2
            y = self.tree.winfo_rooty() + bbox[1] + bbox[3]
        else:
            x = self.tree.winfo_rootx() + 40
            y = self.tree.winfo_rooty() + 40

        # Clamp to screen bounds
        screen_w = self.tree.winfo_screenwidth()
        screen_h = self.tree.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        menu.tk_popup(x, y)
        return "break"

    # ── tree helpers ──────────────────────────────────────────────────

    def _insert_tree_row(self, values):
        row_count = len(self.tree.get_children())
        tag = 'evenrow' if row_count % 2 == 0 else 'oddrow'
        return self.tree.insert("", "end", values=values, tags=(tag,))

    # ── data loading ──────────────────────────────────────────────────

    def load_data(self):
        try:
            categories = self.category_model.get_all_categories()
            self.categories = {}
            self.category_gst = {}
            self.income_categories = []
            self.expense_categories = []

            for cat in categories:
                cat_name = cat['name']
                cat_type = cat.get('type', 'Expense')
                self.categories[cat_name] = cat['id']
                self.category_gst[cat_name] = cat.get('gst_percentage', 0) or 0

                if cat_type == 'Revenue':
                    self.income_categories.append(cat_name)
                elif cat_type == 'Expense':
                    self.expense_categories.append(cat_name)
                else:
                    self.expense_categories.append(cat_name)

            self.income_categories.sort()
            self.expense_categories.sort()

            accounts = self.account_model.get_all_accounts()
            self.accounts = {acc['name']: acc['id'] for acc in accounts}

            # Populate account combo
            account_names = sorted(self.accounts.keys())
            self._for_account_combo['values'] = account_names
            if account_names:
                self._for_account_var.set(account_names[0])

            self._build_grouped_category_cache()

        except Exception as e:
            logger.error(f"Error loading data: {e}")
            self.categories = {"Uncategorized": 1}
            self.category_gst = {"Uncategorized": 0}
            self.income_categories = []
            self.expense_categories = ["Uncategorized"]
            self.accounts = {"Default": 1}
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def _build_grouped_category_cache(self):
        try:
            categories = self.category_model.get_all_categories()
            (self._cached_categories_flat,
             self._cached_categories_selectable,
             self._cached_categories_grouped) = self.build_grouped_category_cache(categories)
        except Exception as e:
            logger.error(f"Error building category cache: {e}")
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def _on_category_selected(self, value):
        """Called when a category is picked from autocomplete — move focus to amount."""
        self._inline_amount_entry.focus()
        self._inline_amount_entry.select_range(0, tk.END)

    def _toggle_category_dropdown(self):
        """Toggle category dropdown — close if open, open if closed."""
        if self._ac_popup and self._ac_popup.winfo_exists():
            self.hide_autocomplete()
        else:
            categories = self._cached_categories_selectable or []
            if categories:
                self._inline_category_entry.focus_set()
                self.show_autocomplete(categories, self._inline_category_entry,
                                       self._inline_category_var,
                                       on_select=self._on_category_selected)

    def _filter_categories_by_text(self, combo_widget, typed_text):
        # Pass the StringVar explicitly (matching _toggle_category_dropdown's
        # call), so a selection made from a type-to-filter popup goes
        # through string_var.set() rather than _ac_set_value's raw
        # entry_widget.delete()/.insert() fallback.
        self.filter_and_show(typed_text, self._cached_categories_selectable, combo_widget,
                             string_var=self._inline_category_var,
                             on_select=self._on_category_selected)

    def _on_grouped_category_keypress(self, event, combo_widget):
        def _do_filter():
            try:
                typed = combo_widget.get()
            except Exception:
                typed = ""
            self._filter_categories_by_text(combo_widget, typed.strip())
        self.autocomplete_keypress(event, combo_widget, _do_filter)

    def _on_grouped_category_arrow(self, event, combo_widget, category_var):
        return self.autocomplete_arrow(event, combo_widget, category_var)

    def _on_grouped_category_enter(self, event, combo_widget, category_var):
        return self.autocomplete_enter(event, self._cached_categories_selectable,
                                       combo_widget, category_var)

    # ── transaction loading ───────────────────────────────────────────

    def load_from_transaction(self):
        if self.transaction_data:
            self.date_var.set(self.transaction_data.get('date', ''))
            self.ref_var.set(self.transaction_data.get('description', '')[:20])

            self.original_amount = abs(float(self.transaction_data.get('amount', 0)))
            self._amount_display_var.set(f"{self.currency_symbol}{self.original_amount:,.2f}")

            # Set account if available
            if self.transaction_data.get('account_name'):
                self._for_account_var.set(self.transaction_data['account_name'])
            elif self.transaction_data.get('account_id'):
                for name, aid in self.accounts.items():
                    if aid == self.transaction_data['account_id']:
                        self._for_account_var.set(name)
                        break

            # Store parent description so new split lines inherit it
            self._parent_description = self.transaction_data.get('description', '')

            # Add original transaction as first line and open it in edit mode
            self._add_initial_line()

    def _add_initial_line(self):
        if self.transaction_data:
            amount = abs(float(self.transaction_data.get('amount', 0)))
            transaction_type = self.transaction_data.get('type', 'expense').lower()
            cat_name = self.transaction_data.get('category_name', 'Uncategorized')

            income_amount = f"{amount:,.2f}" if transaction_type == 'income' else ""
            expense_amount = f"{amount:,.2f}" if transaction_type == 'expense' else ""
            gst_display = self._get_gst_display(cat_name)

            item = self._insert_tree_row((
                cat_name,
                self._parent_description,
                income_amount,
                expense_amount,
                gst_display
            ))
            self.update_totals()

            # Open the first line in the inline edit form so user can modify it
            if item:
                self.dialog.after(100, lambda: self._start_inline_edit(item))

    def load_existing_split(self):
        try:
            split_data = self.split_transaction_model.get_split_transaction(self.split_transaction_id)
            if not split_data:
                messagebox.showerror("Error", "Split transaction not found")
                return

            self.date_var.set(split_data.get('date', ''))
            self.ref_var.set(split_data.get('description', ''))

            lines = split_data.get('lines', [])
            for line in lines:
                amount = float(line.get('amount', 0))
                line_type = line.get('type', 'expense')
                cat_name = line.get('category_name', 'Uncategorized')

                income_amount = f"{amount:,.2f}" if line_type == 'income' else ""
                expense_amount = f"{amount:,.2f}" if line_type == 'expense' else ""
                gst_display = self._get_gst_display(cat_name)

                self._insert_tree_row((
                    cat_name,
                    line.get('description', ''),
                    income_amount,
                    expense_amount,
                    gst_display
                ))

            self.update_totals()

        except Exception as e:
            logger.exception("Failed to load split transactio")

            messagebox.showerror("Error", "Could not load split transaction details. Please try again.")

    # ── line operations ───────────────────────────────────────────────

    def add_split_line(self):
        if self._editing_item is not None:
            self._cancel_inline_edit()
        self._clear_inline_form()
        self._inline_category_entry.focus()

    def remove_split_line(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to remove")
            return
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this split line?"):
            return
        selected_item = selection[0]
        if self._editing_item == selected_item:
            self._cancel_inline_edit()
        self.tree.delete(selected_item)
        self.update_totals()

    def edit_split_line(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to edit")
            return
        self._start_inline_edit(selection[0])

    def duplicate_split_line(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a line to duplicate")
            return
        item = selection[0]
        values = self.tree.item(item, "values")
        self._insert_tree_row((
            values[0],
            f"{values[1]} (Copy)",
            values[2],
            values[3],
            values[4] if len(values) > 4 else ""
        ))
        self.update_totals()

    # ── totals ────────────────────────────────────────────────────────

    def _calculate_tree_totals(self):
        total_income = 0.0
        total_expense = 0.0
        for item in self.tree.get_children():
            values = self.tree.item(item, "values")
            if values[2]:
                try:
                    total_income += float(values[2].replace(",", ""))
                except ValueError:
                    pass
            if values[3]:
                try:
                    total_expense += float(values[3].replace(",", ""))
                except ValueError:
                    pass
        return total_income, total_expense

    def update_totals(self):
        total_income, total_expense = self._calculate_tree_totals()
        self.total_income_var.set(f"{total_income:,.2f}")
        self.total_expense_var.set(f"{total_expense:,.2f}")

        net_amount = total_income - total_expense
        self._net_amount_var.set(f"{self.currency_symbol}{abs(net_amount):,.2f}")

        # Update the summary in the For bar
        summary = f"Income: {self.currency_symbol}{total_income:,.2f}   Expense: {self.currency_symbol}{total_expense:,.2f}   Balance: {self.currency_symbol}{net_amount:,.2f}"
        self._for_summary_var.set(summary)

        # Color the net label based on sign
        if net_amount >= 0:
            self._net_label.configure(foreground="#2e7d32")
        else:
            self._net_label.configure(foreground="#c62828")

        # Update remaining balance indicator
        original = getattr(self, 'original_amount', 0.0)
        # original_amount is always stored unsigned (abs), so compare it
        # against the split's net magnitude, not the raw sum - income and
        # expense lines must net against each other (e.g. a purchase with
        # a same-day refund folded into one split), not add together.
        allocated = abs(total_income - total_expense)
        remaining = original - allocated
        if original > 0:
            self._remaining_var.set(
                f"Remaining: {self.currency_symbol}{remaining:,.2f}"
            )
            if abs(remaining) < 0.005:
                self._remaining_label.configure(foreground="#2e7d32")
            elif remaining < 0:
                self._remaining_label.configure(foreground="#c62828")
            else:
                self._remaining_label.configure(foreground="#e65100")
        else:
            self._remaining_var.set("")

        # Update line count
        line_count = len(self.tree.get_children())
        self._line_count_var.set(f"{line_count} line{'s' if line_count != 1 else ''}")

    # ── category management ───────────────────────────────────────────

    def add_new_category(self, category_var):
        cat_dialog = tk.Toplevel(self.dialog)
        cat_dialog.title("Add New Category")
        cat_dialog.transient(self.dialog)
        cat_dialog.grab_set()
        cat_dialog.resizable(False, False)

        def _close_cat():
            self.dialog.focus_set()
            cat_dialog.destroy()

        cat_dialog.protocol("WM_DELETE_WINDOW", _close_cat)

        cat_dialog.minsize(450, 300)
        cat_dialog.update_idletasks()
        x = (cat_dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (cat_dialog.winfo_screenheight() // 2) - (340 // 2)
        cat_dialog.geometry(f"+{x}+{y}")

        main_frame = ttk.Frame(cat_dialog, padding=30)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Create New Category",
                  font=("TkDefaultFont", 14, "bold"), foreground="#2c3e50").pack(anchor="w", pady=(0, 20))

        error_var = tk.StringVar()
        ttk.Label(main_frame, textvariable=error_var,
                  foreground="red", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(0, 10))

        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill="x", pady=(0, 20))
        form_frame.columnconfigure(1, weight=1)

        ttk.Label(form_frame, text="Category Name:", font=("TkDefaultFont", 11, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12), padx=(0, 15))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=name_var, font=("TkDefaultFont", 11))
        name_entry.grid(row=0, column=1, sticky="ew", pady=(0, 12))
        name_entry.focus()

        ttk.Label(form_frame, text="Category Type:", font=("TkDefaultFont", 11, "bold")).grid(
            row=1, column=0, sticky="w", pady=(0, 12), padx=(0, 15))
        type_var = tk.StringVar(value="Expense")
        category_types = [
            "Current Asset", "Non-Current Asset", "Current Liability",
            "Current/Non-Current Liability", "Equity", "Revenue", "Expense"
        ]
        ttk.Combobox(form_frame, textvariable=type_var, values=category_types,
                     state="readonly", font=("TkDefaultFont", 11)).grid(
            row=1, column=1, sticky="ew", pady=(0, 12))

        ttk.Label(form_frame, text="GST %:", font=("TkDefaultFont", 11, "bold")).grid(
            row=2, column=0, sticky="w", pady=(0, 12), padx=(0, 15))
        gst_var = tk.StringVar(value="0")
        gst_entry = ttk.Entry(form_frame, textvariable=gst_var, font=("TkDefaultFont", 11))
        gst_entry.grid(row=2, column=1, sticky="ew", pady=(0, 12))

        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x", pady=(10, 0))

        def save_category():
            error_var.set("")
            name = name_var.get().strip()
            category_type = type_var.get()
            gst_str = gst_var.get().strip()

            if not name:
                error_var.set("Category name is required"); name_entry.focus(); return
            if len(name) > 100:
                error_var.set("Category name must be less than 100 characters"); return
            if any(c.lower() == name.lower() for c in self.categories.keys()):
                error_var.set(f"Category '{name}' already exists"); name_entry.focus(); return
            try:
                gst_pct = float(gst_str) if gst_str else 0.0
                if gst_pct < 0 or gst_pct > 100:
                    error_var.set("GST percentage must be between 0 and 100"); gst_entry.focus(); return
            except ValueError:
                error_var.set("GST percentage must be a valid number"); gst_entry.focus(); return

            try:
                cat_id = self.category_model.create_category(name, category_type, gst_pct)
                self.categories[name] = cat_id
                self.category_gst[name] = gst_pct

                if category_type == "Revenue":
                    self.income_categories.append(name)
                    self.income_categories.sort()
                else:
                    self.expense_categories.append(name)
                    self.expense_categories.sort()

                self._build_grouped_category_cache()
                category_var.set(name)
                self.dialog.focus_set()
                cat_dialog.destroy()
            except Exception as e:
                error_var.set(f"Error creating category: {str(e)}")
                logger.error(f"Category creation error: {e}")

        ttk.Button(btn_frame, text="Save", command=save_category,
                   bootstyle="success", width=15).pack(side="right", padx=(8, 0))
        ttk.Button(btn_frame, text="Cancel", command=_close_cat,
                   bootstyle="secondary", width=15).pack(side="right")

        cat_dialog.bind('<Return>', lambda e: save_category())
        cat_dialog.bind('<Escape>', lambda e: _close_cat())

    # ── validation ────────────────────────────────────────────────────

    def validate_split_line_data(self, category, notes, amount, line_type):
        errors = []
        if not category or category.strip() == "":
            errors.append("Category is required")
        try:
            amount_float = float(amount)
            if amount_float <= 0:
                errors.append("Amount must be greater than zero")
        except ValueError:
            errors.append("Amount must be a valid number")
        if line_type not in ["income", "expense"]:
            errors.append("Transaction type must be either income or expense")
        return errors

    # ── save logic ────────────────────────────────────────────────────

    def _determine_transaction_type(self, split_lines, original_type):
        total_income = sum(float(l.get('amount', 0)) for l in split_lines if l.get('type', 'expense') == 'income')
        total_expense = sum(float(l.get('amount', 0)) for l in split_lines if l.get('type', 'expense') == 'expense')
        net = total_income - total_expense
        if net > 0:
            return "income"
        elif net < 0:
            return "expense"
        return original_type

    def _parse_date_to_iso(self, date_str):
        for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y']:
            try:
                return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
            except ValueError:
                continue
        return None

    def _collect_split_lines_from_tree(self):
        split_lines = []
        total_income = 0.0
        total_expense = 0.0

        for item in self.tree.get_children():
            values = self.tree.item(item, "values")
            category_name = values[0]
            notes = values[1]
            income_str = values[2].replace(",", "") if values[2] else ""
            expense_str = values[3].replace(",", "") if values[3] else ""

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
                    continue
            except ValueError:
                continue

            category_id = self.categories.get(category_name, 1)
            split_lines.append({
                'category_id': category_id,
                'amount': amount,
                'description': notes,
                'type': line_type
            })

        total_amount = abs(total_income - total_expense)
        return split_lines, total_amount

    def _persist_split_transaction(self, date_str, ref_str, split_lines, total_amount):
        description = ref_str if ref_str.startswith("Split:") else f"Split: {ref_str}"

        if self.split_transaction_id:
            success = self.split_transaction_model.update_split_transaction(
                self.split_transaction_id, date_str, description,
                total_amount, split_lines, "Updated split transaction"
            )
            if success:
                messagebox.showinfo("Success", "Split transaction updated successfully!")
            else:
                messagebox.showerror("Error", "Failed to update split transaction")
            return success
        else:
            if self.transaction_data:
                parent_id = self.transaction_data.get('id')
                account_id = self.transaction_data.get('account_id', 1)
                original_type = self.transaction_data.get('type', 'expense')
            else:
                parent_id = None
                account_id = 1
                original_type = 'expense'

            # Use selected account if changed
            selected_account = self._for_account_var.get()
            if selected_account and selected_account in self.accounts:
                account_id = self.accounts[selected_account]

            transaction_type = self._determine_transaction_type(split_lines, original_type)
            split_id = self.split_transaction_model.create_split_transaction(
                parent_transaction_id=parent_id, date=date_str,
                description=description, total_amount=total_amount,
                account_id=account_id, transaction_type=transaction_type,
                split_lines=split_lines, created_by="current_user",
                notes=f"Split from transaction {parent_id}" if parent_id else "New split transaction"
            )
            if split_id:
                messagebox.showinfo("Success", "Split transaction saved successfully!")
            else:
                messagebox.showerror("Error", "Failed to save split transaction")
            return bool(split_id)

    def save_split_transaction(self):
        try:
            if not self.tree.get_children():
                messagebox.showerror("Error", "Please add at least one split line")
                return

            date_str = self.date_var.get()
            ref_str = self.ref_var.get()

            if not date_str:
                messagebox.showerror("Error", "Please enter a date")
                return

            date_str = self._parse_date_to_iso(date_str)
            if not date_str:
                messagebox.showerror("Error", "Invalid date format. Please use DD/MM/YYYY or YYYY-MM-DD")
                return

            split_lines, total_amount = self._collect_split_lines_from_tree()

            if self._persist_split_transaction(date_str, ref_str, split_lines, total_amount):
                if self.callback:
                    self.callback()
                self.close_dialog()

        except Exception as e:
            logger.exception("Failed to save split transactio")

            messagebox.showerror("Error", "Could not save split transaction. Please try again.")

    # ── keyboard shortcuts ────────────────────────────────────────────

    def _setup_keyboard_shortcuts(self):
        def handle_save(e):
            self.save_split_transaction()
            return "break"

        def handle_add_line(e):
            self.add_split_line()
            return "break"

        def handle_delete(e):
            self.remove_split_line()
            return "break"

        def handle_edit(e):
            self.edit_split_line()
            return "break"

        def handle_duplicate(e):
            self.duplicate_split_line()
            return "break"

        def handle_close(e):
            self.close_dialog()
            return "break"

        def handle_help(e):
            self.show_help()
            return "break"

        self.dialog.bind('<Control-s>', handle_save)
        self.dialog.bind('<Control-n>', handle_add_line)
        self.dialog.bind('<Delete>', handle_delete)
        self.dialog.bind('<F2>', handle_edit)
        self.dialog.bind('<Control-d>', handle_duplicate)
        self.dialog.bind('<Escape>', handle_close)
        self.dialog.bind('<F1>', handle_help)
        self.dialog.focus_set()

    # ── help dialog ───────────────────────────────────────────────────

    def show_help(self):
        help_dialog = tk.Toplevel(self.dialog)
        help_dialog.title("Split Transaction Help")
        help_dialog.transient(self.dialog)
        help_dialog.grab_set()

        def _close_split_help():
            self.dialog.focus_set()
            help_dialog.destroy()

        help_dialog.protocol("WM_DELETE_WINDOW", _close_split_help)
        help_dialog.bind("<Escape>", lambda e: _close_split_help())

        help_dialog.minsize(500, 400)
        help_dialog.update_idletasks()
        x = (help_dialog.winfo_screenwidth() // 2) - (560 // 2)
        y = (help_dialog.winfo_screenheight() // 2) - (460 // 2)
        help_dialog.geometry(f"+{x}+{y}")

        main_frame = ttk.Frame(help_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Split Transaction Help",
                  font=("TkDefaultFont", 16, "bold")).pack(pady=(0, 20))

        text_frame = ttk.Frame(main_frame)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", font=("TkDefaultFont", 10),
                              bg="#f8f9fa", relief="flat", padx=10, pady=10)
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        help_content = """WHAT IS A SPLIT TRANSACTION?
A split transaction divides a single transaction across multiple categories. For example, a $100 grocery bill might be split into $70 for Food and $30 for Supplies.

HOW TO USE:
1. Fill in Date and Ref fields
2. Use the Quick Add Line form:
   - Select Expense or Income type
   - Type a category (autocomplete helps)
   - Enter the amount
   - Add optional notes
   - Press Enter or click "+ Add Line"
3. Double-click any line to edit it
4. Click "Save Split" when done

KEYBOARD SHORTCUTS:
- Enter: Add/update line (in quick-add form)
- Ctrl+N: Focus quick-add form
- F2: Edit selected line
- Delete: Remove selected line
- Ctrl+D: Duplicate selected line
- Ctrl+S: Save split transaction
- F1: Show this help
- Escape: Close dialog

TIPS:
- Form clears after adding, ready for next line
- Tab moves between fields
- "+ New" creates categories on-the-fly
- The "For" bar shows the net amount posted"""

        text_widget.insert("1.0", help_content.strip())
        text_widget.config(state="disabled")
        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        ttk.Button(main_frame, text="Close", command=_close_split_help,
                   bootstyle="success").pack(pady=(20, 0))

    # ── close ─────────────────────────────────────────────────────────

    def close_dialog(self):
        pending = getattr(self, '_regrab_after_id', None)
        if pending is not None:
            try:
                self.dialog.after_cancel(pending)
            except Exception:
                pass
        self.parent.focus_set()
        self.dialog.destroy()
