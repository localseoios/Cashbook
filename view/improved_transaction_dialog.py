import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime
import logging
logger = logging.getLogger(__name__)

from model.category import Category
from model.account import Account
from model.gst_calculator import GSTCalculator
from utils.autocomplete_mixin import CategoryAutocompleteMixin
from utils.currency_utils import format_currency
from view.components.date_picker import DatePicker


class ImprovedTransactionDialog(CategoryAutocompleteMixin):
    """
    Improved transaction dialog that matches the system perfectly.
    Supports both Add and Edit modes with auto-categorization integration.
    """
    
    def __init__(self, parent, transaction_manager, mode="add", transaction_data=None):
        self.parent = parent
        self.transaction_manager = transaction_manager
        self.mode = mode  # "add" or "edit"
        self.transaction_data = transaction_data or {}
        self.result = None
        
        # Initialize models
        self.category_model = Category(transaction_manager.db_path)
        self.account_model = Account(transaction_manager.db_path)
        
        # Variables
        self.date_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.description_var = tk.StringVar()
        self.type_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.account_var = tk.StringVar()
        self.reconciled_var = tk.BooleanVar()
        
        # Data storage
        self.categories = {}
        self._category_records = []
        self._available_categories = []
        self._category_labels_by_id = {}
        self._category_type_by_label = {}
        self._category_rates_by_id = {}
        self.accounts = {}
        
        # Create dialog
        self.create_dialog()
        self.load_data()
        self.populate_fields()
        self._initial_state = self._form_snapshot()
    
    def create_dialog(self):
        """Create the transaction dialog"""
        title = "Edit Transaction" if self.mode == "edit" else "Add New Transaction"

        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(title)
        self.dialog.resizable(True, True)  # Allow resizing
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # A compact, predictable form rather than a window that takes up
        # two thirds of a large desktop display.
        self.dialog.minsize(520, 560)
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_w = self.parent.winfo_width()
        parent_h = self.parent.winfo_height()
        dialog_w = min(680, max(520, int(parent_w * 0.8)))
        dialog_h = min(640, max(560, int(parent_h * 0.8)))
        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2
        self.dialog.geometry(f"{dialog_w}x{dialog_h}+{x}+{y}")

        self.dialog.protocol("WM_DELETE_WINDOW", self.cancel)
        self.dialog.bind("<Escape>", lambda e: self.cancel())

        main_frame = ttk.Frame(self.dialog, padding=22)
        main_frame.pack(fill="both", expand=True)
        
        # Header
        self.create_header(main_frame)
        
        # Form
        self.create_form(main_frame)
        
        self.error_var = tk.StringVar()
        error_label = ttk.Label(main_frame, textvariable=self.error_var,
                                foreground="#a33b3b", wraplength=580)
        error_label.pack(fill="x", pady=(0, 4))
        self.create_buttons(main_frame)

        self.date_entry.focus_set()

    def create_header(self, parent):
        """Create header section"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 14))

        # Title
        title_text = "Edit Transaction Details" if self.mode == "edit" else "Add New Transaction"

        title_label = ttk.Label(
            header_frame,
            text=title_text,
            font=("TkDefaultFont", 16, "bold")
        )
        title_label.pack(anchor="w")
        
        # Info label
        info_text = "Modify transaction information below" if self.mode == "edit" else "Fill in the transaction details below"
        info_label = ttk.Label(
            header_frame, 
            text=info_text, 
            font=("TkDefaultFont", 10),
            foreground="gray"
        )
        info_label.pack(anchor="w", pady=(4, 10))
        ttk.Separator(header_frame, orient="horizontal", bootstyle=PRIMARY).pack(fill="x")
    
    def create_form(self, parent):
        """A compact two-column form with a full-width category search."""
        form = ttk.Frame(parent)
        form.pack(fill="both", expand=True)
        form.columnconfigure(0, weight=1, uniform="transaction_fields")
        form.columnconfigure(1, weight=1, uniform="transaction_fields")
        form.rowconfigure(3, weight=1)

        def field(label, row, column, span=1):
            group = ttk.Frame(form)
            group.grid(row=row, column=column, columnspan=span, sticky="nsew",
                       padx=(0, 10) if column == 0 and span == 1 else (10, 0) if column == 1 else 0,
                       pady=(0, 13))
            ttk.Label(group, text=label, font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(0, 5))
            return group

        date_group = field("Date", 0, 0)
        date_input = ttk.Frame(date_group)
        date_input.pack(fill="x")
        self.date_entry = ttk.Entry(date_input, textvariable=self.date_var)
        self.date_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(date_input, text="Calendar", command=self._open_date_picker,
                   bootstyle=SECONDARY).pack(side="left", padx=(7, 0))
        ttk.Label(date_group, text="YYYY-MM-DD", foreground="#687d94",
                  font=("TkDefaultFont", 9)).pack(anchor="w", pady=(4, 0))

        amount_group = field("Amount", 0, 1)
        self.amount_entry = ttk.Entry(amount_group, textvariable=self.amount_var)
        self.amount_entry.pack(fill="x")
        self.amount_entry.bind("<FocusOut>", lambda e: self._validate_numeric(self.amount_entry, "Amount"))
        self.amount_entry.bind("<FocusOut>", self._format_amount, add="+")
        ttk.Label(amount_group, text="Enter a positive amount", foreground="#687d94",
                  font=("TkDefaultFont", 9)).pack(anchor="w", pady=(4, 0))

        type_group = field("Type", 1, 0)
        self.type_combo = ttk.Combobox(type_group, textvariable=self.type_var,
                                       values=["income", "expense", "transfer"], state="readonly")
        self.type_combo.pack(fill="x")
        self.type_combo.bind("<<ComboboxSelected>>", lambda e: self._on_type_change())

        account_group = field("Account", 1, 1)
        self.account_combo = ttk.Combobox(account_group, textvariable=self.account_var, state="readonly")
        self.account_combo.pack(fill="x")

        category_group = field("Category", 2, 0, span=2)
        category_input = ttk.Frame(category_group)
        category_input.pack(fill="x")
        self.category_combo = ttk.Entry(category_input, textvariable=self.category_var)
        self.category_combo.pack(side="left", fill="x", expand=True)
        ttk.Button(category_input, text="Browse", command=self._show_category_choices,
                   bootstyle=SECONDARY).pack(side="left", padx=(7, 0))
        self.category_combo.bind("<KeyRelease>", self._on_category_keyrelease)
        self.category_combo.bind("<Up>", self._on_category_arrow)
        self.category_combo.bind("<Down>", self._on_category_arrow)
        self.category_combo.bind("<Return>", self._on_category_enter)
        ttk.Label(category_group, text="Type a name to see suggestions; leave blank to keep it uncategorized.",
                  foreground="#687d94", font=("TkDefaultFont", 9)).pack(anchor="w", pady=(4, 0))
        self.gst_preview_var = tk.StringVar(value="Choose a category to see GST")
        ttk.Label(category_group, textvariable=self.gst_preview_var,
                  foreground="#22558d", font=("TkDefaultFont", 9, "bold")).pack(anchor="w", pady=(5, 0))
        self.category_var.trace_add('write', lambda *_: self._update_gst_preview())
        self.amount_var.trace_add('write', lambda *_: self._update_gst_preview())

        description_group = field("Description", 3, 0, span=2)
        description_frame = ttk.Frame(description_group)
        description_frame.pack(fill="both", expand=True)
        self.description_text = tk.Text(description_frame, height=4, wrap="word", font=("TkDefaultFont", 10),
                                        bd=1, relief="solid", highlightthickness=1,
                                        highlightbackground="#d5dee5", highlightcolor="#3f7fe8")
        desc_scrollbar = ttk.Scrollbar(description_frame, orient="vertical", command=self.description_text.yview)
        self.description_text.configure(yscrollcommand=desc_scrollbar.set)
        self.description_text.pack(side="left", fill="both", expand=True)
        desc_scrollbar.pack(side="right", fill="y")

        if self.mode == "add":
            placeholder = "Enter transaction description..."
            self.description_text.insert("1.0", placeholder)
            self.description_text.tag_add("placeholder", "1.0", "end")
            self.description_text.tag_configure("placeholder", foreground="#8492a0")

            def on_focus_in(_event):
                if self.description_text.get("1.0", "end-1c") == placeholder:
                    self.description_text.delete("1.0", "end")

            def on_focus_out(_event):
                if not self.description_text.get("1.0", "end-1c").strip():
                    self.description_text.insert("1.0", placeholder)
                    self.description_text.tag_add("placeholder", "1.0", "end")

            self.description_text.bind("<FocusIn>", on_focus_in)
            self.description_text.bind("<FocusOut>", on_focus_out)

        reconciled = ttk.Checkbutton(form, text="Mark as reconciled", variable=self.reconciled_var)
        reconciled.grid(row=4, column=0, columnspan=2, sticky="w", pady=(0, 8))

    def create_buttons(self, parent):
        """Create action buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill="x", pady=(8, 0))

        # Cancel button
        cancel_btn = ttk.Button(
            button_frame,
            text="Cancel",
            command=self.cancel,
            bootstyle=SECONDARY,
            width=15
        )
        cancel_btn.pack(side="right", padx=(10, 0))

        # Save button
        save_text = "Update Transaction" if self.mode == "edit" else "Add Transaction"
        self.save_btn = ttk.Button(
            button_frame,
            text=save_text,
            command=self.save_transaction,
            bootstyle=PRIMARY,
            width=20
        )
        self.save_btn.pack(side="right")
    
    def load_data(self):
        """Load categories and accounts"""
        try:
            # Load categories
            self._category_records = self.category_model.get_all_categories()
            self.categories = {}
            self._category_labels_by_id = {}
            self._category_type_by_label = {}
            self._category_rates_by_id = {}
            for category in self._category_records:
                label = f"{category['name']} ({category['type']})"
                if label in self.categories:
                    label = f"{label} · #{category['id']}"
                self.categories[label] = category['id']
                self._category_labels_by_id[category['id']] = label
                self._category_type_by_label[label] = category['type']
                self._category_rates_by_id[category['id']] = category.get('gst_percentage', 0) or 0
            self._update_category_list_by_type(self.type_var.get())

            # Load accounts
            accounts = self.account_model.get_all_accounts()
            self.accounts = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
            account_names = list(self.accounts.keys())
            self.account_combo.config(values=account_names)

        except Exception as e:
            self.error_var.set(f"Error loading data: {str(e)}")
    
    def populate_fields(self):
        """Populate fields with existing data (for edit mode)"""
        if self.mode == "edit" and self.transaction_data:
            # Set basic fields
            self.date_var.set(self.transaction_data.get('date', ''))
            try:
                self.amount_var.set(f"{float(self.transaction_data.get('amount', 0)):,.2f}")
            except (ValueError, TypeError):
                self.amount_var.set("0.00")
            self.type_var.set(self.transaction_data.get('type', 'expense'))
            self._update_category_list_by_type(self.type_var.get())
            self.reconciled_var.set(bool(self.transaction_data.get('reconciled', 0)))
            
            # Set description
            description = self.transaction_data.get('description', '')
            self.description_text.delete("1.0", "end")
            self.description_text.insert("1.0", description)
            
            # Set account
            account_id = self.transaction_data.get('account_id')
            if account_id:
                for account_name, acc_id in self.accounts.items():
                    if acc_id == account_id:
                        self.account_var.set(account_name)
                        break
            
            # Set category
            category_id = self.transaction_data.get('category_id')
            if category_id in self._category_labels_by_id:
                self.category_var.set(self._category_labels_by_id[category_id])
        else:
            # Set defaults for add mode
            self.date_var.set(datetime.now().strftime("%Y-%m-%d"))
            self.type_var.set("expense")
            self._update_category_list_by_type("expense")
            self.amount_var.set("0.00")
            
            # Set default account if only one exists
            if len(self.accounts) == 1:
                self.account_var.set(list(self.accounts.keys())[0])
        self._update_gst_preview()
    
    def validate_input(self):
        """Validate user input"""
        try:
            # Validate date
            date_str = self.date_var.get().strip()
            if not date_str:
                raise ValueError("Date is required")
            
            # Try to parse date
            datetime.strptime(date_str, "%Y-%m-%d")
            
            # Validate amount
            amount_str = self.amount_var.get().strip().replace(",", "")
            try:
                amount = float(amount_str)
            except (ValueError, TypeError):
                raise ValueError("Amount must be a valid number")
            if amount <= 0:
                raise ValueError("Amount must be greater than zero")
            
            # Validate type
            transaction_type = self.type_var.get()
            if transaction_type not in ["income", "expense", "transfer"]:
                raise ValueError("Please select a valid transaction type")
            
            # Validate account
            account_name = self.account_var.get()
            if not account_name or account_name not in self.accounts:
                raise ValueError("Please select a valid account")
            
            # Description is optional but get it (ignore placeholder text)
            description = self.description_text.get("1.0", "end-1c").strip()
            if description == "Enter transaction description...":
                description = ""
            
            # Category is optional
            category_name = self.category_var.get().strip()
            category_id = self._category_id_from_text(category_name)
            if category_name and category_id is None:
                raise ValueError("Choose a category from the suggestions, or clear the field.")
            
            return {
                'date': date_str,
                'amount': amount,
                'type': transaction_type,
                'account_id': self.accounts[account_name],
                'description': description,
                'category_id': category_id,
                'reconciled': int(self.reconciled_var.get())
            }
            
        except ValueError as e:
            raise e
        except Exception as e:
            raise ValueError(f"Invalid input: {str(e)}")
    
    def save_transaction(self):
        """Save the transaction"""
        self.save_btn.config(state="disabled")
        try:
            # Clear previous errors
            self.error_var.set("")

            # Validate input
            data = self.validate_input()

            if self.mode == "edit":
                # Update existing transaction
                transaction_id = self.transaction_data['id']
                self.transaction_manager.edit_transaction_fields(
                    transaction_id=transaction_id,
                    date=data['date'],
                    amount=data['amount'],
                    account_id=data['account_id'],
                    description=data['description'],
                    category_id=data['category_id'],
                    type_name=data['type'],
                    reconciled=data['reconciled']
                )

                self.result = {
                    'action': 'updated',
                    'transaction_id': transaction_id,
                    'data': data
                }

            else:
                # Add new transaction
                transaction_id = self.transaction_manager.add_transaction(
                    date=data['date'],
                    amount=data['amount'],
                    account_id=data['account_id'],
                    description=data['description'],
                    category_id=data['category_id'],
                    type_name=data['type'],
                    reconciled=data['reconciled']
                )

                self.result = {
                    'action': 'added',
                    'transaction_id': transaction_id,
                    'data': data
                }

            # Close dialog
            self.hide_autocomplete()
            self.parent.focus_set()
            self.dialog.destroy()

        except ValueError as e:
            self.error_var.set(str(e))
            if self.dialog.winfo_exists():
                self.save_btn.config(state="normal")
        except Exception as e:
            self.error_var.set(f"Failed to save transaction: {str(e)}")
            if self.dialog.winfo_exists():
                self.save_btn.config(state="normal")

    def _on_type_change(self):
        """Handle transaction type change - update category list"""
        try:
            transaction_type = self.type_var.get()
            self.category_var.set("")  # Clear current selection
            self._update_category_list_by_type(transaction_type)
            self.category_combo.focus()
        except Exception as e:
            logger.error(f"Error on type change: {e}")

    def _category_id_from_text(self, text):
        """Resolve a chosen label or an unambiguous exact category name."""
        if not text:
            return None
        if text in self.categories:
            return self.categories[text]
        matches = [cat['id'] for cat in self._category_records
                   if cat['name'].casefold() == text.casefold()]
        return matches[0] if len(matches) == 1 else None

    def _update_gst_preview(self):
        """Show the tax treatment while a transaction is being coded."""
        if not hasattr(self, 'gst_preview_var'):
            return
        category_id = self._category_id_from_text(self.category_var.get().strip())
        if category_id is None:
            self.gst_preview_var.set("Choose a category to see GST")
            return
        rate = self._category_rates_by_id.get(category_id, 0)
        try:
            amount = float(self.amount_var.get().strip().replace(',', ''))
        except (ValueError, TypeError):
            self.gst_preview_var.set(f"GST {rate:g}% · enter an amount to preview")
            return
        gst = GSTCalculator.calculate_gst_inclusive(amount, rate)['gst_amount']
        self.gst_preview_var.set(
            f"GST {rate:g}% · {format_currency(gst, self.transaction_manager.db_path)}"
        )

    def _update_category_list_by_type(self, transaction_type):
        """Put relevant types first while keeping all categories searchable."""
        try:
            related = {
                'income': {'income', 'revenue', 'sales', 'other income'},
                'expense': {'expense'},
                'transfer': {'balance sheet', 'asset', 'liability'},
            }.get(transaction_type.lower(), set())
            self._available_categories = sorted(
                self.categories,
                key=lambda label: (
                    (self._category_type_by_label[label]).casefold() not in related,
                    label.casefold(),
                ),
            )
            self.hide_autocomplete()
        except Exception as e:
            logger.error(f"Error updating category list: {e}")

    def _show_category_choices(self):
        """Browse the same choices offered while typing."""
        if not self._available_categories:
            self.error_var.set("No categories are available for this company.")
            return
        self.show_autocomplete(self._available_categories,
                               self.category_combo, self.category_var)
        self.category_combo.focus_set()

    def _on_category_keyrelease(self, event):
        """Handle keyboard input for category search"""
        self.autocomplete_keypress(event, self.category_combo, self._on_category_search)

    def _on_category_search(self):
        """Handle category search with fuzzy matching"""
        try:
            try:
                search_text = self.category_combo.get()
            except Exception:
                search_text = self.category_var.get()

            query = search_text.strip().casefold()
            direct_matches = [label for label in self._available_categories
                              if query and query in label.casefold()]
            candidates = direct_matches or self._available_categories
            self.filter_and_show(search_text, candidates,
                                 self.category_combo, self.category_var)
        except Exception as e:
            logger.error(f"Error in category search: {e}")

    def _on_category_arrow(self, event):
        """Handle arrow key navigation in category autocomplete popup"""
        return self.autocomplete_arrow(event, self.category_combo, self.category_var)

    def _on_category_enter(self, event):
        """Handle Enter key in category field"""
        # No selectable_list needed — just accept popup selection or hide
        available = getattr(self, '_available_categories', [])
        return self.autocomplete_enter(event, available,
                                       self.category_combo, self.category_var)

    def _validate_numeric(self, entry, field_name="Value"):
        """Validate that entry contains a valid number on focus out."""
        val = entry.get().strip()
        if val and val != "":
            try:
                float(val.replace(",", ""))
                entry.configure(bootstyle="default")
            except ValueError:
                entry.configure(bootstyle="danger")
        else:
            entry.configure(bootstyle="default")

    def _open_date_picker(self):
        """Open a calendar date picker for the date field"""
        try:
            current_date_str = self.date_var.get().strip()
            try:
                initial_date = datetime.strptime(current_date_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                initial_date = datetime.now().date()

            def on_date_selected(selected_date):
                self.date_var.set(selected_date.strftime("%Y-%m-%d"))

            picker = DatePicker(
                self.dialog,
                initial_date=initial_date,
                command=on_date_selected
            )
            picker.show_calendar()
        except Exception as e:
            logger.error(f"Error opening date picker: {e}")

    def _format_amount(self, event=None):
        """Format the amount field with currency formatting on focus out"""
        val = self.amount_entry.get().strip().replace(",", "")
        if val:
            try:
                formatted = f"{float(val):,.2f}"
                self.amount_var.set(formatted)
            except ValueError:
                pass

    def _has_unsaved_changes(self):
        """Ask about unsaved changes only when a field actually changed."""
        return self._form_snapshot() != getattr(self, '_initial_state', self._form_snapshot())

    def _form_snapshot(self):
        description = self.description_text.get("1.0", "end-1c").strip()
        if description == "Enter transaction description...":
            description = ""
        return (self.date_var.get(), self.amount_var.get().replace(',', ''), self.type_var.get(),
                self.account_var.get(), self.category_var.get(),
                description,
                bool(self.reconciled_var.get()))

    def cancel(self):
        """Cancel the dialog, prompting if unsaved changes exist"""
        if self._has_unsaved_changes():
            from tkinter import messagebox
            result = messagebox.askyesno(
                "Unsaved Changes",
                "You have unsaved changes. Discard and close?",
                parent=self.dialog
            )
            if not result:
                return
        self.result = None
        self.hide_autocomplete()
        self.parent.focus_set()
        self.dialog.destroy()

    def show(self):
        """Show the dialog and return result"""
        self.dialog.wait_window()
        return self.result
