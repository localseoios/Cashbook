import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime
import logging
logger = logging.getLogger(__name__)

from model.category import Category
from model.account import Account
from utils.autocomplete_mixin import CategoryAutocompleteMixin
from view.components.date_picker import DatePicker
from utils.tooltip_utils import add_tooltip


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
        self.accounts = {}
        
        # Create dialog
        self.create_dialog()
        self.load_data()
        self.populate_fields()
    
    def create_dialog(self):
        """Create the transaction dialog"""
        title = "Edit Transaction" if self.mode == "edit" else "Add New Transaction"

        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(title)
        self.dialog.resizable(True, True)  # Allow resizing
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Set minimum size; let the window manager size appropriately
        self.dialog.minsize(550, 600)

        # Center the dialog on the parent window using parent dimensions
        self.dialog.update_idletasks()
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_w = self.parent.winfo_width()
        parent_h = self.parent.winfo_height()
        # Use 65% of parent width/height as initial size, clamped to minsize
        dialog_w = max(550, int(parent_w * 0.65))
        dialog_h = max(600, int(parent_h * 0.75))
        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2
        self.dialog.geometry(f"+{x}+{y}")

        self.dialog.protocol("WM_DELETE_WINDOW", self.cancel)
        self.dialog.bind("<Escape>", lambda e: self.cancel())
        self.dialog.bind("<F1>", lambda e: self._show_help())

        # Main frame with less padding to fit more content
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header
        self.create_header(main_frame)
        
        # Form
        self.create_form(main_frame)
        
        # Buttons
        self.create_buttons(main_frame)
        
        # Error display
        self.error_var = tk.StringVar()
        error_label = ttk.Label(main_frame, textvariable=self.error_var, foreground="red", wraplength=600)
        error_label.pack(pady=(5, 5))

        self.date_entry.focus_set()

    def create_header(self, parent):
        """Create header section"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 20))

        # Title
        title_text = "Edit Transaction Details" if self.mode == "edit" else "Add New Transaction"

        title_label = ttk.Label(
            header_frame,
            text=title_text,
            font=("TkDefaultFont", 16, "bold")
        )
        title_label.pack(side="left")
        
        # Info label
        info_text = "Modify transaction information below" if self.mode == "edit" else "Fill in the transaction details below"
        info_label = ttk.Label(
            header_frame, 
            text=info_text, 
            font=("TkDefaultFont", 10),
            foreground="gray"
        )
        info_label.pack(side="left", padx=(15, 0))
    
    def create_form(self, parent):
        """Create form fields"""
        form_frame = ttk.Labelframe(parent, text="Transaction Details", padding=20)
        form_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Configure grid
        form_frame.grid_columnconfigure(1, weight=1)
        
        row = 0
        
        # Date field
        ttk.Label(form_frame, text="Date:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        date_frame = ttk.Frame(form_frame)
        date_frame.grid(row=row, column=1, sticky="w", pady=(0, 10))
        self.date_entry = ttk.Entry(date_frame, textvariable=self.date_var, width=20)
        self.date_entry.pack(side="left")
        date_btn = ttk.Button(date_frame, text="...", width=3,
                              command=lambda: self._open_date_picker())
        date_btn.pack(side="left", padx=(2, 0))
        add_tooltip(self.date_entry, "Transaction date (YYYY-MM-DD)")
        add_tooltip(date_btn, "Open date picker")

        # Add date format hint
        ttk.Label(form_frame, text="(YYYY-MM-DD)", font=("TkDefaultFont", 8), foreground="gray").grid(
            row=row, column=2, sticky="w", pady=(0, 10), padx=(10, 0)
        )
        row += 1

        # Amount field
        ttk.Label(form_frame, text="Amount:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        self.amount_entry = ttk.Entry(form_frame, textvariable=self.amount_var, width=20)
        self.amount_entry.grid(row=row, column=1, sticky="w", pady=(0, 10))
        self.amount_entry.bind("<FocusOut>", lambda e: self._validate_numeric(self.amount_entry, "Amount"))
        self.amount_entry.bind("<FocusOut>", self._format_amount, add="+")
        add_tooltip(self.amount_entry, "Transaction amount")

        # Add amount hint
        ttk.Label(form_frame, text="(Enter positive amount)", font=("TkDefaultFont", 8), foreground="gray").grid(
            row=row, column=2, sticky="w", pady=(0, 10), padx=(10, 0)
        )
        row += 1
        
        # Transaction type
        ttk.Label(form_frame, text="Type:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        type_combo = ttk.Combobox(
            form_frame,
            textvariable=self.type_var,
            values=["income", "expense", "transfer"],
            state="readonly",
            width=18
        )
        type_combo.grid(row=row, column=1, sticky="w", pady=(0, 10))
        type_combo.bind('<<ComboboxSelected>>', lambda e: self._on_type_change())
        add_tooltip(type_combo, "Select income, expense, or transfer")
        row += 1

        # Account selection
        ttk.Label(form_frame, text="Account:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )
        self.account_combo = ttk.Combobox(
            form_frame,
            textvariable=self.account_var,
            state="readonly",
            width=30
        )
        self.account_combo.grid(row=row, column=1, sticky="ew", pady=(0, 10))
        add_tooltip(self.account_combo, "Select the bank account")
        row += 1

        # Category selection with search capability
        ttk.Label(form_frame, text="Category:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=(0, 10), padx=(0, 15)
        )

        category_frame = ttk.Frame(form_frame)
        category_frame.grid(row=row, column=1, columnspan=2, sticky="ew", pady=(0, 10))
        category_frame.columnconfigure(0, weight=1)

        self.category_combo = ttk.Entry(
            category_frame,
            textvariable=self.category_var,
            width=30,
            font=("TkDefaultFont", 10)
        )
        self.category_combo.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        add_tooltip(self.category_combo, "Type to search categories")

        # Bind events for case-insensitive search
        self.category_combo.bind('<KeyRelease>', self._on_category_keyrelease)
        self.category_combo.bind('<Up>', self._on_category_arrow)
        self.category_combo.bind('<Down>', self._on_category_arrow)
        self.category_combo.bind('<Return>', self._on_category_enter)

        # Add category hint
        ttk.Label(form_frame, text="(Optional - can be auto-assigned)", font=("TkDefaultFont", 8), foreground="gray").grid(
            row=row, column=2, sticky="w", pady=(0, 10), padx=(10, 0)
        )
        row += 1

        # Description field
        ttk.Label(form_frame, text="Description:", font=("TkDefaultFont", 10, "bold")).grid(
            row=row, column=0, sticky="nw", pady=(0, 10), padx=(0, 15)
        )

        desc_frame = ttk.Frame(form_frame)
        desc_frame.grid(row=row, column=1, columnspan=2, sticky="nsew", pady=(0, 10))
        desc_frame.grid_columnconfigure(0, weight=1)
        desc_frame.grid_rowconfigure(0, weight=1)
        form_frame.grid_rowconfigure(row, weight=1)

        self.description_text = tk.Text(desc_frame, height=3, wrap="word", font=("TkDefaultFont", 9))
        desc_scrollbar = ttk.Scrollbar(desc_frame, orient="vertical", command=self.description_text.yview)
        self.description_text.configure(yscrollcommand=desc_scrollbar.set)

        self.description_text.grid(row=0, column=0, sticky="nsew")
        desc_scrollbar.grid(row=0, column=1, sticky="ns")
        add_tooltip(self.description_text, "Transaction description or notes")

        # Add placeholder text for new transactions
        if self.mode == "add":
            self.description_text.insert("1.0", "Enter transaction description...")
            self.description_text.tag_add("placeholder", "1.0", "end")
            self.description_text.tag_configure("placeholder", foreground="gray")

            def _on_desc_focus_in(event):
                if self.description_text.get("1.0", "end-1c") == "Enter transaction description...":
                    self.description_text.delete("1.0", "end")
                    self.description_text.tag_remove("placeholder", "1.0", "end")

            def _on_desc_focus_out(event):
                if not self.description_text.get("1.0", "end-1c").strip():
                    self.description_text.insert("1.0", "Enter transaction description...")
                    self.description_text.tag_add("placeholder", "1.0", "end")

            self.description_text.bind("<FocusIn>", _on_desc_focus_in)
            self.description_text.bind("<FocusOut>", _on_desc_focus_out)
        row += 1

        # Reconciled checkbox
        reconciled_frame = ttk.Frame(form_frame)
        reconciled_frame.grid(row=row, column=1, sticky="w", pady=(5, 0))

        reconciled_check = ttk.Checkbutton(
            reconciled_frame,
            text="Mark as reconciled",
            variable=self.reconciled_var
        )
        reconciled_check.pack(side="left")
        add_tooltip(reconciled_check, "Mark transaction as bank-reconciled")

        # Auto-categorization info
        if self.mode == "add":
            info_frame = ttk.Frame(parent)
            info_frame.pack(fill="x", pady=(5, 0))

            info_text = ("Smart Auto-Categorization: If you leave the category empty, "
                        "the system will automatically suggest categories based on similar transactions.")

            info_label = ttk.Label(
                info_frame,
                text=info_text,
                font=("TkDefaultFont", 9),
                foreground="blue",
                wraplength=600
            )
            info_label.pack()
    
    def create_buttons(self, parent):
        """Create action buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill="x", pady=(15, 10))

        # Cancel button
        cancel_btn = ttk.Button(
            button_frame,
            text="Cancel",
            command=self.cancel,
            bootstyle=SECONDARY,
            width=15
        )
        cancel_btn.pack(side="right", padx=(10, 0))
        add_tooltip(cancel_btn, "Discard changes and close (Escape)")

        # Save button
        save_text = "Update Transaction" if self.mode == "edit" else "Add Transaction"
        self.save_btn = ttk.Button(
            button_frame,
            text=save_text,
            command=self.save_transaction,
            bootstyle=SUCCESS,
            width=20
        )
        self.save_btn.pack(side="right")
        add_tooltip(self.save_btn, "Save transaction (Ctrl+S)")

    def load_data(self):
        """Load categories and accounts"""
        try:
            # Load categories
            categories = self.category_model.get_all_categories()
            self.categories = {cat['name']: cat['id'] for cat in categories}

            # Initialize category list (will be filtered by type when type is selected)
            category_names = sorted(self.categories.keys())
            self.category_combo.config(values=category_names)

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
            if category_id:
                for category_name, cat_id in self.categories.items():
                    if cat_id == category_id:
                        self.category_var.set(category_name)
                        break
        else:
            # Set defaults for add mode
            self.date_var.set(datetime.now().strftime("%Y-%m-%d"))
            self.type_var.set("expense")
            self.amount_var.set("0.00")
            
            # Set default account if only one exists
            if len(self.accounts) == 1:
                self.account_var.set(list(self.accounts.keys())[0])
    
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
            category_name = self.category_var.get()
            category_id = None
            if category_name and category_name in self.categories:
                category_id = self.categories[category_name]
            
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
                    type_name=data['type']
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

    def _update_category_list_by_type(self, transaction_type):
        """Update available categories cache based on transaction type"""
        try:
            categories = self.category_model.get_all_categories()

            # Filter categories by type
            filtered_categories = []
            for cat in categories:
                if cat['type'].lower() == transaction_type.lower():
                    filtered_categories.append(cat['name'])

            filtered_categories.sort()
            self._available_categories = filtered_categories
            self.hide_autocomplete()
        except Exception as e:
            logger.error(f"Error updating category list: {e}")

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

            available_categories = getattr(self, '_available_categories', None)
            if available_categories is None:
                transaction_type = self.type_var.get()
                categories = self.category_model.get_all_categories()
                if transaction_type:
                    available_categories = [cat['name'] for cat in categories
                                            if cat['type'].lower() == transaction_type.lower()]
                else:
                    available_categories = [cat['name'] for cat in categories]
                available_categories.sort()

            self.filter_and_show(search_text, available_categories,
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

    def _on_category_dropdown_click(self):
        """Legacy handler — no longer used with Entry-based editor"""
        pass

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
        """Check if form has been modified from initial state"""
        if self.mode == "add":
            if self.amount_var.get().strip() and self.amount_var.get().strip() != "0":
                return True
            desc = self.description_text.get("1.0", "end-1c").strip()
            if desc and desc != "Enter transaction description...":
                return True
            return False
        return True

    def _show_help(self):
        """Show context-sensitive help for transaction dialog"""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="transaction_dialog")
        except Exception:
            pass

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
        self.parent.focus_set()
        self.dialog.destroy()

    def show(self):
        """Show the dialog and return result"""
        self.dialog.wait_window()
        return self.result
