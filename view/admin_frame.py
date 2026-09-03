from utils.admin_icons import get_icon_manager
from utils.responsive_utils import ResponsiveFrame
from utils.db_utils import get_db_connection
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext, simpledialog
import shutil
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from model.application_settings import SettingsManager
from utils.tooltip_utils import add_tooltip
from utils.theme_manager import is_dark_theme, get_theme_colors
from utils.dialog_utils import create_modal_dialog
from view.processing_dialog import ProcessingDialog
from view.admin.overview_mixin import OverviewMixin
from view.admin.user_mixin import UserManagementMixin
from view.admin.company_mixin import CompanyManagementMixin
from view.admin.backup_mixin import BackupMixin
from view.admin.help_mixin import HelpMixin
from view.admin.settings_mixin import SettingsMixin
from view.admin.audit_mixin import SecurityAuditMixin
import logging
logger = logging.getLogger(__name__)

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class AdminFrame(OverviewMixin, UserManagementMixin, CompanyManagementMixin, SettingsMixin, BackupMixin, HelpMixin, SecurityAuditMixin, ResponsiveFrame):
    """Redesigned Admin Dashboard - User-friendly interface for non-technical users"""

    def __init__(self, parent, username, logout_callback, db=None, main_app=None):
        super().__init__(parent)
        self.parent = parent
        self.username = username
        self.logout_callback = logout_callback
        self.title = "System Administration"

        # Store reference to main app for company navigation
        self.main_app = main_app

        # Get database instance
        if db is None:
            from model.database import Database
            self.db = Database()
        else:
            self.db = db

        # Initialize company registry
        from model.company_registry import CompanyRegistry
        self.company_registry = CompanyRegistry(self.db.users_db)

        # Initialize UI state
        self.current_section = None  # Start with None to force initial load
        self.pending_tasks = []
        self._activity_refresh_id = None

        # Initialize settings variables early to prevent attribute errors
        self.initialize_settings_variables()

        self.create_modern_interface()

        # Initialize category system
        self.initialize_category_system()

        # Show loading state and load data
        self._loading_label = ttk.Label(self, text="Loading...", font=("TkDefaultFont", 10), bootstyle="secondary")
        self._loading_label.place(relx=0.5, rely=0.5, anchor="center")
        self.after_idle(self._load_and_show)

    def destroy(self):
        """Cancel pending timers before destroying widget"""
        if self._activity_refresh_id:
            self.after_cancel(self._activity_refresh_id)
            self._activity_refresh_id = None
        super().destroy()

    def _load_and_show(self):
        """Load initial data and remove loading indicator"""
        self.load_initial_data()
        self.show_section("overview")
        try:
            self._loading_label.destroy()
        except Exception:
            pass

    def initialize_category_system(self):
        """Initialize the company category system"""
        try:
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)
            # This will create the table if it doesn't exist
            category_model.get_all_categories()
        except Exception as e:
            logger.error(f"Error initializing category system: {e}")

    def initialize_settings_variables(self):
        """Initialize all settings variables to prevent attribute errors"""
        import tkinter as tk

        # Dirty-tracking flag: True when settings have been changed but not saved
        self._settings_dirty = False

        # General settings
        self.autosave_var = tk.StringVar(value="5 minutes")
        self.retention_var = tk.StringVar(value="30 days")
        self.currency_var = tk.StringVar(value="NZD")
        self.date_format_var = tk.StringVar(value="DD/MM/YYYY")
        self.auto_save_var = tk.BooleanVar(value=True)
        self.confirm_delete_var = tk.BooleanVar(value=True)
        self.show_tooltips_var = tk.BooleanVar(value=True)

        # Display settings
        self.theme_var = tk.StringVar(value="litera")
        self.font_size_var = tk.StringVar(value="10")
        self.font_family_var = tk.StringVar(value="TkDefaultFont")
        self.display_tooltips_var = tk.BooleanVar(value=True)
        self.show_status_bar_var = tk.BooleanVar(value=True)
        self.animated_transitions_var = tk.BooleanVar(value=True)
        self.button_style_var = tk.StringVar(value="icon_text")

        # Security settings
        self.session_timeout_var = tk.StringVar(value="30 minutes")
        self.password_complexity_var = tk.StringVar(value="Medium")
        self.enable_2fa = tk.BooleanVar(value=False)

        # Backup settings
        self.backup_auto_enabled_var = tk.BooleanVar(value=True)
        self.backup_frequency_var = tk.StringVar(value="Daily")
        self.backup_retention_var = tk.StringVar(value="30 days")
        self.backup_location_var = tk.StringVar(value=os.path.join(".", "backups"))

        # Database settings
        self.auto_optimize_var = tk.BooleanVar(value=True)
        self.auto_vacuum_var = tk.BooleanVar(value=True)

        # Performance settings
        self.cache_size_var = tk.StringVar(value="100 MB")
        self.memory_limit_var = tk.StringVar(value="512 MB")
        self.lazy_loading_var = tk.BooleanVar(value=True)
        self.compression_var = tk.BooleanVar(value=True)
        self.parallel_processing_var = tk.BooleanVar(value=True)

        # Advanced settings
        self.debug_mode = tk.BooleanVar(value=False)
        self.performance_monitoring = tk.BooleanVar(value=True)
        self.auto_updates = tk.BooleanVar(value=True)
        self.deleted_account_recovery = tk.BooleanVar(value=True)
        self.show_tips = tk.BooleanVar(value=True)
        self.require_strong_passwords = tk.BooleanVar(value=True)

        # Cloud settings (initialized here, loaded separately via load_cloud_settings)
        self.cloud_provider_var = tk.StringVar(value="none")
        self.dropbox_key_var = tk.StringVar(value="")
        self.dropbox_secret_var = tk.StringVar(value="")
        self.dropbox_token_var = tk.StringVar(value="")
        self.google_client_id_var = tk.StringVar(value="")
        self.google_client_secret_var = tk.StringVar(value="")
        self.google_creds_var = tk.StringVar(value="")
        self.onedrive_client_id_var = tk.StringVar(value="")
        self.onedrive_client_secret_var = tk.StringVar(value="")
        self.aws_access_key_var = tk.StringVar(value="")
        self.aws_secret_key_var = tk.StringVar(value="")
        self.aws_bucket_var = tk.StringVar(value="")
        self.aws_region_var = tk.StringVar(value="us-east-1")

    def _is_widget_valid(self, widget_name):
        """
        Check if a widget attribute exists and is still valid (not destroyed).

        Args:
            widget_name: String name of the widget attribute (e.g., 'company_frame')

        Returns:
            bool: True if widget exists and is valid, False otherwise
        """
        if not hasattr(self, widget_name):
            return False
        widget = getattr(self, widget_name)
        if widget is None:
            return False
        try:
            return widget.winfo_exists()
        except Exception:
            return False

    def _ensure_section_initialized(self, section_name, widget_name):
        """
        Ensure a section's widget is properly initialized.
        If the widget is invalid and we're supposed to be in that section,
        reinitialize the section.

        Args:
            section_name: The section ID (e.g., 'companies', 'users', 'overview')
            widget_name: The widget attribute name to check (e.g., 'company_frame')

        Returns:
            bool: True if widget is now valid, False if cannot initialize
        """
        if self._is_widget_valid(widget_name):
            return True

        # If we're in the correct section but widget is invalid, reinitialize
        if self.current_section == section_name:
            try:
                if section_name == "companies":
                    self.create_company_management()
                elif section_name == "users":
                    self.create_user_management()
                elif section_name == "overview":
                    self.create_dashboard_overview()
                return self._is_widget_valid(widget_name)
            except Exception as e:
                logger.error(f"Error reinitializing {section_name} section: {e}")
                return False

        return False

    def create_modern_interface(self):
        """Create the main admin interface with modern, professional design"""
        # Configure main window style
        self.configure_styles()

        # Main container with responsive layout
        main_container = ttk.Frame(self, padding=0)
        main_container.pack(fill="both", expand=True)

        # Configure advanced grid layout for full responsiveness
        main_container.grid_columnconfigure(0, minsize=280, weight=0)  # Sidebar fixed width
        main_container.grid_columnconfigure(1, weight=1)  # Content area expands
        main_container.grid_rowconfigure(0, weight=1)

        # Create modern sidebar navigation
        self.create_modern_sidebar(main_container)

        # Create main content area with header
        self.create_modern_content_area(main_container)

        # Show overview section by default
        self.show_section("overview")

        # Set up periodic activity refresh (every 30 seconds)
        self.schedule_activity_refresh()

        # Load saved settings
        self.load_saved_settings()

    def load_admin_logo(self, parent_frame):
        """Load and display the application logo in admin panel"""
        try:
            # Import Pillow for image resizing
            from PIL import Image, ImageTk
            PIL_AVAILABLE = True
        except ImportError:
            PIL_AVAILABLE = False

        try:
            # Import resource path utility
            from utils.app_initialization import get_resource_path
        except ImportError:
            def get_resource_path(relative_path):
                return os.path.join(os.path.abspath("."), relative_path)

        # Logo size for admin panel
        ADMIN_LOGO_SIZE = (60, 60)

        # Use the resource path function to get the correct path
        logo_path = get_resource_path(os.path.join("resources", "logo.png"))

        if os.path.exists(logo_path):
            try:
                if PIL_AVAILABLE:
                    # Open and resize the image with Pillow
                    original = Image.open(logo_path)
                    resized = original.resize(ADMIN_LOGO_SIZE, Image.LANCZOS)
                    logo_img = ImageTk.PhotoImage(resized)
                else:
                    # Use the original size if Pillow is not available
                    logo_img = tk.PhotoImage(file=logo_path)

                logo_label = ttk.Label(parent_frame, image=logo_img,
                                       style="SidebarLabel.TLabel")
                logo_label.image = logo_img  # Keep a reference to prevent garbage collection
                logo_label.pack(pady=(0, 10))

            except Exception as e:
                logger.debug(f"Could not load image: {logo_path}")
                # Fallback: show app name as text label
                fallback = ttk.Label(parent_frame, text="Cashbook", font=("TkDefaultFont", 14, "bold"))
                fallback.pack(pady=(0, 10))
        else:
            # Try alternative paths
            alt_paths = [
                os.path.join("resources", "logo.png"),
                "logo.png",
                os.path.join("..", "resources", "logo.png")
            ]
            for alt_path in alt_paths:
                if os.path.exists(alt_path):
                    try:
                        if PIL_AVAILABLE:
                            original = Image.open(alt_path)
                            resized = original.resize(ADMIN_LOGO_SIZE, Image.LANCZOS)
                            logo_img = ImageTk.PhotoImage(resized)
                        else:
                            logo_img = tk.PhotoImage(file=alt_path)

                        logo_label = ttk.Label(parent_frame, image=logo_img)
                        logo_label.image = logo_img
                        logo_label.pack(pady=(0, 10))
                        return
                    except Exception as e:
                        logger.debug(f"Could not load image: {alt_path}")
                        continue
            # All paths failed — show text fallback
            fallback = ttk.Label(parent_frame, text="Cashbook", font=("TkDefaultFont", 14, "bold"))
            fallback.pack(pady=(0, 10))

    def get_company_currency(self, company_name):
        """Get the currency for a specific company"""
        try:
            # Convert company name to database filename
            db_filename = f"{company_name.lower().replace(' ', '_')}.db"

            if not os.path.exists(db_filename):
                return "NZD"  # Default fallback

            # Get currency using currency manager
            from model.currency_manager import currency_service
            currency_code = currency_service.get_company_currency(db_filename)

            # Get currency symbol
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()
            currency = currency_manager.get_currency_by_code(currency_code)

            if currency:
                return f"{currency_code} ({currency['symbol']})"
            else:
                return currency_code

        except Exception as e:
            logger.error(f"Error getting currency for {company_name}: {e}")
            return "NZD"

    def _is_dark_theme(self):
        """Check if the current ttkbootstrap theme is a dark theme"""
        return is_dark_theme()

    def _get_theme_colors(self):
        """Get theme-aware colors for the admin interface"""
        return get_theme_colors()

    def configure_styles(self):
        """Configure professional styles for the admin interface (theme-aware)"""
        style = ttk.Style()
        colors = self._get_theme_colors()

        # Modern sidebar style
        style.configure("Sidebar.TFrame",
                        background=colors['surface'],
                        relief="flat",
                        borderwidth=0)

        # Modern card style
        style.configure("AdminCard.TFrame",
                        background=colors['card'],
                        relief="solid",
                        borderwidth=1,
                        bordercolor=colors['border'],
                        padding=10)

        # Card frame style for better visibility
        style.configure("Card.TFrame",
                        background=colors['card'],
                        relief="solid",
                        borderwidth=1,
                        bordercolor=colors['border'],
                        padding=10)

        # Navigation button styles
        style.configure("NavButton.TButton",
                        background=colors['surface'],
                        foreground=colors['text_secondary'],
                        borderwidth=0,
                        focuscolor="none",
                        padding=(15, 12),
                        anchor="w")

        style.map("NavButton.TButton",
                  background=[('active', colors['primary']),
                              ('pressed', colors['primary'])],
                  foreground=[('active', 'white'),
                              ('pressed', 'white')])

        # Active nav button style
        style.configure("ActiveNav.TButton",
                        background=colors['primary'],
                        foreground="white",
                        borderwidth=0,
                        focuscolor="none",
                        padding=(15, 12),
                        anchor="w")

        # Professional button styles
        style.configure("Professional.TButton",
                        padding=(12, 8),
                        font=("TkDefaultFont", 9))

        # Header label style — no explicit background, inherits from parent
        style.configure("Header.TLabel",
                        font=("TkDefaultFont", 16, "bold"),
                        foreground=colors['text'])

        # Subtitle label style — no explicit background, inherits from parent
        style.configure("Subtitle.TLabel",
                        font=("TkDefaultFont", 10),
                        foreground=colors['text_muted'])

        # Sidebar label styles — match sidebar background
        style.configure("SidebarLabel.TLabel",
                        background=colors['card'],
                        foreground=colors['text_secondary'])
        style.configure("SidebarValue.TLabel",
                        background=colors['card'],
                        foreground=colors['text'])

    def create_modern_sidebar(self, parent):
        """Create modern sidebar with professional navigation"""
        # Sidebar frame with professional styling
        sidebar = ttk.Frame(parent, style="Sidebar.TFrame", padding=0)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        sidebar.grid_rowconfigure(1, weight=1)  # Make nav section expandable

        # App branding section with gradient effect
        brand_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=20)
        brand_frame.pack(fill="x", pady=(0, 2))

        # Load and display logo
        self.load_admin_logo(brand_frame)

        # App title with professional styling
        app_title = ttk.Label(brand_frame, text="Cashbook Admin",
                              font=("TkDefaultFont", 18, "bold"),
                              foreground="#27AE60",
                              style="SidebarLabel.TLabel")
        app_title.pack()

        # User welcome with better styling
        colors = self._get_theme_colors()
        welcome_label = ttk.Label(brand_frame, text=f"Welcome back, {self.username}",
                                  font=("TkDefaultFont", 11),
                                  foreground=colors['text_muted'],
                                  style="SidebarLabel.TLabel")
        welcome_label.pack(pady=(8, 0))

        # Current date with professional formatting
        current_date = datetime.now().strftime("%B %d, %Y")
        date_label = ttk.Label(brand_frame, text=current_date,
                               font=("TkDefaultFont", 9),
                               foreground=colors['text_muted'],
                               style="SidebarLabel.TLabel")
        date_label.pack(pady=(4, 0))

        # Navigation menu with professional styling
        nav_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=10)
        nav_frame.pack(fill="both", expand=True, pady=(0, 2))

        # Navigation header
        nav_header = ttk.Label(nav_frame, text="NAVIGATION",
                               font=("TkDefaultFont", 9, "bold"),
                               style="SidebarLabel.TLabel")
        nav_header.pack(anchor="w", pady=(0, 15))

        # Main navigation sections with text-based icons (cross-platform)
        self.nav_buttons = {}
        self.icon_manager = get_icon_manager()

        # Dashboard Overview
        self.create_nav_button(nav_frame,
                               "  Dashboard",
                               "overview", "System overview and quick actions",
                               icon_name='dashboard')

        # User Management
        self.create_nav_button(nav_frame,
                               "  User Management",
                               "users", "Manage user accounts and permissions",
                               icon_name='users')

        # Company Management
        self.create_nav_button(nav_frame,
                               "  Company Management",
                               "companies", "Create and manage company databases",
                               icon_name='company')

        # Company List
        self.create_nav_button(nav_frame,
                               "  Company List",
                               "company_list", "View all companies in a simple list",
                               icon_name='company')

        # System Settings
        self.create_nav_button(nav_frame,
                               "  System Settings",
                               "settings", "Configure system preferences",
                               icon_name='settings')

        # Data & Backup
        self.create_nav_button(nav_frame,
                               "  Data & Backup",
                               "backup", "Data backup and maintenance",
                               icon_name='backup')

        # Help & Support
        self.create_nav_button(nav_frame,
                               "  Help & Support",
                               "help", "Documentation and support",
                               icon_name='help')

        # Quick stats section with professional styling
        stats_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=15)
        stats_frame.pack(fill="x", pady=(0, 2))

        stats_header = ttk.Label(stats_frame, text="SYSTEM STATUS",
                                 font=("TkDefaultFont", 9, "bold"),
                                 style="SidebarLabel.TLabel")
        stats_header.pack(anchor="w", pady=(0, 10))

        # Stats with better formatting
        stats_container = ttk.Frame(stats_frame)
        stats_container.pack(fill="x")

        # User count row
        users_row = ttk.Frame(stats_container)
        users_row.pack(fill="x", pady=3)
        ttk.Label(users_row, text="Users", font=("TkDefaultFont", 9),
                  style="SidebarLabel.TLabel").pack(side="left")
        self.stats_users = ttk.Label(users_row, text="...",
                                     font=("TkDefaultFont", 10, "bold"),
                                     style="SidebarValue.TLabel")
        self.stats_users.pack(side="right")

        # Company count row
        companies_row = ttk.Frame(stats_container)
        companies_row.pack(fill="x", pady=3)
        ttk.Label(companies_row, text="Companies", font=("TkDefaultFont", 9),
                  style="SidebarLabel.TLabel").pack(side="left")
        self.stats_companies = ttk.Label(companies_row, text="...",
                                         font=("TkDefaultFont", 10, "bold"),
                                         style="SidebarValue.TLabel")
        self.stats_companies.pack(side="right")

        # Status row with green dot
        status_row = ttk.Frame(stats_container)
        status_row.pack(fill="x", pady=3)
        ttk.Label(status_row, text="Status", font=("TkDefaultFont", 9),
                  style="SidebarLabel.TLabel").pack(side="left")
        import tkinter as _tk
        _sidebar_bg = self._get_theme_colors().get('card', '#ffffff')
        status_dot = _tk.Canvas(status_row, width=10, height=10, highlightthickness=0,
                                bg=_sidebar_bg)
        status_dot.pack(side="right", padx=(0, 4))
        status_dot.create_oval(1, 1, 9, 9, fill="#28a745", outline="#28a745")
        self.stats_status = ttk.Label(status_row, text="Online",
                                      font=("TkDefaultFont", 10, "bold"),
                                      foreground="#28a745",
                                      style="SidebarValue.TLabel")
        self.stats_status.pack(side="right")

        # Footer actions with professional styling
        footer_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=15)
        footer_frame.pack(side="bottom", fill="x")

        # Logout button with professional styling
        logout_btn = ttk.Button(footer_frame,
                                text="Logout",
                                command=self.confirm_logout,
                                bootstyle="danger-outline",
                                style="Professional.TButton")
        logout_btn.pack(fill="x")

    def confirm_logout(self):
        """Confirm logout with user."""
        from tkinter import messagebox
        if messagebox.askyesno("Confirm Logout", "Are you sure you want to logout?"):
            if callable(self.logout_callback):
                self.logout_callback()

    def create_nav_button(self, parent, text, section_id, tooltip, icon_name=None):
        """Create a navigation button with professional styling and optional PNG icon"""
        # Try to get PNG icon if icon_name provided
        icon_image = None
        if icon_name:
            icon_image = self.icon_manager.get_icon(icon_name, 'nav')

        if icon_image:
            # Create button with image
            btn = ttk.Button(parent, text=text, image=icon_image, compound="left",
                             command=lambda: self.show_section(section_id),
                             style="NavButton.TButton")
            # Keep reference to prevent garbage collection
            btn.image = icon_image
        else:
            # Fallback to text-only button
            btn = ttk.Button(parent, text=text,
                             command=lambda: self.show_section(section_id),
                             style="NavButton.TButton")
        btn.pack(fill="x", pady=1)

        # Add tooltip
        add_tooltip(btn, tooltip)

        # Store button reference
        self.nav_buttons[section_id] = btn

    def create_modern_content_area(self, parent):
        """Create main content area with responsive, professional layout"""
        # Content container with professional styling
        content_container = ttk.Frame(parent, padding=(25, 15, 25, 25))
        content_container.grid(row=0, column=1, sticky="nsew")
        content_container.grid_rowconfigure(1, weight=1)
        content_container.grid_columnconfigure(0, weight=1)

        # Content header with card border
        self.content_header = ttk.Frame(content_container, padding=20, relief="solid", borderwidth=1)
        self.content_header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        self.content_header.grid_columnconfigure(0, weight=1)

        # Header content container for better layout
        header_content = ttk.Frame(self.content_header)
        header_content.pack(fill="x")

        # Page title with professional styling
        self.page_title = ttk.Label(header_content, text="Dashboard",
                                    style="Header.TLabel")
        self.page_title.pack(side="left")

        # Page subtitle with professional styling
        self.page_subtitle = ttk.Label(header_content, text="System overview and management",
                                       style="Subtitle.TLabel")
        self.page_subtitle.pack(side="left", padx=(15, 0), pady=(5, 0))

        # Quick actions on the right with professional styling
        self.header_actions = ttk.Frame(header_content)
        self.header_actions.pack(side="right")

        # Scrollable content area with better responsiveness
        self.create_scrollable_content(content_container)

    def create_scrollable_content(self, parent):
        """Create responsive scrollable content area"""
        # Canvas for scrolling with professional styling
        colors = self._get_theme_colors()
        self.content_canvas = tk.Canvas(parent, highlightthickness=0, bg=colors['canvas_bg'])
        content_scrollbar = ttk.Scrollbar(parent, orient="vertical",
                                          command=self.content_canvas.yview)
        self.content_frame = ttk.Frame(self.content_canvas)

        # Configure canvas scrolling
        self.content_frame.bind(
            "<Configure>",
            lambda e: self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))
        )

        # Configure canvas window
        self.content_canvas_window = self.content_canvas.create_window((0, 0), window=self.content_frame, anchor="nw")
        self.content_canvas.configure(yscrollcommand=content_scrollbar.set)

        # Grid the canvas and scrollbar with better responsiveness
        self.content_canvas.grid(row=1, column=0, sticky="nsew")
        content_scrollbar.grid(row=1, column=1, sticky="ns")

        # Bind canvas resize to update content width
        self.content_canvas.bind("<Configure>", self._on_canvas_configure)

        # Bind mouse wheel with better handling and error protection
        def _on_mousewheel(event):
            try:
                if self.content_canvas.winfo_exists():
                    self.content_canvas.yview_scroll((-1 * event.delta) if __import__("platform").system() == "Darwin" else int(-1 * (event.delta / 120)), "units")
            except (tk.TclError, AttributeError):
                # Canvas may have been destroyed, ignore the error
                pass
        self.content_canvas.bind("<MouseWheel>", _on_mousewheel)
        self.content_canvas.bind("<Button-4>", lambda e: self.content_canvas.yview_scroll(-1, "units") if self.content_canvas.winfo_exists() else None)
        self.content_canvas.bind("<Button-5>", lambda e: self.content_canvas.yview_scroll(1, "units") if self.content_canvas.winfo_exists() else None)

        # Bind frame resize to update scroll region
        self.content_frame.bind("<Configure>", self._on_frame_configure)

    def _on_canvas_configure(self, event):
        """Handle canvas resize to make content responsive"""
        # Update the scroll region
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))

        # Update the content frame width to match canvas width
        canvas_width = event.width
        self.content_canvas.itemconfig(self.content_canvas_window, width=canvas_width)

    def _on_frame_configure(self, event):
        """Handle frame resize to update scroll region"""
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))

    def _check_unsaved_settings(self):
        """Prompt to save unsaved settings when leaving settings section.
        Returns True to proceed, False to stay in settings."""
        if self.current_section != "settings" or not getattr(self, '_settings_dirty', False):
            return True
        result = messagebox.askyesnocancel(
            "Unsaved Settings",
            "You have unsaved changes in Settings.\n\n"
            "Do you want to save them before switching sections?\n\n"
            "Yes = Save and continue\nNo = Discard and continue\nCancel = Stay in Settings"
        )
        if result is None:
            return False
        if result:
            try:
                self.save_all_settings()
            except Exception as e:
                logger.exception("Failed to save settings")

                messagebox.showerror("Save Error", "Could not save settings. Please try again.")
                return False
        return True

    def _load_section_content(self, section_id):
        """Load and display the requested section content with loading indicator."""
        section_creators = {
            "overview": self.create_dashboard_overview,
            "users": self.create_user_management,
            "audit": self.create_security_audit_section,
            "companies": self.create_company_management,
            "company_list": self.create_company_list_view,
            "settings": self.create_system_settings,
            "backup": self.create_backup_management,
            "help": self.create_help_support,
        }
        creator = section_creators.get(section_id)
        if not creator:
            return

        loading_lbl = ttk.Label(
            self.content_frame, text="Loading...",
            font=("TkDefaultFont", 10), bootstyle="secondary",
        )
        loading_lbl.pack(pady=20)
        self.content_frame.update_idletasks()

        def _build_section(_creator=creator, _lbl=loading_lbl):
            try:
                _lbl.destroy()
            except Exception:
                pass
            try:
                _creator()
            except Exception as e:
                error_label = ttk.Label(self.content_frame,
                                        text=f"Error loading {section_id}: {str(e)}",
                                        foreground="red", wraplength=500)
                error_label.pack(pady=20, padx=20)

        self.content_frame.after_idle(_build_section)

    def show_section(self, section_id):
        """Show the selected section with smooth transition"""
        if self.current_section == section_id:
            return

        if not self._check_unsaved_settings():
            return

        if hasattr(self, '_switching_section') and self._switching_section:
            return
        self._switching_section = True

        try:
            self.update_idletasks()
            self.update_nav_buttons(section_id)

            if self.current_section == "company_list" and section_id != "company_list":
                self.cleanup_company_list_view()

            for widget in self.content_frame.winfo_children():
                widget.destroy()

            self.update_page_header(section_id)

            content_container = self.content_header.master
            if section_id == "company_list":
                content_container.configure(padding=(5, 5, 5, 5))
                content_container.grid_rowconfigure(1, weight=1)
            else:
                content_container.configure(padding=(25, 15, 25, 25))

            self.current_section = section_id
            self._load_section_content(section_id)

            self.update_idletasks()
            if hasattr(self, 'content_canvas') and self.content_canvas.winfo_exists():
                self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))
            self.update_idletasks()
        finally:
            self._switching_section = False

    def cleanup_company_list_view(self):
        """Clean up company list view and restore normal content area"""
        # Remove the company main frame if it exists
        if hasattr(self, 'company_main_frame') and self.company_main_frame.winfo_exists():
            self.company_main_frame.destroy()

        # Restore the content_canvas
        if hasattr(self, 'content_canvas'):
            self.content_canvas.grid(row=1, column=0, sticky="nsew")

    def update_nav_buttons(self, active_section):
        """Update navigation button styles with professional appearance"""
        for section_id, button in self.nav_buttons.items():
            if section_id == active_section:
                button.configure(style="ActiveNav.TButton")
            else:
                button.configure(style="NavButton.TButton")

    def update_page_header(self, section_id):
        """Update page header based on section"""
        headers = {
            "overview": ("Dashboard", "System overview and quick actions"),
            "users": ("User Management", "Manage user accounts and permissions"),
            "audit": ("Security Audit Log", "Real-time security events and capability access monitoring"),
            "companies": ("Company Management", "Create and organize company databases"),
            "company_list": ("Company Directory", "Efficient access to all your companies • Sorted by recent activity"),
            "settings": ("System Settings", "Configure application preferences"),
            "backup": ("Data Management", "Backup, restore, and maintain your data"),
            "help": ("Help & Support", "Documentation and troubleshooting")
        }

        title, subtitle = headers.get(section_id, ("Dashboard", ""))
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)

        # For company_list, also add action buttons to header
        if section_id == "company_list":
            self.add_company_list_header_actions()
        else:
            self.clear_header_actions()

    def add_company_list_header_actions(self):
        """Add Company List action buttons to header"""
        # Clear existing actions
        self.clear_header_actions()

        # Add Company button with PNG icon
        add_icon = self.icon_manager.get_button_icon('add')
        if add_icon:
            add_btn = ttk.Button(
                self.header_actions,
                text=" New Company",
                image=add_icon,
                compound="left",
                command=self.show_add_company_wizard,
                bootstyle="success",
                width=15
            )
            add_btn.image = add_icon
        else:
            add_btn = ttk.Button(
                self.header_actions,
                text="+ New Company",
                command=self.show_add_company_wizard,
                bootstyle="success",
                width=15
            )
        add_btn.pack(side="right", padx=(10, 0))

        # Refresh button with PNG icon
        refresh_icon = self.icon_manager.get_button_icon('refresh')
        if refresh_icon:
            refresh_btn = ttk.Button(
                self.header_actions,
                text=" Refresh",
                image=refresh_icon,
                compound="left",
                command=self.refresh_company_list_optimized,
                bootstyle="secondary-outline",
                width=12
            )
            refresh_btn.image = refresh_icon
        else:
            text_icon = self.icon_manager.get_text_icon('refresh')
            refresh_btn = ttk.Button(
                self.header_actions,
                text=f"{text_icon} Refresh",
                command=self.refresh_company_list_optimized,
                bootstyle="secondary-outline",
                width=12
            )
        refresh_btn.pack(side="right")

    def clear_header_actions(self):
        """Clear all header action buttons"""
        for widget in self.header_actions.winfo_children():
            widget.destroy()


# Backward-compatible re-exports for dialog classes moved to view.admin.dialogs
from view.admin.dialogs import (  # noqa: E402, F401
    CurrencyManagementDialog,
    CurrencyEditDialog,
    UserWizardDialog,
    CompanyWizardDialog,
    BackupProgressDialog,
    BackupScheduleDialog,
    UserEditDialog,
    UserRoleDialog,
    CompanyEditDialog,
    CompanyBackupDialog,
    BackupDeletionDialog,
)

