import logging
logger = logging.getLogger(__name__)
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.category import Category
from utils.responsive_utils import ResponsiveFrame
from utils.dialog_utils import create_modal_dialog

# Raw value -> display label for the "Category Type" dropdown. The stored
# values are the 7 granular strings other modules depend on (see issue
# #523: model/reports/base_report.py's BALANCE_SHEET_TYPES and
# utils/chart_analysis.py's cash-flow classification both key off these
# exact strings) - only the on-screen label is grouped to match the
# Income/Expense/Balance Sheet columns this screen displays.
CATEGORY_TYPE_OPTIONS = [
    ("Revenue", "Revenue (Income)"),
    ("Expense", "Expense"),
    ("Current Asset", "Current Asset (Balance Sheet)"),
    ("Non-Current Asset", "Non-Current Asset (Balance Sheet)"),
    ("Current Liability", "Current Liability (Balance Sheet)"),
    ("Current/Non-Current Liability", "Current/Non-Current Liability (Balance Sheet)"),
    ("Equity", "Equity (Balance Sheet)"),
]
CATEGORY_TYPE_VALUE_TO_LABEL = dict(CATEGORY_TYPE_OPTIONS)
CATEGORY_TYPE_LABEL_TO_VALUE = {label: value for value, label in CATEGORY_TYPE_OPTIONS}


