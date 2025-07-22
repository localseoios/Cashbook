import os
import tkinter as tk
from tkinter import PhotoImage

# --- Import Pillow for image resizing ---
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("Warning: Pillow library not found. Logo resizing disabled.")
    print("Install using: pip install Pillow")

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.toast import ToastNotification


class LoginWindow:
    # --- Define Target Logo Size ---
    LOGO_SIZE = (80, 80) # Resize logo to 80x80 pixels

    def __init__(self, root, auth_callback):
        self.root = root
        self.auth_callback = auth_callback

        # --- Style Definitions ---
        self.PRIMARY = "#0078D4"
        self.SECONDARY_TEXT = "#5E5E5E"
        self.ACCENT = "#107C10"
        self.BACKGROUND_WHITE = "#FFFFFF"
        self.BORDER_COLOR = "#D1D1D1"

        # --- Window Setup ---
        self.root.title("Cashbook Login")
        # --- Adjust window size for a more compact layout ---
        self.root.geometry("400x520") # Reduced width, adjusted height
        self.root.resizable(False, False)

        # --- Apply ttkbootstrap theme ---
        self.style = ttk.Style(theme='litera')

        # --- Main Container ---
        self.container = ttk.Frame(self.root, style='TFrame')
        self.style.configure('TFrame', background=self.BACKGROUND_WHITE)
        self.container.pack(expand=True, fill="both")

        # --- Login Card Frame ---
        # Use place for centering, size will adapt to content + padding
        card_border = ttk.Frame(self.container, style='CardBorder.TFrame', padding=1)
        self.style.configure('CardBorder.TFrame', background=self.BORDER_COLOR)
        card_border.place(relx=0.5, rely=0.5, anchor="center") # Center the border frame

        # Content frame placed inside the border frame
        self.frame = ttk.Frame(card_border, padding=25, style='Card.TFrame')
        self.style.configure('Card.TFrame', background=self.BACKGROUND_WHITE)
        self.frame.pack() # Let the frame size itself based on content

        # --- Logo (Resized) ---
        try:
            logo_path = "resources/logo.png" # Make sure this path is correct
            if os.path.exists(logo_path):
                if PIL_AVAILABLE:
                    # --- Use Pillow to open and resize ---
                    pil_image = Image.open(logo_path)
                    # Use ANTIALIAS or LANCZOS for good quality resizing
                    pil_image_resized = pil_image.resize(self.LOGO_SIZE, Image.Resampling.LANCZOS)
                    self.logo_image = ImageTk.PhotoImage(pil_image_resized) # Convert for Tkinter
                else:
                    # Fallback if Pillow is not installed (no resize)
                    self.logo_image = PhotoImage(file=logo_path)

                logo_label = ttk.Label(self.frame, image=self.logo_image, style='TLabel')
                self.style.configure('TLabel', background=self.BACKGROUND_WHITE)
                logo_label.pack(pady=(5, 15)) # Adjusted padding
            else:
                # Placeholder if no logo file
                placeholder_label = ttk.Label(self.frame, text="[Logo]", font=("Segoe UI", 10), foreground=self.SECONDARY_TEXT, style='TLabel')
                self.style.configure('TLabel', background=self.BACKGROUND_WHITE)
                placeholder_label.pack(pady=(5, 15))
        except Exception as e:
             print(f"Error loading/processing logo: {e}")
             placeholder_label = ttk.Label(self.frame, text="[Logo Error]", font=("Segoe UI", 10), foreground=self.SECONDARY_TEXT, style='TLabel')
             self.style.configure('TLabel', background=self.BACKGROUND_WHITE)
             placeholder_label.pack(pady=(5, 15))

        # --- Title and Subtitle ---
        # --- Slightly smaller title font for compact layout ---
        title_label = ttk.Label(
            self.frame,
            text="Cashbook Software",
            font=("Segoe UI", 20, "bold"), # Reduced font size
            foreground=self.PRIMARY,
            style='TLabel'
        )
        title_label.pack(pady=(0, 5)) # Reduced padding

        subtitle_label = ttk.Label(
            self.frame,
            text="Please sign in to continue",
            font=("Segoe UI", 11),
            foreground=self.SECONDARY_TEXT,
            style='TLabel'
        )
        subtitle_label.pack(pady=(0, 20)) # Reduced padding

        # --- Form Fields ---
        self.style.configure('TEntry', font=("Segoe UI", 11), padding=(5, 5))

        username_label = ttk.Label(
            self.frame,
            text="Username",
            font=("Segoe UI", 10, "bold"),
            style='TLabel'
        )
        username_label.pack(anchor="w", pady=(5, 2))

        self.username_entry = ttk.Entry(self.frame, font=("Segoe UI", 11))
        # Fill available width within the frame's padding
        self.username_entry.pack(fill="x", pady=(0, 10))

        password_label = ttk.Label(
            self.frame,
            text="Password",
            font=("Segoe UI", 10, "bold"),
            style='TLabel'
        )
        password_label.pack(anchor="w", pady=(5, 2))

        self.password_entry = ttk.Entry(self.frame, show="•", font=("Segoe UI", 11))
        self.password_entry.pack(fill="x", pady=(0, 15))

        # --- Remember Me Checkbox ---
        self.remember_var = tk.BooleanVar(value=False)
        self.style.configure('TCheckbutton', font=("Segoe UI", 10), background=self.BACKGROUND_WHITE)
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
        login_button.pack(pady=(5, 15), ipady=6, fill='x', padx=30)

        # --- Version Info ---
        from version_info import VersionInfo
        version_label = ttk.Label(
            self.frame,
            text=f"Version {VersionInfo.get_version_string()}",
            font=("Segoe UI", 9),
            foreground=self.SECONDARY_TEXT,
            style='TLabel'
        )
        version_label.pack(side=tk.BOTTOM, pady=(10, 0))

        # --- Bindings and Focus ---
        self.root.bind("<Return>", lambda event: self.handle_login())
        self.username_entry.focus_set()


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

# --- Example Usage ---
if __name__ == "__main__":
    # --- Check for ttkbootstrap installation ---
    try:
        import ttkbootstrap as ttk
    except ImportError:
        print("Error: ttkbootstrap is not installed.")
        print("Please install it using: pip install ttkbootstrap")
        exit()

    # --- Check for Pillow installation ---
    if not PIL_AVAILABLE:
        print("\n--- Pillow library is recommended for logo resizing ---")


    def mock_auth_callback(username, password):
        """Simulates checking credentials"""
        print(f"Attempting login with User: {username}, Pass: {'*' * len(password)}")
        if username == "admin" and password == "admin":
            print("Authentication Successful!")
            app.show_toast("Login Success", f"Welcome, {username}!", SUCCESS)
            # root.quit() # Close app on success if needed
            return True
        else:
            print("Authentication Failed!")
            return False

    root = tk.Tk()
    app = LoginWindow(root, mock_auth_callback)
    root.mainloop()
