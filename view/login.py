import tkinter as tk
from tkinter import messagebox

class LoginWindow:
    def __init__(self, root, auth_callback):
        self.root = root
        self.auth_callback = auth_callback
        
        self.root.title("Cashbook Login")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # Create a frame with padding
        self.frame = tk.Frame(self.root, padx=20, pady=20)
        self.frame.pack(expand=True, fill="both")
        
        # Title label
        title_label = tk.Label(self.frame, text="Cashbook Software", font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Username
        username_label = tk.Label(self.frame, text="Username:", font=("Arial", 10))
        username_label.pack(anchor="w", pady=(10, 0))
        
        self.username_entry = tk.Entry(self.frame, width=30)
        self.username_entry.pack(fill="x", pady=(0, 10))
        
        # Password
        password_label = tk.Label(self.frame, text="Password:", font=("Arial", 10))
        password_label.pack(anchor="w", pady=(10, 0))
        
        self.password_entry = tk.Entry(self.frame, width=30, show="*")
        self.password_entry.pack(fill="x", pady=(0, 20))
        
        # Login button
        login_button = tk.Button(self.frame, text="Login", command=self.handle_login, width=10, bg="#4CAF50", fg="white")
        login_button.pack(pady=10)
        
        # Bind Enter key to login
        self.root.bind("&lt;Return&gt;", lambda event: self.handle_login())
    
    def handle_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter both username and password")
            return
        
        # Call the authentication callback
        result = self.auth_callback(username, password)
        
        if not result:
            messagebox.showerror("Error", "Invalid username or password")