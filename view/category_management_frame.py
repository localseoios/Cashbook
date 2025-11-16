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
        
        title_label = ttk.Label(header_frame, text="📂 Category Management", font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="❌ Close", command=self.close_callback, style="danger.TButton")
        close_button.pack(side="right")
        
        # Split view: Category list on left, details on right
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)
        
        # Left side: Category list with modern styling
        list_frame = ttk.Labelframe(content_frame, text="📂 Categories", padding=15)
        list_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Category list buttons with modern styling
        button_frame = ttk.Frame(list_frame)
        button_frame.pack(fill="x", pady=(0, 15))
        
        add_button = ttk.Button(button_frame, text="➕ Add Category", command=self.add_category, style="success.TButton")
        add_button.pack(side="left", padx=(0, 8))
        
        edit_button = ttk.Button(button_frame, text="✏️ Edit Category", command=self.edit_category, style="primary.TButton")
        edit_button.pack(side="left", padx=4)
        
        delete_button = ttk.Button(button_frame, text="🗑️ Delete Category", command=self.delete_category, style="danger.TButton")
        delete_button.pack(side="left", padx=(8, 0))

        # Category treeview
        columns = ("id", "name", "type", "usage")
        
        # Create a frame for the treeview and scrollbar
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill="both", expand=True)
        
        # Configure modern treeview style (similar to company_frame.py)
        style = ttk.Style()
        
        # Configure the main treeview style
        style.configure("Category.Treeview",
                       background="white",
                       foreground="#333333",
                       rowheight=25,
                       fieldbackground="white",
                       borderwidth=0)

        # Configure the heading style with bold font and modern colors
        style.configure("Category.Treeview.Heading",
                       font=("Segoe UI", 10, "bold"),
                       borderwidth=1,
                       relief="solid",
                       background="#f8f9fa",
                       foreground="#495057")

        # Configure selection colors
        style.map("Category.Treeview",
                 background=[("selected", "#e3f2fd")],
                 foreground=[("selected", "#1976d2")])
        
        # Create the treeview with modern styling
        self.category_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", 
                                         style="Category.Treeview", height=12)
        
        # Define modern headings with icons and better text
        self.category_tree.heading("id", text="🆔 ID", anchor="center")
        self.category_tree.heading("name", text="📂 Category Name", anchor="w")
        self.category_tree.heading("type", text="🏷️ Type", anchor="center")
        self.category_tree.heading("usage", text="📊 Usage Count", anchor="center")
        
        # Define columns with better spacing and alignment
        self.category_tree.column("id", width=80, minwidth=60, anchor="center", stretch=False)
        self.category_tree.column("name", width=200, minwidth=150, anchor="w", stretch=True)
        self.category_tree.column("type", width=180, minwidth=120, anchor="center", stretch=False)
        self.category_tree.column("usage", width=120, minwidth=100, anchor="center", stretch=False)
        
        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical", command=self.category_tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.category_tree.xview)
        self.category_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        # Pack scrollbars and treeview with improved spacing
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.category_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add right-click context menu
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Category", command=self.edit_category)
        self.context_menu.add_command(label="Delete Category", command=self.delete_category)
        
        # Bind right-click to show context menu
        self.category_tree.bind("<Button-3>", self.show_context_menu)
        
        # Double-click to edit
        self.category_tree.bind("<Double-1>", lambda event: self.edit_category())
        
        # Right side: Category details with modern styling
        self.details_frame = ttk.Labelframe(content_frame, text="📋 Category Details", padding=15)
        # Initially hidden - will be shown when toggle button is clicked
        self.details_panel_visible = False

        # Category details form
        form_frame = ttk.Frame(self.details_frame)
        form_frame.pack(fill="both", expand=True)
        
        # Category name with icon
        ttk.Label(form_frame, text="📝 Category Name:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=8)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=self.name_var, font=("Segoe UI", 10))
        name_entry.grid(row=0, column=1, sticky="ew", pady=8, padx=(10, 0))
        
        # Category type with icon
        ttk.Label(form_frame, text="🏷️ Category Type:", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", pady=8)
        self.type_var = tk.StringVar()
        category_types = [
            "Current Asset", "Non-Current Asset", "Current Liability",
            "Current/Non-Current Liability", "Equity", "Revenue", "Expense"
        ]
        type_combo = ttk.Combobox(form_frame, textvariable=self.type_var, values=category_types, 
                                 state="readonly", font=("Segoe UI", 10))
        type_combo.grid(row=1, column=1, sticky="ew", pady=8, padx=(10, 0))
        
        # Error message with better styling
        self.error_var = tk.StringVar()
        error_label = ttk.Label(form_frame, textvariable=self.error_var, foreground="#dc3545", 
                               font=("Segoe UI", 9))
        error_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)
        
        # Form buttons with modern styling
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=15, sticky="ew")
        
        self.save_button = ttk.Button(button_frame, text="💾 Save", command=self.save_category, style="success.TButton")
        self.save_button.pack(side="left", padx=(0, 8))
        
        self.cancel_button = ttk.Button(button_frame, text="❌ Cancel", command=self.cancel_edit, style="secondary.TButton")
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

    def show_details_panel(self):
        """Show the details panel when add/edit is clicked"""
        if not self.details_panel_visible:
            self.details_frame.pack(side="right", fill="both", expand=True)
            self.details_panel_visible = True

    def hide_details_panel(self):
        """Hide the details panel"""
        if self.details_panel_visible:
            self.details_frame.pack_forget()
            self.details_panel_visible = False

    def load_categories(self):
        """Load categories into the treeview with enhanced styling"""
        # Clear existing items
        for item in self.category_tree.get_children():
            self.category_tree.delete(item)
        
        try:
            # Get all categories
            categories = self.category_model.get_all_categories()
            
            # Configure enhanced row styling with alternating colors
            self.category_tree.tag_configure("odd_row", background="#f8f9fa")
            self.category_tree.tag_configure("even_row", background="white")
            
            # Configure type-specific colors
            self.category_tree.tag_configure("Asset", foreground="#28a745", font=("Segoe UI", 9, "bold"))  # Green for assets
            self.category_tree.tag_configure("Liability", foreground="#dc3545", font=("Segoe UI", 9))  # Red for liabilities  
            self.category_tree.tag_configure("Equity", foreground="#6f42c1", font=("Segoe UI", 9))  # Purple for equity
            self.category_tree.tag_configure("Revenue", foreground="#198754", font=("Segoe UI", 9, "bold"))  # Dark green for revenue
            self.category_tree.tag_configure("Expense", foreground="#dc3545", font=("Segoe UI", 9))  # Red for expenses
            
            # Add categories to treeview with enhanced formatting
            for index, category in enumerate(categories):
                # Get usage count
                usage_count = self.category_model.get_category_usage(category["id"])
                
                # Format usage count with better text
                if usage_count == 0:
                    usage_text = "Not used"
                elif usage_count == 1:
                    usage_text = "1 transaction"
                else:
                    usage_text = f"{usage_count} transactions"
                
                # Determine category type for color coding
                category_type = category["type"]
                type_tag = None
                
                if "Asset" in category_type:
                    type_tag = "Asset"
                elif "Liability" in category_type:
                    type_tag = "Liability"
                elif category_type == "Equity":
                    type_tag = "Equity"
                elif category_type == "Revenue":
                    type_tag = "Revenue"
                elif category_type == "Expense":
                    type_tag = "Expense"
                
                # Combine row styling with type styling
                row_tag = "even_row" if index % 2 == 0 else "odd_row"
                tags = [row_tag]
                if type_tag:
                    tags.append(type_tag)
                
                # Insert item with enhanced formatting
                self.category_tree.insert(
                    "", "end",
                    values=(
                        category["id"],
                        category["name"],
                        category["type"],
                        usage_text
                    ),
                    tags=tuple(tags)
                )
            
            # Update status with better message
            if len(categories) == 0:
                self.status_var.set("No categories found. Click 'Add Category' to create your first category.")
            else:
                self.status_var.set(f"📊 Successfully loaded {len(categories)} categories")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load categories: {str(e)}")
            self.status_var.set("❌ Error loading categories")
    
    def add_category(self):
        """Prepare form for adding a new category"""
        # Show details panel
        self.show_details_panel()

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

        # Show details panel
        self.show_details_panel()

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

            # Hide details panel after successful save
            self.hide_details_panel()

        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")
    
    def cancel_edit(self):
        """Cancel the current edit operation"""
        # Hide details panel
        self.hide_details_panel()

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


