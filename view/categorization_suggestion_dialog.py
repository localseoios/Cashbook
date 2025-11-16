import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class CategorizationSuggestionDialog:
    """
    User-friendly dialog for transaction categorization suggestions.
    Designed for non-technical users with minimal interaction required.
    """
    
    def __init__(self, parent, suggestion_data, auto_categorization_service):
        self.parent = parent
        self.suggestion_data = suggestion_data
        self.auto_categorization_service = auto_categorization_service
        self.result = None
        
        # Extract data
        self.target_transaction = suggestion_data['target_transaction']
        self.similar_transactions = suggestion_data['similar_transactions']
        self.suggested_patterns = suggestion_data['suggested_patterns']
        self.available_categories = suggestion_data['available_categories']

        # Validate that we have at least 2 similar transactions
        if len(self.similar_transactions) < 2:
            raise ValueError(f"Need at least 2 similar transactions, got {len(self.similar_transactions)}")

        # Debug: Print similarity scores
        print(f"Debug: Dialog created with {len(self.similar_transactions)} similar transactions:")
        for i, t in enumerate(self.similar_transactions):
            score = t.get('similarity_score', 0)
            print(f"  {i+1}. {t.get('description', 'Unknown')} - Similarity: {score:.3f}")

        # Variables
        self.selected_category = tk.StringVar()
        self.create_rule_var = tk.BooleanVar(value=True)
        self.selected_transactions = {}  # Track which transactions to categorize
        
        # Create dialog
        self.create_dialog()
        
    def create_dialog(self):
        """Create the suggestion dialog"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("🤖 Smart Categorization Assistant")
        self.dialog.geometry("1000x800")  # Increased size
        self.dialog.resizable(True, True)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center the dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (1000 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (700 // 2)
        self.dialog.geometry(f"1000x800+{x}+{y}")
        
        # Main container
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header
        self.create_header(main_frame)
        
        # Content area
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True, pady=(20, 0))
        
        # Left panel - Transaction details
        left_panel = ttk.Labelframe(content_frame, text="📋 New Transaction", padding=15)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        self.create_transaction_details(left_panel)
        
        # Right panel - Similar transactions
        right_panel = ttk.Labelframe(content_frame, text="🔍 Similar Transactions Found", padding=15)
        right_panel.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        self.create_similar_transactions_list(right_panel)
        
        # Bottom panel - Categorization options
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill="x", pady=(20, 0))
        
        self.create_categorization_options(bottom_frame)
        
        # Buttons
        self.create_buttons(main_frame)
        
        # Initialize selection
        self.initialize_selection()
        
    def create_header(self, parent):
        """Create dialog header"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x")
        
        # Title
        title_label = ttk.Label(
            header_frame, 
            text="Smart Categorization Assistant", 
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(side="left")
        
        # Info
        info_label = ttk.Label(
            header_frame,
            text="I found similar transactions that might help categorize this one!",
            font=("Segoe UI", 10),
            foreground="gray"
        )
        info_label.pack(side="left", padx=(20, 0))
        
    def create_transaction_details(self, parent):
        """Create transaction details section"""
        # Transaction info
        details_frame = ttk.Frame(parent)
        details_frame.pack(fill="x", pady=(0, 15))
        
        # Date
        ttk.Label(details_frame, text="Date:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=2)
        ttk.Label(details_frame, text=self.target_transaction.get('date', 'N/A')).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Amount
        ttk.Label(details_frame, text="Amount:", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", pady=2)
        amount = self.target_transaction.get('amount', 0)
        ttk.Label(details_frame, text=f"${amount:,.2f}").grid(row=1, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Type
        ttk.Label(details_frame, text="Type:", font=("Segoe UI", 10, "bold")).grid(row=2, column=0, sticky="w", pady=2)
        ttk.Label(details_frame, text=self.target_transaction.get('type', 'N/A')).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Description
        ttk.Label(details_frame, text="Description:", font=("Segoe UI", 10, "bold")).grid(row=3, column=0, sticky="w", pady=2)
        desc_text = tk.Text(details_frame, height=3, width=30, wrap="word", font=("Segoe UI", 9))
        desc_text.insert("1.0", self.target_transaction.get('description', 'N/A'))
        desc_text.config(state="disabled")
        desc_text.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        
        details_frame.grid_columnconfigure(1, weight=1)
        
    def create_similar_transactions_list(self, parent):
        """Create similar transactions list with proper scrolling"""
        # Info label with better explanation
        count = len(self.similar_transactions)
        new_desc = self.target_transaction.get('description', 'Unknown')

        info_label = ttk.Label(
            parent,
            text=f"Found {count} transaction{'s' if count != 1 else ''} similar to '{new_desc}':",
            font=("Segoe UI", 10, "bold"),
            wraplength=450
        )
        info_label.pack(anchor="w", pady=(0, 10))

        # Create container for scrollable area
        scroll_container = ttk.Frame(parent)
        scroll_container.pack(fill="both", expand=True, pady=(0, 10))

        # Create canvas and scrollbar
        canvas = tk.Canvas(scroll_container, height=250, highlightthickness=0)
        scrollbar = ttk.Scrollbar(scroll_container, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)

        # Configure scrolling
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Bind mousewheel to canvas
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        canvas.bind("<MouseWheel>", _on_mousewheel)

        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Add transactions to scrollable frame
        for i, transaction in enumerate(self.similar_transactions):
            self.create_transaction_item(self.scrollable_frame, transaction, i)

        # Update scroll region after adding all items
        self.scrollable_frame.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))

        # Select all/none buttons
        select_frame = ttk.Frame(parent)
        select_frame.pack(fill="x", pady=(10, 0))

        ttk.Button(
            select_frame,
            text="✓ Select All",
            command=self.select_all_transactions,
            bootstyle=INFO
        ).pack(side="left")

        ttk.Button(
            select_frame,
            text="✗ Select None",
            command=self.select_no_transactions,
            bootstyle=SECONDARY
        ).pack(side="left", padx=(10, 0))
        
    def create_transaction_item(self, parent, transaction, index):
        """Create a single transaction item with better layout"""
        # Frame for this transaction with better styling
        item_frame = ttk.Frame(parent, relief="solid", borderwidth=1, padding=12)
        item_frame.pack(fill="x", pady=3, padx=5)

        # Checkbox
        var = tk.BooleanVar(value=True)
        self.selected_transactions[transaction['id']] = var

        checkbox = ttk.Checkbutton(item_frame, variable=var)
        checkbox.pack(side="left")

        # Transaction details
        details_frame = ttk.Frame(item_frame)
        details_frame.pack(side="left", fill="x", expand=True, padx=(15, 0))

        # First row: Date and Amount
        row1 = ttk.Frame(details_frame)
        row1.pack(fill="x")

        date_text = transaction.get('date', 'N/A')
        ttk.Label(row1, text=f"Date: {date_text}", font=("Segoe UI", 9, "bold")).pack(side="left")

        amount = transaction.get('amount', 0)
        ttk.Label(row1, text=f"${amount:,.2f}", font=("Segoe UI", 9, "bold"), foreground="darkgreen").pack(side="right")

        # Second row: Type (if available)
        transaction_type = transaction.get('type', '')
        if transaction_type:
            type_frame = ttk.Frame(details_frame)
            type_frame.pack(fill="x", pady=(2, 0))
            ttk.Label(type_frame, text=f"Type: {transaction_type}", font=("Segoe UI", 8), foreground="blue").pack(anchor="w")

        # Third row: Description (with better wrapping)
        desc = transaction.get('description', 'N/A')
        if len(desc) > 60:
            desc = desc[:57] + "..."

        desc_frame = ttk.Frame(details_frame)
        desc_frame.pack(fill="x", pady=(2, 0))
        ttk.Label(desc_frame, text=f"Description: {desc}", font=("Segoe UI", 9), wraplength=400).pack(anchor="w")

        # Fourth row: Similarity score with better visualization
        similarity = transaction.get('similarity_score', 0)
        similarity_percent = similarity * 100

        # Debug: Print similarity value
        print(f"Debug: Transaction {transaction.get('id')} similarity: {similarity} ({similarity_percent:.1f}%)")

        # Color code similarity
        if similarity >= 0.9:
            color = "darkgreen"
            status = "High"
        elif similarity >= 0.75:
            color = "orange"
            status = "Medium"
        else:
            color = "red"
            status = "Low"

        similarity_frame = ttk.Frame(details_frame)
        similarity_frame.pack(fill="x", pady=(2, 0))
        similarity_text = f"Similarity: {similarity_percent:.1f}% ({status})"
        ttk.Label(similarity_frame, text=similarity_text, font=("Segoe UI", 8, "bold"), foreground=color).pack(anchor="w")
        
    def create_categorization_options(self, parent):
        """Create categorization options"""
        options_frame = ttk.Labelframe(parent, text="Categorization Options", padding=15)
        options_frame.pack(fill="x")

        # Category selection
        category_frame = ttk.Frame(options_frame)
        category_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(category_frame, text="Select Category:", font=("Segoe UI", 11, "bold")).pack(anchor="w")

        # Enhanced searchable category dropdown
        search_frame = ttk.Frame(category_frame)
        search_frame.pack(fill="x", pady=(5, 0))

        # Category dropdown with search functionality
        self.category_names = [cat['name'] for cat in self.available_categories]
        self.filtered_categories = self.category_names.copy()

        self.category_combo = ttk.Combobox(
            search_frame,
            textvariable=self.selected_category,
            values=self.filtered_categories,
            width=40,
            font=("Segoe UI", 10)
        )
        self.category_combo.pack(side="left", fill="x", expand=True)

        # Bind events for search functionality
        self.category_combo.bind('<KeyRelease>', self.on_category_search)
        self.category_combo.bind('<Button-1>', self.on_category_click)

        # Add category button
        add_cat_btn = ttk.Button(
            search_frame,
            text="New Category",
            command=self.add_new_category,
            bootstyle="outline",
            width=12
        )
        add_cat_btn.pack(side="right", padx=(10, 0))

        # Search hint
        hint_label = ttk.Label(
            category_frame,
            text="Tip: Type to search categories (e.g., type 'i' to see categories starting with 'i')",
            font=("Segoe UI", 8),
            foreground="gray"
        )
        hint_label.pack(anchor="w", pady=(3, 0))

        # Auto-rule option
        rule_frame = ttk.Frame(options_frame)
        rule_frame.pack(fill="x", pady=(15, 0))

        rule_checkbox = ttk.Checkbutton(
            rule_frame,
            text="Create automatic rule for future similar transactions",
            variable=self.create_rule_var,
            bootstyle=SUCCESS
        )
        rule_checkbox.pack(side="left")

        # Info about auto-rule
        info_label = ttk.Label(
            rule_frame,
            text="(Recommended - saves time for future imports)",
            font=("Segoe UI", 8),
            foreground="gray"
        )
        info_label.pack(side="left", padx=(10, 0))

    def on_category_search(self, event):
        """Handle category search as user types"""
        try:
            search_text = self.category_combo.get().lower()

            # Filter categories based on search text
            if search_text:
                self.filtered_categories = [
                    cat for cat in self.category_names
                    if cat.lower().startswith(search_text)
                ]
            else:
                self.filtered_categories = self.category_names.copy()

            # Update combobox values
            self.category_combo['values'] = self.filtered_categories

            # If only one match, auto-select it
            if len(self.filtered_categories) == 1:
                self.selected_category.set(self.filtered_categories[0])

        except Exception as e:
            print(f"Error in category search: {e}")

    def on_category_click(self, event):
        """Handle category dropdown click"""
        try:
            # Reset to show all categories when clicked
            self.filtered_categories = self.category_names.copy()
            self.category_combo['values'] = self.filtered_categories
        except Exception as e:
            print(f"Error in category click: {e}")

    def add_new_category(self):
        """Add a new category"""
        try:
            from tkinter import simpledialog

            # Get category name
            category_name = simpledialog.askstring(
                "New Category",
                "Enter category name:",
                parent=self.dialog
            )

            if category_name and category_name.strip():
                category_name = category_name.strip()

                # Check if category already exists
                if category_name in self.category_names:
                    messagebox.showwarning("Category Exists", f"Category '{category_name}' already exists.")
                    return

                # Add to database
                category_id = self.auto_categorization_service.category_model.add_category(category_name)

                # Update local lists
                self.category_names.append(category_name)
                self.filtered_categories = self.category_names.copy()
                self.category_combo['values'] = self.filtered_categories

                # Select the new category
                self.selected_category.set(category_name)

                # Update available categories
                self.available_categories.append({'id': category_id, 'name': category_name})

                messagebox.showinfo("Success", f"Category '{category_name}' created successfully!")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to create category: {str(e)}")

    def create_buttons(self, parent):
        """Create dialog buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill="x", pady=(20, 0))

        # Left side - Skip button
        ttk.Button(
            button_frame,
            text="Skip for Now",
            command=self.skip_categorization,
            bootstyle=SECONDARY,
            width=12
        ).pack(side="left")

        # Right side - Action buttons
        right_buttons = ttk.Frame(button_frame)
        right_buttons.pack(side="right")

        ttk.Button(
            right_buttons,
            text="Cancel",
            command=self.cancel_dialog,
            bootstyle=DANGER,
            width=10
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            right_buttons,
            text="Apply Categorization",
            command=self.apply_categorization,
            bootstyle=SUCCESS,
            width=18
        ).pack(side="left")
        
    def initialize_selection(self):
        """Initialize default selections"""
        # Try to suggest a category based on similar transactions
        if self.similar_transactions:
            categorized_similar = [t for t in self.similar_transactions if t.get('category_name')]
            if categorized_similar:
                # Find most common category
                category_counts = {}
                for transaction in categorized_similar:
                    cat_name = transaction['category_name']
                    category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
                
                if category_counts:
                    most_common = max(category_counts.items(), key=lambda x: x[1])
                    self.selected_category.set(most_common[0])
    
    def select_all_transactions(self):
        """Select all similar transactions"""
        for var in self.selected_transactions.values():
            var.set(True)
    
    def select_no_transactions(self):
        """Deselect all similar transactions"""
        for var in self.selected_transactions.values():
            var.set(False)
    
    def apply_categorization(self):
        """Apply the categorization choice"""
        category_name = self.selected_category.get()
        if not category_name:
            messagebox.showwarning("Warning", "Please select a category first.")
            return
        
        # Get category ID
        category_id = None
        for cat in self.available_categories:
            if cat['name'] == category_name:
                category_id = cat['id']
                break
        
        if not category_id:
            messagebox.showerror("Error", "Invalid category selected.")
            return
        
        # Get selected transaction IDs
        selected_ids = []
        for tid, var in self.selected_transactions.items():
            if var.get():
                selected_ids.append(tid)
        
        try:
            # Apply categorization
            self.auto_categorization_service.apply_categorization_choice(
                target_transaction_id=self.target_transaction['id'],
                category_id=category_id,
                similar_transaction_ids=selected_ids,
                create_rule=self.create_rule_var.get()
            )
            
            self.result = {
                'action': 'applied',
                'category_id': category_id,
                'category_name': category_name,
                'selected_count': len(selected_ids) + 1,  # +1 for target transaction
                'rule_created': self.create_rule_var.get()
            }
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply categorization: {str(e)}")
    
    def skip_categorization(self):
        """Skip categorization for now"""
        self.result = {'action': 'skipped'}
        self.dialog.destroy()
    
    def cancel_dialog(self):
        """Cancel the dialog"""
        self.result = {'action': 'cancelled'}
        self.dialog.destroy()
    
    def show(self):
        """Show the dialog and return the result"""
        self.dialog.wait_window()
        return self.result