class CategoryManagementFrame(ResponsiveFrame):
    """Category management frame for creating, editing, and deleting categories"""

    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Category Management - {company_name}"

        # Create category model
        self.category_model = Category(self.db_path)

        # Store selected category info
        self.selected_category_id = None

        self.create_widgets()
        self.load_categories()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title, close button, and action buttons
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        # Left side - Title
        title_label = ttk.Label(header_frame, text="Cashbook Categories", font=("TkDefaultFont", 18, "bold"))
        title_label.pack(side="left")

        # Right side - Buttons
        button_container = ttk.Frame(header_frame)
        button_container.pack(side="right")

        # Action buttons with professional colors
        ttk.Button(button_container, text="New", command=self.add_category,
            bootstyle=SUCCESS, width=10).pack(side="left", padx=3)
        ttk.Button(button_container, text="Edit", command=self.edit_category,
            bootstyle=WARNING, width=10).pack(side="left", padx=3)
        ttk.Button(button_container, text="Delete", command=self.delete_category,
            bootstyle="danger-outline", width=10).pack(side="left", padx=3)
        ttk.Button(button_container, text="Batch GST %", command=self.batch_set_gst,
            bootstyle="info-outline", width=12).pack(side="left", padx=3)

        # Close button (far right, red)
        ttk.Button(button_container, text="Close", command=self.close_callback,
            bootstyle=DANGER, width=10).pack(side="left", padx=(10, 0))

        # Three-column layout (Kanban style)
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)

        # Configure grid weights for equal column widths
        content_frame.columnconfigure(0, weight=1)
        content_frame.columnconfigure(1, weight=1)
        content_frame.columnconfigure(2, weight=1)
        content_frame.rowconfigure(0, weight=1)

        # Column 1: Income Categories
        self.income_tree = self.create_category_column(content_frame, "Income Categories", "Revenue", 0)

        # Column 2: Expense Categories
        self.expense_tree = self.create_category_column(content_frame, "Expense Categories", "Expense", 1)

        # Column 3: Balance Sheet Categories
        self.balance_tree = self.create_category_column(content_frame, "Balance Sheet Categories", "Asset", 2)

    def create_category_column(self, parent, title, category_filter, column_index):
        """Create a category column with treeview"""
        # Column frame with professional styling
        column_frame = ttk.Labelframe(parent, text=title, padding=15)
        column_frame.grid(row=0, column=column_index, sticky="nsew", padx=8, pady=5)

        # Configure professional treeview style
        style = ttk.Style()

        # Main treeview style
        style.configure("Category.Treeview",
                       background="white",
                       foreground="#2c3e50",
                       rowheight=28,
                       fieldbackground="white",
                       borderwidth=1,
                       font=("TkDefaultFont", 10))

        # Heading style - make headers very clear and recognizable
        style.configure("Category.Treeview.Heading",
                       font=("TkDefaultFont", 11, "bold"),
                       background="#34495e",
                       foreground="white",
                       borderwidth=1,
                       relief="raised")

        # Selection colors
        style.map("Category.Treeview",
                 background=[("selected", "#3498db")],
                 foreground=[("selected", "white")])

        # Create treeview for this column with professional styling
        columns = ("id", "name", "gst")
        tree = ttk.Treeview(column_frame, columns=columns, show="headings",
                           height=20, style="Category.Treeview")

        # Configure columns
        tree.column("id", width=0, stretch=False)  # Hidden ID column
        tree.column("name", width=280, anchor="w", minwidth=180)
        tree.column("gst", width=90, anchor="center", minwidth=70)

        # Configure headings with clear, bold text
        tree.heading("name", text="  Category Name", anchor="w")
        tree.heading("gst", text="GST %", anchor="center")

        # Add scrollbar
        scrollbar = ttk.Scrollbar(column_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        # Pack widgets
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Alternating row colors
        tree.tag_configure("oddrow", background="#f9f9f9")
        tree.tag_configure("evenrow", background="#ffffff")

        # Bind selection event
        tree.bind("<<TreeviewSelect>>", lambda e: self.on_category_select(tree))
        tree.bind("<Double-1>", lambda e: self.edit_category())
        tree.bind("<Button-1>", lambda e, t=tree: self._on_tree_click(e, t))

        return tree

    def _on_tree_click(self, event, tree):
        """Toggle deselection: a plain click on an already-selected row
        removes it from selection, instead of ttk's default (a plain
        click always resets selection to just that row, with no way to
        clear it). Needed so a category can be removed from a batch-GST
        selection - or a single selection cleared entirely - without
        having to click some other row first."""
        region = tree.identify("region", event.x, event.y)
        if region not in ("cell", "tree"):
            return
        item = tree.identify_row(event.y)
        if item and item in tree.selection():
            tree.selection_remove(item)
            return "break"

    def on_category_select(self, tree):
        """Handle category selection in a column"""
        selection = tree.selection()
        if selection:
            item = selection[0]
            values = tree.item(item, "values")
            if values:
                self.selected_category_id = values[0]  # ID is first column

    def load_categories(self):
        """Load categories into the three columns"""
        # Clear all trees
        for tree in [self.income_tree, self.expense_tree, self.balance_tree]:
            for item in tree.get_children():
                tree.delete(item)

        try:
            # Get all categories (already sorted alphabetically by name)
            categories = self.category_model.get_all_categories()

            # Separate categories by type
            income_categories = []
            expense_categories = []
            balance_categories = []

            for category in categories:
                category_type = category["type"]
                if category_type == "Revenue":
                    income_categories.append(category)
                elif category_type == "Expense":
                    expense_categories.append(category)
                else:  # Asset, Liability, Equity
                    balance_categories.append(category)

            # Sort each list alphabetically
            income_categories.sort(key=lambda x: x["name"])
            expense_categories.sort(key=lambda x: x["name"])
            balance_categories.sort(key=lambda x: x["name"])

            # Populate Income Categories
            for i, category in enumerate(income_categories):
                gst_text = f"{category.get('gst_percentage', 0.0):.0f}%"
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.income_tree.insert("", "end", values=(
                    category["id"],
                    category["name"],
                    gst_text
                ), tags=(row_tag,))

            # Populate Expense Categories
            for i, category in enumerate(expense_categories):
                gst_text = f"{category.get('gst_percentage', 0.0):.0f}%"
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.expense_tree.insert("", "end", values=(
                    category["id"],
                    category["name"],
                    gst_text
                ), tags=(row_tag,))

            # Populate Balance Sheet Categories
            for i, category in enumerate(balance_categories):
                gst_text = f"{category.get('gst_percentage', 0.0):.0f}%"
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.balance_tree.insert("", "end", values=(
                    category["id"],
                    category["name"],
                    gst_text
                ), tags=(row_tag,))

            # Show/hide empty state for each tree
            for tree, attr, msg in [
                (self.income_tree, '_empty_label_income', "No categories defined"),
                (self.expense_tree, '_empty_label_expense', "No categories defined"),
                (self.balance_tree, '_empty_label_balance', "No categories defined"),
            ]:
                if not tree.get_children():
                    if not hasattr(self, attr) or not getattr(self, attr):
                        label = ttk.Label(
                            tree.master,
                            text=msg,
                            font=("", 11),
                            foreground="gray"
                        )
                        setattr(self, attr, label)
                    getattr(self, attr).place(relx=0.5, rely=0.5, anchor="center")
                else:
                    if hasattr(self, attr) and getattr(self, attr):
                        getattr(self, attr).place_forget()

        except Exception as e:
            logger.exception("Failed to load categories")

            messagebox.showerror("Error", "Could not load categories. Please try again.")

    def add_category(self):
        """Show popup dialog to add a new category"""
        dialog = CategoryDialog(self, "Add Category", None, self.category_model)
        if dialog.result:
            self.load_categories()

    def edit_category(self):
        """Show popup dialog to edit selected category"""
        if not self.selected_category_id:
            messagebox.showerror("Error", "Please select a category to edit")
            return

        dialog = CategoryDialog(self, "Edit Category", self.selected_category_id, self.category_model)
        if dialog.result:
            self.load_categories()

    def delete_category(self):
        """Delete the selected category"""
        if not self.selected_category_id:
            messagebox.showerror("Error", "Please select a category to delete")
            return

        try:
            # Get category details
            category = self.category_model.get_category(self.selected_category_id)
            if not category:
                messagebox.showerror("Error", "Category not found")
                return

            category_name = category["name"]

            # Check if category is in use
            usage_count = self.category_model.get_category_usage(self.selected_category_id)
            if usage_count > 0:
                messagebox.showerror(
                    "Error",
                    f"Cannot delete category '{category_name}' because it is used in {usage_count} transactions."
                )
                return

            # Confirm deletion
            from model.application_settings import SettingsManager
            if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete category '{category_name}'?"):
                return

            # Delete category
            self.category_model.delete_category(self.selected_category_id)

            # Clear selection
            self.selected_category_id = None

            # Refresh category list
            self.load_categories()

            from view.components.notification_system import NotificationManager
            NotificationManager().show_toast(self.winfo_toplevel(), f"Deleted category '{category_name}'", style="success")

        except Exception as e:
            logger.exception("Failed to delete category")

            messagebox.showerror("Error", "Could not delete item. Please try again.")

    def _get_all_selected_category_ids(self):
        """Aggregate selected category IDs across all three columns.

        Each column is a separate Treeview with its own independent
        selection state (ctrl/shift-click already works within a column
        via ttk's default "extended" selectmode), so a batch action needs
        to check all three rather than just whichever one last fired
        <<TreeviewSelect>>.
        """
        category_ids = []
        for tree in (self.income_tree, self.expense_tree, self.balance_tree):
            for item_id in tree.selection():
                values = tree.item(item_id, "values")
                if values:
                    category_ids.append(values[0])
        return category_ids

    def batch_set_gst(self):
        """Set GST % for every selected category across all three columns.

        Setting GST one category at a time is time-consuming - this
        applies one value to as many categories as are selected in a
        single step, reusing update_gst_percentage() (validated range,
        audit trail) per category rather than a new bulk-SQL path.
        """
        category_ids = self._get_all_selected_category_ids()
        if not category_ids:
            messagebox.showerror("Error", "Please select one or more categories to update")
            return

        count = len(category_ids)
        dialog = BatchGstDialog(self, count)
        if dialog.result is None:
            return
        gst_percentage = dialog.result

        updated = 0
        failed = 0
        for category_id in category_ids:
            try:
                self.category_model.update_gst_percentage(category_id, gst_percentage)
                updated += 1
            except Exception as e:
                logger.exception(f"Failed to update GST for category {category_id}")
                failed += 1

        self.load_categories()

        if failed:
            messagebox.showwarning(
                "Partial Update",
                f"Updated {updated} of {count} categories.\n\n"
                f"Failed: {failed}. See the log for details.")
        else:
            from view.components.notification_system import NotificationManager
            NotificationManager().show_toast(
                self.winfo_toplevel(),
                f"Updated GST to {gst_percentage:.0f}% for {updated} "
                f"categor{'y' if updated == 1 else 'ies'}",
                style="success")


class BatchGstDialog:
    """Styled prompt for entering one GST % to apply to several selected
    categories at once - replaces the generic OS-native
    simpledialog.askstring() dialog, which didn't match this screen's
    ttkbootstrap styling (font, buttons, colors) or give inline
    validation feedback the way CategoryDialog's own GST field does.
    """

    def __init__(self, parent, category_count):
        self.result = None
        self.dialog = create_modal_dialog(parent, "Batch Set GST %", 380, 200)

        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        noun = "category" if category_count == 1 else "categories"
        ttk.Label(
            main_frame, text=f"Apply GST % to {category_count} selected {noun}:",
            font=("TkDefaultFont", 10, "bold")
        ).pack(anchor="w", pady=(0, 10))

        self.gst_var = tk.StringVar(value="0")
        gst_entry = ttk.Entry(main_frame, textvariable=self.gst_var, font=("TkDefaultFont", 11))
        gst_entry.pack(fill="x")
        gst_entry.focus()
        gst_entry.select_range(0, tk.END)
        gst_entry.bind("<Return>", lambda e: self._apply())

        self.error_var = tk.StringVar()
        ttk.Label(main_frame, textvariable=self.error_var, foreground="red",
                  font=("TkDefaultFont", 9)).pack(anchor="w", pady=(5, 0))

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(15, 0))
        ttk.Button(button_frame, text="Apply", command=self._apply,
                   bootstyle=SUCCESS, width=10).pack(side="right")
        ttk.Button(button_frame, text="Cancel", command=self._cancel,
                   bootstyle=SECONDARY, width=10).pack(side="right", padx=(0, 5))

        self.dialog.protocol("WM_DELETE_WINDOW", self._cancel)
        self.dialog.bind("<Escape>", lambda e: self._cancel())
        self.dialog.wait_window()

    def _apply(self):
        try:
            gst_percentage = float(self.gst_var.get().strip())
            if gst_percentage < 0 or gst_percentage > 100:
                raise ValueError
        except ValueError:
            self.error_var.set("Enter a number between 0 and 100")
            return
        self.result = gst_percentage
        self.dialog.destroy()

    def _cancel(self):
        self.result = None
        self.dialog.destroy()


