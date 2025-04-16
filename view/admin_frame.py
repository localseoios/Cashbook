import os
import sqlite3
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import DANGER, INFO, SUCCESS


class AdminFrame(ttk.Frame):
    """Admin dashboard as a frame instead of a standalone window"""

    def __init__(self, parent, username, logout_callback, db=None):
        super().__init__(parent)
        self.parent = parent
        self.username = username
        self.logout_callback = logout_callback
        self.title = "Admin Dashboard"

        # Get database instance
        if db is None:
            from model.database import Database
            self.db = Database()
        else:
            self.db = db

        self.create_widgets()
        self.load_users()
        self.load_companies()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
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

        # User management buttons
        button_frame = ttk.Frame(user_tab)
        button_frame.pack(fill="x", pady=(0, 10))

        add_user_button = ttk.Button(button_frame, text="Add User", command=self.add_user, bootstyle=SUCCESS)
        add_user_button.pack(side="left", padx=(0, 10))

        edit_user_button = ttk.Button(button_frame, text="Edit User", command=self.edit_user)
        edit_user_button.pack(side="left", padx=(0, 10))

        delete_user_button = ttk.Button(button_frame, text="Delete User", command=self.delete_user, bootstyle=DANGER)
        delete_user_button.pack(side="left")

        # Users frame
        users_frame = ttk.Labelframe(user_tab, text="Users")
        users_frame.pack(fill="both", expand=True)

        # User treeview with scrollbars
        columns = ("id", "username", "role")

        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(users_frame)
        tree_frame.pack(fill="both", expand=True)

        # Create the treeview
        self.user_tree = ttk.Treeview(tree_frame, columns=columns, show="headings")

        # Add vertical scrollbar
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.user_tree.yview)
        vsb.pack(side="right", fill="y")
        self.user_tree.configure(yscrollcommand=vsb.set)

        # Add horizontal scrollbar
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.user_tree.xview)
        hsb.pack(side="bottom", fill="x")
        self.user_tree.configure(xscrollcommand=hsb.set)

        # Define headings
        self.user_tree.heading("id", text="ID")
        self.user_tree.heading("username", text="Username")
        self.user_tree.heading("role", text="Role")

        # Define columns
        self.user_tree.column("id", width=50)
        self.user_tree.column("username", width=200)
        self.user_tree.column("role", width=100)

        self.user_tree.pack(side="left", fill="both", expand=True)

        # Companies Tab
        companies_tab = ttk.Frame(notebook, padding=10)
        notebook.add(companies_tab, text="Companies")

        # Company management buttons
        button_frame = ttk.Frame(companies_tab)
        button_frame.pack(fill="x", pady=(0, 10))

        view_company_button = ttk.Button(button_frame, text="View Details", command=self.view_company_details)
        view_company_button.pack(side="left")

        # Companies frame
        companies_frame = ttk.Labelframe(companies_tab, text="Companies")
        companies_frame.pack(fill="both", expand=True)

        # Company treeview with scrollbars
        columns = ("name", "owner", "transactions", "balance")

        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(companies_frame)
        tree_frame.pack(fill="both", expand=True)

        # Create the treeview
        self.company_tree = ttk.Treeview(tree_frame, columns=columns, show="headings")

        # Add vertical scrollbar
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.company_tree.yview)
        vsb.pack(side="right", fill="y")
        self.company_tree.configure(yscrollcommand=vsb.set)

        # Add horizontal scrollbar
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.company_tree.xview)
        hsb.pack(side="bottom", fill="x")
        self.company_tree.configure(xscrollcommand=hsb.set)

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

        self.company_tree.pack(side="left", fill="both", expand=True)

    def load_users(self):
        """Load users into the treeview"""
        # Clear existing items
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)

        # Get all users from database
        users = self.db.get_all_users()

        # Add users to treeview
        for user in users:
            self.user_tree.insert("", "end", values=(user["id"], user["username"], user["role"]))

    def add_user(self):
        """Show dialog to add a new user"""
        # Create a new toplevel window
        add_window = tk.Toplevel(self)
        add_window.title("Add User")
        add_window.geometry("400x300")
        add_window.transient(self)  # Set to be on top of the main window
        add_window.grab_set()  # Modal

        # Create a frame with padding
        frame = ttk.Frame(add_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Username field
        ttk.Label(frame, text="Username:").pack(anchor="w", pady=(0, 5))
        username_var = tk.StringVar()
        username_entry = ttk.Entry(frame, textvariable=username_var)
        username_entry.pack(fill="x", pady=(0, 10))

        # Password field
        ttk.Label(frame, text="Password:").pack(anchor="w", pady=(0, 5))
        password_var = tk.StringVar()
        password_entry = ttk.Entry(frame, textvariable=password_var, show="*")
        password_entry.pack(fill="x", pady=(0, 10))

        # Role selection
        ttk.Label(frame, text="Role:").pack(anchor="w", pady=(0, 5))
        role_var = tk.StringVar(value="Client")
        role_frame = ttk.Frame(frame)
        role_frame.pack(fill="x", pady=(0, 10))

        ttk.Radiobutton(role_frame, text="Admin", variable=role_var, value="Admin").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(role_frame, text="Client", variable=role_var, value="Client").pack(side="left")

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(10, 0))

        def save_user():
            # Validate inputs
            username = username_var.get().strip()
            password = password_var.get().strip()
            role = role_var.get()

            if not username or not password:
                messagebox.showerror("Error", "Username and password are required", parent=add_window)
                return

            try:
                # Add user to database
                self.db.add_user(username, password, role)

                # Close window and refresh user list
                add_window.destroy()
                self.load_users()

                # Show success message
                messagebox.showinfo("Success", f"User '{username}' added successfully")

            except Exception as e:
                messagebox.showerror("Error", str(e), parent=add_window)

        ttk.Button(button_frame, text="Save", command=save_user, bootstyle=SUCCESS).pack(side="left", padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=add_window.destroy, bootstyle=DANGER).pack(side="left")

        # Focus the username entry
        username_entry.focus()

    def edit_user(self):
        """Edit the selected user"""
        # Get selected item
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a user to edit")
            return

        # Get user ID and details
        user_id = self.user_tree.item(selected[0], "values")[0]
        username = self.user_tree.item(selected[0], "values")[1]
        role = self.user_tree.item(selected[0], "values")[2]

        # Create a new toplevel window
        edit_window = tk.Toplevel(self)
        edit_window.title("Edit User")
        edit_window.geometry("400x300")
        edit_window.transient(self)  # Set to be on top of the main window
        edit_window.grab_set()  # Modal

        # Create a frame with padding
        frame = ttk.Frame(edit_window, padding=20)
        frame.pack(fill="both", expand=True)

        # Username field
        ttk.Label(frame, text="Username:").pack(anchor="w", pady=(0, 5))
        username_var = tk.StringVar(value=username)
        username_entry = ttk.Entry(frame, textvariable=username_var)
        username_entry.pack(fill="x", pady=(0, 10))

        # Password field (optional for editing)
        ttk.Label(frame, text="New Password (leave blank to keep current):").pack(anchor="w", pady=(0, 5))
        password_var = tk.StringVar()
        password_entry = ttk.Entry(frame, textvariable=password_var, show="*")
        password_entry.pack(fill="x", pady=(0, 10))

        # Role selection
        ttk.Label(frame, text="Role:").pack(anchor="w", pady=(0, 5))
        role_var = tk.StringVar(value=role)
        role_frame = ttk.Frame(frame)
        role_frame.pack(fill="x", pady=(0, 10))

        ttk.Radiobutton(role_frame, text="Admin", variable=role_var, value="Admin").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(role_frame, text="Client", variable=role_var, value="Client").pack(side="left")

        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(10, 0))

        def save_user():
            # Validate inputs
            new_username = username_var.get().strip()
            new_password = password_var.get().strip()
            new_role = role_var.get()

            if not new_username:
                messagebox.showerror("Error", "Username is required", parent=edit_window)
                return

            try:
                # Update user in database
                if new_password:
                    # If password provided, update it too
                    self.db.update_user(user_id, new_username, new_password, new_role)
                else:
                    # Otherwise just update username and role
                    self.db.update_user(user_id, new_username, None, new_role)

                # Close window and refresh user list
                edit_window.destroy()
                self.load_users()

                # Show success message
                messagebox.showinfo("Success", f"User '{new_username}' updated successfully")

            except Exception as e:
                messagebox.showerror("Error", str(e), parent=edit_window)

        ttk.Button(button_frame, text="Save", command=save_user, bootstyle=SUCCESS).pack(side="left", padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=edit_window.destroy, bootstyle=DANGER).pack(side="left")

        # Focus the username entry
        username_entry.focus()

    def delete_user(self):
        """Delete the selected user"""
        # Get selected item
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a user to delete")
            return

        # Get user ID and username
        user_id = self.user_tree.item(selected[0], "values")[0]
        username = self.user_tree.item(selected[0], "values")[1]

        # Confirm deletion
        if not messagebox.askyesno("Confirm", f"Are you sure you want to delete user '{username}'?\n\nThis action cannot be undone."):
            return

        try:
            # Delete user from database
            self.db.delete_user(user_id)

            # Refresh user list
            self.load_users()

            # Show success message
            messagebox.showinfo("Success", f"User '{username}' deleted successfully")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def load_companies(self):
        """Load companies into the treeview"""
        # Clear existing items
        for item in self.company_tree.get_children():
            self.company_tree.delete(item)

        # Get all company databases
        import os
        import sqlite3

        # Get all .db files in the current directory
        db_files = [f for f in os.listdir() if f.endswith('.db') and f != 'users.db' and not f.startswith('test_')]

        # Process each database file
        for db_file in db_files:
            try:
                # Extract company name from filename
                company_name = db_file.replace('.db', '').replace('_', ' ').title()

                # Connect to the database
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()

                # Get owner (placeholder - not stored in database yet)
                owner = "Unknown"

                # Get transaction count
                cursor.execute("SELECT COUNT(*) FROM transactions")
                transaction_count = cursor.fetchone()[0]

                # Get total balance
                cursor.execute("SELECT SUM(current_balance) FROM accounts")
                balance = cursor.fetchone()[0] or 0.0

                # Add to treeview
                self.company_tree.insert("", "end", values=(company_name, owner, transaction_count, f"${balance:.2f}"))

                conn.close()
            except Exception as e:
                print(f"Error loading company {db_file}: {e}")

    def view_company_details(self):
        """View details of the selected company"""
        # Get selected item
        selected = self.company_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a company to view")
            return

        # Get company name
        company_name = self.company_tree.item(selected[0], "values")[0]

        # Convert company name to database file name
        db_name = f"{company_name.lower().replace(' ', '_')}.db"

        if not os.path.exists(db_name):
            messagebox.showerror(title="Error",
                                message=f"Company database for '{company_name}' not found")
            return

        # Get the main application container
        main_app = self.parent

        # Create transaction manager for the company
        from model.transaction import TransactionManager
        transaction_manager = TransactionManager(db_name)

        # Create company frame
        from view.company_frame import CompanyFrame
        company_key = f"company_{company_name}"

        if company_key in main_app.screens:
            # Remove existing company frame
            main_app.remove_screen(company_key)

        # Create new company frame
        company_frame = CompanyFrame(main_app, company_name, transaction_manager, self.return_to_admin)
        main_app.add_screen(company_key, company_frame)

        # Show company frame
        main_app.show_screen(company_key)

    def return_to_admin(self):
        """Return to admin dashboard"""
        # Get the main application container
        main_app = self.parent

        # Show admin dashboard
        main_app.show_screen("admin_dashboard")
