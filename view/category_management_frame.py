import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.category import Category
from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack


class CategoryManagementFrame(ResponsiveFrame):
    """Category management frame for creating, editing, and deleting categories"""
    
    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Category Management - {company_name}"
        
        # Create category model
        self.category_model = Category(self.db_path)
        
        self.create_widgets()
        self.load_categories()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="Category Management", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Split view: Category list on left, details on right
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)
        
        # Left side: Category list
        list_frame = ttk.LabelFrame(content_frame, text="Categories", padding=10)
        list_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Category list buttons
        button_frame = ttk.Frame(list_frame)
        button_frame.pack(fill="x", pady=(0, 10))
        
        add_button = ttk.Button(button_frame, text="Add Category", command=self.add_category, bootstyle=SUCCESS)
        add_button.pack(side="left", padx=(0, 5))
        
        edit_button = ttk.Button(button_frame, text="Edit Category", command=self.edit_category)
        edit_button.pack(side="left", padx=5)
        
        delete_button = ttk.Button(button_frame, text="Delete Category", command=self.delete_category, bootstyle=DANGER)
        delete_button.pack(side="left", padx=5)

        # Add reset to default categories button
        reset_button = ttk.Button(button_frame, text="Reset to Default", command=self.reset_to_default_categories, bootstyle=WARNING)
        reset_button.pack(side="left", padx=5)
        
        # Category treeview
        columns = ("id", "name", "type", "usage")
        
        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill="both", expand=True)
        
        # Create the treeview
        self.category_tree = ttk.Treeview(tree_frame, columns=columns, show="headings")
        
        # Define headings
        self.category_tree.heading("id", text="ID")
        self.category_tree.heading("name", text="Category Name")
        self.category_tree.heading("type", text="Type")
        self.category_tree.heading("usage", text="Usage Count")
        
        # Define columns
        self.category_tree.column("id", width=50, stretch=False)
        self.category_tree.column("name", width=150, stretch=True)
        self.category_tree.column("type", width=100, stretch=False)
        self.category_tree.column("usage", width=100, anchor="center", stretch=False)
        
        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical", command=self.category_tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.category_tree.xview)
        self.category_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.category_tree.pack(fill="both", expand=True)
        
        # Add right-click context menu
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Category", command=self.edit_category)
        self.context_menu.add_command(label="Delete Category", command=self.delete_category)
        
        # Bind right-click to show context menu
        self.category_tree.bind("<Button-3>", self.show_context_menu)
        
        # Double-click to edit
        self.category_tree.bind("<Double-1>", lambda event: self.edit_category())
        
        # Right side: Category details
        details_frame = ttk.LabelFrame(content_frame, text="Category Details", padding=10)
        details_frame.pack(side="right", fill="both", expand=True)
        
        # Category details form
        form_frame = ttk.Frame(details_frame)
        form_frame.pack(fill="both", expand=True)
        
        # Category name
        ttk.Label(form_frame, text="Category Name:").grid(row=0, column=0, sticky="w", pady=5)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=self.name_var)
        name_entry.grid(row=0, column=1, sticky="ew", pady=5)
        
        # Category type
        ttk.Label(form_frame, text="Category Type:").grid(row=1, column=0, sticky="w", pady=5)
        self.type_var = tk.StringVar()
        category_types = [
            "Current Asset", "Non-Current Asset", "Current Liability",
            "Current/Non-Current Liability", "Equity", "Revenue", "Expense"
        ]
        type_combo = ttk.Combobox(form_frame, textvariable=self.type_var, values=category_types, state="readonly")
        type_combo.grid(row=1, column=1, sticky="ew", pady=5)
        
        # Error message
        self.error_var = tk.StringVar()
        error_label = ttk.Label(form_frame, textvariable=self.error_var, foreground="red")
        error_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=5)
        
        # Form buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=10, sticky="ew")
        
        self.save_button = ttk.Button(button_frame, text="Save", command=self.save_category, bootstyle=SUCCESS)
        self.save_button.pack(side="left", padx=(0, 5))
        
        self.cancel_button = ttk.Button(button_frame, text="Cancel", command=self.cancel_edit, bootstyle=SECONDARY)
        self.cancel_button.pack(side="left")
        
        # Configure grid weights
        form_frame.columnconfigure(1, weight=1)
        form_frame.rowconfigure(0, weight=0)
        form_frame.rowconfigure(1, weight=0)
        form_frame.rowconfigure(2, weight=0)
        form_frame.rowconfigure(3, weight=0)
        
        # Disable form initially
        self.enable_form(False)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(10, 0))
    
    def load_categories(self):
        """Load categories into the treeview"""
        # Clear existing items
        for item in self.category_tree.get_children():
            self.category_tree.delete(item)
        
        try:
            # Get all categories
            categories = self.category_model.get_all_categories()
            
            # Add to treeview
            for category in categories:
                # Get usage count
                usage_count = self.category_model.get_category_usage(category["id"])
                
                self.category_tree.insert(
                    "", "end",
                    values=(
                        category["id"],
                        category["name"],
                        category["type"],
                        usage_count
                    ),
                    tags=(category["type"],)
                )
            
            # Configure row colors
            self.category_tree.tag_configure("income", foreground="green")
            self.category_tree.tag_configure("expense", foreground="red")
            
            self.status_var.set(f"Loaded {len(categories)} categories")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load categories: {str(e)}")
            self.status_var.set("Error loading categories")
    
    def add_category(self):
        """Prepare form for adding a new category"""
        # Clear form
        self.name_var.set("")
        self.type_var.set("expense")
        self.error_var.set("")
        
        # Enable form
        self.enable_form(True)
        
        # Set current operation
        self.current_operation = "add"
        self.current_category_id = None
    
    def edit_category(self):
        """Prepare form for editing an existing category"""
        # Get selected item
        selected = self.category_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a category to edit")
            return
        
        # Get category ID
        category_id = self.category_tree.item(selected[0], "values")[0]
        
        try:
            # Get category details
            category = self.category_model.get_category(category_id)
            
            if not category:
                messagebox.showerror("Error", f"Category with ID {category_id} not found")
                return
            
            # Populate form
            self.name_var.set(category["name"])
            self.type_var.set(category["type"])
            self.error_var.set("")
            
            # Enable form
            self.enable_form(True)
            
            # Set current operation
            self.current_operation = "edit"
            self.current_category_id = category_id
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get category details: {str(e)}")
    
    def delete_category(self):
        """Delete the selected category"""
        # Get selected item
        selected = self.category_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a category to delete")
            return
        
        # Get category ID and name
        category_id = self.category_tree.item(selected[0], "values")[0]
        category_name = self.category_tree.item(selected[0], "values")[1]
        usage_count = int(self.category_tree.item(selected[0], "values")[3])
        
        # Check if category is in use
        if usage_count > 0:
            messagebox.showerror(
                "Error", 
                f"Cannot delete category '{category_name}' because it is used in {usage_count} transactions."
            )
            return
        
        # Confirm deletion
        if not messagebox.askyesno("Confirm", f"Are you sure you want to delete category '{category_name}'?"):
            return
        
        try:
            # Delete category
            self.category_model.delete_category(category_id)
            
            # Refresh category list
            self.load_categories()
            
            # Show success message
            self.status_var.set(f"Deleted category {category_name}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete category: {str(e)}")
    
    def save_category(self):
        """Save the current category (add or edit)"""
        # Clear error
        self.error_var.set("")
        
        # Validate inputs
        try:
            name = self.name_var.get().strip()
            category_type = self.type_var.get()
            
            # Validate required fields
            if not name:
                self.error_var.set("Category name is required")
                return
            
            if not category_type:
                self.error_var.set("Category type is required")
                return
            
            # Save category
            if self.current_operation == "add":
                # Create new category
                self.category_model.create_category(
                    name=name,
                    category_type=category_type
                )
                
                self.status_var.set(f"Added new category: {name}")
                
            elif self.current_operation == "edit":
                # Update existing category
                self.category_model.update_category(
                    category_id=self.current_category_id,
                    name=name,
                    category_type=category_type
                )
                
                self.status_var.set(f"Updated category: {name}")
            
            # Refresh category list
            self.load_categories()
            
            # Disable form
            self.enable_form(False)
            
        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")
    
    def cancel_edit(self):
        """Cancel the current edit operation"""
        # Disable form
        self.enable_form(False)
        
        # Clear error
        self.error_var.set("")
    
    def enable_form(self, enabled):
        """Enable or disable the category form"""
        state = "normal" if enabled else "disabled"
        
        # Enable/disable form fields
        for widget in self.winfo_children():
            if isinstance(widget, (ttk.Entry, ttk.Combobox)):
                widget.configure(state=state)
        
        # Enable/disable buttons
        self.save_button.configure(state=state)
        self.cancel_button.configure(state=state)
    
    def show_context_menu(self, event):
        """Show the context menu on right-click"""
        # Select the item under the cursor
        item = self.category_tree.identify_row(event.y)
        if item:
            # Select the item
            self.category_tree.selection_set(item)
            # Show the context menu
            self.context_menu.post(event.x_root, event.y_root)

    def reset_to_default_categories(self):
        """Reset categories to default accounting categories"""
        # Confirm with user
        result = messagebox.askyesno(
            "Reset Categories",
            "This will delete all existing categories and replace them with default accounting categories.\n\n"
            "This action cannot be undone. Are you sure you want to continue?",
            icon="warning"
        )

        if not result:
            return

        try:
            # Define the default accounting categories
            default_categories = [
                # Assets
                ("Cash and Cash Equivalents", "Current Asset"),
                ("Accounts Receivable", "Current Asset"),
                ("Inventory", "Current Asset"),
                ("Prepaid Expenses", "Current Asset"),
                ("Fixed Assets", "Non-Current Asset"),
                ("Intangible Assets", "Non-Current Asset"),
                ("Withholding tax paid", "Current Asset"),

                # Liabilities
                ("Accounts Payable", "Current Liability"),
                ("GST Payable", "Current Liability"),
                ("PAYE Payable", "Current Liability"),
                ("Loans and Debts", "Current/Non-Current Liability"),
                ("Inter Bank Transfers", "Current Liability"),

                # Equity
                ("Owner's Capital", "Equity"),
                ("Retained Earnings", "Equity"),
                ("Drawings", "Equity"),

                # Revenue
                ("Sales Revenue", "Revenue"),
                ("Other Income", "Revenue"),
                ("Service Income", "Revenue"),
                ("Rental Income", "Revenue"),

                # Expenses
                ("Operating Expenses", "Expense"),
                ("Advertising & Promotion", "Expense"),
                ("Bank Fees", "Expense"),
                ("Cleaning & Up Keep", "Expense"),
                ("Custom GST", "Expense"),
                ("Depreciation", "Expense"),
                ("Entertainment", "Expense"),
                ("Equipment Lease & Rental", "Expense"),
                ("Freight & Courier", "Expense"),
                ("Home Office", "Expense"),
                ("Insurance", "Expense"),
                ("Interest Expense", "Expense"),
                ("Legal expenses", "Expense"),
                ("Light, Power, Heating", "Expense"),
                ("Low Value Assets", "Expense"),
                ("Merchant Fees", "Expense"),
                ("Motor Vehicle Expenses", "Expense"),
                ("Office Expenses", "Expense"),
                ("Printing & Stationery", "Expense"),
                ("Professional Fees", "Expense"),
                ("Rent & Rates", "Expense"),
                ("Repairs and Maintenance", "Expense"),
                ("Salaries", "Expense"),
                ("Software Cost", "Expense"),
                ("Sub Contractors", "Expense"),
                ("Subscriptions", "Expense"),
                ("Telephone & Internet", "Expense"),
                ("Towing Expenses", "Expense"),
                ("Travel - International", "Expense"),
                ("Travel - National", "Expense"),
            ]

            # Clear existing categories
            self.category_model.clear_all_categories()

            # Add default categories
            for name, category_type in default_categories:
                self.category_model.create_category(name, category_type)

            # Refresh the display
            self.load_categories()
            self.cancel_edit()

            # Clear any cached categories in the main application
            if hasattr(self.parent, 'clear_category_cache'):
                self.parent.clear_category_cache()

            messagebox.showinfo(
                "Success",
                f"Successfully reset to {len(default_categories)} default accounting categories!"
            )

        except Exception as e:
            messagebox.showerror("Error", f"Failed to reset categories: {str(e)}")
