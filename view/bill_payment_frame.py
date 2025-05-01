import tkinter as tk
from tkinter import messagebox
from datetime import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.bill import Bill
from model.account import Account
from model.category import Category
from model.transaction_manager import TransactionManager
from view.components.date_picker import DatePicker


class BillPaymentFrame(ttk.Frame):
    """Frame for processing bill payments"""
    
    def __init__(self, parent, company_name, db_path, close_callback, bill_id):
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
        self.transaction_manager = TransactionManager(db_path)
        
        # Load bill data
        self.bill_data = self.bill_model.get_by_id(bill_id)
        if not self.bill_data:
            messagebox.showerror("Error", f"Bill with ID {bill_id} not found")
            self.close_callback()
            return
        
        # Create UI
        self.create_widgets()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="Pay Bill", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Bill details frame
        details_frame = ttk.LabelFrame(main_frame, text="Bill Details", padding=10)
        details_frame.pack(fill="x", pady=(0, 20))
        
        # Payee
        payee_frame = ttk.Frame(details_frame)
        payee_frame.pack(fill="x", pady=5)
        
        ttk.Label(payee_frame, text="Payee:", width=15).pack(side="left")
        ttk.Label(payee_frame, text=self.bill_data.get("payee", ""), font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Amount
        amount_frame = ttk.Frame(details_frame)
        amount_frame.pack(fill="x", pady=5)
        
        ttk.Label(amount_frame, text="Amount Due:", width=15).pack(side="left")
        ttk.Label(amount_frame, text=f"${self.bill_data.get('amount', 0.0):.2f}", 
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Due date
        due_date_frame = ttk.Frame(details_frame)
        due_date_frame.pack(fill="x", pady=5)
        
        ttk.Label(due_date_frame, text="Due Date:", width=15).pack(side="left")
        
        due_date = self.bill_data.get("due_date", "")
        try:
            due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
            formatted_date = due_date_obj.strftime("%b %d, %Y")
            
            # Check if overdue
            today = datetime.now().date()
            if due_date_obj < today and self.bill_data.get("status") == "unpaid":
                ttk.Label(due_date_frame, text=formatted_date, font=("Segoe UI", 10, "bold"), 
                         foreground="red").pack(side="left")
            else:
                ttk.Label(due_date_frame, text=formatted_date, font=("Segoe UI", 10, "bold")).pack(side="left")
        except ValueError:
            ttk.Label(due_date_frame, text=due_date, font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Status
        status_frame = ttk.Frame(details_frame)
        status_frame.pack(fill="x", pady=5)
        
        ttk.Label(status_frame, text="Status:", width=15).pack(side="left")
        
        status = self.bill_data.get("status", "unpaid")
        status_colors = {
            "unpaid": "red",
            "paid": "green",
            "partial": "orange",
            "cancelled": "gray"
        }
        ttk.Label(status_frame, text=status.capitalize(), font=("Segoe UI", 10, "bold"), 
                 foreground=status_colors.get(status, "black")).pack(side="left")
        
        # Payment form
        payment_frame = ttk.LabelFrame(main_frame, text="Payment Details", padding=10)
        payment_frame.pack(fill="x", pady=(0, 20))
        
        # Payment date
        date_frame = ttk.Frame(payment_frame)
        date_frame.pack(fill="x", pady=5)
        
        ttk.Label(date_frame, text="Payment Date:", width=15).pack(side="left")
        self.date_picker = DatePicker(date_frame, initial_date=datetime.now().date())
        self.date_picker.pack(side="left", fill="x", expand=True)
        
        # Payment amount
        amount_frame = ttk.Frame(payment_frame)
        amount_frame.pack(fill="x", pady=5)
        
        ttk.Label(amount_frame, text="Payment Amount:", width=15).pack(side="left")
        self.amount_var = tk.DoubleVar(value=self.bill_data.get("amount", 0.0))
        amount_entry = ttk.Entry(amount_frame, textvariable=self.amount_var)
        amount_entry.pack(side="left", fill="x", expand=True)
        
        # Payment method
        method_frame = ttk.Frame(payment_frame)
        method_frame.pack(fill="x", pady=5)
        
        ttk.Label(method_frame, text="Payment Method:", width=15).pack(side="left")
        
        method_options = ["Bank Transfer", "Credit Card", "Cash", "Check", "Other"]
        self.method_var = tk.StringVar(value="Bank Transfer")
        
        method_dropdown = ttk.Combobox(method_frame, textvariable=self.method_var, 
                                      values=method_options, state="readonly")
        method_dropdown.pack(side="left", fill="x", expand=True)
        
        # Payment account
        account_frame = ttk.Frame(payment_frame)
        account_frame.pack(fill="x", pady=5)
        
        ttk.Label(account_frame, text="From Account:", width=15).pack(side="left")
        
        # Get accounts from database
        accounts = self.account_model.get_all_accounts()
        self.account_map = {f"{acc['name']} ({acc['type']})": acc['id'] for acc in accounts}
        account_names = list(self.account_map.keys())
        
        self.account_var = tk.StringVar()
        
        # Set default account to the bill's account if available
        bill_account_id = self.bill_data.get("account_id")
        default_account = None
        if bill_account_id:
            for display_name, acc_id in self.account_map.items():
                if acc_id == bill_account_id:
                    default_account = display_name
                    break
        
        if default_account:
            self.account_var.set(default_account)
        elif account_names:
            self.account_var.set(account_names[0])
        
        account_dropdown = ttk.Combobox(account_frame, textvariable=self.account_var, 
                                       values=account_names, state="readonly")
        account_dropdown.pack(side="left", fill="x", expand=True)
        
        # Notes
        notes_frame = ttk.Frame(payment_frame)
        notes_frame.pack(fill="x", pady=5)
        
        ttk.Label(notes_frame, text="Notes:", width=15).pack(side="left")
        self.notes_var = tk.StringVar(value=f"Payment for {self.bill_data.get('payee', '')} bill")
        notes_entry = ttk.Entry(notes_frame, textvariable=self.notes_var)
        notes_entry.pack(side="left", fill="x", expand=True)
        
        # Error message
        self.error_var = tk.StringVar()
        error_label = ttk.Label(payment_frame, textvariable=self.error_var, foreground="red")
        error_label.pack(fill="x", pady=5)
        
        # Payment options
        options_frame = ttk.Frame(main_frame)
        options_frame.pack(fill="x", pady=(0, 10))
        
        # Full payment button
        full_payment_button = ttk.Button(options_frame, text="Pay Full Amount", 
                                        command=self.process_full_payment, bootstyle=SUCCESS)
        full_payment_button.pack(side="left", padx=(0, 10))
        
        # Partial payment button
        partial_payment_button = ttk.Button(options_frame, text="Pay Partial Amount", 
                                          command=self.process_partial_payment, bootstyle=INFO)
        partial_payment_button.pack(side="left", padx=(0, 10))
        
        # Cancel button
        cancel_button = ttk.Button(options_frame, text="Cancel", command=self.close_callback, bootstyle=DANGER)
        cancel_button.pack(side="left")
    
    def process_full_payment(self):
        """Process full payment for the bill"""
        # Set amount to full bill amount
        self.amount_var.set(self.bill_data.get("amount", 0.0))
        
        # Process payment
        self.process_payment()
    
    def process_partial_payment(self):
        """Process partial payment for the bill"""
        # Validate amount
        amount = self.amount_var.get()
        bill_amount = self.bill_data.get("amount", 0.0)
        
        if amount <= 0:
            self.error_var.set("Payment amount must be greater than zero")
            return
        
        if amount > bill_amount:
            self.error_var.set("Payment amount cannot exceed bill amount")
            return
        
        # Process payment
        self.process_payment(partial=True)
    
    def process_payment(self, partial=False):
        """Process bill payment"""
        try:
            # Clear error message
            self.error_var.set("")
            
            # Get form values
            payment_date = self.date_picker.get_date().strftime("%Y-%m-%d")
            payment_amount = self.amount_var.get()
            payment_method = self.method_var.get()
            account_display = self.account_var.get()
            account_id = self.account_map.get(account_display)
            notes = self.notes_var.get().strip()
            
            # Validate required fields
            if payment_amount <= 0:
                self.error_var.set("Payment amount must be greater than zero")
                return
            
            if not account_id:
                self.error_var.set("Payment account is required")
                return
            
            # Get bill data
            bill_amount = self.bill_data.get("amount", 0.0)
            bill_payee = self.bill_data.get("payee", "")
            bill_category_id = self.bill_data.get("category_id")
            
            # Check if payment amount exceeds bill amount
            if payment_amount > bill_amount:
                self.error_var.set("Payment amount cannot exceed bill amount")
                return
            
            # Create transaction description
            description = f"Payment to {bill_payee}"
            if notes:
                description += f" - {notes}"
            
            # Create transaction
            transaction_id = self.transaction_manager.add_transaction(
                date=payment_date,
                amount=payment_amount,
                account_id=account_id,
                description=description,
                category_id=bill_category_id,
                type_name="expense",
                reconciled=0,
                notes=f"Bill payment: {bill_payee}"
            )
            
            if not transaction_id:
                self.error_var.set("Failed to create transaction")
                return
            
            # Update bill status
            if partial and payment_amount < bill_amount:
                # Mark as partial payment
                if self.bill_model.mark_as_partial(self.bill_id, payment_amount, transaction_id):
                    messagebox.showinfo("Success", "Partial payment processed successfully")
                    self.close_callback()
                else:
                    self.error_var.set("Failed to update bill status")
            else:
                # Mark as paid
                if self.bill_model.mark_as_paid(self.bill_id, transaction_id):
                    messagebox.showinfo("Success", "Bill payment processed successfully")
                    self.close_callback()
                else:
                    self.error_var.set("Failed to update bill status")
            
        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")
