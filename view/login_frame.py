import os
import sys
import tkinter as tk
import logging
logger = logging.getLogger(__name__)

# --- Import Pillow for image resizing ---
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    logger.warning("Warning: Pillow library not found. Logo resizing disabled.")
    logger.info("Install using: pip install Pillow")

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.toast import ToastNotification

# Import resource path utility
try:
    from utils.app_initialization import get_resource_path
except ImportError:
    def get_resource_path(relative_path):
        """Fallback function if import fails"""
        return os.path.join(os.path.abspath("."), relative_path)

# Import font management
from utils.font_helper import FontHelper


class LoginFrame(ttk.Frame):
    """Login screen as a frame instead of a standalone window"""

    # --- Define Target Logo Size ---
    LOGO_SIZE = (80, 80)  # Resize logo to 80x80 pixels

    def __init__(self, parent, auth_callback):
        super().__init__(parent)
        self.parent = parent
        self.auth_callback = auth_callback
        self.title = "Cashbook Login"

        # --- Style Definitions ---
        self.PRIMARY = "#0078D4"
        self.SECONDARY_TEXT = "#5E5E5E"
        self.ACCENT = "#107C10"
        self.BACKGROUND_WHITE = "#FFFFFF"
        self.BORDER_COLOR = "#D1D1D1"

        # --- Apply ttkbootstrap theme ---
        self.style = ttk.Style()

        # --- Main Container ---
        self.container = ttk.Frame(self)
        self.style.configure('TFrame', background=self.BACKGROUND_WHITE)
        self.container.pack(expand=True, fill="both")

        # --- Create centered content frame ---
        self.frame = ttk.Frame(self.container, style='TFrame')
        self.frame.place(relx=0.5, rely=0.5, anchor="center")

        self.create_widgets()

    def create_widgets(self):
        # --- Logo ---
        self.load_logo()

        # --- Title ---
        title_label = ttk.Label(
            self.frame,
            text="Cashbook Login",
            font=FontHelper.get_segoe_ui_font(18, "bold"),
            foreground=self.PRIMARY,
            style='TLabel'
        )
        title_label.pack(pady=(0, 20))

        # --- Username Field ---
        username_label = ttk.Label(
            self.frame,
            text="Username",
            font=FontHelper.get_segoe_ui_font(11),
            style='TLabel'
        )
        username_label.pack(anchor="w", pady=(5, 2))

        self.username_entry = ttk.Entry(
            self.frame, font=FontHelper.get_segoe_ui_font(11), width=35
        )
        self.username_entry.pack(fill="x", pady=(0, 15), ipady=6)

        # Enter in username -> focus password
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus_set())

        # --- Password Field ---
        password_label = ttk.Label(
            self.frame,
            text="Password",
            font=FontHelper.get_segoe_ui_font(11),
            style='TLabel'
        )
        password_label.pack(anchor="w", pady=(5, 2))

        # Password entry — identical to username entry, eye toggle overlaid inside
        # Add right-side padding via a custom style so typed text stays clear of the toggle button
        self.style.configure("Password.TEntry",
                             padding=(5, 5, 30, 5))
        self.password_entry = ttk.Entry(
            self.frame, show="\u2022", font=FontHelper.get_segoe_ui_font(11), width=35,
            style="Password.TEntry"
        )
        self.password_entry.pack(fill="x", pady=(0, 15), ipady=6)

        # Enter in password -> login
        self.password_entry.bind("<Return>", lambda e: self.handle_login())

        # Eye toggle overlaid inside the password entry using place()
        self._pw_visible = False

        # Load eye toggle icons
        self._eye_icon = None
        self._hidden_icon = None
        if PIL_AVAILABLE:
            try:
                eye_path = get_resource_path(os.path.join("resources", "admin", "eye.png"))
                hidden_path = get_resource_path(os.path.join("resources", "admin", "hidden.png"))
                eye_img = Image.open(eye_path).resize((20, 20), Image.LANCZOS)
                hidden_img = Image.open(hidden_path).resize((20, 20), Image.LANCZOS)
                self._eye_icon = ImageTk.PhotoImage(eye_img)
                self._hidden_icon = ImageTk.PhotoImage(hidden_img)
            except Exception as e:
                logger.debug(f"Could not load eye toggle icons: {e}")

        self._pw_toggle_btn = ttk.Button(
            self.password_entry,
            image=self._hidden_icon if self._hidden_icon else "",
            text="" if self._hidden_icon else "\u25C9",
            command=self._toggle_password,
            bootstyle="link",
            cursor="hand2",
        )
        # Position at right edge inside the entry
        self._pw_toggle_btn.place(relx=1.0, rely=0.5, anchor="e", x=-2)

        # --- Remember Me Checkbox ---
        self.remember_var = tk.BooleanVar(value=False)
        self.style.configure('TCheckbutton', font=FontHelper.get_segoe_ui_font(10), background=self.BACKGROUND_WHITE)
        remember_check = ttk.Checkbutton(
            self.frame,
            text="Remember me",
            variable=self.remember_var,
            style="TCheckbutton"
        )
        remember_check.pack(anchor="w", pady=(0, 15))

        # --- Login Button ---
        login_button = ttk.Button(
            self.frame,
            text="Login",
            command=self.handle_login,
            bootstyle=SUCCESS,
        )
        login_button.pack(pady=(5, 15), ipady=6, fill='x', padx=10)

        # --- Version Info ---
        try:
            from version_info import VersionInfo
            version_text = f"Version {VersionInfo.get_version_string()}"
        except ImportError:
            version_text = "Version 1.0.0"

        version_label = ttk.Label(
            self.frame,
            text=version_text,
            font=FontHelper.get_segoe_ui_font(8),
            foreground="#AAAAAA",
            style='TLabel'
        )
        version_label.pack(side=tk.BOTTOM, pady=(10, 0))

        # --- Focus username on load ---
        self.username_entry.focus_set()

    def load_logo(self):
        """Load and display the application logo"""
        logo_path = get_resource_path(os.path.join("resources", "logo.png"))

        if os.path.exists(logo_path):
            try:
                if PIL_AVAILABLE:
                    original = Image.open(logo_path)
                    resized = original.resize(self.LOGO_SIZE, Image.LANCZOS)
                    logo_img = ImageTk.PhotoImage(resized)
                else:
                    logo_img = tk.PhotoImage(file=logo_path)

                logo_label = ttk.Label(self.frame, image=logo_img, style='TLabel')
                logo_label.image = logo_img
                logo_label.pack(pady=(0, 20))

            except Exception as e:
                logger.debug(f"Could not load image: {logo_path}")
                fallback = ttk.Label(self.frame, text="Cashbook", font=("TkDefaultFont", 18, "bold"), style='TLabel')
                fallback.pack(pady=(0, 20))
        else:
            logger.info(f"Logo file not found at {logo_path}")
            alt_paths = [
                os.path.join("resources", "logo.png"),
                "logo.png",
                os.path.join("..", "resources", "logo.png")
            ]
            for alt_path in alt_paths:
                if os.path.exists(alt_path):
                    logger.info(f"Found logo at alternative path: {alt_path}")
                    try:
                        if PIL_AVAILABLE:
                            original = Image.open(alt_path)
                            resized = original.resize(self.LOGO_SIZE, Image.LANCZOS)
                            logo_img = ImageTk.PhotoImage(resized)
                        else:
                            logo_img = tk.PhotoImage(file=alt_path)

                        logo_label = ttk.Label(self.frame, image=logo_img, style='TLabel')
                        logo_label.image = logo_img
                        logo_label.pack(pady=(0, 20))
                        return
                    except Exception as e:
                        logger.debug(f"Could not load image: {alt_path}")
                        continue
            fallback = ttk.Label(self.frame, text="Cashbook", font=("TkDefaultFont", 18, "bold"), style='TLabel')
            fallback.pack(pady=(0, 20))

    def handle_login(self):
        """Handle login attempt"""
        username = self.username_entry.get()
        password = self.password_entry.get()

        if not username or not password:
            self.show_toast("Login Error", "Please enter both username and password", DANGER)
            return

        authenticated = self.auth_callback(username, password)

        if not authenticated:
            self.show_toast("Login Failed", "Invalid username or password", DANGER)

    def show_toast(self, title, message, style=INFO):
        """Show a toast notification"""
        toast = ToastNotification(
            title=title,
            message=message,
            duration=3000,
            bootstyle=style,
            position=(20, 20, 'se')
        )
        toast.show_toast()

    def _toggle_password(self):
        """Toggle password field visibility"""
        self._pw_visible = not self._pw_visible
        if self._pw_visible:
            self.password_entry.configure(show="")
            if self._eye_icon:
                self._pw_toggle_btn.configure(image=self._eye_icon)
            else:
                self._pw_toggle_btn.configure(text="\u25CE")
        else:
            self.password_entry.configure(show="\u2022")
            if self._hidden_icon:
                self._pw_toggle_btn.configure(image=self._hidden_icon)
            else:
                self._pw_toggle_btn.configure(text="\u25C9")

    def focus_username(self):
        """Set focus to the username entry"""
        self.username_entry.focus_set()
