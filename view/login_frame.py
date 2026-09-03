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

    LOGO_SIZE = (80, 80)

    def __init__(self, parent, auth_callback):
        super().__init__(parent)
        self.parent = parent
        self.auth_callback = auth_callback
        self.title = "Cashbook Login"

        self.style = ttk.Style()

        # Main container — uses default theme background (works light + dark)
        self.container = ttk.Frame(self)
        self.container.pack(expand=True, fill="both")

        # Centered content frame
        self.frame = ttk.Frame(self.container)
        self.frame.place(relx=0.5, rely=0.5, anchor="center")

        self.create_widgets()

    def create_widgets(self):
        # Logo
        self.load_logo()

        # Title — use bootstyle for theme-safe color
        title_label = ttk.Label(
            self.frame,
            text="Cashbook Login",
            font=FontHelper.get_segoe_ui_font(18, "bold"),
            style="Primary.TLabel"
        )
        title_label.pack(pady=(0, 20))

        # Username
        ttk.Label(
            self.frame, text="Username",
            font=FontHelper.get_segoe_ui_font(11)
        ).pack(anchor="w", pady=(5, 2))

        self.username_entry = ttk.Entry(
            self.frame, font=FontHelper.get_segoe_ui_font(11), width=35
        )
        self.username_entry.pack(fill="x", pady=(0, 15), ipady=6)
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus_set())

        # Password
        ttk.Label(
            self.frame, text="Password",
            font=FontHelper.get_segoe_ui_font(11)
        ).pack(anchor="w", pady=(5, 2))

        # Right padding so text doesn't go under eye button
        self.style.configure('Password.TEntry', padding=(6, 6, 30, 6))
        self.password_entry = ttk.Entry(
            self.frame, show="\u2022", font=FontHelper.get_segoe_ui_font(11),
            width=35, style='Password.TEntry'
        )
        self.password_entry.pack(fill="x", pady=(0, 15), ipady=6)
        self.password_entry.bind("<Return>", lambda e: self.handle_login())

        # Eye toggle inside password entry
        self._pw_visible = False
        self._eye_icon = None
        self._hidden_icon = None
        if PIL_AVAILABLE:
            try:
                eye_path = get_resource_path(os.path.join("resources", "admin", "eye.png"))
                hidden_path = get_resource_path(os.path.join("resources", "admin", "hidden.png"))
                if os.path.exists(eye_path):
                    self._eye_icon = ImageTk.PhotoImage(Image.open(eye_path).resize((18, 18), Image.LANCZOS))
                if os.path.exists(hidden_path):
                    self._hidden_icon = ImageTk.PhotoImage(Image.open(hidden_path).resize((18, 18), Image.LANCZOS))
            except Exception as e:
                logger.debug(f"Could not load eye toggle icons: {e}")

        initial_img = self._hidden_icon if self._hidden_icon else ""
        initial_text = "" if self._hidden_icon else "\u25C9"

        self._pw_toggle_btn = ttk.Button(
            self.password_entry,
            image=initial_img,
            text=initial_text,
            command=self._toggle_password,
            style="Link.TButton",
            cursor="hand2",
        )
        self._pw_toggle_btn.place(relx=1.0, rely=0.5, anchor="e", x=-4)

        # Remember me
        self.remember_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            self.frame, text="Remember me",
            variable=self.remember_var
        ).pack(anchor="w", pady=(0, 15))

        # Login button
        ttk.Button(
            self.frame, text="Login",
            command=self.handle_login,
            style="Success.TButton",
        ).pack(pady=(5, 15), ipady=6, fill='x', padx=10)

        # Version info
        try:
            from version_info import VersionInfo
            version_text = f"Version {VersionInfo.get_version_string()}"
        except ImportError:
            version_text = "Version 1.0.0"

        ttk.Label(
            self.frame, text=version_text,
            font=FontHelper.get_segoe_ui_font(8),
            style="Secondary.TLabel"
        ).pack(side=tk.BOTTOM, pady=(10, 0))

        self.username_entry.focus_set()

    def load_logo(self):
        """Load and display the application logo"""
        logo_path = get_resource_path(os.path.join("resources", "logo.png"))

        if not os.path.exists(logo_path):
            # Try alternatives
            for alt in [os.path.join("resources", "logo.png"), "logo.png",
                        os.path.join("..", "resources", "logo.png")]:
                if os.path.exists(alt):
                    logo_path = alt
                    break
            else:
                ttk.Label(self.frame, text="Cashbook",
                          font=("TkDefaultFont", 18, "bold")).pack(pady=(0, 20))
                return

        try:
            if PIL_AVAILABLE:
                original = Image.open(logo_path)
                resized = original.resize(self.LOGO_SIZE, Image.LANCZOS)
                logo_img = ImageTk.PhotoImage(resized)
            else:
                logo_img = tk.PhotoImage(file=logo_path)

            logo_label = ttk.Label(self.frame, image=logo_img)
            logo_label.image = logo_img
            logo_label.pack(pady=(0, 20))
        except Exception as e:
            logger.debug(f"Could not load image: {logo_path}")
            ttk.Label(self.frame, text="Cashbook",
                      font=("TkDefaultFont", 18, "bold")).pack(pady=(0, 20))

    def handle_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        if not username or not password:
            self.show_toast("Login Error", "Please enter both username and password", DANGER)
            return

        authenticated = self.auth_callback(username, password)
        if not authenticated:
            self.show_toast("Login Failed", "Invalid username or password", DANGER)

    def show_toast(self, title, message, style=INFO):
        toast = ToastNotification(
            title=title, message=message, duration=3000,
            bootstyle=style, position=(20, 20, 'se')
        )
        toast.show_toast()

    def _toggle_password(self):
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
        self.username_entry.focus_set()