class CategoryDialog(tk.Toplevel):
    """Professional popup dialog for adding/editing categories"""

    def __init__(self, parent, title, category_id, category_model):
        super().__init__(parent)
        self.title(title)
        self.category_id = category_id
        self.category_model = category_model
        self.result = None

        # Make dialog modal
        self.transient(parent)
        self.grab_set()

        # Set larger, professional size and prevent accidental shrinking so buttons are always visible
        # Increased height to ensure footer buttons and help text are not clipped on different platforms
        self.geometry("560x420")
        self.minsize(520, 380)

        # Center the dialog on parent window
        self.update_idletasks()
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
        dialog_w = self.winfo_width()
        dialog_h = self.winfo_height()
        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2
        self.geometry(f"+{x}+{y}")

        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())

        # Create widgets
        self.create_widgets()

        # Load category data if editing
        if category_id:
            self.load_category_data()

        # Wait for dialog to close
        self.wait_window()

    def create_widgets(self):
        """Create professional dialog widgets"""
        main_frame = ttk.Frame(self, padding=30)
        main_frame.pack(fill="both", expand=True)

        # Configure grid column weights
        main_frame.columnconfigure(1, weight=1)

        # Category Name
        ttk.Label(main_frame, text="Category Name:", font=("TkDefaultFont", 11, "bold")).grid(
            row=0, column=0, sticky="w", pady=12, padx=(0, 15)
        )
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(main_frame, textvariable=self.name_var, font=("TkDefaultFont", 11))
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=12)
        self.name_entry.focus()

        # Category Type
        ttk.Label(main_frame, text="Category Type:", font=("TkDefaultFont", 11, "bold")).grid(
            row=1, column=0, sticky="w", pady=12, padx=(0, 15)
        )
        self.type_var = tk.StringVar()
        self.type_display_var = tk.StringVar()
        self.type_display_var.trace_add("write", self._on_type_display_changed)
        self.type_combo = ttk.Combobox(
            main_frame, textvariable=self.type_display_var,
            values=[label for _, label in CATEGORY_TYPE_OPTIONS],
            state="readonly", font=("TkDefaultFont", 11)
        )
        self.type_combo.grid(row=1, column=1, sticky="ew", pady=12)
        self.type_display_var.set(CATEGORY_TYPE_VALUE_TO_LABEL["Expense"])

        # GST Percentage
        ttk.Label(main_frame, text="GST %:", font=("TkDefaultFont", 11, "bold")).grid(
            row=2, column=0, sticky="w", pady=12, padx=(0, 15)
        )
        self.gst_var = tk.StringVar(value="0")
        self.gst_entry = ttk.Entry(main_frame, textvariable=self.gst_var, font=("TkDefaultFont", 11))
        self.gst_entry.grid(row=2, column=1, sticky="ew", pady=12)

        # Help text for GST
        help_text = ttk.Label(main_frame, text="Enter GST percentage (0-100%)",
                             font=("TkDefaultFont", 9), foreground="gray")
        help_text.grid(row=3, column=1, sticky="w", pady=(0, 10))

        # Error message
        self.error_var = tk.StringVar()
        error_label = ttk.Label(main_frame, textvariable=self.error_var, foreground="red",
                               font=("TkDefaultFont", 10, "bold"))
        error_label.grid(row=4, column=0, columnspan=2, sticky="ew", pady=10)

        # Buttons with professional styling
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=(10, 0))

        self.save_btn = ttk.Button(button_frame, text="Save", command=self.save, bootstyle=SUCCESS, width=10)
        self.save_btn.pack(side="left", padx=5, pady=5)
        ttk.Button(button_frame, text="Cancel", command=self.cancel, bootstyle=SECONDARY, width=10).pack(
            side="left", padx=5, pady=5
        )

        # Configure grid
        main_frame.columnconfigure(1, weight=1)

    def _on_type_display_changed(self, *_args):
        """Keep the raw stored type in sync with the friendly dropdown label."""
        label = self.type_display_var.get()
        self.type_var.set(CATEGORY_TYPE_LABEL_TO_VALUE.get(label, label))

    def load_category_data(self):
        """Load existing category data for editing"""
        try:
            category = self.category_model.get_category(self.category_id)
            if category:
                self.name_var.set(category["name"])
                # Setting the display var triggers _on_type_display_changed,
                # which keeps type_var (the raw stored value) in sync.
                self.type_display_var.set(
                    CATEGORY_TYPE_VALUE_TO_LABEL.get(category["type"], category["type"]))
                self.gst_var.set(str(category.get("gst_percentage", 0.0)))
        except Exception as e:
            logger.exception("Failed to load category")

            messagebox.showerror("Error", "Could not load category details. Please try again.")
            self.destroy()

    def save(self):
        """Save the category"""
        self.save_btn.config(state="disabled")
        # Clear error
        self.error_var.set("")

        # Validate inputs
        name = self.name_var.get().strip()
        category_type = self.type_var.get()
        gst_str = self.gst_var.get().strip()

        if not name:
            self.error_var.set("Category name is required")
            self.save_btn.config(state="normal")
            return

        if not category_type:
            self.error_var.set("Category type is required")
            self.save_btn.config(state="normal")
            return

        # Validate GST percentage
        try:
            gst_percentage = float(gst_str) if gst_str else 0.0
            if gst_percentage < 0 or gst_percentage > 100:
                self.error_var.set("GST percentage must be between 0 and 100")
                self.save_btn.config(state="normal")
                return
        except ValueError:
            self.error_var.set("GST percentage must be a valid number")
            self.save_btn.config(state="normal")
            return

        try:
            if self.category_id:
                # Update existing category
                self.category_model.update_category(
                    category_id=self.category_id,
                    name=name,
                    category_type=category_type,
                    gst_percentage=gst_percentage
                )
                from view.components.notification_system import NotificationManager
                NotificationManager().show_toast(self.winfo_toplevel(), f"Updated category: {name}", style="success")
            else:
                # Create new category
                self.category_model.create_category(
                    name=name,
                    category_type=category_type,
                    gst_percentage=gst_percentage
                )
                from view.components.notification_system import NotificationManager
                NotificationManager().show_toast(self.winfo_toplevel(), f"Added new category: {name}", style="success")

            self.result = True
            self.master.focus_set()
            self.destroy()

        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")
            if self.winfo_exists():
                self.save_btn.config(state="normal")

    def cancel(self):
        """Cancel the dialog"""
        self.result = False
        self.master.focus_set()
        self.destroy()
