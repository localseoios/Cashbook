import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog

import ttkbootstrap as ttk
from PIL import Image, ImageTk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip

from model.account import Account
from model.category import Category
from model.service_manager import setup_auto_categorization
from view.components.date_picker import DatePicker
from utils.help_system import help_manager, HelpDialog, HelpMenuManager, GuidedTour
from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack


class CompanyFrame(ResponsiveFrame):
    """Company window as a frame instead of a standalone window"""

    def __init__(self, parent, company_name, transaction_manager, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.transaction_manager = transaction_manager
        self.close_callback = close_callback

        # Initialize models
        self.category_model = Category(transaction_manager.db_path)
        self.title = f"Cashbook - {company_name}"

        # Initialize currency support
        self.company_db_path = transaction_manager.db_path

        # Clear currency cache to ensure fresh data
        try:
            from model.currency_manager import currency_service
            currency_service.clear_cache()
        except Exception:
            pass

        self.currency_symbol = self.get_company_currency_symbol()
        self.currency_code = self.get_company_currency_code()

        # State variables for panels
        self.search_panel_visible = False
        self.filter_panel_visible = False

        # Debounce timer for search
        self._search_after_id = None

        # Initialize status variable early to prevent errors
        self.status_var = tk.StringVar(value="Ready")

        # Clear any cached categories to ensure fresh load
        self._cached_categories = None
        self._category_id_cache = None

        # === PHASE 2: Notification System ===
        # Initialize notification components
        from view.components.notification_system import NotificationPanel, get_notification_manager
        self.notification_panel = NotificationPanel(self)
        self.notification_manager = get_notification_manager()
        self.notification_manager.set_notification_panel(self.notification_panel)

        self.create_widgets()

        # Setup auto-categorization service
        setup_auto_categorization(self.transaction_manager, self)

        # Load data asynchronously to improve startup performance
        self.after_idle(self.load_initial_data)
        self.setup_keyboard_shortcuts()

        # Setup responsive behavior for window resize
        self.bind("<Configure>", self.on_window_resize)

    def get_company_currency_symbol(self):
        """Get currency symbol for this company"""
        try:
            from utils.currency_utils import get_currency_symbol
            return get_currency_symbol(self.company_db_path)
        except Exception:
            return "$"  # Fallback to NZD symbol

    def get_company_currency_code(self):
        """Get currency code for this company"""
        try:
            from utils.currency_utils import get_currency_code
            return get_currency_code(self.company_db_path)
        except Exception:
            return "NZD"  # Fallback to NZD

    def format_currency(self, amount, show_symbol=True):
        """Format amount with company currency"""
        try:
            from utils.currency_utils import format_currency
            return format_currency(amount, self.company_db_path, show_symbol)
        except Exception:
            # Fallback formatting
            if show_symbol:
                return f"{self.currency_symbol}{amount:,.2f}"
            else:
                return f"{amount:,.2f}"

    def load_initial_data(self):
        """Load initial data asynchronously for better performance"""
        try:
            # Check if there's a default account set
            from model.account import Account
            account_model = Account(self.transaction_manager.db_path)
            default_account_id = account_model.get_default_account()

            if default_account_id:
                # Load default account in the switcher
                self.load_default_account(default_account_id)
            else:
                # Load all transactions normally
                self.load_transactions_optimized()

            # Update summary after transactions are loaded
            self.after(100, self.update_summary)
        except Exception as e:
            print(f"Error loading initial data: {e}")
            # Fallback to regular loading
            self.load_transactions()
            self.update_summary()

    def load_default_account(self, account_id):
        """Load the default account in the account switcher"""
        try:
            from model.account import Account
            account_model = Account(self.transaction_manager.db_path)
            accounts = account_model.get_all_accounts()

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
            print(f"Error loading default account: {e}")
            # Fallback to loading all transactions
            self.load_transactions_optimized()

    def load_icon(self, path, size=None):
        """Load an icon from the specified path and resize if needed"""
        try:
            img = Image.open(path)
            if size:
                img = img.resize(size, Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception as e:
            print(f"Error loading icon {path}: {e}")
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

                # Create colored label to match button
                label = ttk.Label(button_frame, text=text, font=("TkDefaultFont", 8), foreground="#0078D4")
                label.pack()

                # Add enhanced help tooltip with context
                try:
                    context = self.get_help_context_for_button(text)
                    help_manager.add_help_tooltip(button, tooltip, context)
                except Exception:
                    # Fallback to basic tooltip if help system fails
                    from ttkbootstrap.tooltip import ToolTip
                    from model.application_settings import SettingsManager
                    if SettingsManager().should_show_tooltips():
                        ToolTip(button, text=tooltip)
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
                    from ttkbootstrap.tooltip import ToolTip
                    from model.application_settings import SettingsManager
                    if SettingsManager().should_show_tooltips():
                        ToolTip(button, text=tooltip)
                return button, None
        except Exception as e:
            print(f"Error creating toolbar button {text}: {e}")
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
        # Configure columns to expand proportionally
        for i, group in enumerate(self.toolbar_groups):
            # Configure grid weights for responsive behavior
            if group == self.help_group:
                # Help group stays on the right
                self.toolbar_frame.grid_columnconfigure(i, weight=0)
                group.grid(
                    row=0,
                    column=i,
                    sticky="ew",
                    padx=(
                        5,
                        0 if i == len(
                            self.toolbar_groups) -
                        1 else 5),
                    pady=2)
            else:
                self.toolbar_frame.grid_columnconfigure(i, weight=1)
                group.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5), pady=2)

    def apply_compact_layout(self):
        """Apply compact two-row layout"""
        # First row: Transaction, Data Management, Operations
        primary_groups = [self.transaction_group, self.data_group, self.operations_group]
        for i, group in enumerate(primary_groups):
            self.toolbar_frame.grid_columnconfigure(i, weight=1)
            group.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5), pady=2)

        # Second row: Analysis, Import/Export, Help
        secondary_groups = [self.analysis_group, self.import_export_group, self.help_group]
        for i, group in enumerate(secondary_groups):
            self.toolbar_frame.grid_columnconfigure(i, weight=1 if group != self.help_group else 0)
            group.grid(row=1, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5), pady=2)

    def apply_minimal_layout(self):
        """Apply minimal vertical or very compact layout"""
        # Stack groups vertically in pairs
        row = 0
        for i in range(0, len(self.toolbar_groups), 2):
            # Two groups per row
            group1 = self.toolbar_groups[i]
            self.toolbar_frame.grid_columnconfigure(0, weight=1)
            group1.grid(row=row, column=0, sticky="ew", padx=(0, 5), pady=2)

            if i + 1 < len(self.toolbar_groups):
                group2 = self.toolbar_groups[i + 1]
                self.toolbar_frame.grid_columnconfigure(1, weight=1 if group2 != self.help_group else 0)
                group2.grid(row=row, column=1, sticky="ew", padx=(5, 0), pady=2)

            row += 1

    def on_window_resize(self, event=None):
        """Handle main window resize to trigger toolbar responsive layout - optimized"""
        # Only trigger if this is the main frame resize, not child widgets
        if event and event.widget == self:
            # Cancel any pending resize operations to prevent excessive calls
            if hasattr(self, '_resize_after_id'):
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
        total_income = 0.0
        total_expenses = 0.0

        for transaction in transactions:
            trans_type = transaction.get('type', '').lower()
            amount = float(transaction.get('amount', 0))

            if trans_type == 'income':
                total_income += amount
            elif trans_type == 'expense':
                total_expenses += amount

        balance = total_income - total_expenses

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
            print(f"Error checking search layout: {e}")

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
            print(f"Error checking summary layout: {e}")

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
            print(f"Error toggling notification panel: {e}")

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
            print(f"Error showing toast: {e}")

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
                    text="🔍",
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
            print(f"Error updating notification badge: {e}")

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with company name and controls
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        # Left side - company name
        company_label = ttk.Label(header_frame, text=self.company_name, font=("TkDefaultFont", 16, "bold"))
        company_label.pack(side="left")

        # Right side - search, filter, and close buttons
        controls_frame = ttk.Frame(header_frame)
        controls_frame.pack(side="right")

        # Create a custom style for transparent icon buttons
        style = ttk.Style()

        # Get the default background color from the parent frame
        bg_color = style.lookup("TFrame", "background")

        # Configure a completely transparent button style
        style.configure("Transparent.TButton",
                        background=bg_color,  # Match parent background
                        foreground=bg_color,  # Match parent background
                        borderwidth=0,        # No border
                        focusthickness=0,     # No focus thickness
                        focuscolor=bg_color,  # No focus color
                        relief="flat",        # Flat appearance
                        padding=4)            # Small padding

        # Configure hover effect without changing background
        style.map("Transparent.TButton",
                  background=[("active", bg_color)],  # Keep background on hover
                  relief=[("active", "flat")])        # Keep flat on hover

        # Configure colored icon button style for navigation
        style.configure("ColoredIcon.TButton",
                        background="#E3F2FD",      # Light blue background
                        foreground="#0078D4",      # Blue foreground
                        borderwidth=1,             # Thin border
                        focusthickness=2,          # Focus thickness
                        focuscolor="#0078D4",      # Blue focus color
                        relief="flat",             # Flat appearance
                        padding=6,                 # Reduced padding for icons to prevent cutoff
                        bordercolor="#90CAF9")     # Light blue border

        # Configure hover and active effects
        style.map("ColoredIcon.TButton",
                  background=[("active", "#BBDEFB"),     # Darker blue on hover
                              ("pressed", "#90CAF9")],    # Even darker when pressed
                  bordercolor=[("active", "#0078D4"),    # Darker border on hover
                               ("focus", "#0078D4")],     # Blue border on focus
                  relief=[("pressed", "sunken")])        # Sunken when pressed

        # Load icons for search and filter
        search_icon = self.load_icon("resources/icons/icons8-search-48.png", (24, 24))
        filter_icon = self.load_icon("resources/icons/icons8-filter-48.png", (24, 24))

        # Load icons for toolbar sections
        self.load_toolbar_icons()

        # Get toolbar style setting
        try:
            from model.application_settings import SettingsManager
            self.settings_manager = SettingsManager()
            self.toolbar_style = self.settings_manager.get_toolbar_style()
        except Exception as e:
            print(f"Error loading toolbar style: {e}")
            self.toolbar_style = 'icons'  # Default to icons if settings fail

        # === NOTIFICATION BUTTON (Phase 2) ===
        # Create notification button with badge
        # === REMOVED: Notification button and badge (no longer needed) ===
        # Smart categorization now opens directly after scan

        # Create a frame with the same background color for each icon button
        search_frame = ttk.Frame(controls_frame, style="TFrame")
        search_frame.pack(side="left", padx=5)

        # Search button with icon using transparent style
        search_button = ttk.Button(search_frame, image=search_icon, style="Transparent.TButton",
                                   command=self.toggle_search_panel)
        search_button.image = search_icon  # Keep a reference to prevent garbage collection
        search_button.pack(side="left")
        from model.application_settings import SettingsManager
        if SettingsManager().should_show_tooltips():
            ToolTip(search_button, text="Search transactions")

        # Create a frame for the filter button
        filter_frame = ttk.Frame(controls_frame, style="TFrame")
        filter_frame.pack(side="left", padx=5)

        # Filter button with icon using transparent style
        filter_button = ttk.Button(filter_frame, image=filter_icon, style="Transparent.TButton",
                                   command=self.toggle_filter_panel)
        filter_button.image = filter_icon  # Keep a reference to prevent garbage collection
        filter_button.pack(side="left")
        if SettingsManager().should_show_tooltips():
            ToolTip(filter_button, text="Filter transactions")

        # Close company button
        close_button = ttk.Button(controls_frame, text="Close Company",
                                  command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="left", padx=5)

        # Summary frame with responsive grid
        self.summary_frame = ttk.Frame(main_frame)
        self.summary_frame.pack(fill="x", pady=(0, 10))

        # Configure responsive grid for summary
        self.summary_frame.grid_columnconfigure(0, weight=1)
        self.summary_frame.grid_columnconfigure(1, weight=1)
        self.summary_frame.grid_columnconfigure(2, weight=1)

        # Income
        self.income_frame = ttk.Labelframe(self.summary_frame, text="Income", bootstyle=DEFAULT)
        self.income_frame.grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=2)

        self.income_label = ttk.Label(
            self.income_frame, text=self.format_currency(0), font=(
                "TkDefaultFont", 14, "bold"), foreground="#006400")
        self.income_label.pack(pady=10)

        # Expenses
        self.expenses_frame = ttk.Labelframe(self.summary_frame, text="Expenses", bootstyle=DEFAULT)
        self.expenses_frame.grid(row=0, column=1, sticky="ew", padx=5, pady=2)

        self.expenses_label = ttk.Label(
            self.expenses_frame, text=self.format_currency(0), font=(
                "TkDefaultFont", 14, "bold"), foreground="#8b0000")
        self.expenses_label.pack(pady=10)

        # Balance
        self.balance_frame = ttk.Labelframe(self.summary_frame, text="Balance", bootstyle=DEFAULT)
        self.balance_frame.grid(row=0, column=2, sticky="ew", padx=(5, 0), pady=2)

        self.balance_label = ttk.Label(self.balance_frame, text=self.format_currency(0), font=("TkDefaultFont", 14, "bold"))
        self.balance_label.pack(pady=10)

        # Store summary components for responsive behavior
        self.summary_components = [self.income_frame, self.expenses_frame, self.balance_frame]

        # Button toolbar frame with responsive grid
        self.toolbar_frame = ttk.Frame(main_frame)
        self.toolbar_frame.pack(fill="x", pady=10)

        # Configure responsive grid for toolbar
        self.setup_responsive_toolbar()

        # Create button groups with responsive layout
        self.transaction_group = ttk.Labelframe(self.toolbar_frame, text="Transaction", padding=(5, 0, 5, 5))
        self.data_group = ttk.Labelframe(self.toolbar_frame, text="Data Management", padding=(5, 0, 5, 5))
        self.operations_group = ttk.Labelframe(self.toolbar_frame, text="Operations", padding=(5, 0, 5, 5))
        self.analysis_group = ttk.Labelframe(self.toolbar_frame, text="Analysis", padding=(5, 0, 5, 5))
        self.import_export_group = ttk.Labelframe(self.toolbar_frame, text="Import/Export", padding=(5, 0, 5, 5))
        self.help_group = ttk.Labelframe(self.toolbar_frame, text="Help", padding=(5, 0, 5, 5))

        # Store groups for responsive layout
        self.toolbar_groups = [
            self.transaction_group,
            self.data_group,
            self.operations_group,
            self.analysis_group,
            self.import_export_group,
            self.help_group
        ]

        # Apply initial responsive layout
        self.apply_responsive_toolbar_layout()

        # Schedule an initial layout check after the UI is fully constructed
        self.after(100, self.check_toolbar_layout)

        # Transaction Management Group
        self.create_toolbar_button(self.transaction_group, self.add_icon, "Add", self.add_transaction,
                                   "Add a new transaction (Ctrl+N)", bootstyle=SUCCESS)

        self.create_toolbar_button(self.transaction_group, self.edit_icon, "Edit", self.edit_transaction,
                                   "Edit the selected transaction (Ctrl+U)")

        self.create_toolbar_button(self.transaction_group, self.delete_icon, "Delete", self.delete_transaction,
                                   "Delete the selected transaction (Del)", bootstyle=DANGER)

        # Data Management Group
        self.create_toolbar_button(self.data_group, self.accounts_icon, "Accounts", self.manage_accounts,
                                   "Manage bank accounts and credit cards (Ctrl+3)")

        self.create_toolbar_button(self.data_group, self.categories_icon, "Categories", self.manage_categories,
                                   "Manage income and expense categories (Ctrl+4)")

        self.create_toolbar_button(self.data_group, self.dashboard_icon, "Dashboard", self.open_account_dashboard,
                                   "View account dashboard with balances and statistics (Ctrl+1)")

        # Financial Operations Group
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

        # Data Analysis Group
        self.create_toolbar_button(self.analysis_group, self.report_icon, "Reports", self.open_reports,
                                   "Generate financial reports (Ctrl+5)", bootstyle=INFO)

        self.create_toolbar_button(self.analysis_group, self.chart_icon, "Charts", self.open_charts,
                                   "View financial charts and visualizations", bootstyle=INFO)

        # Import/Export Group
        self.create_toolbar_button(self.import_export_group, self.import_tx_icon, "Import Tx", self.open_import,
                                   "Import transactions from bank statements (Ctrl+6)")

        self.create_toolbar_button(self.import_export_group, self.share_icon, "Share", self.share_data,
                                   "Share transaction data")

        # Add company-level export button
        self.create_toolbar_button(self.import_export_group, self.export_icon, "Export Co.", self.export_company,
                                   "Export complete company data for collaboration")

        # Add Rules Management button with icon
        try:
            self.rules_icon = self.load_icon("resources/Import Export/icons8-rules-48.png")
        except Exception:
            self.rules_icon = None

        self.create_toolbar_button(self.import_export_group, self.rules_icon, "Rules", self.open_rules_management,
                                   "Manage transaction categorization rules", bootstyle=WARNING)

        # Help Group
        self.create_toolbar_button(self.help_group, self.help_icon, "Help", self.show_help_menu,
                                   "Access help, tutorials, and keyboard shortcuts", bootstyle=INFO)

        # Search frame - initially hidden
        self.search_frame = ttk.Frame(main_frame)
        # Not packed initially - will be shown when search button is clicked

        search_icon_small = self.load_icon("resources/icons/icons8-search-48.png", (16, 16))
        search_label = ttk.Label(self.search_frame, image=search_icon_small, text="Search:", compound="left")
        search_label.image = search_icon_small  # Keep a reference
        search_label.pack(side="left", padx=5)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._debounced_filter())

        search_entry = ttk.Entry(self.search_frame, textvariable=self.search_var)
        search_entry.pack(side="left", padx=5, fill="x", expand=True)

        # Quick search buttons with responsive layout
        self.quick_search_frame = ttk.Frame(self.search_frame)
        self.quick_search_frame.pack(side="left", padx=10)

        # Store quick search buttons for responsive behavior
        self.quick_search_buttons = []

        quick_search_data = [
            ("Today", lambda: self.quick_search("today")),
            ("This Week", lambda: self.quick_search("week")),
            ("This Month", lambda: self.quick_search("month"))
        ]

        for text, command in quick_search_data:
            btn = ttk.Button(self.quick_search_frame, text=text, command=command)
            btn.pack(side="left", padx=3)
            self.quick_search_buttons.append(btn)

        # Filter frame - initially hidden
        self.filter_frame = ttk.Labelframe(main_frame, text="Filters", padding=10)
        # Not packed initially - will be shown when filter button is clicked

        # Date range filter
        date_filter_frame = ttk.Frame(self.filter_frame)
        date_filter_frame.pack(side="left", padx=10)

        # Configure grid weights
        date_filter_frame.grid_columnconfigure(2, weight=1)  # From date entry
        date_filter_frame.grid_columnconfigure(4, weight=1)  # To date entry

        ttk.Label(date_filter_frame, text="Date Range:").grid(row=0, column=0, padx=5, sticky="w")

        # From date
        ttk.Label(date_filter_frame, text="From:").grid(row=0, column=1, padx=5, sticky="w")
        self.from_date_var = tk.StringVar()
        from_date_entry = ttk.Entry(date_filter_frame, textvariable=self.from_date_var)
        from_date_entry.grid(row=0, column=2, padx=5, sticky="ew")

        # To date
        ttk.Label(date_filter_frame, text="To:").grid(row=0, column=3, padx=5, sticky="w")
        self.to_date_var = tk.StringVar()
        to_date_entry = ttk.Entry(date_filter_frame, textvariable=self.to_date_var)
        to_date_entry.grid(row=0, column=4, padx=5, sticky="ew")

        # Account filter
        account_filter_frame = ttk.Frame(self.filter_frame)
        account_filter_frame.pack(side="left", padx=10)

        ttk.Label(account_filter_frame, text="Account:").grid(row=0, column=0, padx=5, sticky="w")

        # Get accounts from database
        from model.account import Account
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

        # Create account dropdown
        self.account_filter_var = tk.StringVar()
        account_names = ["All Accounts"] + [account["name"] for account in accounts]
        self.account_map_by_name = {account["name"]: account["id"] for account in accounts}

        account_combo = ttk.Combobox(account_filter_frame, textvariable=self.account_filter_var,
                                     values=account_names, width=15, state="readonly")
        account_combo.current(0)  # Set to "All Accounts"
        account_combo.grid(row=0, column=1, padx=5)

        # Apply filter button
        apply_filter_button = ttk.Button(self.filter_frame, text="Apply", command=self.filter_transactions)
        apply_filter_button.pack(side="left", padx=10)

        # Reset filter button
        reset_filter_button = ttk.Button(self.filter_frame, text="Reset", command=self.reset_filters)
        reset_filter_button.pack(side="left", padx=5)

        # Transaction section with header and controls
        transaction_section = ttk.Frame(main_frame)
        transaction_section.pack(fill="both", expand=True, pady=5)

        # Transaction header with title and controls
        transaction_header = ttk.Frame(transaction_section)
        transaction_header.pack(fill="x", pady=(0, 5))

        # Left side - title
        ttk.Label(transaction_header, text="Transactions",
                  font=("TkDefaultFont", 12, "bold")).pack(side="left")

        # Right side - transaction controls
        transaction_controls = ttk.Frame(transaction_header)
        transaction_controls.pack(side="right")

        # Category filter
        ttk.Label(transaction_controls, text="Category:").pack(side="left", padx=(0, 5))
        self.category_filter_var = tk.StringVar(value="All Categories")

        # Get categories for filter
        category_model = Category(self.transaction_manager.db_path)
        categories = category_model.get_all_categories()
        category_names = ["All Categories"] + [cat["name"] for cat in categories]

        category_filter = ttk.Combobox(transaction_controls, textvariable=self.category_filter_var,
                                       values=category_names, width=15, state="readonly")
        category_filter.pack(side="left", padx=(0, 10))
        category_filter.bind("<<ComboboxSelected>>", lambda _: self.filter_transactions())

        # Type filter variable (kept for backwards compatibility but not shown)
        self.type_filter_var = tk.StringVar(value="All Types")

        # Status filter
        ttk.Label(transaction_controls, text="Status:").pack(side="left", padx=(0, 5))
        self.status_filter_var = tk.StringVar(value="All")
        status_filter = ttk.Combobox(transaction_controls, textvariable=self.status_filter_var,
                                     values=["All", "Categorized", "Uncategorized"], width=12, state="readonly")
        status_filter.pack(side="left", padx=(0, 10))
        status_filter.bind("<<ComboboxSelected>>", lambda _: self.filter_transactions())

        # Account filter (Change Account dropdown)
        ttk.Label(transaction_controls, text="Change Account:").pack(side="left", padx=(0, 5))
        self.quick_account_var = tk.StringVar(value="All Accounts")

        # Get accounts for filter
        from model.account import Account
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

        # Create account mapping
        self.quick_account_map = {"All Accounts": None}
        for account in accounts:
            self.quick_account_map[account["name"]] = account["id"]

        account_names = list(self.quick_account_map.keys())
        self.quick_account_combo = ttk.Combobox(transaction_controls, textvariable=self.quick_account_var,
                                                values=account_names, width=18, state="readonly")
        self.quick_account_combo.pack(side="left")
        self.quick_account_combo.bind("<<ComboboxSelected>>", self.on_quick_account_change)

        # Transaction list in a frame with padding
        transactions_frame = ttk.Frame(transaction_section, padding=5)
        transactions_frame.pack(fill="both", expand=True)

        # Create a modern styled treeview for transactions (removed checkbox column for native selection)
        columns = ("id", "date", "type", "category", "description", "income", "expense", "gst", "balance")

        # Initialize sorting state
        self.sort_column_name = "date"
        self.sort_reverse = False
        self.original_data = []  # Cache for sorting

        # Create a custom style for the treeview with modern styling
        style = ttk.Style()

        # Configure the custom Treeview style with striping and modern look
        style.configure("Modern.Treeview",
                        rowheight=28,
                        fieldbackground="white",
                        background="white",
                        foreground="#333333",
                        borderwidth=0)

        # Configure the heading style
        style.configure("Modern.Treeview.Heading",
                        font=("TkDefaultFont", 10, "bold"),
                        borderwidth=1,
                        relief="solid",
                        background="#f0f0f0",
                        foreground="#333333")

        # Configure selection colors
        style.map("Modern.Treeview",
                  background=[("selected", "#e6f2ff")],
                  foreground=[("selected", "#000000")])

        # Create the treeview with the modern style
        self.tree = ttk.Treeview(transactions_frame, columns=columns, show="headings",
                                 style="Modern.Treeview", selectmode="extended")

        # Define modern headings with icons, better text, and sorting capabilities
        self.tree.heading("id", text="🆔 ID", anchor="center")
        self.tree.heading("date", text="📅 Date ↕", anchor="center", command=lambda: self.sort_column("date"))
        self.tree.heading("type", text="🔄 Type", anchor="center")
        self.tree.heading("category", text="📂 Category", anchor="w")
        self.tree.heading("description", text="📝 Notes ↕", anchor="w", command=lambda: self.sort_column("description"))
        self.tree.heading("income", text="💰 Income ↕", anchor="e", command=lambda: self.sort_column("income"))
        self.tree.heading("expense", text="💸 Expense ↕", anchor="e", command=lambda: self.sort_column("expense"))
        self.tree.heading("gst", text="GST", anchor="center")
        self.tree.heading("balance", text="💳 Balance ↕", anchor="e", command=lambda: self.sort_column("balance"))

        # Define columns with optimized widths and alignment for modern clarity (removed selected column)
        self.tree.column("id", width=80, anchor="center", stretch=False, minwidth=70)
        self.tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
        self.tree.column("type", width=150, anchor="center", stretch=False, minwidth=120)
        self.tree.column("category", width=180, anchor="w", stretch=True, minwidth=150)
        self.tree.column("description", width=300, anchor="w", stretch=True, minwidth=200)
        self.tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("gst", width=60, anchor="center", stretch=False, minwidth=50)
        self.tree.column("balance", width=140, anchor="e", stretch=False, minwidth=120)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(transactions_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(transactions_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        # Add visual separators between columns
        self.add_column_separators()

        # Add transaction summary panel
        self.summary_panel = ttk.Frame(transaction_section, padding=5)
        self.summary_panel.pack(fill="x", pady=(5, 0))

        # Transaction counts
        counts_frame = ttk.Frame(self.summary_panel)
        counts_frame.pack(side="left")

        self.total_count_var = tk.StringVar(value="Total: 0")
        self.categorized_count_var = tk.StringVar(value="Categorized: 0")
        self.uncategorized_count_var = tk.StringVar(value="Uncategorized: 0")

        ttk.Label(counts_frame, textvariable=self.total_count_var).pack(side="left", padx=(0, 15))
        ttk.Label(counts_frame, textvariable=self.categorized_count_var).pack(side="left", padx=(0, 15))
        ttk.Label(counts_frame, textvariable=self.uncategorized_count_var).pack(side="left")

        # Enhanced multi-selection with visual feedback
        self.tree.bind("<<TreeviewSelect>>", self.on_selection_change)

        # Add keyboard shortcuts for enhanced selection
        self.tree.bind("<Control-a>", lambda _: self.select_all_transactions())
        self.tree.bind("<Delete>", lambda _: self.delete_selected_transactions())

        # Context menu (created once in create_widgets, not per selection change)
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Transaction", command=self.edit_transaction)
        self.context_menu.add_command(label="Split Transaction", command=self.split_transaction)
        self.context_menu.add_command(label="Create Rule from Reference", command=self.create_rule_from_transaction)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Cut", command=self.cut_transaction, accelerator="Ctrl+X")
        self.context_menu.add_command(label="Copy", command=self.copy_transaction, accelerator="Ctrl+C")
        self.context_menu.add_command(label="Paste", command=self.paste_transaction, accelerator="Ctrl+V")
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Insert Line", command=self.insert_line)
        self.context_menu.add_command(label="Delete Line", command=self.delete_transaction)
        self.context_menu.add_command(label="Undo Line", command=self.undo_line)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Select All", command=self.select_all_transactions, accelerator="Ctrl+A")
        self.context_menu.add_command(
            label="Delete Selected",
            command=self.delete_selected_transactions,
            accelerator="Delete")
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Spell Check", command=self.spell_check)
        self.context_menu.add_command(label="Sort A - Z", command=self.sort_transactions)
        self.context_menu.add_command(label="Find", command=self.find_transaction, accelerator="Ctrl+F")
        self.context_menu.add_command(label="Merge With", command=self.merge_transactions)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Apply All Rules", command=self.apply_all_rules)

        # Bind right-click to show context menu (cross-platform)
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Button-2>", self.show_context_menu)
        self.tree.bind("<Control-Button-1>", self.show_context_menu)

        # Double-click for inline editing
        self.tree.bind("<Double-1>", self.start_inline_edit)
        self.tree.bind("<Return>", self.start_inline_edit)
        self.tree.bind("<Down>", self._on_tree_down_arrow)

        # Configure selection styling
        self.tree.tag_configure("selected_highlight", background="#e6f2ff", foreground="#000000")

        # Variables for inline editing
        self.editing_item = None
        self.editing_column = None
        self.edit_widget = None
        self._continuous_categorization_mode = False

        # Status bar (status_var initialized in __init__)
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(5, 0))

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

            # Clear and repopulate treeview with sorted data
            for item in self.tree.get_children():
                self.tree.delete(item)

            restored_item = None
            for row_index, (_, values) in enumerate(data):
                tag = self._compute_row_tag(values, row_index)
                new_item = self.tree.insert("", "end", values=values, tags=(tag,))
                # Track the new iid for the previously selected transaction
                if selected_transaction_id is not None and values and str(values[0]) == str(selected_transaction_id):
                    restored_item = new_item

            # Restore previous selection so the user does not lose their place
            if restored_item is not None:
                try:
                    self.tree.selection_set(restored_item)
                    self.tree.see(restored_item)
                except Exception:
                    pass

            # Update column headers with sort indicators
            self._update_sort_indicators()

            # Update status
            direction = "↓" if self.sort_reverse else "↑"
            self.status_var.set(f"Sorted by {column.title()} {direction}")

        except Exception as e:
            print(f"Error sorting column {column}: {e}")
            self.status_var.set(f"Error sorting by {column}")

    def _compute_row_tag(self, values, row_index):
        """Compute the proper compound tag for a treeview row to maintain styling"""
        # Infer transaction type from which amount column is populated rather than
        # column 2 (display_type), because display_type can be a bank reference code
        # like "POS", "DD", "EFTPOS", etc., which does not contain "income"/"expense".
        # Column 5 = income_amount, column 6 = expense_amount.
        income_val = str(values[5]).strip() if len(values) > 5 else ""
        expense_val = str(values[6]).strip() if len(values) > 6 else ""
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
        description = str(values[4]) if len(values) > 4 else ""
        is_split = "► SPLIT:" in description or "SPLIT:" in description

        # Category status from column 3
        category = str(values[3]).strip() if len(values) > 3 else ""
        if not category or category == "Uncategorized":
            category_status = "uncategorized"
        else:
            category_status = "categorized"

        if is_split:
            return f"{base_tag}_split {category_status}"
        else:
            return f"{base_tag} {category_status}"

    def _parse_date(self, date_str):
        """Parse date string for sorting"""
        try:
            from datetime import datetime
            # Handle various date formats
            for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"]:
                try:
                    return datetime.strptime(str(date_str), fmt)
                except ValueError:
                    continue
            return datetime.min  # Default for unparseable dates
        except Exception:
            return datetime.min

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
            print(f"Error parsing amount '{amount_str}': {e}")
            return 0.0

    def _update_sort_indicators(self):
        """Update column headers with sort direction indicators"""
        # Reset all headers
        self.tree.heading("id", text="🆔 ID")
        self.tree.heading("date", text="📅 Date ↕")
        self.tree.heading("type", text="🔄 Type")
        self.tree.heading("category", text="📂 Category")
        self.tree.heading("description", text="📝 Notes ↕")
        self.tree.heading("income", text="💰 Income ↕")
        self.tree.heading("expense", text="💸 Expense ↕")
        self.tree.heading("balance", text="💳 Balance ↕")

        # Add sort indicator to current column
        direction = " ↓" if self.sort_reverse else " ↑"
        if self.sort_column_name == "date":
            self.tree.heading("date", text="📅 Date" + direction)
        elif self.sort_column_name == "description":
            self.tree.heading("description", text="📝 Notes" + direction)
        elif self.sort_column_name == "income":
            self.tree.heading("income", text="💰 Income" + direction)
        elif self.sort_column_name == "expense":
            self.tree.heading("expense", text="💸 Expense" + direction)
        elif self.sort_column_name == "balance":
            self.tree.heading("balance", text="💳 Balance" + direction)

    def on_selection_change(self, event=None):
        """Handle selection changes with enhanced visual feedback"""
        try:
            selected_items = self.tree.selection()
            count = len(selected_items)

            if count == 0:
                self.status_var.set("Ready")
            elif count == 1:
                self.status_var.set(f"1 transaction selected")
            else:
                self.status_var.set(f"{count} transactions selected")

        except Exception as e:
            print(f"Error in selection change: {e}")

    def load_transactions_optimized(self):
        """Load all transactions into the tree"""
        try:
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)

            # Get ALL transactions and populate
            all_transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")

            # Load all transactions into tree
            self.populate_tree_with_transactions(all_transactions, 0)

            # Update status
            self.status_var.set(f"Showing {len(all_transactions)} transactions")

        except Exception as e:
            print(f"Error in optimized loading: {e}")
            self.load_transactions()  # Fallback

    def load_transactions(self):
        """Load transactions from the database (original method for compatibility)"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get all transactions and populate
        if self.transaction_manager:
            transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")
            self.populate_tree_with_transactions(transactions, 0)

    def populate_tree_with_transactions(self, transactions, start_index=0):
        """Optimized method to populate tree with transactions - enhanced performance"""
        # Disable tree updates during population
        self.tree.configure(show="")

        try:
            # Calculate running balance from start
            running_balance = 0
            if start_index > 0:
                # Calculate balance up to start_index
                all_transactions = self.transaction_manager.get_transactions(sort_by="date", sort_order="ASC")
                for i in range(start_index):
                    if i < len(all_transactions):
                        t = all_transactions[i]
                        if t.get('type') == 'income':
                            running_balance += t['amount']
                        elif t.get('type') == 'expense':
                            running_balance -= t['amount']

            # Build category GST cache for GST column display
            gst_cache = {}  # category_id -> gst_percentage
            try:
                all_cats = self.category_model.get_all_categories()
                for cat in all_cats:
                    gst_cache[cat['id']] = cat.get('gst_percentage', 0.0)
            except Exception:
                pass

            # Track categorization stats
            categorized_count = 0
            uncategorized_count = 0

            # === FIX: Show ALL transactions, no artificial limit ===
            display_transactions = transactions

            # Batch insert for better performance
            items_to_insert = []

            # Pre-load split details for all split transactions to avoid per-row DB queries
            split_details_cache = {}
            split_transaction_ids = [
                t['id'] for t in display_transactions
                if "(SPLIT)" in t.get('description', '') or t.get('description', '').startswith("Split:")
            ]
            if split_transaction_ids:
                try:
                    from model.split_transaction import SplitTransaction
                    split_model = SplitTransaction(self.transaction_manager.db_path)
                    for tid in split_transaction_ids:
                        splits = split_model.get_transaction_splits(tid)
                        if splits:
                            split_details_cache[tid] = splits
                except Exception as e:
                    print(f"Error pre-loading split details: {e}")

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
                else:
                    income_amount = ""
                    expense_amount = ""

                # Format balance with currency symbol
                balance = self.format_currency(running_balance)

                # Get category name and determine if categorized with modern indicators
                category = transaction.get('category_name', '')
                description = transaction.get('description', '')

                # Check if this is a split transaction and enhance display
                # Check both patterns: "(SPLIT)" for edited transactions, "Split:" for new splits
                if "(SPLIT)" in description or description.startswith("Split:"):
                    # Get split transaction details from pre-loaded cache
                    try:
                        splits = split_details_cache.get(transaction['id'])

                        if splits:
                            # Calculate NET amount from all split lines (Income - Expense) and collect categories
                            total_income = 0
                            total_expense = 0
                            split_categories = []

                            for split in splits:
                                for line in split.get('lines', []):
                                    line_amount = float(line.get('amount', 0))
                                    line_type = line.get('type', 'expense').lower()

                                    # Calculate net amount correctly (same logic as split dialog)
                                    if line_type == 'income':
                                        total_income += line_amount
                                    else:  # expense
                                        total_expense += line_amount

                                    # Collect unique categories
                                    cat_name = line.get('category_name', 'Uncategorized')
                                    if cat_name not in split_categories:
                                        split_categories.append(cat_name)

                            # Calculate NET amount (Income - Expense) - FIXED: Same logic as split dialog
                            net_split_amount = total_income - total_expense

                            # Override the amount with NET split amount (this fixes the balance calculation)
                            amount = abs(net_split_amount)  # Use absolute value for display

                            # Recalculate income/expense amounts with correct split total
                            if is_income_transaction:
                                running_balance = running_balance - \
                                    float(transaction.get('amount', 0)) + amount  # Adjust balance
                                income_amount = self.format_currency(amount)
                                expense_amount = ""
                            elif is_expense_transaction:
                                running_balance = running_balance + \
                                    float(transaction.get('amount', 0)) - amount  # Adjust balance
                                income_amount = ""
                                expense_amount = self.format_currency(amount)

                            # Update balance with corrected amount
                            balance = self.format_currency(running_balance)

                            # Show categories without "Split:" prefix - SPLIT indicator goes in notes
                            if len(split_categories) == 1:
                                category = split_categories[0]
                            elif len(split_categories) <= 3:
                                category = ', '.join(split_categories)
                            else:
                                category = f"{split_categories[0]}, {split_categories[1]}... (+{len(split_categories)-2} more)"
                        else:
                            category = "(No Details)"
                    except Exception as e:
                        print(f"Error loading split details for transaction {transaction['id']}: {e}")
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
                is_split_transaction = False
                # Handle split markers - both "(SPLIT)" and "Split:" prefix
                # Use ► unicode symbol for visual distinction
                if "(SPLIT)" in description:
                    description = description.replace(" (SPLIT)", "").replace("(SPLIT)", "").strip()
                    description = f"► SPLIT: {description}"
                    is_split_transaction = True
                elif description.startswith("Split:"):
                    # Remove "Split:" prefix and prepend "► SPLIT: " for consistent display
                    description = description[6:].strip()  # Remove "Split:" (6 chars)
                    description = f"► SPLIT: {description}"
                    is_split_transaction = True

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
                    from datetime import datetime
                    from model.application_settings import SettingsManager
                    display_date = datetime.strptime(raw_date, '%Y-%m-%d').strftime(SettingsManager().get_date_format())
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
                # === FIX: Update status to show "Loaded X transactions" instead of "Showing X of Y" ===
                status_text = f"Loaded {displayed_count} of {total_count} transactions"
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

    def configure_tree_styling(self):
        """Configure tree styling for better performance"""
        # Configure row colors for different transaction types and states
        self.tree.tag_configure("income", background="#f0fff0", foreground="#006400")
        self.tree.tag_configure("income_alt", background="#e8f5e8", foreground="#006400")
        self.tree.tag_configure("expense", background="#fff5f5", foreground="#8b0000")
        self.tree.tag_configure("expense_alt", background="#f0e8e8", foreground="#8b0000")

        # Category status styling — no foreground override so income/expense colors are preserved
        self.tree.tag_configure("categorized")
        self.tree.tag_configure("uncategorized", font=("TkDefaultFont", 9, "italic"))

        # Neutral transaction styling — standard colors, no special background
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
            print(f"Error updating summary: {e}")
            # Set default values on error
            self.income_label.config(text=self.format_currency(0))
            self.expenses_label.config(text=self.format_currency(0))
            self.balance_label.config(text=self.format_currency(0), foreground="black")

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
        from_date = self.from_date_var.get()
        to_date = self.to_date_var.get()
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

        all_transactions = self.transaction_manager.get_transactions(
            sort_by="date", sort_order="ASC",
            date_from=from_date or None,
            date_to=to_date or None,
            account_id=sql_account_id,
            type_name=sql_type_name
        )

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
            if search_text:
                searchable_text = f"{transaction.get('id', '')} {transaction.get('date', '')} {transaction.get('description', '')} {transaction.get('amount', '')} {transaction.get('category_name', '')} {transaction.get('type', '')} {transaction.get('account_name', '')}".lower()
                if search_text not in searchable_text:
                    continue

            filtered_transactions.append(transaction)

        # Clear existing items efficiently
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Populate tree with filtered transactions
        if filtered_transactions:
            self.populate_tree_with_transactions(filtered_transactions, 0)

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
                self.status_var.set(f"✅ Added new {data['type']} transaction (ID: {transaction_id})")

                # If no category was assigned, mention auto-categorization
                if not data['category_id']:
                    self.status_var.set(
                        f"✅ Added transaction (ID: {transaction_id}) - Auto-categorization may suggest categories")

        except ImportError:
            # Fallback to original dialog if import fails
            self._add_transaction_fallback()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open add transaction dialog: {str(e)}")

    def _add_transaction_fallback(self):
        """Fallback add transaction dialog (original implementation)"""
        # Create a new toplevel window
        add_window = tk.Toplevel(self)
        add_window.title("Add Transaction")
        add_window.geometry("500x450")
        add_window.transient(self)  # Set to be on top of the main window
        add_window.grab_set()  # Modal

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

        type_var = tk.StringVar(value="expense")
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
        category_model = Category(self.transaction_manager.db_path)
        categories = category_model.get_all_categories()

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
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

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
                add_window.destroy()
                self.load_transactions()
                self.update_summary()

                self.status_var.set(f"Added new {transaction_type} transaction")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save", command=save_transaction, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel", command=add_window.destroy, bootstyle=DANGER)
        cancel_button.pack(side="left")

        # Configure grid column weights
        frame.columnconfigure(1, weight=1)

        # Set focus to description field
        desc_entry.focus_set()

    def split_transaction(self):
        """Split the selected transaction into multiple categories/accounts"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to split")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        transaction_id = self.tree.item(selected[0], "values")[0]

        # Get transaction details
        transaction = None
        try:
            # Get transactions from manager
            transactions = self.transaction_manager.get_transactions()

            # Find the selected transaction
            for t in transactions:
                if str(t['id']) == str(transaction_id):
                    transaction = t
                    break

            if not transaction:
                messagebox.showerror("Error", f"Transaction with ID {transaction_id} not found")
                return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get transaction details: {str(e)}")
            return

        # Check if transaction is already split
        if "(SPLIT)" in transaction.get('description', ''):
            messagebox.showwarning("Warning", "This transaction has already been split")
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
            messagebox.showerror("Error", f"Split transaction feature not available: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open split transaction dialog: {str(e)}")

    def refresh_after_split(self):
        """Refresh the transaction list after splitting"""
        self.load_transactions()
        self.update_summary()

    def start_inline_edit(self, event=None):
        """Start inline editing of selected cell - optimized for performance with enhanced robustness"""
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

            # Updated column mapping after removing checkbox column
            # New structure: id(#1), date(#2), type(#3), category(#4),
            # description(#5), income(#6), expense(#7), balance(#8)
            column_map = {
                "#1": "id", "#2": "date", "#3": "type", "#4": "category",
                "#5": "description", "#6": "income", "#7": "expense", "#8": "balance"
            }
            column_name = column_map.get(column, "category")

            # Only allow editing of category and type columns
            if column_name not in ["category", "type"]:
                return

            self.editing_item = item
            self.editing_column = column_name

            # Get current value with updated column indices
            # New structure: id(0), date(1), type(2), category(3), description(4), income(5), expense(6), balance(7)
            values = self.tree.item(item, "values")
            if not values:
                return

            if column_name == "category":
                current_value = values[3] if len(values) > 3 else ""  # Category is now column 3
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

        except Exception as e:
            print(f"Error starting inline edit: {e}")
            self.cancel_inline_edit()

    def _create_category_editor(self, current_value, x, y, width, height):
        """Create and setup category dropdown editor with grouped categories and keyboard search"""
        try:
            # Get categories from database grouped by type
            if not hasattr(self, '_cached_categories_grouped') or not self._cached_categories_grouped:
                self._build_grouped_category_cache()

            # Create the combobox widget with improved styling
            self.edit_widget = ttk.Combobox(
                self.tree,
                values=self._cached_categories_flat,
                state="normal",  # Allow typing for search
                width=max(20, width // 8)
            )

            # Store full category list for search filtering
            self._category_search_list = self._cached_categories_flat.copy()
            self._category_search_text = ""

            # Set current value
            if current_value and current_value in self._cached_categories_flat:
                self.edit_widget.set(current_value)
            elif self._cached_categories_flat:
                self.edit_widget.set("")

            # Position the widget
            self.edit_widget.place(x=x, y=y, width=width, height=height)

            # Event binding for dropdown selection
            self.edit_widget.bind("<<ComboboxSelected>>", self._on_category_selected)
            self.edit_widget.bind("<Return>", self._on_category_enter)
            self.edit_widget.bind("<Escape>", lambda e: self.cancel_inline_edit())
            self.edit_widget.bind("<KeyRelease>", self._on_category_keypress)
            self.edit_widget.bind("<Up>", self._on_category_arrow)
            self.edit_widget.bind("<Down>", self._on_category_arrow)

            # Bind scroll events to cancel editing
            self.tree.bind("<MouseWheel>", self._on_tree_scroll_cancel_edit)
            self.tree.bind("<Button-4>", self._on_tree_scroll_cancel_edit)  # Linux scroll up
            self.tree.bind("<Button-5>", self._on_tree_scroll_cancel_edit)  # Linux scroll down

            # Focus the combobox entry for typing (no auto-open dropdown)
            self.edit_widget.focus_set()
            self.winfo_toplevel().update_idletasks()

            # Select all text and position cursor at end for immediate typing
            self.edit_widget.selection_range(0, tk.END)
            self.edit_widget.icursor(tk.END)

        except Exception as e:
            print(f"Error creating category editor: {e}")
            messagebox.showerror("Error", f"Failed to load categories: {str(e)}")
            self.cancel_inline_edit()

    def _build_grouped_category_cache(self):
        """Build category cache grouped by type (Income, Expense, Balance Sheet)"""
        try:
            if not hasattr(self, 'category_model'):
                self.category_model = Category(self.transaction_manager.db_path)

            categories = self.category_model.get_all_categories()

            # Group categories into 3 main types
            income_cats = []        # Revenue/Income types
            expense_cats = []       # Expense types
            balance_sheet_cats = []  # Assets, Liabilities, Equity

            for cat in categories:
                if not cat or 'name' not in cat:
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

            # Fallback if no categories
            if not self._cached_categories_flat:
                self._cached_categories_flat = ["Uncategorized"]
                self._cached_categories_selectable = ["Uncategorized"]

        except Exception as e:
            print(f"Error building category cache: {e}")
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def _on_category_keypress(self, event):
        """Handle keyboard input for category search/filter"""
        try:
            if not self.edit_widget:
                return

            # Ignore special keys
            if event.keysym in ('Return', 'Escape', 'Up', 'Down', 'Left', 'Right', 'Tab',
                                'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
                return

            # Capture typed text NOW before dropdown can overwrite it
            try:
                typed = self.edit_widget.get()
                cursor_pos = self.edit_widget.index(tk.INSERT)
            except Exception:
                return

            # For BackSpace/Delete, recalculate from widget after keystroke processes
            if event.keysym in ('BackSpace', 'Delete'):
                self.after(10, self._capture_and_filter_categories)
                return

            # Store typed text and schedule filter
            self._last_typed_category_text = typed
            self._last_typed_cursor_pos = cursor_pos
            self.after(10, self._capture_and_filter_categories)

        except Exception as e:
            print(f"Error in category keypress: {e}")

    def _capture_and_filter_categories(self):
        """Capture current typed text then filter"""
        try:
            if not self.edit_widget:
                return
            # Read text directly — for backspace/delete this is the updated value
            self._last_typed_category_text = self.edit_widget.get()
            try:
                self._last_typed_cursor_pos = self.edit_widget.index(tk.INSERT)
            except Exception:
                self._last_typed_cursor_pos = len(self._last_typed_category_text)
            self._filter_categories_by_text()
        except Exception as e:
            print(f"Error in capture and filter: {e}")

    def _filter_categories_by_text(self):
        """Filter categories based on current text in combobox using fuzzy matching"""
        try:
            if not self.edit_widget:
                return

            # Use tracked typed text instead of get() which may return dropdown-highlighted item
            typed_text = getattr(self, '_last_typed_category_text', '').strip().lower()
            cursor_pos = getattr(self, '_last_typed_cursor_pos', None)

            if not typed_text:
                # Reset to full list with headers
                self.edit_widget['values'] = self._cached_categories_flat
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
            matching = [cat for cat, score in scored_matches]

            if matching:
                # Update dropdown values silently (user opens dropdown when they want)
                self.edit_widget['values'] = matching
            else:
                # No matches, show all categories
                self.edit_widget['values'] = self._cached_categories_flat

            # Restore the typed text and cursor position (dropdown may have overwritten it)
            try:
                if self.edit_widget and self.edit_widget.winfo_exists():
                    raw_typed = getattr(self, '_last_typed_category_text', '')
                    self.edit_widget.set(raw_typed)
                    self.edit_widget.icursor(cursor_pos if cursor_pos is not None else len(raw_typed))
            except Exception:
                pass

        except Exception as e:
            print(f"Error filtering categories: {e}")

    def _fuzzy_match_score(self, query: str, target: str) -> int:
        """
        Calculate fuzzy match score between query and target string.
        Higher score = better match.

        Scoring:
        - Exact match: 1000
        - Starts with query: 500 + length bonus
        - Contains query as substring: 300 + position bonus
        - All query chars found in order (fuzzy): 100 + consecutive bonus
        - Word boundary matches get bonus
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
            # Base score for fuzzy match
            base_score = 100
            # Bonus for shorter targets (more precise match)
            length_bonus = max(0, 50 - (len(target) - len(query)))
            return base_score + consecutive_bonus + word_boundary_bonus + length_bonus

        return 0

    def _on_category_arrow(self, event):
        """Handle arrow key navigation in category dropdown"""
        try:
            if not self.edit_widget:
                return

            current = self.edit_widget.get()
            values = list(self.edit_widget['values'])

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
                self.edit_widget.set(values[new_idx])

            return "break"  # Prevent default behavior

        except Exception as e:
            print(f"Error in category arrow navigation: {e}")

    def _on_category_enter(self, event):
        """Handle Enter key in category dropdown"""
        try:
            if not self.edit_widget:
                return

            selected = self.edit_widget.get().strip()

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
                    self.edit_widget.set(best_match)
                else:
                    # No match found, cancel
                    self.cancel_inline_edit()
                    return "break"

            self.finish_inline_edit()
            return "break"

        except Exception as e:
            print(f"Error in category enter: {e}")
            self.cancel_inline_edit()

    def _on_tree_scroll_cancel_edit(self, event):
        """Cancel inline editing when tree is scrolled"""
        try:
            if self.edit_widget is not None:
                self.cancel_inline_edit()
            # Allow the scroll event to propagate
            return None
        except Exception as e:
            print(f"Error canceling edit on scroll: {e}")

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
            print(f"Error creating type editor: {e}")
            self.cancel_inline_edit()

    def _on_category_selected(self, event=None):
        """Handle category selection from dropdown"""
        try:
            if not self.edit_widget:
                return

            selected = self.edit_widget.get().strip()

            # Don't allow selecting header lines
            if selected.startswith("──"):
                # Reset to previous value or empty
                self.edit_widget.set("")
                return

            self.finish_inline_edit()
        except Exception as e:
            print(f"Error handling category selection: {e}")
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
                current_value = values[3] if len(values) > 3 else ""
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
            transaction_id = values[0] if len(values) > 0 else None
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
                print(f"Error updating transaction: {e}")
                messagebox.showerror("Error", f"Failed to update transaction: {str(e)}")
                should_advance = False

        except Exception as e:
            print(f"Unexpected error in finish_inline_edit: {e}")
            should_advance = False
            current_item = None
        finally:
            # Always destroy the edit widget and reset editing state
            self.cancel_inline_edit()
            # Schedule advance to next uncategorized after cleanup
            if should_advance and current_item:
                self.after(80, lambda: self._advance_to_next_uncategorized(current_item))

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
            print(f"Warning: Error clearing category cache: {str(e)}")

    def cancel_inline_edit(self):
        """Cancel inline editing with robust cleanup to prevent recursion and errors"""
        try:
            # Reset continuous categorization mode on cancel
            self._continuous_categorization_mode = False

            # Unbind scroll events from tree first
            if hasattr(self, 'tree') and self.tree is not None:
                try:
                    self.tree.unbind("<MouseWheel>")
                    self.tree.unbind("<Button-4>")
                    self.tree.unbind("<Button-5>")
                except Exception:
                    pass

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
            print(f"Error during inline edit cleanup: {e}")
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
                    category = str(values[3]).strip()
                    if not category or category == "Uncategorized":
                        return item

            return None
        except Exception as e:
            print(f"Error finding next uncategorized: {e}")
            return None

    def _on_tree_down_arrow(self, event):
        """Handle Down Arrow on treeview — jump to next uncategorized and open category editor"""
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
                self.after(50, lambda: self._trigger_category_edit(next_item))
            else:
                self._continuous_categorization_mode = False
                self.status_var.set("No more uncategorized transactions")

            return "break"
        except Exception as e:
            print(f"Error in tree down arrow: {e}")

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

            current_value = values[3] if len(values) > 3 else ""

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
            print(f"Error triggering category edit: {e}")

    def _create_category_editor_no_dropdown(self, current_value, x, y, width, height):
        """Create category editor focused for typing, without auto-opening dropdown"""
        try:
            # Cancel any existing edit
            if self.edit_widget is not None:
                self.cancel_inline_edit()

            # Get categories
            if not hasattr(self, '_cached_categories_grouped') or not self._cached_categories_grouped:
                self._build_grouped_category_cache()

            # Create the combobox widget
            self.edit_widget = ttk.Combobox(
                self.tree,
                values=self._cached_categories_flat,
                state="normal",
                width=max(20, width // 8)
            )

            # Store full category list for search filtering
            self._category_search_list = self._cached_categories_flat.copy()
            self._category_search_text = ""

            # Start empty for typing
            self.edit_widget.set("")

            # Position the widget
            self.edit_widget.place(x=x, y=y, width=width, height=height)

            # Event binding
            self.edit_widget.bind("<<ComboboxSelected>>", self._on_category_selected)
            self.edit_widget.bind("<Return>", self._on_category_enter)
            self.edit_widget.bind("<Escape>", lambda e: self.cancel_inline_edit())
            self.edit_widget.bind("<KeyRelease>", self._on_category_keypress)
            self.edit_widget.bind("<Up>", self._on_category_arrow)
            self.edit_widget.bind("<Down>", self._on_category_arrow)

            # Bind scroll events to cancel editing
            self.tree.bind("<MouseWheel>", self._on_tree_scroll_cancel_edit)
            self.tree.bind("<Button-4>", self._on_tree_scroll_cancel_edit)
            self.tree.bind("<Button-5>", self._on_tree_scroll_cancel_edit)

            # Focus the combobox entry (NO dropdown auto-open)
            self.edit_widget.focus_set()

        except Exception as e:
            print(f"Error creating category editor (no dropdown): {e}")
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
                self.after(50, lambda: self._trigger_category_edit(next_item))
            else:
                self._continuous_categorization_mode = False
                self.status_var.set("All transactions categorized!")
        except Exception as e:
            print(f"Error advancing to next uncategorized: {e}")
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
                    print(f"Error building category cache: {cache_error}")
                    raise ValueError(f"Failed to load categories: {str(cache_error)}")

            # Look up and update category
            category_id = self._category_id_cache.get(new_value)
            if category_id:
                try:
                    # Update in database
                    self.transaction_manager.update_transaction_category(transaction_id, category_id)

                    # Update tree item directly for immediate feedback
                    updated_values = list(values)
                    updated_values[3] = new_value
                    self.tree.item(self.editing_item, values=updated_values)

                    # Provide user feedback
                    self.status_var.set(f"✓ Category updated to '{new_value}'")

                    # === PHASE 4: Check for similar transactions and auto-apply ===
                    self.after(100, lambda: self._check_and_apply_to_similar(transaction_id, category_id, new_value))

                except Exception as update_error:
                    print(f"Error updating category in database: {update_error}")
                    raise ValueError(f"Failed to update category: {str(update_error)}")
            else:
                # Category not found - provide helpful error message
                available = sorted(list(self._category_id_cache.keys()))[:5] if self._category_id_cache else []
                error_msg = f"Category '{new_value}' not found."
                if available:
                    error_msg += f"\n\nAvailable categories:\n" + "\n".join(f"• {cat}" for cat in available)
                    if len(self._category_id_cache) > 5:
                        error_msg += f"\n... and {len(self._category_id_cache) - 5} more"
                raise ValueError(error_msg)

        except Exception as e:
            # Clear cache on error to force refresh next time
            if hasattr(self, '_category_id_cache'):
                self._category_id_cache = None
            raise e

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
                    # Get all uncategorized transactions
                    transactions = self.transaction_manager.get_transactions()
                    uncategorized_ids = [t['id'] for t in transactions
                                         if (not t.get('category_id') or t.get('category_id') == 1)
                                         and t['id'] != transaction_id]

                    if uncategorized_ids:
                        # Quick scan for this specific transaction
                        groups, stats = manager.scan_for_similar_groups([transaction_id] + uncategorized_ids[:100])
                        return (groups, stats)
                    return ([], {})

                def on_similar_found(result):
                    """Handle found similar transactions"""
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
                                    message=f"✓ Category '{category_name}' applied to {applied_count} similar transaction(s)!",
                                    action_text="Review",
                                    action_callback=lambda cname=category_name, g=first_group: self._show_applied_transactions(
                                        g, cname),
                                    style="success",
                                    duration=7000
                                )

                                # Refresh transaction list to show updated categories
                                self.after(500, self.load_transactions)

                # Run similarity check in background
                run_in_background(
                    task=find_similar_task,
                    on_success=on_similar_found,
                    on_error=lambda e: print(f"Error finding similar transactions: {e}"),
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
                        message=f"✓ Category '{category_name}' applied to {applied_count} similar transaction(s)!",
                        action_text="Undo",
                        action_callback=lambda: self._undo_category_application(group, transaction_id),
                        style="success",
                        duration=7000
                    )

                    # Refresh transaction list
                    self.after(500, self.load_transactions)

        except Exception as e:
            print(f"Error in _check_and_apply_to_similar: {e}")
            import traceback
            traceback.print_exc()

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

            # Populate rows
            for t in transactions:
                tid = t.get('id', '')
                raw_date = t.get('date', '')
                date_str = raw_date
                if raw_date:
                    try:
                        from datetime import datetime as dt
                        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
                            try:
                                parsed = dt.strptime(
                                    str(raw_date).split(' ')[0] if ' ' in str(raw_date) else str(raw_date), fmt)
                                from model.application_settings import SettingsManager
                                date_str = parsed.strftime(SettingsManager().get_date_format())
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
                    self.after(500, self.load_transactions)

                except Exception as e:
                    print(f"Error removing transactions: {e}")

            remove_btn = ttk.Button(btn_frame, text="Remove Selected", command=remove_selected, bootstyle="danger-outline", width=16)
            remove_btn.pack(side="left")

            close_btn = ttk.Button(btn_frame, text="Close", command=dialog.destroy, width=10)
            close_btn.pack(side="right")

        except Exception as e:
            print(f"Error showing applied transactions: {e}")
            import traceback
            traceback.print_exc()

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
                    message=f"↶ Undone: {undo_count} transaction(s) reset to uncategorized",
                    style="info",
                    duration=5000
                )

                # Refresh transaction list
                self.after(500, self.load_transactions)

        except Exception as e:
            print(f"Error undoing category application: {e}")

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
            self.status_var.set(f"✓ Type updated to '{new_value}'")

        except Exception as e:
            print(f"Error updating transaction type: {e}")
            raise ValueError(f"Failed to update type: {str(e)}")

    def _update_summary_if_needed(self):
        """Update summary only if necessary for performance"""
        try:
            # Only update summary if we're not in the middle of bulk operations
            if not hasattr(self, '_bulk_update_mode') or not self._bulk_update_mode:
                self.update_summary()
        except Exception as e:
            print(f"Warning: Error updating summary: {str(e)}")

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

        transaction_id = values[0]  # ID now in column 0
        transaction_type = values[2]  # Type column (key field for rules)
        category = values[3]   # Category column
        description = values[4]  # Description column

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
                self.category_model = Category(self.transaction_manager.db_path)

            categories = self.category_model.get_all_categories()
            category_names = [f"{cat['name']} ({cat['type']})" for cat in categories]
            category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load categories: {str(e)}")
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

        # Match field — description only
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
                    rule_dialog.destroy()

                    # Ask if user wants to apply the rule now
                    if messagebox.askyesno(
                            "Apply Rule", "Would you like to apply this rule to existing transactions now?"):
                        self.apply_single_rule(rule_id, rules_engine)
                else:
                    messagebox.showerror("Error", "Failed to create rule")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to create rule: {str(e)}")

        ttk.Button(button_frame, text="💾 Save Rule", command=save_rule,
                   bootstyle=SUCCESS).pack(side="right", padx=(10, 0))
        ttk.Button(button_frame, text="❌ Cancel", command=rule_dialog.destroy,
                   bootstyle=SECONDARY).pack(side="right")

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
            messagebox.showerror("Error", f"Failed to apply rule: {str(e)}")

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
            messagebox.showerror("Error", f"Failed to apply rules: {str(e)}")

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
            messagebox.showerror("Error", f"Rules management feature not available: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open rules management: {str(e)}")

    def return_to_company(self):
        """Return to company view from rules management"""
        main_app = self.parent
        company_key = f"company_{self.company_name}"
        if company_key in main_app.screens:
            main_app.show_screen(company_key)

    def edit_transaction(self):
        """Show dialog to edit the selected transaction"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to edit")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        transaction_id = self.tree.item(selected[0], "values")[0]

        # Get transaction details
        transaction = None
        try:
            # Get transactions from manager
            transactions = self.transaction_manager.get_transactions()

            # Find the selected transaction
            for t in transactions:
                if str(t['id']) == str(transaction_id):
                    transaction = t
                    break

            if not transaction:
                messagebox.showerror("Error", f"Transaction with ID {transaction_id} not found")
                return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get transaction details: {str(e)}")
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
                self.status_var.set(f"✅ Updated transaction {updated_id} ({data['type']})")

        except ImportError:
            # Fallback to original dialog if import fails
            self._edit_transaction_fallback(transaction)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open edit transaction dialog: {str(e)}")

    def _edit_transaction_fallback(self, transaction):
        """Fallback edit transaction dialog (original implementation)"""
        # Extract transaction ID for updates
        transaction_id = transaction.get('id')

        # Create a new toplevel window
        edit_window = tk.Toplevel(self)
        edit_window.title("Edit Transaction")
        edit_window.geometry("500x450")
        edit_window.transient(self)  # Set to be on top of the main window
        edit_window.grab_set()  # Modal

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
        category_model = Category(self.transaction_manager.db_path)
        categories = category_model.get_all_categories()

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
        account_model = Account(self.transaction_manager.db_path)
        accounts = account_model.get_all_accounts()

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
                edit_window.destroy()
                self.load_transactions()
                self.update_summary()

                self.status_var.set(f"Updated transaction {transaction_id}")

            except Exception as e:
                error_var.set(f"Error: {str(e)}")

        save_button = ttk.Button(button_frame, text="Save", command=save_transaction, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))

        cancel_button = ttk.Button(button_frame, text="Cancel", command=edit_window.destroy, bootstyle=DANGER)
        cancel_button.pack(side="left")

        # Configure grid column weights
        frame.columnconfigure(1, weight=1)

        # Set focus to description field
        desc_entry.focus_set()

    def delete_transaction(self):
        """Delete the selected transaction"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to delete")
            return

        # Get transaction ID and description (ID now in column 0, description in column 4)
        transaction_id = self.tree.item(selected[0], "values")[0]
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
            messagebox.showerror("Error", f"Failed to delete transaction: {str(e)}")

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
            messagebox.showerror("Error", f"Failed to select all transactions: {str(e)}")

    def delete_selected_transactions(self):
        """Delete all transactions that are marked as selected (checked)"""
        try:
            # Get all selected transactions from treeview
            selected_transactions = []
            selected_items = self.tree.selection()

            for item in selected_items:
                values = self.tree.item(item, "values")
                if len(values) > 4:
                    transaction_id = values[0]  # ID now in column 0
                    description = values[4]  # Description now in column 4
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

            from model.application_settings import SettingsManager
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
                    print(f"Failed to delete transaction {transaction_id}: {e}")
                    failed_count += 1

            # Refresh transaction list
            self.load_transactions()
            self.update_summary()

            # === PHASE 4: Enhanced toast notification for deletion ===
            if failed_count == 0:
                self.status_var.set(f"Successfully deleted {deleted_count} transactions")
                self.show_toast(
                    message=f"🗑️ Successfully deleted {deleted_count} transaction{'s' if deleted_count != 1 else ''}",
                    style="success",
                    duration=4000
                )
            else:
                self.status_var.set(f"Deleted {deleted_count} transactions, {failed_count} failed")
                self.show_toast(
                    message=f"⚠️ Deleted {deleted_count} transaction{'s' if deleted_count != 1 else ''}, {failed_count} failed",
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
                message=f"❌ Failed to delete transactions: {str(e)[:80]}",
                style="danger",
                duration=5000,
                add_to_panel=True
            )
            messagebox.showerror("Error", f"Failed to delete selected transactions: {str(e)}")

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
            messagebox.showerror(
                "Error",
                f"Failed to open share screen: {str(e)}"
            )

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

            # Show progress dialog
            progress_window = tk.Toplevel(self)
            progress_window.title("Exporting Company Data")
            progress_window.geometry("400x150")
            progress_window.transient(self)
            progress_window.grab_set()

            # Center the window
            progress_window.geometry("+%d+%d" % (
                self.winfo_rootx() + 50,
                self.winfo_rooty() + 50
            ))

            progress_label = ttk.Label(progress_window, text="Exporting company data...", font=("TkDefaultFont", 10))
            progress_label.pack(pady=20)

            progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
            progress_bar.pack(pady=10, padx=20, fill="x")
            progress_bar.start()

            # Update display
            progress_window.update()

            # Perform export
            exporter = CompanyExportImport(self.transaction_manager.db_path)
            result = exporter.export_company(export_path)

            progress_bar.stop()
            progress_window.destroy()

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
            messagebox.showerror("Export Error", f"An error occurred during export:\n{str(e)}")

    def show_context_menu(self, event):
        """Show the context menu on right-click"""
        # Select the item under the cursor
        item = self.tree.identify_row(event.y)
        if item:
            # Select the item
            self.tree.selection_set(item)
            # Show the context menu
            self.context_menu.post(event.x_root, event.y_root)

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
        transaction_id = values[0]  # ID is now in the first column (index 0)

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
        """Sort transactions alphabetically by description"""
        # Reload transactions with different sort order
        self.load_transactions()
        self.status_var.set("Transactions sorted by date")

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
        transaction_id = self.tree.item(selected[0], "values")[0]

        try:
            # Mark as reconciled
            self.transaction_manager.mark_as_reconciled(transaction_id, 1)

            # Refresh transaction list
            self.load_transactions()

            # Show success message
            self.status_var.set(f"Marked transaction {transaction_id} as reconciled")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to mark transaction as reconciled: {str(e)}")

    def mark_as_unreconciled(self):
        """Mark the selected transaction as unreconciled"""
        # Get selected item
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a transaction to mark as unreconciled")
            return

        # Get transaction ID (now in column 0 after removing checkbox)
        transaction_id = self.tree.item(selected[0], "values")[0]

        try:
            # Mark as unreconciled
            self.transaction_manager.mark_as_reconciled(transaction_id, 0)

            # Refresh transaction list
            self.load_transactions()

            # Show success message
            self.status_var.set(f"Marked transaction {transaction_id} as unreconciled")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to mark transaction as unreconciled: {str(e)}")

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
            messagebox.showerror(
                "Error",
                f"Failed to open account management screen: {str(e)}"
            )

    def refresh_account_switcher(self):
        """Refresh the account switcher dropdown with current accounts"""
        try:
            from model.account import Account
            account_model = Account(self.transaction_manager.db_path)
            accounts = account_model.get_all_accounts()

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
            print(f"Error refreshing account switcher: {e}")

    def return_to_company(self):
        """Return to company view"""
        # Get the main application container
        main_app = self.parent

        # Refresh account switcher in case accounts were added/deleted
        self.refresh_account_switcher()

        # Refresh transactions to reflect any changes
        self.load_transactions()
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
            messagebox.showerror(
                "Error",
                f"Failed to open category management screen: {str(e)}"
            )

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
            messagebox.showerror(
                "Error",
                f"Failed to open account dashboard: {str(e)}"
            )

    def open_journal_entry(self):
        """Open the journal entry screen"""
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
            messagebox.showerror(
                "Error",
                f"Failed to open journal entry screen: {str(e)}"
            )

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

        if period == "today":
            # Set date range to today
            date_str = today.strftime("%Y-%m-%d")
            self.from_date_var.set(date_str)
            self.to_date_var.set(date_str)

        elif period == "week":
            # Set date range to this week (Monday to Sunday)
            start_of_week = today - datetime.timedelta(days=today.weekday())
            end_of_week = start_of_week + datetime.timedelta(days=6)
            self.from_date_var.set(start_of_week.strftime("%Y-%m-%d"))
            self.to_date_var.set(end_of_week.strftime("%Y-%m-%d"))

        elif period == "month":
            # Set date range to this month
            start_of_month = today.replace(day=1)
            # Get last day of month
            if today.month == 12:
                end_of_month = today.replace(day=31)
            else:
                end_of_month = today.replace(month=today.month + 1, day=1) - datetime.timedelta(days=1)
            self.from_date_var.set(start_of_month.strftime("%Y-%m-%d"))
            self.to_date_var.set(end_of_month.strftime("%Y-%m-%d"))

        # Apply the filter
        self.filter_transactions()

    def add_column_separators(self):
        """Add visual separators between columns in the treeview by styling"""
        # Use ttk styling to create a more defined look for the treeview
        style = ttk.Style()

        # Configure the Modern Treeview to have better grid lines and spacing
        style.configure("Modern.Treeview",
                        rowheight=28,  # Increased row height for better readability
                        fieldbackground="white",
                        borderwidth=1,
                        relief="solid",
                        font=("TkDefaultFont", 9))

        # Configure the heading style with modern borders and colors
        style.configure("Modern.Treeview.Heading",
                        font=("TkDefaultFont", 10, "bold"),
                        borderwidth=1,
                        relief="solid",
                        background="#f8f9fa",
                        foreground="#495057")

        # Configure selection colors
        style.map("Modern.Treeview",
                  background=[("selected", "#e3f2fd")],
                  foreground=[("selected", "#1976d2")])

        # Enable the built-in display of grid lines in the treeview
        self.tree["show"] = "headings"  # Only show column headings, not tree indicators

    def open_reconciliation(self):
        """Open the bank reconciliation screen"""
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
        """Return to the company view from other screens"""
        main_app = self.parent
        company_key = f"company_{self.company_name}"
        main_app.show_screen(company_key)

    def refresh_transactions_after_import(self):
        """Refresh transactions view after import completion - Enhanced"""
        try:
            print("Refreshing transactions after import...")  # Debug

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

            print("Transactions refresh completed")  # Debug

        except Exception as e:
            print(f"Error refreshing transactions after import: {str(e)}")
            import traceback
            traceback.print_exc()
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
            self.tree.heading("id", text="🆔 ID", anchor="center")
            self.tree.heading("date", text="📅 Date ↕", anchor="center", command=lambda: self.sort_column("date"))
            self.tree.heading("type", text="🔄 Type", anchor="center")
            self.tree.heading("category", text="📂 Category", anchor="w")
            self.tree.heading("description", text="📝 Notes ↕", anchor="w",
                              command=lambda: self.sort_column("description"))
            self.tree.heading("income", text="💰 Income ↕", anchor="e", command=lambda: self.sort_column("income"))
            self.tree.heading("expense", text="💸 Expense ↕", anchor="e", command=lambda: self.sort_column("expense"))
            self.tree.heading("balance", text="💳 Balance ↕", anchor="e", command=lambda: self.sort_column("balance"))

        except Exception as e:
            print(f"Error reconfiguring tree columns: {e}")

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
            messagebox.showerror(
                "Error",
                f"Failed to open import screen: {str(e)}"
            )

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
            messagebox.showerror(
                "Error",
                f"Failed to open invoice dashboard: {str(e)}"
            )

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
            messagebox.showerror(
                "Error",
                f"Failed to open reports screen: {str(e)}"
            )

    def setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts for the application"""
        # Bind keyboard shortcuts
        self.bind_all("<Control-n>", lambda e: self.add_transaction())
        self.bind_all("<Control-s>", lambda e: self.save_current_changes())
        self.bind_all("<Control-f>", lambda e: self.toggle_search_panel())
        self.bind_all("<Control-e>", lambda e: self.export_company())
        self.bind_all("<F1>", lambda e: self.show_context_help())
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
        self.bind_all("<Delete>", lambda e: self.delete_transaction())

    def save_current_changes(self):
        """Save any pending changes"""
        # This would save any unsaved changes
        self.status_var.set("Changes saved")

    def show_context_help(self):
        """Show context-sensitive help"""
        HelpDialog.show_context_help("transactions", {
            "title": "Transaction Management Help",
            "content": """
You are currently in the Transaction Management view.

Here you can:
• Add new transactions with Ctrl+N or the Add button
• Edit transactions by double-clicking or using Ctrl+U
• Delete transactions with Delete key or Ctrl+D
• Search transactions with Ctrl+F
• Filter by date, account, category, or type

Quick Tips:
• Use the search panel to find specific transactions
• Double-click on any transaction to edit it
• Right-click for additional options
• Use keyboard shortcuts for faster navigation
            """,
            "shortcuts": [
                "Ctrl+N: Add transaction",
                "Ctrl+F: Search transactions",
                "Ctrl+D: Delete transaction",
                "F5: Refresh data"
            ]
        })

    def refresh_data(self):
        """Refresh all data"""
        self.load_transactions()
        self.update_summary()
        self.status_var.set("Data refreshed")

        # === PHASE 4: Toast for refresh ===
        self.show_toast(
            message="🔄 Data refreshed successfully",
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

    def show_help_menu(self):
        """Show the main help menu"""
        try:
            HelpMenuManager.show_help_menu()
        except ImportError:
            messagebox.showerror(
                "Error",
                "The help system is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to open help menu: {str(e)}"
            )

    def start_guided_tour(self):
        """Start the guided tour for new users"""
        tour = GuidedTour(self)
        tour.start_tour()
