import tkinter as tk
from tkinter import messagebox
import os

# Import our modules
from model.database import Database
from model.transaction import TransactionManager
from view.login import LoginWindow
from view.dashboard import AdminDashboard, ClientDashboard
from view.company import CompanyWindow
from utils.import_handlers import ImportHandler
from utils.export_handlers import ExportHandler

class CashbookApp:
    def __init__(self, root):
        self.root = root
        self.db = Database()
        self.current_user = None
        self.current_role = None
        self.current_company = None
        self.transaction_manager = None
        
        # Start with login window
        self.show_login()
    
    def show_login(self):
        # Clear current window content
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Show login window
        LoginWindow(self.root, self.authenticate_user)
    
    def authenticate_user(self, username, password):
        role = self.db.authenticate_user(username, password)
        
        if role:
            self.current_user = username
            self.current_role = role
            
            if role == "Admin":
                self.show_admin_dashboard()
            else:
                self.show_client_dashboard()
            
            return True
        
        return False
    
    def logout(self):
        self.current_user = None
        self.current_role = None
        self.current_company = None
        self.transaction_manager = None
        self.show_login()
    
    def show_admin_dashboard(self):
        # Clear current window content
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Show admin dashboard
        AdminDashboard(self.root, self.current_user, self.logout)
    
    def show_client_dashboard(self):
        # Clear current window content
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Show client dashboard
        ClientDashboard(
            self.root,
            self.current_user,
            self.logout,
            self.create_company,
            self.open_company
        )
        
        # Here we would load the user's companies from the database
    
    def create_company(self):
        # Show a dialog to create a new company
        create_window = tk.Toplevel(self.root)
        create_window.title("Create New Company")
        create_window.geometry("400x200")
        create_window.transient(self.root)
        create_window.grab_set()
        
        frame = tk.Frame(create_window, padx=20, pady=20)
        frame.pack(fill="both", expand=True)
        
        tk.Label(frame, text="Company Name:").grid(row=0, column=0, sticky="w", pady=10)
        name_var = tk.StringVar()
        name_entry = tk.Entry(frame, textvariable=name_var, width=30)
        name_entry.grid(row=0, column=1, sticky="ew", pady=10)
        
        tk.Label(frame, text="Description (optional):").grid(row=1, column=0, sticky="w", pady=10)
        desc_var = tk.StringVar()
        desc_entry = tk.Entry(frame, textvariable=desc_var, width=30)
        desc_entry.grid(row=1, column=1, sticky="ew", pady=10)
        
        button_frame = tk.Frame(frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=15)
        
        def save_company():
            company_name = name_var.get().strip()
            
            if not company_name:
                messagebox.showerror("Error", "Company name is required")
                return
            
            try:
                # Create company database
                db_path = self.db.init_company_db(company_name)
                
                create_window.destroy()
                
                # Open the new company
                self.open_company(company_name)
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create company: {str(e)}")
        
        save_button = tk.Button(button_frame, text="Create", command=save_company)
        save_button.pack(side="left", padx=5)
        
        cancel_button = tk.Button(button_frame, text="Cancel", command=create_window.destroy)
        cancel_button.pack(side="left", padx=5)
        
        # Focus on name entry
        name_entry.focus_set()
    
    def open_company(self, company_name):
        # Convert company name to database file name
        db_name = f"{company_name.lower().replace(' ', '_')}.db"
        
        if not os.path.exists(db_name):
            messagebox.showerror("Error", f"Company database for '{company_name}' not found")
            return
        
        # Set current company and create transaction manager
        self.current_company = company_name
        self.transaction_manager = TransactionManager(db_name)
        
        # Clear current window content
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Open company window
        CompanyWindow(self.root, company_name, self.transaction_manager, self.close_company)
    
    def close_company(self):
        self.current_company = None
        self.transaction_manager = None
        
        if self.current_role == "Admin":
            self.show_admin_dashboard()
        else:
            self.show_client_dashboard()

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Cashbook Software")
    root.geometry("800x600")
    
    app = CashbookApp(root)
    
    root.mainloop()