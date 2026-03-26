import logging
logger = logging.getLogger(__name__)
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.bill import Bill
from model.account import Account
from model.category import Category
from view.components.date_picker import DatePicker


class BillEntryFrame(ttk.Frame):
    """Frame for adding and editing bills"""
    
    def __init__(self, parent, company_name, db_path, close_callback, bill_id=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.bill_id = bill_id
        
        # Initialize models
        self.bill_model = Bill(db_path)
        self.account_model = Account(db_path)
        self.category_model = Category(db_path)
        
        # Create UI
        self.create_widgets()
        
        # Load bill data if editing
        if bill_id:
            self.load_bill_data()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_text = "Edit Bill" if self.bill_id else "Add New Bill"
        title_label = ttk.Label(header_frame, text=title_text, font=("TkDefaultFont", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Bill form
        form_frame = ttk.Labelframe(main_frame, text="Bill Details", padding=10)
        form_frame.pack(fill="x", pady=(0, 20))
        
        # Payee field
        payee_frame = ttk.Frame(form_frame)
        payee_frame.pack(fill="x", pady=5)
        
        ttk.Label(payee_frame, text="Payee:", width=15).pack(side="left")
        self.payee_var = tk.StringVar()
        payee_entry = ttk.Entry(payee_frame, textvariable=self.payee_var)
        payee_entry.pack(side="left", fill="x", expand=True)
        
        # Amount field
        amount_frame = ttk.Frame(form_frame)
        amount_frame.pack(fill="x", pady=5)
        
        ttk.Label(amount_frame, text="Amount:", width=15).pack(side="left")
        self.amount_var = tk.DoubleVar(value=0.0)
        amount_entry = ttk.Entry(amount_frame, textvariable=self.amount_var)
        amount_entry.pack(side="left", fill="x", expand=True)
        
        # Due date field
        due_date_frame = ttk.Frame(form_frame)
        due_date_frame.pack(fill="x", pady=5)
        
        ttk.Label(due_date_frame, text="Due Date:", width=15).pack(side="left")
        self.due_date_picker = DatePicker(due_date_frame, initial_date=datetime.now().date())
        self.due_date_picker.pack(side="left", fill="x", expand=True)
        
        # Category field
        category_frame = ttk.Frame(form_frame)
        category_frame.pack(fill="x", pady=5)
        
        ttk.Label(category_frame, text="Category:", width=15).pack(side="left")
        
        # Get categories from database
        categories = self.category_model.get_all_categories()
        self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
        category_names = list(self.category_map.keys())
        
        self.category_var = tk.StringVar()
        if category_names:
            self.category_var.set(category_names[0])
        
        category_dropdown = ttk.Combobox(category_frame, textvariable=self.category_var, values=category_names, state="readonly")
        category_dropdown.pack(side="left", fill="x", expand=True)
        
        # Account field
        account_frame = ttk.Frame(form_frame)
        account_frame.pack(fill="x", pady=5)
        
        ttk.Label(account_frame, text="Account:", width=15).pack(side="left")
        
        # Get accounts from database
        accounts = self.account_model.get_all_accounts()
        self.account_map = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
        account_names = list(self.account_map.keys())
        
        self.account_var = tk.StringVar()
        if account_names:
            self.account_var.set(account_names[0])
        
        account_dropdown = ttk.Combobox(account_frame, textvariable=self.account_var, values=account_names, state="readonly")
        account_dropdown.pack(side="left", fill="x", expand=True)
        
        # Status field
        status_frame = ttk.Frame(form_frame)
        status_frame.pack(fill="x", pady=5)
        
        ttk.Label(status_frame, text="Status:", width=15).pack(side="left")
        
        status_options = ["unpaid", "paid", "partial", "cancelled"]
        self.status_var = tk.StringVar(value="unpaid")
        
        status_dropdown = ttk.Combobox(status_frame, textvariable=self.status_var, values=status_options, state="readonly")
        status_dropdown.pack(side="left", fill="x", expand=True)
        
        # Recurring bill options
        recurring_frame = ttk.Labelframe(form_frame, text="Recurring Bill", padding=10)
        recurring_frame.pack(fill="x", pady=10)
        
        # Recurring checkbox
        self.recurring_var = tk.BooleanVar(value=False)
        recurring_check = ttk.Checkbutton(recurring_frame, text="This is a recurring bill", variable=self.recurring_var,
                                         command=self.toggle_recurrence_options)
        recurring_check.pack(anchor="w", pady=5)
        
        # Recurrence pattern
        self.recurrence_frame = ttk.Frame(recurring_frame)
        
        ttk.Label(self.recurrence_frame, text="Repeat every:", width=15).pack(side="left")
        
        recurrence_options = ["daily", "weekly", "biweekly", "monthly", "quarterly", "yearly"]
        self.recurrence_var = tk.StringVar(value="monthly")
        
        recurrence_dropdown = ttk.Combobox(self.recurrence_frame, textvariable=self.recurrence_var, 
                                          values=recurrence_options, state="readonly")
        recurrence_dropdown.pack(side="left", fill="x", expand=True)
        
        # Description field
        description_frame = ttk.Frame(form_frame)
        description_frame.pack(fill="x", pady=5)
        
        ttk.Label(description_frame, text="Description:", width=15).pack(side="left")
        self.description_var = tk.StringVar()
        description_entry = ttk.Entry(description_frame, textvariable=self.description_var)
        description_entry.pack(side="left", fill="x", expand=True)
        
        # Error message
        self.error_var = tk.StringVar()
        error_label = ttk.Label(form_frame, textvariable=self.error_var, foreground="red")
        error_label.pack(fill="x", pady=5)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=10)
        
        save_button = ttk.Button(button_frame, text="Save Bill", command=self.save_bill, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))
        
        cancel_button = ttk.Button(button_frame, text="Cancel", command=self.close_callback)
        cancel_button.pack(side="left")
        
        # Initially hide recurrence options
        self.toggle_recurrence_options()
    
    def toggle_recurrence_options(self):
        """Show or hide recurrence options based on checkbox"""
        if self.recurring_var.get():
            self.recurrence_frame.pack(fill="x", pady=5)
        else:
            self.recurrence_frame.pack_forget()
    
    def load_bill_data(self):
        """Load bill data for editing"""
        try:
            bill = self.bill_model.get_by_id(self.bill_id)
            if not bill:
                messagebox.showerror("Error", f"Bill with ID {self.bill_id} not found")
                self.close_callback()
                return
            
            # Set form values
            self.payee_var.set(bill.get("payee", ""))
            self.amount_var.set(bill.get("amount", 0.0))
            
            # Set due date
            due_date = bill.get("due_date")
            if due_date:
                try:
                    due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
                    self.due_date_picker.set_date(due_date_obj)
                except ValueError:
                    pass
            
            # Set category
            category_id = bill.get("category_id")
            if category_id:
                for display_name, cat_id in self.category_map.items():
                    if cat_id == category_id:
                        self.category_var.set(display_name)
                        break
            
            # Set account
            account_id = bill.get("account_id")
            if account_id:
                for display_name, acc_id in self.account_map.items():
                    if acc_id == account_id:
                        self.account_var.set(display_name)
                        break
            
            # Set status
            self.status_var.set(bill.get("status", "unpaid"))
            
            # Set recurring options
            self.recurring_var.set(bill.get("recurring", 0) == 1)
            self.toggle_recurrence_options()
            
            if bill.get("recurrence_pattern"):
                self.recurrence_var.set(bill.get("recurrence_pattern"))
            
            # Set description
            self.description_var.set(bill.get("description", ""))
            
        except Exception as e:
            logger.exception("Failed to load bill data")

            messagebox.showerror("Error", "Could not load bill data. Please try again.")
            self.close_callback()
    
    def save_bill(self):
        """Save bill data"""
        try:
            # Clear error message
            self.error_var.set("")
            
            # Get form values
            payee = self.payee_var.get().strip()
            amount = self.amount_var.get()
            due_date = self.due_date_picker.get_date().strftime("%Y-%m-%d")
            
            category_display = self.category_var.get()
            category_id = self.category_map.get(category_display)
            
            account_display = self.account_var.get()
            account_id = self.account_map.get(account_display)
            
            status = self.status_var.get()
            recurring = 1 if self.recurring_var.get() else 0
            recurrence_pattern = self.recurrence_var.get() if recurring else None
            description = self.description_var.get().strip()
            
            # Validate required fields
            if not payee:
                self.error_var.set("Payee is required")
                return
            
            if amount <= 0:
                self.error_var.set("Amount must be greater than zero")
                return
            
            if not due_date:
                self.error_var.set("Due date is required")
                return
            
            if recurring and not recurrence_pattern:
                self.error_var.set("Recurrence pattern is required for recurring bills")
                return
            
            # Create or update bill
            bill = Bill(
                db_path=self.db_path,
                id=self.bill_id,
                payee=payee,
                amount=amount,
                due_date=due_date,
                status=status,
                category_id=category_id,
                account_id=account_id,
                recurring=recurring,
                recurrence_pattern=recurrence_pattern,
                description=description
            )
            
            if bill.save():
                messagebox.showinfo("Success", "Bill saved successfully")
                self.close_callback()
            else:
                self.error_var.set("Failed to save bill")
            
        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")
