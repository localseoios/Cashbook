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

    FIELD_WIDTH = 300  # Consistent field width in pixels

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

        # --- Load eye icons ---
        self._eye_open_img = None
        self._eye_closed_img = None
        self._load_eye_icons()

        self.create_widgets()

    def _load_eye_icons(self):
        """Load eye toggle icons for password visibility"""
        if not PIL_AVAILABLE:
            return
        try:
            eye_open_path = get_resource_path(os.path.join("resources", "admin", "eye_open_16.png"))
            eye_closed_path = get_resource_path(os.path.join("resources", "admin", "eye_closed_16.png"))
            if os.path.exists(eye_open_path):
                self._eye_open_img = ImageTk.PhotoImage(Image.open(eye_open_path))
            if os.path.exists(eye_closed_path):
                self._eye_closed_img = ImageTk.PhotoImage(Image.open(eye_closed_path))
        except Exception as e:
            logger.debug(f"Could not load eye icons: {e}")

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

        self.username_entry = ttk.Entry(self.frame, font=FontHelper.get_segoe_ui_font(11), width=35)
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

        # Password container frame: Entry + eye icon button side-by-side
        password_container = ttk.Frame(self.frame)
        password_container.pack(fill="x", pady=(0, 15))

        self.password_entry = ttk.Entry(password_container, show="\u2022", font=FontHelper.get_segoe_ui_font(11), width=35)
        self.password_entry.pack(side="left", fill="x", expand=True, ipady=6)

        # Enter in password -> login
        self.password_entry.bind("<Return>", lambda e: self.handle_login())

        # Eye icon toggle button
        self._pw_visible = False
        icon_img = self._eye_closed_img
        if icon_img:
            self._pw_toggle_btn = ttk.Button(
                password_container,
                image=icon_img,
                command=self._toggle_password,
                bootstyle="link",
            )
            self._pw_toggle_btn.pack(side="left", padx=(2, 0))
        else:
            # Fallback text button if icons not available
            self._pw_toggle_btn = ttk.Button(
                password_container, text="Show", width=5,
                command=self._toggle_password,
            )
            self._pw_toggle_btn.pack(side="left", padx=(5, 0))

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
        # Make button fill horizontally, adjust horizontal padding (padx) as needed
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
        # Use the resource path function to get the correct path for bundled app
        logo_path = get_resource_path(os.path.join("resources", "logo.png"))

        if os.path.exists(logo_path):
            try:
                if PIL_AVAILABLE:
                    # Open and resize the image with Pillow
                    original = Image.open(logo_path)
                    resized = original.resize(self.LOGO_SIZE, Image.LANCZOS)
                    logo_img = ImageTk.PhotoImage(resized)
                else:
                    # Use the original size if Pillow is not available
                    logo_img = tk.PhotoImage(file=logo_path)

                logo_label = ttk.Label(self.frame, image=logo_img, style='TLabel')
                logo_label.image = logo_img  # Keep a reference to prevent garbage collection
                logo_label.pack(pady=(0, 20))

            except Exception as e:
                logger.debug(f"Could not load image: {logo_path}")
                # Fallback: show app name as text label
                fallback = ttk.Label(self.frame, text="Cashbook", font=("TkDefaultFont", 18, "bold"), style='TLabel')
                fallback.pack(pady=(0, 20))
        else:
            logger.info(f"Logo file not found at {logo_path}")
            # Try alternative paths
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
            # All paths failed — show text fallback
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
        """Toggle password field visibility with eye icon"""
        self._pw_visible = not self._pw_visible
        self.password_entry.configure(show="" if self._pw_visible else "\u2022")
        if self._eye_open_img and self._eye_closed_img:
            self._pw_toggle_btn.configure(
                image=self._eye_open_img if self._pw_visible else self._eye_closed_img
            )
        else:
            self._pw_toggle_btn.configure(text="Hide" if self._pw_visible else "Show")

    def focus_username(self):
        """Set focus to the username entry"""
        self.username_entry.focus_set()
