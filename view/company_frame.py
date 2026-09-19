import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog
import logging
logger = logging.getLogger(__name__)

import ttkbootstrap as ttk
from PIL import Image, ImageTk
from ttkbootstrap.constants import *
from model.account import Account
from model.category import Category
from model.service_manager import setup_auto_categorization
from view.components.date_picker import DatePicker
from utils.help_system import help_manager, HelpDialog, HelpMenuManager, GuidedTour
from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack
from model.application_settings import SettingsManager
from utils.autocomplete_mixin import CategoryAutocompleteMixin
from utils.tooltip_utils import add_tooltip
from utils.app_initialization import get_resource_path
from view.processing_dialog import ProcessingDialog
from view.mixins.context_menu_mixin import ContextMenuMixin
from utils.treeview_grid import apply_grid_style


class CompanyFrame(ContextMenuMixin, CategoryAutocompleteMixin, ResponsiveFrame):
    """Company window as a frame instead of a standalone window"""

    # Column name-to-index mapping for TreeView values tuple.
    # Update this single dict when columns change -all code references it.
    COL = {
        'id': 0, 'date': 1, 'type': 2, 'category': 3,
        'description': 4, 'income': 5, 'expense': 6, 'gst': 7, 'balance': 8,
    }
    # Reverse: index to column name
    COL_NAME = {v: k for k, v in COL.items()}

    def __init__(self, parent, company_name, transaction_manager, close_callback,
                 permission=None, company_id=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.permission = permission or "owner"  # Default full access for backwards compat
        self.company_id = company_id
        self.transaction_manager = transaction_manager
        self.close_callback = close_callback

        # Initialize models (cached -reuse everywhere, never re-instantiate)
        self.category_model = Category(transaction_manager.db_path)
        self.account_model = Account(transaction_manager.db_path)
        self.title = f"Cashbook - {company_name}"

        # Initialize currency support
        self.company_db_path = transaction_manager.db_path

        # Clear currency cache to ensure fresh data
        try:
            from model.currency_manager import currency_service
            currency_service.clear_cache()
        except Exception as e:
            logger.debug(f"Currency cache clear skipped: {e}")

        self.currency_symbol = self.get_company_currency_symbol()
        self.currency_code = self.get_company_currency_code()

        # State variables for panels
        self.search_panel_visible = False
        self.filter_panel_visible = False

        # Debounce timer for search
        self._search_after_id = None

        # Debounce timer for window-resize toolbar layout check
        self._resize_after_id = None

        # Track all pending after() callbacks for safe cancellation
        self._pending_after_ids = []

        # Initialize status variable early to prevent errors
        self.status_var = tk.StringVar(value="Ready")

        # Clear any cached categories to ensure fresh load
        self._cached_categories = None
        self._category_id_cache = None

        # Transaction query cache to avoid re-querying on Python-side filter changes
        self._filter_cache_key = None
        self._filter_cache_data = None

        # Split detail hover popup state
        self._split_popup = None
        self._split_popup_after_id = None
        self._split_details_cache_ref = {}
        self._split_popup_current_item = None

        # === PHASE 2: Notification System ===
        # Initialize notification components
        from view.components.notification_system import NotificationPanel, get_notification_manager
        self.notification_panel = NotificationPanel(self)
        self.notification_manager = get_notification_manager()
        self.notification_manager.set_notification_panel(self.notification_panel)

        self.create_widgets()

        # Enforce permission restrictions for non-owner users
        self._apply_permission_restrictions()

        # Setup auto-categorization service
        setup_auto_categorization(self.transaction_manager, self)

        # Load data asynchronously to improve startup performance
        self.after_idle(self.load_initial_data)
        self.setup_keyboard_shortcuts()

        # Setup responsive behavior for window resize
        self.bind("<Configure>", self.on_window_resize)

    def _apply_permission_restrictions(self):
        """Disable write and admin operations across CompanyFrame based on compiled RBAC permissions."""
        from security.rbac_manager import RBACManager
        from security.security_context import SecurityContext

        session = SecurityContext.get_current_session()
        is_admin_or_owner = (session and session.is_admin()) or getattr(self, 'permission', None) == "owner"

        if is_admin_or_owner:
            for attr in ('add_btn', 'edit_btn', 'delete_btn', 'import_tx_btn', 'accounts_btn', 'categories_btn', 'journal_btn', 'reconcile_btn', 'share_btn', 'import_co_btn', 'export_co_btn'):
                btn = getattr(self, attr, None)
                if btn:
                    btn.configure(state="normal")
            return

        user_id = session.user_id if session else None
        eff_perms = RBACManager.get_effective_permissions(user_id, getattr(self, 'company_id', None))

        # Check permissions for buttons
        perm_map = {
            'add_btn': 'transactions:create',
            'edit_btn': 'transactions:update',
            'delete_btn': 'transactions:delete',
            'import_tx_btn': 'transactions:import',
            'accounts_btn': 'accounts:manage',
            'categories_btn': 'categories:manage',
            'journal_btn': 'journal:post',
            'reconcile_btn': 'reconciliation:perform',
            'share_btn': 'company:share',
            'import_co_btn': 'company:share',
            'export_co_btn': 'company:share'
        }

        # Fallback to legacy string check if no atomic permissions compiled
        if not eff_perms and self.permission:
            if self.permission == "viewer":
                for attr in ('add_btn', 'edit_btn', 'delete_btn'):
                    btn = getattr(self, attr, None)
                    if btn:
                        btn.configure(state="disabled")
                self.title = f"Cashbook - {self.company_name} (View Only)"
            elif self.permission == "editor":
                btn = getattr(self, 'delete_btn', None)
                if btn:
                    btn.configure(state="disabled")
            return

        for attr, pcode in perm_map.items():
            btn = getattr(self, attr, None)
            if btn:
                if pcode not in eff_perms:
                    btn.configure(state="disabled")
                else:
                    btn.configure(state="normal")

        if 'transactions:update' not in eff_perms:
            self.title = f"Cashbook - {self.company_name} (View Only)"

    def _check_write_permission(self, permission_code="transactions:update", operation="modify"):
        """Check if current user has the required atomic permission. Shows warning if not."""
        from security.rbac_manager import RBACManager
        from security.security_context import SecurityContext

        session = SecurityContext.get_current_session()
        if (session and session.is_admin()) or getattr(self, 'permission', None) == "owner":
            return True

        user_id = session.user_id if session else None
        company_id = getattr(self, 'company_id', None)

        if not RBACManager.has_permission(user_id, permission_code, company_id):
            messagebox.showwarning(
                "Permission Denied",
                f"Your assigned role does not allow this operation ({operation}).\n"
                f"Required capability: '{permission_code}'.\n"
                f"Please contact a system administrator to request access."
            )
            return False
        return True

    def _safe_after(self, ms, callback, *args):
        """Schedule an after() callback and track it for safe cancellation."""
        after_id = self.after(ms, self._run_tracked_callback, callback, *args)
        self._pending_after_ids.append(after_id)
        return after_id

    def _run_tracked_callback(self, callback, *args):
        """Execute a tracked callback if the widget still exists."""
        try:
            if self.winfo_exists():
                callback(*args)
        except Exception as e:
            logger.debug(f"After callback skipped: {e}")

    def _cancel_all_pending(self):
        """Cancel all pending after() callbacks."""
        for after_id in self._pending_after_ids:
            try:
                self.after_cancel(after_id)
            except Exception:
                pass
        self._pending_after_ids.clear()
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
            self._search_after_id = None
        if self._split_popup_after_id is not None:
            try:
                self.after_cancel(self._split_popup_after_id)
            except Exception:
                pass
            self._split_popup_after_id = None
        if self._resize_after_id is not None:
            try:
                self.after_cancel(self._resize_after_id)
            except Exception:
                pass
            self._resize_after_id = None

    def destroy(self):
        """Clean up all pending callbacks before destroying the frame."""
        self._cancel_all_pending()
        super().destroy()

    def _show_error(self, title, user_message, exception=None):
        """Show user-friendly error and log technical details."""
        if exception:
            logger.error(f"{user_message}: {exception}", exc_info=True)
        messagebox.showerror(title, user_message)

    def get_company_currency_symbol(self):
        """Get currency symbol for this company"""
        try:
            from utils.currency_utils import get_currency_symbol
            return get_currency_symbol(self.company_db_path)
        except Exception as e:
            logger.debug(f"Currency symbol fallback: {e}")
            return "$"

    def get_company_currency_code(self):
        """Get currency code for company"""
        try:
            from utils.currency_utils import get_currency_code
            return get_currency_code(self.company_db_path)
        except Exception as e:
            logger.debug(f"Currency code fallback: {e}")
            return "NZD"

    def format_currency(self, amount, show_symbol=True):
        """Format amount with company currency"""
        try:
            from utils.currency_utils import format_currency
            return format_currency(amount, self.company_db_path, show_symbol)
        except Exception as e:
            logger.debug(f"Currency format fallback: {e}")
            # Fallback formatting
            if show_symbol:
                return f"{self.currency_symbol}{amount:,.2f}"
            else:
                return f"{amount:,.2f}"

    def load_initial_data(self):
        """Load initial data asynchronously for better performance"""
        try:
            # Check if there's a default account set
            default_account_id = self.account_model.get_default_account()

            if default_account_id:
                # Load default account in the switcher
                self.load_default_account(default_account_id)
            else:
                # Load all transactions normally
                self.load_transactions_optimized()

            # Update summary after transactions are loaded
            self.after(100, self.update_summary)
        except Exception as e:
            logger.error(f"Error loading initial data: {e}")
            # Fallback to regular loading
            self.load_transactions()
            self.update_summary()

    def load_default_account(self, account_id):
        """Load the default account in the account switcher"""
        try:
            accounts = self.account_model.get_all_accounts()

            # Find the account name for the default account ID
            default_account = next((a for a in accounts if a["id"] == account_id), None)

            if default_account and hasattr(self, 'quick_account_var'):
                # Set the account switcher to the default account
                self.quick_account_var.set(default_account["name"])

                # Trigger the filter to load transactions for this account
                self.quick_filter_by_account(account_id)
            else:
                # Default account not found or switcher not ready, load all
                self.load_transactions_optimized()
        except Exception as e:
            logger.error(f"Error loading default account: {e}")
            # Fallback to loading all transactions
            self.load_transactions_optimized()

    def load_icon(self, path, size=None):
        """Load an icon from the specified path and resize if needed"""
        try:
            absolute_path = get_resource_path(path)
            img = Image.open(absolute_path)
            if size:
                img = img.resize(size, Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception as e:
            logger.debug(f"Could not load image: {path}")
            return None

    def load_toolbar_icons(self):
        """Load all toolbar icons for different sections"""
        icon_size = (32, 32)  # Standard size for toolbar icons - adjusted to prevent cutoff

        # Transaction icons
        self.add_icon = self.load_icon("resources/Transaction/icons8-add-48.png", icon_size)
        self.edit_icon = self.load_icon("resources/Transaction/icons8-edit-48.png", icon_size)
        self.delete_icon = self.load_icon("resources/Transaction/icons8-delete-48.png", icon_size)

        # Data Management icons
        self.accounts_icon = self.load_icon("resources/Data Management/icons8-bank-account-48.png", icon_size)
        self.categories_icon = self.load_icon("resources/Data Management/icons8-categories-48.png", icon_size)
        self.dashboard_icon = self.load_icon("resources/Data Management/icons8-dashboard-48.png", icon_size)

        # Operations icons
        self.journal_icon = self.load_icon("resources/Operations/icons8-journal-48.png", icon_size)
        self.reconcile_icon = self.load_icon("resources/Operations/icons8-reconcile-48.png", icon_size)
        self.split_icon = self.load_icon("resources/Operations/icons8-split-48.png", icon_size)
        self.bill_icon = self.load_icon("resources/Operations/icons8-bill-48.png", icon_size)
        self.invoice_icon = self.load_icon("resources/Operations/icons8-invoice-48.png", icon_size)
        self.reminder_icon = self.load_icon("resources/Operations/icons8-reminder-48.png", icon_size)

        # Analysis icons
        self.report_icon = self.load_icon("resources/Analysis/icons8-report-48.png", icon_size)
        self.chart_icon = self.load_icon("resources/Analysis/icons8-chart-48.png", icon_size)

        # Help icon
        self.help_icon = self.load_icon("resources/Help/icons8-help-48.png", icon_size)

        # Import/Export icons
        self.import_tx_icon = self.load_icon("resources/Import Export/icons8-tx-48.png", icon_size)
        self.import_icon = self.load_icon("resources/Import Export/icons8-import-48.png", icon_size)
        self.export_icon = self.load_icon("resources/Import Export/icons8-export-48.png", icon_size)
        self.share_icon = self.load_icon("resources/Import Export/icons8-share-48.png", icon_size)

    def create_toolbar_button(self, parent, icon, text, command, tooltip, bootstyle=None, width=None):
        """Create a toolbar button based on the current style setting with enhanced help tooltips"""
        try:
            if self.toolbar_style == 'icons':
                # Create icon-style button (minimalist)
                button_frame = ttk.Frame(parent)
                button_frame.pack(side="left", padx=8)

                # Use ColoredIcon button style for colored clickable buttons
                button = ttk.Button(button_frame, image=icon, style="ColoredIcon.TButton", command=command)
                button.image = icon  # Keep reference
                button.pack()

                # Create label below icon -uses theme-aware color
                label = ttk.Label(button_frame, text=text, font=("TkDefaultFont", 8), bootstyle="info")
                label.pack()

                # Add enhanced help tooltip with context
                try:
                    context = self.get_help_context_for_button(text)
                    help_manager.add_help_tooltip(button, tooltip, context)
                except Exception:
                    # Fallback to basic tooltip if help system fails
                    add_tooltip(button, tooltip)
                return button, button_frame
            else:
                # Create text-style button (old style) - remove fixed width
                button = ttk.Button(parent, text=text, command=command)
                if bootstyle:
                    button.configure(bootstyle=bootstyle)
                button.pack(side="left", padx=2)

                # Add enhanced help tooltip with context
                try:
                    context = self.get_help_context_for_button(text)
                    help_manager.add_help_tooltip(button, tooltip, context)
                except Exception:
                    # Fallback to basic tooltip if help system fails
                    add_tooltip(button, tooltip)
                return button, None
        except Exception as e:
            logger.error(f"Error creating toolbar button {text}: {e}")
            # Fallback to simple text button
            button = ttk.Button(parent, text=text, command=command)
            button.pack(side="left", padx=2)
            return button, None

    def get_help_context_for_button(self, button_text):
        """Get help context based on button text"""
        context_map = {
            "Add": "transactions",
            "Edit": "transactions",
            "Delete": "transactions",
            "Accounts": "accounts",
            "Categories": "categories",
            "Dashboard": "dashboard",
            "Reports": "reports",
            "Charts": "reports",
            "Import Tx": "import_export",
            "Share": "cloud_sharing",
            "Export Co.": "cloud_sharing",
            "Import Co.": "import_export",
            "Journal": "transactions",
            "Reconcile": "transactions",
            "Splits": "transactions",
            "Bills": "transactions",
            "Invoices": "transactions",
            "Reminders": "transactions"
        }
        return context_map.get(button_text, "dashboard")

    def setup_responsive_toolbar(self):
        """Setup responsive behavior for the toolbar"""
        # Configure the toolbar frame to respond to resize events
        self.toolbar_frame.bind("<Configure>", self.on_toolbar_resize)

        # Track current layout mode
        self.current_layout_mode = "normal"  # "normal", "compact", "minimal"

        # Group sizes for responsive calculations
        self.group_min_widths = {
            "Transaction": 200,
            "Data Management": 250,
            "Operations": 450,
            "Analysis": 150,
            "Import/Export": 300,
            "Help": 80
        }

    def on_toolbar_resize(self, event=None):
        """Handle toolbar resize events to apply responsive layout"""
        if event and event.widget == self.toolbar_frame:
            # Get current width
            current_width = self.toolbar_frame.winfo_width()

            # Determine layout mode based on available width
            new_layout_mode = self.determine_layout_mode(current_width)

            # Apply layout if mode changed
            if new_layout_mode != self.current_layout_mode:
                self.current_layout_mode = new_layout_mode
                self.apply_responsive_toolbar_layout()

    def determine_layout_mode(self, width):
        """Determine the appropriate layout mode based on available width"""
        return "normal"

    def apply_responsive_toolbar_layout(self):
        """Apply the appropriate layout based on current mode"""
        # Clear current grid layout
        for group in self.toolbar_groups:
            group.grid_forget()

        # Configure toolbar frame grid
        for i in range(10):  # Clear any existing grid configuration
            self.toolbar_frame.grid_columnconfigure(i, weight=0)
            self.toolbar_frame.grid_rowconfigure(i, weight=0)

        if self.current_layout_mode == "normal":
            self.apply_normal_layout()
        elif self.current_layout_mode == "compact":
            self.apply_compact_layout()
        else:
            self.apply_minimal_layout()

    def apply_normal_layout(self):
        """Apply normal single-row layout"""
        for i, group in enumerate(self.toolbar_groups):
            self.toolbar_frame.grid_columnconfigure(i, weight=1)
            group.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5), pady=2)

    def apply_compact_layout(self):
        """Apply compact two-row layout"""
        primary_groups = [self.transaction_group, self.data_group, self.operations_group]
        for i, group in enumerate(primary_groups):
            self.toolbar_frame.grid_columnconfigure(i, weight=1)
            group.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5), pady=2)

        secondary_groups = [self.analysis_group, self.import_export_group]
        for i, group in enumerate(secondary_groups):
            self.toolbar_frame.grid_columnconfigure(i, weight=1)
            group.grid(row=1, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5), pady=2)

    def apply_minimal_layout(self):
        """Apply minimal vertical or very compact layout"""
        row = 0
        for i in range(0, len(self.toolbar_groups), 2):
            group1 = self.toolbar_groups[i]
            self.toolbar_frame.grid_columnconfigure(0, weight=1)
            group1.grid(row=row, column=0, sticky="ew", padx=(0, 5), pady=2)

            if i + 1 < len(self.toolbar_groups):
                group2 = self.toolbar_groups[i + 1]
                self.toolbar_frame.grid_columnconfigure(1, weight=1)
                group2.grid(row=row, column=1, sticky="ew", padx=(5, 0), pady=2)

            row += 1

    def on_window_resize(self, event=None):
        """Handle main window resize to trigger toolbar responsive layout - optimized"""
        # Only trigger if this is the main frame resize, not child widgets
        if event and event.widget == self:
            # Cancel any pending resize operations to prevent excessive calls
            if self._resize_after_id is not None:
                self.after_cancel(self._resize_after_id)

            # Schedule a toolbar layout check with debouncing
            self._resize_after_id = self.after(100, self.check_toolbar_layout)

    def check_toolbar_layout(self):
        """Force a check of toolbar layout - optimized"""
        try:
            # Only update if the widget is visible and mapped
            if not self.winfo_viewable():
                return

            # Cache current width to avoid multiple winfo_width() calls
            current_width = self.winfo_width()

            # Only update if width has changed significantly (>50px)
            if hasattr(self, '_last_width') and abs(current_width - self._last_width) < 50:
                return

            self._last_width = current_width

            # Trigger a toolbar resize check
            self.on_toolbar_resize(type('Event', (), {'widget': self.toolbar_frame})())

            # Also check summary layout
            self.check_summary_layout()

            # Check search layout if visible
            if self.search_panel_visible:
                self.check_search_layout()
        except Exception as e:
            # Silently handle errors to prevent UI disruption
            pass

    def on_quick_account_change(self, event=None):
        """Handle quick account switcher change - auto-filter transactions"""
        selected_account = self.quick_account_var.get()
        account_id = self.quick_account_map.get(selected_account)

        # Auto-filter transactions
        self.quick_filter_by_account(account_id)

    def quick_filter_by_account(self, account_id):
        """Quickly filter transactions by account ID"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get filtered transactions
        if account_id is None:
            # Show all transactions
            transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")
        else:
            # Show only transactions for selected account
            transactions = self.transaction_manager.get_transactions(
                account_id=account_id,
                sort_by="date",
                sort_order="ASC"
            )

        # Populate tree with filtered transactions
        self.populate_tree_with_transactions(transactions, 0)

        # Update summary for filtered view
        self.update_summary_for_filtered_transactions(transactions)

    def update_summary_for_filtered_transactions(self, transactions):
        """Update summary labels based on filtered transactions"""
        from model.split_transaction import SplitTransaction

        total_income = 0.0
        total_expenses = 0.0
        opening_balance_carry = 0.0

        try:
            split_model = SplitTransaction(self.transaction_manager.db_path)
            split_parent_ids = set(split_model.get_all_split_parent_ids())
            relevant_split_ids = [t['id'] for t in transactions if t['id'] in split_parent_ids]
            split_details_cache = (
                split_model.get_splits_for_ids(relevant_split_ids) if relevant_split_ids else {}
            )
        except Exception as e:
            logger.error(f"Error loading split details for summary: {e}")
            split_parent_ids = set()
            split_details_cache = {}

        for transaction in transactions:
            # Split parents: use the true net income/expense from their
            # lines instead of the parent row's own (misleading) type/amount -
            # same logic as populate_tree_with_transactions.
            if transaction['id'] in split_parent_ids:
                splits = split_details_cache.get(transaction['id'])
                if splits:
                    for split in splits:
                        for line in split.get('lines', []):
                            line_amount = float(line.get('amount', 0))
                            if line.get('type', 'expense').lower() == 'income':
                                total_income += line_amount
                            else:
                                total_expenses += line_amount
                    continue

            trans_type = transaction.get('type', '').lower()
            amount = float(transaction.get('amount', 0))

            if trans_type == 'income':
                total_income += amount
            elif trans_type == 'expense':
                total_expenses += amount
            elif trans_type == 'initial':
                opening_balance_carry += amount
            # 'transfer' intentionally contributes zero here, matching
            # utils.db_utils.recalculate_account_balance()'s convention.

        balance = total_income - total_expenses + opening_balance_carry

        # Update labels
        self.income_label.config(text=self.format_currency(total_income))
        self.expenses_label.config(text=self.format_currency(total_expenses))
        self.balance_label.config(text=self.format_currency(balance))

        # Update balance color
        if balance >= 0:
            self.balance_label.config(foreground="#006400")
        else:
            self.balance_label.config(foreground="#8b0000")

    def check_search_layout(self):
        """Check and apply responsive layout for search panel"""
        try:
            # Get current width
            current_width = self.search_frame.winfo_width()

            # Hide quick search buttons on very small screens
            if current_width < 800:
                self.quick_search_frame.pack_forget()
            else:
                self.quick_search_frame.pack(side="left", padx=10)
        except Exception as e:
            logger.error(f"Error checking search layout: {e}")

    def check_summary_layout(self):
        """Check and apply responsive layout for summary section"""
        try:
            # Get current width
            current_width = self.summary_frame.winfo_width()

            # Determine if we need vertical layout for summary (very small screens)
            if current_width < 600:  # Very small screens
                self.apply_vertical_summary_layout()
            else:
                self.apply_horizontal_summary_layout()
        except Exception as e:
            logger.error(f"Error checking summary layout: {e}")

    def apply_horizontal_summary_layout(self):
        """Apply horizontal layout for summary components"""
        for i, component in enumerate(self.summary_components):
            component.grid(row=0, column=i, sticky="ew",
                           padx=(0 if i == 0 else 5, 0 if i == len(self.summary_components) - 1 else 5),
                           pady=2)

    def apply_vertical_summary_layout(self):
        """Apply vertical layout for summary components on very small screens"""
        for i, component in enumerate(self.summary_components):
            component.grid(row=i, column=0, sticky="ew", padx=5, pady=2)
            self.summary_frame.grid_columnconfigure(0, weight=1)

    def force_responsive_update(self):
        """Force a complete responsive layout update - useful for external calls"""
        self.after_idle(self.check_toolbar_layout)

    def toggle_search_panel(self):
        """Toggle the visibility of the search panel"""
        self.search_panel_visible = not self.search_panel_visible
        if self.search_panel_visible:
            self.search_frame.pack(fill="x", pady=5, after=self.toolbar_frame)
        else:
            self.search_frame.pack_forget()

    def toggle_filter_panel(self):
        """Toggle the visibility of the filter panel"""
        self.filter_panel_visible = not self.filter_panel_visible
        if self.filter_panel_visible:
            self.filter_frame.pack(
                fill="x",
                pady=5,
                after=self.search_frame if self.search_panel_visible else self.toolbar_frame)
        else:
            self.filter_frame.pack_forget()

    # === PHASE 2: Notification System Methods ===

    def toggle_notification_panel(self):
        """Toggle the visibility of the notification panel"""
        try:
            # Show/hide notification panel anchored to notification button
            self.notification_panel.show_panel(self.notification_button)

            # Update badge after showing panel (counts may change)
            self.after(100, self.update_notification_badge)

        except Exception as e:
            logger.error(f"Error toggling notification panel: {e}")

    def show_toast(self, message: str, action_text: str = None,
                   action_callback=None, style: str = "info",
                   duration: int = 5000, add_to_panel: bool = True):
        """
        Show a toast notification.

        Args:
            message: Message to display
            action_text: Text for action button (optional)
            action_callback: Callback when action clicked (optional)
            style: Toast style (info, success, warning, danger)
            duration: Auto-dismiss duration in ms (0 = no auto-dismiss)
            add_to_panel: Also add to notification panel

        Example:
            self.show_toast(
                "Found 49 similar transactions",
                action_text="Categorize Now",
                action_callback=lambda: self.open_categorization(),
                style="info"
            )
        """
        try:
            self.notification_manager.show_toast(
                parent=self,
                message=message,
                action_text=action_text,
                action_callback=action_callback,
                style=style,
                duration=duration,
                add_to_panel=add_to_panel
            )

            # Update badge count
            self.update_notification_badge()

        except Exception as e:
            logger.error(f"Error showing toast: {e}")

    def update_notification_badge(self, scanning=False):
        """
        Update the notification badge count
        === PHASE 4: Added scanning indicator ===
        """
        try:
            if not hasattr(self, 'notification_badge'):
                return

            count = self.notification_manager.get_unread_count()

            if scanning:
                # Show scanning indicator
                self.notification_badge.configure(
                    text="Search",
                    background="#3498db"  # Blue for scanning
                )
                self.notification_badge.place(in_=self.notification_button,
                                              relx=1.0, rely=0.0,
                                              anchor="ne", x=-2, y=2)
            elif count > 0:
                # Show badge with count
                self.notification_badge.configure(
                    text=str(count),
                    background="#e74c3c"  # Red for unread
                )
                self.notification_badge.place(in_=self.notification_button,
                                              relx=1.0, rely=0.0,
                                              anchor="ne", x=-2, y=2)
            else:
                # Hide badge
                self.notification_badge.place_forget()

        except Exception as e:
            logger.error(f"Error updating notification badge: {e}")

    def create_widgets(self):
        # Main frame
        self._main_frame = ttk.Frame(self, padding=20)
        self._main_frame.pack(fill="both", expand=True)

        self._create_header(self._main_frame)
        self._create_summary_cards(self._main_frame)
        self._create_toolbar(self._main_frame)
        self._create_search_and_filter(self._main_frame)
        self._create_transaction_tree(self._main_frame)

        # Status bar (status_var initialized in __init__)
        status_bar = ttk.Label(self._main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(5, 0))

    def _create_header(self, parent):
        """Create header with company name and control buttons."""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 20))

        company_label = ttk.Label(header_frame, text=self.company_name, font=("TkDefaultFont", 16, "bold"))
        company_label.pack(side="left")

        controls_frame = ttk.Frame(header_frame)
        controls_frame.pack(side="right")

        # Configure transparent icon button styles
        style = ttk.Style()
        bg_color = style.lookup("TFrame", "background")

        style.configure("Transparent.TButton",
                        background=bg_color, foreground=bg_color,
                        borderwidth=0, focusthickness=0, focuscolor=bg_color,
                        relief="flat", padding=4)
        style.map("Transparent.TButton",
                  background=[("active", bg_color)],
                  relief=[("active", "flat")])

        style.configure("ColoredIcon.TButton",
                        background=bg_color, borderwidth=0, focusthickness=0,
                        focuscolor=bg_color, relief="flat", padding=6)
        style.map("ColoredIcon.TButton",
                  background=[("active", style.lookup("TButton", "background"))],
                  relief=[("active", "flat"), ("pressed", "flat")])

        # Search and filter buttons
        search_icon = self.load_icon("resources/icons/icons8-search-48.png", (24, 24))
        filter_icon = self.load_icon("resources/icons/icons8-filter-48.png", (24, 24))

        self.load_toolbar_icons()

        try:
            self.settings_manager = SettingsManager()
            self.toolbar_style = self.settings_manager.get_toolbar_style()
        except Exception as e:
            logger.error(f"Error loading toolbar style: {e}")
            self.toolbar_style = 'icons'

        search_frame = ttk.Frame(controls_frame, style="TFrame")
        search_frame.pack(side="left", padx=5)
        search_button = ttk.Button(search_frame, image=search_icon, style="Transparent.TButton",
                                   command=self.toggle_search_panel)
        search_button.image = search_icon
        search_button.pack(side="left")
        add_tooltip(search_button, "Search transactions")

        filter_frame = ttk.Frame(controls_frame, style="TFrame")
        filter_frame.pack(side="left", padx=5)
        filter_button = ttk.Button(filter_frame, image=filter_icon, style="Transparent.TButton",
                                   command=self.toggle_filter_panel)
        filter_button.image = filter_icon
        filter_button.pack(side="left")
        add_tooltip(filter_button, "Filter transactions")

        close_button = ttk.Button(controls_frame, text="Close Company",
                                  command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="left", padx=5)

    def _create_summary_cards(self, parent):
        """Create income/expense/balance summary cards."""
        self.summary_frame = ttk.Frame(parent)
        self.summary_frame.pack(fill="x", pady=(0, 10))

        self.summary_frame.grid_columnconfigure(0, weight=1)
        self.summary_frame.grid_columnconfigure(1, weight=1)
        self.summary_frame.grid_columnconfigure(2, weight=1)

        self.income_frame = ttk.Labelframe(self.summary_frame, text="Income", bootstyle=DEFAULT)
        self.income_frame.grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=2)
        self.income_label = ttk.Label(
            self.income_frame, text=self.format_currency(0), font=(
                "TkDefaultFont", 14, "bold"), foreground="#006400")
        self.income_label.pack(pady=10)

        self.expenses_frame = ttk.Labelframe(self.summary_frame, text="Expenses", bootstyle=DEFAULT)
        self.expenses_frame.grid(row=0, column=1, sticky="ew", padx=5, pady=2)
        self.expenses_label = ttk.Label(
            self.expenses_frame, text=self.format_currency(0), font=(
                "TkDefaultFont", 14, "bold"), foreground="#8b0000")
        self.expenses_label.pack(pady=10)

        self.balance_frame = ttk.Labelframe(self.summary_frame, text="Balance", bootstyle=DEFAULT)
        self.balance_frame.grid(row=0, column=2, sticky="ew", padx=(5, 0), pady=2)
        self.balance_label = ttk.Label(self.balance_frame, text=self.format_currency(0), font=("TkDefaultFont", 14, "bold"))
        self.balance_label.pack(pady=10)

        self.summary_components = [self.income_frame, self.expenses_frame, self.balance_frame]

    def _create_toolbar(self, parent):
        """Create button toolbar with grouped actions."""
        self.toolbar_frame = ttk.Frame(parent)
        self.toolbar_frame.pack(fill="x", pady=10)

        self.setup_responsive_toolbar()

        self.transaction_group = ttk.Labelframe(self.toolbar_frame, text="Transaction", padding=(5, 0, 5, 5))
        self.data_group = ttk.Labelframe(self.toolbar_frame, text="Data Management", padding=(5, 0, 5, 5))
        self.operations_group = ttk.Labelframe(self.toolbar_frame, text="Operations", padding=(5, 0, 5, 5))
        self.analysis_group = ttk.Labelframe(self.toolbar_frame, text="Analysis", padding=(5, 0, 5, 5))
        self.import_export_group = ttk.Labelframe(self.toolbar_frame, text="Import/Export", padding=(5, 0, 5, 5))

        self.toolbar_groups = [
            self.transaction_group, self.data_group, self.operations_group,
            self.analysis_group, self.import_export_group
        ]

        self.apply_responsive_toolbar_layout()
        self.after(100, self.check_toolbar_layout)

        # Transaction Management
        self.add_btn, self.add_btn_frame = self.create_toolbar_button(
            self.transaction_group, self.add_icon, "Add", self.add_transaction,
            "Add a new transaction (Ctrl+N)", bootstyle=SUCCESS)
        self.edit_btn, self.edit_btn_frame = self.create_toolbar_button(
            self.transaction_group, self.edit_icon, "Edit", self.edit_transaction,
            "Edit the selected transaction (Ctrl+U)")
        self.delete_btn, self.delete_btn_frame = self.create_toolbar_button(
            self.transaction_group, self.delete_icon, "Delete", self.delete_transaction,
            "Delete the selected transaction (Del)", bootstyle=DANGER)
        # Start with selection-dependent buttons disabled
        self.edit_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")

        # Data Management
        self.create_toolbar_button(self.data_group, self.accounts_icon, "Accounts", self.manage_accounts,
                                   "Manage bank accounts and credit cards (Ctrl+3)")
        self.create_toolbar_button(self.data_group, self.categories_icon, "Categories", self.manage_categories,
                                   "Manage income and expense categories (Ctrl+4)")
        self.create_toolbar_button(self.data_group, self.dashboard_icon, "Dashboard", self.open_account_dashboard,
                                   "View account dashboard with balances and statistics (Ctrl+1)")

        # Financial Operations
        self.create_toolbar_button(self.operations_group, self.journal_icon, "Journal", self.open_journal_entry,
                                   "Create journal entries for accounting adjustments")
        self.create_toolbar_button(self.operations_group, self.reconcile_icon, "Reconcile", self.open_reconciliation,
                                   "Reconcile accounts with bank statements")
        self.create_toolbar_button(self.operations_group, self.split_icon, "Splits", self.open_split_management,
                                   "Manage split transactions", bootstyle=INFO)
        self.create_toolbar_button(self.operations_group, self.bill_icon, "Bills", self.open_bills_dashboard,
                                   "Manage bills and recurring payments", bootstyle=WARNING)
        self.create_toolbar_button(self.operations_group, self.invoice_icon, "Invoices", self.open_invoice_dashboard,
                                   "Create and manage invoices", bootstyle=INFO)
        self.create_toolbar_button(self.operations_group, self.reminder_icon, "Reminders", self.open_reminder_settings,
                                   "Configure bill reminders and notifications")

        # Data Analysis
        self.create_toolbar_button(self.analysis_group, self.report_icon, "Reports", self.open_reports,
                                   "Generate financial reports (Ctrl+5)", bootstyle=INFO)
        self.create_toolbar_button(self.analysis_group, self.chart_icon, "Charts", self.open_charts,
                                   "View financial charts and visualizations", bootstyle=INFO)

        # Import/Export
        self.create_toolbar_button(self.import_export_group, self.import_tx_icon, "Import Tx", self.open_import,
                                   "Import transactions from bank statements (Ctrl+6)")
        self.create_toolbar_button(self.import_export_group, self.share_icon, "Share", self.share_data,
                                   "Share transaction data")
        self.create_toolbar_button(self.import_export_group, self.export_icon, "Export Co.", self.export_company,
                                   "Export complete company data for collaboration")

        try:
            self.rules_icon = self.load_icon("resources/Import Export/icons8-rules-48.png", (32, 32))
        except Exception:
            self.rules_icon = None
        self.create_toolbar_button(self.import_export_group, self.rules_icon, "Rules", self.open_rules_management,
                                   "Manage transaction categorization rules", bootstyle=WARNING)

    def _create_search_and_filter(self, parent):
        """Create search bar and filter panel (both initially hidden)."""
        # Search frame
        self.search_frame = ttk.Frame(parent)

        search_icon_small = self.load_icon("resources/icons/icons8-search-48.png", (16, 16))
        search_label = ttk.Label(self.search_frame, image=search_icon_small, text="Search:", compound="left")
        search_label.image = search_icon_small
        search_label.pack(side="left", padx=5)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._debounced_filter())

        search_entry = ttk.Entry(self.search_frame, textvariable=self.search_var)
        search_entry.pack(side="left", padx=5, fill="x", expand=True)

        self.quick_search_frame = ttk.Frame(self.search_frame)
        self.quick_search_frame.pack(side="left", padx=10)

        self.quick_search_buttons = []
        for text, command in [
            ("Today", lambda: self.quick_search("today")),
            ("This Week", lambda: self.quick_search("week")),
            ("This Month", lambda: self.quick_search("month"))
        ]:
            btn = ttk.Button(self.quick_search_frame, text=text, command=command)
            btn.pack(side="left", padx=3)
            self.quick_search_buttons.append(btn)

        # Filter frame
        self.filter_frame = ttk.Labelframe(parent, text="Filters", padding=10)

        date_filter_frame = ttk.Frame(self.filter_frame)
        date_filter_frame.pack(side="left", padx=10)
        date_filter_frame.grid_columnconfigure(2, weight=1)
        date_filter_frame.grid_columnconfigure(4, weight=1)

        ttk.Label(date_filter_frame, text="Date Range:").grid(row=0, column=0, padx=5, sticky="w")
        ttk.Label(date_filter_frame, text="From:").grid(row=0, column=1, padx=5, sticky="w")
        self.from_date_var = tk.StringVar()
        ttk.Entry(date_filter_frame, textvariable=self.from_date_var).grid(row=0, column=2, padx=5, sticky="ew")
        ttk.Label(date_filter_frame, text="To:").grid(row=0, column=3, padx=5, sticky="w")
        self.to_date_var = tk.StringVar()
        ttk.Entry(date_filter_frame, textvariable=self.to_date_var).grid(row=0, column=4, padx=5, sticky="ew")

        account_filter_frame = ttk.Frame(self.filter_frame)
        account_filter_frame.pack(side="left", padx=10)
        ttk.Label(account_filter_frame, text="Account:").grid(row=0, column=0, padx=5, sticky="w")

        from model.account import Account
        accounts = self.account_model.get_all_accounts()

        self.account_filter_var = tk.StringVar()
        account_names = ["All Accounts"] + [account["name"] for account in accounts]
        self.account_map_by_name = {account["name"]: account["id"] for account in accounts}

        account_combo = ttk.Combobox(account_filter_frame, textvariable=self.account_filter_var,
                                     values=account_names, width=15, state="readonly")
        account_combo.current(0)
        account_combo.grid(row=0, column=1, padx=5)

        ttk.Button(self.filter_frame, text="Apply", command=self.filter_transactions).pack(side="left", padx=10)
        ttk.Button(self.filter_frame, text="Reset", command=self.reset_filters).pack(side="left", padx=5)

    def _create_transaction_tree(self, parent):
        """Create transaction treeview with controls, context menu, and bindings."""
        transaction_section = ttk.Frame(parent)
        transaction_section.pack(fill="both", expand=True, pady=5)

        # Transaction header
        transaction_header = ttk.Frame(transaction_section)
        transaction_header.pack(fill="x", pady=(0, 5))
        ttk.Label(transaction_header, text="Transactions",
                  font=("TkDefaultFont", 12, "bold")).pack(side="left")

        transaction_controls = ttk.Frame(transaction_header)
        transaction_controls.pack(side="right")

        # Category filter
        ttk.Label(transaction_controls, text="Category:").pack(side="left", padx=(0, 5))
        self.category_filter_var = tk.StringVar(value="All Categories")
        categories = self.category_model.get_all_categories()
        category_names = ["All Categories"] + [cat["name"] for cat in categories]
        category_filter = ttk.Combobox(transaction_controls, textvariable=self.category_filter_var,
                                       values=category_names, width=15, state="readonly")
        category_filter.pack(side="left", padx=(0, 10))
        category_filter.bind("<<ComboboxSelected>>", lambda _: self.filter_transactions())

        self.type_filter_var = tk.StringVar(value="All Types")

        # Status filter
        ttk.Label(transaction_controls, text="Status:").pack(side="left", padx=(0, 5))
        self.status_filter_var = tk.StringVar(value="All")
        status_filter = ttk.Combobox(transaction_controls, textvariable=self.status_filter_var,
                                     values=["All", "Categorized", "Uncategorized"], width=12, state="readonly")
        status_filter.pack(side="left", padx=(0, 10))
        status_filter.bind("<<ComboboxSelected>>", lambda _: self.filter_transactions())

        # Account filter
        ttk.Label(transaction_controls, text="Change Account:").pack(side="left", padx=(0, 5))
        self.quick_account_var = tk.StringVar(value="All Accounts")
        from model.account import Account
        accounts = self.account_model.get_all_accounts()
        self.quick_account_map = {"All Accounts": None}
        for account in accounts:
            self.quick_account_map[account["name"]] = account["id"]
        account_names = list(self.quick_account_map.keys())
        self.quick_account_combo = ttk.Combobox(transaction_controls, textvariable=self.quick_account_var,
                                                values=account_names, width=18, state="readonly")
        self.quick_account_combo.pack(side="left")
        self.quick_account_combo.bind("<<ComboboxSelected>>", self.on_quick_account_change)

        # Treeview
        transactions_frame = ttk.Frame(transaction_section, padding=5)
        transactions_frame.pack(fill="both", expand=True)

        columns = ("id", "date", "type", "category", "description", "income", "expense", "gst", "balance")
        self.sort_column_name = "date"
        self.sort_reverse = False
        self.original_data = []

        apply_grid_style("Modern.Treeview", row_height=32)
        self.tree = ttk.Treeview(transactions_frame, columns=columns, show="headings",
                                 style="Modern.Treeview", selectmode="extended")

        self.tree.heading("id", text="ID", anchor="center")
        self.tree.heading("date", text="Date", anchor="center", command=lambda: self.sort_column("date"))
        self.tree.heading("type", text="Type", anchor="center")
        self.tree.heading("category", text="Category", anchor="w", command=lambda: self.sort_column("category"))
        self.tree.heading("description", text="Notes", anchor="w", command=lambda: self.sort_column("description"))
        self.tree.heading("income", text="Income", anchor="e", command=lambda: self.sort_column("income"))
        self.tree.heading("expense", text="Expense", anchor="e", command=lambda: self.sort_column("expense"))
        self.tree.heading("gst", text="GST", anchor="center")
        self.tree.heading("balance", text="Balance", anchor="e", command=lambda: self.sort_column("balance"))

        self.tree.column("id", width=80, anchor="center", stretch=False, minwidth=70)
        self.tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
        self.tree.column("type", width=150, anchor="center", stretch=False, minwidth=120)
        self.tree.column("category", width=180, anchor="w", stretch=True, minwidth=150)
        self.tree.column("description", width=300, anchor="w", stretch=True, minwidth=200)
        self.tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("gst", width=60, anchor="center", stretch=False, minwidth=50)
        self.tree.column("balance", width=140, anchor="e", stretch=False, minwidth=120)

        scrollbar_y = ttk.Scrollbar(transactions_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(transactions_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        # Summary panel
        self.summary_panel = ttk.Frame(transaction_section, padding=5)
        self.summary_panel.pack(fill="x", pady=(5, 0))
        counts_frame = ttk.Frame(self.summary_panel)
        counts_frame.pack(side="left")

        self.total_count_var = tk.StringVar(value="Total: 0")
        self.categorized_count_var = tk.StringVar(value="Categorized: 0")
        self.uncategorized_count_var = tk.StringVar(value="Uncategorized: 0")
        ttk.Label(counts_frame, textvariable=self.total_count_var).pack(side="left", padx=(0, 15))
        ttk.Label(counts_frame, textvariable=self.categorized_count_var).pack(side="left", padx=(0, 15))
        ttk.Label(counts_frame, textvariable=self.uncategorized_count_var).pack(side="left")

        # Bindings
        self.tree.bind("<<TreeviewSelect>>", self.on_selection_change)
        self.tree.bind("<Control-a>", lambda _: self.select_all_transactions())
        self.tree.bind("<Delete>", lambda _: self.delete_selected_transactions())

        # Context menu
        self.context_menu = tk.Menu(self, tearoff=0)

        self.tree.bind("<Button-3>", self._show_transaction_context_menu)
        self.tree.bind("<Button-2>", self._show_transaction_context_menu)
        self.tree.bind("<Control-Button-1>", self._show_transaction_context_menu)
        self.tree.bind("<Shift-F10>", self._show_transaction_context_menu_keyboard)
        self.tree.bind("<Menu>", self._show_transaction_context_menu_keyboard)

        self.tree.bind("<Double-1>", self.handle_double_click)
        self.tree.bind("<Return>", self.start_inline_edit)
        self.tree.bind("<Down>", self._on_tree_down_arrow)

        self.tree.bind("<Motion>", self._on_tree_motion)
        self.tree.bind("<Leave>", lambda e: self._hide_split_popup())

        self.tree.tag_configure("selected_highlight", background="#e6f2ff", foreground="#000000")

        # Inline editing state
        self.editing_item = None
        self.editing_column = None
        self.edit_widget = None
        self._continuous_categorization_mode = False
        self._scroll_bindings_active = False

    def sort_column(self, column):
        """Sort the treeview by the specified column with visual feedback"""
        try:
            # Toggle sort direction if same column, otherwise default to ascending
            if self.sort_column_name == column:
                self.sort_reverse = not self.sort_reverse
            else:
                self.sort_column_name = column
                self.sort_reverse = False

            # Capture the transaction ID of the currently selected item so we can
            # restore the selection after the rows are re-inserted in sorted order.
            selected_transaction_id = None
            selected_items = self.tree.selection()
            if selected_items:
                try:
                    sel_values = self.tree.item(selected_items[0], "values")
                    if sel_values:
                        selected_transaction_id = sel_values[0]  # column 0 = transaction id
                except Exception:
                    selected_transaction_id = None

            # Get all current data from treeview
            data = []
            for item in self.tree.get_children():
                values = self.tree.item(item, "values")
                data.append((item, values))

            # Sort data based on column type
            if column == "date":
                # Sort by date
                data.sort(key=lambda x: self._parse_date(x[1][1]), reverse=self.sort_reverse)
            elif column == "income":
                # Sort by income amount (column index 5) - empty values go to bottom
                data.sort(
                    key=lambda x: (
                        self._parse_amount(
                            x[1][5]) == 0.0, self._parse_amount(
                            x[1][5])), reverse=self.sort_reverse)
            elif column == "expense":
                # Sort by expense amount (column index 6) - empty values go to bottom
                data.sort(
                    key=lambda x: (
                        self._parse_amount(
                            x[1][6]) == 0.0, self._parse_amount(
                            x[1][6])), reverse=self.sort_reverse)
            elif column == "balance":
                # Sort by balance amount (column index 8)
                data.sort(key=lambda x: self._parse_amount(x[1][8]), reverse=self.sort_reverse)
            elif column == "description":
                # Sort by description/notes (column index 4)
                data.sort(key=lambda x: str(x[1][4]).lower(), reverse=self.sort_reverse)
            elif column == "category":
                # Sort by category (column index 3) - groups "Uncategorized" rows together
                data.sort(key=lambda x: str(x[1][self.COL['category']]).lower(), reverse=self.sort_reverse)

            # Reorder in-place using tree.move() -avoids delete/re-insert overhead
            for row_index, (item, values) in enumerate(data):
                self.tree.move(item, "", row_index)
                # Update row tag for alternating style
                tag = self._compute_row_tag(values, row_index)
                self.tree.item(item, tags=(tag,))

            # Restore selection visibility
            if selected_transaction_id is not None and selected_items:
                try:
                    self.tree.see(selected_items[0])
                except Exception:
                    pass

            # Update column headers with sort indicators
            self._update_sort_indicators()

            # Update status
            direction = "DESC" if self.sort_reverse else "ASC"
            self.status_var.set(f"Sorted by {column.title()} {direction}")

        except Exception as e:
            logger.error(f"Error sorting column {column}: {e}")
            self.status_var.set(f"Error sorting by {column}")

    def _compute_row_tag(self, values, row_index):
        """Compute the proper compound tag for a treeview row to maintain styling"""
        # Infer transaction type from which amount column is populated rather than
        # column 2 (display_type), because display_type can be a bank reference code
        # like "POS", "DD", "EFTPOS", etc., which does not contain "income"/"expense".
        # Column 5 = income_amount, column 6 = expense_amount.
        income_val = str(values[self.COL['income']]).strip() if len(values) > self.COL['income'] else ""
        expense_val = str(values[self.COL['expense']]).strip() if len(values) > self.COL['expense'] else ""
        if income_val and income_val not in ("", "-", "0.00"):
            base_tag = "income"
        elif expense_val and expense_val not in ("", "-", "0.00"):
            base_tag = "expense"
        else:
            # Fallback: check display_type text as a secondary heuristic
            transaction_type = str(values[2]).lower() if len(values) > 2 else ""
            if "income" in transaction_type:
                base_tag = "income"
            elif "expense" in transaction_type:
                base_tag = "expense"
            else:
                base_tag = "expense"  # default to expense styling rather than unstyled neutral

        # Alternating row banding
        if row_index % 2 == 1:
            base_tag = f"{base_tag}_alt"

        # Split transaction check from description (column 4)
        description = str(values[self.COL['description']]) if len(values) > self.COL['description'] else ""
        is_split = "> SPLIT:" in description or "SPLIT:" in description

        # Category status from column 3
        category = str(values[self.COL['category']]).strip() if len(values) > 3 else ""
        if not category or category == "Uncategorized":
            category_status = "uncategorized"
        else:
            category_status = "categorized"

        if is_split:
            return f"{base_tag}_split {category_status}"
        else:
            return f"{base_tag} {category_status}"

    def _parse_date(self, date_str):
        """Parse date string for sorting, using admin date format as primary"""
        try:
            from datetime import datetime
            # Use configured date format first to resolve dd/mm vs mm/dd ambiguity
            try:
                from model.application_settings import SettingsManager
                admin_fmt = SettingsManager().get_date_format()
            except Exception:
                admin_fmt = None
            formats = ["%Y-%m-%d"]
            if admin_fmt and admin_fmt not in formats:
                formats.insert(1, admin_fmt)
            formats.extend(["%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"])
            # Deduplicate while preserving order
            seen = set()
            unique_formats = []
            for fmt in formats:
                if fmt not in seen:
                    seen.add(fmt)
                    unique_formats.append(fmt)
            for fmt in unique_formats:
                try:
                    return datetime.strptime(str(date_str), fmt)
                except ValueError:
                    continue
            return datetime.min
        except Exception:
            return datetime.min

    def _normalize_filter_date(self, date_str):
        """Convert a user-entered filter date to %Y-%m-%d for SQL comparison"""
        if not date_str or not date_str.strip():
            return date_str
        # Already in SQL format
        try:
            datetime.datetime.strptime(date_str, "%Y-%m-%d")
            return date_str
        except (ValueError, TypeError):
            pass
        # Try admin date format
        date_fmt = SettingsManager().get_date_format() or "%d/%m/%Y"
        try:
            parsed = datetime.datetime.strptime(date_str, date_fmt)
            return parsed.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            pass
        # Fallback: try common formats
        for fmt in ("%d/%m/%Y", "%m/%d/%Y"):
            try:
                parsed = datetime.datetime.strptime(date_str, fmt)
                return parsed.strftime("%Y-%m-%d")
            except (ValueError, TypeError):
                continue
        return date_str

    def _parse_amount(self, amount_str):
        """Parse amount string for sorting (handles currency symbols and formatting)"""
        try:
            # Convert to string and handle None/empty values
            if amount_str is None:
                return 0.0

            clean_amount = str(amount_str).strip()

            # Handle empty, dash, or placeholder values
            if not clean_amount or clean_amount in ["-", "", "0.00", "$0.00"]:
                return 0.0

            # Remove currency symbols, commas, and extra whitespace
            # Handle various currency formats: $, NZ$, USD$, etc.
            clean_amount = clean_amount.replace("NZ$", "").replace("USD$", "").replace("$", "")
            clean_amount = clean_amount.replace(",", "").replace(" ", "")

            # Handle negative amounts (expenses might be shown as negative)
            is_negative = clean_amount.startswith("-")
            if is_negative:
                clean_amount = clean_amount[1:]

            # Parse the float value
            amount_value = float(clean_amount)

            # Return with original sign
            return -amount_value if is_negative else amount_value

        except (ValueError, TypeError) as e:
            logger.error(f"Error parsing amount '{amount_str}': {e}")
            return 0.0

    def _update_sort_indicators(self):
        """Update column headers with sort direction indicators"""
        # Reset all headers (no arrows when not sorted)
        self.tree.heading("id", text="ID")
        self.tree.heading("date", text="Date")
        self.tree.heading("type", text="Type")
        self.tree.heading("category", text="Category")
        self.tree.heading("description", text="Notes")
        self.tree.heading("income", text="Income")
        self.tree.heading("expense", text="Expense")
        self.tree.heading("balance", text="Balance")

        # Add sort indicator to current column
        arrow = " (DESC)" if self.sort_reverse else " (ASC)"
        if self.sort_column_name == "date":
            self.tree.heading("date", text="Date" + arrow)
        elif self.sort_column_name == "description":
            self.tree.heading("description", text="Notes" + arrow)
        elif self.sort_column_name == "category":
            self.tree.heading("category", text="Category" + arrow)
        elif self.sort_column_name == "income":
            self.tree.heading("income", text="Income" + arrow)
        elif self.sort_column_name == "expense":
            self.tree.heading("expense", text="Expense" + arrow)
        elif self.sort_column_name == "balance":
            self.tree.heading("balance", text="Balance" + arrow)

    def on_selection_change(self, event=None):
        """Handle selection changes with enhanced visual feedback.
        Also enables/disables toolbar buttons that require a selection (#327)."""
        try:
            selected_items = self.tree.selection()
            count = len(selected_items)

            if count == 0:
                self.status_var.set("Ready")
            elif count == 1:
                self.status_var.set(f"1 transaction selected")
            else:
                self.status_var.set(f"{count} transactions selected")

            # Enable/disable selection-dependent toolbar buttons
            state = "normal" if count > 0 else "disabled"
            if hasattr(self, 'edit_btn'):
                self.edit_btn.configure(state=state)
            if hasattr(self, 'delete_btn'):
                self.delete_btn.configure(state=state)

        except Exception as e:
            logger.error(f"Error in selection change: {e}")

    def _show_transaction_context_menu(self, event):
        """Build and show a context-aware right-click menu.

        Adapts menu items based on selection count:
        - Single selection: full edit/split/cut/copy/delete options
        - Multi selection: bulk operations (delete selected, merge)
        - Single-item operations are disabled in multi-select mode
        """
        # Preserve multi-selection (same logic as ContextMenuMixin)
        item = self.tree.identify_row(event.y)
        if not item:
            return

        current_selection = self.tree.selection()
        if item not in current_selection:
            self.tree.selection_set(item)

        self.tree.focus(item)

        selected_count = len(self.tree.selection())
        menu = self.context_menu
        menu.delete(0, "end")

        # Permission-aware state for menu items
        from security.security_context import SecurityContext
        session = SecurityContext.get_current_session()
        is_admin_or_owner = (session and session.is_admin()) or self.permission == "owner"
        _can_edit = "normal" if (is_admin_or_owner or self.permission in ("owner", "editor")) else "disabled"
        _can_delete = "normal" if (is_admin_or_owner or self.permission == "owner") else "disabled"

        if selected_count <= 1:
            # === Single transaction context menu ===
            menu.add_command(label="Edit Transaction", command=self.edit_transaction, state=_can_edit)
            menu.add_command(label="Split Transaction", command=self.split_transaction, state=_can_edit)
            menu.add_command(label="Create Rule from Reference", command=self.create_rule_from_transaction, state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Cut", command=self.cut_transaction, accelerator="Ctrl+X", state=_can_edit)
            menu.add_command(label="Copy", command=self.copy_transaction, accelerator="Ctrl+C")
            menu.add_command(label="Paste", command=self.paste_transaction, accelerator="Ctrl+V", state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Insert Line", command=self.insert_line, state=_can_edit)
            menu.add_command(label="Delete Line", command=self.delete_transaction, state=_can_delete)
            menu.add_command(label="Undo Line", command=self.undo_line, state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Select All", command=self.select_all_transactions, accelerator="Ctrl+A")
            menu.add_separator()
            menu.add_command(label="Spell Check", command=self.spell_check)
            menu.add_command(label="Sort A - Z", command=self.sort_transactions)
            menu.add_command(label="Find", command=self.find_transaction, accelerator="Ctrl+F")
            menu.add_separator()
            menu.add_command(label="Apply All Rules", command=self.apply_all_rules, state=_can_edit)
        else:
            # === Multi-selection context menu ===
            menu.add_command(
                label=f"Delete {selected_count} Selected",
                command=self.delete_selected_transactions,
                accelerator="Delete", state=_can_delete)
            menu.add_separator()
            menu.add_command(label="Copy", command=self.copy_transaction, accelerator="Ctrl+C")
            menu.add_command(label="Merge Selected", command=self.merge_transactions, state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Deselect All", command=lambda: self.tree.selection_remove(*self.tree.selection()))
            menu.add_command(label="Select All", command=self.select_all_transactions, accelerator="Ctrl+A")
            menu.add_separator()
            menu.add_command(label="Apply All Rules", command=self.apply_all_rules)

        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        menu.tk_popup(x, y)

    def _show_transaction_context_menu_keyboard(self, event=None):
        """Show transaction context menu via keyboard (Shift+F10 / Menu key)."""
        selection = self.tree.selection()
        if not selection:
            return "break"

        # Build the menu using the same logic as mouse right-click
        selected_count = len(selection)
        menu = self.context_menu
        menu.delete(0, "end")

        # Permission-aware state for keyboard context menu
        from security.security_context import SecurityContext
        session = SecurityContext.get_current_session()
        is_admin_or_owner = (session and session.is_admin()) or self.permission == "owner"
        _can_edit = "normal" if (is_admin_or_owner or self.permission in ("owner", "editor")) else "disabled"
        _can_delete = "normal" if (is_admin_or_owner or self.permission == "owner") else "disabled"

        if selected_count <= 1:
            menu.add_command(label="Edit Transaction", command=self.edit_transaction, state=_can_edit)
            menu.add_command(label="Split Transaction", command=self.split_transaction, state=_can_edit)
            menu.add_command(label="Create Rule from Reference", command=self.create_rule_from_transaction, state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Cut", command=self.cut_transaction, accelerator="Ctrl+X", state=_can_edit)
            menu.add_command(label="Copy", command=self.copy_transaction, accelerator="Ctrl+C")
            menu.add_command(label="Paste", command=self.paste_transaction, accelerator="Ctrl+V", state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Insert Line", command=self.insert_line, state=_can_edit)
            menu.add_command(label="Delete Line", command=self.delete_transaction, state=_can_delete)
            menu.add_command(label="Undo Line", command=self.undo_line, state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Select All", command=self.select_all_transactions, accelerator="Ctrl+A")
            menu.add_separator()
            menu.add_command(label="Spell Check", command=self.spell_check)
            menu.add_command(label="Sort A - Z", command=self.sort_transactions)
            menu.add_command(label="Find", command=self.find_transaction, accelerator="Ctrl+F")
            menu.add_separator()
            menu.add_command(label="Apply All Rules", command=self.apply_all_rules, state=_can_edit)
        else:
            menu.add_command(
                label=f"Delete {selected_count} Selected",
                command=self.delete_selected_transactions,
                accelerator="Delete", state=_can_delete)
            menu.add_separator()
            menu.add_command(label="Copy", command=self.copy_transaction, accelerator="Ctrl+C")
            menu.add_command(label="Merge Selected", command=self.merge_transactions, state=_can_edit)
            menu.add_separator()
            menu.add_command(label="Deselect All", command=lambda: self.tree.selection_remove(*self.tree.selection()))
            menu.add_command(label="Select All", command=self.select_all_transactions, accelerator="Ctrl+A")
            menu.add_separator()
            menu.add_command(label="Apply All Rules", command=self.apply_all_rules, state=_can_edit)

        # Position at the selected item
        bbox = self.tree.bbox(selection[0])
        if bbox:
            x = self.tree.winfo_rootx() + bbox[0] + bbox[2] // 2
            y = self.tree.winfo_rooty() + bbox[1] + bbox[3]
        else:
            x = self.tree.winfo_rootx() + 40
            y = self.tree.winfo_rooty() + 40

        # Clamp to screen bounds
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        menu.tk_popup(x, y)
        return "break"

    def load_transactions_optimized(self):
        """Load all transactions into the tree"""
        try:
            # Save current selection before refresh
            selected = self.tree.selection()
            selected_ids = []
            for s in selected:
                try:
                    selected_ids.append(self.tree.item(s, 'values')[0])
                except Exception:
                    pass

            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)

            # Get ALL transactions and populate
            all_transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")

            # Load all transactions into tree
            self.populate_tree_with_transactions(all_transactions, 0)

            # Restore selection after refresh
            if selected_ids:
                for item in self.tree.get_children():
                    try:
                        if str(self.tree.item(item, 'values')[0]) in [str(sid) for sid in selected_ids]:
                            self.tree.selection_add(item)
                    except Exception:
                        pass

            # Update status
            self.status_var.set(f"Showing {len(all_transactions)} transactions")

        except Exception as e:
            logger.error(f"Error in optimized loading: {e}")
            self.load_transactions()  # Fallback

    def load_transactions(self):
        """Load transactions from the database (original method for compatibility)"""
        # Invalidate caches so fresh data is picked up
        self.clear_category_cache()
        self._filter_cache_key = None
        self._filter_cache_data = None

        # Save current selection before refresh
        selected = self.tree.selection()
        selected_ids = []
        for s in selected:
            try:
                selected_ids.append(self.tree.item(s, 'values')[0])
            except Exception:
                pass

        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get all transactions and populate
        if self.transaction_manager:
            transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")
            self.populate_tree_with_transactions(transactions, 0)

        # Restore selection after refresh
        if selected_ids:
            for item in self.tree.get_children():
                try:
                    if str(self.tree.item(item, 'values')[0]) in [str(sid) for sid in selected_ids]:
                        self.tree.selection_add(item)
                except Exception:
                    pass

    def populate_tree_with_transactions(self, transactions, start_index=0,
                                         opening_balance=0.0):
        """Optimized method to populate tree with transactions - enhanced performance"""
        # Disable tree updates during population
        self.tree.configure(show="")

        try:
            # Use provided opening balance (accounts for prior transactions)
            running_balance = opening_balance
            if start_index > 0 and opening_balance == 0.0:
                # Calculate balance up to start_index from full dataset
                all_transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")
                for i in range(start_index):
                    if i < len(all_transactions):
                        t = all_transactions[i]
                        if t.get('type') == 'income':
                            running_balance += t['amount']
                        elif t.get('type') == 'expense':
                            running_balance -= t['amount']
                        elif t.get('type') == 'initial':
                            running_balance += t['amount']

            # Build category GST cache for GST column display
            gst_cache = {}  # category_id -> gst_percentage
            try:
                all_cats = self.category_model.get_all_categories()
                for cat in all_cats:
                    gst_cache[cat['id']] = cat.get('gst_percentage', 0.0)
            except Exception as e:
                logger.warning(f"Failed to build GST cache: {e}")

            # Track categorization stats
            categorized_count = 0
            uncategorized_count = 0

            # Limit displayed transactions for performance (TreeView can't handle 50K+ rows)
            MAX_DISPLAY = 5000
            display_transactions = transactions
            truncated = False
            if len(transactions) > MAX_DISPLAY:
                display_transactions = transactions[:MAX_DISPLAY]
                truncated = True

            # Batch insert for better performance
            items_to_insert = []

            # Pre-load split parent IDs from DB (not string matching) and batch-load details
            split_details_cache = {}
            split_parent_ids = set()
            try:
                from model.split_transaction import SplitTransaction
                split_model = SplitTransaction(self.transaction_manager.db_path)
                # Get all split parent IDs in one query
                split_parent_ids = set(split_model.get_all_split_parent_ids())
                # Batch load details for visible split transactions
                visible_split_ids = [t['id'] for t in display_transactions if t['id'] in split_parent_ids]
                if visible_split_ids:
                    split_details_cache = split_model.get_splits_for_ids(visible_split_ids)
            except Exception as e:
                logger.error(f"Error pre-loading split details: {e}")

            # Store cache reference for hover popup
            self._split_details_cache_ref = split_details_cache

            # Hoist date format lookup outside the loop (avoid per-row DB query)
            _display_date_fmt = SettingsManager().get_date_format()

            for i, transaction in enumerate(display_transactions):
                # Determine transaction type
                transaction_type = transaction.get('type', '')

                # Get amount
                amount = transaction['amount']

                # Update running balance - now that we store correct income/expense type in database
                is_income_transaction = transaction_type == 'income'
                is_expense_transaction = transaction_type == 'expense'

                if is_income_transaction:
                    running_balance += amount
                    income_amount = self.format_currency(amount)
                    expense_amount = ""
                elif is_expense_transaction:
                    running_balance -= amount
                    income_amount = ""
                    expense_amount = self.format_currency(amount)
                elif transaction_type == 'initial':
                    # The account's opening balance, recorded as its own
                    # ledger row (model/account.py create_account). Every
                    # call site here seeds running_balance at 0, so this row
                    # is what actually carries the opening balance into the
                    # displayed running total - matches
                    # utils.db_utils.recalculate_account_balance(), which
                    # adds accounts.opening_balance (this row's amount)
                    # exactly once, outside the income/expense sum.
                    running_balance += amount
                    income_amount = ""
                    expense_amount = ""
                else:
                    # 'transfer' intentionally left at zero balance impact,
                    # matching recalculate_account_balance() which also
                    # treats it as a no-op - keeping this running balance
                    # reconciled with the account's real current_balance.
                    income_amount = ""
                    expense_amount = ""

                # Format balance with currency symbol
                balance = self.format_currency(running_balance)

                # Get category name and determine if categorized with modern indicators
                category = transaction.get('category_name', '')
                description = transaction.get('description', '')

                # Check if this is a split transaction using DB-sourced parent IDs
                if transaction['id'] in split_parent_ids:
                    # Get split transaction details from pre-loaded cache
                    try:
                        splits = split_details_cache.get(transaction['id'])

                        if splits:
                            # Calculate NET amount from all split lines (Income - Expense)
                            total_income = 0
                            total_expense = 0

                            for split in splits:
                                for line in split.get('lines', []):
                                    line_amount = float(line.get('amount', 0))
                                    line_type = line.get('type', 'expense').lower()

                                    if line_type == 'income':
                                        total_income += line_amount
                                    else:  # expense
                                        total_expense += line_amount

                            # Show BOTH income and expense columns for split transactions
                            income_amount = self.format_currency(total_income) if total_income > 0 else ""
                            expense_amount = self.format_currency(total_expense) if total_expense > 0 else ""

                            # Undo the pre-applied balance change, apply correct net impact
                            # Regardless of original type, revert it and apply split reality
                            net_impact = total_income - total_expense
                            if is_income_transaction:
                                running_balance -= amount  # undo +amount
                            elif is_expense_transaction:
                                running_balance += amount  # undo -amount
                            running_balance += net_impact

                            # Update balance with corrected amount
                            balance = self.format_currency(running_balance)

                            # Show clean "- Split -" label; actual categories
                            # visible in the split dialog when user clicks to view
                            category = "- Split -"
                        else:
                            category = "(No Details)"
                    except Exception as e:
                        logger.error(f"Error loading split details for transaction {transaction['id']}: {e}")
                        category = ""

                    categorized_count += 1
                    category_status = "categorized"
                elif category and category != 'Uncategorized':
                    categorized_count += 1
                    category_status = "categorized"
                else:
                    uncategorized_count += 1
                    category_status = "uncategorized"
                    category = "Uncategorized"

                # Format transaction type for display (show QIF reference type if available)
                transaction_type = transaction.get('type', 'expense')
                bank_reference = transaction.get('bank_reference', '')

                # Extract QIF reference type from bank_reference if it exists
                if bank_reference and '|' in bank_reference:
                    qif_ref_type = bank_reference.split('|')[0]
                    if qif_ref_type:
                        display_type = qif_ref_type  # Show QIF reference type (POS, DD, AP, etc.)
                    else:
                        display_type = transaction_type.capitalize()
                elif bank_reference and bank_reference.strip():
                    # If bank_reference exists but no pipe, use it directly
                    display_type = bank_reference.strip()
                else:
                    display_type = transaction_type.capitalize()

                # Get description and clean it for display
                description = transaction.get('description', '')
                is_split_transaction = transaction['id'] in split_parent_ids
                if is_split_transaction:
                    # Clean description markers and add visual indicator
                    description = description.replace(" (SPLIT)", "").replace("(SPLIT)", "").strip()
                    if description.startswith("Split:"):
                        description = description[6:].strip()
                    description = f"> SPLIT: {description}"

                # Determine row tag for styling (alternating rows + transaction type)
                base_tag = f"{transaction_type}"
                if (start_index + i) % 2 == 1:
                    base_tag = f"{base_tag}_alt"

                # Add split styling with combined tag for visibility
                if is_split_transaction:
                    row_tag = f"{base_tag}_split {category_status}"
                else:
                    row_tag = f"{base_tag} {category_status}"

                # Convert date for display using admin date format setting
                raw_date = transaction['date']
                try:
                    display_date = datetime.datetime.strptime(raw_date, '%Y-%m-%d').strftime(_display_date_fmt)
                except Exception:
                    display_date = raw_date

                # Determine GST rate for display
                cat_id = transaction.get('category_id')
                if cat_id and cat_id in gst_cache:
                    gst_display = f"{gst_cache[cat_id]:.0f}%"
                elif cat_id:
                    gst_display = "0%"
                else:
                    gst_display = "-"

                # Prepare item data (removed checkbox column)
                item_data = (
                    transaction['id'],
                    display_date,
                    display_type,
                    category,
                    description,
                    income_amount,
                    expense_amount,
                    gst_display,
                    balance
                )

                items_to_insert.append((item_data, row_tag))

            # Batch insert all items for better performance
            batch_size = 50  # Insert in smaller batches to maintain responsiveness
            for batch_start in range(0, len(items_to_insert), batch_size):
                batch_end = min(batch_start + batch_size, len(items_to_insert))
                batch_items = items_to_insert[batch_start:batch_end]

                for item_data, row_tag in batch_items:
                    self.tree.insert("", "end", values=item_data, tags=(row_tag,))

                # Allow UI updates between batches
                if batch_end < len(items_to_insert):
                    self.update_idletasks()

            # Configure row styling
            self.configure_tree_styling()

            # Update status with categorization info
            total_count = len(transactions)
            displayed_count = len(display_transactions)

            # Update the count labels in the summary panel
            self.total_count_var.set(f"Total: {displayed_count}")
            self.categorized_count_var.set(f"Categorized: {categorized_count}")
            self.uncategorized_count_var.set(f"Uncategorized: {uncategorized_count}")

            if total_count > 0:
                categorized_percentage = (categorized_count / displayed_count) * 100 if displayed_count > 0 else 0
                status_text = f"Loaded {displayed_count} of {total_count} transactions"
                if truncated:
                    status_text += f" (limited to {displayed_count} for performance)"
                status_text += f" | Categorized: {categorized_count} ({categorized_percentage:.1f}%) | Uncategorized: {uncategorized_count}"
                self.status_var.set(status_text)
            else:
                self.status_var.set("No transactions found")
                # Reset counts when no transactions
                self.total_count_var.set("Total: 0")
                self.categorized_count_var.set("Categorized: 0")
                self.uncategorized_count_var.set("Uncategorized: 0")

        finally:
            # Re-enable tree display (headings only, no tree lines)
            self.tree.configure(show="headings")

            # Show/hide empty state
            if not self.tree.get_children():
                if not hasattr(self, '_empty_label') or not self._empty_label:
                    self._empty_label = ttk.Label(
                        self.tree.master,
                        text="No transactions to display",
                        font=("", 11),
                        foreground="gray"
                    )
                self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
            else:
                if hasattr(self, '_empty_label') and self._empty_label:
                    self._empty_label.place_forget()

    def configure_tree_styling(self):
        """Configure tree styling for better performance"""
        # Configure row colors for different transaction types and states
        self.tree.tag_configure("income", background="#f0fff0", foreground="#006400")
        self.tree.tag_configure("income_alt", background="#d8f0d8", foreground="#006400")
        self.tree.tag_configure("expense", background="#fff5f5", foreground="#8b0000")
        self.tree.tag_configure("expense_alt", background="#f0dada", foreground="#8b0000")

        # Category status styling -no foreground override so income/expense colors are preserved
        self.tree.tag_configure("categorized")
        self.tree.tag_configure("uncategorized", font=("TkDefaultFont", 9, "italic"))

        # Neutral transaction styling -standard colors, no special background
        self.tree.tag_configure("neutral", background="", foreground="")
        self.tree.tag_configure("neutral_alt", background="", foreground="")
        self.tree.tag_configure("neutral_split", background="#e6f0ff", foreground="#0047AB")

        # Split transaction styling - use background highlight for visibility
        # Create specific split tags that combine with income/expense styling
        self.tree.tag_configure("split", background="#e6f0ff", foreground="#0047AB")  # Light blue bg, cobalt blue text
        self.tree.tag_configure("income_split", background="#e6f0ff", foreground="#0047AB")
        self.tree.tag_configure("income_alt_split", background="#d6e6ff", foreground="#0047AB")
        self.tree.tag_configure("expense_split", background="#e6f0ff", foreground="#0047AB")
        self.tree.tag_configure("expense_alt_split", background="#d6e6ff", foreground="#0047AB")

        # Search match highlighting -applied to rows matching the search query
        self.tree.tag_configure("search_match", background="#fff3cd")

    def update_summary(self):
        """Update summary information with caching for better performance"""
        if not self.transaction_manager:
            return

        try:
            # Get summary from manager (this should be cached in the manager)
            summary = self.transaction_manager.get_balance_summary()

            # Update labels efficiently
            income = summary.get('income', 0)
            expenses = summary.get('expenses', 0)
            balance = summary.get('balance', 0)

            # Batch update to reduce redraws
            self.income_label.config(text=self.format_currency(income))
            self.expenses_label.config(text=self.format_currency(expenses))
            self.balance_label.config(
                text=self.format_currency(balance),
                foreground="green" if balance >= 0 else "red"
            )

        except Exception as e:
            logger.error(f"Error updating summary: {e}")
            # Show an error indicator, not a fabricated $0 - a transient
            # DB error must never look like a genuine zero balance to the
            # user (they'd have no way to tell the two apart otherwise).
            self.income_label.config(text="—")
            self.expenses_label.config(text="—")
            self.balance_label.config(text="Error", foreground="orange")

    def _debounced_filter(self):
        """Debounce search input to avoid filtering on every keystroke"""
        if self._search_after_id is not None:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(300, self.filter_transactions)

    def filter_transactions(self):
        """Filter transactions based on search, date range, account, category, type, and status - optimized"""
        if not self.transaction_manager:
            return

        self._search_after_id = None  # Clear debounce timer

        # Get filter values
        search_text = self.search_var.get().lower()
        from_date = self._normalize_filter_date(self.from_date_var.get())
        to_date = self._normalize_filter_date(self.to_date_var.get())
        account_filter = self.account_filter_var.get()
        category_filter = self.category_filter_var.get()
        type_filter = self.type_filter_var.get()
        status_filter = self.status_filter_var.get()

        # Push date, account, and type filters to SQL for performance
        sql_account_id = None
        if account_filter != "All Accounts":
            sql_account_id = self.account_map_by_name.get(account_filter)

        sql_type_name = None
        if type_filter != "All Types":
            sql_type_name = type_filter.lower()

        # Cache SQL results so Python-side filter changes (search, category, status)
        # don't re-query the database
        cache_key = (from_date or None, to_date or None, sql_account_id, sql_type_name)
        if cache_key == self._filter_cache_key and self._filter_cache_data is not None:
            all_transactions = self._filter_cache_data
        else:
            all_transactions = self.transaction_manager.get_transactions(
                sort_by="date", sort_order="ASC",
                date_from=from_date or None,
                date_to=to_date or None,
                account_id=sql_account_id,
                type_name=sql_type_name
            )
            self._filter_cache_key = cache_key
            self._filter_cache_data = all_transactions

        # Python-side filters: category, status, search text
        filtered_transactions = []
        for transaction in all_transactions:
            # Category filter
            if category_filter != "All Categories":
                if transaction.get('category_name', '') != category_filter:
                    continue

            # Status filter (categorized/uncategorized)
            category_name = transaction.get('category_name', '')
            is_categorized = category_name and category_name != 'Uncategorized'

            if status_filter == "Categorized" and not is_categorized:
                continue
            elif status_filter == "Uncategorized" and is_categorized:
                continue

            # Search text filter (most expensive, do last)
            # Use any() with short-circuit to avoid building large concatenated string
            if search_text:
                if not any(
                    search_text in str(transaction.get(f, '')).lower()
                    for f in ('id', 'date', 'description', 'amount',
                              'category_name', 'type', 'account_name')
                ):
                    continue

            filtered_transactions.append(transaction)

        # Clear existing items efficiently
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Calculate opening balance for date-filtered views
        opening_balance = 0.0
        if from_date:
            try:
                from utils.db_utils import get_db_connection
                from model.split_transaction import SplitTransaction

                split_model = SplitTransaction(self.transaction_manager.db_path)
                split_parent_ids = set(split_model.get_all_split_parent_ids())

                with get_db_connection(self.transaction_manager.db_path) as (conn, cursor):
                    # 'initial' (opening balance row) counted like recalculate_
                    # account_balance(); 'transfer' left at zero impact, same
                    # reasoning as populate_tree_with_transactions above.
                    # Split-parent rows are excluded here entirely (#489):
                    # their own stored amount/type doesn't reflect the true
                    # net impact once split into lines with a different
                    # income/expense mix, so we add that separately below.
                    q = """SELECT COALESCE(SUM(CASE WHEN type='income' THEN amount
                           WHEN type='expense' THEN -amount
                           WHEN type='initial' THEN amount ELSE 0 END), 0)
                           FROM transactions WHERE date < ?"""
                    params = [from_date]
                    if split_parent_ids:
                        placeholders = ",".join("?" * len(split_parent_ids))
                        q += f" AND id NOT IN ({placeholders})"
                        params.extend(split_parent_ids)
                    if sql_account_id is not None:
                        q += " AND account_id = ?"
                        params.append(sql_account_id)
                    cursor.execute(q, params)
                    opening_balance = cursor.fetchone()[0] or 0.0

                    pre_range_parent_ids = []
                    if split_parent_ids:
                        placeholders = ",".join("?" * len(split_parent_ids))
                        pq = f"""SELECT id FROM transactions
                                 WHERE date < ? AND id IN ({placeholders})"""
                        pq_params = [from_date] + list(split_parent_ids)
                        if sql_account_id is not None:
                            pq += " AND account_id = ?"
                            pq_params.append(sql_account_id)
                        cursor.execute(pq, pq_params)
                        pre_range_parent_ids = [row[0] for row in cursor.fetchall()]

                # True net impact of split-parent transactions dated before
                # from_date, from their split lines - mirroring
                # populate_tree_with_transactions / update_summary_for_
                # filtered_transactions (#408).
                if pre_range_parent_ids:
                    splits_by_parent = split_model.get_splits_for_ids(pre_range_parent_ids)
                    for splits in splits_by_parent.values():
                        for split in splits:
                            for line in split.get('lines', []):
                                line_amount = float(line.get('amount', 0))
                                if line.get('type', 'expense').lower() == 'income':
                                    opening_balance += line_amount
                                else:
                                    opening_balance -= line_amount
            except Exception as e:
                logger.warning(f"Could not calculate opening balance: {e}")

        # Populate tree with filtered transactions
        if filtered_transactions:
            self.populate_tree_with_transactions(
                filtered_transactions, 0, opening_balance=opening_balance)

        # Highlight rows that match the search text
        if search_text:
            for item in self.tree.get_children():
                existing_tags = list(self.tree.item(item, 'tags'))
                existing_tags.append("search_match")
                self.tree.item(item, tags=existing_tags)

        # Update status
        self.status_var.set(f"Showing {len(filtered_transactions)} of {len(all_transactions)} transactions")

    def reset_filters(self):
        """Reset all filters"""
        self.search_var.set("")
        self.from_date_var.set("")
        self.to_date_var.set("")
        self.account_filter_var.set("All Accounts")
        self.filter_transactions()

    def add_transaction(self):
        """Show improved dialog to add a new transaction"""
        if not self._check_write_permission("transactions:create", "add"):
            return
        try:
            from view.improved_transaction_dialog import ImprovedTransactionDialog

            dialog = ImprovedTransactionDialog(
                parent=self,
                transaction_manager=self.transaction_manager,
                mode="add"
            )

            result = dialog.show()

            if result and result['action'] == 'added':
                # Refresh the transaction list
                self.load_transactions()
                self.update_summary()

                # Show success message
                transaction_id = result['transaction_id']
                data = result['data']
                self.status_var.set(f"Added new {data['type']} transaction (ID: {transaction_id})")

                # If no category was assigned, mention auto-categorization
                if not data['category_id']:
                    self.status_var.set(
                        f"Added transaction (ID: {transaction_id}) - Auto-categorization may suggest categories")

        except ImportError:
            # Fallback to original dialog if import fails
            self._add_transaction_fallback()
        except Exception as e:
            logger.exception("Failed to open add transaction dialog")

            messagebox.showerror("Error", "Could not add transaction. Please try again.")

    def _add_transaction_fallback(self):
        """Fallback add transaction dialog (original implementation)"""
        # Create a new toplevel window
        add_window = tk.Toplevel(self)
        add_window.title("Add Transaction")
        add_window.geometry("500x450")
        add_window.transient(self)
        add_window.grab_set()

        def _close_add():
            self.focus_set()
            add_window.destroy()

        add_window.protocol("WM_DELETE_WINDOW", _close_add)
        add_window.bind("<Escape>", lambda e: _close_add())

        # Create a frame with padding
        frame = ttk.Frame(add_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Transaction type selection - updated to support QIF L field values
        ttk.Label(
            frame,
            text="Transaction Type:",
            font=(
                "TkDefaultFont",
                11)).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(
                0,
                10))

        _default_txn_type = SettingsManager().get_default_transaction_type().lower()
        type_var = tk.StringVar(value=_default_txn_type if _default_txn_type else "expense")
        type_combobox = ttk.Combobox(frame, textvariable=type_var, width=20, state="readonly")

        # Common transaction types including QIF L field values
        type_values = [
            "income", "expense", "transfer",  # Standard types
            "POS", "DD", "AP", "BP",  # QIF L field values
            "ATM", "CHK", "DEP", "INT", "DIV", "FEE"  # Additional QIF types
        ]
        type_combobox['values'] = type_values
        type_combobox.grid(row=0, column=1, sticky="ew", pady=(0, 10))

        # Date field with date picker
        ttk.Label(frame, text="Date:", font=("TkDefaultFont", 11)).grid(row=1, column=0, sticky="w", pady=(0, 10))
        date_picker = DatePicker(frame, initial_date=datetime.date.today())
        date_picker.grid(row=1, column=1, sticky="ew", pady=(0, 10))

        # Description field
        ttk.Label(frame, text="Description:", font=("TkDefaultFont", 11)).grid(row=2, column=0, sticky="w", pady=(0, 10))
        desc_var = tk.StringVar()
        desc_entry = ttk.Entry(frame, textvariable=desc_var)
        desc_entry.grid(row=2, column=1, sticky="ew", pady=(0, 10))

        # Amount field
        ttk.Label(
            frame,
            text=f"Amount ({self.currency_symbol}):",
            font=(
                "TkDefaultFont",
                11)).grid(
            row=3,
            column=0,
            sticky="w",
            pady=(
                0,
                10))
        amount_var = tk.DoubleVar(value=0.0)
        amount_entry = ttk.Entry(frame, textvariable=amount_var)
        amount_entry.grid(row=3, column=1, sticky="ew", pady=(0, 10))

        # Category dropdown
        ttk.Label(frame, text="Category:", font=("TkDefaultFont", 11)).grid(row=4, column=0, sticky="w", pady=(0, 10))

        # Get categories from database
        categories = self.category_model.get_all_categories()

        # Create a dictionary to map category names to IDs
        self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        category_names = list(self.category_map.keys())

        category_var = tk.StringVar()
        if category_names:
            category_var.set(category_names[0])

        category_dropdown = ttk.Combobox(frame, textvariable=category_var, values=category_names, state="readonly")
        category_dropdown.grid(row=4, column=1, sticky="ew", pady=(0, 10))

        # Account dropdown
        ttk.Label(frame, text="Account:", font=("TkDefaultFont", 11)).grid(row=5, column=0, sticky="w", pady=(0, 10))

        # Get accounts from database
        accounts = self.account_model.get_all_accounts()

        # Create a dictionary to map account names to IDs
        self.account_map = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
        account_names = list(self.account_map.keys())

        account_var = tk.StringVar()
        if account_names:
            account_var.set(account_names[0])

        account_dropdown = ttk.Combobox(frame, textvariable=account_var, values=account_names, state="readonly")
        account_dropdown.grid(row=5, column=1, sticky="ew", pady=(0, 10))

        # Notes field
        ttk.Label(frame, text="Notes:", font=("TkDefaultFont", 11)).grid(row=6, column=0, sticky="nw", pady=(0, 10))
        notes_var = tk.StringVar()
        notes_entry = ttk.Entry(frame, textvariable=notes_var)
        notes_entry.grid(row=6, column=1, sticky="ew", pady=(0, 10))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, foreground="red")
        error_label.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=8, column=0, columnspan=2, pady=(10, 0))

        def save_transaction():
            # Clear previous error
            error_var.set("")

            # Validate inputs
            try:
                # Get values
                transaction_type = type_var.get()
                date = date_picker.get_date().strftime("%Y-%m-%d")
                description = desc_var.get().strip()
                amount = amount_var.get()
                category_id = self.category_map.get(category_var.get())
                account_id = self.account_map.get(account_var.get())

                # Validate required fields
                if not description:
                    error_var.set("Description is required")
                    desc_entry.focus_set()
                    return

                if amount <= 0:
                    error_var.set("Amount must be greater than zero")
                    amount_entry.focus_set()
                    return

                if not category_id:
                    error_var.set("Category is required")
                    category_dropdown.focus_set()
                    return

                if not account_id:
                    error_var.set("Account is required")
                    account_dropdown.focus_set()
                    return

                # Add transaction
                self.transaction_manager.add_transaction(
                    date=date,
                    amount=amount,
                    account_id=account_id,
                    description=description,
                    category_id=category_id,
                    type_name=transaction_type,
                    reconciled=0
                )

                # Close window and refresh
                self.focus_set()
                add_window.destroy()
                self.load_transactions()
                self.update_summary()

                self.status_var.set(f"Added new {transaction_type} transaction")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save", command=save_transaction, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel", command=_close_add, bootstyle=DANGER)
        cancel_button.pack(side="left")

        # Configure grid column weights
        frame.columnconfigure(1, weight=1)

        # Set focus to description field
        desc_entry.focus_set()

    def split_transaction(self):
        """Split the selected transaction into multiple categories/accounts"""
        if not self._check_write_permission("transactions:update", "edit"):
            return
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to split")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        values = self.tree.item(selected[0], "values")
        if not values:
            return
        transaction_id = values[self.COL['id']]

        # Get transaction details via direct DB lookup
        try:
            transaction = self.transaction_manager.get_transaction(int(transaction_id))
            if not transaction:
                messagebox.showerror("Error", f"Transaction with ID {transaction_id} not found")
                return
        except Exception as e:
            self._show_error("Error", "Failed to load transaction details.", e)
            return

        # Check if transaction is already split (DB-based check)
        try:
            from model.split_transaction import SplitTransaction
            split_model = SplitTransaction(self.transaction_manager.db_path)
            existing_splits = split_model.get_transaction_splits(int(transaction_id))
            if existing_splits:
                messagebox.showwarning("Warning", "This transaction has already been split")
                return
        except Exception as e:
            # Fail safe: if we can't verify whether it's already split, don't
            # let the user create a second, conflicting split on top of an
            # existing one — that would double-count the amount in reports.
            logger.error(f"Failed to check existing splits for transaction {transaction_id}: {e}")
            self._show_error(
                "Error",
                "Could not verify whether this transaction has already been split. Please try again.",
                e
            )
            return

        # Import new simplified split dialog
        try:
            from view.simple_split_dialog import SimpleSplitDialog

            # Show simplified split dialog matching the reference image
            dialog = SimpleSplitDialog(
                parent=self,
                db_path=self.transaction_manager.db_path,
                transaction_data=transaction,
                callback=self.refresh_after_split
            )
        except ImportError as e:
            logger.exception("Split transaction feature not available")

            messagebox.showerror("Error", "Split transaction feature is not available.")
        except Exception as e:
            logger.exception("Failed to open split transaction dialog")

            messagebox.showerror("Error", "Could not open the split transaction dialog. Please try again.")

    def refresh_after_split(self):
        """Refresh the transaction list after splitting"""
        self.load_transactions()
        self.update_summary()

    def start_inline_edit(self, event=None):
        """Start inline editing of selected cell - optimized for performance with enhanced robustness"""
        if not self._check_write_permission("transactions:update", "edit"):
            return
        try:
            # Cancel any existing edit first
            if self.edit_widget is not None:
                self.cancel_inline_edit()

            selection = self.tree.selection()
            if not selection:
                return

            item = selection[0]

            # Safely get column from event
            if event:
                try:
                    column = self.tree.identify_column(event.x)
                except Exception:
                    column = "#4"  # Default to category column
            else:
                column = "#4"

            # Map treeview column identifiers (#1-based) to column names via COL
            column_map = {f"#{i+1}": name for name, i in self.COL.items()}
            column_name = column_map.get(column, "category")

            # Only allow editing of category and type columns
            if column_name not in ["category", "type"]:
                return

            self.editing_item = item
            self.editing_column = column_name
            self._edit_item = item
            self._edit_column = column

            # Get current value with updated column indices
            # New structure: id(0), date(1), type(2), category(3), description(4), income(5), expense(6), balance(7)
            values = self.tree.item(item, "values")
            if not values:
                return

            if column_name == "category":
                current_value = values[self.COL['category']] if len(values) > self.COL['category'] else ""  # Category is now column 3
            elif column_name == "type":
                current_value = values[2] if len(values) > 2 else ""  # Type is now column 2
            else:
                current_value = ""

            # Get cell position
            bbox = self.tree.bbox(item, column)
            if not bbox:
                return

            x, y, width, height = bbox

            # Create optimized edit widget based on column
            if column_name == "category":
                self._create_category_editor(current_value, x, y, width, height)
            elif column_name == "type":
                self._create_type_editor(current_value, x, y, width, height)

            # Bind Configure to reposition edit widget on scroll/resize
            def _reposition_edit(event=None):
                if hasattr(self, 'edit_widget') and self.edit_widget and self.edit_widget.winfo_exists():
                    try:
                        bbox = self.tree.bbox(self._edit_item, self._edit_column)
                        if bbox:
                            self.edit_widget.place(x=bbox[0], y=bbox[1], width=bbox[2], height=bbox[3])
                        else:
                            self.cancel_inline_edit()
                    except Exception:
                        self.cancel_inline_edit()

            self.tree.bind("<Configure>", _reposition_edit, add="+")

        except Exception as e:
            logger.error(f"Error starting inline edit: {e}")
            self.cancel_inline_edit()

    def _create_category_editor(self, current_value, x, y, width, height):
        """Create and setup category editor with Combobox (dropdown + autocomplete typing)"""
        try:
            # Get categories from database grouped by type
            if not hasattr(self, '_cached_categories_grouped') or not self._cached_categories_grouped:
                self._build_grouped_category_cache()

            # Create Combobox -native dropdown arrow for manual browsing,
            # plus our custom autocomplete popup on typing
            self.edit_widget = ttk.Combobox(self.tree, values=self._cached_categories_selectable)

            # Store full category list for search filtering
            self._category_search_list = self._cached_categories_flat.copy()
            self._category_search_text = ""

            # Set current value
            if current_value and current_value in self._cached_categories_flat:
                self.edit_widget.set(current_value)

            # Position the widget
            self.edit_widget.place(x=x, y=y, width=width, height=height)

            # When user picks from native dropdown, finish the edit
            self.edit_widget.bind("<<ComboboxSelected>>", self._on_combobox_selected)

            # Event bindings for autocomplete typing
            self.edit_widget.bind("<Return>", self._on_category_enter)
            self.edit_widget.bind("<Escape>", lambda e: self.cancel_inline_edit())
            self.edit_widget.bind("<KeyRelease>", self._on_category_keypress)
            self.edit_widget.bind("<Up>", self._on_category_arrow)
            self.edit_widget.bind("<Down>", self._on_category_arrow)

            # Bind scroll events to cancel editing (only once per edit session)
            if not self._scroll_bindings_active:
                self.tree.bind("<MouseWheel>", self._on_tree_scroll_cancel_edit)
                self.tree.bind("<Button-4>", self._on_tree_scroll_cancel_edit)
                self.tree.bind("<Button-5>", self._on_tree_scroll_cancel_edit)
                self._scroll_bindings_active = True

            # Focus the entry for typing
            self.edit_widget.focus_set()
            self.winfo_toplevel().update_idletasks()

            # Select all text and position cursor at end for immediate typing
            self.edit_widget.selection_range(0, tk.END)
            self.edit_widget.icursor(tk.END)

        except Exception as e:
            logger.error(f"Error creating category editor: {e}")
            messagebox.showerror("Error", "Could not load categories. Please try again.")
            self.cancel_inline_edit()

    def _build_grouped_category_cache(self):
        """Build category cache grouped by type (Income, Expense, Balance Sheet)"""
        try:
            if not hasattr(self, 'category_model'):
                self.category_model = Category(self.transaction_manager.db_path)  # fallback only
            categories = self.category_model.get_all_categories()
            (self._cached_categories_flat,
             self._cached_categories_selectable,
             self._cached_categories_grouped) = self.build_grouped_category_cache(categories)
        except Exception as e:
            logger.error(f"Error building category cache: {e}")
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def _on_category_keypress(self, event):
        """Handle keyboard input for category search/filter"""
        if not self.edit_widget:
            return
        self.autocomplete_keypress(event, self.edit_widget, self._capture_and_filter_categories)

    def _capture_and_filter_categories(self):
        """Capture current typed text then filter"""
        try:
            if not self.edit_widget:
                return
            typed_text = self.edit_widget.get()
            self.filter_and_show(
                typed_text, self._cached_categories_selectable,
                self.edit_widget, on_select=lambda v: self.finish_inline_edit(),
            )
        except Exception as e:
            logger.error(f"Error in capture and filter: {e}")

    def _on_category_arrow(self, event):
        """Handle arrow key navigation in category autocomplete popup"""
        if not self.edit_widget:
            return
        return self.autocomplete_arrow(event, self.edit_widget)

    def _on_category_enter(self, event):
        """Handle Enter key in category editor"""
        try:
            if not self.edit_widget:
                return

            def _on_enter_select(value):
                if value and value.strip():
                    self.finish_inline_edit()
                else:
                    self.cancel_inline_edit()

            return self.autocomplete_enter(
                event, self._cached_categories_selectable,
                self.edit_widget, on_select=_on_enter_select,
            )
        except Exception as e:
            logger.error(f"Error in category enter: {e}")
            self.cancel_inline_edit()

    def _on_combobox_selected(self, event=None):
        """Handle selection from the native Combobox dropdown"""
        try:
            if not self.edit_widget:
                return
            # Hide custom autocomplete popup if open
            self.hide_autocomplete()
            self.finish_inline_edit()
        except Exception as e:
            logger.error(f"Error in combobox selection: {e}")

    def _on_tree_scroll_cancel_edit(self, event):
        """Cancel inline editing when tree is scrolled"""
        try:
            if self.edit_widget is not None:
                self.cancel_inline_edit()
            # Allow the scroll event to propagate
            return None
        except Exception as e:
            logger.error(f"Error canceling edit on scroll: {e}")

    def _create_type_editor(self, current_value, x, y, width, height):
        """Create and setup type editor with validation"""
        try:
            # Create entry widget for type editing
            self.edit_widget = ttk.Entry(self.tree)
            self.edit_widget.insert(0, current_value)

            # Position the widget
            self.edit_widget.place(x=x, y=y, width=width, height=height)

            # Bind events
            self.edit_widget.bind("<Return>", lambda e: self.finish_inline_edit())
            self.edit_widget.bind("<Escape>", lambda e: self.cancel_inline_edit())
            self.edit_widget.bind("<FocusOut>", lambda e: self.finish_inline_edit())

            # Focus
            self.edit_widget.focus_set()
            self.edit_widget.select_range(0, tk.END)  # Select all text for easy replacement

        except Exception as e:
            logger.error(f"Error creating type editor: {e}")
            self.cancel_inline_edit()

    def finish_inline_edit(self):
        """Finish inline editing and save changes - enhanced with robust error handling"""
        # Initialise these before the try block so the finally clause can always
        # reference them safely, regardless of which early-return path is taken.
        should_advance = False
        current_item = None

        try:
            if not self.edit_widget or not self.editing_item:
                return

            # Get new value efficiently
            try:
                new_value = self.edit_widget.get().strip()
            except Exception:
                new_value = ""

            # Get current values from tree
            try:
                values = self.tree.item(self.editing_item, "values")
            except Exception:
                self.cancel_inline_edit()
                return

            if not values:
                self.cancel_inline_edit()
                return

            # Get current value based on column
            if self.editing_column == "category":
                current_value = values[self.COL['category']] if len(values) > self.COL['category'] else ""
            elif self.editing_column == "type":
                current_value = values[2] if len(values) > 2 else ""
            else:
                current_value = ""

            # Skip if no change
            if new_value == current_value:
                self.cancel_inline_edit()
                return

            # Validate new value is not empty
            if not new_value:
                messagebox.showwarning("Validation", "Value cannot be empty")
                self.cancel_inline_edit()
                return

            # Get transaction ID
            transaction_id = values[self.COL['id']] if len(values) > 0 else None
            if not transaction_id:
                messagebox.showerror("Error", "Could not identify transaction")
                self.cancel_inline_edit()
                return

            # Capture state for continuous categorization before cleanup.
            # Assigned here so the finally block can use them even if an exception
            # is raised inside the inner try below.
            was_category_edit = self.editing_column == "category"
            current_item = self.editing_item
            should_advance = self._continuous_categorization_mode and was_category_edit

            # Update based on column type
            try:
                if self.editing_column == "category":
                    self._update_category_efficiently(transaction_id, new_value, values)
                elif self.editing_column == "type":
                    self._update_type_efficiently(transaction_id, new_value, values)

                # Optimized summary update - only if needed
                self._update_summary_if_needed()

            except Exception as e:
                logger.error(f"Error updating transaction: {e}")
                self._show_error("Error", "Failed to update transaction.", e)
                should_advance = False

        except Exception as e:
            logger.error(f"Unexpected error in finish_inline_edit: {e}")
            should_advance = False
            current_item = None
        finally:
            # Always destroy the edit widget and reset editing state
            self.cancel_inline_edit()
            # Schedule advance to next uncategorized after cleanup
            if should_advance and current_item:
                self._safe_after(80, lambda: self._advance_to_next_uncategorized(current_item))

    def clear_category_cache(self):
        """Clear cached categories when they are updated"""
        try:
            if hasattr(self, '_cached_categories'):
                self._cached_categories = None
            if hasattr(self, '_category_id_cache'):
                self._category_id_cache = None
            # Clear grouped category caches
            if hasattr(self, '_cached_categories_grouped'):
                self._cached_categories_grouped = None
            if hasattr(self, '_cached_categories_flat'):
                self._cached_categories_flat = None
            if hasattr(self, '_cached_categories_selectable'):
                self._cached_categories_selectable = None
        except Exception as e:
            # Log the error but don't raise it since this is a cleanup operation
            logger.warning(f"Warning: Error clearing category cache: {str(e)}")

    def cancel_inline_edit(self):
        """Cancel inline editing with robust cleanup to prevent recursion and errors"""
        try:
            # Close autocomplete popup first
            self.hide_autocomplete()

            # Clear arrow navigation state
            self._ac_arrow_original = None

            # Reset continuous categorization mode on cancel
            self._continuous_categorization_mode = False

            # Unbind scroll events from tree first
            if self._scroll_bindings_active and hasattr(self, 'tree') and self.tree is not None:
                try:
                    self.tree.unbind("<MouseWheel>")
                    self.tree.unbind("<Button-4>")
                    self.tree.unbind("<Button-5>")
                except Exception:
                    logger.debug("Failed to unbind scroll events")
                self._scroll_bindings_active = False

            # Clean up edit widget
            if self.edit_widget is not None:
                try:
                    # Unbind specific events to prevent callbacks
                    for seq in ("<Return>", "<Escape>", "<FocusOut>", "<KeyRelease>",
                                "<<ComboboxSelected>>", "<Button-1>", "<Down>", "<Up>"):
                        try:
                            self.edit_widget.unbind(seq)
                        except Exception:
                            pass
                except Exception:
                    pass

                try:
                    # Remove from display
                    self.edit_widget.place_forget()
                except Exception:
                    pass

                try:
                    # Destroy the widget
                    self.edit_widget.destroy()
                except Exception:
                    pass
                finally:
                    self.edit_widget = None

            # Clear editing state
            self.editing_item = None
            self.editing_column = None

            # Force focus back to main tree
            if hasattr(self, 'tree') and self.tree is not None:
                try:
                    self.tree.focus_set()
                except Exception:
                    pass

        except Exception as e:
            logger.error(f"Error during inline edit cleanup: {e}")
            # Ensure state is cleared even if cleanup fails
            self.edit_widget = None
            self.editing_item = None
            self.editing_column = None

    def _find_next_uncategorized(self, start_item=None):
        """Find the next uncategorized transaction in the treeview, wrapping around"""
        try:
            children = self.tree.get_children()
            if not children:
                return None

            # Find start index
            start_idx = 0
            if start_item:
                try:
                    start_idx = list(children).index(start_item) + 1
                except ValueError:
                    start_idx = 0

            # Search from start_item to end, then wrap to beginning
            search_order = list(children[start_idx:]) + list(children[:start_idx])

            for item in search_order:
                values = self.tree.item(item, "values")
                if len(values) > 3:
                    category = str(values[self.COL['category']]).strip()
                    if not category or category == "Uncategorized":
                        return item

            return None
        except Exception as e:
            logger.error(f"Error finding next uncategorized: {e}")
            return None

    # --- Split detail hover popup methods ---

    def _on_tree_motion(self, event):
        """Detect when mouse hovers over a split row and schedule popup.
        Also shows hand cursor on sortable column headings (#324)."""
        # Show hand cursor when hovering over sortable column headings
        region = self.tree.identify_region(event.x, event.y)
        if region == "heading":
            self.tree.configure(cursor="hand2")
        else:
            self.tree.configure(cursor="")

        row_id = self.tree.identify_row(event.y)
        if not row_id:
            self._hide_split_popup()
            self._last_hover_row = None
            return

        # Skip processing if still on the same row (60fps optimization)
        if row_id == getattr(self, '_last_hover_row', None):
            return
        self._last_hover_row = row_id

        tags = self.tree.item(row_id, "tags")
        is_split = any("_split" in str(t) for t in tags)

        if not is_split:
            self._hide_split_popup()
            return

        # Already showing popup for this item -keep it
        if self._split_popup_current_item == row_id and self._split_popup:
            try:
                if self._split_popup.winfo_exists():
                    return
            except Exception:
                pass

        # Cancel pending, schedule new
        if self._split_popup_after_id:
            self.after_cancel(self._split_popup_after_id)
        self._split_popup_after_id = self.after(350, lambda rid=row_id: self._show_split_popup(rid))

    def _show_split_popup(self, item):
        """Show a hover popup with split line breakdown."""
        self._split_popup_after_id = None

        if not self.tree.exists(item):
            return

        # Verify mouse is still over this item
        try:
            ptr_y = self.tree.winfo_pointery() - self.tree.winfo_rooty()
            current_row = self.tree.identify_row(ptr_y)
            if current_row != item:
                return
        except Exception:
            pass

        values = self.tree.item(item, "values")
        if not values:
            return

        transaction_id = values[self.COL['id']]
        try:
            transaction_id = int(transaction_id)
        except (ValueError, TypeError):
            return

        # Try cache first, fall back to DB query
        splits = self._split_details_cache_ref.get(transaction_id)
        if not splits:
            try:
                from model.split_transaction import SplitTransaction
                split_model = SplitTransaction(self.transaction_manager.db_path)
                splits = split_model.get_transaction_splits(transaction_id)
                if splits:
                    # Cap cache at 200 entries to prevent unbounded growth
                    if len(self._split_details_cache_ref) >= 200:
                        # Remove oldest ~half of entries
                        keys = list(self._split_details_cache_ref.keys())
                        for k in keys[:100]:
                            del self._split_details_cache_ref[k]
                    self._split_details_cache_ref[transaction_id] = splits
            except Exception as e:
                logger.error(f"Error loading split details: {e}")

        if not splits:
            return

        self._hide_split_popup()
        self._split_popup_current_item = item

        # Create popup -withdraw first then deiconify for stable rendering in exe
        popup = tk.Toplevel(self)
        popup.withdraw()
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        self._split_popup = popup

        outer = tk.Frame(popup, bg="#37474f", padx=1, pady=1)
        outer.pack(fill="both", expand=True)
        inner = tk.Frame(outer, bg="#ffffff", padx=10, pady=8)
        inner.pack(fill="both", expand=True)

        # Title
        tk.Label(inner, text="Split Breakdown", font=("TkDefaultFont", 10, "bold"),
                 bg="#ffffff", fg="#333333").pack(anchor="w")
        tk.Frame(inner, bg="#cccccc", height=1).pack(fill="x", pady=(4, 6))

        # Header row
        hdr = tk.Frame(inner, bg="#f5f5f5")
        hdr.pack(fill="x")
        hdr_font = ("TkDefaultFont", 9, "bold")
        tk.Label(hdr, text="Category", font=hdr_font, width=20, anchor="w", bg="#f5f5f5").pack(side="left")
        tk.Label(hdr, text="Type", font=hdr_font, width=8, anchor="center", bg="#f5f5f5").pack(side="left")
        tk.Label(hdr, text="Amount", font=hdr_font, width=12, anchor="e", bg="#f5f5f5").pack(side="left")

        # Data rows with totals
        total_income = 0.0
        total_expense = 0.0
        row_font = ("TkDefaultFont", 9)
        alt = False

        for split in splits:
            for line in split.get('lines', []):
                cat = line.get('category_name', 'Uncategorized')
                line_type = line.get('type', 'expense').lower()
                amt = float(line.get('amount', 0))
                type_label = line_type.capitalize()

                if line_type == 'income':
                    total_income += amt
                    fg = "#006400"
                else:
                    total_expense += amt
                    fg = "#8b0000"

                row_bg = "#ffffff" if not alt else "#f9f9f9"
                alt = not alt

                row = tk.Frame(inner, bg=row_bg)
                row.pack(fill="x")
                tk.Label(row, text=cat, font=row_font, width=20, anchor="w", bg=row_bg, fg="#333333").pack(side="left")
                tk.Label(row, text=type_label, font=row_font, width=8, anchor="center", bg=row_bg, fg=fg).pack(side="left")
                tk.Label(row, text=self.format_currency(amt), font=row_font, width=12, anchor="e", bg=row_bg, fg=fg).pack(side="left")

        # Totals separator + row
        tk.Frame(inner, bg="#cccccc", height=1).pack(fill="x", pady=(4, 3))
        totals = tk.Frame(inner, bg="#ffffff")
        totals.pack(fill="x")
        total_font = ("TkDefaultFont", 9, "bold")

        net = total_income - total_expense
        net_color = "#006400" if net >= 0 else "#8b0000"

        if total_income > 0:
            tk.Label(totals, text=f"Income: {self.format_currency(total_income)}",
                     font=total_font, bg="#ffffff", fg="#006400").pack(side="left", padx=(0, 10))
        if total_expense > 0:
            tk.Label(totals, text=f"Expense: {self.format_currency(total_expense)}",
                     font=total_font, bg="#ffffff", fg="#8b0000").pack(side="left", padx=(0, 10))
        tk.Label(totals, text=f"Net: {self.format_currency(abs(net))}",
                 font=total_font, bg="#ffffff", fg=net_color).pack(side="left")

        # Position below the row, clamped to screen
        popup.update_idletasks()
        pw = popup.winfo_reqwidth()
        ph = popup.winfo_reqheight()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()

        bbox = self.tree.bbox(item)
        if bbox:
            x = self.tree.winfo_rootx() + bbox[0] + 30
            y = self.tree.winfo_rooty() + bbox[1] + bbox[3] + 4
        else:
            x = self.tree.winfo_pointerx() + 10
            y = self.tree.winfo_pointery() + 15

        # Clamp to screen edges
        if x + pw > screen_w - 10:
            x = screen_w - pw - 10
        if y + ph > screen_h - 40:
            y = y - ph - (bbox[3] + 8 if bbox else 30)
        x = max(5, x)
        y = max(5, y)

        popup.geometry(f"+{x}+{y}")
        popup.deiconify()

    def _hide_split_popup(self):
        """Withdraw and destroy the split popup."""
        if self._split_popup_after_id:
            self.after_cancel(self._split_popup_after_id)
            self._split_popup_after_id = None
        if self._split_popup:
            try:
                self._split_popup.destroy()
            except Exception:
                pass
            self._split_popup = None
        self._split_popup_current_item = None

    def _on_tree_down_arrow(self, event):
        """Handle Down Arrow on treeview -jump to next uncategorized and open category editor"""
        try:
            # If editing is active, let normal behavior handle it
            if self.edit_widget is not None:
                return

            selection = self.tree.selection()
            start_item = selection[0] if selection else None

            next_item = self._find_next_uncategorized(start_item)
            if next_item:
                # Select and scroll to the item
                self.tree.selection_set(next_item)
                self.tree.see(next_item)
                self.tree.focus(next_item)

                # Enable continuous categorization mode
                self._continuous_categorization_mode = True

                # Trigger category edit after UI updates
                self._safe_after(50, lambda: self._trigger_category_edit(next_item))
            else:
                self._continuous_categorization_mode = False
                self.status_var.set("No more uncategorized transactions")

            return "break"
        except Exception as e:
            logger.error(f"Error in tree down arrow: {e}")

    def _trigger_category_edit(self, item):
        """Programmatically open the inline category editor on a specific item"""
        try:
            if not item or not self.tree.exists(item):
                return

            # Ensure item is selected
            self.tree.selection_set(item)
            self.tree.focus(item)

            # Set up editing state
            self.editing_item = item
            self.editing_column = "category"

            # Get current value
            values = self.tree.item(item, "values")
            if not values:
                return

            current_value = values[self.COL['category']] if len(values) > self.COL['category'] else ""

            # Get cell position for column #4 (category)
            bbox = self.tree.bbox(item, "#4")
            if not bbox:
                # Item might not be visible yet, try again
                self.tree.see(item)
                self.tree.update_idletasks()
                bbox = self.tree.bbox(item, "#4")
                if not bbox:
                    return

            x, y, width, height = bbox

            # Create the category editor (without auto-open dropdown)
            self._create_category_editor_no_dropdown(current_value, x, y, width, height)

        except Exception as e:
            logger.error(f"Error triggering category edit: {e}")

    def _create_category_editor_no_dropdown(self, current_value, x, y, width, height):
        """Create category editor focused for typing, with autocomplete popup"""
        try:
            # Cancel any existing edit
            if self.edit_widget is not None:
                self.cancel_inline_edit()

            # Get categories
            if not hasattr(self, '_cached_categories_grouped') or not self._cached_categories_grouped:
                self._build_grouped_category_cache()

            # Create Entry widget instead of Combobox
            self.edit_widget = ttk.Entry(self.tree)

            # Store full category list for search filtering
            self._category_search_list = self._cached_categories_flat.copy()
            self._category_search_text = ""

            # Start empty for typing
            self.edit_widget.insert(0, "")

            # Position the widget
            self.edit_widget.place(x=x, y=y, width=width, height=height)

            # Event bindings
            self.edit_widget.bind("<Return>", self._on_category_enter)
            self.edit_widget.bind("<Escape>", lambda e: self.cancel_inline_edit())
            self.edit_widget.bind("<KeyRelease>", self._on_category_keypress)
            self.edit_widget.bind("<Up>", self._on_category_arrow)
            self.edit_widget.bind("<Down>", self._on_category_arrow)

            # Bind scroll events to cancel editing
            self.tree.bind("<MouseWheel>", self._on_tree_scroll_cancel_edit)
            self.tree.bind("<Button-4>", self._on_tree_scroll_cancel_edit)
            self.tree.bind("<Button-5>", self._on_tree_scroll_cancel_edit)

            # Focus the entry for typing
            self.edit_widget.focus_set()

        except Exception as e:
            logger.error(f"Error creating category editor (no dropdown): {e}")
            self.cancel_inline_edit()

    def _advance_to_next_uncategorized(self, from_item):
        """After successful categorization, auto-jump to next uncategorized"""
        try:
            next_item = self._find_next_uncategorized(from_item)
            if next_item:
                # Re-enable continuous mode for the next edit
                self._continuous_categorization_mode = True
                self.tree.selection_set(next_item)
                self.tree.see(next_item)
                self.tree.focus(next_item)
                self._safe_after(50, lambda: self._trigger_category_edit(next_item))
            else:
                self._continuous_categorization_mode = False
                self.status_var.set("All transactions categorized!")
        except Exception as e:
            logger.error(f"Error advancing to next uncategorized: {e}")
            self._continuous_categorization_mode = False

    def _update_category_efficiently(self, transaction_id, new_value, values):
        """Efficiently update category with optimized caching and robust error handling"""
        try:
            # Build/use category cache efficiently
            if not hasattr(self, '_category_id_cache') or self._category_id_cache is None:
                try:
                    if not hasattr(self, 'category_model'):
                        self.category_model = Category(self.transaction_manager.db_path)

                    categories = self.category_model.get_all_categories()
                    if not categories:
                        raise ValueError("No categories found in database")

                    self._category_id_cache = {}
                    for cat in categories:
                        if cat and isinstance(cat, dict) and 'name' in cat and 'id' in cat:
                            self._category_id_cache[cat['name']] = cat['id']

                    if not self._category_id_cache:
                        raise ValueError("Failed to build category cache")

                except Exception as cache_error:
                    logger.error(f"Error building category cache: {cache_error}")
                    raise ValueError(f"Failed to load categories: {str(cache_error)}")

            # Look up and update category
            category_id = self._category_id_cache.get(new_value)
            if category_id:
                try:
                    # Update in database
                    self.transaction_manager.update_transaction_category(transaction_id, category_id)

                    # Update tree item directly for immediate feedback
                    updated_values = list(values)
                    updated_values[self.COL['category']] = new_value
                    self.tree.item(self.editing_item, values=updated_values)

                    # Auto-apply to uncategorized transactions with exact same description
                    description = str(values[self.COL['description']]).strip()
                    auto_count = self._auto_apply_category_to_matching(
                        transaction_id, description, category_id, new_value)

                    if auto_count > 0:
                        self.status_var.set(
                            f"Category updated to '{new_value}' (+{auto_count} matching)")
                    else:
                        self.status_var.set(f"Category updated to '{new_value}'")

                except Exception as update_error:
                    logger.error(f"Error updating category in database: {update_error}")
                    raise ValueError(f"Failed to update category: {str(update_error)}")
            else:
                # Category not found - provide helpful error message
                available = sorted(list(self._category_id_cache.keys()))[:5] if self._category_id_cache else []
                error_msg = f"Category '{new_value}' not found."
                if available:
                    error_msg += f"\n\nAvailable categories:\n" + "\n".join(f"- {cat}" for cat in available)
                    if len(self._category_id_cache) > 5:
                        error_msg += f"\n... and {len(self._category_id_cache) - 5} more"
                raise ValueError(error_msg)

        except Exception as e:
            # Clear cache on error to force refresh next time
            if hasattr(self, '_category_id_cache'):
                self._category_id_cache = None
            raise e

    def _auto_apply_category_to_matching(self, source_id, description, category_id, category_name):
        """Silently apply category to all uncategorized transactions with the exact same description.

        This runs a single SQL UPDATE -no background threads, no similarity engine.
        Only exact matches (case-insensitive, trimmed) are affected.

        Returns:
            Number of additional transactions updated.
        """
        if not description:
            return 0
        try:
            from utils.db_utils import get_db_connection
            with get_db_connection(self.transaction_manager.db_path) as (conn, cursor):
                cursor.execute("""
                    UPDATE transactions
                    SET category_id = ?
                    WHERE id != ?
                      AND (category_id IS NULL OR category_id = 1)
                      AND LOWER(TRIM(description)) = LOWER(TRIM(?))
                """, (category_id, source_id, description))
                count = cursor.rowcount
                conn.commit()

            if count > 0:
                logger.info(f"Auto-applied '{category_name}' to {count} matching transactions")
                # Refresh tree preserving scroll position and selection
                def _refresh_preserving_state():
                    try:
                        tree = self.tree
                        yview = tree.yview()
                        selection = tree.selection()
                        focus_item = tree.focus()
                        self.load_transactions()
                        tree.yview_moveto(yview[0])
                        for item in selection:
                            if tree.exists(item):
                                tree.selection_add(item)
                        if focus_item and tree.exists(focus_item):
                            tree.focus(focus_item)
                    except Exception:
                        self.load_transactions()
                self.after(100, _refresh_preserving_state)
            return count
        except Exception as e:
            logger.error(f"Error in auto-apply: {e}")
            return 0

    def _check_and_apply_to_similar(self, transaction_id, category_id, category_name):
        """
        === PHASE 4: Smart Category Auto-Apply ===
        Check if transaction has similar uncategorized transactions and auto-apply category
        """
        try:
            from model.smart_categorization_manager import get_smart_categorization_manager
            from utils.background_worker import run_in_background

            # Get smart categorization manager
            manager = get_smart_categorization_manager(self.transaction_manager.db_path)

            # Check if this transaction is in a similarity group
            group = manager.find_similar_to_transaction(transaction_id)

            if not group:
                # No existing group, let's check if there are similar uncategorized transactions
                def find_similar_task():
                    """Background: Find similar transactions"""
                    # Targeted SQL query instead of loading all transactions
                    from utils.db_utils import get_db_connection
                    uncategorized_ids = []
                    try:
                        with get_db_connection(self.transaction_manager.db_path) as (conn, cursor):
                            cursor.execute(
                                "SELECT id FROM transactions "
                                "WHERE (category_id IS NULL OR category_id = 1) "
                                "AND id != ? LIMIT 100",
                                (transaction_id,)
                            )
                            uncategorized_ids = [row[0] for row in cursor.fetchall()]
                    except Exception:
                        pass

                    if uncategorized_ids:
                        # Quick scan for this specific transaction
                        groups, stats = manager.scan_for_similar_groups([transaction_id] + uncategorized_ids)
                        return (groups, stats)
                    return ([], {})

                def on_similar_found(result):
                    """Handle found similar transactions"""
                    if not self.winfo_exists():
                        return
                    groups, stats = result
                    if groups and len(groups) > 0:
                        first_group = groups[0]
                        if first_group.get_total_count() > 1:
                            # Found similar transactions!
                            similar_count = len(first_group.similar_transactions)

                            # Auto-apply category to similar transactions
                            applied_count = manager.apply_category_to_group(
                                first_group.group_id,
                                category_id,
                                exclude_transaction_ids=[transaction_id]
                            )

                            if applied_count > 0:
                                # Show success toast
                                self.show_toast(
                                    message=f"OK: Category '{category_name}' applied to {applied_count} similar transaction(s)!",
                                    action_text="Review",
                                    action_callback=lambda cname=category_name, g=first_group: self._show_applied_transactions(
                                        g, cname),
                                    style="success",
                                    duration=7000
                                )

                                # Refresh transaction list to show updated categories
                                self._safe_after(500, self.load_transactions)

                # Run similarity check in background
                run_in_background(
                    task=find_similar_task,
                    on_success=on_similar_found,
                    on_error=lambda e: logger.error(f"Error finding similar transactions: {e}"),
                    name="find_similar_after_category_change"
                )
            else:
                # Transaction is in existing group, apply to all in group
                applied_count = manager.apply_category_to_group(
                    group.group_id,
                    category_id,
                    exclude_transaction_ids=[transaction_id]
                )

                if applied_count > 0:
                    self.show_toast(
                        message=f"OK: Category '{category_name}' applied to {applied_count} similar transaction(s)!",
                        action_text="Undo",
                        action_callback=lambda: self._undo_category_application(group, transaction_id),
                        style="success",
                        duration=7000
                    )

                    # Refresh transaction list
                    self._safe_after(500, self.load_transactions)

        except Exception as e:
            logger.exception("Error in _check_and_apply_to_similar")

    def _show_applied_transactions(self, group, category_name=""):
        """Show a detailed review dialog of transactions that had category applied"""
        try:
            transactions = list(group.similar_transactions)
            count = len(transactions)
            currency = getattr(self, 'currency_symbol', '$')

            dialog = tk.Toplevel(self)
            dialog.title("Categorized Transactions")
            dialog.geometry("750x420")
            dialog.transient(self.winfo_toplevel())
            dialog.grab_set()
            dialog.focus_force()
            dialog.resizable(True, True)

            def _close_applied():
                self.focus_set()
                dialog.destroy()

            dialog.protocol("WM_DELETE_WINDOW", _close_applied)
            dialog.bind("<Escape>", lambda e: _close_applied())

            # Center on parent window
            self.winfo_toplevel().update_idletasks()
            px = self.winfo_toplevel().winfo_x()
            py = self.winfo_toplevel().winfo_y()
            pw = self.winfo_toplevel().winfo_width()
            ph = self.winfo_toplevel().winfo_height()
            dialog.geometry(f"750x420+{px + (pw - 750) // 2}+{py + (ph - 420) // 2}")

            # Header with count
            header_frame = ttk.Frame(dialog)
            header_frame.pack(fill="x", padx=15, pady=(12, 4))

            header_text = f"{count} transaction(s) categorized as '{category_name}'" if category_name else f"{count} transaction(s) categorized"
            self._review_header_var = tk.StringVar(value=header_text)
            header = ttk.Label(header_frame, textvariable=self._review_header_var, font=("TkDefaultFont", 11, "bold"))
            header.pack(side="left")

            # Hint label
            hint = ttk.Label(dialog, text="Select a transaction and click Remove to exclude it from this category.",
                             font=("TkDefaultFont", 9), foreground="#888888")
            hint.pack(padx=15, pady=(0, 6), anchor="w")

            # Treeview with scrollbar
            tree_frame = ttk.Frame(dialog)
            tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 8))

            columns = ("id", "date", "type", "description", "amount")
            review_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12, selectmode="extended")

            review_tree.heading("id", text="ID", anchor="w")
            review_tree.heading("date", text="Date", anchor="w")
            review_tree.heading("type", text="Type", anchor="w")
            review_tree.heading("description", text="Description", anchor="w")
            review_tree.heading("amount", text="Amount", anchor="e")

            review_tree.column("id", width=45, minwidth=40, stretch=False)
            review_tree.column("date", width=85, minwidth=75, stretch=False)
            review_tree.column("type", width=75, minwidth=60, stretch=False)
            review_tree.column("description", width=350, minwidth=200, stretch=True)
            review_tree.column("amount", width=110, minwidth=90, stretch=False, anchor="e")

            scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=review_tree.yview)
            review_tree.configure(yscrollcommand=scrollbar.set)

            review_tree.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            # Populate rows -hoist format outside loop
            _disp_fmt = SettingsManager().get_date_format()
            for t in transactions:
                tid = t.get('id', '')
                raw_date = t.get('date', '')
                date_str = raw_date
                if raw_date:
                    try:
                        from datetime import datetime as dt
                        _parse_fmts = ["%Y-%m-%d"]
                        if _disp_fmt and _disp_fmt not in _parse_fmts:
                            _parse_fmts.append(_disp_fmt)
                        _parse_fmts.extend(["%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"])
                        for fmt in dict.fromkeys(_parse_fmts):
                            try:
                                parsed = dt.strptime(
                                    str(raw_date).split(' ')[0] if ' ' in str(raw_date) else str(raw_date), fmt)
                                date_str = parsed.strftime(_disp_fmt)
                                break
                            except ValueError:
                                continue
                    except Exception:
                        pass
                ttype = t.get('type', '')
                desc = t.get('description', 'Unknown')
                amount = t.get('amount', 0)
                try:
                    amount_str = f"{currency} {float(amount):,.2f}"
                except (ValueError, TypeError):
                    amount_str = str(amount)

                review_tree.insert("", "end", iid=str(tid), values=(tid, date_str, ttype, desc, amount_str))

            # Button frame
            btn_frame = ttk.Frame(dialog)
            btn_frame.pack(fill="x", padx=15, pady=(0, 12))

            def remove_selected():
                """Remove selected transactions from this category (reset to uncategorized)"""
                selected = review_tree.selection()
                if not selected:
                    return
                try:
                    removed_count = 0
                    for item_id in selected:
                        tid = int(item_id)
                        self.transaction_manager.update_transaction_category(tid, 1)
                        review_tree.delete(item_id)
                        removed_count += 1

                    # Update header count
                    remaining = len(review_tree.get_children())
                    new_text = f"{remaining} transaction(s) categorized as '{category_name}'" if category_name else f"{remaining} transaction(s) categorized"
                    self._review_header_var.set(new_text)

                    self.show_toast(
                        message=f"{removed_count} transaction(s) removed from '{category_name}'",
                        style="info"
                    )
                    self._safe_after(500, self.load_transactions)

                except Exception as e:
                    logger.error(f"Error removing transactions: {e}")

            remove_btn = ttk.Button(btn_frame, text="Remove Selected", command=remove_selected, bootstyle="danger-outline", width=16)
            remove_btn.pack(side="left")

            close_btn = ttk.Button(btn_frame, text="Close", command=_close_applied, width=10)
            close_btn.pack(side="right")

        except Exception as e:
            logger.exception("Error showing applied transactions")

    def _undo_category_application(self, group, source_transaction_id):
        """Undo category application to similar transactions"""
        try:
            from model.smart_categorization_manager import get_smart_categorization_manager

            manager = get_smart_categorization_manager(self.transaction_manager.db_path)

            # Reset to uncategorized (category_id = 1)
            undo_count = manager.apply_category_to_group(
                group.group_id,
                1,  # Unassigned category
                exclude_transaction_ids=[source_transaction_id]
            )

            if undo_count > 0:
                self.show_toast(
                    message=f"Undone: {undo_count} transaction(s) reset to uncategorized",
                    style="info",
                    duration=5000
                )

                # Refresh transaction list
                self._safe_after(500, self.load_transactions)

        except Exception as e:
            logger.error(f"Error undoing category application: {e}")

    def _update_type_efficiently(self, transaction_id, new_value, values):
        """Efficiently update type with robust error handling"""
        try:
            # Update in database
            self.transaction_manager.update_transaction_type(transaction_id, new_value)

            # Update tree item directly for immediate feedback
            updated_values = list(values)
            updated_values[2] = new_value
            self.tree.item(self.editing_item, values=updated_values)

            # Provide user feedback
            self.status_var.set(f"OK: Type updated to '{new_value}'")

        except Exception as e:
            logger.error(f"Error updating transaction type: {e}")
            raise ValueError(f"Failed to update type: {str(e)}")

    def _update_summary_if_needed(self):
        """Update summary only if necessary for performance"""
        try:
            # Only update summary if we're not in the middle of bulk operations
            if not hasattr(self, '_bulk_update_mode') or not self._bulk_update_mode:
                self.update_summary()
        except Exception as e:
            logger.warning(f"Warning: Error updating summary: {str(e)}")

    def create_rule_from_transaction(self):
        """Create a categorization rule from selected transaction"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a transaction to create a rule from")
            return

        # Get transaction data
        values = self.tree.item(selection[0], "values")
        if len(values) < 6:
            messagebox.showerror("Error", "Invalid transaction data")
            return

        transaction_id = values[self.COL['id']]
        transaction_type = values[2]  # Type column (key field for rules)
        category = values[self.COL['category']]
        description = values[self.COL['description']]

        # Use description/notes as the primary pattern for rules
        pattern = description

        # Check if we have a useful description for creating rules
        if not pattern or pattern.strip() == "":
            messagebox.showwarning(
                "Warning",
                "This transaction doesn't have a description for creating rules. Please edit the transaction to add a description first.")
            return

        # Create rule dialog
        self.show_create_rule_dialog(pattern, category, description)

    def show_create_rule_dialog(self, pattern, category, description):
        """Show dialog to create a new rule"""
        rule_dialog = tk.Toplevel(self)
        rule_dialog.title("Create Transaction Rule")
        rule_dialog.geometry("500x500")
        rule_dialog.transient(self)
        rule_dialog.grab_set()

        def _close_rule():
            self.focus_set()
            rule_dialog.destroy()

        rule_dialog.protocol("WM_DELETE_WINDOW", _close_rule)
        rule_dialog.bind("<Escape>", lambda e: _close_rule())

        main_frame = ttk.Frame(rule_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        ttk.Label(main_frame, text="Create Categorization Rule",
                  font=("TkDefaultFont", 14, "bold")).pack(pady=(0, 20))

        # Rule name
        ttk.Label(main_frame, text="Rule Name:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        name_var = tk.StringVar(value=f"Rule for {pattern}")
        name_entry = ttk.Entry(main_frame, textvariable=name_var, width=50)
        name_entry.pack(fill="x", pady=(5, 15))

        # Pattern
        ttk.Label(main_frame, text="Notes Pattern:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        pattern_var = tk.StringVar(value=pattern)
        pattern_entry = ttk.Entry(main_frame, textvariable=pattern_var, width=50)
        pattern_entry.pack(fill="x", pady=(5, 5))

        # Pattern help
        help_text = "Use * for wildcards. Example: 'Bank*' matches any notes starting with Bank"
        ttk.Label(main_frame, text=help_text, font=("TkDefaultFont", 8), foreground="gray").pack(anchor="w", pady=(0, 15))

        # Category
        ttk.Label(main_frame, text="Category:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        category_var = tk.StringVar(value=category)

        # Load categories
        try:
            if not hasattr(self, 'category_model'):
                self.category_model = Category(self.transaction_manager.db_path)  # fallback only

            categories = self.category_model.get_all_categories()
            category_names = [f"{cat['name']} ({cat['type']})" for cat in categories]
            category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        except Exception as e:
            logger.exception("Failed to load categories")

            messagebox.showerror("Error", "Could not load categories. Please try again.")
            rule_dialog.destroy()
            return

        category_combo = ttk.Combobox(main_frame, textvariable=category_var,
                                      values=category_names, state="readonly", width=47)
        category_combo.pack(fill="x", pady=(5, 15))

        # Set current category if it exists
        for cat_name in category_names:
            if category in cat_name:
                category_var.set(cat_name)
                break

        # Options
        options_frame = ttk.Frame(main_frame)
        options_frame.pack(fill="x", pady=(0, 20))

        case_sensitive_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="Case Sensitive",
                        variable=case_sensitive_var).pack(side="left")

        # Priority
        ttk.Label(options_frame, text="Priority:").pack(side="right", padx=(0, 5))
        priority_var = tk.IntVar(value=50)
        priority_spin = ttk.Spinbox(options_frame, from_=0, to=100, textvariable=priority_var, width=10)
        priority_spin.pack(side="right")

        # Match field -description only
        match_field_var = tk.StringVar(value="description")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        def save_rule():
            try:
                name = name_var.get().strip()
                pattern = pattern_var.get().strip()
                category_name = category_var.get()

                if not name or not pattern or not category_name:
                    messagebox.showerror("Error", "Please fill in all fields")
                    return

                category_id = category_map.get(category_name)
                if not category_id:
                    messagebox.showerror("Error", "Invalid category selected")
                    return

                # Create rule
                from model.rules_engine import RulesEngine
                rules_engine = RulesEngine(self.transaction_manager.db_path)

                rule_id = rules_engine.add_rule(
                    name=name,
                    pattern=pattern,
                    category_id=category_id,
                    is_case_sensitive=case_sensitive_var.get(),
                    priority=priority_var.get(),
                    match_field=match_field_var.get()
                )

                if rule_id:
                    messagebox.showinfo("Success", f"Rule '{name}' created successfully!")
                    self.focus_set()
                    rule_dialog.destroy()

                    # Ask if user wants to apply the rule now
                    if messagebox.askyesno(
                            "Apply Rule", "Would you like to apply this rule to existing transactions now?"):
                        self.apply_single_rule(rule_id, rules_engine)
                else:
                    messagebox.showerror("Error", "Failed to create rule")

            except Exception as e:
                logger.exception("Failed to create rule")

                messagebox.showerror("Error", "Could not create rule. Please try again.")

        ttk.Button(button_frame, text="Save Rule", command=save_rule,
                   bootstyle=SUCCESS).pack(side="right", padx=(10, 0))
        ttk.Button(button_frame, text="Cancel", command=_close_rule,
                   bootstyle=SECONDARY).pack(side="right")

        name_entry.focus_set()

    def apply_single_rule(self, rule_id, rules_engine):
        """Apply a single rule to existing transactions"""
        try:
            # Get the rule
            rules = rules_engine.get_all_rules()
            rule = next((r for r in rules if r['id'] == rule_id), None)

            if not rule:
                return

            # Get all transactions with references
            transactions = self.transaction_manager.get_transactions()

            updated_count = 0
            for transaction in transactions:
                description = transaction.get('description', '')

                # Test if this rule matches description
                is_match = rules_engine.test_rule(
                    pattern=rule['pattern'],
                    description=description,
                    is_regex=rule['is_regex'],
                    is_case_sensitive=rule['is_case_sensitive']
                )

                if is_match:
                    self.transaction_manager.update_transaction_category(
                        transaction['id'], rule['category_id'])
                    updated_count += 1

            if updated_count > 0:
                messagebox.showinfo("Success", f"Applied rule to {updated_count} transactions")
                self.load_transactions()  # Refresh display
            else:
                messagebox.showinfo("Info", "No transactions matched this rule")

        except Exception as e:
            logger.exception("Failed to apply rule")

            messagebox.showerror("Error", "Could not apply rule. Please try again.")

    def apply_all_rules(self):
        """Apply all rules to uncategorized transactions"""
        try:
            from model.rules_engine import RulesEngine
            rules_engine = RulesEngine(self.transaction_manager.db_path)
            stats = rules_engine.apply_all_rules()

            updated = stats.get("updated", 0)
            skipped = stats.get("skipped", 0)

            if updated > 0:
                messagebox.showinfo("Apply All Rules",
                                    f"Categorized {updated} transactions.\n{skipped} transactions had no matching rule.")
                self.load_transactions()
                self.update_summary()
            else:
                messagebox.showinfo("Apply All Rules",
                                    f"No transactions matched any rule. ({skipped} uncategorized transactions checked)")

        except Exception as e:
            logger.exception("Failed to apply rules")

            messagebox.showerror("Error", "Could not apply rule. Please try again.")

    def open_rules_management(self):
        """Open the rules management interface"""
        try:
            from view.transaction_rules_frame import TransactionRulesFrame

            # Get the main application container
            main_app = self.parent

            # Create rules management frame
            rules_mgmt_key = f"rules_management_{self.company_name}"

            if rules_mgmt_key in main_app.screens:
                # Remove existing rules management frame
                main_app.remove_screen(rules_mgmt_key)

            # Create new rules management frame
            rules_mgmt_frame = TransactionRulesFrame(
                main_app,
                self.transaction_manager.db_path,
                getattr(self, 'user_role', 'admin'),
                lambda: self.return_to_company()
            )

            # Add to main app screens
            main_app.add_screen(rules_mgmt_key, rules_mgmt_frame)
            main_app.show_screen(rules_mgmt_key)

        except ImportError as e:
            logger.exception("Rules management feature not available")

            messagebox.showerror("Error", "Rules management feature is not available.")
        except Exception as e:
            logger.exception("Failed to open rules management")

            messagebox.showerror("Error", "Could not open rules management. Please try again.")

    def return_to_company(self):
        """Return to company view from rules management"""
        main_app = self.parent
        company_key = f"company_{self.company_name}"
        if company_key in main_app.screens:
            main_app.show_screen(company_key)

    def edit_transaction(self):
        """Show dialog to edit the selected transaction"""
        if not self._check_write_permission("transactions:update", "edit"):
            return
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to edit")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        values = self.tree.item(selected[0], "values")
        if not values:
            return
        transaction_id = values[self.COL['id']]

        # Get transaction details via direct DB lookup
        try:
            transaction = self.transaction_manager.get_transaction(int(transaction_id))
            if not transaction:
                messagebox.showerror("Error", f"Transaction with ID {transaction_id} not found")
                return
        except Exception as e:
            self._show_error("Error", "Failed to load transaction details.", e)
            return

        try:
            from view.improved_transaction_dialog import ImprovedTransactionDialog

            dialog = ImprovedTransactionDialog(
                parent=self,
                transaction_manager=self.transaction_manager,
                mode="edit",
                transaction_data=transaction
            )

            result = dialog.show()

            if result and result['action'] == 'updated':
                # Refresh the transaction list
                self.load_transactions()
                self.update_summary()

                # Show success message
                updated_id = result['transaction_id']
                data = result['data']
                self.status_var.set(f"Updated transaction {updated_id} ({data['type']})")

        except ImportError:
            # Fallback to original dialog if import fails
            self._edit_transaction_fallback(transaction)
        except Exception as e:
            logger.exception("Failed to open edit transaction dialog")

            messagebox.showerror("Error", "Could not open the edit transaction dialog. Please try again.")

    def _edit_transaction_fallback(self, transaction):
        """Fallback edit transaction dialog (original implementation)"""
        # Extract transaction ID for updates
        transaction_id = transaction.get('id')

        # Create a new toplevel window
        edit_window = tk.Toplevel(self)
        edit_window.title("Edit Transaction")
        edit_window.geometry("500x450")
        edit_window.transient(self)
        edit_window.grab_set()

        def _close_edit():
            self.focus_set()
            edit_window.destroy()

        edit_window.protocol("WM_DELETE_WINDOW", _close_edit)
        edit_window.bind("<Escape>", lambda e: _close_edit())

        # Create a frame with padding
        frame = ttk.Frame(edit_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Transaction type selection
        ttk.Label(
            frame,
            text="Transaction Type:",
            font=(
                "TkDefaultFont",
                11)).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(
                0,
                10))

        type_var = tk.StringVar(value=transaction.get('type', 'expense'))
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=0, column=1, sticky="w", pady=(0, 10))

        ttk.Radiobutton(type_frame, text="Expense", variable=type_var, value="expense").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(type_frame, text="Income", variable=type_var, value="income").pack(side="left")

        # Date field with date picker
        ttk.Label(frame, text="Date:", font=("TkDefaultFont", 11)).grid(row=1, column=0, sticky="w", pady=(0, 10))

        # Parse the date
        try:
            transaction_date = datetime.datetime.strptime(transaction.get('date', ''), "%Y-%m-%d").date()
        except ValueError:
            transaction_date = datetime.date.today()

        date_picker = DatePicker(frame, initial_date=transaction_date)
        date_picker.grid(row=1, column=1, sticky="ew", pady=(0, 10))

        # Description field
        ttk.Label(frame, text="Description:", font=("TkDefaultFont", 11)).grid(row=2, column=0, sticky="w", pady=(0, 10))
        desc_var = tk.StringVar(value=transaction.get('description', ''))
        desc_entry = ttk.Entry(frame, textvariable=desc_var)
        desc_entry.grid(row=2, column=1, sticky="ew", pady=(0, 10))

        # Amount field
        currency_sym = getattr(self, 'currency_symbol', '$')
        ttk.Label(frame, text=f"Amount ({currency_sym}):", font=("TkDefaultFont", 11)).grid(row=3, column=0, sticky="w", pady=(0, 10))
        amount_var = tk.DoubleVar(value=transaction.get('amount', 0.0))
        amount_entry = ttk.Entry(frame, textvariable=amount_var)
        amount_entry.grid(row=3, column=1, sticky="ew", pady=(0, 10))

        # Category dropdown
        ttk.Label(frame, text="Category:", font=("TkDefaultFont", 11)).grid(row=4, column=0, sticky="w", pady=(0, 10))

        # Get categories from database
        categories = self.category_model.get_all_categories()

        # Create a dictionary to map category names to IDs
        self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        category_names = list(self.category_map.keys())

        # Find the current category in the map
        current_category = None
        for name, cat_id in self.category_map.items():
            if cat_id == transaction.get('category_id'):
                current_category = name
                break

        category_var = tk.StringVar(
            value=current_category if current_category else (
                category_names[0] if category_names else ""))
        category_dropdown = ttk.Combobox(frame, textvariable=category_var, values=category_names, state="readonly")
        category_dropdown.grid(row=4, column=1, sticky="ew", pady=(0, 10))

        # Account dropdown
        ttk.Label(frame, text="Account:", font=("TkDefaultFont", 11)).grid(row=5, column=0, sticky="w", pady=(0, 10))

        # Get accounts from database
        accounts = self.account_model.get_all_accounts()

        # Create a dictionary to map account names to IDs
        self.account_map = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
        account_names = list(self.account_map.keys())

        # Find the current account in the map
        current_account = None
        for name, acc_id in self.account_map.items():
            if acc_id == transaction.get('account_id'):
                current_account = name
                break

        account_var = tk.StringVar(
            value=current_account if current_account else (
                account_names[0] if account_names else ""))
        account_dropdown = ttk.Combobox(frame, textvariable=account_var, values=account_names, state="readonly")
        account_dropdown.grid(row=5, column=1, sticky="ew", pady=(0, 10))

        # Notes field
        ttk.Label(frame, text="Notes:", font=("TkDefaultFont", 11)).grid(row=6, column=0, sticky="nw", pady=(0, 10))
        notes_var = tk.StringVar(value=transaction.get('notes', ''))
        notes_entry = ttk.Entry(frame, textvariable=notes_var)
        notes_entry.grid(row=6, column=1, sticky="ew", pady=(0, 10))

        # Error message label
        error_var = tk.StringVar()
        error_label = ttk.Label(frame, textvariable=error_var, foreground="red")
        error_label.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=8, column=0, columnspan=2, pady=(10, 0))

        def save_transaction():
            # Clear previous error
            error_var.set("")

            # Validate inputs
            try:
                # Get values
                transaction_type = type_var.get()
                date = date_picker.get_date().strftime("%Y-%m-%d")
                description = desc_var.get().strip()
                amount = amount_var.get()
                category_id = self.category_map.get(category_var.get())
                account_id = self.account_map.get(account_var.get())

                # Validate required fields
                if not description:
                    error_var.set("Description is required")
                    desc_entry.focus_set()
                    return

                if amount <= 0:
                    error_var.set("Amount must be greater than zero")
                    amount_entry.focus_set()
                    return

                if not category_id:
                    error_var.set("Category is required")
                    category_dropdown.focus_set()
                    return

                if not account_id:
                    error_var.set("Account is required")
                    account_dropdown.focus_set()
                    return

                # Update transaction
                self.transaction_manager.edit_transaction_fields(
                    transaction_id=transaction_id,
                    date=date,
                    amount=amount,
                    account_id=account_id,
                    description=description,
                    category_id=category_id,
                    type_name=transaction_type
                )

                # Close window and refresh
                self.focus_set()
                edit_window.destroy()
                self.load_transactions()
                self.update_summary()

                self.status_var.set(f"Updated transaction {transaction_id}")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save", command=save_transaction, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel", command=_close_edit, bootstyle=DANGER)
        cancel_button.pack(side="left")

        # Configure grid column weights
        frame.columnconfigure(1, weight=1)

        # Set focus to description field
        desc_entry.focus_set()

    def delete_transaction(self):
        """Delete the selected transaction"""
        if not self._check_write_permission("transactions:delete", "delete"):
            return
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to delete")
            return

        # Get transaction ID and description (ID now in column 0, description in column 4)
        values = self.tree.item(selected[0], "values")
        if not values:
            return
        transaction_id = values[self.COL['id']]
        description = self.tree.item(selected[0], "values")[4]

        # Confirm deletion
        if not messagebox.askyesno(
                "Confirm", f"Are you sure you want to delete the transaction '{description}'?\n\nThis action cannot be undone."):
            return

        try:
            # Delete transaction
            self.transaction_manager.delete_transaction(transaction_id)

            # Refresh transaction list
            self.load_transactions()
            self.update_summary()

            # Show success message
            self.status_var.set(f"Deleted transaction {transaction_id}")

        except Exception as e:
            self._show_error("Error", "Failed to delete transaction. Please try again.", e)

    def handle_ctrl_a(self):
        """Handle Ctrl+A - select all transactions if tree has focus, otherwise add transaction"""
        # Check if the tree widget has focus
        if self.focus_get() == self.tree:
            self.select_all_transactions()
        else:
            self.add_transaction()

    def select_all_transactions(self):
        """Select all transactions in the table using native treeview selection"""
        try:
            # Get all items in the tree
            all_items = self.tree.get_children()

            if not all_items:
                self.status_var.set("No transactions to select")
                return

            # Use native treeview selection
            self.tree.selection_set(all_items)

            selected_count = len(all_items)
            self.status_var.set(f"Selected all {selected_count} transactions")

        except Exception as e:
            logger.exception("Failed to select all transactions")

            messagebox.showerror("Error", "Could not select all transactions. Please try again.")

    def delete_selected_transactions(self):
        """Delete all transactions that are marked as selected (checked)"""
        if not self._check_write_permission("transactions:delete", "delete"):
            return
        try:
            # Get all selected transactions from treeview
            selected_transactions = []
            selected_items = self.tree.selection()

            for item in selected_items:
                values = self.tree.item(item, "values")
                if len(values) > 4:
                    transaction_id = values[self.COL['id']]
                    description = values[self.COL['description']]
                    selected_transactions.append((transaction_id, description))

            if not selected_transactions:
                messagebox.showinfo("Information", "No transactions are selected for deletion")
                return

            # Confirm bulk deletion
            count = len(selected_transactions)
            if count == 1:
                transaction_id, description = selected_transactions[0]
                message = f"Are you sure you want to delete the transaction '{description}'?"
            else:
                message = f"Are you sure you want to delete {count} selected transactions?"

            message += "\n\nThis action cannot be undone."

            if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Bulk Deletion", message):
                return

            # Delete transactions
            deleted_count = 0
            failed_count = 0

            for transaction_id, description in selected_transactions:
                try:
                    self.transaction_manager.delete_transaction(transaction_id)
                    deleted_count += 1
                except Exception as e:
                    logger.error(f"Failed to delete transaction {transaction_id}: {e}")
                    failed_count += 1

            # Refresh transaction list
            self.load_transactions()
            self.update_summary()

            # === PHASE 4: Enhanced toast notification for deletion ===
            if failed_count == 0:
                self.status_var.set(f"Successfully deleted {deleted_count} transactions")
                self.show_toast(
                    message=f"Successfully deleted {deleted_count} transaction{'s' if deleted_count != 1 else ''}",
                    style="success",
                    duration=4000
                )
            else:
                self.status_var.set(f"Deleted {deleted_count} transactions, {failed_count} failed")
                self.show_toast(
                    message=f"Warning: Deleted {deleted_count} transaction{'s' if deleted_count != 1 else ''}, {failed_count} failed",
                    style="warning",
                    duration=5000,
                    add_to_panel=True
                )
                if failed_count > 0:
                    messagebox.showwarning("Partial Success",
                                           f"Deleted {deleted_count} transactions successfully.\n"
                                           f"{failed_count} transactions could not be deleted.")

        except Exception as e:
            # === PHASE 4: Error toast for deletion failure ===
            self.show_toast(
                message=f"Error: Failed to delete transactions: {str(e)[:80]}",
                style="danger",
                duration=5000,
                add_to_panel=True
            )
            logger.exception("Failed to delete selected transactions")

            messagebox.showerror("Error", "Could not delete selected transactions. Please try again.")

    def share_data(self):
        """Open the Share Frame for company data sharing"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create share frame
            from view.share_frame import ShareFrame
            share_key = f"share_{self.company_name}"

            if share_key in main_app.screens:
                # Remove existing share frame
                main_app.remove_screen(share_key)

            # Create new share frame
            share_frame = ShareFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company
            )
            main_app.add_screen(share_key, share_frame)

            # Show share frame
            main_app.show_screen(share_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The share functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open share scree")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")

    def export_company(self):
        """Export complete company data for collaboration"""
        try:
            from tkinter import filedialog
            from utils.company_export_import import CompanyExportImport
            # Ask user where to save the export file
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{self.company_name}_{timestamp}.cbx"  # Cashbook Export

            export_path = filedialog.asksaveasfilename(
                title="Export Company Data",
                defaultextension=".cbx",
                filetypes=[
                    ("Cashbook Export Files", "*.cbx"),
                    ("ZIP Files", "*.zip"),
                    ("All Files", "*.*")
                ],
                initialfile=default_filename
            )

            if not export_path:
                return  # User cancelled

            progress = ProcessingDialog(self, "Exporting Company Data", "Exporting company data...")

            # Perform export. Closing progress must happen even if
            # export_company() raises, or the modal dialog is left stuck
            # open (auto-closing only after its 120s timeout) and blocks
            # the error message from ever being seen.
            try:
                exporter = CompanyExportImport(self.transaction_manager.db_path)
                result = exporter.export_company(export_path)
            finally:
                progress.close()

            if result['success']:
                messagebox.showinfo(
                    "Export Successful",
                    f"Company data exported successfully!\n\n"
                    f"File: {export_path}\n"
                    f"Records exported: {result['metadata']['total_records']}\n"
                    f"Tables exported: {result['metadata']['total_tables']}\n\n"
                    f"You can now share this file with other users for collaboration."
                )
            else:
                messagebox.showerror(
                    "Export Failed",
                    f"Failed to export company data:\n{result['message']}"
                )

        except ImportError:
            messagebox.showerror(
                "Error",
                "The export functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            self._show_error("Export Error", "An error occurred during export. Please try again.", e)

    def cut_transaction(self):
        """Cut the selected transaction to clipboard"""
        # Get selected items
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Information", "Please select a transaction to cut")
            return

        # Store in clipboard
        self.clipboard_transaction = self.get_transaction_data(selected[0])
        self.clipboard_action = "cut"

        # Mark for deletion
        self.tree.item(selected[0], tags=("cut",))
        self.tree.tag_configure("cut", background="#ffcccc")

        self.status_var.set("Transaction cut to clipboard. Use Paste to complete the operation.")

    def copy_transaction(self):
        """Copy the selected transaction to clipboard"""
        # Get selected items
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Information", "Please select a transaction to copy")
            return

        # Store in clipboard
        self.clipboard_transaction = self.get_transaction_data(selected[0])
        self.clipboard_action = "copy"

        self.status_var.set("Transaction copied to clipboard")

    def paste_transaction(self):
        """Paste the transaction from clipboard"""
        if not self._check_write_permission("transactions:create", "add"):
            return
        if not hasattr(self, 'clipboard_transaction') or not self.clipboard_transaction:
            messagebox.showinfo("Information", "No transaction in clipboard")
            return

        if self.clipboard_action == "cut":
            # Delete the original transaction if it was cut
            for item in self.tree.get_children():
                if self.tree.item(item, "tags") and "cut" in self.tree.item(item, "tags"):
                    transaction_id = self.tree.item(item, "values")[0]  # FIXED: ID is in the first column (index 0)
                    self.transaction_manager.delete_transaction(transaction_id)

        # Create a new transaction with the clipboard data
        self.add_transaction_from_data(self.clipboard_transaction)

        # Refresh the view
        self.load_transactions()
        self.update_summary()

        self.status_var.set("Transaction pasted successfully")

    def get_transaction_data(self, item_id):
        """Get transaction data from the treeview item"""
        values = self.tree.item(item_id, "values")
        transaction_id = values[self.COL['id']]

        # Get full transaction data from the database
        return self.transaction_manager.get_transaction(transaction_id)

    def add_transaction_from_data(self, transaction_data):
        """Add a new transaction based on the provided data"""
        # Create a copy of the transaction
        self.transaction_manager.add_transaction(
            date=transaction_data['date'],
            amount=transaction_data['amount'],
            account_id=transaction_data['account_id'],
            description=transaction_data['description'],
            category_id=transaction_data['category_id'],
            type_name=transaction_data['type'],
            reconciled=transaction_data['reconciled']
        )

    def insert_line(self):
        """Insert a new transaction line"""
        # This is essentially the same as add_transaction
        self.add_transaction()

    def undo_line(self):
        """Undo the last transaction change"""
        messagebox.showinfo("Information", "Undo functionality not implemented yet")
        # In a real implementation, this would restore the transaction to its previous state

    def spell_check(self):
        """Run spell check on transaction descriptions"""
        messagebox.showinfo("Information", "Spell check functionality not implemented yet")
        # In a real implementation, this would check spelling in the description field

    def sort_transactions(self):
        """Sort transactions alphabetically by description (A-Z), bound to
        the "Sort A - Z" context menu command.

        Previously just reloaded the default date sort and claimed
        "sorted by date" - a no-op relative to the normal view that did
        not match what the menu label promised.
        """
        # Force ascending regardless of any prior column-header sort
        # state: bypass sort_column()'s same-column toggle by clearing
        # sort_column_name first, so this menu item always sorts A-Z, not
        # whatever direction the description column last happened to be in.
        self.sort_column_name = None
        self.sort_column("description")

    def find_transaction(self):
        """Find a transaction by search criteria"""
        # This is essentially using the existing search functionality
        search_text = self.search_var.get()
        if not search_text:
            # Show a dialog to enter search text
            search_text = simpledialog.askstring("Find Transaction", "Enter search text:")
            if search_text:
                self.search_var.set(search_text)
                self.filter_transactions()

    def merge_transactions(self):
        """Merge selected transactions"""
        # Get selected items from treeview
        selected = self.tree.selection()

        if len(selected) < 2:
            messagebox.showinfo("Information", "Please select at least two transactions to merge")
            return

        # In a real implementation, this would merge the selected transactions
        messagebox.showinfo("Information", "Merge functionality not implemented yet")

    def handle_double_click(self, event):
        """Handle double-click on a transaction row"""
        # Get the item and column that was clicked
        item = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)

        if not item:
            return

        # If clicked on the category column, start inline editing
        if column == "#4":  # Category column (now column 4 after removing checkbox)
            self.start_inline_edit(event)
        else:
            # Otherwise, open the full transaction editor
            self.edit_transaction()

    def mark_as_reconciled(self):
        """Mark the selected transaction as reconciled"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to mark as reconciled")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        values = self.tree.item(selected[0], "values")
        if not values:
            return
        transaction_id = values[self.COL['id']]

        try:
            # Mark as reconciled
            self.transaction_manager.mark_as_reconciled(transaction_id, 1)

            # Refresh transaction list
            self.load_transactions()

            # Show success message
            self.status_var.set(f"Marked transaction {transaction_id} as reconciled")

        except Exception as e:
            logger.exception("Failed to mark transaction as reconciled")

            messagebox.showerror("Error", "Could not mark transaction as reconciled. Please try again.")

    def mark_as_unreconciled(self):
        """Mark the selected transaction as unreconciled"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to mark as unreconciled")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        values = self.tree.item(selected[0], "values")
        if not values:
            return
        transaction_id = values[self.COL['id']]

        try:
            # Mark as unreconciled
            self.transaction_manager.mark_as_reconciled(transaction_id, 0)

            # Refresh transaction list
            self.load_transactions()

            # Show success message
            self.status_var.set(f"Marked transaction {transaction_id} as unreconciled")

        except Exception as e:
            logger.exception("Failed to mark transaction as unreconciled")

            messagebox.showerror("Error", "Could not mark transaction as unreconciled. Please try again.")

    def manage_accounts(self):
        """Open the account management screen"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create account management frame
            from view.account_management_frame import AccountManagementFrame
            account_key = f"account_management_{self.company_name}"

            if account_key in main_app.screens:
                # Remove existing account management frame
                main_app.remove_screen(account_key)

            # Create new account management frame
            account_frame = AccountManagementFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company
            )
            main_app.add_screen(account_key, account_frame)

            # Show account management frame
            main_app.show_screen(account_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The account management functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open account management scree")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")

    def refresh_account_switcher(self):
        """Refresh the account switcher dropdown with current accounts"""
        try:
            accounts = self.account_model.get_all_accounts()

            # Update account mapping
            self.quick_account_map = {"All Accounts": None}
            for account in accounts:
                self.quick_account_map[account["name"]] = account["id"]

            # Update dropdown values
            account_names = list(self.quick_account_map.keys())
            self.quick_account_combo['values'] = account_names

            # Keep current selection if it still exists, otherwise reset to "All Accounts"
            current_selection = self.quick_account_var.get()
            if current_selection not in account_names:
                self.quick_account_var.set("All Accounts")
        except Exception as e:
            logger.error(f"Error refreshing account switcher: {e}")

    def return_to_company(self):
        """Return to company view, preserving current filter/sort state"""
        # Get the main application container
        main_app = self.parent

        # Refresh account switcher in case accounts were added/deleted
        self.refresh_account_switcher()

        # Invalidate cache so fresh data is fetched, but preserve filter vars
        self._filter_cache_key = None
        self._filter_cache_data = None
        self.clear_category_cache()

        # Re-apply current filters (preserves search/filter state across view switches)
        self.filter_transactions()
        self.update_summary()

        # Show company frame
        company_key = f"company_{self.company_name}"
        main_app.show_screen(company_key)

    def manage_categories(self):
        """Open the category management screen"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create category management frame
            from view.category_management_frame import CategoryManagementFrame
            category_key = f"category_management_{self.company_name}"

            if category_key in main_app.screens:
                # Remove existing category management frame
                main_app.remove_screen(category_key)

            # Create new category management frame
            category_frame = CategoryManagementFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company
            )
            main_app.add_screen(category_key, category_frame)

            # Show category management frame
            main_app.show_screen(category_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The category management functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open category management scree")

            messagebox.showerror("Error", "Could not open category management. Please try again.")

    def open_account_dashboard(self):
        """Open the account dashboard"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create account dashboard frame
            from view.account_dashboard_frame import AccountDashboardFrame
            dashboard_key = f"account_dashboard_{self.company_name}"

            if dashboard_key in main_app.screens:
                # Remove existing dashboard frame
                main_app.remove_screen(dashboard_key)

            # Create new dashboard frame
            dashboard_frame = AccountDashboardFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company,
                self.filter_by_account
            )
            main_app.add_screen(dashboard_key, dashboard_frame)

            # Show dashboard frame
            main_app.show_screen(dashboard_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The account dashboard functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open account dashboard")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")

    def open_journal_entry(self):
        """Open the journal entry screen"""
        if not self._check_write_permission("journal:read", "view journal"):
            return
        try:
            # Get the main application container
            main_app = self.parent

            # Create journal entry frame
            from view.journal_entry_frame import JournalEntryFrame
            journal_key = f"journal_entry_{self.company_name}"

            if journal_key in main_app.screens:
                # Remove existing journal frame
                main_app.remove_screen(journal_key)

            # Create new journal frame
            journal_frame = JournalEntryFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company
            )
            main_app.add_screen(journal_key, journal_frame)

            # Show journal frame
            main_app.show_screen(journal_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The journal entry functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open journal entry scree")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")

    def filter_by_account(self, _, account_name):
        """Filter transactions by account and return to company view"""
        # Return to company view
        self.return_to_company()

        # Set account filter
        self.account_filter_var.set(account_name)

        # Apply filter
        self.filter_transactions()

    def reset_filters(self):
        """Reset all filters"""
        self.search_var.set("")
        self.from_date_var.set("")
        self.to_date_var.set("")
        self.account_filter_var.set("All Accounts")
        self.category_filter_var.set("All Categories")
        self.type_filter_var.set("All Types")
        self.status_filter_var.set("All")
        self.load_transactions()

    def quick_search(self, period):
        """Quick search for transactions in a specific period"""
        today = datetime.datetime.now()
        date_fmt = SettingsManager().get_date_format() or "%d/%m/%Y"

        if period == "today":
            # Set date range to today
            date_str = today.strftime(date_fmt)
            self.from_date_var.set(date_str)
            self.to_date_var.set(date_str)

        elif period == "week":
            # Set date range to this week (Monday to Sunday)
            start_of_week = today - datetime.timedelta(days=today.weekday())
            end_of_week = start_of_week + datetime.timedelta(days=6)
            self.from_date_var.set(start_of_week.strftime(date_fmt))
            self.to_date_var.set(end_of_week.strftime(date_fmt))

        elif period == "month":
            # Set date range to this month
            start_of_month = today.replace(day=1)
            # Get last day of month
            if today.month == 12:
                end_of_month = today.replace(day=31)
            else:
                end_of_month = today.replace(month=today.month + 1, day=1) - datetime.timedelta(days=1)
            self.from_date_var.set(start_of_month.strftime(date_fmt))
            self.to_date_var.set(end_of_month.strftime(date_fmt))

        # Apply the filter
        self.filter_transactions()

    def open_reconciliation(self):
        """Open the bank reconciliation screen"""
        if not self._check_write_permission("reconciliation:read", "view reconciliation"):
            return
        # Get the main application container
        main_app = self.parent

        # Create bank reconciliation frame
        from view.bank_reconciliation_frame import BankReconciliationFrame
        reconciliation_key = f"reconciliation_{self.company_name}"

        if reconciliation_key in main_app.screens:
            # Remove existing reconciliation frame
            main_app.remove_screen(reconciliation_key)

        # Create new bank reconciliation frame
        reconciliation_frame = BankReconciliationFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(reconciliation_key, reconciliation_frame)

        # Show reconciliation frame
        main_app.show_screen(reconciliation_key)

    def open_split_management(self):
        """Open the simplified split transaction management screen"""
        # Get the main application container
        main_app = self.parent

        # Create simplified split transaction management frame
        from view.simple_split_management_frame import SimpleSplitManagementFrame
        split_mgmt_key = f"split_management_{self.company_name}"

        if split_mgmt_key in main_app.screens:
            # Remove existing split management frame
            main_app.remove_screen(split_mgmt_key)

        # Create new simplified split management frame
        split_mgmt_frame = SimpleSplitManagementFrame(
            main_app,
            self.transaction_manager.db_path,
            user_role=getattr(self, 'user_role', 'admin'),
            close_callback=lambda: self.return_to_company()
        )
        main_app.add_screen(split_mgmt_key, split_mgmt_frame)

        # Show split management frame
        main_app.show_screen(split_mgmt_key)

    def return_to_company(self):
        """Return to the company view from other screens, preserving filter state"""
        main_app = self.parent
        company_key = f"company_{self.company_name}"
        main_app.show_screen(company_key)
        # Refresh transaction table so split changes (create/edit/delete) are visible
        # Invalidate cache but preserve filter vars for state persistence
        try:
            self._filter_cache_key = None
            self._filter_cache_data = None
            self.clear_category_cache()
            self.filter_transactions()
            self.update_summary()
        except Exception as e:
            logger.error(f"Error refreshing after return: {e}")

    def refresh_transactions_after_import(self):
        """Refresh transactions view after import completion - Enhanced"""
        try:
            logger.info("Refreshing transactions after import...")

            # Reset quick account switcher to "All Accounts"
            if hasattr(self, 'quick_account_var'):
                self.quick_account_var.set("All Accounts")

            # Clear any existing data first
            for item in self.tree.get_children():
                self.tree.delete(item)

            # Force reload transactions from database
            self.load_transactions()

            # Update summary information
            self.update_summary()

            # Reconfigure tree styling to ensure proper display
            self.configure_tree_styling()

            # Reconfigure column widths to ensure proper display
            self.reconfigure_tree_columns()

            # Force tree refresh and reconfigure
            self.tree.update_idletasks()
            self.update_idletasks()

            # Update status to indicate refresh
            self.status_var.set("Transactions refreshed after import")

            logger.info("Transactions refresh completed")

        except Exception as e:
            logger.exception("Error refreshing transactions after import")
            self.status_var.set("Error refreshing transactions")

    def reconfigure_tree_columns(self):
        """Reconfigure tree columns to ensure proper display after import"""
        try:
            # Reconfigure column widths and alignment (removed selected column)
            self.tree.column("id", width=80, anchor="center", stretch=False, minwidth=70)
            self.tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
            self.tree.column("type", width=150, anchor="center", stretch=False, minwidth=120)
            self.tree.column("category", width=180, anchor="w", stretch=True, minwidth=150)
            self.tree.column("description", width=300, anchor="w", stretch=True, minwidth=200)
            self.tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
            self.tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
            self.tree.column("balance", width=140, anchor="e", stretch=False, minwidth=120)

            # Ensure headings are properly configured (removed selected column)
            self.tree.heading("id", text="ID", anchor="center")
            self.tree.heading("date", text="Date", anchor="center", command=lambda: self.sort_column("date"))
            self.tree.heading("type", text="Type", anchor="center")
            self.tree.heading("category", text="Category", anchor="w", command=lambda: self.sort_column("category"))
            self.tree.heading("description", text="Notes", anchor="w",
                              command=lambda: self.sort_column("description"))
            self.tree.heading("income", text="Income", anchor="e", command=lambda: self.sort_column("income"))
            self.tree.heading("expense", text="Expense", anchor="e", command=lambda: self.sort_column("expense"))
            self.tree.heading("balance", text="Balance", anchor="e", command=lambda: self.sort_column("balance"))

        except Exception as e:
            logger.error(f"Error reconfiguring tree columns: {e}")

    def open_import(self):
        """Open the import screen"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create import frame
            from view.import_frame import ImportFrame
            import_key = f"import_{self.company_name}"

            if import_key in main_app.screens:
                # Remove existing import frame
                main_app.remove_screen(import_key)

            # Create new import frame with refresh callback
            import_frame = ImportFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company,
                self.refresh_transactions_after_import  # Add refresh callback
            )
            main_app.add_screen(import_key, import_frame)

            # Show import frame
            main_app.show_screen(import_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The import functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open import scree")

            messagebox.showerror("Error", "Could not import data. Please check the file and try again.")

    def open_charts(self):
        """Open the charts screen"""
        # Get the main application container
        main_app = self.parent

        # Create charts frame
        from view.charts_frame import ChartsFrame
        charts_key = f"charts_{self.company_name}"

        if charts_key in main_app.screens:
            # Remove existing charts frame
            main_app.remove_screen(charts_key)

        # Create new charts frame
        charts_frame = ChartsFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(charts_key, charts_frame)

        # Show charts frame
        main_app.show_screen(charts_key)

    def open_bills_dashboard(self):
        """Open the bills dashboard screen"""
        # Get the main application container
        main_app = self.parent

        # Create bills dashboard frame
        from view.bills_dashboard_frame import BillsDashboardFrame
        bills_key = f"bills_dashboard_{self.company_name}"

        if bills_key in main_app.screens:
            # Remove existing bills dashboard frame
            main_app.remove_screen(bills_key)

        # Create new bills dashboard frame
        bills_frame = BillsDashboardFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(bills_key, bills_frame)

        # Show bills dashboard frame
        main_app.show_screen(bills_key)

    def open_invoice_dashboard(self):
        """Open the invoice dashboard screen"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create invoice dashboard frame
            from view.invoice_dashboard_frame import InvoiceDashboardFrame
            invoices_key = f"invoice_dashboard_{self.company_name}"

            if invoices_key in main_app.screens:
                # Remove existing invoice dashboard frame
                main_app.remove_screen(invoices_key)

            # Create new invoice dashboard frame
            invoices_frame = InvoiceDashboardFrame(
                main_app,
                self.company_name,
                self.transaction_manager.db_path,
                self.return_to_company
            )
            main_app.add_screen(invoices_key, invoices_frame)

            # Show invoice dashboard frame
            main_app.show_screen(invoices_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The invoice dashboard functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open invoice dashboard")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")

    def open_reminder_settings(self):
        """Open the reminder settings screen"""
        # Get the main application container
        main_app = self.parent

        # Create reminder settings frame
        from view.reminder_settings_frame import ReminderSettingsFrame
        reminder_key = f"reminder_settings_{self.company_name}"

        if reminder_key in main_app.screens:
            # Remove existing reminder settings frame
            main_app.remove_screen(reminder_key)

        # Create new reminder settings frame
        reminder_frame = ReminderSettingsFrame(
            main_app,
            self.company_name,
            self.transaction_manager.db_path,
            self.return_to_company
        )
        main_app.add_screen(reminder_key, reminder_frame)

        # Show reminder settings frame
        main_app.show_screen(reminder_key)

    def open_reports(self):
        """Open the reports screen"""
        try:
            # Get the main application container
            main_app = self.parent

            # Try to use the app controller if available
            if hasattr(main_app, 'app_controller'):
                app_controller = main_app.app_controller
                app_controller.show_reports(self.company_name)
            else:
                # Direct implementation if app_controller is not available
                from view.reports_main_frame import ReportsMainFrame
                reports_key = f"reports_{self.company_name}"

                if reports_key in main_app.screens:
                    # Remove existing reports frame
                    main_app.remove_screen(reports_key)

                # Create new reports frame
                reports_frame = ReportsMainFrame(
                    main_app,
                    self.transaction_manager.db_path,
                    return_callback=self.return_to_company
                )
                main_app.add_screen(reports_key, reports_frame)

                # Show reports frame
                main_app.show_screen(reports_key)
        except ImportError:
            messagebox.showerror(
                "Error",
                "The reports functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("Failed to open reports scree")

            messagebox.showerror("Error", "An unexpected error occurred. Please try again.")

    def setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts for the application"""
        # Bind keyboard shortcuts
        self.bind_all("<Control-n>", lambda e: self.add_transaction())
        self.bind_all("<Control-s>", lambda e: self.save_current_changes())
        self.bind_all("<Control-f>", lambda e: self.toggle_search_panel())
        self.bind_all("<Control-e>", lambda e: self.export_company())
        self.bind_all("<F5>", lambda e: self.refresh_data())
        self.bind_all("<Escape>", lambda e: self.close_current_dialog())

        # Navigation shortcuts
        self.bind_all("<Control-Key-1>", lambda e: self.open_account_dashboard())
        self.bind_all("<Control-Key-2>", lambda e: self.focus_transactions())
        self.bind_all("<Control-Key-3>", lambda e: self.manage_accounts())
        self.bind_all("<Control-Key-4>", lambda e: self.manage_categories())
        self.bind_all("<Control-Key-5>", lambda e: self.open_reports())
        self.bind_all("<Control-Key-6>", lambda e: self.open_import())

        # Transaction management shortcuts
        self.bind_all("<Control-a>", lambda e: self.handle_ctrl_a())
        self.bind_all("<Control-d>", lambda e: self.delete_transaction())
        self.bind_all("<Delete>", lambda e: self.delete_selected_transactions())
        self.bind_all("<Control-u>", lambda e: self.edit_transaction())
        self.bind_all("<Control-r>", lambda e: self.reconcile_selected())
        self.bind_all("<Control-Shift-s>", lambda e: self.split_selected_transaction())

    def save_current_changes(self):
        """Save any pending changes"""
        self.status_var.set("Changes saved")

    def refresh_data(self):
        """Refresh all data"""
        self.load_transactions()
        self.update_summary()
        self.status_var.set("Data refreshed")

        # === PHASE 4: Toast for refresh ===
        self.show_toast(
            message="Data refreshed successfully",
            style="info",
            duration=2000
        )

    def close_current_dialog(self):
        """Close current dialog or panel"""
        # Hide search panel if visible
        if self.search_panel_visible:
            self.toggle_search_panel()
        # Hide filter panel if visible
        elif self.filter_panel_visible:
            self.toggle_filter_panel()

    def focus_transactions(self):
        """Focus on transactions view"""
        self.tree.focus_set()
        self.status_var.set("Focused on transactions")

    def reconcile_selected(self):
        """Reconcile selected transaction"""
        selected = self.tree.selection()
        if selected:
            self.reconcile_transaction()
        else:
            messagebox.showinfo("No Selection", "Please select a transaction to reconcile")

    def split_selected_transaction(self):
        """Split selected transaction"""
        selected = self.tree.selection()
        if selected:
            self.split_transaction()
        else:
            messagebox.showinfo("No Selection", "Please select a transaction to split")
