import tkinter as tk

import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class LoginWindow:
    def __init__(self, root, auth_callback):
        self.root = root
        self.auth_callback = auth_callback
        
        self.root.title("Cashbook Login")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # Create a frame with padding
        self.frame = ttk.Frame(self.root, padding=20)
        self.frame.pack(expand=True, fill="both")
        
        # Title label
        title_label = ttk.Label(self.frame, text="Cashbook Software", font=("Helvetica", 18, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Username
        username_label = ttk.Label(self.frame, text="Username:", font=("Helvetica", 10))
        username_label.pack(anchor="w", pady=(10, 0))
        
        self.username_entry = ttk.Entry(self.frame, width=30)
        self.username_entry.pack(fill="x", pady=(0, 10))
        
        # Password
        password_label = ttk.Label(self.frame, text="Password:", font=("Helvetica", 10))
        password_label.pack(anchor="w", pady=(10, 0))
        
        self.password_entry = ttk.Entry(self.frame, width=30, show="*")
        self.password_entry.pack(fill="x", pady=(0, 20))
        
        # Login button
        login_button = ttk.Button(self.frame, text="Login", command=self.handle_login, 
                                 width=10, bootstyle=SUCCESS)
        login_button.pack(pady=10)
        
        # Bind Enter key to login
        self.root.bind("<Return>", lambda event: self.handle_login())
        
        # Focus on username entry
        self.username_entry.focus_set()
    
    def handle_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            ttk.Messagebox.show_error(title="Error",
                                     message="Please enter both username and password")
            return
        
        # Call the authentication callback
        result = self.auth_callback(username, password)
        
        if not result:
            ttk.Messagebox.show_error(title="Error",
                                     message="Invalid username or password")
