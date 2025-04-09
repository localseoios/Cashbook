import tkinter as tk
from tkinter import messagebox, ttk

from ttkbootstrap.constants import DANGER, INFO, SUCCESS


class AdminDashboard:
    def __init__(self, root, username, logout_callback):
        self.root = root
        self.username = username
        self.logout_callback = logout_callback
        
        self.root.title("Admin Dashboard")
        self.root.geometry("1000x700")
        
        self.create_widgets()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with welcome message and logout button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        welcome_label = ttk.Label(header_frame, text=f"Welcome, {self.username} (Admin)", font=("Segoe UI", 16, "bold"))
        welcome_label.pack(side="left")
        
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback, bootstyle=DANGER)
        logout_button.pack(side="right")
        
        # Notebook for tabs
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill="both", expand=True)
        
        # User Management Tab
        user_tab = ttk.Frame(notebook, padding=10)
        notebook.add(user_tab, text="User Management")
        
        # User list
        users_frame = ttk.LabelFrame(user_tab, text="Users")
        users_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # User treeview
        columns = ("id", "username", "role")
        self.user_tree = ttk.Treeview(users_frame, columns=columns, show="headings")
        
        # Define headings
        self.user_tree.heading("id", text="ID")
        self.user_tree.heading("username", text="Username")
        self.user_tree.heading("role", text="Role")
        
        # Define columns
        self.user_tree.column("id", width=50)
        self.user_tree.column("username", width=200)
        self.user_tree.column("role", width=100)
        
        self.user_tree.pack(fill="both", expand=True)
        
        # User action buttons
        user_buttons_frame = ttk.Frame(user_tab)
        user_buttons_frame.pack(fill="x", pady=10)
        
        add_user_button = ttk.Button(user_buttons_frame, text="Add User", command=self.add_user, bootstyle=SUCCESS)
        add_user_button.pack(side="left", padx=5)
        
        delete_user_button = ttk.Button(user_buttons_frame, text="Delete User", command=self.delete_user, bootstyle=DANGER)
        delete_user_button.pack(side="left", padx=5)
        
        # Companies Tab
        companies_tab = ttk.Frame(notebook, padding=10)
        notebook.add(companies_tab, text="Companies")
        
        # Company list
        companies_frame = ttk.LabelFrame(companies_tab, text="All Companies")
        companies_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Company treeview
        columns = ("name", "owner", "transactions", "balance")
        self.company_tree = ttk.Treeview(companies_frame, columns=columns, show="headings")
        
        # Define headings
        self.company_tree.heading("name", text="Company Name")
        self.company_tree.heading("owner", text="Owner")
        self.company_tree.heading("transactions", text="Transactions")
        self.company_tree.heading("balance", text="Balance")
        
        # Define columns
        self.company_tree.column("name", width=200)
        self.company_tree.column("owner", width=150)
        self.company_tree.column("transactions", width=100)
        self.company_tree.column("balance", width=100)
        
        self.company_tree.pack(fill="both", expand=True)
        
        # View button
        view_button = ttk.Button(companies_tab, text="View Company Details", command=self.view_company_details, bootstyle=INFO)
        view_button.pack(pady=10)

    def add_user(self):
        # Placeholder for adding user functionality
        pass

    def delete_user(self):
        # Placeholder for deleting user functionality
        pass

    def view_company_details(self):
        # Placeholder for viewing company details
        pass


class ClientDashboard:
    def __init__(self, root, username, logout_callback, create_company_callback, open_company_callback):
        self.root = root
        self.username = username
        self.logout_callback = logout_callback
        self.create_company_callback = create_company_callback
        self.open_company_callback = open_company_callback
        
        self.root.title("Client Dashboard")
        self.root.geometry("1000x700")
        
        self.create_widgets()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with welcome message and logout button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        welcome_label = ttk.Label(header_frame, text=f"Welcome, {self.username}", font=("Segoe UI", 16, "bold"))
        welcome_label.pack(side="left")
        
        logout_button = ttk.Button(header_frame, text="Logout", command=self.logout_callback, bootstyle=DANGER)
        logout_button.pack(side="right")
        
        # Companies frame
        companies_frame = ttk.LabelFrame(main_frame, text="Your Companies")
        companies_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Companies treeview
        columns = ("name", "transactions", "balance", "last_modified")
        self.company_tree = ttk.Treeview(companies_frame, columns=columns, show="headings")
        
        # Define headings
        self.company_tree.heading("name", text="Company Name")
        self.company_tree.heading("transactions", text="Transactions")
        self.company_tree.heading("balance", text="Balance")
        self.company_tree.heading("last_modified", text="Last Modified")
        
        # Define columns
        self.company_tree.column("name", width=200)
        self.company_tree.column("transactions", width=100)
        self.company_tree.column("balance", width=100)
        self.company_tree.column("last_modified", width=150)
        
        self.company_tree.pack(fill="both", expand=True)
        
        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill="x", pady=10)
        
        create_button = ttk.Button(buttons_frame, text="Create New Company", command=self.create_company, bootstyle=SUCCESS)
        create_button.pack(side="left", padx=5)
        
        open_button = ttk.Button(buttons_frame, text="Open Selected Company", command=self.open_company, bootstyle=INFO)
        open_button.pack(side="left", padx=5)

    def create_company(self):
        self.create_company_callback()

    def open_company(self):
        selected = self.company_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a company to open")
            return
        
        company_name = self.company_tree.item(selected[0])["values"][0]
        self.open_company_callback(company_name)