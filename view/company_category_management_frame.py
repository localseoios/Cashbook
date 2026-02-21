import logging
import tkinter as tk
from tkinter import messagebox, colorchooser

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

logger = logging.getLogger(__name__)

from model.company_category import CompanyCategory
from utils.responsive_utils import ResponsiveFrame, responsive_grid, responsive_pack


class CompanyCategoryManagementFrame(ResponsiveFrame):
    """Company category management frame for creating, editing, and deleting company categories"""
    
    def __init__(self, parent, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = "Company Category Management"
        
        # Create category model
        self.category_model = CompanyCategory(self.db_path)
        
        # Current operation state
        self.current_operation = None
        self.current_category_id = None
        
        self.create_widgets()
        self.load_categories()

    def create_widgets(self):
        """Create the main widgets"""
        # Header with modern design
        header_frame = ttk.Frame(self, style="AdminCard.TFrame", padding=20)
        header_frame.pack(fill="x", padx=20, pady=(20, 10))

        # Title and back button
        title_frame = ttk.Frame(header_frame)
        title_frame.pack(fill="x")

        back_btn = ttk.Button(title_frame, text="← Back", command=self.close_callback,
                             bootstyle="secondary", width=10)
        back_btn.pack(side="left")

        title_label = ttk.Label(title_frame, text="🏷️ Manage Categories",
                               font=("TkDefaultFont", 18, "bold"))
        title_label.pack(side="left", padx=(20, 0))

        # Subtitle
        subtitle_label = ttk.Label(header_frame, text="Organize your companies by creating and managing categories",
                                  font=("TkDefaultFont", 10), foreground="#666666")
        subtitle_label.pack(anchor="w", pady=(5, 0))

        # Main content frame
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Quick action buttons at top
        action_header = ttk.Frame(main_frame)
        action_header.pack(fill="x", pady=(0, 20))

        add_btn = ttk.Button(action_header, text="➕ Add New Category", command=self.add_category,
                            bootstyle="success", width=20)
        add_btn.pack(side="left", padx=(0, 10))

        edit_btn = ttk.Button(action_header, text="✏️ Edit Selected", command=self.edit_category,
                             bootstyle="primary", width=18)
        edit_btn.pack(side="left", padx=(0, 10))

        delete_btn = ttk.Button(action_header, text="🗑️ Delete Selected", command=self.delete_category,
                               bootstyle="danger", width=18)
        delete_btn.pack(side="left")

        # Categories display area
        categories_frame = ttk.Labelframe(main_frame, text="📋 Your Categories", padding=15)
        categories_frame.pack(fill="both", expand=True, pady=(0, 10))

        # Category list with simplified view
        list_frame = ttk.Frame(categories_frame)
        list_frame.pack(fill="both", expand=True)

        # Treeview with hidden ID column for data storage
        columns = ("id", "name", "description", "usage", "color")
        self.category_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=12)

        # Configure columns with better spacing and alignment
        # Hide the ID column but keep it for data storage
        self.category_tree.heading("id", text="ID")
        self.category_tree.column("id", width=0, minwidth=0, stretch=False)
        self.category_tree.heading("#0", text="", anchor="w")
        self.category_tree.column("#0", width=0, minwidth=0, stretch=False)

        self.category_tree.heading("name", text="Category Name", anchor="w")
        self.category_tree.heading("description", text="Description", anchor="w")
        self.category_tree.heading("usage", text="Companies Using", anchor="center")
        self.category_tree.heading("color", text="Color", anchor="center")

        # Set column widths and alignment for better display
        self.category_tree.column("name", width=150, minwidth=100, anchor="w", stretch=True)
        self.category_tree.column("description", width=200, minwidth=150, anchor="w", stretch=True)
        self.category_tree.column("usage", width=120, minwidth=100, anchor="center", stretch=False)
        self.category_tree.column("color", width=80, minwidth=60, anchor="center", stretch=False)

        # Scrollbar for treeview
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.category_tree.yview)
        self.category_tree.configure(yscrollcommand=scrollbar.set)

        self.category_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind selection event
        self.category_tree.bind("<<TreeviewSelect>>", self.on_category_select)
        
        # Form panel - only show when adding/editing
        self.form_panel = ttk.Labelframe(main_frame, text="✏️ Category Form", padding=20)
        # Don't pack initially - will be shown when needed

        # Form fields with better spacing
        form_frame = ttk.Frame(self.form_panel)
        form_frame.pack(fill="both", expand=True)

        # Category name with icon
        name_frame = ttk.Frame(form_frame)
        name_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(name_frame, text="📝 Category Name:", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(0, 5))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(name_frame, textvariable=self.name_var, font=("TkDefaultFont", 11))
        self.name_entry.pack(fill="x", pady=(0, 5))
        ttk.Label(name_frame, text="Enter a clear, descriptive name for this category",
                 font=("TkDefaultFont", 9), foreground="#666666").pack(anchor="w")

        # Description with icon
        desc_frame = ttk.Frame(form_frame)
        desc_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(desc_frame, text="📄 Description:", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(0, 5))
        self.description_var = tk.StringVar()
        self.description_entry = ttk.Entry(desc_frame, textvariable=self.description_var, font=("TkDefaultFont", 11))
        self.description_entry.pack(fill="x", pady=(0, 5))
        ttk.Label(desc_frame, text="Optional: Brief description of what companies belong in this category",
                 font=("TkDefaultFont", 9), foreground="#666666").pack(anchor="w")

        # Color selection with preview
        color_frame = ttk.Frame(form_frame)
        color_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(color_frame, text="🎨 Color:", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(0, 5))

        color_select_frame = ttk.Frame(color_frame)
        color_select_frame.pack(fill="x")

        self.color_var = tk.StringVar(value="#3498db")

        # Color preview (larger and more prominent)
        self.color_preview = tk.Label(color_select_frame, text="●", font=("TkDefaultFont", 20),
                                     fg="#3498db", bg="white")
        self.color_preview.pack(side="left", padx=(0, 10))

        # Color input and button
        color_input_frame = ttk.Frame(color_select_frame)
        color_input_frame.pack(side="left", fill="x", expand=True)

        self.color_entry = ttk.Entry(color_input_frame, textvariable=self.color_var, width=15)
        self.color_entry.pack(side="left", padx=(0, 10))

        color_btn = ttk.Button(color_input_frame, text="Choose Color", command=self.choose_color,
                              bootstyle="info-outline", width=12)
        color_btn.pack(side="left")

        # Bind color entry change
        self.color_var.trace("w", self.update_color_preview)

        # Form buttons with better styling
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill="x", pady=(20, 0))

        # Spacer to center buttons
        spacer = ttk.Frame(button_frame)
        spacer.pack(side="left", fill="x", expand=True)

        self.save_btn = ttk.Button(button_frame, text="💾 Save Category", command=self.save_category,
                                  bootstyle="success", width=15)
        self.save_btn.pack(side="right", padx=(10, 0))

        self.cancel_btn = ttk.Button(button_frame, text="❌ Cancel", command=self.cancel_operation,
                                    bootstyle="secondary", width=12)
        self.cancel_btn.pack(side="right")

        # Status messages with better styling
        status_frame = ttk.Frame(form_frame)
        status_frame.pack(fill="x", pady=(15, 0))

        self.error_var = tk.StringVar()
        self.error_label = ttk.Label(status_frame, textvariable=self.error_var,
                                    foreground="red", font=("TkDefaultFont", 10))
        self.error_label.pack(anchor="w")

        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var,
                                     foreground="green", font=("TkDefaultFont", 10))
        self.status_label.pack(anchor="w")

        # Initially hide form
        self.form_visible = False

    def show_form(self, title="Category Form"):
        """Show the form panel"""
        if not self.form_visible:
            self.form_panel.pack(fill="x", pady=(10, 0))
            self.form_visible = True

        # Update form title
        self.form_panel.configure(text=title)

    def hide_form(self):
        """Hide the form panel"""
        if self.form_visible:
            self.form_panel.pack_forget()
            self.form_visible = False

    def load_categories(self):
        """Load categories into the treeview with improved display"""
        # Clear existing items
        for item in self.category_tree.get_children():
            self.category_tree.delete(item)

        try:
            # Get all categories
            categories = self.category_model.get_all_categories()

            # Add to treeview with better formatting
            for category in categories:
                # Get usage count
                usage_count = self.category_model.get_category_usage_count(category["id"])

                # Format usage count
                usage_text = f"{usage_count} companies" if usage_count != 1 else "1 company"
                if usage_count == 0:
                    usage_text = "No companies"

                # Show actual color code instead of generic dot
                color_display = category.get("color", "#3498db")

                item = self.category_tree.insert(
                    "", "end",
                    values=(
                        category["id"],  # Hidden ID column
                        category["name"],
                        category["description"] or "No description",
                        usage_text,
                        color_display
                    )
                )

                # Try to set text color for the color column
                try:
                    # This is a workaround since ttkbootstrap doesn't easily support per-cell colors
                    pass
                except Exception:
                    pass

            # Update status
            if len(categories) == 0:
                self.status_var.set("No categories found. Click 'Add New Category' to create one.")
            else:
                self.status_var.set(f"📊 {len(categories)} categories loaded")
            self.error_var.set("")

            # Force update the display
            self.category_tree.update_idletasks()

        except Exception as e:
            self.error_var.set(f"❌ Error loading categories: {str(e)}")
            self.status_var.set("")
    
    def on_category_select(self, event):
        """Handle category selection"""
        selection = self.category_tree.selection()
        if selection:
            item = selection[0]

            # Get category ID from the first column (hidden)
            try:
                values = self.category_tree.item(item, "values")
                if values and len(values) > 0:
                    category_id = values[0]  # ID is in the first column
                    category = self.category_model.get_category_by_id(int(category_id))
                    if category:
                        self.name_var.set(category["name"])
                        self.description_var.set(category["description"] or "")
                        self.color_var.set(category["color"] or "#3498db")
                        self.current_category_id = category["id"]

                        # Show form for editing
                        self.show_form("edit")
            except Exception as e:
                logger.error(f"Error selecting category: {e}")
                self.error_var.set(f"Error loading category: {str(e)}")
    
    def add_category(self):
        """Start adding a new category"""
        self.current_operation = "add"
        self.current_category_id = None

        # Show form
        self.show_form("➕ Add New Category")

        # Clear form
        self.name_var.set("")
        self.description_var.set("")
        self.color_var.set("#3498db")

        # Focus on name entry
        self.name_entry.focus()

        self.error_var.set("")
        self.status_var.set("💡 Fill in the details below to create a new category")
    
    def edit_category(self):
        """Start editing selected category"""
        selection = self.category_tree.selection()
        if not selection:
            self.error_var.set("❌ Please select a category to edit")
            return

        # Get selected category data
        item = selection[0]
        values = self.category_tree.item(item, "values")
        category_id = values[0] if values else None

        try:
            category = self.category_model.get_category_by_id(int(category_id))
            if not category:
                self.error_var.set("❌ Category not found")
                return

            self.current_operation = "edit"
            self.current_category_id = category["id"]

            # Show form with edit title
            self.show_form("✏️ Edit Category")

            # Load category data into form
            self.name_var.set(category["name"])
            self.description_var.set(category["description"] or "")
            self.color_var.set(category["color"] or "#3498db")

            # Focus on name entry
            self.name_entry.focus()

            self.error_var.set("")
            self.status_var.set("💡 Make your changes and click 'Save Category'")

        except Exception as e:
            self.error_var.set(f"❌ Error loading category: {str(e)}")
    
    def delete_category(self):
        """Delete selected category"""
        if not self.current_category_id:
            self.error_var.set("Please select a category to delete")
            return
        
        # Confirm deletion
        from model.application_settings import SettingsManager
        category_name = self.name_var.get()
        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Delete",
                                  f"Are you sure you want to delete the category '{category_name}'?\n\n"
                                  "This action cannot be undone."):
            return
        
        try:
            self.category_model.delete_category(self.current_category_id)
            
            self.status_var.set(f"Deleted category: {category_name}")
            self.error_var.set("")
            
            # Refresh list
            self.load_categories()
            
            # Clear form
            self.cancel_operation()
            
        except ValueError as e:
            self.error_var.set(str(e))
            self.status_var.set("")
        except Exception as e:
            self.error_var.set(f"Error deleting category: {str(e)}")
            self.status_var.set("")

    def save_category(self):
        """Save category (add or edit)"""
        # Clear previous messages
        self.error_var.set("")
        self.status_var.set("")

        # Validate inputs
        try:
            name = self.name_var.get().strip()
            description = self.description_var.get().strip()
            color = self.color_var.get().strip()

            # Validate required fields
            if not name:
                self.error_var.set("Category name is required")
                return

            if not color or not color.startswith('#'):
                self.error_var.set("Please select a valid color")
                return

            # Save category
            if self.current_operation == "add":
                # Create new category
                self.category_model.create_category(
                    name=name,
                    description=description if description else None,
                    color=color
                )

                self.status_var.set(f"Added new category: {name}")

            elif self.current_operation == "edit":
                # Update existing category
                self.category_model.update_category(
                    category_id=self.current_category_id,
                    name=name,
                    description=description if description else None,
                    color=color
                )

                self.status_var.set(f"Updated category: {name}")

            # Refresh category list
            self.load_categories()

            # Hide form and reset
            self.hide_form()
            self.current_operation = None
            self.current_category_id = None

            # Clear form
            self.name_var.set("")
            self.description_var.set("")
            self.color_var.set("#3498db")
            self.error_var.set("")

        except ValueError as e:
            self.error_var.set(str(e))
        except Exception as e:
            self.error_var.set(f"Error saving category: {str(e)}")

    def cancel_operation(self):
        """Cancel current operation"""
        self.current_operation = None
        self.current_category_id = None

        # Hide form
        self.hide_form()

        # Clear form
        self.name_var.set("")
        self.description_var.set("")
        self.color_var.set("#3498db")

        self.error_var.set("")
        self.status_var.set("✅ Ready - Select a category or add a new one")



    def choose_color(self):
        """Open color chooser dialog"""
        if self.current_operation:  # Only allow if form is active
            color = colorchooser.askcolor(color=self.color_var.get())
            if color[1]:  # color[1] is the hex value
                self.color_var.set(color[1])

    def update_color_preview(self, *args):
        """Update color preview when color changes"""
        try:
            color = self.color_var.get()
            if color and color.startswith('#') and len(color) == 7:
                self.color_preview.config(bg=color)
            else:
                self.color_preview.config(bg="#3498db")
        except Exception:
            self.color_preview.config(bg="#3498db")
