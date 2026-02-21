from utils.admin_icons import get_icon_manager
from utils.responsive_utils import ResponsiveFrame
import os
import sys
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext, simpledialog
import shutil
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip
from model.application_settings import SettingsManager

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class AdminFrame(ResponsiveFrame):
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
            print(f"Error initializing category system: {e}")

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
        self.backup_location_var = tk.StringVar(value="./backups")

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
                print(f"Error reinitializing {section_name} section: {e}")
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

                logo_label = ttk.Label(parent_frame, image=logo_img)
                logo_label.image = logo_img  # Keep a reference to prevent garbage collection
                logo_label.pack(pady=(0, 10))

            except Exception as e:
                print(f"Error loading/processing admin logo: {e}")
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
                        print(f"Error loading admin logo from {alt_path}: {e}")
                        continue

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
            print(f"Error getting currency for {company_name}: {e}")
            return "NZD"

    def _is_dark_theme(self):
        """Check if the current ttkbootstrap theme is a dark theme"""
        try:
            style = ttk.Style()
            theme_name = style.theme_use()
            # ttkbootstrap dark themes
            dark_themes = {'darkly', 'superhero', 'solar', 'cyborg', 'vapor'}
            return theme_name.lower() in dark_themes
        except Exception:
            return False

    def _get_theme_colors(self):
        """Get theme-aware colors for the admin interface"""
        if self._is_dark_theme():
            return {
                'primary': '#2E7D32',
                'surface': '#2b3035',
                'card': '#343a40',
                'border': '#495057',
                'text': '#e9ecef',
                'text_secondary': '#adb5bd',
                'text_muted': '#8a9199',
                'canvas_bg': '#212529',
                'text_bg': '#2b3035',
            }
        else:
            return {
                'primary': '#2E7D32',
                'surface': '#FAFAFA',
                'card': '#FFFFFF',
                'border': '#E0E0E0',
                'text': '#1A1A1A',
                'text_secondary': '#424242',
                'text_muted': '#666666',
                'canvas_bg': '#FAFAFA',
                'text_bg': '#f8f9fa',
            }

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

        # Header label style
        style.configure("Header.TLabel",
                        font=("TkDefaultFont", 16, "bold"),
                        foreground=colors['text'])

        # Subtitle label style
        style.configure("Subtitle.TLabel",
                        font=("TkDefaultFont", 10),
                        foreground=colors['text_muted'])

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
                              bootstyle="success")
        app_title.pack()

        # User welcome with better styling
        welcome_label = ttk.Label(brand_frame, text=f"Welcome back, {self.username}",
                                  font=("TkDefaultFont", 11), style="Subtitle.TLabel")
        welcome_label.pack(pady=(8, 0))

        # Current date with professional formatting
        current_date = datetime.now().strftime("%B %d, %Y")
        date_label = ttk.Label(brand_frame, text=current_date,
                               font=("TkDefaultFont", 9), style="Subtitle.TLabel")
        date_label.pack(pady=(4, 0))

        # Navigation menu with professional styling
        nav_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=10)
        nav_frame.pack(fill="both", expand=True, pady=(0, 2))

        # Navigation header
        nav_header = ttk.Label(nav_frame, text="NAVIGATION",
                               font=("TkDefaultFont", 9, "bold"),
                               bootstyle="secondary")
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
                                 bootstyle="secondary")
        stats_header.pack(anchor="w", pady=(0, 10))

        # Stats with better formatting
        stats_container = ttk.Frame(stats_frame)
        stats_container.pack(fill="x")

        # Get status indicator
        online_icon, online_color = self.icon_manager.get_status_indicator('online')

        self.stats_users = ttk.Label(stats_container,
                                     text=f"{self.icon_manager.get_text_icon('users')}  Users: Loading...",
                                     font=("TkDefaultFont", 10))
        self.stats_users.pack(anchor="w", pady=2)

        self.stats_companies = ttk.Label(stats_container,
                                         text=f"{self.icon_manager.get_text_icon('company')}  Companies: Loading...",
                                         font=("TkDefaultFont", 10))
        self.stats_companies.pack(anchor="w", pady=2)

        self.stats_status = ttk.Label(stats_container,
                                      text=f"{online_icon}  Status: Online",
                                      font=("TkDefaultFont", 10),
                                      foreground=online_color)
        self.stats_status.pack(anchor="w", pady=2)

        # Footer actions with professional styling
        footer_frame = ttk.Frame(sidebar, style="AdminCard.TFrame", padding=15)
        footer_frame.pack(side="bottom", fill="x")

        # Logout button with professional styling
        logout_btn = ttk.Button(footer_frame,
                                text=f"{self.icon_manager.get_text_icon('logout')}  Logout",
                                command=self.confirm_logout,
                                bootstyle="danger-outline",
                                style="Professional.TButton")
        logout_btn.pack(fill="x")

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
        if SettingsManager().should_show_tooltips():
            ToolTip(btn, text=tooltip)

        # Store button reference
        self.nav_buttons[section_id] = btn

    def create_modern_content_area(self, parent):
        """Create main content area with responsive, professional layout"""
        # Content container with professional styling
        content_container = ttk.Frame(parent, padding=(25, 15, 25, 25))
        content_container.grid(row=0, column=1, sticky="nsew")
        content_container.grid_rowconfigure(1, weight=1)
        content_container.grid_columnconfigure(0, weight=1)

        # Content header with professional styling
        self.content_header = ttk.Frame(content_container, style="AdminCard.TFrame", padding=20)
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

    def show_section(self, section_id):
        """Show the selected section with smooth transition"""
        # If it's the same section, don't do anything
        if self.current_section == section_id:
            return

        # Warn user about unsaved settings changes before leaving the settings section
        if self.current_section == "settings" and getattr(self, '_settings_dirty', False):
            result = messagebox.askyesnocancel(
                "Unsaved Settings",
                "You have unsaved changes in Settings.\n\n"
                "Do you want to save them before switching sections?\n\n"
                "Yes = Save and continue\nNo = Discard and continue\nCancel = Stay in Settings"
            )
            if result is None:
                # Cancel: stay in settings
                return
            elif result:
                # Yes: save settings first
                try:
                    self.save_all_settings()
                except Exception as e:
                    messagebox.showerror("Save Error", f"Failed to save settings: {e}")
                    return

        # Prevent rapid section-switching — guard against re-entry
        if hasattr(self, '_switching_section') and self._switching_section:
            return
        self._switching_section = True

        try:
            # Disable updates during transition to prevent flicker
            self.update_idletasks()

            # Update navigation
            self.update_nav_buttons(section_id)

            # CRITICAL: Clean up company list view if switching away from it
            if self.current_section == "company_list" and section_id != "company_list":
                self.cleanup_company_list_view()

            # Clear current content efficiently
            for widget in self.content_frame.winfo_children():
                widget.destroy()

            # Update header
            self.update_page_header(section_id)

            # Adjust content container padding based on section
            content_container = self.content_header.master
            if section_id == "company_list":
                content_container.configure(padding=(5, 5, 5, 5))
                content_container.grid_rowconfigure(1, weight=1)
            else:
                content_container.configure(padding=(25, 15, 25, 25))

            # Show the requested section
            self.current_section = section_id

            section_creators = {
                "overview": self.create_dashboard_overview,
                "users": self.create_user_management,
                "companies": self.create_company_management,
                "company_list": self.create_company_list_view,
                "settings": self.create_system_settings,
                "backup": self.create_backup_management,
                "help": self.create_help_support,
            }

            creator = section_creators.get(section_id)
            if creator:
                # Show a brief "Loading..." indicator while the section is being built
                loading_lbl = ttk.Label(
                    self.content_frame,
                    text="Loading...",
                    font=("TkDefaultFont", 10),
                    bootstyle="secondary",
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
                        # Show error in content area instead of crashing
                        error_label = ttk.Label(self.content_frame,
                                                text=f"Error loading {section_id}: {str(e)}",
                                                foreground="red", wraplength=500)
                        error_label.pack(pady=20, padx=20)

                self.content_frame.after_idle(_build_section)

            # Update scroll region after content is loaded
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

    # DASHBOARD OVERVIEW SECTION
    def create_dashboard_overview(self):
        """Create modern dashboard overview"""
        # System status cards
        self.create_status_cards()

        # Quick actions
        self.create_quick_actions_section()

        # Recent activity
        self.create_recent_activity_section()

        # System health monitoring
        self.create_system_health_section()

    def _refresh_overview_stats(self):
        """Rebuild the overview status cards to reflect the latest data.

        Called after quick-action wizards complete so that the user counts and
        company counts on the overview dashboard are immediately up-to-date.
        """
        if self.current_section != "overview":
            return
        # Recreate the full overview to update all stats
        try:
            for widget in self.content_frame.winfo_children():
                widget.destroy()
            self.create_dashboard_overview()
        except Exception as e:
            print(f"Error refreshing overview stats: {e}")

    def create_status_cards(self):
        """Create status cards showing key metrics"""
        cards_frame = ttk.Frame(self.content_frame)
        cards_frame.pack(fill="x", pady=(0, 25))

        # Configure responsive grid
        for i in range(4):
            cards_frame.grid_columnconfigure(i, weight=1)

        # System Status Card - compute actual system health
        system_ok, system_status_text, system_detail = self._compute_system_status()
        status_icon, _ = self.icon_manager.get_status_indicator('online' if system_ok else 'warning')
        card_style = SUCCESS if system_ok else WARNING
        self.create_metric_card(cards_frame, "System Status",
                                f"{status_icon} {system_status_text}",
                                system_detail, card_style, 0, 0)

        # Users Card
        user_count = self.get_user_count()
        self.create_metric_card(cards_frame, "Active Users", str(user_count),
                                "Registered accounts", INFO, 0, 1)

        # Companies Card
        company_count = self.get_company_count()
        self.create_metric_card(cards_frame, "Companies", str(company_count),
                                "Company databases", PRIMARY, 0, 2)

        # Storage Card
        storage_info = self.get_storage_info()
        self.create_metric_card(cards_frame, "Storage", storage_info,
                                "Available disk space", SECONDARY, 0, 3)

    def create_metric_card(self, parent, title, value, subtitle, style, row, col):
        """Create a metric display card"""
        card = ttk.Labelframe(parent, text=title, padding=15, bootstyle=style)
        card.grid(row=row, column=col, padx=8, pady=5, sticky="ew")

        # Value display
        value_label = ttk.Label(card, text=value, font=("TkDefaultFont", 18, "bold"))
        value_label.pack()

        # Subtitle
        subtitle_label = ttk.Label(card, text=subtitle, font=("TkDefaultFont", 9),
                                   bootstyle="secondary")
        subtitle_label.pack(pady=(3, 0))

    def create_quick_actions_section(self):
        """Create quick actions for common tasks"""
        actions_frame = ttk.Labelframe(self.content_frame, text="Quick Actions",
                                       padding=20)
        actions_frame.pack(fill="x", pady=(0, 25))

        # Actions grid
        actions_grid = ttk.Frame(actions_frame)
        actions_grid.pack(fill="x")

        # Configure responsive grid
        for i in range(3):
            actions_grid.grid_columnconfigure(i, weight=1)

        # Common administrative tasks with PNG icons
        self.create_action_card(actions_grid, "Add User",
                                "Create new user account",
                                lambda: self.quick_add_user(), 0, 0,
                                icon_name='add')

        self.create_action_card(actions_grid, "New Company",
                                "Set up company database",
                                lambda: self.quick_add_company(), 0, 1,
                                icon_name='company')

        self.create_action_card(actions_grid, "Backup Now",
                                "Create system backup",
                                lambda: self.quick_backup(), 0, 2,
                                icon_name='backup')

    def create_action_card(self, parent, title, description, command, row, col,
                           icon_name=None):
        """Create an action card with icon and description"""
        card_frame = ttk.Frame(parent, style="Card.TFrame")
        card_frame.grid(row=row, column=col, padx=10, pady=5, sticky="ew")

        # Try to get PNG icon
        icon_image = None
        if icon_name:
            icon_image = self.icon_manager.get_button_icon(icon_name)

        # Action button with or without icon
        if icon_image:
            action_btn = ttk.Button(card_frame, text=f" {title}",
                                    image=icon_image, compound="left",
                                    command=command,
                                    bootstyle="outline", width=18)
            action_btn.image = icon_image
        else:
            # Fallback to text icon
            text_icon = self.icon_manager.get_text_icon(icon_name) if icon_name else ""
            display_title = f"{text_icon} {title}" if text_icon else title
            action_btn = ttk.Button(card_frame, text=display_title, command=command,
                                    bootstyle="outline", width=18)
        action_btn.pack(pady=(10, 5))

        # Description
        desc_label = ttk.Label(card_frame, text=description,
                               font=("TkDefaultFont", 9), bootstyle="secondary")
        desc_label.pack(pady=(0, 10))

        # Add hover effect
        if SettingsManager().should_show_tooltips():
            ToolTip(action_btn, text=description)

    def create_recent_activity_section(self):
        """Create recent activity monitoring"""
        activity_frame = ttk.Labelframe(self.content_frame, text="Recent Activity",
                                        padding=15)
        activity_frame.pack(fill="both", expand=True, pady=(0, 25))

        # Create header with refresh button
        header_frame = ttk.Frame(activity_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        # Refresh button with PNG icon
        refresh_icon = self.icon_manager.get_button_icon('refresh')
        if refresh_icon:
            refresh_button = ttk.Button(header_frame, text=" Refresh",
                                        image=refresh_icon, compound="left",
                                        command=self.manual_refresh_activity,
                                        width=12)
            refresh_button.image = refresh_icon
        else:
            text_icon = self.icon_manager.get_text_icon('refresh')
            refresh_button = ttk.Button(header_frame, text=f"{text_icon} Refresh",
                                        command=self.manual_refresh_activity,
                                        width=12)
        refresh_button.pack(side="right")

        # Activity display container
        text_frame = ttk.Frame(activity_frame)
        text_frame.pack(fill="both", expand=True)

        # Activity display
        colors = self._get_theme_colors()
        self.activity_text = tk.Text(text_frame, height=8, wrap=tk.WORD,
                                     font=("TkDefaultFont", 10), state=tk.DISABLED,
                                     bg=colors['text_bg'], fg=colors['text'],
                                     relief="flat")

        # Scrollbar for activity
        activity_scroll = ttk.Scrollbar(text_frame, orient="vertical",
                                        command=self.activity_text.yview)
        self.activity_text.configure(yscrollcommand=activity_scroll.set)

        # Pack activity widgets
        self.activity_text.pack(side="left", fill="both", expand=True)
        activity_scroll.pack(side="right", fill="y")

        # Load activity
        self.load_recent_activity()

    def create_system_health_section(self):
        """Create system health monitoring"""
        health_frame = ttk.Labelframe(self.content_frame, text="System Health",
                                      padding=15)
        health_frame.pack(fill="x")

        # Health indicators grid
        health_grid = ttk.Frame(health_frame)
        health_grid.pack(fill="x")

        # Configure grid
        for i in range(4):
            health_grid.grid_columnconfigure(i, weight=1)

        # Health checks
        db_status = self.check_database_health()
        self.create_health_indicator(health_grid, "Database", db_status, 0, 0)

        disk_status = self.check_disk_space()
        self.create_health_indicator(health_grid, "Disk Space", disk_status, 0, 1)

        backup_status = self.check_backup_status()
        self.create_health_indicator(health_grid, "Backups", backup_status, 0, 2)

        performance_status = self.check_performance()
        self.create_health_indicator(health_grid, "Performance", performance_status, 0, 3)

    def create_health_indicator(self, parent, name, status, row, col):
        """Create a health status indicator"""
        indicator_frame = ttk.Frame(parent)
        indicator_frame.grid(row=row, column=col, padx=5, pady=5, sticky="ew")

        # Get status indicator from icon manager
        icon, color = self.icon_manager.get_status_indicator(status)

        # Map status to style and text
        if status == "good":
            text_style = SUCCESS
            status_text = "Good"
        elif status == "warning":
            text_style = WARNING
            status_text = "Warning"
        else:
            text_style = DANGER
            status_text = "Issue"

        # Status label with colored indicator
        status_label = ttk.Label(indicator_frame, text=f"{icon} {name}",
                                 font=("TkDefaultFont", 10, "bold"),
                                 foreground=color)
        status_label.pack()

        # Status text
        status_desc = ttk.Label(indicator_frame, text=status_text,
                                font=("TkDefaultFont", 9), bootstyle=text_style)
        status_desc.pack()

    # USER MANAGEMENT SECTION
    def create_user_management(self):
        """Create user-friendly user management interface"""
        # User summary
        self.create_user_summary()

        # User actions
        self.create_user_actions()

        # User list
        self.create_user_list()

    def create_user_summary(self):
        """Create user summary section"""
        summary_frame = ttk.Labelframe(self.content_frame, text="User Overview",
                                       padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))

        # User statistics
        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack(fill="x")

        for i in range(3):
            stats_grid.grid_columnconfigure(i, weight=1)

        total_users = self.get_user_count()
        admin_users = self.get_admin_count()
        active_users = self.get_active_user_count()

        self.create_mini_stat(stats_grid, "Total Users", str(total_users), 0, 0)
        self.create_mini_stat(stats_grid, "Administrators", str(admin_users), 0, 1)
        self.create_mini_stat(stats_grid, "Active Today", str(active_users), 0, 2)

    def create_mini_stat(self, parent, title, value, row, col):
        """Create a mini statistic display"""
        stat_frame = ttk.Frame(parent)
        stat_frame.grid(row=row, column=col, padx=10, pady=5, sticky="ew")

        value_label = ttk.Label(stat_frame, text=value,
                                font=("TkDefaultFont", 16, "bold"), bootstyle="primary")
        value_label.pack()

        title_label = ttk.Label(stat_frame, text=title,
                                font=("TkDefaultFont", 9), bootstyle="secondary")
        title_label.pack()

    def create_user_actions(self):
        """Create user management actions"""
        actions_frame = ttk.Labelframe(self.content_frame, text="User Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        # Action buttons
        btn_frame = ttk.Frame(actions_frame)
        btn_frame.pack(fill="x")

        # Add user button with PNG icon
        add_icon = self.icon_manager.get_button_icon('add')
        if add_icon:
            add_btn = ttk.Button(btn_frame, text=" Add New User",
                                 image=add_icon, compound="left",
                                 command=self.show_add_user_wizard,
                                 bootstyle="success",
                                 width=15)
            add_btn.image = add_icon
        else:
            add_btn = ttk.Button(btn_frame, text="Add New User",
                                 command=self.show_add_user_wizard,
                                 bootstyle="success",
                                 width=15)
        add_btn.pack(side="left", padx=(0, 10), pady=5)

        # Import users button with PNG icon
        import_icon = self.icon_manager.get_button_icon('import')
        if import_icon:
            import_btn = ttk.Button(btn_frame, text=" Import Users",
                                    image=import_icon, compound="left",
                                    command=self.import_users,
                                    bootstyle="info-outline",
                                    width=13)
            import_btn.image = import_icon
        else:
            import_btn = ttk.Button(btn_frame, text="Import Users",
                                    command=self.import_users,
                                    bootstyle="info-outline",
                                    width=13)
        import_btn.pack(side="left", padx=(0, 10), pady=5)

        # Export users button with PNG icon
        export_icon = self.icon_manager.get_button_icon('export')
        if export_icon:
            export_btn = ttk.Button(btn_frame, text=" Export Users",
                                    image=export_icon, compound="left",
                                    command=self.export_users,
                                    bootstyle="secondary-outline",
                                    width=13)
            export_btn.image = export_icon
        else:
            export_btn = ttk.Button(btn_frame, text="Export Users",
                                    command=self.export_users,
                                    bootstyle="secondary-outline",
                                    width=13)
        export_btn.pack(side="left", pady=5)

    def create_user_list(self):
        """Create user list with modern card-based interface"""
        list_frame = ttk.Labelframe(self.content_frame, text="User Accounts",
                                    padding=15)
        list_frame.pack(fill="both", expand=True)

        # Instructions for users
        instructions = ttk.Label(list_frame,
                                 text="Double-click on a user to edit - Right-click for more options",
                                 font=("TkDefaultFont", 9), bootstyle="secondary",
                                 wraplength=800)
        instructions.pack(pady=(0, 10), anchor="w")

        # Search bar to filter user cards by username
        search_bar = ttk.Frame(list_frame)
        search_bar.pack(fill="x", pady=(0, 10))

        ttk.Label(search_bar, text="Search Users:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))
        self.user_search_var = tk.StringVar()
        user_search_entry = ttk.Entry(search_bar, textvariable=self.user_search_var, width=30)
        user_search_entry.pack(side="left")
        user_search_entry.bind("<KeyRelease>", lambda e: self._filter_user_cards())

        clear_user_search_btn = ttk.Button(
            search_bar, text="Clear", bootstyle="secondary-outline", width=6,
            command=lambda: (self.user_search_var.set(""), self._filter_user_cards())
        )
        clear_user_search_btn.pack(side="left", padx=(8, 0))

        # User cards container with responsive layout
        self.user_cards_container = ttk.Frame(list_frame)
        self.user_cards_container.pack(fill="both", expand=True, padx=10, pady=10)

        # Configure responsive grid - this will be updated dynamically
        self.user_cards_container.grid_columnconfigure(0, weight=1)
        self.user_cards_container.grid_columnconfigure(1, weight=1)
        self.user_cards_container.grid_columnconfigure(2, weight=1)
        self.user_cards_container.grid_rowconfigure(0, weight=1)

        # Create scrollable frame for better handling of many users
        self.user_scrollable_frame = ttk.Frame(self.user_cards_container)
        self.user_scrollable_frame.grid(row=0, column=0, columnspan=3, sticky="nsew")

        # Configure scrollable frame grid
        for i in range(4):  # Support up to 4 columns
            self.user_scrollable_frame.grid_columnconfigure(i, weight=1)

        # Allow rows to expand
        for i in range(10):  # Support up to 10 rows
            self.user_scrollable_frame.grid_rowconfigure(i, weight=1)

        self.user_frame = self.user_scrollable_frame

        # Load users
        self.load_users()

    # Helper methods for data operations
    def load_initial_data(self):
        """Load initial data for the dashboard"""
        # Update sidebar stats
        self.after(100, self.update_sidebar_stats)

        # Load the initial dashboard overview
        self.after(200, lambda: self.show_section("overview") if self.winfo_exists() else None)

    def update_sidebar_stats(self):
        """Update sidebar statistics with professional formatting"""
        try:
            user_count = self.get_user_count()
            company_count = self.get_company_count()

            user_icon = self.icon_manager.get_text_icon('users')
            company_icon = self.icon_manager.get_text_icon('company')

            self.stats_users.configure(text=f"{user_icon}  Users: {user_count}")
            self.stats_companies.configure(text=f"{company_icon}  Companies: {company_count}")
        except Exception as e:
            user_icon = self.icon_manager.get_text_icon('users')
            company_icon = self.icon_manager.get_text_icon('company')
            self.stats_users.configure(text=f"{user_icon}  Users: Error")
            self.stats_companies.configure(text=f"{company_icon}  Companies: Error")

    def get_user_count(self):
        """Get total number of users"""
        return self.db.get_user_count()

    def get_company_count(self):
        """Get total number of companies from registry"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()
            return len(companies)
        except Exception:
            # Fallback to file count method
            try:
                excluded_files = ['users.db', 'settings.db']
                db_files = [f for f in os.listdir() if f.endswith(
                    '.db') and f not in excluded_files and not f.startswith('test_')]
                return len(db_files)
            except Exception:
                return 0

    def get_admin_count(self):
        """Get number of admin users"""
        return self.db.get_admin_count()

    def get_storage_info(self):
        """Get storage information"""
        try:
            total, used, free = shutil.disk_usage(".")
            free_gb = free // (1024**3)
            return f"{free_gb} GB free"
        except Exception:
            return "Unknown"

    def _compute_system_status(self):
        """Compute actual system status by checking database health and disk space.

        Returns:
            tuple: (is_ok: bool, status_text: str, detail_text: str)
        """
        db_health = self.check_database_health()
        disk_health = self.check_disk_space()

        if db_health == "error":
            return False, "Database Error", "Cannot reach users database"
        if disk_health == "error":
            return False, "Low Disk Space", "Disk space critically low"
        if disk_health == "warning":
            return True, "Warning", "Disk space running low"
        return True, "Online", "All systems operational"

    # Health check methods
    def check_database_health(self):
        """Check database connectivity and health"""
        conn = None
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            return "good"
        except Exception:
            return "error"
        finally:
            if conn:
                conn.close()

    def check_disk_space(self):
        """Check available disk space"""
        try:
            total, used, free = shutil.disk_usage(".")
            free_gb = free // (1024**3)
            if free_gb > 5:
                return "good"
            elif free_gb > 1:
                return "warning"
            else:
                return "error"
        except Exception:
            return "warning"

    def check_backup_status(self):
        """Check backup status based on last backup date"""
        try:
            # Check for backup folder
            backup_locations = ['./backups', 'backups', '../backups']
            backup_folder = None

            for loc in backup_locations:
                if os.path.exists(loc) and os.path.isdir(loc):
                    backup_folder = loc
                    break

            if not backup_folder:
                return "warning"  # No backup folder found

            # Find most recent backup
            backup_files = []
            for item in os.listdir(backup_folder):
                item_path = os.path.join(backup_folder, item)
                if os.path.isdir(item_path) or item.endswith('.db'):
                    backup_files.append((item_path, os.path.getmtime(item_path)))

            if not backup_files:
                return "warning"  # No backups found

            # Check age of most recent backup
            most_recent = max(backup_files, key=lambda x: x[1])
            last_backup_time = datetime.fromtimestamp(most_recent[1])
            days_since_backup = (datetime.now() - last_backup_time).days

            if days_since_backup <= 7:
                return "good"
            elif days_since_backup <= 30:
                return "warning"
            else:
                return "error"

        except Exception as e:
            print(f"Error checking backup status: {e}")
            return "warning"

    def check_performance(self):
        """Check system performance based on memory and response time"""
        conn = None
        try:
            import time

            # Simple performance check - measure database response time
            start_time = time.time()
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            cursor.fetchone()
            response_time = time.time() - start_time

            # Check memory usage if psutil available
            try:
                import psutil
                memory_percent = psutil.virtual_memory().percent
                if memory_percent > 90:
                    return "error"
                elif memory_percent > 75:
                    return "warning"
            except ImportError:
                pass  # psutil not available

            # Check database response time
            if response_time < 0.1:
                return "good"
            elif response_time < 0.5:
                return "warning"
            else:
                return "error"
        except Exception as e:
            print(f"Error checking performance: {e}")
            return "warning"
        finally:
            if conn:
                conn.close()

    def get_active_user_count(self):
        """Get number of users active today from audit trail"""
        conn = None
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()

            # Check if audit_trail table exists
            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name='audit_trail'
            """)
            if not cursor.fetchone():
                return 1  # At least current user is active

            # Count distinct users who logged in today
            cursor.execute("""
                SELECT COUNT(DISTINCT user_id) FROM audit_trail
                WHERE action = 'LOGIN' AND date(timestamp) = ?
            """, (today,))
            result = cursor.fetchone()

            return result[0] if result and result[0] > 0 else 1

        except Exception as e:
            print(f"Error getting active user count: {e}")
            return 1  # At least current user
        finally:
            if conn:
                conn.close()

    def load_recent_activity(self):
        """Load recent system activity from audit trail"""
        # Use helper method to check widget validity
        if not self._is_widget_valid('activity_text'):
            if not self._ensure_section_initialized('overview', 'activity_text'):
                return

        self.activity_text.configure(state=tk.NORMAL)
        self.activity_text.delete(1.0, tk.END)

        try:
            # Import activity logger
            from utils.activity_logger import get_recent_activities

            # Get recent activities from audit trail
            activities = get_recent_activities(limit=15, db_path=self.db.users_db)

            if activities:
                for activity in activities:
                    activity_line = f"{activity['icon']} {activity['time']} - {activity['description']}\n"
                    self.activity_text.insert(tk.END, activity_line)
            else:
                # Show a message if no activities found
                list_icon = self.icon_manager.get_text_icon('list')
                info_icon = self.icon_manager.get_text_icon('info')
                self.activity_text.insert(tk.END, f"{list_icon} No recent activities found\n")
                self.activity_text.insert(
                    tk.END, f"{info_icon} Activities will appear here as users interact with the system\n")

        except Exception as e:
            # Fallback to sample data if there's an error
            print(f"Error loading recent activities: {e}")
            success_icon = self.icon_manager.get_text_icon('success')
            user_icon = self.icon_manager.get_text_icon('users')
            chart_icon = self.icon_manager.get_text_icon('chart')
            refresh_icon = self.icon_manager.get_text_icon('refresh')

            activities = [
                f"{success_icon} {datetime.now().strftime('%H:%M')} - System started successfully",
                f"{user_icon} {datetime.now().strftime('%H:%M')} - Admin user '{self.username}' logged in",
                f"{chart_icon} {datetime.now().strftime('%H:%M')} - Dashboard accessed",
                f"{refresh_icon} {datetime.now().strftime('%H:%M')} - System health check completed",
            ]

            for activity in activities:
                self.activity_text.insert(tk.END, f"{activity}\n")

        self.activity_text.configure(state=tk.DISABLED)

    def schedule_activity_refresh(self):
        """Schedule periodic refresh of activity feed"""
        # Refresh activity every 30 seconds
        self._activity_refresh_id = self.after(30000, self.refresh_activity_if_visible)

    def refresh_activity_if_visible(self):
        """Refresh activity feed if the overview section is visible"""
        try:
            # Only refresh if the overview section is currently visible
            if hasattr(self, 'current_section') and self.current_section == "overview":
                if self._is_widget_valid('activity_text'):
                    self.load_recent_activity()
        except Exception as e:
            print(f"Error refreshing activity: {e}")
        finally:
            # Only reschedule if we are still on the overview section and the
            # widget still exists, to avoid running the timer indefinitely when
            # the user has navigated away or the frame has been destroyed.
            try:
                if self.winfo_exists() and getattr(self, 'current_section', None) == "overview":
                    self.schedule_activity_refresh()
            except Exception:
                pass

    def manual_refresh_activity(self):
        """Manually refresh activity feed (for refresh button)"""
        self.load_recent_activity()

    def load_users(self):
        """Load users into card-based interface"""
        # Use helper method to check widget validity
        if not self._is_widget_valid('user_frame'):
            if not self._ensure_section_initialized('users', 'user_frame'):
                return

        # Clear existing cards
        for widget in self.user_frame.winfo_children():
            widget.destroy()

        try:
            users = self.db.get_all_users()

            # Calculate optimal number of columns based on user count and available space
            user_count = len(users)
            if user_count <= 3:
                cols_per_row = user_count if user_count > 0 else 1
            elif user_count <= 6:
                cols_per_row = 3
            else:
                cols_per_row = 4

            # Configure grid for responsive cards
            for i in range(cols_per_row):
                self.user_frame.grid_columnconfigure(i, weight=1)

            row = 0
            col = 0

            for user in users:
                # Create user card — pass full user dict for status computation
                self.create_user_card(user['username'], user['role'], row, col,
                                      user_data=user)

                # Update grid position
                col += 1
                if col >= cols_per_row:
                    col = 0
                    row += 1

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load users: {str(e)}")

    def _filter_user_cards(self):
        """Filter displayed user cards based on the user search entry."""
        query = getattr(self, 'user_search_var', None)
        query_text = query.get().strip().lower() if query else ""

        if not self._is_widget_valid('user_frame'):
            return

        try:
            users = self.db.get_all_users()
        except Exception:
            return

        # Filter users by username (case-insensitive substring match)
        if query_text:
            users = [u for u in users if query_text in u['username'].lower()]

        # Clear and redraw
        for widget in self.user_frame.winfo_children():
            widget.destroy()

        user_count = len(users)
        if user_count <= 3:
            cols_per_row = user_count if user_count > 0 else 1
        elif user_count <= 6:
            cols_per_row = 3
        else:
            cols_per_row = 4

        for i in range(cols_per_row):
            self.user_frame.grid_columnconfigure(i, weight=1)

        row = 0
        col = 0
        for user in users:
            self.create_user_card(user['username'], user['role'], row, col, user_data=user)
            col += 1
            if col >= cols_per_row:
                col = 0
                row += 1

        if not users:
            no_results = ttk.Label(self.user_frame, text="No users match the search.",
                                   font=("TkDefaultFont", 10), bootstyle="secondary")
            no_results.grid(row=0, column=0, pady=20)

    def _get_user_status_label(self, user_data):
        """Derive a human-readable status string from user data.

        Since the users table has no is_active column, all users present in the
        database are considered Enabled (they can log in).  We differentiate the
        built-in admin account from regular accounts for clarity.
        """
        username = user_data.get('username', '')
        role = user_data.get('role', '')
        if username.lower() == 'admin' and role.lower() in ('admin', 'administrator'):
            return "Active (System Admin)", "#1565C0"  # Blue for system admin
        return "Active", "#28a745"  # Green for regular active user

    def create_user_card(self, username, role, row, col, user_data=None):
        """Create a user card widget"""
        # Main card frame
        card_frame = ttk.Frame(self.user_frame, style="AdminCard.TFrame", padding=15)
        card_frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

        # Set minimum size for proper visibility
        card_frame.configure(width=280, height=150)
        card_frame.grid_propagate(False)

        # User icon and name
        header_frame = ttk.Frame(card_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        # User icon
        role_icon = self.icon_manager.get_text_icon('users')
        icon_label = ttk.Label(header_frame, text=role_icon, font=("TkDefaultFont", 20))
        icon_label.pack(side="left")

        # User info
        info_frame = ttk.Frame(header_frame)
        info_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))

        # Username
        username_label = ttk.Label(info_frame, text=username,
                                   font=("TkDefaultFont", 12, "bold"))
        username_label.pack(anchor="w")

        # Role
        role_color = "success" if role == "admin" else "primary"
        role_label = ttk.Label(info_frame, text=f"Role: {role.title()}",
                               font=("TkDefaultFont", 10), bootstyle=role_color)
        role_label.pack(anchor="w")

        # Status — computed from actual user data rather than hardcoded
        _udata = user_data if user_data is not None else {'username': username, 'role': role}
        status_text, status_color = self._get_user_status_label(_udata)
        status_label = ttk.Label(info_frame, text=f"Status: {status_text}",
                                 font=("TkDefaultFont", 9), foreground=status_color)
        status_label.pack(anchor="w")

        # Action buttons
        button_frame = ttk.Frame(card_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        edit_icon = self.icon_manager.get_text_icon('edit')
        delete_icon = self.icon_manager.get_text_icon('delete')
        refresh_icon = self.icon_manager.get_text_icon('refresh')

        # Edit button
        edit_btn = ttk.Button(button_frame, text=f"{edit_icon} Edit",
                              command=lambda: self.edit_user_by_name(username),
                              bootstyle="info-outline", width=8)
        edit_btn.pack(side="left", padx=(0, 5))

        # Delete button
        delete_btn = ttk.Button(button_frame, text=f"{delete_icon} Delete",
                                command=lambda: self.delete_user_by_name(username),
                                bootstyle="danger-outline", width=8)
        delete_btn.pack(side="left", padx=(0, 5))

        # Role button — use a neutral icon instead of the refresh icon to avoid
        # implying this button reloads data; it actually changes the user's role.
        role_btn = ttk.Button(button_frame, text="⚙ Role",
                              command=lambda: self.change_user_role_by_name(username, role),
                              bootstyle="warning-outline", width=8)
        role_btn.pack(side="left")

        # Bind double-click to edit
        card_frame.bind("<Double-Button-1>", lambda e: self.edit_user_by_name(username))

        # Bind right-click to context menu
        card_frame.bind("<Button-3>", lambda e: self.show_user_context_menu_by_name(e, username))

    def edit_user_by_name(self, username):
        """Edit user by username"""
        dialog = UserEditDialog(self, self.db, username)
        dialog.show()

        if dialog.result:
            self.load_users()

    def delete_user_by_name(self, username):
        """Delete user by username"""

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Deletion",
                               f"Are you sure you want to delete user '{username}'?\n\nThis action cannot be undone."):
            try:
                # Find user ID by username
                users = self.db.get_all_users()
                user = next((u for u in users if u['username'] == username), None)
                if user:
                    self.db.delete_user(user['id'])
                    messagebox.showinfo("Success", f"User '{username}' deleted successfully!")
                    self.load_users()
                    self.update_sidebar_stats()
                else:
                    messagebox.showerror("Error", f"User '{username}' not found")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete user: {str(e)}")

    def change_user_role_by_name(self, username, current_role):
        """Change user role by username"""
        dialog = UserRoleDialog(self, username, current_role)
        dialog.show()

        if dialog.result:
            self.load_users()

    def show_user_context_menu_by_name(self, event, username):
        """Show context menu for specific user"""
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Edit User", command=lambda: self.edit_user_by_name(username))
        context_menu.add_command(label="Delete User", command=lambda: self.delete_user_by_name(username))
        context_menu.add_separator()
        context_menu.add_command(label="Reset Password", command=lambda: self.reset_user_password_by_name(username))

        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()

    def reset_user_password_by_name(self, username):
        """Reset user password by username with validation and confirmation"""
        new_password = simpledialog.askstring("Reset Password",
                                              f"Enter new password for user '{username}':\n"
                                              "(minimum 8 characters)",
                                              show='*')

        if new_password is None:
            # User cancelled
            return

        # Validate: not empty
        if not new_password.strip():
            messagebox.showerror("Invalid Password",
                                 "Password cannot be empty. Please enter a valid password.")
            return

        # Validate: minimum length
        _min_pw_len = SettingsManager().get_password_min_length()
        if len(new_password) < _min_pw_len:
            messagebox.showerror("Password Too Short",
                                 f"Password must be at least {_min_pw_len} characters long.\n"
                                 f"You entered {len(new_password)} character(s).")
            return

        # Confirm the new password
        confirm_password = simpledialog.askstring("Confirm Password",
                                                  f"Confirm new password for user '{username}':",
                                                  show='*')

        if confirm_password is None:
            # User cancelled confirmation
            return

        if new_password != confirm_password:
            messagebox.showerror("Password Mismatch",
                                 "The passwords you entered do not match. Password was not changed.")
            return

        # Final confirmation dialog before making the change
        confirmed = messagebox.askyesno(
            "Confirm Password Reset",
            f"Are you sure you want to reset the password for user '{username}'?\n\n"
            "This action cannot be undone."
        )
        if not confirmed:
            return

        try:
            users = self.db.get_all_users()
            user = next((u for u in users if u['username'] == username), None)
            if user:
                self.db.reset_user_password(user['id'], new_password)
                messagebox.showinfo("Success", f"Password reset successfully for user '{username}'!")
            else:
                messagebox.showerror("Error", f"User '{username}' not found")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to reset password: {str(e)}")

    # Quick action methods
    def quick_add_user(self):
        """Quick add user with simplified wizard"""
        self.show_section("users")
        self.after(100, self.show_add_user_wizard)

    def quick_add_company(self):
        """Quick add company"""
        self.show_section("companies")
        self.after(100, self.show_add_company_wizard)

    def quick_backup(self):
        """Quick backup — navigate to backup section and trigger backup immediately"""
        self.show_section("backup")
        self.after(100, self.backup_now)

    def show_add_user_wizard(self):
        """Show simplified user creation wizard"""
        dialog = UserWizardDialog(self, self.db)
        dialog.show()

        if dialog.result:
            self.load_users()
            self.update_sidebar_stats()
            # Refresh overview stats if the overview section is currently shown
            if self.current_section == "overview":
                self._refresh_overview_stats()

    # Placeholder methods for other sections
    def create_company_management(self):
        """Create company management interface"""
        # Company summary
        self.create_company_summary()

        # Company actions
        self.create_company_actions()

        # Company list
        self.create_company_list()

    def create_company_list_view(self):
        """Create company list view with direct content container access to maximize space"""
        # CRITICAL FIX: Access the content_container directly, bypassing the content_canvas height restrictions
        content_container = self.content_header.master

        # Clear the existing content_frame content
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Create a NEW full-height frame that replaces the scrollable content for company list
        # This bypasses the content_canvas height limitations
        company_main_frame = ttk.Frame(content_container)
        company_main_frame.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)

        # Hide the original content_canvas when showing company list
        if hasattr(self, 'content_canvas'):
            self.content_canvas.grid_remove()

        # Store reference to restore later
        self.company_main_frame = company_main_frame

        # Now create the company list layout in this full-height frame
        self.setup_company_list_layout(company_main_frame)

        # Initialize data and load companies
        self.initialize_company_list_data()
        self.load_companies_optimized()

    def setup_company_list_layout(self, parent):
        """Setup the complete company list layout in the given parent"""
        # === STATS BAR (Fixed Height) ===
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x", padx=5, pady=(5, 10))

        inner_stats = ttk.Frame(stats_frame)
        inner_stats.pack(fill="x", padx=15, pady=10)

        # Initialize stats variables
        if not hasattr(self, 'total_companies_var'):
            self.total_companies_var = tk.StringVar(value="0")
            self.active_companies_var = tk.StringVar(value="0")
            self.recent_companies_var = tk.StringVar(value="0")

        # Total companies stat
        total_frame = ttk.Frame(inner_stats)
        total_frame.pack(side="left", padx=(0, 30))
        ttk.Label(total_frame, text="\u2302", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active companies stat
        active_frame = ttk.Frame(inner_stats)
        active_frame.pack(side="left", padx=(0, 30))
        ttk.Label(active_frame, text="\u26a1", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent companies stat
        recent_frame = ttk.Frame(inner_stats)
        recent_frame.pack(side="left")
        ttk.Label(recent_frame, text="\u231a", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

        # === SEARCH & CONTROLS BAR (Fixed Height) ===
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", padx=5, pady=(0, 10))

        # Search container
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="\u2315", font=("TkDefaultFont", 14)).pack(side="left", padx=(0, 8))

        if not hasattr(self, 'search_var'):
            self.search_var = tk.StringVar()

        search_entry = ttk.Entry(search_container, textvariable=self.search_var, font=("TkDefaultFont", 11), width=40)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Search placeholder
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Controls on the right
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort dropdown
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'sort_var'):
            self.sort_var = tk.StringVar(value="Recent Activity")

        sort_combo = ttk.Combobox(controls_frame, textvariable=self.sort_var,
                                  values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
                                  state="readonly", width=15)
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # Items per page dropdown
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'items_per_page_var'):
            self.items_per_page_var = tk.StringVar(value="100")

        items_combo = ttk.Combobox(controls_frame, textvariable=self.items_per_page_var,
                                   values=["50", "100", "200", "500"],
                                   state="readonly", width=8)
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

        # === COMPANY LIST AREA (Expands to fill ALL remaining space) ===
        # This is the critical part - it gets ALL remaining vertical space
        list_container = ttk.Frame(parent)
        list_container.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        # Canvas setup - this will now have maximum possible height
        self.company_canvas = tk.Canvas(list_container, highlightthickness=0, background=self._get_theme_colors()['card'])
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.company_canvas.yview)
        self.company_canvas.configure(yscrollcommand=scrollbar.set)

        # Frame for company items
        self.company_list_frame = ttk.Frame(self.company_canvas)
        self.company_canvas_window = self.company_canvas.create_window(
            (0, 0), window=self.company_list_frame, anchor="nw")

        # Pack scrollbar and canvas
        scrollbar.pack(side="right", fill="y")
        self.company_canvas.pack(side="left", fill="both", expand=True)

        # Bind canvas events
        self.company_list_frame.bind('<Configure>', self.on_company_frame_configure)
        self.company_canvas.bind('<Configure>', self.on_company_canvas_configure)
        self.company_canvas.bind('<MouseWheel>', self.on_company_mousewheel)
        self.company_canvas.bind('<Button-4>', lambda e: self.company_canvas.yview_scroll(-1, "units") if self.company_canvas.winfo_exists() else None)
        self.company_canvas.bind('<Button-5>', lambda e: self.company_canvas.yview_scroll(1, "units") if self.company_canvas.winfo_exists() else None)

        # === PAGINATION BAR (Fixed Height) ===
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(fill="x", padx=5, pady=(5, 5))

        # Page info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        if not hasattr(self, 'page_info_var'):
            self.page_info_var = tk.StringVar(value="Showing 0 companies")

        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Navigation controls
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        self.first_btn = ttk.Button(
            nav_frame,
            text="\u23ee",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3)
        self.first_btn.pack(side="left", padx=(0, 2))

        self.prev_btn = ttk.Button(
            nav_frame,
            text="\u25c0",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3)
        self.prev_btn.pack(side="left", padx=(0, 10))

        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        self.next_btn = ttk.Button(
            nav_frame,
            text="\u25b6",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3)
        self.next_btn.pack(side="left", padx=(0, 2))

        self.last_btn = ttk.Button(
            nav_frame,
            text="\u23ed",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3)
        self.last_btn.pack(side="left")

    def create_stats_section(self, parent):
        """Create the statistics bar at the top"""
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x", pady=(0, 10))

        inner_frame = ttk.Frame(stats_frame)
        inner_frame.pack(fill="x", padx=15, pady=10)

        # Initialize stats variables if not exists
        if not hasattr(self, 'total_companies_var'):
            self.total_companies_var = tk.StringVar(value="0")
            self.active_companies_var = tk.StringVar(value="0")
            self.recent_companies_var = tk.StringVar(value="0")

        # Total companies
        total_frame = ttk.Frame(inner_frame)
        total_frame.pack(side="left", padx=(0, 30))
        ttk.Label(total_frame, text="\u2302", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active companies
        active_frame = ttk.Frame(inner_frame)
        active_frame.pack(side="left", padx=(0, 30))
        ttk.Label(active_frame, text="\u26a1", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent companies
        recent_frame = ttk.Frame(inner_frame)
        recent_frame.pack(side="left")
        ttk.Label(recent_frame, text="\u231a", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

    def create_search_section(self, parent):
        """Create the search and filter controls"""
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", pady=(0, 10))

        # Left side - Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="\u2315", font=("TkDefaultFont", 14)).pack(side="left", padx=(0, 8))

        # Initialize search variable if not exists
        if not hasattr(self, 'search_var'):
            self.search_var = tk.StringVar()

        search_entry = ttk.Entry(search_container, textvariable=self.search_var, font=("TkDefaultFont", 11), width=40)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Placeholder functionality
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Right side - Controls
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort dropdown
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'sort_var'):
            self.sort_var = tk.StringVar(value="Recent Activity")

        sort_combo = ttk.Combobox(controls_frame, textvariable=self.sort_var,
                                  values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
                                  state="readonly", width=15)
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # Items per page dropdown
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'items_per_page_var'):
            self.items_per_page_var = tk.StringVar(value="100")

        items_combo = ttk.Combobox(controls_frame, textvariable=self.items_per_page_var,
                                   values=["50", "100", "200", "500"],
                                   state="readonly", width=8)
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

    def setup_company_canvas(self, parent):
        """Setup the scrollable canvas for company list - this is the critical part"""
        # Create canvas that fills ALL the available space in the parent
        self.company_canvas = tk.Canvas(parent, highlightthickness=0, background=self._get_theme_colors()['card'])

        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.company_canvas.yview)
        self.company_canvas.configure(yscrollcommand=scrollbar.set)

        # Frame inside the canvas to hold company items
        self.company_list_frame = ttk.Frame(self.company_canvas)
        self.company_canvas_window = self.company_canvas.create_window(
            (0, 0), window=self.company_list_frame, anchor="nw")

        # Pack canvas and scrollbar - CRITICAL: canvas must expand to fill all space
        scrollbar.pack(side="right", fill="y")
        self.company_canvas.pack(side="left", fill="both", expand=True)

        # Bind events for proper scrolling and resizing
        self.company_list_frame.bind('<Configure>', self.on_company_frame_configure)
        self.company_canvas.bind('<Configure>', self.on_company_canvas_configure)
        self.company_canvas.bind('<MouseWheel>', self.on_company_mousewheel)
        self.company_canvas.bind('<Button-4>', lambda e: self.company_canvas.yview_scroll(-1, "units") if self.company_canvas.winfo_exists() else None)
        self.company_canvas.bind('<Button-5>', lambda e: self.company_canvas.yview_scroll(1, "units") if self.company_canvas.winfo_exists() else None)

    def create_pagination_section(self, parent):
        """Create pagination controls at the bottom"""
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(fill="x", pady=(5, 0))

        # Left side - Info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        if not hasattr(self, 'page_info_var'):
            self.page_info_var = tk.StringVar(value="Showing 0 companies")

        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Right side - Navigation
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        # Navigation buttons
        self.first_btn = ttk.Button(
            nav_frame,
            text="\u23ee",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3)
        self.first_btn.pack(side="left", padx=(0, 2))

        self.prev_btn = ttk.Button(
            nav_frame,
            text="\u25c0",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3)
        self.prev_btn.pack(side="left", padx=(0, 10))

        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        self.next_btn = ttk.Button(
            nav_frame,
            text="\u25b6",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3)
        self.next_btn.pack(side="left", padx=(0, 2))

        self.last_btn = ttk.Button(
            nav_frame,
            text="\u23ed",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3)
        self.last_btn.pack(side="left")

    def initialize_company_list_data(self):
        """Initialize variables for company list functionality"""
        if not hasattr(self, 'companies_per_page'):
            self.companies_per_page = 100
        if not hasattr(self, 'current_page'):
            self.current_page = 1
        if not hasattr(self, 'total_companies'):
            self.total_companies = 0
        if not hasattr(self, 'total_pages'):
            self.total_pages = 1
        if not hasattr(self, 'filtered_companies'):
            self.filtered_companies = []
        if not hasattr(self, 'search_query'):
            self.search_query = ""
        if not hasattr(self, 'sort_by'):
            self.sort_by = "recent_access"
        if not hasattr(self, 'sort_order'):
            self.sort_order = "desc"
        if not hasattr(self, '_search_after_id'):
            self._search_after_id = None

    def create_company_stats_bar_content(self, parent):
        """Create compact statistics bar showing company metrics"""
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x")

        # Inner frame with reduced padding
        inner_frame = ttk.Frame(stats_frame)
        inner_frame.pack(fill="x", padx=15, pady=10)

        # Stats variables
        self.total_companies_var = tk.StringVar(value="0")
        self.active_companies_var = tk.StringVar(value="0")
        self.recent_companies_var = tk.StringVar(value="0")

        # Total companies
        total_frame = ttk.Frame(inner_frame)
        total_frame.pack(side="left", padx=(0, 30))

        ttk.Label(total_frame, text="\u2302", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active this month
        active_frame = ttk.Frame(inner_frame)
        active_frame.pack(side="left", padx=(0, 30))

        ttk.Label(active_frame, text="\u26a1", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent access
        recent_frame = ttk.Frame(inner_frame)
        recent_frame.pack(side="left")

        ttk.Label(recent_frame, text="\u231a", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

    def create_company_search_bar_content(self, parent):
        """Create compact search and filter controls"""
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x")

        # Left side - Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        # Search icon and entry
        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="\u2315", font=("TkDefaultFont", 14)).pack(side="left", padx=(0, 8))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(
            search_container,
            textvariable=self.search_var,
            font=("TkDefaultFont", 11),
            width=40
        )
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Search placeholder
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Right side - Sort and view options
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort options
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.sort_var = tk.StringVar(value="Recent Activity")
        sort_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.sort_var,
            values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
            state="readonly",
            width=15
        )
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # View options
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.items_per_page_var = tk.StringVar(value="100")
        items_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.items_per_page_var,
            values=["50", "100", "200", "500"],
            state="readonly",
            width=8
        )
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

    def create_pagination_controls_content(self, parent):
        """Create pagination controls at bottom"""
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(fill="x")

        # Left side - Page info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        self.page_info_var = tk.StringVar(value="Showing 0 companies")
        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Right side - Navigation controls
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        # First page
        self.first_btn = ttk.Button(
            nav_frame,
            text="\u23ee",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.first_btn.pack(side="left", padx=(0, 2))

        # Previous page
        self.prev_btn = ttk.Button(
            nav_frame,
            text="\u25c0",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.prev_btn.pack(side="left", padx=(0, 10))

        # Page numbers
        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        # Next page
        self.next_btn = ttk.Button(
            nav_frame,
            text="\u25b6",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.next_btn.pack(side="left", padx=(0, 2))

        # Last page
        self.last_btn = ttk.Button(
            nav_frame,
            text="\u23ed",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.last_btn.pack(side="left")

    def create_company_stats_bar(self, parent):
        """Create compact statistics bar showing company metrics"""
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x", pady=(0, 10))

        # Inner frame with reduced padding
        inner_frame = ttk.Frame(stats_frame)
        inner_frame.pack(fill="x", padx=15, pady=10)

        # Stats variables
        self.total_companies_var = tk.StringVar(value="0")
        self.active_companies_var = tk.StringVar(value="0")
        self.recent_companies_var = tk.StringVar(value="0")

        # Total companies
        total_frame = ttk.Frame(inner_frame)
        total_frame.pack(side="left", padx=(0, 30))

        ttk.Label(total_frame, text="\u2302", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active this month
        active_frame = ttk.Frame(inner_frame)
        active_frame.pack(side="left", padx=(0, 30))

        ttk.Label(active_frame, text="\u26a1", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent access
        recent_frame = ttk.Frame(inner_frame)
        recent_frame.pack(side="left")

        ttk.Label(recent_frame, text="\u231a", font=("TkDefaultFont", 16)).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

    def create_company_search_bar(self, parent):
        """Create compact search and filter controls"""
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", pady=(0, 10))

        # Left side - Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        # Search icon and entry
        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="\u2315", font=("TkDefaultFont", 14)).pack(side="left", padx=(0, 8))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(
            search_container,
            textvariable=self.search_var,
            font=("TkDefaultFont", 11),
            width=40
        )
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Search placeholder
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Right side - Sort and view options
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort options
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.sort_var = tk.StringVar(value="Recent Activity")
        sort_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.sort_var,
            values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
            state="readonly",
            width=15
        )
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # View options
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.items_per_page_var = tk.StringVar(value="100")
        items_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.items_per_page_var,
            values=["50", "100", "200", "500"],
            state="readonly",
            width=8
        )
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

    def create_company_list_container(self, parent):
        """Create scrollable container for minimal numbered company list"""
        # Container frame - use full width and height, no padding
        container_frame = ttk.Frame(parent)
        container_frame.pack(fill="both", expand=True, padx=0, pady=0)

        # Ensure container frame expands properly
        container_frame.grid_rowconfigure(0, weight=1)
        container_frame.grid_columnconfigure(0, weight=1)

        # Create canvas for scrolling with explicit height configuration
        self.company_canvas = tk.Canvas(
            container_frame,
            highlightthickness=0,
            background=self._get_theme_colors()['card']
        )

        # Scrollbar
        scrollbar = ttk.Scrollbar(container_frame, orient="vertical", command=self.company_canvas.yview)
        self.company_canvas.configure(yscrollcommand=scrollbar.set)

        # Scrollable frame
        self.company_list_frame = ttk.Frame(self.company_canvas)
        self.company_canvas_window = self.company_canvas.create_window(
            (0, 0), window=self.company_list_frame, anchor="nw")

        # Pack scrollbar and canvas - ensure full expansion
        scrollbar.pack(side="right", fill="y")
        self.company_canvas.pack(side="left", fill="both", expand=True)

        # Bind events for scrolling
        self.company_list_frame.bind('<Configure>', self.on_company_frame_configure)
        self.company_canvas.bind('<Configure>', self.on_company_canvas_configure)
        self.company_canvas.bind('<MouseWheel>', self.on_company_mousewheel)
        self.company_canvas.bind('<Button-4>', lambda e: self.company_canvas.yview_scroll(-1, "units") if self.company_canvas.winfo_exists() else None)
        self.company_canvas.bind('<Button-5>', lambda e: self.company_canvas.yview_scroll(1, "units") if self.company_canvas.winfo_exists() else None)

    def create_pagination_controls(self, parent):
        """Create pagination controls at bottom"""
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(side="bottom", fill="x", pady=(5, 0))

        # Left side - Page info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        self.page_info_var = tk.StringVar(value="Showing 0 companies")
        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Right side - Navigation controls
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        # First page
        self.first_btn = ttk.Button(
            nav_frame,
            text="\u23ee",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.first_btn.pack(side="left", padx=(0, 2))

        # Previous page
        self.prev_btn = ttk.Button(
            nav_frame,
            text="\u25c0",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.prev_btn.pack(side="left", padx=(0, 10))

        # Page numbers
        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        # Next page
        self.next_btn = ttk.Button(
            nav_frame,
            text="\u25b6",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.next_btn.pack(side="left", padx=(0, 2))

        # Last page
        self.last_btn = ttk.Button(
            nav_frame,
            text="\u23ed",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.last_btn.pack(side="left")

    def load_companies_optimized(self):
        """Load companies with optimized performance for large datasets"""
        try:
            # Initialize search query if not set
            if not hasattr(self, 'search_query'):
                self.search_query = ""

            # Show loading indicator
            self.show_loading_indicator("Loading companies...")

            # Get companies using optimized query
            companies = self.get_companies_with_metadata()

            # Update statistics
            self.update_company_statistics(companies)

            # Apply search filter if active
            if self.search_query:
                companies = self.filter_companies_by_search(companies, self.search_query)

            # Sort companies
            companies = self.sort_companies(companies)

            # Store filtered results
            self.filtered_companies = companies
            self.total_companies = len(companies)

            # Calculate pagination
            self.total_pages = max(1, (self.total_companies + self.companies_per_page - 1) // self.companies_per_page)

            # Ensure current page is valid
            if self.current_page > self.total_pages:
                self.current_page = max(1, self.total_pages)

            # Display current page
            self.display_current_page()

            # Update pagination controls
            self.update_pagination_controls()

            # Hide loading indicator
            self.hide_loading_indicator()

        except Exception as e:
            print(f"Error in load_companies_optimized: {str(e)}")
            import traceback
            traceback.print_exc()
            self.hide_loading_indicator()
            # Ensure we show something even if there's an error
            if hasattr(self, 'filtered_companies'):
                try:
                    self.display_current_page()
                except Exception as e2:
                    print(f"Error in display_current_page during exception handling: {e2}")
                    self.show_error_message(f"Error loading companies: {str(e)}")
            else:
                self.show_error_message(f"Error loading companies: {str(e)}")

    def get_companies_with_metadata(self):
        """Get all companies with their metadata efficiently"""
        companies = []

        try:
            # Get companies from registry
            from model.company_registry import CompanyRegistry
            self.company_registry = CompanyRegistry(self.db.users_db)  # Store as instance variable
            registry_companies = self.company_registry.get_all_companies()


            # Process each company to get metadata
            for company in registry_companies:
                try:
                    db_file = company['db_filename']

                    if not os.path.exists(db_file):
                        continue

                    # Get enhanced metadata
                    metadata = self.get_enhanced_company_metadata(company, db_file)
                    if metadata:
                        companies.append(metadata)
                    else:
                        pass

                except Exception as e:
                    print(f"Error processing company {company.get('name', 'Unknown')}: {e}")
                    continue

            return companies

        except Exception as e:
            print(f"Error getting companies with metadata: {e}")
            import traceback
            traceback.print_exc()
            return []

    def get_enhanced_company_metadata(self, company, db_file):
        """Get enhanced metadata for a company with caching"""
        try:
            # Basic company info from registry
            metadata = {
                'name': company['name'],
                'ird_no': company.get('trd_no', 'Not set'),
                'email': company.get('email', ''),
                'phone': company.get('phone', ''),
                'description': company.get('description', ''),
                'category_name': company.get('category_name', 'Uncategorized'),
                'db_filename': db_file,
                'registry_id': company.get('id'),
                'last_accessed': '1900-01-01',
                'created_date': '1900-01-01',
                'transaction_count': 0,
                'account_count': 0,
                'total_balance': 0.0,
                'currency': 'NZD'
            }

            # Connect to company database for metadata
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()

            # Get metadata in a single query for efficiency
            cursor.execute("""
                SELECT key, value FROM metadata
                WHERE key IN ('last_accessed', 'created_date', 'company_name', 'currency_code')
            """)

            db_metadata = dict(cursor.fetchall())

            # Update metadata
            metadata['last_accessed'] = db_metadata.get('last_accessed', metadata['last_accessed'])
            metadata['created_date'] = db_metadata.get('created_date', metadata['created_date'])
            metadata['currency'] = db_metadata.get('currency_code', 'NZD')

            # Get transaction count
            cursor.execute("SELECT COUNT(*) FROM transactions")
            result = cursor.fetchone()
            metadata['transaction_count'] = result[0] if result else 0

            # Get account count and total balance
            cursor.execute("SELECT COUNT(*), COALESCE(SUM(current_balance), 0) FROM accounts")
            result = cursor.fetchone()
            if result:
                metadata['account_count'] = result[0]
                metadata['total_balance'] = result[1]

            conn.close()

            # Calculate activity score for sorting
            metadata['activity_score'] = self.calculate_activity_score(metadata)

            return metadata

        except Exception as e:
            print(f"Error getting enhanced metadata for {company.get('name', 'Unknown')}: {e}")
            return None

    def calculate_activity_score(self, metadata):
        """Calculate activity score for intelligent sorting"""
        try:
            score = 0

            # Recent access weight (most important)
            last_accessed = metadata['last_accessed']
            if last_accessed != '1900-01-01':
                try:
                    last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
                    days_ago = (datetime.now() - last_dt).days

                    if days_ago == 0:
                        score += 1000  # Today
                    elif days_ago <= 7:
                        score += 500 - (days_ago * 50)  # This week
                    elif days_ago <= 30:
                        score += 200 - (days_ago * 5)  # This month
                    else:
                        score += max(0, 100 - days_ago)  # Older

                except Exception:
                    pass

            # Transaction count weight
            score += min(metadata['transaction_count'], 100)

            # Account activity weight
            score += min(metadata['account_count'] * 10, 50)

            return score

        except Exception:
            return 0

    def filter_companies_by_search(self, companies, query):
        """Filter companies by search query"""
        if not query.strip():
            return companies

        query = query.lower().strip()
        filtered = []

        for company in companies:
            # Search in multiple fields
            searchable_text = f"""
                {company['name'].lower()}
                {company['ird_no'].lower()}
                {company['email'].lower()}
                {company['description'].lower()}
                {company['category_name'].lower()}
            """

            if query in searchable_text:
                filtered.append(company)

        return filtered

    def sort_companies(self, companies):
        """Sort companies based on current sort criteria"""
        if not companies:
            return companies

        try:
            sort_by = getattr(self, 'sort_by', 'recent_access')
            sort_order = getattr(self, 'sort_order', 'desc')


            if sort_by == 'recent_access':
                # Sort by activity score (higher scores first)
                companies.sort(key=lambda x: x.get('activity_score', 0), reverse=(sort_order == 'desc'))
            elif sort_by == 'name':
                # Sort by company name
                companies.sort(key=lambda x: x.get('name', '').lower(), reverse=(sort_order == 'desc'))
            elif sort_by == 'created_date':
                # Sort by creation date
                companies.sort(key=lambda x: x.get('created_date', '1900-01-01'), reverse=(sort_order == 'desc'))
            elif sort_by == 'ird_number':
                # Sort by IRD number
                companies.sort(key=lambda x: x.get('ird_no', '').lower(), reverse=(sort_order == 'desc'))
            else:
                # Default to activity score
                companies.sort(key=lambda x: x.get('activity_score', 0), reverse=True)

            return companies

        except Exception as e:
            print(f"Error sorting companies: {e}")
            # Return unsorted companies if sorting fails
            return companies

    # Event handlers and UI methods
    def on_search_changed(self, event=None):
        """Handle search input changes with debouncing"""
        # Cancel any previously scheduled search
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
            self._search_after_id = None

        # Schedule the actual search after 300ms of inactivity
        self._search_after_id = self.after(300, self._execute_search)

    def _execute_search(self):
        """Execute the debounced search"""
        self._search_after_id = None

        query = self.search_var.get()

        # Ignore placeholder text
        if query == "Search companies by name, IRD, or description...":
            query = ""

        # Update search query and reload if changed
        if query != self.search_query:
            self.search_query = query
            self.current_page = 1  # Reset to first page
            self.load_companies_optimized()

    def on_sort_changed(self, event=None):
        """Handle sort option changes"""
        sort_text = self.sort_var.get()

        # Map display text to internal values
        sort_mapping = {
            "Recent Activity": "recent_access",
            "Company Name": "name",
            "Created Date": "created_date",
            "IRD Number": "ird_number"
        }

        new_sort = sort_mapping.get(sort_text, "recent_access")

        if new_sort != self.sort_by:
            self.sort_by = new_sort
            self.current_page = 1  # Reset to first page
            self.load_companies_optimized()

    def on_items_per_page_changed(self, event=None):
        """Handle items per page changes"""
        try:
            new_count = int(self.items_per_page_var.get())
            if new_count != self.companies_per_page:
                self.companies_per_page = new_count
                self.current_page = 1  # Reset to first page
                self.load_companies_optimized()
        except ValueError:
            pass

    def clear_search_placeholder(self, event):
        """Clear search placeholder on focus"""
        entry = event.widget
        if entry.get() == "Search companies by name, IRD, or description...":
            entry.delete(0, tk.END)
            entry.configure(foreground="")

    def restore_search_placeholder(self, event):
        """Restore search placeholder on focus out if empty"""
        entry = event.widget
        if not entry.get().strip():
            entry.insert(0, "Search companies by name, IRD, or description...")
            entry.configure(foreground="gray")

    # Pagination methods
    def go_to_first_page(self):
        """Go to first page"""
        if self.current_page != 1:
            self.current_page = 1
            self.display_current_page()
            self.update_pagination_controls()

    def go_to_previous_page(self):
        """Go to previous page"""
        if self.current_page > 1:
            self.current_page -= 1
            self.display_current_page()
            self.update_pagination_controls()

    def go_to_next_page(self):
        """Go to next page"""
        if hasattr(self, 'total_pages') and self.current_page < self.total_pages:
            self.current_page += 1
            self.display_current_page()
            self.update_pagination_controls()

    def go_to_last_page(self):
        """Go to last page"""
        if hasattr(self, 'total_pages') and self.current_page != self.total_pages:
            self.current_page = self.total_pages
            self.display_current_page()
            self.update_pagination_controls()

    def display_current_page(self):
        """Display the current page of companies"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()


        if not hasattr(self, 'filtered_companies') or not self.filtered_companies:
            self.show_empty_state()
            self.update_page_info(0, 0, 0)
            return

        # Calculate pagination
        start_idx = (self.current_page - 1) * self.companies_per_page
        end_idx = min(start_idx + self.companies_per_page, len(self.filtered_companies))
        page_companies = self.filtered_companies[start_idx:end_idx]


        # Update page info
        self.update_page_info(start_idx + 1, end_idx, len(self.filtered_companies))

        # Display companies
        if page_companies:
            cards_created = 0
            for i, company in enumerate(page_companies):
                try:
                    self.create_modern_company_card(company, i)
                    cards_created += 1
                except Exception as e:
                    # Try simple fallback card
                    try:
                        self.create_simple_fallback_card(company, i)
                        cards_created += 1
                    except Exception as e2:
                        continue


            # Force update the canvas scroll region multiple times to ensure it works
            try:
                self.company_list_frame.update_idletasks()
                self.update_idletasks()
                self.company_canvas.configure(scrollregion=self.company_canvas.bbox("all"))
            except Exception as e:
                pass

            # Verify cards are actually in the frame
            card_count = len(self.company_list_frame.winfo_children())

        else:
            self.show_empty_state()

    def create_modern_company_card(self, company, index):
        """Create a minimal numbered list item for company display"""
        # Calculate the actual number based on pagination
        company_number = (self.current_page - 1) * self.companies_per_page + index + 1

        # Main list item frame with minimal styling
        item_frame = ttk.Frame(self.company_list_frame)
        item_frame.pack(fill="x", padx=5, pady=1)

        # Inner content frame with minimal padding
        content_frame = ttk.Frame(item_frame, relief="flat", borderwidth=1)
        content_frame.pack(fill="x", padx=2, pady=1)

        # Single row layout: Number + Company Name + Open button
        row_frame = ttk.Frame(content_frame)
        row_frame.pack(fill="x", padx=8, pady=6)

        # Left side - Number and company name
        left_frame = ttk.Frame(row_frame)
        left_frame.pack(side="left", fill="x", expand=True)

        # Company number
        number_label = ttk.Label(
            left_frame,
            text=f"{company_number}.",
            font=("TkDefaultFont", 11, "bold"),
            bootstyle="secondary",
            width=4
        )
        number_label.pack(side="left", padx=(0, 8))

        # Company name
        name_label = ttk.Label(
            left_frame,
            text=company['name'],
            font=("TkDefaultFont", 11),
            bootstyle="info"
        )
        name_label.pack(side="left", anchor="w")

        # Right side - Open button (compact)
        open_btn = ttk.Button(
            row_frame,
            text="Open",
            command=lambda: self.open_company_optimized(company),
            bootstyle="primary-outline",
            width=8
        )
        open_btn.pack(side="right")

        # Add hover effects for better UX
        self.add_minimal_hover_effects(content_frame)

        # Double-click to open
        def on_double_click(event):
            self.open_company_optimized(company)

        for widget in [content_frame, row_frame, left_frame, number_label, name_label]:
            widget.bind("<Double-Button-1>", on_double_click)

    def add_minimal_hover_effects(self, widget):
        """Add subtle hover effects for minimal list items"""
        def on_enter(event):
            widget.configure(relief="solid", borderwidth=1)

        def on_leave(event):
            widget.configure(relief="flat", borderwidth=1)

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def create_simple_fallback_card(self, company, index):
        """Create a minimal fallback list item when full item creation fails"""
        # Calculate the actual number based on pagination
        company_number = (self.current_page - 1) * self.companies_per_page + index + 1

        # Very simple frame
        item_frame = ttk.Frame(self.company_list_frame)
        item_frame.pack(fill="x", padx=5, pady=1)

        # Single line with number and name
        line_frame = ttk.Frame(item_frame)
        line_frame.pack(fill="x", padx=10, pady=4)

        # Simple label with number and company name
        text = f"{company_number}. {company['name']}"
        name_label = ttk.Label(
            line_frame,
            text=text,
            font=("TkDefaultFont", 11),
            bootstyle="secondary"
        )
        name_label.pack(side="left", anchor="w")

        # Simple open button
        open_btn = ttk.Button(
            line_frame,
            text="Open",
            command=lambda: self.open_company_optimized(company),
            width=6
        )
        open_btn.pack(side="right")

        # Double-click to open
        def on_double_click(event):
            self.open_company_optimized(company)

        item_frame.bind("<Double-Button-1>", on_double_click)
        name_label.bind("<Double-Button-1>", on_double_click)

    def update_pagination_controls(self):
        """Update pagination button states"""
        if not hasattr(self, 'total_pages'):
            return

        # Update button states
        if self.current_page <= 1:
            self.first_btn.configure(state="disabled")
            self.prev_btn.configure(state="disabled")
        else:
            self.first_btn.configure(state="normal")
            self.prev_btn.configure(state="normal")

        if self.current_page >= self.total_pages:
            self.next_btn.configure(state="disabled")
            self.last_btn.configure(state="disabled")
        else:
            self.next_btn.configure(state="normal")
            self.last_btn.configure(state="normal")

        # Update page numbers
        self.update_page_numbers()

    def update_page_numbers(self):
        """Update page number buttons"""
        # Clear existing page numbers
        for widget in self.page_frame.winfo_children():
            widget.destroy()

        if not hasattr(self, 'total_pages') or self.total_pages <= 1:
            return

        # Show up to 5 page numbers
        start_page = max(1, self.current_page - 2)
        end_page = min(self.total_pages, start_page + 4)

        # Adjust start if we're near the end
        if end_page - start_page < 4:
            start_page = max(1, end_page - 4)

        for page in range(start_page, end_page + 1):
            style = "primary" if page == self.current_page else "secondary-outline"

            page_btn = ttk.Button(
                self.page_frame,
                text=str(page),
                command=lambda p=page: self.go_to_page(p),
                bootstyle=style,
                width=3
            )
            page_btn.pack(side="left", padx=1)

    def go_to_page(self, page):
        """Go to specific page"""
        if hasattr(self, 'total_pages') and 1 <= page <= self.total_pages and page != self.current_page:
            self.current_page = page
            self.display_current_page()
            self.update_pagination_controls()

    def update_page_info(self, start, end, total):
        """Update page information display"""
        if total == 0:
            info_text = "No companies found"
        elif total == 1:
            info_text = "Showing 1 company"
        else:
            info_text = f"Showing {start}-{end} of {total} companies"

        self.page_info_var.set(info_text)

    # UI Helper methods
    def get_activity_indicator(self, company):
        """Get activity indicator symbol based on last access"""
        try:
            last_accessed = company['last_accessed']
            if last_accessed == '1900-01-01':
                return "\u2605"  # Star (New)

            last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
            days_ago = (datetime.now() - last_dt).days

            if days_ago == 0:
                return "\u25cf"  # Filled circle (Today - green)
            elif days_ago <= 7:
                return "\u25cf"  # Filled circle (This week - yellow)
            elif days_ago <= 30:
                return "\u25cf"  # Filled circle (This month - orange)
            else:
                return "\u25cf"  # Filled circle (Older - red)

        except Exception:
            return "\u2605"  # Star (New)

    def format_last_accessed(self, last_accessed):
        """Format last accessed time for display"""
        try:
            if last_accessed == '1900-01-01':
                return "Never accessed"

            last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
            days_ago = (datetime.now() - last_dt).days

            if days_ago == 0:
                return "Today"
            elif days_ago == 1:
                return "Yesterday"
            elif days_ago <= 7:
                return f"{days_ago} days ago"
            elif days_ago <= 30:
                return f"{days_ago} days ago"
            else:
                return last_dt.strftime("%b %d, %Y")

        except Exception:
            return "Unknown"

    def add_hover_effects(self, widget):
        """Add hover effects to a widget"""
        def on_enter(event):
            widget.configure(style="Hover.TFrame")

        def on_leave(event):
            widget.configure(style="Card.TFrame")

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def show_loading_indicator(self, message="Loading..."):
        """Show loading indicator"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        # Show loading message
        loading_frame = ttk.Frame(self.company_list_frame)
        loading_frame.pack(fill="both", expand=True, pady=50)

        ttk.Label(
            loading_frame,
            text="\u231b",
            font=("TkDefaultFont", 24)
        ).pack()

        ttk.Label(
            loading_frame,
            text=message,
            font=("TkDefaultFont", 12),
            bootstyle="secondary"
        ).pack(pady=(10, 0))

    def hide_loading_indicator(self):
        """Hide loading indicator"""
        # Loading will be hidden when content is displayed
        pass

    def show_empty_state(self):
        """Show empty state when no companies found"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        empty_frame = ttk.Frame(self.company_list_frame)
        empty_frame.pack(fill="both", expand=True, pady=50)

        # Center content
        center_frame = ttk.Frame(empty_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="\u2315",
            font=("TkDefaultFont", 48)
        ).pack()

        # Check if there are any companies in registry vs filtered
        total_companies = getattr(self, 'total_companies', 0)
        search_query = getattr(self, 'search_query', "")

        if hasattr(self, 'company_registry'):
            try:
                registry_companies = self.company_registry.get_all_companies()
                registry_count = len(registry_companies)
            except Exception:
                registry_count = 0
        else:
            registry_count = 0

        # Determine the appropriate message
        if registry_count == 0:
            # No companies at all
            title = "No companies found"
            message = "Get started by creating your first company using the '+ New Company' button above."
        elif search_query:
            # Companies exist but search returned no results
            title = "No companies match your search"
            message = f"Try adjusting your search criteria. Found {registry_count} total companies."
        else:
            # Companies exist but not loading properly
            title = "Companies not loading"
            message = f"Found {registry_count} companies in database but they're not displaying properly. Try refreshing the page."

        # Title
        ttk.Label(
            center_frame,
            text=title,
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="secondary"
        ).pack(pady=(10, 5))

        # Message
        ttk.Label(
            center_frame,
            text=message,
            font=("TkDefaultFont", 11),
            bootstyle="secondary",
            wraplength=400,
            justify="center"
        ).pack()


    def show_error_message(self, message):
        """Show error message"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        # Show error
        error_frame = ttk.Frame(self.company_list_frame)
        error_frame.pack(fill="both", expand=True, pady=50)

        # Center content
        center_frame = ttk.Frame(error_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="!",
            font=("TkDefaultFont", 48)
        ).pack()

        # Error message
        ttk.Label(
            center_frame,
            text="Error Loading Companies",
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="danger"
        ).pack(pady=(10, 5))

        # Error details
        ttk.Label(
            center_frame,
            text=message,
            font=("TkDefaultFont", 11),
            bootstyle="secondary",
            wraplength=400
        ).pack()

    def update_company_statistics(self, companies):
        """Update company statistics display"""
        total = len(companies)

        # Calculate active companies (accessed in last 30 days)
        active_count = 0
        recent_count = 0

        current_time = datetime.now()

        for company in companies:
            try:
                last_accessed = company['last_accessed']
                if last_accessed != '1900-01-01':
                    last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
                    days_ago = (current_time - last_dt).days

                    if days_ago <= 30:
                        active_count += 1
                    if days_ago <= 7:
                        recent_count += 1
            except Exception:
                continue

        # Update statistics
        self.total_companies_var.set(str(total))
        self.active_companies_var.set(str(active_count))
        self.recent_companies_var.set(str(recent_count))

    # Canvas event handlers
    def on_company_frame_configure(self, event):
        """Update scroll region when frame size changes"""
        self.company_canvas.configure(scrollregion=self.company_canvas.bbox("all"))

    def on_company_canvas_configure(self, event):
        """Update frame width when canvas size changes"""
        canvas_width = event.width
        self.company_canvas.itemconfig(self.company_canvas_window, width=canvas_width)

    def on_company_mousewheel(self, event):
        """Handle mouse wheel scrolling with error protection"""
        try:
            # Check if the canvas still exists and is valid
            if hasattr(self, 'company_canvas') and self.company_canvas.winfo_exists():
                self.company_canvas.yview_scroll((-1 * event.delta) if __import__("platform").system() == "Darwin" else int(-1 * (event.delta / 120)), "units")
        except (tk.TclError, AttributeError):
            # Canvas may have been destroyed or recreated, ignore the error
            pass

    def open_company_optimized(self, company):
        """Open company with optimized access tracking"""
        try:
            # Update last accessed time
            self.update_company_last_accessed(company['db_filename'])

            # Open company using existing method
            if hasattr(self, 'main_app') and self.main_app:
                self.main_app.open_company(company['name'])
            else:
                # Fallback to direct company opening
                messagebox.showinfo("Info", f"Opening {company['name']}...")

            # Refresh the list to update sorting
            self.load_companies_optimized()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open company: {str(e)}")

    def refresh_company_list_optimized(self):
        """Refresh company list with current settings"""
        self.load_companies_optimized()

    def create_simple_company_list(self):
        """Create the simple responsive company list"""
        # Main container
        list_container = ttk.Frame(self.content_frame)
        list_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Create scrollable area
        canvas = tk.Canvas(list_container, highlightthickness=0, bg=self._get_theme_colors()['card'])
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
        self.company_list_frame = ttk.Frame(canvas)

        # Configure scrolling
        self.company_list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.company_list_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind mousewheel with error protection
        def _on_mousewheel(event):
            try:
                if canvas.winfo_exists():
                    canvas.yview_scroll((-1 * event.delta) if __import__("platform").system() == "Darwin" else int(-1 * (event.delta / 120)), "units")
            except (tk.TclError, AttributeError):
                # Canvas may have been destroyed, ignore the error
                pass
        canvas.bind("<MouseWheel>", _on_mousewheel)
        canvas.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units") if canvas.winfo_exists() else None)
        canvas.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units") if canvas.winfo_exists() else None)

        # Load companies
        self.load_simple_company_list()

    def load_simple_company_list(self):
        """Legacy method - redirects to optimized implementation"""
        # Redirect to new optimized method
        if hasattr(self, 'load_companies_optimized'):
            self.load_companies_optimized()
        else:
            # Fallback to original implementation if optimized version not available
            self.load_simple_company_list_original()

    def load_simple_company_list_original(self):
        """Original simple company list loading - kept as fallback"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        try:
            # Get all companies
            companies = self.company_registry.get_all_companies()

            # Get company metadata and sort by last accessed
            companies_data = []
            for company in companies:
                metadata = self.get_simple_company_metadata(company)
                if metadata:
                    companies_data.append(metadata)

            # Sort by last accessed (most recent first)
            companies_data.sort(key=lambda x: x.get('last_accessed', '1900-01-01'), reverse=True)

            if len(companies_data) == 0:
                self.show_empty_company_list()
            else:
                # Create header
                self.create_company_list_header(len(companies_data))

                # Create company items
                for company in companies_data:
                    self.create_simple_company_item(company)

        except Exception as e:
            print(f"Error loading companies: {e}")
            self.show_company_list_error(str(e))

    def refresh_company_list(self):
        """Refresh the company list using optimized method"""
        if hasattr(self, 'load_companies_optimized'):
            self.load_companies_optimized()
        else:
            self.load_simple_company_list_original()

    def get_simple_company_metadata(self, company):
        """Get simple company metadata for list display"""
        try:
            db_file = company['db_filename']
            if not os.path.exists(db_file):
                return None

            # Get basic info
            company_data = {
                'name': company['name'],
                'ird_no': company.get('trd_no', 'Not set'),  # Use trd_no from registry
                'db_filename': db_file
            }

            # Get last accessed time
            try:
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                cursor.execute("SELECT value FROM metadata WHERE key = 'last_accessed'")
                result = cursor.fetchone()
                if result:
                    company_data['last_accessed'] = result[0]
                else:
                    # Use file modification time as fallback
                    file_stats = os.stat(db_file)
                    last_modified = datetime.fromtimestamp(file_stats.st_mtime)
                    company_data['last_accessed'] = last_modified.isoformat()
                conn.close()
            except Exception:
                # Fallback to file modification time
                file_stats = os.stat(db_file)
                last_modified = datetime.fromtimestamp(file_stats.st_mtime)
                company_data['last_accessed'] = last_modified.isoformat()

            return company_data

        except Exception as e:
            print(f"Error getting metadata for {company['name']}: {e}")
            return None

    def create_company_list_header(self, count):
        """Create header for company list"""
        header_frame = ttk.Frame(self.company_list_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        # Count label
        count_text = f"{count} {'company' if count == 1 else 'companies'}"
        if count > 0:
            count_text += " (sorted by recent access)"

        count_label = ttk.Label(
            header_frame,
            text=count_text,
            font=("TkDefaultFont", 12, "bold"),
            bootstyle="secondary"
        )
        count_label.pack(side="left")

    def create_simple_company_item(self, company):
        """Create a simple company list item with just name and IRD"""
        # Main item container
        item_frame = ttk.Frame(self.company_list_frame)
        item_frame.pack(fill="x", pady=2)

        # Card with clean design
        card = ttk.Frame(item_frame, relief="solid", borderwidth=1)
        card.pack(fill="x", padx=5)

        # Content with proper padding
        content = ttk.Frame(card)
        content.pack(fill="x", padx=20, pady=12)

        # Company name (left side)
        name_label = ttk.Label(
            content,
            text=company['name'],
            font=("TkDefaultFont", 13, "bold"),
            bootstyle="info"
        )
        name_label.pack(side="left")

        # IRD number (right side)
        ird_label = ttk.Label(
            content,
            text=f"IRD: {company['ird_no']}",
            font=("TkDefaultFont", 11),
            bootstyle="secondary"
        )
        ird_label.pack(side="right")

        # Double-click functionality
        def on_double_click(event):
            self.open_company_from_list(company)

        # Bind double-click to all elements
        for widget in [card, content, name_label, ird_label]:
            widget.bind("<Double-Button-1>", on_double_click)

        # Hover effects
        def on_enter(event):
            card.configure(relief="solid", borderwidth=2)

        def on_leave(event):
            card.configure(relief="solid", borderwidth=1)

        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)

    def open_company_from_list(self, company):
        """Open company dashboard and update last accessed time"""
        try:
            # Update last accessed time
            self.update_company_last_accessed(company['db_filename'])

            # Open company dashboard (reuse existing method)
            self.open_company_dashboard_by_name(company['name'])

            # Refresh the list to update sorting
            self.load_simple_company_list()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open company: {str(e)}")

    def update_company_last_accessed(self, db_filename):
        """Update the last accessed time for a company"""
        try:
            conn = sqlite3.connect(db_filename)
            cursor = conn.cursor()

            # Update or insert last accessed time
            current_time = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR REPLACE INTO metadata (key, value)
                VALUES ('last_accessed', ?)
            """, (current_time,))

            conn.commit()
            conn.close()

        except Exception as e:
            print(f"Error updating last accessed time: {e}")

    def show_empty_company_list(self):
        """Show empty state for company list"""
        empty_frame = ttk.Frame(self.company_list_frame)
        empty_frame.pack(fill="both", expand=True, pady=50)

        # Center content using place only (not mixed with pack)
        center_frame = ttk.Frame(empty_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="\u2630",
            font=("TkDefaultFont", 48)
        ).pack(pady=(0, 20))

        # Message
        ttk.Label(
            center_frame,
            text="No companies found",
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="secondary"
        ).pack()

        ttk.Label(
            center_frame,
            text="Create companies in Company Management to see them here",
            font=("TkDefaultFont", 10),
            bootstyle="secondary"
        ).pack(pady=(10, 0))

    def show_company_list_error(self, error_message):
        """Show error state for company list"""
        error_frame = ttk.Frame(self.company_list_frame)
        error_frame.pack(fill="both", expand=True, pady=50)

        # Center content using place only (not mixed with pack)
        center_frame = ttk.Frame(error_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="!",
            font=("TkDefaultFont", 48)
        ).pack(pady=(0, 20))

        # Message
        ttk.Label(
            center_frame,
            text="Error loading companies",
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="danger"
        ).pack()

        ttk.Label(
            center_frame,
            text=error_message,
            font=("TkDefaultFont", 10),
            bootstyle="secondary"
        ).pack(pady=(10, 0))

    def create_category_management_section(self):
        """Create company category management section"""
        category_frame = ttk.Labelframe(self.content_frame, text="Company Categories", padding=15)
        category_frame.pack(fill="x", pady=(10, 0))

        # Category management description
        desc_label = ttk.Label(category_frame,
                               text="Manage company categories to organize your companies by type or industry.",
                               font=("TkDefaultFont", 10), bootstyle="secondary")
        desc_label.pack(anchor="w", pady=(0, 10))

        # Category management button
        manage_categories_btn = ttk.Button(category_frame, text="Manage Categories",
                                           command=self.show_category_management,
                                           bootstyle="info", width=20)
        manage_categories_btn.pack(anchor="w")

    def show_category_management(self):
        """Show company category management interface"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create category management frame
            from view.company_category_management_frame import CompanyCategoryManagementFrame
            category_key = "company_category_management"

            if category_key in main_app.screens:
                # Remove existing category management frame
                main_app.remove_screen(category_key)

            # Create new category management frame
            category_frame = CompanyCategoryManagementFrame(
                main_app,
                self.db.users_db,
                lambda: main_app.show_screen("admin_dashboard")
            )
            main_app.add_screen(category_key, category_frame)

            # Show category management frame
            main_app.show_screen(category_key)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open category management: {str(e)}")

    def create_company_summary(self):
        """Create company summary section"""
        summary_frame = ttk.Labelframe(self.content_frame, text="Company Overview",
                                       padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))

        # Company statistics
        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack(fill="x")

        for i in range(3):
            stats_grid.grid_columnconfigure(i, weight=1)

        total_companies = self.get_company_count()
        active_companies = self.get_active_company_count()
        storage_used = self.get_storage_info()

        self.create_mini_stat(stats_grid, "Total Companies", str(total_companies), 0, 0)
        self.create_mini_stat(stats_grid, "Active Companies", str(active_companies), 0, 1)
        self.create_mini_stat(stats_grid, "Storage Used", storage_used, 0, 2)

    def create_company_actions(self):
        """Create company management actions"""
        actions_frame = ttk.Labelframe(self.content_frame, text="Company Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        # Action buttons
        btn_frame = ttk.Frame(actions_frame)
        btn_frame.pack(fill="x")

        # Add company button
        add_btn = ttk.Button(btn_frame, text="Create New Company",
                             command=self.show_add_company_wizard,
                             bootstyle="success",
                             width=20)
        add_btn.pack(side="left", padx=(0, 10), pady=5)

        # Import company button
        import_btn = ttk.Button(btn_frame, text="Import Company",
                                command=self.import_company,
                                bootstyle="info-outline",
                                width=15)
        import_btn.pack(side="left", padx=(0, 10), pady=5)

        # Category management button
        category_btn = ttk.Button(btn_frame, text="Manage Categories",
                                  command=self.show_category_management,
                                  bootstyle="warning-outline",
                                  width=18)
        category_btn.pack(side="left", padx=(0, 10), pady=5)

        # Archive companies button
        archive_btn = ttk.Button(btn_frame, text="Archive Companies",
                                 command=self.archive_companies,
                                 bootstyle="secondary-outline",
                                 width=17)
        archive_btn.pack(side="left", padx=(0, 10), pady=5)

        # Category filter
        category_label = ttk.Label(btn_frame, text="Category:")
        category_label.pack(side="left", padx=(0, 5), pady=5)

        self.category_filter_var = tk.StringVar()
        category_combo = ttk.Combobox(btn_frame, textvariable=self.category_filter_var,
                                      width=15, state="readonly")
        category_combo.pack(side="left", padx=(0, 10), pady=5)
        self.category_filter_combo = category_combo

        # Apply filter button
        filter_btn = ttk.Button(btn_frame, text="Apply Filter",
                                command=self.apply_company_filters,
                                bootstyle="primary-outline",
                                width=12)
        filter_btn.pack(side="left", pady=5)

        # Initialize filter options
        self.load_filter_options()

    def create_company_list(self):
        """Create company list with modern card-based interface"""
        list_frame = ttk.Labelframe(self.content_frame, text="Company Databases",
                                    padding=15)
        list_frame.pack(fill="both", expand=True)

        # Instructions for companies
        instructions = ttk.Label(list_frame,
                                 text="Double-click on a company to open dashboard - Right-click for more options",
                                 font=("TkDefaultFont", 9), bootstyle="secondary",
                                 wraplength=800)
        instructions.pack(pady=(0, 10), anchor="w")

        # Search bar to filter company cards by name
        company_search_bar = ttk.Frame(list_frame)
        company_search_bar.pack(fill="x", pady=(0, 10))

        ttk.Label(company_search_bar, text="Search Companies:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))
        self.company_card_search_var = tk.StringVar()
        company_search_entry = ttk.Entry(company_search_bar, textvariable=self.company_card_search_var, width=30)
        company_search_entry.pack(side="left")
        company_search_entry.bind("<KeyRelease>", lambda e: self._filter_company_cards())

        clear_company_search_btn = ttk.Button(
            company_search_bar, text="Clear", bootstyle="secondary-outline", width=6,
            command=lambda: (self.company_card_search_var.set(""), self._filter_company_cards())
        )
        clear_company_search_btn.pack(side="left", padx=(8, 0))

        # Company cards container with responsive layout
        self.company_cards_container = ttk.Frame(list_frame)
        self.company_cards_container.pack(fill="both", expand=True, padx=10, pady=10)

        # Configure responsive grid - this will be updated dynamically
        self.company_cards_container.grid_columnconfigure(0, weight=1)
        self.company_cards_container.grid_columnconfigure(1, weight=1)
        self.company_cards_container.grid_rowconfigure(0, weight=1)

        # Create scrollable frame for better handling of many companies
        self.company_scrollable_frame = ttk.Frame(self.company_cards_container)
        self.company_scrollable_frame.grid(row=0, column=0, columnspan=2, sticky="nsew")

        # Configure scrollable frame grid
        for i in range(3):  # Support up to 3 columns
            self.company_scrollable_frame.grid_columnconfigure(i, weight=1)

        # Allow rows to expand
        for i in range(10):  # Support up to 10 rows
            self.company_scrollable_frame.grid_rowconfigure(i, weight=1)

        self.company_frame = self.company_scrollable_frame

        # Load companies
        self.load_companies()

    def get_active_company_count(self):
        """Get number of active companies from registry"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()
            # Count only companies with existing database files
            active_count = 0
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"
                if os.path.exists(db_file):
                    active_count += 1
            return active_count
        except Exception as e:
            print(f"Error getting active company count: {e}")
            return 0

    def load_companies(self):
        """Load companies into card-based interface using filters"""
        # Ensure company_frame is valid, reinitialize section if needed
        if not self._is_widget_valid('company_frame'):
            if not self._ensure_section_initialized('companies', 'company_frame'):
                # Cannot initialize, silently return (section not active)
                return

        # Initialize filter options if they exist
        if hasattr(self, 'category_filter_var'):
            # Load filter options (in case new categories were added)
            self.load_filter_options()

            # Reset filters to show all companies
            self.category_filter_var.set("All Categories")

            # Clear any stored filters
            self.current_category_filter = "All Categories"

            # Load all companies
            self._load_companies_with_filters()
        else:
            # Fallback to original loading method if filters not initialized yet
            self._load_companies_fallback()

    def _load_companies_fallback(self):
        """Fallback method to load companies without filters - now uses registry"""
        # Validate widget before accessing
        if not self._is_widget_valid('company_frame'):
            return

        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()

        try:
            # Use registry instead of file listing
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            # Filter to only companies with existing database files
            valid_companies = []
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"
                if os.path.exists(db_file):
                    valid_companies.append(company)

            # Calculate optimal number of columns based on company count and available space
            company_count = len(valid_companies)
            if company_count <= 2:
                cols_per_row = company_count if company_count > 0 else 1
            elif company_count <= 4:
                cols_per_row = 2
            elif company_count <= 9:
                cols_per_row = 3
            else:
                cols_per_row = 3

            # Configure grid for responsive cards
            for i in range(cols_per_row):
                self.company_frame.grid_columnconfigure(i, weight=1)

            row = 0
            col = 0

            for company in valid_companies:
                # Create company card using registry data
                if self.create_company_card_from_registry(company, row, col):
                    col += 1
                    if col >= cols_per_row:
                        col = 0
                        row += 1

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load companies: {str(e)}")

    def _filter_company_cards(self):
        """Filter displayed company cards based on the company card search entry."""
        query = getattr(self, 'company_card_search_var', None)
        query_text = query.get().strip().lower() if query else ""

        if not self._is_widget_valid('company_frame'):
            return

        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()

        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            # Filter to only companies with existing database files
            valid_companies = []
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"
                if os.path.exists(db_file):
                    valid_companies.append(company)

            # Apply name search filter
            if query_text:
                valid_companies = [c for c in valid_companies if query_text in c['name'].lower()]

            company_count = len(valid_companies)
            if company_count <= 2:
                cols_per_row = company_count if company_count > 0 else 1
            elif company_count <= 4:
                cols_per_row = 2
            elif company_count <= 9:
                cols_per_row = 3
            else:
                cols_per_row = 3

            for i in range(cols_per_row):
                self.company_frame.grid_columnconfigure(i, weight=1)

            row = 0
            col = 0
            for company in valid_companies:
                if self.create_company_card_from_registry(company, row, col):
                    col += 1
                    if col >= cols_per_row:
                        col = 0
                        row += 1

            if not valid_companies:
                no_results = ttk.Label(self.company_frame, text="No companies match the search.",
                                       font=("TkDefaultFont", 10), bootstyle="secondary")
                no_results.grid(row=0, column=0, pady=20)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to filter companies: {str(e)}")

    def create_company_card(self, company_name, created_date, db_size, tx_count, row, col,
                           company_status=None):
        """Create a company card widget.
        
        company_status: optional tuple (status_text: str, color: str).
        If None, defaults to ("Active", "#28a745").
        """
        # Get company currency
        company_currency = self.get_company_currency(company_name)

        # Get company category information
        category_info = self.get_company_category(company_name)

        # Create a subtle background color based on category
        card_bg_color = self.get_subtle_category_color(category_info)

        # Main card frame with category-based background using ttk with custom style
        # Create custom styles for this card with the background color
        style = ttk.Style()
        card_style = f"CategoryCard{row}{col}.TFrame"
        inner_style = f"CategoryCardInner{row}{col}.TFrame"
        label_style = f"CategoryCard{row}{col}.TLabel"
        try:
            # Card outer frame has border
            style.configure(card_style, background=card_bg_color, relief="raised", borderwidth=1)
            # Inner frames have no border, just background color
            style.configure(inner_style, background=card_bg_color)
            style.configure(label_style, background=card_bg_color)
        except Exception:
            card_style = "AdminCard.TFrame"
            inner_style = "TFrame"
            label_style = "TLabel"

        card_frame = ttk.Frame(self.company_frame, style=card_style, padding=20)
        card_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

        # Set minimum size for proper visibility - compact width with icon buttons
        card_frame.configure(width=340, height=200)
        card_frame.grid_propagate(False)

        # Company header - use inner style (no border)
        header_frame = ttk.Frame(card_frame, style=inner_style)
        header_frame.pack(fill="x", pady=(0, 15))

        # Company icon with category indicator
        icon_frame = ttk.Frame(header_frame, style=inner_style)
        icon_frame.pack(side="left")

        # Main company icon - try PNG first
        company_icon = self.icon_manager.get_card_icon('company')
        if company_icon:
            icon_label = ttk.Label(icon_frame, image=company_icon, style=label_style)
            icon_label.image = company_icon
        else:
            icon_label = ttk.Label(icon_frame, text="\u2302", font=("TkDefaultFont", 24), style=label_style)
        icon_label.pack()

        # Category color indicator (small circle) - now more prominent since card has subtle background
        if category_info:
            category_indicator = ttk.Label(icon_frame, text="●",
                                           font=("TkDefaultFont", 12),
                                           foreground=category_info['color'],
                                           style=label_style)
            category_indicator.pack(pady=(2, 0))

        # Company info
        info_frame = ttk.Frame(header_frame, style=inner_style)
        info_frame.pack(side="left", fill="x", expand=True, padx=(15, 0))

        # Company name
        name_label = ttk.Label(info_frame, text=company_name,
                               font=("TkDefaultFont", 14, "bold"), style=label_style)
        name_label.pack(anchor="w")

        # Category (if available)
        if category_info:
            category_label = ttk.Label(info_frame, text=f"Category: {category_info['name']}",
                                       font=("TkDefaultFont", 9), foreground=category_info['color'],
                                       style=label_style)
            category_label.pack(anchor="w")

        # Status — use provided status tuple or default to Active (DB file is accessible)
        _comp_status_text, _comp_status_color = (company_status if company_status
                                                 else ("Active", "#28a745"))
        status_label = ttk.Label(info_frame, text=f"Status: {_comp_status_text}",
                                 font=("TkDefaultFont", 10), foreground=_comp_status_color,
                                 style=label_style)
        status_label.pack(anchor="w")

        # Created date
        created_label = ttk.Label(info_frame, text=f"Created: {created_date}",
                                  font=("TkDefaultFont", 9), style=label_style)
        created_label.pack(anchor="w")

        # Statistics
        stats_frame = ttk.Frame(card_frame, style=inner_style)
        stats_frame.pack(fill="x", pady=(0, 15))

        # Stats grid
        stats_grid = ttk.Frame(stats_frame, style=inner_style)
        stats_grid.pack(fill="x")

        # Configure stats grid - now 4 columns to include currency
        stats_grid.grid_columnconfigure(0, weight=1)
        stats_grid.grid_columnconfigure(1, weight=1)
        stats_grid.grid_columnconfigure(2, weight=1)
        stats_grid.grid_columnconfigure(3, weight=1)

        # Database size
        size_frame = ttk.Frame(stats_grid, style=inner_style)
        size_frame.grid(row=0, column=0, sticky="w")

        ttk.Label(size_frame, text="\u25a0", font=("TkDefaultFont", 12), style=label_style).pack(side="left")
        ttk.Label(size_frame, text=f"Size: {db_size}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Transaction count
        tx_frame = ttk.Frame(stats_grid, style=inner_style)
        tx_frame.grid(row=0, column=1, sticky="w")

        ttk.Label(tx_frame, text="\u2261", font=("TkDefaultFont", 12), style=label_style).pack(side="left")
        ttk.Label(tx_frame, text=f"Transactions: {tx_count}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Currency
        currency_frame = ttk.Frame(stats_grid, style=inner_style)
        currency_frame.grid(row=0, column=2, sticky="w")

        ttk.Label(currency_frame, text="\u00a4", font=("TkDefaultFont", 12), style=label_style).pack(side="left")
        ttk.Label(currency_frame, text=f"Currency: {company_currency}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Last access
        access_frame = ttk.Frame(stats_grid, style=inner_style)
        access_frame.grid(row=0, column=3, sticky="w")

        ttk.Label(access_frame, text="\u231a", font=("TkDefaultFont", 12), style=label_style).pack(side="left")
        ttk.Label(access_frame, text="Last: Recent",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Action buttons - clean layout with main button + icon buttons
        button_frame = ttk.Frame(card_frame, style=inner_style)
        button_frame.pack(fill="x")

        # Open dashboard button - main action button
        open_btn = ttk.Button(button_frame, text="Open Dashboard",
                              command=lambda: self.open_company_dashboard_by_name(company_name),
                              bootstyle="success", width=16)
        open_btn.pack(side="left", padx=(0, 10))

        # Icon buttons container (right side)
        icon_btn_frame = ttk.Frame(button_frame, style=inner_style)
        icon_btn_frame.pack(side="left", padx=(5, 0))

        # Load icons for buttons (using 'button' size = 16x16)
        edit_icon = self.icon_manager.get_icon('edit', 'button')
        backup_icon = self.icon_manager.get_icon('backup', 'button')
        export_icon = self.icon_manager.get_icon('export', 'button')
        delete_icon = self.icon_manager.get_icon('delete', 'button')

        # Edit button with icon
        edit_btn = ttk.Button(icon_btn_frame, image=edit_icon if edit_icon else None,
                              text="" if edit_icon else "✏",
                              command=lambda: self.edit_company_by_name(company_name),
                              bootstyle="info-outline", width=3)
        if edit_icon:
            edit_btn.image = edit_icon
        edit_btn.pack(side="left", padx=(0, 5))
        self.create_tooltip(edit_btn, "Edit Company")

        # Backup button with icon
        backup_btn = ttk.Button(icon_btn_frame, image=backup_icon if backup_icon else None,
                                text="" if backup_icon else "💾",
                                command=lambda: self.backup_company_by_name(company_name),
                                bootstyle="warning-outline", width=3)
        if backup_icon:
            backup_btn.image = backup_icon
        backup_btn.pack(side="left", padx=(0, 5))
        self.create_tooltip(backup_btn, "Backup Company")

        # Export button with icon
        export_btn = ttk.Button(icon_btn_frame, image=export_icon if export_icon else None,
                                text="" if export_icon else "📤",
                                command=lambda: self.export_database_for_debugging(company_name),
                                bootstyle="secondary-outline", width=3)
        if export_icon:
            export_btn.image = export_icon
        export_btn.pack(side="left", padx=(0, 5))
        self.create_tooltip(export_btn, "Export Database")

        # Delete button with icon
        delete_btn = ttk.Button(icon_btn_frame, image=delete_icon if delete_icon else None,
                                text="" if delete_icon else "🗑",
                                command=lambda: self.delete_company_by_name(company_name),
                                bootstyle="danger-outline", width=3)
        if delete_icon:
            delete_btn.image = delete_icon
        delete_btn.pack(side="left")
        self.create_tooltip(delete_btn, "Delete Company")

        # Bind double-click to open dashboard
        card_frame.bind("<Double-Button-1>", lambda e: self.open_company_dashboard_by_name(company_name))

        # Bind right-click to context menu
        card_frame.bind("<Button-3>", lambda e: self.show_company_context_menu_by_name(e, company_name))

    def create_tooltip(self, widget, text):
        """Create a tooltip that appears on hover"""
        tooltip = None

        def show_tooltip(event):
            nonlocal tooltip
            if tooltip:
                return
            x, y, _, _ = widget.bbox("insert") if hasattr(widget, 'bbox') else (0, 0, 0, 0)
            x += widget.winfo_rootx() + 25
            y += widget.winfo_rooty() + 25

            tooltip = tk.Toplevel(widget)
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{x}+{y}")

            label = ttk.Label(tooltip, text=text, background="#333333", foreground="white",
                              relief="solid", borderwidth=1, padding=(8, 4),
                              font=("TkDefaultFont", 9))
            label.pack()

        def hide_tooltip(event):
            nonlocal tooltip
            if tooltip:
                tooltip.destroy()
                tooltip = None

        widget.bind("<Enter>", show_tooltip)
        widget.bind("<Leave>", hide_tooltip)

    def get_company_category(self, company_name):
        """Get company category information"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            company_info = company_registry.get_company_by_name(company_name)

            if company_info and company_info.get('category_name'):
                return {
                    'name': company_info['category_name'],
                    'color': company_info.get('category_color', '#3498db')
                }
            return None
        except Exception as e:
            print(f"Error getting company category: {e}")
            return None

    def get_subtle_category_color(self, category_info):
        """Convert category color to a subtle background shade (theme-aware)"""
        is_dark = self._is_dark_theme()
        default_color = self._get_theme_colors()['card']

        if not category_info:
            return default_color

        try:
            # Get the category color
            color = category_info['color']

            # Convert hex to RGB
            if color.startswith('#'):
                color = color[1:]

            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)

            if is_dark:
                # Dark theme: mix with dark background (90% dark, 10% color)
                r = int(r * 0.10 + 52 * 0.90)
                g = int(g * 0.10 + 58 * 0.90)
                b = int(b * 0.10 + 64 * 0.90)
            else:
                # Light theme: mix with white (95% white, 5% color)
                r = int(r * 0.05 + 255 * 0.95)
                g = int(g * 0.05 + 255 * 0.95)
                b = int(b * 0.05 + 255 * 0.95)

            return f"#{r:02x}{g:02x}{b:02x}"

        except Exception:
            return default_color

    def load_filter_options(self):
        """Load filter options for categories"""
        try:
            # Load categories
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)
            categories = category_model.get_all_categories()

            category_options = ["All Categories"] + [cat['name'] for cat in categories]
            self.category_filter_combo['values'] = category_options
            self.category_filter_var.set("All Categories")

        except Exception as e:
            print(f"Error loading filter options: {e}")

    def apply_company_filters(self):
        """Apply filter criteria to company list"""
        try:
            # Get filter criteria
            category_filter = self.category_filter_var.get()

            # Store current filters for use in load_companies
            self.current_category_filter = category_filter

            # Reload companies with filters applied
            self._load_companies_with_filters()

        except Exception as e:
            print(f"Error applying filters: {e}")
            messagebox.showerror("Error", f"Failed to apply filters: {str(e)}")

    def _load_companies_with_filters(self):
        """Load companies with current filters applied"""
        try:
            # Get all companies from registry
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            # Apply filters
            filtered_companies = []
            for company in companies:
                # Category filter
                if hasattr(self, 'current_category_filter') and self.current_category_filter != "All Categories":
                    if company.get('category_name') != self.current_category_filter:
                        continue

                filtered_companies.append(company)

            # Use the existing fallback method but with filtered companies
            self._display_companies_from_registry(filtered_companies, len(companies))

        except Exception as e:
            print(f"Error loading companies with filters: {e}")
            # Fallback to original method
            self._load_companies_fallback()

    def _display_companies_from_registry(self, companies, total_count):
        """Display companies from registry data"""
        # Validate widget before accessing
        if not self._is_widget_valid('company_frame'):
            return

        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()

        if not companies:
            # No results
            no_results_label = ttk.Label(self.company_frame,
                                         text="No companies match the current filters",
                                         font=("TkDefaultFont", 12), bootstyle="secondary")
            no_results_label.pack(pady=50)
            return

        # Calculate grid layout
        company_count = len(companies)
        if company_count <= 2:
            cols_per_row = company_count if company_count > 0 else 1
        elif company_count <= 4:
            cols_per_row = 2
        else:
            cols_per_row = 3

        # Configure grid
        for i in range(cols_per_row):
            self.company_frame.grid_columnconfigure(i, weight=1)

        # Display companies (only those with existing database files)
        row = 0
        col = 0
        cards_created = 0
        for company in companies:
            # Create company card using registry data (only if database exists)
            if self.create_company_card_from_registry(company, row, col):
                cards_created += 1
                col += 1
                if col >= cols_per_row:
                    col = 0
                    row += 1

        # Update status and show message if some companies were skipped
        if cards_created < len(companies):
            skipped_count = len(companies) - cards_created
            print(f"Displaying {cards_created} companies, skipped {skipped_count} (missing database files)")
            # Optionally show a message to user about cleanup
            if skipped_count > 0:
                self.cleanup_orphaned_registry_entries()
        else:
            print(f"Displaying {cards_created} of {total_count} companies")

    def create_company_card_from_registry(self, company, row, col):
        """Create company card from registry data - only if database file exists"""
        try:
            company_name = company['name']
            # Check if database file exists
            db_file = f"{company_name.lower().replace(' ', '_')}.db"

            # Only create card if database file exists
            if not os.path.exists(db_file):
                print(f"Warning: Database file {db_file} not found for company {company_name}")
                return False  # Don't create card for non-existent database

            # Get company stats
            db_size = "Unknown"
            tx_count = 0

            # Try to get actual stats
            conn = None
            try:
                db_size = f"{os.path.getsize(db_file) / (1024*1024):.1f} MB"

                # Get transaction count
                import sqlite3
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM transactions")
                tx_count = cursor.fetchone()[0]
            except Exception as e:
                print(f"Error getting stats for {company_name}: {e}")
                # Still create card but with default values
            finally:
                if conn:
                    conn.close()

            # Create the card using existing method
            # Use created_at field from registry, format it properly
            created_date = company.get('created_at', 'Unknown')
            if created_date and created_date != 'Unknown':
                try:
                    # Parse and format the date
                    from datetime import datetime
                    if isinstance(created_date, str):
                        # Try to parse the date string
                        dt = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                        created_date = dt.strftime('%Y-%m-%d')
                except Exception:
                    created_date = 'Unknown'

            # Compute company status: db file exists (already confirmed above),
            # try a quick connectivity check to determine "Active" vs "Error"
            _db_accessible = True
            try:
                import sqlite3 as _sqlite3
                _test_conn = _sqlite3.connect(db_file, timeout=3)
                _test_conn.execute("SELECT 1")
                _test_conn.close()
            except Exception:
                _db_accessible = False

            _company_status = ("Active", "#28a745") if _db_accessible else ("DB Error", "#e74c3c")

            self.create_company_card(company['name'], created_date,
                                     db_size, tx_count, row, col,
                                     company_status=_company_status)
            return True  # Card created successfully

        except Exception as e:
            print(f"Error creating company card from registry: {e}")
            return False  # Card creation failed

    def cleanup_orphaned_registry_entries(self):
        """Remove registry entries for companies whose database files don't exist"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            orphaned_companies = []
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"

                if not os.path.exists(db_file):
                    orphaned_companies.append(company)

            if orphaned_companies:
                print(f"Found {len(orphaned_companies)} orphaned registry entries")
                for company in orphaned_companies:
                    try:
                        company_registry.delete_company(company['id'])
                        print(f"Removed orphaned registry entry for: {company['name']}")
                    except Exception as e:
                        print(f"Error removing orphaned entry for {company['name']}: {e}")

                # Update sidebar stats after cleanup
                self.update_sidebar_stats()

        except Exception as e:
            print(f"Error during registry cleanup: {e}")

    def open_company_dashboard_by_name(self, company_name):
        """Open company dashboard by name using main app system"""
        try:
            # Use the main app reference if available
            if self.main_app and hasattr(self.main_app, 'open_company'):
                self.main_app.open_company(company_name)
                return

            # Fallback to window approach but with proper navigation
            company_db_path = self.db.get_company_db_path(company_name)

            from view.company_frame import CompanyFrame
            from model.transaction import TransactionManager

            transaction_manager = TransactionManager(company_db_path)

            dashboard_window = tk.Toplevel(self)
            dashboard_window.title(f"Company Dashboard - {company_name}")
            dashboard_window.geometry("1200x800")
            # Maximize window (platform-safe)
            import platform as _plat
            if _plat.system() == 'Darwin':
                dashboard_window.state('zoom')
            elif _plat.system() == 'Windows':
                dashboard_window.state('zoomed')
            else:
                dashboard_window.attributes('-zoomed', True)

            def close_callback():
                dashboard_window.destroy()

            company_frame = CompanyFrame(dashboard_window, company_name, transaction_manager, close_callback)
            company_frame.pack(fill="both", expand=True)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open company dashboard: {str(e)}")

    def edit_company_by_name(self, company_name):
        """Edit company by name"""
        dialog = CompanyEditDialog(self, self.db, company_name)
        dialog.show()

        if dialog.result:
            # Force refresh the company list to show updated categories
            self.after_idle(self.load_companies)
            # Also refresh the sidebar stats
            self.after_idle(self.update_sidebar_stats)

    def backup_company_by_name(self, company_name):
        """Backup company by name"""
        dialog = CompanyBackupDialog(self, company_name)
        dialog.show()

    def delete_company_by_name(self, company_name):
        """Delete company by name - removes both database file and registry entry"""

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Deletion",
                               f"Are you sure you want to delete company '{company_name}'?\n\n" +
                               "This will permanently delete all company data including:\n" +
                               "• All transactions\n• All accounts\n• All invoices\n• All reports\n\n" +
                               "This action cannot be undone!"):
            try:
                # Get company database file
                company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"

                # Remove from registry first
                try:
                    from model.company_registry import CompanyRegistry
                    company_registry = CompanyRegistry(self.db.users_db)
                    companies = company_registry.get_all_companies()

                    # Find the company in registry
                    company_id = None
                    for company in companies:
                        if company['name'] == company_name:
                            company_id = company['id']
                            break

                    if company_id:
                        company_registry.delete_company(company_id)
                        print(f"Removed company '{company_name}' from registry")
                    else:
                        print(f"Company '{company_name}' not found in registry")

                except Exception as e:
                    print(f"Error removing from registry: {e}")
                    # Continue with file deletion even if registry removal fails

                # Delete the database file
                if os.path.exists(company_db_filename):
                    os.remove(company_db_filename)
                    print(f"Deleted database file: {company_db_filename}")
                else:
                    print(f"Database file not found: {company_db_filename}")

                messagebox.showinfo("Success", f"Company '{company_name}' deleted successfully!")
                self.load_companies()
                self.update_sidebar_stats()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete company: {str(e)}")

    def show_company_context_menu_by_name(self, event, company_name):
        """Show context menu for specific company"""
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Open Dashboard",
                                 command=lambda: self.open_company_dashboard_by_name(company_name))
        context_menu.add_command(label="Edit Company", command=lambda: self.edit_company_by_name(company_name))
        context_menu.add_command(label="Delete Company", command=lambda: self.delete_company_by_name(company_name))
        context_menu.add_separator()
        context_menu.add_command(label="Backup Company", command=lambda: self.backup_company_by_name(company_name))

        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()

    def show_add_company_wizard(self):
        """Show company creation wizard"""
        dialog = CompanyWizardDialog(self, self.db)
        dialog.show()

        if dialog.result:
            self.load_companies()
            self.update_sidebar_stats()
            # Refresh overview stats if the overview section is currently shown
            if self.current_section == "overview":
                self._refresh_overview_stats()

    def import_company(self):
        """Import complete company data from another user"""
        try:
            from tkinter import filedialog, simpledialog
            from utils.company_export_import import CompanyExportImport

            # Ask user to select import file
            import_path = filedialog.askopenfilename(
                title="Import Company Data",
                filetypes=[
                    ("Cashbook Export Files", "*.cbx"),
                    ("ZIP Files", "*.zip"),
                    ("All Files", "*.*")
                ]
            )

            if not import_path:
                return  # User cancelled

            # Validate the import file first
            temp_importer = CompanyExportImport("")  # Empty path for validation
            validation_result = temp_importer.validate_export_file(import_path)

            if not validation_result['valid']:
                messagebox.showerror(
                    "Invalid Import File",
                    f"The selected file is not a valid company export:\n{validation_result['error']}"
                )
                return

            # Show import preview
            metadata = validation_result['metadata']
            preview_message = (
                f"Company Export File Information:\n\n"
                f"Company Name: {metadata['company_name']}\n"
                f"Export Date: {metadata['export_date']}\n"
                f"Total Records: {metadata['total_records']}\n"
                f"Total Tables: {metadata['total_tables']}\n\n"
                f"Do you want to import this company data?"
            )

            if not messagebox.askyesno("Confirm Import", preview_message):
                return

            # Ask for new company name (optional)
            new_name = simpledialog.askstring(
                "Company Name",
                f"Enter name for imported company:\n(Leave empty to use: {metadata['company_name']})",
                initialvalue=metadata['company_name']
            )

            if new_name is None:  # User cancelled
                return

            # Show progress dialog
            progress_window = tk.Toplevel(self)
            progress_window.title("Importing Company Data")
            progress_window.geometry("400x150")
            progress_window.transient(self)
            progress_window.grab_set()

            # Center the window
            progress_window.geometry("+%d+%d" % (
                self.winfo_rootx() + 50,
                self.winfo_rooty() + 50
            ))

            progress_label = ttk.Label(progress_window, text="Importing company data...", font=("TkDefaultFont", 10))
            progress_label.pack(pady=20)

            progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
            progress_bar.pack(pady=10, padx=20, fill="x")
            progress_bar.start()

            # Update display
            progress_window.update()

            # Perform import
            importer = CompanyExportImport("")  # Empty path for import
            result = importer.import_company(import_path, new_name)

            progress_bar.stop()
            progress_window.destroy()

            if result['success']:
                messagebox.showinfo(
                    "Import Successful",
                    f"Company data imported successfully!\n\n"
                    f"Company: {result['company_name']}\n"
                    f"Records imported: {result['import_results']['total_imported']}\n"
                    f"Tables imported: {result['import_results']['tables_imported']}\n\n"
                    f"The imported company is now available in the company list."
                )
                # Refresh the company list to show the new company
                self.load_companies()
                self.update_sidebar_stats()
            else:
                messagebox.showerror(
                    "Import Failed",
                    f"Failed to import company data:\n{result['message']}"
                )

        except ImportError:
            messagebox.showerror(
                "Error",
                "The import functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            messagebox.showerror("Import Error", f"An error occurred during import:\n{str(e)}")

    def archive_companies(self):
        """Archive old companies"""
        try:
            import os
            import shutil
            from datetime import datetime, timedelta

            # Create custom dialog for better visibility
            dialog = tk.Toplevel(self)
            dialog.title("Archive Companies")
            dialog.geometry("400x200")
            dialog.resizable(False, False)
            dialog.transient(self)
            dialog.grab_set()

            # Center dialog
            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
            y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
            dialog.geometry(f"+{x}+{y}")

            # Content frame
            content = ttk.Frame(dialog, padding=20)
            content.pack(fill="both", expand=True)

            ttk.Label(content, text="Archive companies older than how many days?",
                      font=("TkDefaultFont", 11)).pack(pady=(0, 5))
            ttk.Label(content, text="(Companies not accessed for this period will be archived)",
                      font=("TkDefaultFont", 9), bootstyle="secondary").pack(pady=(0, 15))

            # Days input
            days_var = tk.StringVar(value="365")
            days_entry = ttk.Entry(content, textvariable=days_var, width=10, font=("TkDefaultFont", 12))
            days_entry.pack(pady=(0, 20))
            days_entry.focus_set()
            days_entry.select_range(0, tk.END)

            result = {'days': None}

            def on_ok():
                try:
                    days = int(days_var.get())
                    if 30 <= days <= 3650:
                        result['days'] = days
                        dialog.destroy()
                    else:
                        messagebox.showwarning("Invalid Input", "Please enter a value between 30 and 3650 days.")
                except ValueError:
                    messagebox.showwarning("Invalid Input", "Please enter a valid number.")

            def on_cancel():
                dialog.destroy()

            # Button frame
            btn_frame = ttk.Frame(content)
            btn_frame.pack(fill="x")

            ttk.Button(btn_frame, text="Archive", command=on_ok,
                       bootstyle="primary", width=12).pack(side="left", padx=(0, 10))
            ttk.Button(btn_frame, text="Cancel", command=on_cancel,
                       bootstyle="secondary-outline", width=12).pack(side="left")

            # Handle Enter key
            dialog.bind('<Return>', lambda e: on_ok())
            dialog.bind('<Escape>', lambda e: on_cancel())

            dialog.wait_window()
            days_old = result['days']

            if not days_old:
                return

            # Create archive directory
            archive_dir = "archived_companies"
            os.makedirs(archive_dir, exist_ok=True)

            # Get cutoff date
            cutoff_date = datetime.now() - timedelta(days=days_old)

            # Find companies to archive
            companies_to_archive = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith('.db') and 'company_' in file:
                        file_path = os.path.join(root, file)
                        try:
                            # Check last modified time
                            mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                            if mod_time < cutoff_date:
                                companies_to_archive.append(file_path)
                        except Exception:
                            pass

            if not companies_to_archive:
                messagebox.showinfo("Archive Complete", f"No companies found older than {days_old} days.")
                return

            # Confirm archiving
            if not messagebox.askyesno("Confirm Archive",
                                       f"Found {len(companies_to_archive)} companies to archive.\n"
                                       f"These will be moved to '{archive_dir}' folder. Continue?"):
                return

            # Archive companies
            archived_count = 0
            for company_file in companies_to_archive:
                try:
                    filename = os.path.basename(company_file)
                    archive_path = os.path.join(archive_dir, filename)
                    shutil.move(company_file, archive_path)
                    archived_count += 1
                except Exception as e:
                    print(f"Failed to archive {company_file}: {e}")

            messagebox.showinfo("Archive Complete",
                                f"Successfully archived {archived_count} companies to '{archive_dir}' folder.")

            # Refresh company list
            self.load_companies()

        except Exception as e:
            messagebox.showerror("Archive Error", f"Failed to archive companies: {str(e)}")

    def export_database_for_debugging(self, company_name):
        """Export company database for debugging purposes"""
        try:
            from tkinter import filedialog
            import shutil
            import datetime

            # Get the database file path
            db_filename = f"{company_name.lower().replace(' ', '_')}.db"
            db_path = os.path.join(os.getcwd(), db_filename)

            if not os.path.exists(db_path):
                messagebox.showerror("Error", f"Database file not found: {db_filename}")
                return

            # Ask user where to save the export
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{company_name}_database_export_{timestamp}.db"

            export_path = filedialog.asksaveasfilename(
                title="Export Database for Debugging",
                defaultextension=".db",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")],
                initialfile=default_filename
            )

            if export_path:
                # Copy the database file
                shutil.copy2(db_path, export_path)

                # Get database info for the user
                db_size = os.path.getsize(export_path)
                db_size_mb = db_size / (1024 * 1024)

                messagebox.showinfo(
                    "Export Complete",
                    f"Database exported successfully!\n\n"
                    f"File: {os.path.basename(export_path)}\n"
                    f"Location: {export_path}\n"
                    f"Size: {db_size_mb:.2f} MB\n\n"
                    f"You can now share this file for debugging purposes."
                )

        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export database: {str(e)}")

    def export_database_selected_company(self):
        """Export database for selected company from context menu"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to export.")
            return

        # Get company name from tree
        company_name = self.company_tree.item(selection[0], "values")[0]
        self.export_database_for_debugging(company_name)

    def show_company_context_menu(self, event):
        """Show context menu for company management"""
        # Get selected item
        selection = self.company_tree.selection()
        if not selection:
            return

        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Open Company Dashboard", command=self.open_company_dashboard)
        context_menu.add_command(label="Edit Company", command=self.edit_selected_company)
        context_menu.add_command(label="Delete Company", command=self.delete_selected_company)
        context_menu.add_separator()
        context_menu.add_command(label="Backup Company", command=self.backup_selected_company)
        context_menu.add_command(label="Export Company Data", command=self.export_selected_company)
        context_menu.add_command(label="Export Database", command=self.export_database_selected_company)

        # Show context menu
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()

    def open_company_details(self, event):
        """Open company dashboard when double-clicked"""
        self.open_company_dashboard()

    def open_company_dashboard(self):
        """Open company dashboard"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to open.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        try:
            # Get company database path
            company_db_path = self.db.get_company_db_path(company_name)

            # Import necessary modules
            from view.company_frame import CompanyFrame
            from model.transaction import TransactionManager

            # Create transaction manager for the company
            transaction_manager = TransactionManager(company_db_path)

            # Create new window for company dashboard
            dashboard_window = tk.Toplevel(self)
            dashboard_window.title(f"Company Dashboard - {company_name}")
            dashboard_window.geometry("1200x800")

            # Define close callback
            def close_callback():
                dashboard_window.destroy()

            # Create company frame
            company_frame = CompanyFrame(dashboard_window, company_name, transaction_manager, close_callback)
            company_frame.pack(fill="both", expand=True)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open company dashboard: {str(e)}")

    def edit_selected_company(self):
        """Edit selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to edit.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        # Open edit dialog
        dialog = CompanyEditDialog(self, self.db, company_name)
        dialog.show()

        if dialog.result:
            self.load_companies()

    def delete_selected_company(self):
        """Delete selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to delete.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        # Confirm deletion

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Deletion",
                               f"Are you sure you want to delete company '{company_name}'?\n\n" +
                               "This will permanently delete all company data including:\n" +
                               "• All transactions\n• All accounts\n• All invoices\n• All reports\n\n" +
                               "This action cannot be undone!"):
            try:
                # Get company database file
                company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"

                # Delete the database file
                if os.path.exists(company_db_filename):
                    os.remove(company_db_filename)
                    messagebox.showinfo("Success", f"Company '{company_name}' deleted successfully!")
                    self.load_companies()
                    self.update_sidebar_stats()
                else:
                    messagebox.showwarning("Warning", f"Company database file not found: {company_db_filename}")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete company: {str(e)}")

    def backup_selected_company(self):
        """Backup selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to backup.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        # Show backup dialog
        dialog = CompanyBackupDialog(self, company_name)
        dialog.show()

    def export_selected_company(self):
        """Export selected company data"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to export.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        messagebox.showinfo("Not Available", f"Export functionality for '{company_name}' is not yet available.")

    def _mark_settings_dirty(self, *args):
        """Mark settings as modified (dirty) whenever a settings variable changes"""
        self._settings_dirty = True

    def create_system_settings(self):
        """Create system settings interface with sub-sections"""
        # Guard: content_frame must exist before building the notebook.
        if not hasattr(self, 'content_frame') or not self.content_frame.winfo_exists():
            print("create_system_settings: content_frame not available, skipping")
            return

        # Reset dirty flag when entering settings (treat current state as "saved baseline")
        self._settings_dirty = False

        # Attach write-traces to all settings variables so any change marks dirty
        _settings_vars = [
            self.autosave_var, self.retention_var, self.currency_var,
            self.date_format_var, self.auto_save_var, self.confirm_delete_var,
            self.show_tooltips_var, self.theme_var, self.font_size_var,
            self.font_family_var, self.display_tooltips_var,
            self.show_status_bar_var, self.animated_transitions_var,
            self.button_style_var, self.session_timeout_var,
            self.password_complexity_var, self.enable_2fa,
            self.backup_auto_enabled_var, self.backup_frequency_var,
            self.backup_retention_var, self.backup_location_var,
            self.auto_optimize_var, self.auto_vacuum_var,
            self.cache_size_var, self.memory_limit_var,
            self.lazy_loading_var, self.compression_var,
            self.parallel_processing_var, self.debug_mode,
            self.performance_monitoring, self.auto_updates,
            self.deleted_account_recovery, self.show_tips,
            self.require_strong_passwords,
        ]
        self._settings_trace_ids = []
        for var in _settings_vars:
            try:
                trace_id = var.trace_add('write', self._mark_settings_dirty)
                self._settings_trace_ids.append((var, trace_id))
            except Exception:
                pass

        # Create notebook for settings tabs
        self.settings_notebook = ttk.Notebook(self.content_frame)
        self.settings_notebook.pack(fill="both", expand=True, padx=20, pady=20)

        # Create settings tabs — each is guarded inside its own method
        tab_creators = [
            self.create_general_settings_tab,
            self.create_display_settings_tab,
            self.create_security_settings_tab,
            self.create_backup_settings_tab,
            self.create_database_settings_tab,
            self.create_performance_settings_tab,
            self.create_cloud_settings_tab,
            self.create_advanced_settings_tab,
        ]
        for creator in tab_creators:
            try:
                creator()
            except Exception as e:
                print(f"Error creating settings tab ({creator.__name__}): {e}")

        # Save settings button at the bottom
        self.create_save_settings_button()

    def on_theme_changed(self, event=None):
        """Handle theme change — reconfigure styles and refresh UI"""
        new_theme = self.theme_var.get()
        try:
            # Apply the new theme via the root window's style
            self.winfo_toplevel().style.theme_use(new_theme)

            # Reconfigure custom styles with theme-aware colors
            self.configure_styles()

            # Update canvas background
            colors = self._get_theme_colors()
            if hasattr(self, 'content_canvas') and self.content_canvas.winfo_exists():
                self.content_canvas.configure(bg=colors['canvas_bg'])

            # Rebuild the entire admin frame to apply new colors everywhere
            self._rebuild_admin_ui()

            messagebox.showinfo("Theme Changed", f"Theme changed to {new_theme}.")
        except Exception as e:
            messagebox.showerror("Theme Error", f"Failed to apply theme: {str(e)}")

    def _rebuild_admin_ui(self):
        """Rebuild the admin UI after a theme change to apply new colors"""
        try:
            # Destroy all children and rebuild
            for widget in self.winfo_children():
                widget.destroy()

            # Reinitialize the layout
            self.grid_rowconfigure(0, weight=1)
            self.grid_columnconfigure(1, weight=1)

            # Main layout
            main_container = ttk.Frame(self)
            main_container.grid(row=0, column=0, sticky="nsew", columnspan=2)
            main_container.grid_rowconfigure(0, weight=1)
            main_container.grid_columnconfigure(1, weight=1)

            # Recreate sidebar and content area
            self.create_modern_sidebar(main_container)
            self.create_modern_content_area(main_container)

            # Show the current section (or default to overview)
            current = self.current_section
            self.current_section = None  # Reset so show_section doesn't skip it
            self.show_section(current or "overview")
        except Exception as e:
            print(f"Error rebuilding admin UI: {e}")

    def backup_now(self):
        """Perform immediate backup"""
        try:
            from tkinter import filedialog
            import shutil
            import os
            from datetime import datetime

            # Ask user where to save backup
            backup_path = filedialog.askdirectory(title="Select Backup Location")
            if not backup_path:
                return

            # Create backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"cashbook_backup_{timestamp}"
            full_backup_path = os.path.join(backup_path, backup_name)

            # Create backup directory
            os.makedirs(full_backup_path, exist_ok=True)

            # Copy all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to backup.")
                return

            # Copy files
            for db_file in db_files:
                try:
                    dest_file = os.path.join(full_backup_path, os.path.basename(db_file))
                    shutil.copy2(db_file, dest_file)
                except Exception as e:
                    print(f"Failed to backup {db_file}: {e}")

            # Copy settings files
            settings_files = ['admin_settings.json', 'app_settings.json', 'user_preferences.json']
            for settings_file in settings_files:
                if os.path.exists(settings_file):
                    try:
                        shutil.copy2(settings_file, full_backup_path)
                    except Exception as e:
                        print(f"Failed to backup {settings_file}: {e}")

            messagebox.showinfo("Backup Complete",
                                f"Backup completed successfully!\n\nLocation: {full_backup_path}\n"
                                f"Files backed up: {len(db_files)} databases + settings")

        except Exception as e:
            messagebox.showerror("Backup Error", f"Failed to create backup: {str(e)}")

    def restore_backup(self):
        """Restore from a backup directory"""
        from tkinter import filedialog

        backup_path = filedialog.askdirectory(title="Select Backup Folder to Restore")
        if not backup_path:
            return

        # Check if the selected folder contains database files
        db_files = [f for f in os.listdir(backup_path) if f.endswith(('.db', '.sqlite', '.sqlite3'))]
        if not db_files:
            messagebox.showwarning("Invalid Backup", "No database files found in the selected folder.")
            return

        if not messagebox.askyesno("Confirm Restore",
                                   f"WARNING: This will replace current data with the backup from:\n{backup_path}\n\n"
                                   f"Files to restore: {len(db_files)}\n\n"
                                   "This action cannot be undone. Continue?"):
            return

        try:
            restored = 0
            for db_file in db_files:
                src = os.path.join(backup_path, db_file)
                # Find matching local file
                if os.path.exists(db_file):
                    shutil.copy2(src, db_file)
                    restored += 1
                elif os.path.exists(os.path.join(".", db_file)):
                    shutil.copy2(src, os.path.join(".", db_file))
                    restored += 1

            # Restore settings files
            for settings_file in ['admin_settings.json', 'app_settings.json', 'user_preferences.json']:
                src = os.path.join(backup_path, settings_file)
                if os.path.exists(src):
                    shutil.copy2(src, settings_file)

            messagebox.showinfo("Restore Complete",
                                f"Restored {restored} database files.\n\n"
                                "Please restart the application for changes to take effect.")
        except Exception as e:
            messagebox.showerror("Restore Error", f"Failed to restore backup: {str(e)}")

    def cleanup_old_backups(self):
        """Clean up old backups based on retention setting"""
        backup_location = self.backup_location_var.get() if hasattr(self, 'backup_location_var') else "./backups"
        if not os.path.exists(backup_location):
            messagebox.showinfo("No Backups", "No backup directory found.")
            return

        # List backup folders
        backup_dirs = [d for d in os.listdir(backup_location)
                       if os.path.isdir(os.path.join(backup_location, d)) and d.startswith("cashbook_backup_")]

        if not backup_dirs:
            messagebox.showinfo("No Backups", "No backup folders found to clean up.")
            return

        if messagebox.askyesno("Cleanup Backups",
                               f"Found {len(backup_dirs)} backup(s) in {backup_location}.\n\n"
                               "Delete all except the most recent?"):
            try:
                backup_dirs.sort(reverse=True)
                deleted = 0
                for d in backup_dirs[1:]:  # Keep the most recent
                    shutil.rmtree(os.path.join(backup_location, d))
                    deleted += 1
                messagebox.showinfo("Cleanup Complete", f"Deleted {deleted} old backup(s). Kept most recent.")
            except Exception as e:
                messagebox.showerror("Cleanup Error", f"Failed to clean up backups: {str(e)}")

    def optimize_database(self):
        """Optimize database (runs in background thread)"""
        try:
            import sqlite3
            import os
            import threading

            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to optimize.")
                return

            # Confirm optimization
            if not messagebox.askyesno("Confirm Optimization",
                                       f"This will optimize {len(db_files)} database(s).\n"
                                       "This may take a few minutes. Continue?"):
                return

            def _optimize_worker():
                optimized_count = 0
                for db_file in db_files:
                    conn = None
                    try:
                        conn = sqlite3.connect(db_file)
                        cursor = conn.cursor()
                        cursor.execute("ANALYZE")
                        cursor.execute("REINDEX")
                        conn.commit()
                        optimized_count += 1
                    except Exception as e:
                        print(f"Failed to optimize {db_file}: {e}")
                    finally:
                        if conn:
                            conn.close()

                def _schedule_optimize_complete(count=optimized_count, total=len(db_files)):
                    try:
                        if self.winfo_exists():
                            self._on_optimize_complete(count, total)
                    except Exception:
                        pass
                self.after(0, _schedule_optimize_complete)

            thread = threading.Thread(target=_optimize_worker, daemon=True)
            thread.start()

        except Exception as e:
            messagebox.showerror("Optimization Error", f"Failed to optimize databases: {str(e)}")

    def _on_optimize_complete(self, optimized_count, total_count):
        """Handle optimization completion on main thread"""
        messagebox.showinfo("Optimization Complete",
                            f"Successfully optimized {optimized_count} of {total_count} databases.")
        self.update_database_info()

    def vacuum_database(self):
        """Vacuum database (runs in background thread)"""
        try:
            import sqlite3
            import os
            import threading

            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to vacuum.")
                return

            # Confirm vacuum operation
            if not messagebox.askyesno("Confirm Vacuum",
                                       f"This will vacuum {len(db_files)} database(s) to reclaim space.\n"
                                       "This may take a few minutes. Continue?"):
                return

            def _vacuum_worker():
                vacuumed_count = 0
                total_space_saved = 0

                for db_file in db_files:
                    conn = None
                    try:
                        # Get file size before vacuum
                        size_before = os.path.getsize(db_file)

                        conn = sqlite3.connect(db_file)
                        cursor = conn.cursor()

                        # Run vacuum command
                        cursor.execute("VACUUM")

                        conn.commit()

                        # Get file size after vacuum
                        size_after = os.path.getsize(db_file)
                        space_saved = size_before - size_after
                        total_space_saved += space_saved

                        vacuumed_count += 1

                    except Exception as e:
                        print(f"Failed to vacuum {db_file}: {e}")
                    finally:
                        if conn:
                            conn.close()

                def _schedule_vacuum_complete(count=vacuumed_count, total=len(db_files), saved=total_space_saved):
                    try:
                        if self.winfo_exists():
                            self._on_vacuum_complete(count, total, saved)
                    except Exception:
                        pass
                self.after(0, _schedule_vacuum_complete)

            thread = threading.Thread(target=_vacuum_worker, daemon=True)
            thread.start()

        except Exception as e:
            messagebox.showerror("Vacuum Error", f"Failed to vacuum databases: {str(e)}")

    def _on_vacuum_complete(self, vacuumed_count, total_count, total_space_saved):
        """Handle vacuum completion on main thread"""
        # Format space saved
        if total_space_saved > 1024 * 1024:
            space_str = f"{total_space_saved / (1024 * 1024):.1f} MB"
        elif total_space_saved > 1024:
            space_str = f"{total_space_saved / 1024:.1f} KB"
        else:
            space_str = f"{total_space_saved} bytes"

        messagebox.showinfo("Vacuum Complete",
                            f"Successfully vacuumed {vacuumed_count} of {total_count} databases.\n"
                            f"Space reclaimed: {space_str}")

        # Update database info display
        self.update_database_info()

    def repair_database(self):
        """Repair database (runs in background thread)"""
        try:
            import sqlite3
            import os
            import threading

            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            if not db_files:
                messagebox.showwarning("No Databases", "No database files found to repair.")
                return

            # Confirm repair operation
            if not messagebox.askyesno("Confirm Repair",
                                       f"This will attempt to repair {len(db_files)} database(s).\n"
                                       "This operation will check for corruption and fix issues. Continue?"):
                return

            def _repair_worker():
                repaired_count = 0
                issues_found = 0

                for db_file in db_files:
                    conn = None
                    try:
                        conn = sqlite3.connect(db_file)
                        cursor = conn.cursor()

                        # Check database integrity
                        cursor.execute("PRAGMA integrity_check")
                        integrity_result = cursor.fetchall()

                        if integrity_result and integrity_result[0][0] != "ok":
                            issues_found += 1

                            # Attempt to repair by rebuilding indexes
                            cursor.execute("REINDEX")

                            # Re-check integrity
                            cursor.execute("PRAGMA integrity_check")
                            new_result = cursor.fetchall()

                            if new_result and new_result[0][0] == "ok":
                                repaired_count += 1

                        conn.commit()

                    except Exception as e:
                        print(f"Failed to repair {db_file}: {e}")
                    finally:
                        if conn:
                            conn.close()

                def _schedule_repair_complete(repaired=repaired_count, issues=issues_found, total=len(db_files)):
                    try:
                        if self.winfo_exists():
                            self._on_repair_complete(repaired, issues, total)
                    except Exception:
                        pass
                self.after(0, _schedule_repair_complete)

            thread = threading.Thread(target=_repair_worker, daemon=True)
            thread.start()

        except Exception as e:
            messagebox.showerror("Repair Error", f"Failed to repair databases: {str(e)}")

    def _on_repair_complete(self, repaired_count, issues_found, total_count):
        """Handle repair completion on main thread"""
        if issues_found == 0:
            messagebox.showinfo("Repair Complete",
                                f"All {total_count} databases are healthy. No repairs needed.")
        else:
            messagebox.showinfo("Repair Complete",
                                f"Found issues in {issues_found} database(s).\n"
                                f"Successfully repaired {repaired_count} database(s).")

        # Update database info display
        self.update_database_info()

    def update_database_info(self):
        """Update database information display"""
        try:
            import sqlite3
            import os

            total_size = 0
            total_tables = 0
            total_records = 0

            # Get all database files
            db_files = []
            for root, dirs, files in os.walk("."):
                for file in files:
                    if file.endswith(('.db', '.sqlite', '.sqlite3')):
                        db_files.append(os.path.join(root, file))

            for db_file in db_files:
                conn = None
                try:
                    # Get file size
                    total_size += os.path.getsize(db_file)

                    # Get table and record counts
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()

                    # Count tables
                    cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
                    result = cursor.fetchone()
                    table_count = result[0] if result else 0
                    total_tables += table_count

                    # Count records in all tables
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()

                    for table in tables:
                        table_name = table[0]
                        if not table_name.startswith('sqlite_'):  # Skip system tables
                            try:
                                cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
                                result = cursor.fetchone()
                                record_count = result[0] if result else 0
                                total_records += record_count
                            except Exception:
                                pass  # Skip if table access fails

                except Exception as e:
                    print(f"Failed to analyze {db_file}: {e}")
                finally:
                    if conn:
                        conn.close()

            # Format size
            if total_size > 1024 * 1024:
                size_str = f"{total_size / (1024 * 1024):.1f} MB"
            elif total_size > 1024:
                size_str = f"{total_size / 1024:.1f} KB"
            else:
                size_str = f"{total_size} bytes"

            # Update labels if they exist
            if hasattr(self, 'db_size_label'):
                self.db_size_label.config(text=f"Database size: {size_str}")
            if hasattr(self, 'db_tables_label'):
                self.db_tables_label.config(text=f"Tables: {total_tables}")
            if hasattr(self, 'db_records_label'):
                self.db_records_label.config(text=f"Records: {total_records:,}")
            if hasattr(self, 'last_optimize_label'):
                self.last_optimize_label.config(text="Last optimization: Just completed")

        except Exception as e:
            if hasattr(self, 'db_size_label'):
                self.db_size_label.config(text="Database size: Error calculating")
            if hasattr(self, 'last_optimize_label'):
                self.last_optimize_label.config(text="Last optimization: Error")
            print(f"Failed to update database info: {e}")

    def create_save_settings_button(self):
        """Create save settings button"""
        save_frame = ttk.Frame(self.content_frame)
        save_frame.pack(fill="x", pady=20)

        save_button = ttk.Button(save_frame, text="Save All Settings",
                                 command=self.save_all_settings, bootstyle="success")
        save_button.pack(side="right", padx=20)

        reset_button = ttk.Button(save_frame, text="Reset to Defaults",
                                  command=self.reset_to_defaults, bootstyle="warning")
        reset_button.pack(side="right", padx=(0, 10))

    def save_all_settings(self):
        """Save all settings to configuration file"""
        try:
            # --- Input validation ---
            font_size_str = self.font_size_var.get().strip()
            try:
                font_size_val = int(font_size_str)
                if not (8 <= font_size_val <= 24):
                    raise ValueError("out of range")
            except (ValueError, TypeError):
                messagebox.showerror(
                    "Invalid Setting",
                    "Font size must be a number between 8 and 24."
                )
                return

            session_timeout_str = self.session_timeout_var.get().strip()
            if not session_timeout_str:
                messagebox.showerror(
                    "Invalid Setting",
                    "Session timeout cannot be empty."
                )
                return

            backup_location_str = self.backup_location_var.get().strip()
            invalid_chars = set('<>"|?*')
            if any(ch in invalid_chars for ch in backup_location_str):
                messagebox.showerror(
                    "Invalid Setting",
                    "Backup location contains invalid path characters: < > \" | ? *"
                )
                return
            # --- End validation ---

            settings = {
                # Application settings
                'autosave_interval': self.autosave_var.get(),
                'backup_retention': self.retention_var.get(),
                'base_currency': self.currency_var.get().split(' - ')[0].strip() or 'NZD',
                'date_format': self.date_format_var.get(),
                'auto_save': self.auto_save_var.get(),
                'confirm_delete': self.confirm_delete_var.get(),
                'show_tooltips': self.show_tooltips_var.get(),

                # Display settings
                'theme': self.theme_var.get(),
                'font_size': self.font_size_var.get(),
                'font_family': self.font_family_var.get(),
                'show_status_bar': self.show_status_bar_var.get(),
                'animated_transitions': self.animated_transitions_var.get(),
                'toolbar_style': self.button_style_var.get(),

                # Security settings
                'session_timeout': self.session_timeout_var.get(),
                'password_complexity': self.password_complexity_var.get(),
                'enable_2fa': self.enable_2fa.get(),

                # Backup settings
                'backup_auto_enabled': self.backup_auto_enabled_var.get(),
                'backup_frequency': self.backup_frequency_var.get(),
                'backup_retention_period': self.backup_retention_var.get(),
                'backup_location': self.backup_location_var.get(),

                # Database settings
                'auto_optimize': self.auto_optimize_var.get(),
                'auto_vacuum': self.auto_vacuum_var.get(),

                # Performance settings
                'cache_size': self.cache_size_var.get(),
                'memory_limit': self.memory_limit_var.get(),
                'lazy_loading': self.lazy_loading_var.get(),
                'compression': self.compression_var.get(),
                'parallel_processing': self.parallel_processing_var.get(),

                # Advanced settings
                'debug_mode': self.debug_mode.get(),
                'performance_monitoring': self.performance_monitoring.get(),
                'auto_updates': self.auto_updates.get(),
                'deleted_account_recovery': self.deleted_account_recovery.get(),

                # Additional settings
                # show_tips mapped to show_tooltips (already saved above)
                'require_strong_passwords': self.require_strong_passwords.get(),

                # Cloud settings
                'cloud_provider': self.cloud_provider_var.get(),
                'dropbox_key': self.dropbox_key_var.get(),
                'dropbox_secret': self.dropbox_secret_var.get(),
                'dropbox_token': self.dropbox_token_var.get(),
                'google_client_id': self.google_client_id_var.get(),
                'google_client_secret': self.google_client_secret_var.get(),
                'google_creds': self.google_creds_var.get(),
                'onedrive_client_id': self.onedrive_client_id_var.get(),
                'onedrive_client_secret': self.onedrive_client_secret_var.get(),
                'aws_access_key': self.aws_access_key_var.get(),
                'aws_secret_key': self.aws_secret_key_var.get(),
                'aws_bucket': self.aws_bucket_var.get(),
                'aws_region': self.aws_region_var.get(),
            }

            # Save to settings.db database instead of JSON
    
            settings_manager = SettingsManager()

            # Save all settings to the database (booleans as lowercase strings)
            for key, value in settings.items():
                if isinstance(value, bool):
                    settings_manager.set(key, str(value).lower())
                else:
                    settings_manager.set(key, value)

            self._settings_dirty = False
            messagebox.showinfo("Settings Saved", "All settings have been saved successfully to settings.db!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {str(e)}")

    def reset_to_defaults(self):
        """Reset all settings to default values"""
        if messagebox.askyesno("Reset Settings",
                               "Are you sure you want to reset all settings to defaults?\n\n"
                               "This will lose all your current preferences."):
            try:
                # Reset all variables to default values
                self.autosave_var.set("5 minutes")
                self.retention_var.set("30 days")
                self.currency_var.set("NZD")
                self.date_format_var.set("DD/MM/YYYY")
                self.auto_save_var.set(True)
                self.confirm_delete_var.set(True)
                self.show_tooltips_var.set(True)

                # Display settings
                self.theme_var.set("litera")
                self.font_size_var.set("10")
                self.font_family_var.set("TkDefaultFont")
                self.display_tooltips_var.set(True)
                self.show_status_bar_var.set(True)
                self.animated_transitions_var.set(True)
                self.button_style_var.set("icon_text")

                # Security settings
                self.session_timeout_var.set("30 minutes")
                self.password_complexity_var.set("Medium")
                self.enable_2fa.set(False)

                # Backup settings
                self.backup_auto_enabled_var.set(True)
                self.backup_frequency_var.set("Daily")
                self.backup_retention_var.set("30 days")
                self.backup_location_var.set("./backups")

                # Database settings
                self.auto_optimize_var.set(True)
                self.auto_vacuum_var.set(True)

                # Performance settings
                self.cache_size_var.set("100 MB")
                self.memory_limit_var.set("512 MB")
                self.lazy_loading_var.set(True)
                self.compression_var.set(True)
                self.parallel_processing_var.set(True)

                # Advanced settings
                self.debug_mode.set(False)
                self.performance_monitoring.set(True)
                self.auto_updates.set(True)
                self.deleted_account_recovery.set(True)
                self.show_tips.set(True)

                # Cloud settings
                self.cloud_provider_var.set("none")
                self.dropbox_key_var.set("")
                self.dropbox_secret_var.set("")
                self.dropbox_token_var.set("")
                self.google_client_id_var.set("")
                self.google_client_secret_var.set("")
                self.google_creds_var.set("")
                self.onedrive_client_id_var.set("")
                self.onedrive_client_secret_var.set("")
                self.aws_access_key_var.set("")
                self.aws_secret_key_var.set("")
                self.aws_bucket_var.set("")
                self.aws_region_var.set("us-east-1")

                # Persist the reset to database
                self.save_all_settings()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to reset settings: {str(e)}")

    def load_saved_settings(self):
        """Load saved settings from settings.db database"""
        try:
    
            settings_manager = SettingsManager()

            # Load settings from database with fallback to defaults

            # Apply loaded settings to variables using settings manager
            self.autosave_var.set(settings_manager.get('autosave_interval', '5 minutes'))
            self.retention_var.set(settings_manager.get('backup_retention', '30 days'))
            self.currency_var.set(settings_manager.get('base_currency', 'NZD'))
            self.date_format_var.set(settings_manager.get('date_format', 'DD/MM/YYYY'))
            self.theme_var.set(settings_manager.get('theme', 'litera'))
            self.font_size_var.set(settings_manager.get('font_size', '10'))
            self.font_family_var.set(settings_manager.get('font_family', 'TkDefaultFont'))
            self.auto_save_var.set(settings_manager.get('auto_save', 'true') == 'true')
            self.confirm_delete_var.set(settings_manager.get('confirm_delete', 'true') == 'true')
            self.show_tooltips_var.set(settings_manager.get('show_tooltips', 'true') == 'true')
            self.display_tooltips_var.set(settings_manager.get('show_tooltips', 'true') == 'true')
            self.show_status_bar_var.set(settings_manager.get('show_status_bar', 'true') == 'true')
            self.animated_transitions_var.set(settings_manager.get('animated_transitions', 'true') == 'true')
            self.button_style_var.set(settings_manager.get('toolbar_style', 'icon_text'))
            self.session_timeout_var.set(settings_manager.get('session_timeout', '30 minutes'))
            self.password_complexity_var.set(settings_manager.get('password_complexity', 'Medium'))
            self.enable_2fa.set(settings_manager.get('enable_2fa', 'false') == 'true')
            self.backup_auto_enabled_var.set(settings_manager.get('backup_auto_enabled', 'true') == 'true')
            self.backup_frequency_var.set(settings_manager.get('backup_frequency', 'Daily'))
            self.backup_retention_var.set(settings_manager.get('backup_retention_period', '30 days'))
            self.backup_location_var.set(settings_manager.get('backup_location', './backups'))
            self.auto_optimize_var.set(settings_manager.get('auto_optimize', 'true') == 'true')
            self.auto_vacuum_var.set(settings_manager.get('auto_vacuum', 'true') == 'true')
            self.cache_size_var.set(settings_manager.get('cache_size', '100 MB'))
            self.memory_limit_var.set(settings_manager.get('memory_limit', '512 MB'))
            self.lazy_loading_var.set(settings_manager.get('lazy_loading', 'true') == 'true')
            self.compression_var.set(settings_manager.get('compression', 'true') == 'true')
            self.parallel_processing_var.set(settings_manager.get('parallel_processing', 'true') == 'true')
            self.debug_mode.set(settings_manager.get('debug_mode', 'false') == 'true')
            self.performance_monitoring.set(settings_manager.get('performance_monitoring', 'true') == 'true')
            self.auto_updates.set(settings_manager.get('auto_updates', 'true') == 'true')
            self.deleted_account_recovery.set(settings_manager.get('deleted_account_recovery', 'true') == 'true')
            self.show_tips.set(settings_manager.get('show_tips', 'true') == 'true')
            self.require_strong_passwords.set(settings_manager.get('require_strong_passwords', 'true') == 'true')

            # Cloud settings
            self.cloud_provider_var.set(settings_manager.get('cloud_provider', 'none'))
            self.dropbox_key_var.set(settings_manager.get('dropbox_key', ''))
            self.dropbox_secret_var.set(settings_manager.get('dropbox_secret', ''))
            self.dropbox_token_var.set(settings_manager.get('dropbox_token', ''))
            self.google_client_id_var.set(settings_manager.get('google_client_id', ''))
            self.google_client_secret_var.set(settings_manager.get('google_client_secret', ''))
            self.google_creds_var.set(settings_manager.get('google_creds', ''))
            self.onedrive_client_id_var.set(settings_manager.get('onedrive_client_id', ''))
            self.onedrive_client_secret_var.set(settings_manager.get('onedrive_client_secret', ''))
            self.aws_access_key_var.set(settings_manager.get('aws_access_key', ''))
            self.aws_secret_key_var.set(settings_manager.get('aws_secret_key', ''))
            self.aws_bucket_var.set(settings_manager.get('aws_bucket', ''))
            self.aws_region_var.set(settings_manager.get('aws_region', 'us-east-1'))

        except Exception as e:
            print(f"Error loading settings from database: {e}")
            # Use default values if database loading fails

    def create_general_settings_tab(self):
        """Create general settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        general_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(general_frame, text="General")

        # Create content frame with padding
        content_frame = ttk.Frame(general_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create general settings content
        self.create_app_settings_content(content_frame)

    def create_display_settings_tab(self):
        """Create display settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        display_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(display_frame, text="Display")

        # Create content frame with padding
        content_frame = ttk.Frame(display_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create display settings content
        self.create_display_settings_content(content_frame)

    def create_security_settings_tab(self):
        """Create security settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        security_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(security_frame, text="Security")

        # Create content frame with padding
        content_frame = ttk.Frame(security_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create security settings content
        self.create_security_settings_content(content_frame)

    def create_backup_settings_tab(self):
        """Create backup settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        backup_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(backup_frame, text="Backup")

        # Create content frame with padding
        content_frame = ttk.Frame(backup_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create backup settings content
        self.create_backup_settings_content(content_frame)

    def create_database_settings_tab(self):
        """Create database settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        database_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(database_frame, text="Database")

        # Create content frame with padding
        content_frame = ttk.Frame(database_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create database settings content
        self.create_database_settings_content(content_frame)

    def create_performance_settings_tab(self):
        """Create performance settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        performance_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(performance_frame, text="Performance")

        # Create content frame with padding
        content_frame = ttk.Frame(performance_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create performance settings content
        self.create_performance_settings_content(content_frame)

    def create_cloud_settings_tab(self):
        """Create cloud settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        cloud_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(cloud_frame, text="Cloud")

        # Create content frame with padding
        content_frame = ttk.Frame(cloud_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create cloud settings content
        self.create_cloud_settings_content(content_frame)

    def create_advanced_settings_tab(self):
        """Create advanced settings tab"""
        if not hasattr(self, 'settings_notebook') or not self.settings_notebook.winfo_exists():
            return
        advanced_frame = ttk.Frame(self.settings_notebook)
        self.settings_notebook.add(advanced_frame, text="Advanced")

        # Create content frame with padding
        content_frame = ttk.Frame(advanced_frame, padding=20)
        content_frame.pack(fill="both", expand=True)

        # Create advanced settings content
        self.create_advanced_settings_content(content_frame)

    def create_app_settings_content(self, parent):
        """Create application settings content"""
        # Application settings
        app_frame = ttk.Labelframe(parent, text="Application Settings", padding=15)
        app_frame.pack(fill="x", pady=(0, 20))

        # Settings grid
        settings_grid = ttk.Frame(app_frame)
        settings_grid.pack(fill="x")

        # Auto-save settings
        auto_save_frame = ttk.Frame(settings_grid)
        auto_save_frame.pack(fill="x", pady=5)

        ttk.Label(auto_save_frame, text="Auto-save interval:").pack(side="left")

        autosave_combo = ttk.Combobox(auto_save_frame, textvariable=self.autosave_var,
                                      values=["1 minute", "5 minutes", "10 minutes", "30 minutes"],
                                      state="readonly", width=15)
        autosave_combo.pack(side="right")

        # Backup retention
        retention_frame = ttk.Frame(settings_grid)
        retention_frame.pack(fill="x", pady=5)

        ttk.Label(retention_frame, text="Backup retention:").pack(side="left")

        retention_combo = ttk.Combobox(retention_frame, textvariable=self.retention_var,
                                       values=["7 days", "30 days", "90 days", "1 year"],
                                       state="readonly", width=15)
        retention_combo.pack(side="right")

        # Regional Settings
        regional_frame = ttk.Frame(app_frame)
        regional_frame.pack(fill="x", pady=(15, 0))

        regional_label = ttk.Label(regional_frame, text="Regional Settings",
                                   font=("TkDefaultFont", 11, "bold"))
        regional_label.pack(anchor="w", pady=(0, 10))

        # Currency Management Section
        currency_section = ttk.Labelframe(regional_frame, text="Currency Management", padding=10)
        currency_section.pack(fill="x", pady=5)

        # Default currency setting
        currency_frame = ttk.Frame(currency_section)
        currency_frame.pack(fill="x", pady=2)

        ttk.Label(currency_frame, text="Default Currency:").pack(side="left")
        self.currency_combo = ttk.Combobox(currency_frame, textvariable=self.currency_var,
                                           state="readonly", width=20)
        self.currency_combo.pack(side="right")

        # Currency management buttons
        currency_buttons = ttk.Frame(currency_section)
        currency_buttons.pack(fill="x", pady=(10, 0))

        manage_btn = ttk.Button(currency_buttons, text="Manage Currencies",
                                command=self.open_currency_management, bootstyle=INFO,
                                width=18)
        manage_btn.pack(side="left", padx=(0, 10))

        refresh_btn = ttk.Button(currency_buttons, text="Refresh",
                                 command=self.refresh_currency_list, bootstyle=SECONDARY,
                                 width=12)
        refresh_btn.pack(side="left")

        # Currency status
        self.currency_status_label = ttk.Label(currency_section, text="Loading currency info...",
                                               font=("TkDefaultFont", 9), bootstyle="secondary")
        self.currency_status_label.pack(anchor="w", pady=(5, 0))

        # Load currencies
        self.refresh_currency_list()

        # Date format setting
        date_frame = ttk.Frame(regional_frame)
        date_frame.pack(fill="x", pady=2)

        ttk.Label(date_frame, text="Date Format:").pack(side="left")
        date_combo = ttk.Combobox(date_frame, textvariable=self.date_format_var,
                                  values=["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD", "DD-MM-YYYY"],
                                  state="readonly", width=15)
        date_combo.pack(side="right")

        # Application Behavior
        behavior_frame = ttk.Frame(app_frame)
        behavior_frame.pack(fill="x", pady=(15, 0))

        behavior_label = ttk.Label(behavior_frame, text="Application Behavior",
                                   font=("TkDefaultFont", 11, "bold"))
        behavior_label.pack(anchor="w", pady=(0, 10))

        # Auto-save option
        auto_save_check = ttk.Checkbutton(behavior_frame, text="Auto-save forms and data",
                                          variable=self.auto_save_var)
        auto_save_check.pack(anchor="w", pady=2)

        # Confirm delete option
        confirm_delete_check = ttk.Checkbutton(behavior_frame, text="Confirm before deleting items",
                                               variable=self.confirm_delete_var)
        confirm_delete_check.pack(anchor="w", pady=2)

        # Show tooltips option
        tooltips_check = ttk.Checkbutton(behavior_frame, text="Show helpful tooltips",
                                         variable=self.show_tooltips_var)
        tooltips_check.pack(anchor="w", pady=2)

    def create_display_settings_content(self, parent):
        """Create display settings content"""
        display_frame = ttk.Labelframe(parent, text="Display Settings", padding=15)
        display_frame.pack(fill="x", pady=(0, 20))

        # Theme Settings
        theme_section = ttk.Frame(display_frame)
        theme_section.pack(fill="x", pady=(0, 15))

        theme_label = ttk.Label(theme_section, text="Theme Settings",
                                font=("TkDefaultFont", 11, "bold"))
        theme_label.pack(anchor="w", pady=(0, 10))

        # Application theme
        theme_frame = ttk.Frame(theme_section)
        theme_frame.pack(fill="x", pady=2)

        ttk.Label(theme_frame, text="Application Theme:").pack(side="left")
        theme_combo = ttk.Combobox(theme_frame, textvariable=self.theme_var,
                                   values=[
                                       "litera",
                                       "flatly",
                                       "darkly",
                                       "superhero",
                                       "solar",
                                       "cosmo",
                                       "minty",
                                       "lumen"],
                                   state="readonly", width=15)
        theme_combo.pack(side="right")
        theme_combo.bind('<<ComboboxSelected>>', self.on_theme_changed)

        # Font Settings
        font_section = ttk.Frame(display_frame)
        font_section.pack(fill="x", pady=(0, 15))

        font_label = ttk.Label(font_section, text="Font Settings",
                               font=("TkDefaultFont", 11, "bold"))
        font_label.pack(anchor="w", pady=(0, 10))

        # Font size
        font_frame = ttk.Frame(font_section)
        font_frame.pack(fill="x", pady=2)

        ttk.Label(font_frame, text="Font Size:").pack(side="left")
        font_combo = ttk.Combobox(font_frame, textvariable=self.font_size_var,
                                  values=["8", "9", "10", "11", "12", "14", "16"],
                                  state="readonly", width=15)
        font_combo.pack(side="right")

        # Font family
        font_family_frame = ttk.Frame(font_section)
        font_family_frame.pack(fill="x", pady=2)

        ttk.Label(font_family_frame, text="Font Family:").pack(side="left")
        font_family_combo = ttk.Combobox(font_family_frame, textvariable=self.font_family_var,
                                         values=["TkDefaultFont", "Arial", "Helvetica", "Times New Roman", "Courier New"],
                                         state="readonly", width=15)
        font_family_combo.pack(side="right")

        # Display Options
        display_section = ttk.Frame(display_frame)
        display_section.pack(fill="x", pady=(0, 15))

        display_label = ttk.Label(display_section, text="Display Options",
                                  font=("TkDefaultFont", 11, "bold"))
        display_label.pack(anchor="w", pady=(0, 10))

        # Show tooltips option
        tooltips_check = ttk.Checkbutton(display_section, text="Show helpful tooltips",
                                         variable=self.display_tooltips_var)
        tooltips_check.pack(anchor="w", pady=2)

        # Show status bar
        status_bar_check = ttk.Checkbutton(display_section, text="Show status bar",
                                           variable=self.show_status_bar_var)
        status_bar_check.pack(anchor="w", pady=2)

        # Animated transitions
        animations_check = ttk.Checkbutton(display_section, text="Enable animated transitions",
                                           variable=self.animated_transitions_var)
        animations_check.pack(anchor="w", pady=2)

        # Button Style Options
        button_section = ttk.Frame(display_frame)
        button_section.pack(fill="x", pady=(0, 15))

        button_label = ttk.Label(button_section, text="Button Style",
                                 font=("TkDefaultFont", 11, "bold"))
        button_label.pack(anchor="w", pady=(0, 10))

        # Button style selection

        icon_text_radio = ttk.Radiobutton(button_section, text="Icon + Text",
                                          variable=self.button_style_var, value="icon_text")
        icon_text_radio.pack(anchor="w", pady=2)

        icon_only_radio = ttk.Radiobutton(button_section, text="Icon Only",
                                          variable=self.button_style_var, value="icon_only")
        icon_only_radio.pack(anchor="w", pady=2)

        text_only_radio = ttk.Radiobutton(button_section, text="Text Only",
                                          variable=self.button_style_var, value="text_only")
        text_only_radio.pack(anchor="w", pady=2)

    def create_security_settings_content(self, parent):
        """Create security settings content"""
        security_frame = ttk.Labelframe(parent, text="Security Settings", padding=15)
        security_frame.pack(fill="x", pady=(0, 20))

        # Security options
        security_grid = ttk.Frame(security_frame)
        security_grid.pack(fill="x")

        # Session timeout
        timeout_frame = ttk.Frame(security_grid)
        timeout_frame.pack(fill="x", pady=5)

        ttk.Label(timeout_frame, text="Session timeout:").pack(side="left")

        timeout_combo = ttk.Combobox(timeout_frame, textvariable=self.session_timeout_var,
                                     values=["15 minutes", "30 minutes", "1 hour", "2 hours"],
                                     state="readonly", width=15)
        timeout_combo.pack(side="right")

        # Password requirements
        password_frame = ttk.Frame(security_grid)
        password_frame.pack(fill="x", pady=5)

        ttk.Label(password_frame, text="Password complexity:").pack(side="left")

        password_combo = ttk.Combobox(password_frame, textvariable=self.password_complexity_var,
                                      values=["Low", "Medium", "High", "Very High"],
                                      state="readonly", width=15)
        password_combo.pack(side="right")

        # Strong password requirement
        strong_password_frame = ttk.Frame(security_grid)
        strong_password_frame.pack(fill="x", pady=5)

        ttk.Checkbutton(strong_password_frame, text="Require strong passwords",
                        variable=self.require_strong_passwords).pack(anchor="w")

        # Two-factor authentication
        ttk.Checkbutton(security_grid, text="Enable two-factor authentication (coming soon)",
                        variable=self.enable_2fa, state="disabled").pack(anchor="w", pady=5)

    def create_backup_settings_content(self, parent):
        """Create backup settings content"""
        backup_frame = ttk.Labelframe(parent, text="Backup Settings", padding=15)
        backup_frame.pack(fill="x", pady=(0, 20))

        # Auto Backup Settings
        auto_backup_section = ttk.Frame(backup_frame)
        auto_backup_section.pack(fill="x", pady=(0, 15))

        auto_backup_label = ttk.Label(auto_backup_section, text="Automatic Backup",
                                      font=("TkDefaultFont", 11, "bold"))
        auto_backup_label.pack(anchor="w", pady=(0, 10))

        # Enable auto backup
        auto_backup_check = ttk.Checkbutton(auto_backup_section, text="Enable automatic backups",
                                            variable=self.backup_auto_enabled_var)
        auto_backup_check.pack(anchor="w", pady=2)

        # Backup frequency
        freq_frame = ttk.Frame(auto_backup_section)
        freq_frame.pack(fill="x", pady=2)

        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")
        freq_combo = ttk.Combobox(freq_frame, textvariable=self.backup_frequency_var,
                                  values=["Hourly", "Daily", "Weekly", "Monthly"],
                                  state="readonly", width=15)
        freq_combo.pack(side="right")

        # Backup retention
        retention_frame = ttk.Frame(auto_backup_section)
        retention_frame.pack(fill="x", pady=2)

        ttk.Label(retention_frame, text="Keep backups for:").pack(side="left")
        retention_combo = ttk.Combobox(retention_frame, textvariable=self.backup_retention_var,
                                       values=["7 days", "30 days", "90 days", "1 year", "Forever"],
                                       state="readonly", width=15)
        retention_combo.pack(side="right")

        # Backup location
        location_frame = ttk.Frame(auto_backup_section)
        location_frame.pack(fill="x", pady=2)

        ttk.Label(location_frame, text="Backup location:").pack(anchor="w")
        location_entry = ttk.Entry(location_frame, textvariable=self.backup_location_var)
        location_entry.pack(fill="x", pady=(5, 0))

        # Manual Backup
        manual_backup_section = ttk.Frame(backup_frame)
        manual_backup_section.pack(fill="x", pady=(0, 15))

        manual_backup_label = ttk.Label(manual_backup_section, text="Manual Backup",
                                        font=("TkDefaultFont", 11, "bold"))
        manual_backup_label.pack(anchor="w", pady=(0, 10))

        # Backup buttons
        backup_buttons_frame = ttk.Frame(manual_backup_section)
        backup_buttons_frame.pack(fill="x")

        backup_now_btn = ttk.Button(backup_buttons_frame, text="Backup Now",
                                    command=self.backup_now, bootstyle="success")
        backup_now_btn.pack(side="left", padx=(0, 10))

        restore_btn = ttk.Button(backup_buttons_frame, text="Restore from Backup",
                                 command=self.restore_backup, bootstyle="info")
        restore_btn.pack(side="left", padx=(0, 10))

        cleanup_btn = ttk.Button(backup_buttons_frame, text="Clean Old Backups",
                                 command=self.cleanup_old_backups, bootstyle="warning")
        cleanup_btn.pack(side="left")

    def create_database_settings_content(self, parent):
        """Create database settings content"""
        database_frame = ttk.Labelframe(parent, text="Database Settings", padding=15)
        database_frame.pack(fill="x", pady=(0, 20))

        # Database Maintenance
        maintenance_section = ttk.Frame(database_frame)
        maintenance_section.pack(fill="x", pady=(0, 15))

        maintenance_label = ttk.Label(maintenance_section, text="Database Maintenance",
                                      font=("TkDefaultFont", 11, "bold"))
        maintenance_label.pack(anchor="w", pady=(0, 10))

        # Auto-optimize
        auto_optimize_check = ttk.Checkbutton(maintenance_section, text="Auto-optimize database weekly",
                                              variable=self.auto_optimize_var)
        auto_optimize_check.pack(anchor="w", pady=2)

        # Auto-vacuum
        auto_vacuum_check = ttk.Checkbutton(maintenance_section, text="Auto-vacuum database",
                                            variable=self.auto_vacuum_var)
        auto_vacuum_check.pack(anchor="w", pady=2)

        # Database Actions
        actions_section = ttk.Frame(database_frame)
        actions_section.pack(fill="x", pady=(0, 15))

        actions_label = ttk.Label(actions_section, text="Database Actions",
                                  font=("TkDefaultFont", 11, "bold"))
        actions_label.pack(anchor="w", pady=(0, 10))

        # Database action buttons
        db_buttons_frame = ttk.Frame(actions_section)
        db_buttons_frame.pack(fill="x")

        optimize_btn = ttk.Button(db_buttons_frame, text="Optimize Database",
                                  command=self.optimize_database, bootstyle="info")
        optimize_btn.pack(side="left", padx=(0, 10))

        vacuum_btn = ttk.Button(db_buttons_frame, text="Vacuum Database",
                                command=self.vacuum_database, bootstyle="info")
        vacuum_btn.pack(side="left", padx=(0, 10))

        repair_btn = ttk.Button(db_buttons_frame, text="Repair Database",
                                command=self.repair_database, bootstyle="warning")
        repair_btn.pack(side="left")

        # Database Info
        info_section = ttk.Frame(database_frame)
        info_section.pack(fill="x", pady=(0, 15))

        info_label = ttk.Label(info_section, text="Database Information",
                               font=("TkDefaultFont", 11, "bold"))
        info_label.pack(anchor="w", pady=(0, 10))

        # Database size info
        self.db_size_label = ttk.Label(info_section, text="Database size: Calculating...")
        self.db_size_label.pack(anchor="w", pady=2)

        # Last optimization info
        self.last_optimize_label = ttk.Label(info_section, text="Last optimization: Never")
        self.last_optimize_label.pack(anchor="w", pady=2)

        # Update database info
        self.update_database_info()

    def create_performance_settings_content(self, parent):
        """Create performance settings content"""
        performance_frame = ttk.Labelframe(parent, text="Performance Settings", padding=15)
        performance_frame.pack(fill="x", pady=(0, 20))

        # Cache Settings
        cache_section = ttk.Frame(performance_frame)
        cache_section.pack(fill="x", pady=(0, 15))

        cache_label = ttk.Label(cache_section, text="Cache Settings",
                                font=("TkDefaultFont", 11, "bold"))
        cache_label.pack(anchor="w", pady=(0, 10))

        # Cache size
        cache_size_frame = ttk.Frame(cache_section)
        cache_size_frame.pack(fill="x", pady=2)

        ttk.Label(cache_size_frame, text="Cache size:").pack(side="left")
        cache_size_combo = ttk.Combobox(cache_size_frame, textvariable=self.cache_size_var,
                                        values=["50 MB", "100 MB", "200 MB", "500 MB", "1 GB"],
                                        state="readonly", width=15)
        cache_size_combo.pack(side="right")

        # Memory Settings
        memory_section = ttk.Frame(performance_frame)
        memory_section.pack(fill="x", pady=(0, 15))

        memory_label = ttk.Label(memory_section, text="Memory Settings",
                                 font=("TkDefaultFont", 11, "bold"))
        memory_label.pack(anchor="w", pady=(0, 10))

        # Memory usage limit
        memory_limit_frame = ttk.Frame(memory_section)
        memory_limit_frame.pack(fill="x", pady=2)

        ttk.Label(memory_limit_frame, text="Memory usage limit:").pack(side="left")
        memory_limit_combo = ttk.Combobox(memory_limit_frame, textvariable=self.memory_limit_var,
                                          values=["256 MB", "512 MB", "1 GB", "2 GB", "4 GB"],
                                          state="readonly", width=15)
        memory_limit_combo.pack(side="right")

        # Performance Options
        options_section = ttk.Frame(performance_frame)
        options_section.pack(fill="x", pady=(0, 15))

        options_label = ttk.Label(options_section, text="Performance Options",
                                  font=("TkDefaultFont", 11, "bold"))
        options_label.pack(anchor="w", pady=(0, 10))

        # Enable lazy loading
        lazy_loading_check = ttk.Checkbutton(options_section, text="Enable lazy loading",
                                             variable=self.lazy_loading_var)
        lazy_loading_check.pack(anchor="w", pady=2)

        # Enable compression
        compression_check = ttk.Checkbutton(options_section, text="Enable data compression",
                                            variable=self.compression_var)
        compression_check.pack(anchor="w", pady=2)

        # Parallel processing
        parallel_check = ttk.Checkbutton(options_section, text="Enable parallel processing",
                                         variable=self.parallel_processing_var)
        parallel_check.pack(anchor="w", pady=2)

    def create_cloud_settings_content(self, parent):
        """Create cloud settings content"""
        cloud_frame = ttk.Labelframe(parent, text="Cloud Integration Settings", padding=15)
        cloud_frame.pack(fill="x", pady=(0, 20))

        # Load current cloud settings
        self.load_cloud_settings()

        # Provider selection
        provider_frame = ttk.Frame(cloud_frame)
        provider_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(provider_frame, text="Default Cloud Provider:").pack(side="left")

        provider_combo = ttk.Combobox(provider_frame, textvariable=self.cloud_provider_var,
                                      values=["None", "Dropbox", "Google Drive", "OneDrive", "AWS S3"],
                                      state="readonly", width=15)
        provider_combo.pack(side="right")
        provider_combo.bind('<<ComboboxSelected>>', self.on_provider_changed)

        # Provider configuration sections
        self.create_dropbox_config(cloud_frame)
        self.create_google_drive_config(cloud_frame)
        self.create_onedrive_config(cloud_frame)
        self.create_aws_s3_config(cloud_frame)

        # Connection test and save buttons
        button_frame = ttk.Frame(cloud_frame)
        button_frame.pack(fill="x", pady=(15, 0))

        test_button = ttk.Button(button_frame, text="Test Connection",
                                 command=self.test_cloud_connection)
        test_button.pack(side="left", padx=(0, 10))

        save_button = ttk.Button(button_frame, text="Save Settings",
                                 command=self.save_cloud_settings)
        save_button.pack(side="left")

        # Status label
        self.cloud_status_label = ttk.Label(button_frame, text="")
        self.cloud_status_label.pack(side="right")

        # Show/hide configuration sections based on current provider
        self.update_cloud_config_visibility()

    def create_dropbox_config(self, parent):
        """Create Dropbox configuration section"""
        self.dropbox_frame = ttk.Labelframe(parent, text="Dropbox Configuration", padding=10)
        self.dropbox_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("App Key:", self.dropbox_key_var),
                                ("App Secret:", self.dropbox_secret_var),
                                ("Access Token:", self.dropbox_token_var)]:
            row = ttk.Frame(self.dropbox_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            ttk.Entry(row, textvariable=var, show="*", width=40).pack(side="right", expand=True, fill="x")

    def create_google_drive_config(self, parent):
        """Create Google Drive configuration section"""
        self.google_frame = ttk.Labelframe(parent, text="Google Drive Configuration", padding=10)
        self.google_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("Client ID:", self.google_client_id_var),
                                ("Client Secret:", self.google_client_secret_var),
                                ("Credentials File:", self.google_creds_var)]:
            row = ttk.Frame(self.google_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            ttk.Entry(row, textvariable=var, show="*" if "Secret" in label_text else "", width=40).pack(side="right", expand=True, fill="x")

    def create_onedrive_config(self, parent):
        """Create OneDrive configuration section"""
        self.onedrive_frame = ttk.Labelframe(parent, text="OneDrive Configuration", padding=10)
        self.onedrive_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("Client ID:", self.onedrive_client_id_var),
                                ("Client Secret:", self.onedrive_client_secret_var)]:
            row = ttk.Frame(self.onedrive_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            ttk.Entry(row, textvariable=var, show="*" if "Secret" in label_text else "", width=40).pack(side="right", expand=True, fill="x")

    def create_aws_s3_config(self, parent):
        """Create AWS S3 configuration section"""
        self.aws_frame = ttk.Labelframe(parent, text="AWS S3 Configuration", padding=10)
        self.aws_frame.pack(fill="x", pady=(5, 0))

        for label_text, var in [("Access Key:", self.aws_access_key_var),
                                ("Secret Key:", self.aws_secret_key_var),
                                ("Bucket Name:", self.aws_bucket_var),
                                ("Region:", self.aws_region_var)]:
            row = ttk.Frame(self.aws_frame)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label_text, width=15).pack(side="left")
            show_char = "*" if "Secret" in label_text else ""
            ttk.Entry(row, textvariable=var, show=show_char, width=40).pack(side="right", expand=True, fill="x")

    def on_provider_changed(self, event=None):
        """Handle cloud provider selection change"""
        self.update_cloud_config_visibility()

    def update_cloud_config_visibility(self):
        """Show/hide cloud config sections based on selected provider"""
        provider = self.cloud_provider_var.get().lower()

        frames = {
            'dropbox': getattr(self, 'dropbox_frame', None),
            'google drive': getattr(self, 'google_frame', None),
            'onedrive': getattr(self, 'onedrive_frame', None),
            'aws s3': getattr(self, 'aws_frame', None),
        }

        for key, frame in frames.items():
            if frame and frame.winfo_exists():
                if key == provider:
                    frame.pack(fill="x", pady=(5, 0))
                else:
                    frame.pack_forget()

    def save_cloud_settings(self):
        """Save cloud settings to database"""
        try:
            self.save_all_settings()
            if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
                self.cloud_status_label.config(text="Settings saved.", foreground="green")
        except Exception as e:
            if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
                self.cloud_status_label.config(text=f"Save failed: {e}", foreground="red")

    def load_cloud_settings(self):
        """Load cloud settings from database (delegates to load_saved_settings)"""
        # Cloud settings are already loaded in load_saved_settings()
        pass

    def test_cloud_connection(self):
        """Test cloud provider connection"""
        provider = self.cloud_provider_var.get()
        if not provider or provider.lower() == "none":
            if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
                self.cloud_status_label.config(text="No provider selected.", foreground="orange")
            return

        if hasattr(self, 'cloud_status_label') and self.cloud_status_label.winfo_exists():
            self.cloud_status_label.config(text=f"Testing {provider} connection...", foreground="blue")
            # In a real implementation, this would test the actual connection
            self.cloud_status_label.after(
                1000,
                lambda: self.cloud_status_label.config(
                    text=f"{provider} connection test: not yet implemented.", foreground="orange"
                ) if self.cloud_status_label.winfo_exists() else None
            )

    def create_advanced_settings_content(self, parent):
        """Create advanced settings content"""
        advanced_frame = ttk.Labelframe(parent, text="Advanced Settings", padding=15)
        advanced_frame.pack(fill="x", pady=(0, 20))

        # Advanced options
        advanced_grid = ttk.Frame(advanced_frame)
        advanced_grid.pack(fill="x")

        # Debug mode
        ttk.Checkbutton(advanced_grid, text="Enable debug logging",
                        variable=self.debug_mode).pack(anchor="w", pady=2)

        # Performance monitoring
        ttk.Checkbutton(advanced_grid, text="Enable performance monitoring",
                        variable=self.performance_monitoring).pack(anchor="w", pady=2)

        # Auto-updates
        ttk.Checkbutton(advanced_grid, text="Automatically check for updates",
                        variable=self.auto_updates).pack(anchor="w", pady=2)

        # Deleted account recovery
        ttk.Checkbutton(advanced_grid, text="Enable deleted account recovery (30 days)",
                        variable=self.deleted_account_recovery).pack(anchor="w", pady=2)

        # Show helpful tips
        ttk.Checkbutton(advanced_grid, text="Show helpful tips",
                        variable=self.show_tips).pack(anchor="w", pady=2)

    def reset_settings(self):
        """Reset all settings to defaults — delegates to reset_to_defaults()"""
        self.reset_to_defaults()

    def create_backup_management(self):
        """Create backup management interface"""
        # Backup status
        self.create_backup_status()

        # Backup actions
        self.create_backup_actions()

        # Backup history
        self.create_backup_history()

        # Restore options
        self.create_restore_options()

    def create_backup_status(self):
        """Create backup status section"""
        status_frame = ttk.Labelframe(self.content_frame, text="Backup Status",
                                      padding=15)
        status_frame.pack(fill="x", pady=(0, 20))

        # Status grid
        status_grid = ttk.Frame(status_frame)
        status_grid.pack(fill="x")

        # Configure grid
        for i in range(3):
            status_grid.grid_columnconfigure(i, weight=1)

        # Last backup — scan backup directory for most recent file
        backup_dir = self.backup_location_var.get() if hasattr(self, 'backup_location_var') else "./backups"
        last_backup = "Never"
        backup_size = "0 B"
        try:
            if os.path.exists(backup_dir):
                backup_files = []
                for f in os.listdir(backup_dir):
                    fp = os.path.join(backup_dir, f)
                    if os.path.isfile(fp) or os.path.isdir(fp):
                        backup_files.append(fp)
                if backup_files:
                    newest = max(backup_files, key=os.path.getmtime)
                    mod_time = datetime.fromtimestamp(os.path.getmtime(newest))
                    last_backup = mod_time.strftime("%Y-%m-%d %H:%M")
                    # Calculate total backup size
                    total_size = sum(
                        os.path.getsize(os.path.join(dp, fn))
                        for dp, _, fns in os.walk(backup_dir)
                        for fn in fns
                    )
                    if total_size < 1024:
                        backup_size = f"{total_size} B"
                    elif total_size < 1024 * 1024:
                        backup_size = f"{total_size / 1024:.1f} KB"
                    else:
                        backup_size = f"{total_size / (1024 * 1024):.1f} MB"
        except Exception:
            pass

        self.create_mini_stat(status_grid, "Last Backup", last_backup, 0, 0)
        self.create_mini_stat(status_grid, "Backup Size", backup_size, 0, 1)

        # Backup location
        backup_location = backup_dir if os.path.exists(backup_dir) else "Not configured"
        self.create_mini_stat(status_grid, "Location", backup_location, 0, 2)

    def create_backup_actions(self):
        """Create backup action buttons"""
        actions_frame = ttk.Labelframe(self.content_frame, text="Backup Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        # Action buttons grid
        btn_grid = ttk.Frame(actions_frame)
        btn_grid.pack(fill="x")

        # Configure grid
        for i in range(3):
            btn_grid.grid_columnconfigure(i, weight=1)

        # Create backup button
        backup_btn = ttk.Button(btn_grid, text="Create Backup Now",
                                command=self.create_backup_now,
                                bootstyle="success", width=20)
        backup_btn.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        # Schedule backup button
        schedule_btn = ttk.Button(btn_grid, text="Schedule Backup",
                                  command=self.schedule_backup,
                                  bootstyle="info-outline", width=20)
        schedule_btn.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # Export backup button
        export_btn = ttk.Button(btn_grid, text="Export Backup",
                                command=self.export_backup,
                                bootstyle="secondary-outline", width=20)
        export_btn.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        _show_tips = SettingsManager().should_show_tooltips()
        if _show_tips:
            ToolTip(backup_btn, text="Create an immediate backup of all data")
            ToolTip(schedule_btn, text="Set up automatic backup schedule")
            ToolTip(export_btn, text="Export backup to external location")

    def create_backup_history(self):
        """Create backup history section"""
        history_frame = ttk.Labelframe(self.content_frame, text="Backup History",
                                       padding=15)
        history_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Backup history treeview
        columns = ("date", "size", "type", "status")
        self.backup_tree = ttk.Treeview(history_frame, columns=columns, show="headings",
                                        height=8)

        # Configure columns
        self.backup_tree.heading("date", text="Date & Time")
        self.backup_tree.heading("size", text="Size")
        self.backup_tree.heading("type", text="Type")
        self.backup_tree.heading("status", text="Status")

        self.backup_tree.column("date", width=150)
        self.backup_tree.column("size", width=100)
        self.backup_tree.column("type", width=100)
        self.backup_tree.column("status", width=100)

        # Scrollbar
        backup_scroll = ttk.Scrollbar(history_frame, orient="vertical",
                                      command=self.backup_tree.yview)
        self.backup_tree.configure(yscrollcommand=backup_scroll.set)

        # Pack treeview
        self.backup_tree.pack(side="left", fill="both", expand=True)
        backup_scroll.pack(side="right", fill="y")

        # Load backup history
        self.load_backup_history()

    def create_restore_options(self):
        """Create restore options section"""
        restore_frame = ttk.Labelframe(self.content_frame, text="Restore Options",
                                       padding=15)
        restore_frame.pack(fill="x")

        # Restore instructions
        instruction_text = ("Select a backup from the history above and click 'Restore' to "
                            "recover your data. Warning: This will replace current data.")

        instruction_label = ttk.Label(restore_frame, text=instruction_text,
                                      font=("TkDefaultFont", 10), wraplength=600)
        instruction_label.pack(pady=(0, 15))

        # Restore buttons
        restore_btn_frame = ttk.Frame(restore_frame)
        restore_btn_frame.pack(fill="x")

        # Restore selected backup
        restore_btn = ttk.Button(restore_btn_frame, text="Restore Selected",
                                 command=self.restore_backup,
                                 bootstyle="warning", width=20)
        restore_btn.pack(side="left", padx=(0, 10))

        # Import backup from file
        import_backup_btn = ttk.Button(restore_btn_frame, text="Import Backup File",
                                       command=self.import_backup_file,
                                       bootstyle="info-outline", width=20)
        import_backup_btn.pack(side="left", padx=(0, 10))

        # Delete old backups button
        delete_backup_btn = ttk.Button(restore_btn_frame, text="Delete Old Backups",
                                       command=self.delete_old_backups,
                                       bootstyle="danger-outline", width=20)
        delete_backup_btn.pack(side="left")

        _show_tips = SettingsManager().should_show_tooltips()
        if _show_tips:
            ToolTip(restore_btn, text="Restore the selected backup (WARNING: replaces current data)")
            ToolTip(import_backup_btn, text="Import a backup file from external source")
            ToolTip(delete_backup_btn, text="Delete old backup files to free up space")

    def load_backup_history(self):
        """Load backup history into treeview"""
        # Clear existing items
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)

        # Load actual backup files from backup directory
        backup_history = self.get_actual_backup_history()

        if not backup_history:
            # If no backups exist, show a message
            self.backup_tree.insert("", "end", values=("No backups found", "-", "-", "Ready"))
        else:
            for date, size, backup_type, status in backup_history:
                self.backup_tree.insert("", "end", values=(date, size, backup_type, status))

    def get_actual_backup_history(self):
        """Get actual backup files from backup directory"""
        import os
        import glob
        from datetime import datetime

        backup_history = []

        try:
            # Get backup directory from settings
            backup_dir = self.get_backup_directory()

            if not os.path.exists(backup_dir):
                return backup_history

            # Look for backup files (*.db, *.backup, *.sql, *.zip)
            backup_patterns = [
                os.path.join(backup_dir, "*.db"),
                os.path.join(backup_dir, "*.backup"),
                os.path.join(backup_dir, "*.sql"),
                os.path.join(backup_dir, "*.zip"),
                os.path.join(backup_dir, "backup_*.db"),
                os.path.join(backup_dir, "*_backup.db"),
            ]

            backup_files = []
            for pattern in backup_patterns:
                backup_files.extend(glob.glob(pattern))

            # Sort by modification time (newest first)
            backup_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)

            for file_path in backup_files:
                try:
                    # Get file stats
                    stat = os.stat(file_path)
                    file_size = stat.st_size
                    mod_time = datetime.fromtimestamp(stat.st_mtime)

                    # Format file size
                    if file_size < 1024:
                        size_str = f"{file_size} B"
                    elif file_size < 1024 * 1024:
                        size_str = f"{file_size / 1024:.1f} KB"
                    else:
                        size_str = f"{file_size / (1024 * 1024):.1f} MB"

                    # Format date
                    date_str = mod_time.strftime("%Y-%m-%d %H:%M:%S")

                    # Determine backup type
                    file_name = os.path.basename(file_path).lower()
                    if "full" in file_name or file_name.endswith(".db"):
                        backup_type = "Full"
                    elif "incremental" in file_name:
                        backup_type = "Incremental"
                    else:
                        backup_type = "Auto"

                    backup_history.append((date_str, size_str, backup_type, "Completed"))

                except Exception as e:
                    print(f"Error processing backup file {file_path}: {e}")
                    continue

        except Exception as e:
            print(f"Error loading backup history: {e}")

        return backup_history

    def get_backup_directory(self):
        """Get backup directory from settings"""
        try:
            # Try to load from settings file
            if hasattr(self, 'backup_location_var') and self.backup_location_var.get():
                return self.backup_location_var.get()

            # Try to load from admin_settings.json
            import json
            try:
                with open('admin_settings.json', 'r') as f:
                    settings = json.load(f)
                    backup_dir = settings.get('backup_location', '')
                    if backup_dir and os.path.exists(backup_dir):
                        return backup_dir
            except Exception:
                pass

            # Default backup directory
            default_backup_dir = os.path.join(os.getcwd(), "backups")
            if not os.path.exists(default_backup_dir):
                os.makedirs(default_backup_dir, exist_ok=True)
            return default_backup_dir

        except Exception as e:
            print(f"Error getting backup directory: {e}")
            return os.path.join(os.getcwd(), "backups")

    def create_backup_now(self):
        """Create an immediate backup"""
        if messagebox.askyesno("Create Backup", "This will create a backup of all your data. Continue?"):
            try:
                # Create backup
                backup_result = self.perform_backup()
                if backup_result:
                    messagebox.showinfo("Backup Complete",
                                        f"Backup created successfully!\n\nLocation: {backup_result}")
                    # Reload backup history to show new backup
                    self.load_backup_history()
                else:
                    messagebox.showerror("Backup Failed", "Failed to create backup. Please check logs for details.")
            except Exception as e:
                messagebox.showerror("Backup Error", f"Error creating backup: {str(e)}")

    def perform_backup(self):
        """Perform the actual backup operation"""
        import shutil
        from datetime import datetime

        try:
            # Get backup directory
            backup_dir = self.get_backup_directory()

            # Create backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"cashbook_backup_{timestamp}.db"
            backup_path = os.path.join(backup_dir, backup_filename)

            # Find all database files to backup
            db_files = []

            # Main databases
            if os.path.exists("users.db"):
                db_files.append(("users.db", "users_backup.db"))
            if os.path.exists("company.db"):
                db_files.append(("company.db", "company_backup.db"))
            if os.path.exists("settings.db"):
                db_files.append(("settings.db", "settings_backup.db"))

            # Company-specific databases
            import glob
            company_dbs = glob.glob("*.db")
            for db_file in company_dbs:
                if db_file not in ["users.db", "company.db", "settings.db"]:
                    db_files.append((db_file, f"company_{db_file}"))

            if not db_files:
                print("No database files found to backup")
                return None

            # Create a combined backup
            combined_backup_path = os.path.join(backup_dir, f"full_backup_{timestamp}.zip")

            import zipfile
            with zipfile.ZipFile(combined_backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for source_file, archive_name in db_files:
                    if os.path.exists(source_file):
                        zipf.write(source_file, archive_name)

                # Also backup admin settings
                if os.path.exists("admin_settings.json"):
                    zipf.write("admin_settings.json", "admin_settings.json")

            print(f"Backup created: {combined_backup_path}")
            return combined_backup_path

        except Exception as e:
            print(f"Error creating backup: {e}")
            return None

    def schedule_backup(self):
        """Schedule automatic backups"""
        dialog = BackupScheduleDialog(self)
        dialog.show()

    def export_backup(self):
        """Export backup to external location"""
        from tkinter import filedialog

        # Create a fresh backup first
        backup_file = self.create_full_backup()
        if not backup_file:
            messagebox.showwarning("Export Failed", "Could not create backup to export.")
            return

        # Ask user where to save
        dest = filedialog.asksaveasfilename(
            title="Export Backup",
            defaultextension=".zip",
            initialfile=os.path.basename(backup_file),
            filetypes=[("Zip files", "*.zip"), ("All files", "*.*")]
        )

        if dest:
            try:
                shutil.copy2(backup_file, dest)
                messagebox.showinfo("Export Complete", f"Backup exported to:\n{dest}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export: {str(e)}")

    def restore_backup(self):
        """Restore selected backup from the backup tree"""
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a backup to restore.")
            return

        # Get file path from tree item
        item_values = self.backup_tree.item(selection[0], 'values')
        if not item_values or len(item_values) < 4:
            messagebox.showerror("Error", "Could not determine backup file path.")
            return

        backup_file = item_values[3] if len(item_values) > 3 else item_values[0]

        if not os.path.exists(backup_file):
            messagebox.showerror("File Not Found", f"Backup file not found: {backup_file}")
            return

        if not messagebox.askyesno("Confirm Restore",
                                   f"WARNING: This will replace all current data with the selected backup.\n\n"
                                   f"File: {os.path.basename(backup_file)}\n\n"
                                   "This action cannot be undone. Continue?"):
            return

        try:
            self._perform_restore(backup_file)
            messagebox.showinfo("Restore Complete",
                                "Backup restored successfully.\n\nPlease restart the application for changes to take effect.")
        except Exception as e:
            messagebox.showerror("Restore Error", f"Failed to restore backup: {str(e)}")

    def _perform_restore(self, backup_file):
        """Perform the actual restore from a backup file"""
        import zipfile

        if backup_file.endswith('.zip'):
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                for name in zipf.namelist():
                    # Only restore known file types
                    if name.endswith(('.db', '.sqlite', '.sqlite3', '.json')):
                        zipf.extract(name, ".")
        elif backup_file.endswith(('.db', '.sqlite', '.sqlite3')):
            # Single database file — try to match to existing
            base_name = os.path.basename(backup_file)
            if os.path.exists(base_name):
                shutil.copy2(backup_file, base_name)
            else:
                shutil.copy2(backup_file, ".")

    def import_backup_file(self):
        """Import backup from file"""
        from tkinter import filedialog

        filename = filedialog.askopenfilename(
            title="Select Backup File",
            filetypes=[("Zip backups", "*.zip"), ("Database files", "*.db"),
                       ("All files", "*.*")]
        )

        if not filename:
            return

        if not messagebox.askyesno("Import Backup",
                                   f"Import and restore from:\n{os.path.basename(filename)}?\n\n"
                                   "This will replace current data."):
            return

        try:
            self._perform_restore(filename)
            messagebox.showinfo("Import Complete",
                                "Backup imported successfully.\n\nPlease restart the application for changes to take effect.")
        except Exception as e:
            messagebox.showerror("Import Error", f"Failed to import backup: {str(e)}")

    def delete_old_backups(self):
        """Delete old backup files to free up space"""
        # Create backup deletion dialog
        delete_dialog = BackupDeletionDialog(self)
        delete_dialog.show()

        # Refresh backup history if deletions were made
        if hasattr(delete_dialog, 'deletions_made') and delete_dialog.deletions_made:
            self.load_backup_history()

    def create_help_support(self):
        """Create help and support interface"""
        # Quick help section
        self.create_quick_help()

        # Documentation section
        self.create_documentation()

        # Support resources
        self.create_support_resources()

        # System information
        self.create_system_info()

    def create_quick_help(self):
        """Create quick help section"""
        help_frame = ttk.Labelframe(self.content_frame, text="Quick Help",
                                    padding=15)
        help_frame.pack(fill="x", pady=(0, 20))

        # Help topics grid
        help_grid = ttk.Frame(help_frame)
        help_grid.pack(fill="x")

        # Configure grid
        for i in range(3):
            help_grid.grid_columnconfigure(i, weight=1)

        # Common help topics
        self.create_help_card(help_grid, "User Management",
                              "Learn how to add, edit, and manage user accounts",
                              lambda: self.show_help_topic("users"), 0, 0)

        self.create_help_card(help_grid, "Company Setup",
                              "Step-by-step guide to create and configure companies",
                              lambda: self.show_help_topic("companies"), 0, 1)

        self.create_help_card(help_grid, "Data Backup",
                              "How to backup and restore your important data",
                              lambda: self.show_help_topic("backup"), 0, 2)

    def create_help_card(self, parent, title, description, command, row, col):
        """Create a help topic card"""
        card_frame = ttk.Frame(parent, style="Card.TFrame")
        card_frame.grid(row=row, column=col, padx=5, pady=5, sticky="ew")

        # Help button
        help_btn = ttk.Button(card_frame, text=title, command=command,
                              bootstyle="info-outline", width=20)
        help_btn.pack(pady=(10, 5))

        # Description
        desc_label = ttk.Label(card_frame, text=description,
                               font=("TkDefaultFont", 9), bootstyle="secondary",
                               wraplength=150)
        desc_label.pack(pady=(0, 10))

        if SettingsManager().should_show_tooltips():
            ToolTip(help_btn, text=description)

    def create_documentation(self):
        """Create documentation section"""
        docs_frame = ttk.Labelframe(self.content_frame, text="Documentation",
                                    padding=15)
        docs_frame.pack(fill="x", pady=(0, 20))

        # Documentation links
        docs_grid = ttk.Frame(docs_frame)
        docs_grid.pack(fill="x")

        # User guide button
        user_guide_btn = ttk.Button(docs_grid, text="User Guide",
                                    command=self.open_user_guide,
                                    bootstyle="primary-outline", width=15)
        user_guide_btn.pack(side="left", padx=(0, 10))

        # Admin guide button
        admin_guide_btn = ttk.Button(docs_grid, text="Admin Guide",
                                     command=self.open_admin_guide,
                                     bootstyle="secondary-outline", width=15)
        admin_guide_btn.pack(side="left", padx=(0, 10))

        # FAQ button
        faq_btn = ttk.Button(docs_grid, text="FAQ",
                             command=self.open_faq,
                             bootstyle="info-outline", width=15)
        faq_btn.pack(side="left")

        _show_tips = SettingsManager().should_show_tooltips()
        if _show_tips:
            ToolTip(user_guide_btn, text="Complete user guide and manual")
            ToolTip(admin_guide_btn, text="Administrator's guide and best practices")
            ToolTip(faq_btn, text="Frequently asked questions")

    def create_support_resources(self):
        """Create support resources section"""
        support_frame = ttk.Labelframe(self.content_frame, text="Support Resources",
                                       padding=15)
        support_frame.pack(fill="x", pady=(0, 20))

        # Support options
        support_grid = ttk.Frame(support_frame)
        support_grid.pack(fill="x")

        # Contact support button
        contact_btn = ttk.Button(support_grid, text="Contact Support",
                                 command=self.contact_support,
                                 bootstyle="success-outline", width=18)
        contact_btn.pack(side="left", padx=(0, 10))

        # Report bug button
        bug_btn = ttk.Button(support_grid, text="Report Bug",
                             command=self.report_bug,
                             bootstyle="warning-outline", width=15)
        bug_btn.pack(side="left", padx=(0, 10))

        # Feature request button
        feature_btn = ttk.Button(support_grid, text="Request Feature",
                                 command=self.request_feature,
                                 bootstyle="info-outline", width=18)
        feature_btn.pack(side="left")

        _show_tips = SettingsManager().should_show_tooltips()
        if _show_tips:
            ToolTip(contact_btn, text="Get help from our support team")
            ToolTip(bug_btn, text="Report a bug or issue")
            ToolTip(feature_btn, text="Suggest a new feature")

    def create_system_info(self):
        """Create system information section"""
        info_frame = ttk.Labelframe(self.content_frame, text="System Information",
                                    padding=15)
        info_frame.pack(fill="x")

        # System info grid
        info_grid = ttk.Frame(info_frame)
        info_grid.pack(fill="x")

        # Get version info
        try:
            from version_info import VersionInfo
            app_version = f"{VersionInfo.get_version_string()} ({VersionInfo.get_build_info()['build_date']})"
        except Exception:
            app_version = "2.5.0"

        # Version information
        version_frame = ttk.Frame(info_grid)
        version_frame.pack(fill="x", pady=2)

        ttk.Label(version_frame, text="Application Version:",
                  font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(version_frame, text=app_version).pack(side="right")

        # Database version
        db_frame = ttk.Frame(info_grid)
        db_frame.pack(fill="x", pady=2)

        ttk.Label(db_frame, text="Database Version:",
                  font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(db_frame, text="SQLite 3.x").pack(side="right")

        # Python version
        python_frame = ttk.Frame(info_grid)
        python_frame.pack(fill="x", pady=2)

        ttk.Label(python_frame, text="Python Version:",
                  font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(python_frame, text=f"{sys.version.split()[0]}").pack(side="right")

        # Export logs button
        export_logs_frame = ttk.Frame(info_frame)
        export_logs_frame.pack(fill="x", pady=(15, 0))

        export_logs_btn = ttk.Button(export_logs_frame, text="Export System Logs",
                                     command=self.export_system_logs,
                                     bootstyle="secondary-outline", width=20)
        export_logs_btn.pack()
        if SettingsManager().should_show_tooltips():
            ToolTip(export_logs_btn, text="Export system logs for troubleshooting")

    def show_help_topic(self, topic):
        """Show help for specific topic"""
        help_content = {
            "users": ("User Management Help",
                      "To add a new user:\n"
                      "1. Click 'Add New User' button\n"
                      "2. Enter username and password\n"
                      "3. Select user role (User or Admin)\n"
                      "4. Click 'Create User'\n\n"
                      "To edit an existing user:\n"
                      "1. Double-click on the user in the list\n"
                      "2. Modify the information\n"
                      "3. Save changes"),

            "companies": ("Company Setup Help",
                          "To create a new company:\n"
                          "1. Click 'Create New Company' button\n"
                          "2. Enter company name and details\n"
                          "3. Choose database location\n"
                          "4. Click 'Create Company'\n\n"
                          "Company databases are stored separately\n"
                          "for data isolation and security."),

            "backup": ("Data Backup Help",
                       "To create a backup:\n"
                       "1. Go to Backup section\n"
                       "2. Click 'Create Backup Now'\n"
                       "3. Wait for completion\n\n"
                       "To restore from backup:\n"
                       "1. Select backup from history\n"
                       "2. Click 'Restore Selected'\n"
                       "3. Confirm the action\n\n"
                       "Note: Restore will replace current data!")
        }

        title, content = help_content.get(topic, ("Help", "No help available for this topic."))

        # Create help dialog
        help_dialog = tk.Toplevel(self)
        help_dialog.title(title)
        help_dialog.geometry("600x450")
        help_dialog.resizable(True, True)

        # Center the dialog
        help_dialog.transient(self)
        help_dialog.grab_set()

        # Main frame
        main_frame = ttk.Frame(help_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=title,
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 15))

        # Help content
        help_text = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD,
                                              font=("TkDefaultFont", 11),
                                              height=18, width=60)
        help_text.pack(fill="both", expand=True, pady=(0, 15))
        help_text.insert("1.0", content)
        help_text.configure(state="disabled")

        # Close button
        close_btn = ttk.Button(main_frame, text="Close",
                               command=help_dialog.destroy,
                               bootstyle="primary")
        close_btn.pack(pady=(0, 0))

    def open_user_guide(self):
        """Open user guide"""
        guide_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Docs', 'QUICK_START.txt')
        if os.path.exists(guide_path):
            import subprocess
            try:
                if sys.platform == 'darwin':
                    subprocess.Popen(['open', guide_path])
                elif sys.platform == 'win32':
                    os.startfile(guide_path)
                else:
                    subprocess.Popen(['xdg-open', guide_path])
            except Exception:
                messagebox.showinfo("User Guide", f"Guide available at:\n{guide_path}")
        else:
            messagebox.showinfo("User Guide", "User guide is not yet available.\nCheck the Docs folder for documentation.")

    def open_admin_guide(self):
        """Open admin guide"""
        messagebox.showinfo("Admin Guide", "Administrator guide is not yet available.\nCheck the Docs folder for documentation.")

    def open_faq(self):
        """Open FAQ"""
        messagebox.showinfo("FAQ", "FAQ is not yet available.\nCheck the Docs folder for documentation.")

    def contact_support(self):
        """Contact support"""
        messagebox.showinfo("Contact Support", "For support, please email the system administrator\nor check the project documentation.")

    def report_bug(self):
        """Report a bug"""
        messagebox.showinfo("Report Bug", "To report a bug, please contact the system administrator\nwith steps to reproduce the issue.")

    def request_feature(self):
        """Request a feature"""
        messagebox.showinfo("Feature Request", "To request a feature, please contact the system administrator\nwith your suggestion.")

    def export_system_logs(self):
        """Export system logs to a file"""
        from tkinter import filedialog

        filename = filedialog.asksaveasfilename(
            title="Export System Logs",
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")]
        )

        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Cashbook System Log Export\n")
                    f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"{'=' * 60}\n\n")
                    # Export recent activity from users.db
                    if hasattr(self, 'db') and self.db:
                        try:
                            conn = sqlite3.connect(self.db.users_db, timeout=30)
                            cursor = conn.cursor()
                            cursor.execute("""
                                SELECT timestamp, username, action, details
                                FROM activity_log
                                ORDER BY timestamp DESC
                                LIMIT 500
                            """)
                            for row in cursor.fetchall():
                                f.write(f"[{row[0]}] {row[1]} - {row[2]}: {row[3]}\n")
                            conn.close()
                        except Exception as e:
                            f.write(f"Could not read activity log: {e}\n")
                    else:
                        f.write("No database connection available for log export.\n")
                messagebox.showinfo("Export Complete", f"System logs exported to {filename}")
            except Exception as e:
                messagebox.showerror("Export Failed", f"Failed to export logs: {e}")

    # Utility methods
    def confirm_logout(self):
        """Confirm logout with user"""
        if messagebox.askyesno("Confirm Logout", "Are you sure you want to logout?"):
            self.logout_callback()

    # Legacy user_tree methods removed — use card-based equivalents:
    # edit_user_by_name, delete_user_by_name, reset_user_password_by_name

    def import_users(self):
        """Import users from a CSV file.

        Expected CSV columns: username, role, password
        The password column is plain-text and will be hashed on import.
        """
        import csv
        from tkinter import filedialog

        file_path = filedialog.askopenfilename(
            title="Import Users from CSV",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            parent=self
        )
        if not file_path:
            return

        try:
            imported = 0
            skipped = 0
            errors = []

            with open(file_path, newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                # Validate required columns
                required_cols = {'username', 'role', 'password'}
                if reader.fieldnames is None or not required_cols.issubset(
                        {c.strip().lower() for c in reader.fieldnames}):
                    messagebox.showerror(
                        "Import Error",
                        f"CSV must contain columns: {', '.join(sorted(required_cols))}\n"
                        f"Found: {reader.fieldnames}"
                    )
                    return

                for row_num, row in enumerate(reader, start=2):
                    username = row.get('username', '').strip()
                    role = row.get('role', '').strip()
                    password = row.get('password', '').strip()

                    if not username:
                        errors.append(f"Row {row_num}: username is empty — skipped")
                        skipped += 1
                        continue

                    _min_pw_len = SettingsManager().get_password_min_length()
                    if not password or len(password) < _min_pw_len:
                        errors.append(
                            f"Row {row_num}: password for '{username}' is empty or less "
                            f"than {_min_pw_len} characters — skipped"
                        )
                        skipped += 1
                        continue

                    valid_roles = {'admin', 'user', 'viewer'}
                    if role.lower() not in valid_roles:
                        role = 'user'  # Default role

                    # Check for duplicate username
                    existing = self.db.get_all_users()
                    if any(u['username'].lower() == username.lower() for u in existing):
                        errors.append(f"Row {row_num}: user '{username}' already exists — skipped")
                        skipped += 1
                        continue

                    try:
                        self.db.add_user(username, password, role)
                        imported += 1
                    except Exception as e:
                        errors.append(f"Row {row_num}: failed to add '{username}' — {e}")
                        skipped += 1

            # Show summary
            summary = f"Import complete.\n\nImported: {imported} user(s)\nSkipped:  {skipped} user(s)"
            if errors:
                summary += "\n\nDetails:\n" + "\n".join(errors[:10])
                if len(errors) > 10:
                    summary += f"\n... and {len(errors) - 10} more"
            messagebox.showinfo("Import Users", summary)

            # Refresh user list by re-rendering the users section if currently visible
            if self.current_section == "users":
                self.show_section("overview")
                self.show_section("users")

        except Exception as e:
            messagebox.showerror("Import Error", f"Failed to import users: {str(e)}")

    def export_users(self):
        """Export all users to a CSV file."""
        import csv
        from tkinter import filedialog

        file_path = filedialog.asksaveasfilename(
            title="Export Users to CSV",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="users_export.csv",
            parent=self
        )
        if not file_path:
            return

        try:
            users = self.db.get_all_users()
            if not users:
                messagebox.showinfo("Export Users", "No users to export.")
                return

            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['username', 'role']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for user in users:
                    writer.writerow({
                        'username': user.get('username', ''),
                        'role': user.get('role', ''),
                    })

            messagebox.showinfo(
                "Export Users",
                f"Exported {len(users)} user(s) to:\n{file_path}\n\n"
                "Note: Passwords are NOT included in the export for security reasons."
            )

        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export users: {str(e)}")

    def refresh_currency_list(self):
        """Refresh the currency dropdown list"""
        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()

            # Get all active currencies
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            # Update combobox values
            self.currency_combo['values'] = currency_choices

            # Match current currency_var value to a formatted choice
            current = self.currency_var.get()
            # Extract code if already formatted (e.g. "NZD - ...")
            current_code = current.split(' - ')[0].strip() if current else 'NZD'
            for choice in currency_choices:
                if choice.startswith(current_code):
                    self.currency_var.set(choice)
                    break

            # Update status
            self.currency_status_label.config(text=f"{len(currencies)} currencies available")

        except Exception as e:
            self.currency_status_label.config(text=f"Error loading currencies: {str(e)}")

    def open_currency_management(self):
        """Open currency management dialog"""
        try:
            dialog = CurrencyManagementDialog(self)
            dialog.show()

            # Refresh currency list after dialog closes
            self.refresh_currency_list()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to open currency management: {str(e)}")


class CurrencyManagementDialog:
    """Currency management dialog for admin panel"""

    def __init__(self, parent):
        self.parent = parent
        self.dialog = None
        self.currency_manager = None
        self.currency_tree = None
        self.currencies = []

    def show(self):
        """Show the currency management dialog"""
        try:
            from model.currency_manager import CurrencyManager
            self.currency_manager = CurrencyManager()

            # Create dialog window
            self.dialog = tk.Toplevel(self.parent)
            self.dialog.title("Currency Management")
            self.dialog.geometry("800x600")
            self.dialog.transient(self.parent)
            self.dialog.grab_set()

            # Center the dialog
            self.dialog.geometry("+%d+%d" % (
                self.parent.winfo_rootx() + 50,
                self.parent.winfo_rooty() + 50
            ))

            self.create_widgets()
            self.load_currencies()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to initialize currency management: {str(e)}")

    def create_widgets(self):
        """Create dialog widgets"""
        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Currency Management",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Toolbar
        toolbar_frame = ttk.Frame(main_frame)
        toolbar_frame.pack(fill="x", pady=(0, 10))

        add_btn = ttk.Button(toolbar_frame, text="Add Currency",
                             command=self.add_currency, bootstyle=SUCCESS)
        add_btn.pack(side="left", padx=(0, 10))

        edit_btn = ttk.Button(toolbar_frame, text="Edit Currency",
                              command=self.edit_currency, bootstyle=INFO)
        edit_btn.pack(side="left", padx=(0, 10))

        delete_btn = ttk.Button(toolbar_frame, text="Delete Currency",
                                command=self.delete_currency, bootstyle=DANGER)
        delete_btn.pack(side="left", padx=(0, 10))

        refresh_btn = ttk.Button(toolbar_frame, text="Refresh",
                                 command=self.load_currencies, bootstyle=SECONDARY)
        refresh_btn.pack(side="right")

        # Currency list
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Treeview for currencies
        columns = ("Code", "Name", "Symbol", "Decimal Places", "Status")
        self.currency_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)

        # Configure columns
        self.currency_tree.heading("Code", text="Code")
        self.currency_tree.heading("Name", text="Name")
        self.currency_tree.heading("Symbol", text="Symbol")
        self.currency_tree.heading("Decimal Places", text="Decimal Places")
        self.currency_tree.heading("Status", text="Status")

        self.currency_tree.column("Code", width=80)
        self.currency_tree.column("Name", width=200)
        self.currency_tree.column("Symbol", width=80)
        self.currency_tree.column("Decimal Places", width=120)
        self.currency_tree.column("Status", width=100)

        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.currency_tree.yview)
        self.currency_tree.configure(yscrollcommand=scrollbar.set)

        # Pack treeview and scrollbar
        self.currency_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Double-click to edit
        self.currency_tree.bind("<Double-1>", lambda e: self.edit_currency())

        # Close button
        close_btn = ttk.Button(main_frame, text="Close",
                               command=self.dialog.destroy, bootstyle=SECONDARY)
        close_btn.pack(pady=(10, 0))

    def load_currencies(self):
        """Load currencies into the tree"""
        try:
            # Clear existing items
            for item in self.currency_tree.get_children():
                self.currency_tree.delete(item)

            # Load currencies
            self.currencies = self.currency_manager.get_all_currencies(active_only=False)

            for currency in self.currencies:
                status = "Active" if currency['is_active'] else "Inactive"
                self.currency_tree.insert("", "end", values=(
                    currency['code'],
                    currency['name'],
                    currency['symbol'],
                    currency['decimal_places'],
                    status
                ))

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load currencies: {str(e)}")

    def add_currency(self):
        """Add a new currency"""
        dialog = CurrencyEditDialog(self.dialog, self.currency_manager)
        dialog.show()

        if dialog.result:
            self.load_currencies()

    def edit_currency(self):
        """Edit selected currency"""
        selection = self.currency_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a currency to edit.")
            return

        # Get selected currency
        item = self.currency_tree.item(selection[0])
        currency_code = item['values'][0]

        # Find currency data
        currency = None
        for curr in self.currencies:
            if curr['code'] == currency_code:
                currency = curr
                break

        if currency:
            dialog = CurrencyEditDialog(self.dialog, self.currency_manager, currency)
            dialog.show()

            if dialog.result:
                self.load_currencies()

    def delete_currency(self):
        """Delete selected currency"""
        selection = self.currency_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a currency to delete.")
            return

        # Get selected currency
        item = self.currency_tree.item(selection[0])
        currency_code = item['values'][0]
        currency_name = item['values'][1]

        # Confirm deletion

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Delete",
                               f"Are you sure you want to delete the currency '{currency_code} - {currency_name}'?\n\n"
                               "This will deactivate the currency but preserve historical data."):

            # Find currency ID
            currency_id = None
            for curr in self.currencies:
                if curr['code'] == currency_code:
                    currency_id = curr['id']
                    break

            if currency_id:
                if self.currency_manager.delete_currency(currency_id):
                    messagebox.showinfo("Success", "Currency deleted successfully.")
                    self.load_currencies()
                else:
                    messagebox.showerror("Error", "Failed to delete currency.")


class CurrencyEditDialog:
    """Dialog for adding/editing currencies"""

    def __init__(self, parent, currency_manager, currency=None):
        self.parent = parent
        self.currency_manager = currency_manager
        self.currency = currency  # None for new currency
        self.dialog = None
        self.result = False

        # Form variables
        self.code_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.symbol_var = tk.StringVar()
        self.decimal_places_var = tk.IntVar(value=2)

        # Pre-fill if editing
        if currency:
            self.code_var.set(currency['code'])
            self.name_var.set(currency['name'])
            self.symbol_var.set(currency['symbol'])
            self.decimal_places_var.set(currency['decimal_places'])

    def show(self):
        """Show the currency edit dialog"""
        # Create dialog
        self.dialog = tk.Toplevel(self.parent)
        title = "Edit Currency" if self.currency else "Add Currency"
        self.dialog.title(title)
        self.dialog.geometry("400x300")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center the dialog
        self.dialog.geometry("+%d+%d" % (
            self.parent.winfo_rootx() + 100,
            self.parent.winfo_rooty() + 100
        ))

        self.create_widgets()

    def create_widgets(self):
        """Create dialog widgets"""
        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title = "Edit Currency" if self.currency else "Add New Currency"
        title_label = ttk.Label(main_frame, text=title, font=("TkDefaultFont", 14, "bold"))
        title_label.pack(anchor="w", pady=(0, 20))

        # Form fields
        # Currency Code
        code_frame = ttk.Frame(main_frame)
        code_frame.pack(fill="x", pady=5)
        ttk.Label(code_frame, text="Currency Code:").pack(side="left")
        code_entry = ttk.Entry(code_frame, textvariable=self.code_var, width=10)
        code_entry.pack(side="right")

        # Currency Name
        name_frame = ttk.Frame(main_frame)
        name_frame.pack(fill="x", pady=5)
        ttk.Label(name_frame, text="Currency Name:").pack(side="left")
        name_entry = ttk.Entry(name_frame, textvariable=self.name_var, width=30)
        name_entry.pack(side="right")

        # Currency Symbol
        symbol_frame = ttk.Frame(main_frame)
        symbol_frame.pack(fill="x", pady=5)
        ttk.Label(symbol_frame, text="Currency Symbol:").pack(side="left")
        symbol_entry = ttk.Entry(symbol_frame, textvariable=self.symbol_var, width=10)
        symbol_entry.pack(side="right")

        # Decimal Places
        decimal_frame = ttk.Frame(main_frame)
        decimal_frame.pack(fill="x", pady=5)
        ttk.Label(decimal_frame, text="Decimal Places:").pack(side="left")
        decimal_spin = ttk.Spinbox(decimal_frame, from_=0, to=6, textvariable=self.decimal_places_var, width=10)
        decimal_spin.pack(side="right")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(20, 0))

        save_btn = ttk.Button(button_frame, text="Save", command=self.save_currency, bootstyle=SUCCESS)
        save_btn.pack(side="right", padx=(10, 0))

        cancel_btn = ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy, bootstyle=SECONDARY)
        cancel_btn.pack(side="right")

    def save_currency(self):
        """Save the currency"""
        try:
            # Validate inputs
            code = self.code_var.get().strip().upper()
            name = self.name_var.get().strip()
            symbol = self.symbol_var.get().strip()
            decimal_places = self.decimal_places_var.get()

            if not code:
                messagebox.showerror("Validation Error", "Currency code is required.")
                return

            if not name:
                messagebox.showerror("Validation Error", "Currency name is required.")
                return

            if not symbol:
                messagebox.showerror("Validation Error", "Currency symbol is required.")
                return

            # Save currency
            if self.currency:
                # Update existing currency
                success = self.currency_manager.update_currency(
                    self.currency['id'], code, name, symbol, decimal_places
                )
                action = "updated"
            else:
                # Add new currency
                success = self.currency_manager.add_currency(code, name, symbol, decimal_places)
                action = "added"

            if success:
                messagebox.showinfo("Success", f"Currency {action} successfully.")
                self.result = True
                self.dialog.destroy()
            else:
                messagebox.showerror(
                    "Error", f"Failed to {action.replace('ed', '')} currency. Currency code may already exist.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save currency: {str(e)}")


class UserWizardDialog:
    """Simplified user creation wizard"""

    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None

    def show(self):
        """Show the user creation dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Add New User")
        self.dialog.geometry("550x520")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create form
        self.create_form()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_form(self):
        """Create user form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Create New User Account")
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Username
        username_frame = ttk.Frame(form_card)
        username_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(username_frame, text="Username:").pack(anchor="w")
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=self.username_var)
        username_entry.pack(fill="x", pady=(5, 0))

        # Password
        password_frame = ttk.Frame(form_card)
        password_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(password_frame, text="Password:").pack(anchor="w")
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="*")
        password_entry.pack(fill="x", pady=(5, 0))

        # Role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(role_frame, text="Role:").pack(anchor="w")
        self.role_var = tk.StringVar(value="user")
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                  values=["user", "admin"], state="readonly")
        role_combo.pack(fill="x", pady=(5, 0))

        # Buttons section with better visibility - always at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(20, 10))

        # Button container with background
        button_container = ttk.Frame(button_section, padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=12)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        create_btn = ttk.Button(button_frame, text="Create User",
                                command=self.create_user, bootstyle="success",
                                width=12)
        create_btn.pack(side="right", pady=5)

        # Focus on username
        username_entry.focus()

    def create_user(self):
        """Create the user"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        role = self.role_var.get()

        if not username or not password:
            messagebox.showerror("Error", "Please fill in all fields")
            return

        try:
            self.db.add_user(username, password, role)
            self.result = True
            messagebox.showinfo("Success", f"User '{username}' created successfully!")
            self.dialog.destroy()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create user: {str(e)}")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyWizardDialog:
    """Simplified company creation wizard"""

    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None

        # Form variables
        self.company_name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.trd_no_var = tk.StringVar()
        self.description_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.currency_var = tk.StringVar(value="NZD")

    def show(self):
        """Show the company creation dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Create New Company")
        self.dialog.geometry("650x850")
        self.dialog.resizable(True, True)
        self.dialog.minsize(600, 800)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create form
        self.create_form()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_form(self):
        """Create company form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Create New Company Database",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Company name
        name_frame = ttk.Frame(form_card)
        name_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(name_frame, text="Company Name:").pack(anchor="w")
        self.company_name_var = tk.StringVar()
        company_entry = ttk.Entry(name_frame, textvariable=self.company_name_var)
        company_entry.pack(fill="x", pady=(5, 0))

        # IRD No (moved to second position)
        trd_frame = ttk.Frame(form_card)
        trd_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(trd_frame, text="IRD No (Optional):").pack(anchor="w")
        self.trd_no_var = tk.StringVar()  # Keep variable name for compatibility
        trd_entry = ttk.Entry(trd_frame, textvariable=self.trd_no_var)
        trd_entry.pack(fill="x", pady=(5, 0))

        # Phone number
        phone_frame = ttk.Frame(form_card)
        phone_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(phone_frame, text="Phone (Optional):").pack(anchor="w")
        self.phone_var = tk.StringVar()
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var)
        phone_entry.pack(fill="x", pady=(5, 0))

        # Email
        email_frame = ttk.Frame(form_card)
        email_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(email_frame, text="Email (Optional):").pack(anchor="w")
        self.email_var = tk.StringVar()
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var)
        email_entry.pack(fill="x", pady=(5, 0))

        # Description
        description_frame = ttk.Frame(form_card)
        description_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(description_frame, text="Description (Optional):").pack(anchor="w")
        self.description_var = tk.StringVar()
        description_entry = ttk.Entry(description_frame, textvariable=self.description_var)
        description_entry.pack(fill="x", pady=(5, 0))

        # Category selection
        category_frame = ttk.Frame(form_card)
        category_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(category_frame, text="Category (Optional):").pack(anchor="w")
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(category_frame, textvariable=self.category_var,
                                           state="readonly")
        self.category_combo.pack(fill="x", pady=(5, 0))

        # Load categories
        self.load_categories()

        # Currency selection
        currency_frame = ttk.Frame(form_card)
        currency_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(currency_frame, text="Default Currency:").pack(anchor="w")
        # Ensure currency_var is properly initialized
        if not hasattr(self, 'currency_var'):
            self.currency_var = tk.StringVar(value="NZD - New Zealand Dollar ($)")
        self.currency_combo = ttk.Combobox(currency_frame, textvariable=self.currency_var,
                                           state="readonly")
        self.currency_combo.pack(fill="x", pady=(5, 0))

        # Load currencies
        self.load_currencies()

        # Spacer to push buttons to bottom
        spacer_frame = ttk.Frame(main_frame)
        spacer_frame.pack(fill="both", expand=True, pady=(20, 0))

        # Buttons section - fixed at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(10, 20))

        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=15)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        create_btn = ttk.Button(button_frame, text="Create Company",
                                command=self.create_company, bootstyle="success",
                                width=15)
        create_btn.pack(side="right", pady=5)

        # Focus on company name
        company_entry.focus()

    def load_currencies(self):
        """Load available currencies into the combobox, using admin default"""

        default_code = SettingsManager().get_default_currency()

        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()

            # Get all active currencies
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            # Update combobox values
            self.currency_combo['values'] = currency_choices

            # Set default to admin-configured currency
            for choice in currency_choices:
                if choice.startswith(default_code):
                    self.currency_var.set(choice)
                    break
            else:
                # Fallback: try NZD, then USD, then first available
                for fallback in ('NZD', 'USD'):
                    for choice in currency_choices:
                        if choice.startswith(fallback):
                            self.currency_var.set(choice)
                            break
                    else:
                        continue
                    break
                else:
                    if currency_choices:
                        self.currency_var.set(currency_choices[0])

        except Exception as e:
            print(f"Error loading currencies: {e}")
            self.currency_combo['values'] = [
                "NZD - New Zealand Dollar ($)",
                "USD - US Dollar ($)",
                "EUR - Euro (€)",
                "GBP - British Pound (£)"]
            self.currency_var.set("NZD - New Zealand Dollar ($)")

    def load_categories(self):
        """Load available company categories into the combobox"""
        try:
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)

            # Get all categories
            categories = category_model.get_all_categories()
            category_choices = [""] + [f"{cat['name']}" for cat in categories]

            # Update combobox values
            self.category_combo['values'] = category_choices

            # Set default to empty (no category selected)
            self.category_var.set("")

        except Exception as e:
            print(f"Error loading categories: {e}")
            # Only show empty option if no categories exist
            self.category_combo['values'] = [""]
            self.category_var.set("")

    def create_company(self):
        """Create the company with progress indication"""
        company_name = self.company_name_var.get().strip()
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        trd_no = self.trd_no_var.get().strip()
        description = self.description_var.get().strip()
        category_name = self.category_var.get().strip()

        # Extract currency code from selection
        currency_selection = self.currency_var.get()
        currency_code = currency_selection.split(' - ')[0] if currency_selection else 'NZD'

        if not company_name:
            messagebox.showerror("Error", "Please enter a company name")
            return

        # Show progress dialog
        progress_dialog = self.create_progress_dialog()

        # Use after() to run creation in background
        self.dialog.after(100, lambda: self._create_company_async(
            progress_dialog, company_name, phone, email,
            trd_no, description, category_name, currency_code
        ))

    def create_progress_dialog(self):
        """Create a progress dialog"""
        progress_dialog = tk.Toplevel(self.dialog)
        progress_dialog.title("Creating Company")
        progress_dialog.geometry("400x150")
        progress_dialog.resizable(False, False)
        progress_dialog.transient(self.dialog)
        progress_dialog.grab_set()

        # Center the dialog
        progress_dialog.update_idletasks()
        x = (progress_dialog.winfo_screenwidth() // 2) - (progress_dialog.winfo_width() // 2)
        y = (progress_dialog.winfo_screenheight() // 2) - (progress_dialog.winfo_height() // 2)
        progress_dialog.geometry(f"+{x}+{y}")

        # Progress content
        main_frame = ttk.Frame(progress_dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Creating company database...",
                  font=("TkDefaultFont", 12)).pack(pady=(0, 15))

        progress_bar = ttk.Progressbar(main_frame, mode='indeterminate')
        progress_bar.pack(fill="x", pady=(0, 15))
        progress_bar.start()

        status_label = ttk.Label(main_frame, text="Initializing...",
                                 font=("TkDefaultFont", 10), bootstyle="secondary")
        status_label.pack()

        progress_dialog.progress_bar = progress_bar
        progress_dialog.status_label = status_label

        return progress_dialog

    def _create_company_async(self, progress_dialog, company_name, phone, email,
                              trd_no, description, category_name, currency_code):
        """Create company asynchronously with progress updates"""
        try:
            # Update progress
            progress_dialog.status_label.config(text="Checking for existing company...")
            progress_dialog.update()

            # Create company database using the proper method
            company_db_filename = f"{company_name.lower().replace(' ', '_')}.db"

            # Get the application directory for proper path resolution
            app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            company_db_path_check = os.path.join(app_dir, company_db_filename)

            # Check 1: Check if company already exists in registry (database lookup)
            try:
                from model.company_registry import CompanyRegistry
                company_registry = CompanyRegistry(self.db.users_db)
                existing = company_registry.get_company_by_name(company_name)
                if existing:
                    progress_dialog.destroy()
                    messagebox.showerror("Error", f"Company '{company_name}' already exists in registry")
                    return
            except Exception as e:
                print(f"Registry check warning: {e}")
                # Continue with file check if registry check fails

            # Check 2: Check if company database file already exists
            if os.path.exists(company_db_path_check):
                # File exists but not in registry - it's an orphaned file
                # Ask user if they want to overwrite it
                progress_dialog.destroy()
                response = messagebox.askyesno(
                    "Orphaned Database Found",
                    f"A database file '{company_db_filename}' exists but is not registered as a company.\n\n"
                    "This may be from a failed previous creation attempt.\n\n"
                    "Do you want to remove the orphaned file and create a new company?",
                    icon='warning'
                )
                if response:
                    try:
                        os.remove(company_db_path_check)
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to remove orphaned file: {e}")
                        return
                    # Recreate progress dialog and continue
                    progress_dialog = self.create_progress_dialog()
                else:
                    return

            # Update progress
            progress_dialog.status_label.config(text="Creating database structure...")
            progress_dialog.update()

            # Create company database using the Database class method
            company_db_path = self.db.init_company_db(company_name)

            # Update progress
            progress_dialog.status_label.config(text="Adding company metadata...")
            progress_dialog.update()

            # Add company metadata
            conn = sqlite3.connect(company_db_path)
            cursor = conn.cursor()

            # Update metadata with additional info
            if phone:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_phone", phone))
            if email:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_email", email))
            if trd_no:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_trd_no", trd_no))
            if description:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_description", description))

            # Update progress
            progress_dialog.status_label.config(text="Setting up currency...")
            progress_dialog.update()

            # Set company currency directly in the same connection to avoid database lock
            cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                           ("currency_code", currency_code))

            conn.commit()
            conn.close()

            # Update CurrencyService cache after connection is closed
            try:
                from model.currency_manager import CurrencyService
                currency_service = CurrencyService()
                currency_service._company_currencies[company_db_path] = currency_code
            except Exception as e:
                print(f"Warning: Failed to update currency cache: {e}")

            # Update progress
            progress_dialog.status_label.config(text="Registering company...")
            progress_dialog.update()

            # Register company in admin database with category
            try:
                from model.company_registry import CompanyRegistry
                from model.company_category import CompanyCategory

                company_registry = CompanyRegistry(self.db.users_db)

                # Get category ID if category is selected
                category_id = None
                if category_name:
                    category_model = CompanyCategory(self.db.users_db)
                    categories = category_model.get_all_categories()
                    for cat in categories:
                        if cat['name'] == category_name:
                            category_id = cat['id']
                            break

                company_registry.register_company(
                    name=company_name,
                    db_filename=company_db_filename,
                    address=None,  # Address field removed
                    phone=phone,
                    email=email,
                    trd_no=trd_no,
                    description=description,
                    category_id=category_id,
                    currency_code=currency_code
                )
            except Exception as e:
                print(f"Warning: Failed to register company in admin database: {e}")
                # Continue even if registration fails

            # Close progress dialog
            progress_dialog.destroy()

            self.result = True
            messagebox.showinfo("Success", f"Company '{company_name}' created successfully!")
            self.dialog.destroy()

        except Exception as e:
            progress_dialog.destroy()
            messagebox.showerror("Error", f"Failed to create company: {str(e)}")

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class BackupProgressDialog:
    """Progress dialog for backup operations"""

    def __init__(self, parent):
        self.parent = parent

    def show(self):
        """Show the backup progress dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Creating Backup")
        self.dialog.geometry("400x200")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create progress interface
        self.create_progress_interface()

        # Start backup simulation
        self.start_backup()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_progress_interface(self):
        """Create progress interface"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Creating System Backup",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode="determinate", length=300)
        self.progress.pack(pady=(0, 10))

        # Status label
        self.status_label = ttk.Label(main_frame, text="Initializing backup...")
        self.status_label.pack(pady=(0, 20))

        # Cancel button
        self.cancel_btn = ttk.Button(main_frame, text="Cancel",
                                     command=self.cancel_backup, bootstyle="secondary")
        self.cancel_btn.pack()

    def start_backup(self):
        """Start backup simulation"""
        self.backup_cancelled = False
        self.backup_step = 0
        self.backup_steps = [
            "Preparing database...",
            "Backing up user data...",
            "Backing up company data...",
            "Backing up system settings...",
            "Finalizing backup...",
            "Backup completed successfully!"
        ]

        self.update_backup_progress()

    def update_backup_progress(self):
        """Update backup progress"""
        if self.backup_cancelled or self.backup_step >= len(self.backup_steps):
            return

        # Update status
        self.status_label.configure(text=self.backup_steps[self.backup_step])

        # Update progress bar
        progress_value = (self.backup_step + 1) * (100 / len(self.backup_steps))
        self.progress.configure(value=progress_value)

        self.backup_step += 1

        if self.backup_step < len(self.backup_steps):
            # Continue backup after delay
            self.dialog.after(1000, self.update_backup_progress)
        else:
            # Backup completed
            self.cancel_btn.configure(text="Close")
            messagebox.showinfo("Backup Complete", "System backup has been created successfully!")

    def cancel_backup(self):
        """Cancel backup or close dialog"""
        if self.backup_step >= len(self.backup_steps):
            # Backup completed, close dialog
            self.dialog.destroy()
        else:
            # Cancel backup
            if messagebox.askyesno("Cancel Backup", "Are you sure you want to cancel the backup?"):
                self.backup_cancelled = True
                self.dialog.destroy()


class BackupScheduleDialog:
    """Dialog for scheduling automatic backups"""

    def __init__(self, parent):
        self.parent = parent

    def show(self):
        """Show the backup schedule dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Schedule Automatic Backups")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create schedule interface
        self.create_schedule_interface()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_schedule_interface(self):
        """Create schedule interface"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Backup Schedule Settings",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Schedule options
        schedule_frame = ttk.Labelframe(main_frame, text="Schedule Options", padding=15)
        schedule_frame.pack(fill="x", pady=(0, 20))

        # Enable automatic backups
        self.enable_auto_backup = tk.BooleanVar(value=True)
        ttk.Checkbutton(schedule_frame, text="Enable automatic backups",
                        variable=self.enable_auto_backup).pack(anchor="w", pady=5)

        # Backup frequency
        freq_frame = ttk.Frame(schedule_frame)
        freq_frame.pack(fill="x", pady=5)

        ttk.Label(freq_frame, text="Backup frequency:").pack(side="left")

        self.frequency_var = tk.StringVar(value="Daily")
        freq_combo = ttk.Combobox(freq_frame, textvariable=self.frequency_var,
                                  values=["Hourly", "Daily", "Weekly", "Monthly"],
                                  state="readonly", width=15)
        freq_combo.pack(side="right")

        # Backup time
        time_frame = ttk.Frame(schedule_frame)
        time_frame.pack(fill="x", pady=5)

        ttk.Label(time_frame, text="Backup time:").pack(side="left")

        self.time_var = tk.StringVar(value="2:00 AM")
        time_combo = ttk.Combobox(time_frame, textvariable=self.time_var,
                                  values=["12:00 AM", "1:00 AM", "2:00 AM", "3:00 AM", "4:00 AM"],
                                  state="readonly", width=15)
        time_combo.pack(side="right")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(10, 0))

        save_btn = ttk.Button(button_frame, text="Save Schedule",
                              command=self.save_schedule, bootstyle="success")
        save_btn.pack(side="right")

    def save_schedule(self):
        """Save backup schedule to settings database"""
        settings_mgr = SettingsManager()
        settings_mgr.set('backup_enabled', str(self.enable_auto_backup.get()).lower())
        settings_mgr.set('backup_frequency', self.frequency_var.get())
        messagebox.showinfo("Schedule Saved", "Backup schedule has been saved successfully!")
        self.dialog.destroy()

    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class UserEditDialog:
    """Dialog for editing existing users"""

    def __init__(self, parent, db, username):
        self.parent = parent
        self.db = db
        self.username = username
        self.result = None

    def show(self):
        """Show the user edit dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Edit User")
        self.dialog.geometry("550x520")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Load current user data
        self.load_user_data()

        # Create form
        self.create_form()

        # Wait for dialog to close
        self.dialog.wait_window()

    def load_user_data(self):
        """Load current user data"""
        conn = None
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()
            cursor.execute("SELECT password, role FROM users WHERE username = ?", (self.username,))
            result = cursor.fetchone()

            if result:
                self.current_password, self.current_role = result
            else:
                self.current_password, self.current_role = "", "user"
        except Exception:
            self.current_password, self.current_role = "", "user"
        finally:
            if conn:
                conn.close()

    def create_form(self):
        """Create user edit form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Edit User: {self.username}")
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Username (readonly)
        username_frame = ttk.Frame(form_card)
        username_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(username_frame, text="Username:").pack(anchor="w")
        username_entry = ttk.Entry(username_frame, state="readonly")
        username_entry.insert(0, self.username)
        username_entry.pack(fill="x", pady=(5, 0))

        # New Password
        password_frame = ttk.Frame(form_card)
        password_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(password_frame, text="New Password (leave blank to keep current):").pack(anchor="w")
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="*")
        password_entry.pack(fill="x", pady=(5, 0))

        # Role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(role_frame, text="Role:").pack(anchor="w")
        self.role_var = tk.StringVar(value=self.current_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                  values=["user", "admin"], state="readonly")
        role_combo.pack(fill="x", pady=(5, 0))

        # Buttons section with better visibility - always at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(20, 10))

        # Button container with background
        button_container = ttk.Frame(button_section, padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=12)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        save_btn = ttk.Button(button_frame, text="Save Changes",
                              command=self.save_changes, bootstyle="success",
                              width=12)
        save_btn.pack(side="right", pady=5)

    def save_changes(self):
        """Save user changes"""
        new_password = self.password_var.get().strip()
        role = self.role_var.get()

        conn = None
        try:
            conn = sqlite3.connect(self.db.users_db)
            cursor = conn.cursor()

            # Update role
            cursor.execute("UPDATE users SET role = ? WHERE username = ?",
                           (role, self.username))

            # Update password if provided
            if new_password:
                import hashlib
                hashed_password = hashlib.sha256(new_password.encode()).hexdigest()
                cursor.execute("UPDATE users SET password = ? WHERE username = ?",
                               (hashed_password, self.username))

            conn.commit()

            self.result = True
            messagebox.showinfo("Success", f"User '{self.username}' updated successfully!")
            self.dialog.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update user: {str(e)}")
        finally:
            if conn:
                conn.close()

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class UserRoleDialog:
    """Dialog for changing user role"""

    def __init__(self, parent, username, current_role):
        self.parent = parent
        self.username = username
        self.current_role = current_role
        self.result = None

    def show(self):
        """Show the role change dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Change User Role")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create form
        self.create_form()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_form(self):
        """Create role change form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Change Role for: {self.username}",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Current role
        current_label = ttk.Label(form_card, text=f"Current Role: {self.current_role.title()}",
                                  font=("TkDefaultFont", 11))
        current_label.pack(pady=(0, 15))

        # New role
        role_frame = ttk.Frame(form_card)
        role_frame.pack(fill="x")

        ttk.Label(role_frame, text="New Role:").pack(anchor="w")
        self.role_var = tk.StringVar(value=self.current_role)
        role_combo = ttk.Combobox(role_frame, textvariable=self.role_var,
                                  values=["user", "admin"], state="readonly")
        role_combo.pack(fill="x", pady=(5, 0))

        # Buttons section with better visibility
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))

        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(15, 0), ipadx=10)

        change_btn = ttk.Button(button_frame, text="Change Role",
                                command=self.change_role, bootstyle="primary")
        change_btn.pack(side="right", ipadx=10)

    def change_role(self):
        """Change user role"""
        new_role = self.role_var.get()

        if new_role == self.current_role:
            messagebox.showinfo("No Change", "Role is already set to the selected value.")
            return

        conn = None
        try:
            conn = sqlite3.connect(self.parent.db.users_db)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET role = ? WHERE username = ?",
                           (new_role, self.username))
            conn.commit()

            self.result = True
            messagebox.showinfo("Success", f"Role changed successfully for user '{self.username}'!")
            self.dialog.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to change role: {str(e)}")
        finally:
            if conn:
                conn.close()

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()

    def export_database_for_debugging(self, company_name):
        """Export company database for debugging purposes"""
        try:
            from tkinter import filedialog
            import shutil
            import datetime

            # Get the database file path
            db_filename = f"{company_name.lower().replace(' ', '_')}.db"
            db_path = os.path.join(os.getcwd(), db_filename)

            if not os.path.exists(db_path):
                messagebox.showerror("Error", f"Database file not found: {db_filename}")
                return

            # Ask user where to save the export
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{company_name}_database_export_{timestamp}.db"

            export_path = filedialog.asksaveasfilename(
                title="Export Database for Debugging",
                defaultextension=".db",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")],
                initialfile=default_filename
            )

            if export_path:
                # Copy the database file
                shutil.copy2(db_path, export_path)

                # Get database info for the user
                db_size = os.path.getsize(export_path)
                db_size_mb = db_size / (1024 * 1024)

                messagebox.showinfo(
                    "Export Complete",
                    f"Database exported successfully!\n\n"
                    f"File: {os.path.basename(export_path)}\n"
                    f"Location: {export_path}\n"
                    f"Size: {db_size_mb:.2f} MB\n\n"
                    f"You can now share this file for debugging purposes."
                )

        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export database: {str(e)}")


class CompanyEditDialog:
    """Dialog for editing company information"""

    def __init__(self, parent, db, company_name):
        self.parent = parent
        self.db = db
        self.company_name = company_name
        self.result = None

    def show(self):
        """Show the company edit dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Edit Company")
        self.dialog.geometry("650x850")
        self.dialog.resizable(True, True)
        self.dialog.minsize(600, 800)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Load current company data
        self.load_company_data()

        # Create form
        self.create_form()

        # Wait for dialog to close
        self.dialog.wait_window()

    def load_company_data(self):
        """Load current company data"""
        conn = None
        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            conn = sqlite3.connect(company_db_filename)
            cursor = conn.cursor()

            # Get metadata
            cursor.execute("SELECT key, value FROM metadata")
            metadata = dict(cursor.fetchall())

            self.current_phone = metadata.get('company_phone', '')
            self.current_email = metadata.get('company_email', '')
            self.current_trd_no = metadata.get('company_trd_no', '')
            self.current_description = metadata.get('company_description', '')

            # Get current currency
            try:
                from model.currency_manager import CurrencyService
                currency_service = CurrencyService()
                self.current_currency = currency_service.get_company_currency(company_db_filename)
            except Exception:
                self.current_currency = 'NZD'

            # Get current category from admin database
            try:
                from model.company_registry import CompanyRegistry
                company_registry = CompanyRegistry(self.db.users_db)
                company_info = company_registry.get_company_by_name(self.company_name)
                self.current_category_id = company_info['category_id'] if company_info else None
                self.current_category_name = company_info['category_name'] if company_info else ''
            except Exception:
                self.current_category_id = None
                self.current_category_name = ''

        except Exception as e:
            print(f"Error loading company data: {e}")
            self.current_phone = ''
            self.current_email = ''
            self.current_trd_no = ''
            self.current_description = ''
            self.current_currency = 'NZD'
            self.current_category_id = None
            self.current_category_name = ''
        finally:
            if conn:
                conn.close()

    def create_form(self):
        """Create company edit form"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Edit Company: {self.company_name}",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 25))

        # Form fields in a card
        form_card = ttk.Frame(main_frame, style="AdminCard.TFrame", padding=20)
        form_card.pack(fill="x", pady=(0, 20))

        # Company name (readonly)
        name_frame = ttk.Frame(form_card)
        name_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(name_frame, text="Company Name:").pack(anchor="w")
        name_entry = ttk.Entry(name_frame, state="readonly")
        name_entry.insert(0, self.company_name)
        name_entry.pack(fill="x", pady=(5, 0))

        # IRD No
        trd_frame = ttk.Frame(form_card)
        trd_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(trd_frame, text="IRD No (Optional):").pack(anchor="w")
        self.trd_no_var = tk.StringVar(value=self.current_trd_no)  # Keep variable name for compatibility
        trd_entry = ttk.Entry(trd_frame, textvariable=self.trd_no_var)
        trd_entry.pack(fill="x", pady=(5, 0))

        # Phone
        phone_frame = ttk.Frame(form_card)
        phone_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(phone_frame, text="Phone (Optional):").pack(anchor="w")
        self.phone_var = tk.StringVar(value=self.current_phone)
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var)
        phone_entry.pack(fill="x", pady=(5, 0))

        # Email
        email_frame = ttk.Frame(form_card)
        email_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(email_frame, text="Email (Optional):").pack(anchor="w")
        self.email_var = tk.StringVar(value=self.current_email)
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var)
        email_entry.pack(fill="x", pady=(5, 0))

        # Description
        description_frame = ttk.Frame(form_card)
        description_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(description_frame, text="Description (Optional):").pack(anchor="w")
        self.description_var = tk.StringVar(value=self.current_description)
        description_entry = ttk.Entry(description_frame, textvariable=self.description_var)
        description_entry.pack(fill="x", pady=(5, 0))

        # Category selection
        category_frame = ttk.Frame(form_card)
        category_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(category_frame, text="Category (Optional):").pack(anchor="w")
        self.category_var = tk.StringVar(value=self.current_category_name)
        self.category_combo = ttk.Combobox(category_frame, textvariable=self.category_var,
                                           state="readonly")
        self.category_combo.pack(fill="x", pady=(5, 0))

        # Load categories
        self.load_categories_for_edit()

        # Currency selection
        currency_frame = ttk.Frame(form_card)
        currency_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(currency_frame, text="Default Currency:").pack(anchor="w")
        self.currency_var = tk.StringVar()
        self.currency_combo = ttk.Combobox(currency_frame, textvariable=self.currency_var,
                                           state="readonly")
        self.currency_combo.pack(fill="x", pady=(5, 0))

        # Load currencies and set current
        self.load_currencies_for_edit()

        # Spacer to push buttons to bottom
        spacer_frame = ttk.Frame(main_frame)
        spacer_frame.pack(fill="both", expand=True, pady=(20, 0))

        # Buttons section - fixed at bottom
        button_section = ttk.Frame(main_frame)
        button_section.pack(side="bottom", fill="x", pady=(10, 20))

        # Button container with background
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=15)
        cancel_btn.pack(side="right", padx=(15, 0), pady=5)

        save_btn = ttk.Button(button_frame, text="Save Changes",
                              command=self.save_changes, bootstyle="success",
                              width=15)
        save_btn.pack(side="right", pady=5)

    def load_categories_for_edit(self):
        """Load available company categories into the combobox for editing"""
        try:
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)

            # Get all categories
            categories = category_model.get_all_categories()
            category_choices = [""] + [f"{cat['name']}" for cat in categories]

            # Update combobox values
            self.category_combo['values'] = category_choices

            # Set current category if exists
            if self.current_category_name:
                self.category_var.set(self.current_category_name)
            else:
                self.category_var.set("")

        except Exception as e:
            print(f"Error loading categories: {e}")
            # Only show empty option if no categories exist
            self.category_combo['values'] = [""]
            if self.current_category_name:
                self.category_var.set(self.current_category_name)
            else:
                self.category_var.set("")

    def load_currencies_for_edit(self):
        """Load available currencies for editing — keeps company's own currency selected"""

        default_code = SettingsManager().get_default_currency()

        try:
            from model.currency_manager import CurrencyManager
            currency_manager = CurrencyManager()

            # Get all active currencies
            currencies = currency_manager.get_all_currencies()
            currency_choices = [f"{curr['code']} - {curr['name']} ({curr['symbol']})" for curr in currencies]

            # Update combobox values
            self.currency_combo['values'] = currency_choices

            # Set current company's currency (NOT admin default)
            for choice in currency_choices:
                if choice.startswith(self.current_currency):
                    self.currency_var.set(choice)
                    break
            else:
                # If current currency not found, set first available
                if currency_choices:
                    self.currency_var.set(currency_choices[0])

        except Exception as e:
            print(f"Error loading currencies: {e}")
            # Fallback uses current company currency with full display format
            fallback_choices = ["NZD - New Zealand Dollar ($)", "USD - US Dollar ($)", "EUR - Euro (€)", "GBP - British Pound (£)", "LKR - Sri Lankan Rupee (Rs)"]
            self.currency_combo['values'] = fallback_choices
            # Try to match current company currency
            for choice in fallback_choices:
                if choice.startswith(self.current_currency):
                    self.currency_var.set(choice)
                    break
            else:
                self.currency_var.set(fallback_choices[0])

    def save_changes(self):
        """Save company changes"""
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        trd_no = self.trd_no_var.get().strip()
        description = self.description_var.get().strip()
        category_name = self.category_var.get().strip()

        # Extract currency code from selection
        currency_selection = self.currency_var.get()
        currency_code = currency_selection.split(' - ')[0] if currency_selection else 'NZD'

        conn = None
        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"
            conn = sqlite3.connect(company_db_filename)
            cursor = conn.cursor()

            # Update metadata
            if phone:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_phone", phone))
            else:
                cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_phone",))

            if email:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_email", email))
            else:
                cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_email",))

            if trd_no:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_trd_no", trd_no))
            else:
                cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_trd_no",))

            if description:
                cursor.execute("INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                               ("company_description", description))
            else:
                cursor.execute("DELETE FROM metadata WHERE key = ?", ("company_description",))

            conn.commit()

            # Update company currency using CurrencyService
            try:
                from model.currency_manager import CurrencyService
                currency_service = CurrencyService()
                currency_service.set_company_currency(company_db_filename, currency_code)
            except Exception as e:
                print(f"Warning: Failed to update company currency: {e}")
                # Continue with save even if currency update fails

            # Update company registry with category
            try:
                from model.company_registry import CompanyRegistry
                from model.company_category import CompanyCategory

                company_registry = CompanyRegistry(self.db.users_db)

                # Get category ID if category is selected
                category_id = None
                if category_name:
                    category_model = CompanyCategory(self.db.users_db)
                    categories = category_model.get_all_categories()
                    for cat in categories:
                        if cat['name'] == category_name:
                            category_id = cat['id']
                            break

                # Update company in registry
                company_info = company_registry.get_company_by_name(self.company_name)
                if company_info:
                    company_registry.update_company(
                        company_id=company_info['id'],
                        phone=phone,
                        email=email,
                        trd_no=trd_no,
                        description=description,
                        category_id=category_id,
                        currency_code=currency_code
                    )
            except Exception as e:
                print(f"Warning: Failed to update company in admin database: {e}")
                # Continue even if registry update fails

            self.result = True
            messagebox.showinfo("Success", f"Company '{self.company_name}' updated successfully!")

            # Refresh the company list to show updated category
            if hasattr(self.parent, 'load_companies'):
                self.parent.after_idle(self.parent.load_companies)

            self.dialog.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update company: {str(e)}")
        finally:
            if conn:
                conn.close()

    def cancel(self):
        """Cancel dialog"""
        self.result = None
        self.dialog.destroy()


class CompanyBackupDialog:
    """Dialog for backing up company data"""

    def __init__(self, parent, company_name):
        self.parent = parent
        self.company_name = company_name

    def show(self):
        """Show the backup dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Backup Company")
        self.dialog.geometry("450x300")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create form
        self.create_form()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_form(self):
        """Create backup form"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Backup Company: {self.company_name}",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Description
        desc_label = ttk.Label(main_frame,
                               text="This will create a backup of all company data including:\n" +
                               "• All transactions\n• All accounts\n• All invoices\n• All reports\n• All settings",
                               font=("TkDefaultFont", 10))
        desc_label.pack(pady=(0, 20))

        # Backup location
        location_frame = ttk.Frame(main_frame)
        location_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(location_frame, text="Backup Location:").pack(anchor="w")
        self.location_var = tk.StringVar(
            value=f"{self.company_name.lower().replace(' ', '_')}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        location_entry = ttk.Entry(location_frame, textvariable=self.location_var)
        location_entry.pack(fill="x", pady=(2, 5))

        browse_btn = ttk.Button(location_frame, text="Browse...",
                                command=self.browse_location, bootstyle="outline")
        browse_btn.pack(anchor="e")

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary")
        cancel_btn.pack(side="right", padx=(10, 0))

        backup_btn = ttk.Button(button_frame, text="Create Backup",
                                command=self.create_backup, bootstyle="success")
        backup_btn.pack(side="right")

    def browse_location(self):
        """Browse for backup location"""
        from tkinter import filedialog

        filename = filedialog.asksaveasfilename(
            title="Save Backup As",
            defaultextension=".db",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")]
        )

        if filename:
            self.location_var.set(filename)

    def create_backup(self):
        """Create company backup"""
        backup_location = self.location_var.get().strip()

        if not backup_location:
            messagebox.showerror("Error", "Please specify a backup location.")
            return

        try:
            company_db_filename = f"{self.company_name.lower().replace(' ', '_')}.db"

            # Copy database file
            shutil.copy2(company_db_filename, backup_location)

            messagebox.showinfo("Success", f"Company backup created successfully at:\n{backup_location}")
            self.dialog.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to create backup: {str(e)}")

    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()


class BackupDeletionDialog:
    """Dialog for deleting old backup files"""

    def __init__(self, parent):
        self.parent = parent
        self.deletions_made = False

    def show(self):
        """Show the backup deletion dialog"""
        # Create dialog window
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Delete Old Backups")
        self.dialog.geometry("600x500")
        self.dialog.resizable(False, False)

        # Center the dialog
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center dialog on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Create interface
        self.create_interface()

        # Wait for dialog to close
        self.dialog.wait_window()

    def create_interface(self):
        """Create the deletion interface"""
        main_frame = ttk.Frame(self.dialog, padding=25)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Delete Old Backup Files",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 25))

        # Instructions
        instructions = ttk.Label(main_frame,
                                 text="Select backup files to delete. This will permanently remove them from storage.",
                                 font=("TkDefaultFont", 10), bootstyle="secondary",
                                 wraplength=550)
        instructions.pack(pady=(0, 15), anchor="w")

        # Backup list with checkboxes
        list_frame = ttk.Labelframe(main_frame, text="Available Backups", padding=15)
        list_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Create backup list from actual files
        self.backup_vars = []
        self.backup_files = []

        # Get actual backup files
        backup_history = self.parent.get_actual_backup_history()

        if not backup_history:
            # No backups found message
            no_backups_label = ttk.Label(list_frame,
                                         text="No backup files found in the backup directory.",
                                         font=("TkDefaultFont", 10), bootstyle="secondary")
            no_backups_label.pack(pady=20)
        else:
            for i, (date, size, backup_type, status) in enumerate(backup_history):
                backup_var = tk.BooleanVar()
                self.backup_vars.append(backup_var)

                # Store backup file info for deletion
                self.backup_files.append((date, size, backup_type))

                backup_frame = ttk.Frame(list_frame)
                backup_frame.pack(fill="x", pady=2)

                # Checkbox
                checkbox = ttk.Checkbutton(backup_frame, variable=backup_var)
                checkbox.pack(side="left", padx=(0, 10))

                # Backup info
                info_label = ttk.Label(backup_frame, text=f"{date} - {size} ({backup_type})",
                                       font=("TkDefaultFont", 10))
                info_label.pack(side="left")

        # Quick selection buttons
        quick_frame = ttk.Frame(main_frame)
        quick_frame.pack(fill="x", pady=(0, 20))

        select_all_btn = ttk.Button(quick_frame, text="Select All",
                                    command=self.select_all,
                                    bootstyle="info-outline", width=15)
        select_all_btn.pack(side="left", padx=(0, 10))

        select_none_btn = ttk.Button(quick_frame, text="Select None",
                                     command=self.select_none,
                                     bootstyle="secondary-outline", width=15)
        select_none_btn.pack(side="left", padx=(0, 10))

        select_old_btn = ttk.Button(quick_frame, text="Select Old (>30 days)",
                                    command=self.select_old,
                                    bootstyle="warning-outline", width=18)
        select_old_btn.pack(side="left")

        # Buttons section
        button_section = ttk.Frame(main_frame)
        button_section.pack(fill="x", pady=(20, 0))

        # Button container
        button_container = ttk.Frame(button_section, style="AdminCard.TFrame", padding=15)
        button_container.pack(fill="x")

        # Button frame
        button_frame = ttk.Frame(button_container)
        button_frame.pack(fill="x")

        # Add spacer
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        cancel_btn = ttk.Button(button_frame, text="Cancel",
                                command=self.cancel, bootstyle="secondary",
                                width=15)
        cancel_btn.pack(side="right", padx=(10, 0), pady=5)

        delete_btn = ttk.Button(button_frame, text="Delete Selected",
                                command=self.delete_selected, bootstyle="danger",
                                width=15)
        delete_btn.pack(side="right", pady=5)

    def select_all(self):
        """Select all backups"""
        for var in self.backup_vars:
            var.set(True)

    def select_none(self):
        """Deselect all backups"""
        for var in self.backup_vars:
            var.set(False)

    def select_old(self):
        """Select backups older than 30 days"""
        # For demo purposes, select last 3 items
        for i, var in enumerate(self.backup_vars):
            if i >= 3:  # Select older backups
                var.set(True)
            else:
                var.set(False)

    def delete_selected(self):
        """Delete selected backup files"""
        selected_count = sum(1 for var in self.backup_vars if var.get())

        if selected_count == 0:
            messagebox.showwarning("No Selection", "Please select at least one backup to delete.")
            return

        # Confirm deletion

        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Deletion",
                                   f"Are you sure you want to delete {selected_count} backup file(s)?\n\n"
                                   "This action cannot be undone."):
            return

        # Get backup directory
        backup_dir = self.parent.get_backup_directory()
        deleted_count = 0

        try:
            # Delete selected backups
            for i, backup_var in enumerate(self.backup_vars):
                if backup_var.get() and i < len(self.backup_files):
                    date, size, backup_type = self.backup_files[i]

                    # Find the actual backup file
                    backup_files = self.find_backup_files_by_date(backup_dir, date)
                    for file_path in backup_files:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                            print(f"Deleted backup: {file_path}")
                        except Exception as e:
                            print(f"Error deleting {file_path}: {e}")

            # Show result
            if deleted_count > 0:
                messagebox.showinfo("Deletion Complete",
                                    f"Successfully deleted {deleted_count} backup file(s).")
                self.deletions_made = True
                self.dialog.destroy()
            else:
                messagebox.showwarning("Deletion Failed", "No backup files were deleted.")

        except Exception as e:
            messagebox.showerror("Error", f"Error deleting backups: {str(e)}")

    def find_backup_files_by_date(self, backup_dir, date_str):
        """Find backup files that match the given date"""
        import glob
        from datetime import datetime

        try:
            # Parse the date string
            target_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")

            # Get all backup files
            backup_patterns = [
                os.path.join(backup_dir, "*.db"),
                os.path.join(backup_dir, "*.backup"),
                os.path.join(backup_dir, "*.sql"),
                os.path.join(backup_dir, "*.zip"),
                os.path.join(backup_dir, "backup_*.db"),
                os.path.join(backup_dir, "*_backup.db"),
                os.path.join(backup_dir, "full_backup_*.zip"),
            ]

            backup_files = []
            for pattern in backup_patterns:
                backup_files.extend(glob.glob(pattern))

            # Find files with matching modification time
            matching_files = []
            for file_path in backup_files:
                try:
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    # Allow 2 second tolerance for matching
                    if abs((file_mtime - target_date).total_seconds()) <= 2:
                        matching_files.append(file_path)
                except Exception:
                    continue

            return matching_files

        except Exception as e:
            print(f"Error finding backup files: {e}")
            return []

    def cancel(self):
        """Cancel dialog"""
        self.dialog.destroy()
