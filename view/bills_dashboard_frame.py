import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame

from model.bill import Bill
from model.account import Account
from model.category import Category
from model.transaction_manager import TransactionManager
from view.bill_entry_frame import BillEntryFrame
from view.bill_payment_frame import BillPaymentFrame


class BillsDashboardFrame(ttk.Frame):
    """Dashboard for managing bills"""
    
    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        
        # Initialize models
        self.bill_model = Bill(db_path)
        self.account_model = Account(db_path)
        self.category_model = Category(db_path)
        self.transaction_manager = TransactionManager(db_path)
        
        # Create UI
        self.create_widgets()
        
        # Load bills
        self.load_bills()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="Bills Dashboard", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Button toolbar
        toolbar_frame = ttk.Frame(main_frame)
        toolbar_frame.pack(fill="x", pady=(0, 10))
        
        add_bill_button = ttk.Button(toolbar_frame, text="Add New Bill", command=self.add_bill, bootstyle=SUCCESS)
        add_bill_button.pack(side="left", padx=(0, 10))
        
        refresh_button = ttk.Button(toolbar_frame, text="Refresh", command=self.load_bills)
        refresh_button.pack(side="left")
        
        # Filter options
        filter_frame = ttk.LabelFrame(main_frame, text="Filters", padding=10)
        filter_frame.pack(fill="x", pady=(0, 10))
        
        # Status filter
        status_frame = ttk.Frame(filter_frame)
        status_frame.pack(side="left", padx=(0, 20))
        
        ttk.Label(status_frame, text="Status:").pack(side="left", padx=(0, 5))
        
        status_options = ["All", "Unpaid", "Paid", "Partial", "Cancelled"]
        self.status_var = tk.StringVar(value="All")
        
        status_dropdown = ttk.Combobox(status_frame, textvariable=self.status_var, values=status_options, state="readonly", width=10)
        status_dropdown.pack(side="left")
        
        # Time range filter
        time_frame = ttk.Frame(filter_frame)
        time_frame.pack(side="left", padx=(0, 20))
        
        ttk.Label(time_frame, text="Time Range:").pack(side="left", padx=(0, 5))
        
        time_options = ["All", "Overdue", "Today", "This Week", "This Month", "Next 30 Days", "Next 90 Days"]
        self.time_var = tk.StringVar(value="Next 30 Days")
        
        time_dropdown = ttk.Combobox(time_frame, textvariable=self.time_var, values=time_options, state="readonly", width=15)
        time_dropdown.pack(side="left")
        
        # Account filter
        account_frame = ttk.Frame(filter_frame)
        account_frame.pack(side="left")
        
        ttk.Label(account_frame, text="Account:").pack(side="left", padx=(0, 5))
        
        # Get accounts from database
        accounts = self.account_model.get_all_accounts()
        account_names = ["All Accounts"] + [account["name"] for account in accounts]
        self.account_map = {account["name"]: account["id"] for account in accounts}
        
        self.account_var = tk.StringVar(value="All Accounts")
        
        account_dropdown = ttk.Combobox(account_frame, textvariable=self.account_var, values=account_names, state="readonly", width=15)
        account_dropdown.pack(side="left")
        
        # Apply filter button
        apply_button = ttk.Button(filter_frame, text="Apply Filters", command=self.apply_filters)
        apply_button.pack(side="right")
        
        # Bills sections
        self.bills_notebook = ttk.Notebook(main_frame)
        self.bills_notebook.pack(fill="both", expand=True, pady=(0, 10))
        
        # Upcoming bills tab
        self.upcoming_frame = ScrolledFrame(self.bills_notebook, autohide=True)
        self.bills_notebook.add(self.upcoming_frame, text="Upcoming Bills")
        
        # Overdue bills tab
        self.overdue_frame = ScrolledFrame(self.bills_notebook, autohide=True)
        self.bills_notebook.add(self.overdue_frame, text="Overdue Bills")
        
        # All bills tab
        self.all_bills_frame = ScrolledFrame(self.bills_notebook, autohide=True)
        self.bills_notebook.add(self.all_bills_frame, text="All Bills")
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x")
        
        # Bind filter changes to apply filters
        self.status_var.trace_add("write", lambda *args: self.apply_filters())
        self.time_var.trace_add("write", lambda *args: self.apply_filters())
        self.account_var.trace_add("write", lambda *args: self.apply_filters())
    
    def load_bills(self):
        """Load bills from database"""
        try:
            # Clear existing bills
            for widget in self.upcoming_frame.winfo_children():
                widget.destroy()
                
            for widget in self.overdue_frame.winfo_children():
                widget.destroy()
                
            for widget in self.all_bills_frame.winfo_children():
                widget.destroy()
            
            # Get bills from database
            all_bills = self.bill_model.get_all_bills()
            upcoming_bills = self.bill_model.get_upcoming_bills(days=30)
            overdue_bills = self.bill_model.get_overdue_bills()
            
            # Display bills
            self.display_bills(self.upcoming_frame, upcoming_bills, "No upcoming bills")
            self.display_bills(self.overdue_frame, overdue_bills, "No overdue bills")
            self.display_bills(self.all_bills_frame, all_bills, "No bills found")
            
            # Update status
            self.status_var.set(f"Loaded {len(all_bills)} bills ({len(upcoming_bills)} upcoming, {len(overdue_bills)} overdue)")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load bills: {str(e)}")
            self.status_var.set("Error loading bills")
    
    def display_bills(self, parent_frame, bills, empty_message):
        """Display bills in the specified frame"""
        if not bills:
            ttk.Label(parent_frame, text=empty_message, font=("Segoe UI", 12), foreground="gray").pack(pady=20)
            return
        
        # Create header
        header_frame = ttk.Frame(parent_frame)
        header_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        ttk.Label(header_frame, text="Due Date", width=12, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 10))
        ttk.Label(header_frame, text="Payee", width=20, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 10))
        ttk.Label(header_frame, text="Amount", width=10, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 10))
        ttk.Label(header_frame, text="Status", width=10, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 10))
        ttk.Label(header_frame, text="Account", width=15, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 10))
        ttk.Label(header_frame, text="Actions", width=20, font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Add separator
        ttk.Separator(parent_frame, orient="horizontal").pack(fill="x", padx=10, pady=5)
        
        # Display bills
        for bill in bills:
            self.create_bill_row(parent_frame, bill)
    
    def create_bill_row(self, parent_frame, bill):
        """Create a row for a bill"""
        # Create row frame
        row_frame = ttk.Frame(parent_frame)
        row_frame.pack(fill="x", padx=10, pady=2)
        
        # Format due date
        due_date = bill.get("due_date", "")
        try:
            due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
            formatted_date = due_date_obj.strftime("%b %d, %Y")
            
            # Check if overdue
            today = datetime.now().date()
            if due_date_obj < today and bill.get("status") == "unpaid":
                date_label = ttk.Label(row_frame, text=formatted_date, width=12, foreground="red")
            else:
                date_label = ttk.Label(row_frame, text=formatted_date, width=12)
        except ValueError:
            date_label = ttk.Label(row_frame, text=due_date, width=12)
        
        date_label.pack(side="left", padx=(0, 10))
        
        # Payee
        payee_label = ttk.Label(row_frame, text=bill.get("payee", ""), width=20)
        payee_label.pack(side="left", padx=(0, 10))
        
        # Amount
        amount = bill.get("amount", 0.0)
        amount_label = ttk.Label(row_frame, text=f"${amount:.2f}", width=10)
        amount_label.pack(side="left", padx=(0, 10))
        
        # Status
        status = bill.get("status", "unpaid")
        status_colors = {
            "unpaid": "red",
            "paid": "green",
            "partial": "orange",
            "cancelled": "gray"
        }
        status_label = ttk.Label(row_frame, text=status.capitalize(), width=10, 
                                foreground=status_colors.get(status, "black"))
        status_label.pack(side="left", padx=(0, 10))
        
        # Account
        account_name = bill.get("account_name", "")
        account_label = ttk.Label(row_frame, text=account_name, width=15)
        account_label.pack(side="left", padx=(0, 10))
        
        # Actions
        actions_frame = ttk.Frame(row_frame)
        actions_frame.pack(side="left")
        
        # Edit button
        edit_button = ttk.Button(actions_frame, text="Edit", 
                                command=lambda b=bill: self.edit_bill(b.get("id")),
                                bootstyle=INFO, width=8)
        edit_button.pack(side="left", padx=(0, 5))
        
        # Pay button (only for unpaid or partial bills)
        if status in ["unpaid", "partial"]:
            pay_button = ttk.Button(actions_frame, text="Pay", 
                                   command=lambda b=bill: self.pay_bill(b.get("id")),
                                   bootstyle=SUCCESS, width=8)
            pay_button.pack(side="left", padx=(0, 5))
        
        # Delete button
        delete_button = ttk.Button(actions_frame, text="Delete", 
                                  command=lambda b=bill: self.delete_bill(b.get("id")),
                                  bootstyle=DANGER, width=8)
        delete_button.pack(side="left")
        
        # Add separator
        ttk.Separator(parent_frame, orient="horizontal").pack(fill="x", padx=10, pady=5)
    
    def apply_filters(self):
        """Apply filters to bills"""
        try:
            # Get filter values
            status_filter = self.status_var.get()
            time_filter = self.time_var.get()
            account_filter = self.account_var.get()
            
            # Convert status filter
            if status_filter == "All":
                status = None
            else:
                status = status_filter.lower()
            
            # Convert account filter
            if account_filter == "All Accounts":
                account_id = None
            else:
                account_id = self.account_map.get(account_filter)
            
            # Convert time filter
            today = datetime.now().date()
            due_before = None
            due_after = None
            
            if time_filter == "Overdue":
                due_before = today.strftime("%Y-%m-%d")
            elif time_filter == "Today":
                due_before = today.strftime("%Y-%m-%d")
                due_after = today.strftime("%Y-%m-%d")
            elif time_filter == "This Week":
                # Calculate start and end of week
                start_of_week = today - timedelta(days=today.weekday())
                end_of_week = start_of_week + timedelta(days=6)
                due_before = end_of_week.strftime("%Y-%m-%d")
                due_after = start_of_week.strftime("%Y-%m-%d")
            elif time_filter == "This Month":
                # Calculate start and end of month
                start_of_month = today.replace(day=1)
                # Calculate end of month (start of next month - 1 day)
                if today.month == 12:
                    end_of_month = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
                else:
                    end_of_month = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
                due_before = end_of_month.strftime("%Y-%m-%d")
                due_after = start_of_month.strftime("%Y-%m-%d")
            elif time_filter == "Next 30 Days":
                due_before = (today + timedelta(days=30)).strftime("%Y-%m-%d")
                due_after = today.strftime("%Y-%m-%d")
            elif time_filter == "Next 90 Days":
                due_before = (today + timedelta(days=90)).strftime("%Y-%m-%d")
                due_after = today.strftime("%Y-%m-%d")
            
            # Get filtered bills
            filtered_bills = self.bill_model.get_all_bills(
                status=status,
                due_before=due_before,
                due_after=due_after,
                account_id=account_id
            )
            
            # Clear existing bills in all bills tab
            for widget in self.all_bills_frame.winfo_children():
                widget.destroy()
            
            # Display filtered bills
            self.display_bills(self.all_bills_frame, filtered_bills, "No bills match the selected filters")
            
            # Update status
            self.status_var.set(f"Found {len(filtered_bills)} bills matching the filters")
            
            # Switch to all bills tab
            self.bills_notebook.select(2)  # Index 2 is the All Bills tab
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply filters: {str(e)}")
            self.status_var.set("Error applying filters")
    
    def add_bill(self):
        """Open the bill entry form to add a new bill"""
        # Get the main application container
        main_app = self.parent
        
        # Create bill entry frame
        bill_entry_key = f"bill_entry_{self.company_name}"
        
        if bill_entry_key in main_app.screens:
            # Remove existing bill entry frame
            main_app.remove_screen(bill_entry_key)
        
        # Create new bill entry frame
        bill_entry_frame = BillEntryFrame(
            main_app,
            self.company_name,
            self.db_path,
            self.return_to_bills
        )
        main_app.add_screen(bill_entry_key, bill_entry_frame)
        
        # Show bill entry frame
        main_app.show_screen(bill_entry_key)
    
    def edit_bill(self, bill_id):
        """Open the bill entry form to edit an existing bill"""
        # Get the main application container
        main_app = self.parent
        
        # Create bill entry frame
        bill_entry_key = f"bill_entry_{self.company_name}_{bill_id}"
        
        if bill_entry_key in main_app.screens:
            # Remove existing bill entry frame
            main_app.remove_screen(bill_entry_key)
        
        # Create new bill entry frame
        bill_entry_frame = BillEntryFrame(
            main_app,
            self.company_name,
            self.db_path,
            self.return_to_bills,
            bill_id
        )
        main_app.add_screen(bill_entry_key, bill_entry_frame)
        
        # Show bill entry frame
        main_app.show_screen(bill_entry_key)
    
    def pay_bill(self, bill_id):
        """Open the bill payment form to pay a bill"""
        # Get the main application container
        main_app = self.parent
        
        # Create bill payment frame
        bill_payment_key = f"bill_payment_{self.company_name}_{bill_id}"
        
        if bill_payment_key in main_app.screens:
            # Remove existing bill payment frame
            main_app.remove_screen(bill_payment_key)
        
        # Create new bill payment frame
        bill_payment_frame = BillPaymentFrame(
            main_app,
            self.company_name,
            self.db_path,
            self.return_to_bills,
            bill_id
        )
        main_app.add_screen(bill_payment_key, bill_payment_frame)
        
        # Show bill payment frame
        main_app.show_screen(bill_payment_key)
    
    def delete_bill(self, bill_id):
        """Delete a bill"""
        # Confirm deletion
        if not messagebox.askyesno("Confirm", "Are you sure you want to delete this bill?"):
            return
        
        try:
            # Delete bill
            if self.bill_model.delete(bill_id):
                messagebox.showinfo("Success", "Bill deleted successfully")
                self.load_bills()
            else:
                messagebox.showerror("Error", "Failed to delete bill")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete bill: {str(e)}")
    
    def return_to_bills(self):
        """Return to bills dashboard"""
        # Get the main application container
        main_app = self.parent
        
        # Show bills dashboard
        bills_key = f"bills_dashboard_{self.company_name}"
        main_app.show_screen(bills_key)
        
        # Refresh bills
        self.load_bills()
