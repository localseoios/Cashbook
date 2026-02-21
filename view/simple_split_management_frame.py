import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime
import logging
logger = logging.getLogger(__name__)

from model.split_transaction import SplitTransaction
from model.account import Account


class SimpleSplitManagementFrame(ttk.Frame):
    """
    Simple split transaction management frame using the same table format as company frame
    Shows split transactions in a clean, easy-to-understand table
    """
    
    def __init__(self, parent, db_path, user_role="admin", close_callback=None):
        super().__init__(parent)
        self.db_path = db_path
        self.user_role = user_role
        self.parent = parent
        self.close_callback = close_callback
        
        # Initialize models
        self.split_transaction_model = SplitTransaction(db_path)
        self.account_model = Account(db_path)
        
        # Data storage
        self.accounts = {}
        self.current_splits = []
        
        # Create widgets
        self.create_widgets()
        self.load_accounts()
        self.load_split_transactions()
    
    def create_widgets(self):
        """Create the main UI widgets with simple table layout"""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header frame with title and close button
        header_frame = ttk.Frame(self)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header_frame.grid_columnconfigure(0, weight=1)

        title_label = ttk.Label(header_frame, text="Split Transactions",
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, sticky="w")

        # Action buttons (right side of header)
        button_frame = ttk.Frame(header_frame)
        button_frame.grid(row=0, column=1, sticky="e")
        
        new_split_btn = ttk.Button(button_frame, text="New Split", 
                                  command=self.create_new_split, bootstyle=SUCCESS)
        new_split_btn.pack(side="left", padx=(0, 10))
        
        if self.close_callback:
            close_btn = ttk.Button(button_frame, text="✕ Close",
                                  command=self.close_callback, bootstyle=DANGER)
            close_btn.pack(side="left")
        
        # Main table frame (same style as company frame)
        table_frame = ttk.Frame(self)
        table_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        
        # Create treeview with same columns as company frame transaction table
        columns = ("id", "date", "type", "category", "description", "income", "expense", "balance")

        # Configure style for grid lines
        style = ttk.Style()
        style.configure("Grid.Treeview",
                       rowheight=30,
                       borderwidth=1,
                       relief="solid")
        style.configure("Grid.Treeview.Heading",
                       font=("TkDefaultFont", 10, "bold"),
                       background="#e0e0e0",
                       foreground="#000000")

        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15,
                                style="Grid.Treeview")
        
        # Configure columns to match company frame
        self.tree.heading("id", text="🆔 ID", anchor="center")
        self.tree.heading("date", text="📅 Date", anchor="center")
        self.tree.heading("type", text="🔄 Type", anchor="center")
        self.tree.heading("category", text="📂 Category", anchor="w")
        self.tree.heading("description", text="📝 Description", anchor="w")
        self.tree.heading("income", text="💰 Income", anchor="e")
        self.tree.heading("expense", text="💸 Expense", anchor="e")
        self.tree.heading("balance", text="💳 Balance", anchor="e")
        
        # Column widths (same as company frame)
        self.tree.column("id", width=80, anchor="center", stretch=False, minwidth=70)
        self.tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
        self.tree.column("type", width=150, anchor="center", stretch=False, minwidth=120)
        self.tree.column("category", width=180, anchor="w", stretch=True, minwidth=150)
        self.tree.column("description", width=300, anchor="w", stretch=True, minwidth=200)
        self.tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        self.tree.column("balance", width=140, anchor="e", stretch=False, minwidth=120)

        # Add alternating row colors for better grid visibility
        self.tree.tag_configure('oddrow', background='#ffffff')
        self.tree.tag_configure('evenrow', background='#f0f0f0')
        self.tree.tag_configure('split', background='#e3f2fd')  # Light blue for split transactions
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Configure grid weights
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        
        # Bind double-click for editing
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Context menu
        self.create_context_menu()
        self.tree.bind("<Button-3>", self.show_context_menu)
        
        # Status bar
        status_frame = ttk.Frame(self)
        status_frame.grid(row=2, column=0, sticky="ew")
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side="left", padx=(0, 10))
    
    def create_context_menu(self):
        """Create context menu for split transactions"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit Split", command=self.edit_selected_split)
        self.context_menu.add_command(label="View Details", command=self.view_split_details)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Split", command=self.delete_selected_split)
    
    def show_context_menu(self, event):
        """Show context menu"""
        # Select the item under cursor
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def on_double_click(self, event):
        """Handle double-click to edit split"""
        self.edit_selected_split()
    
    def load_accounts(self):
        """Load accounts for filtering"""
        try:
            accounts = self.account_model.get_all_accounts()
            self.accounts = {acc['name']: acc['id'] for acc in accounts}
        except Exception as e:
            logger.error(f"Error loading accounts: {e}")
    
    def load_split_transactions(self):
        """Load split transactions and display them in the table"""
        try:
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Get all split transactions
            splits = self.split_transaction_model.get_all_split_transactions()
            
            if not splits:
                self.status_var.set("No split transactions found")
                return
            
            # Process each split transaction
            for split in splits:
                # Get split lines for detailed display
                split_lines = split.get('lines', [])
                
                if not split_lines:
                    # If no lines, show the split transaction itself
                    self.add_split_to_tree(split)
                else:
                    # Show each split line as a separate row
                    for i, line in enumerate(split_lines):
                        self.add_split_line_to_tree(split, line, i)
            
            self.status_var.set(f"Loaded {len(splits)} split transactions")
            
        except Exception as e:
            logger.error(f"Error loading split transactions: {e}")
            messagebox.showerror("Error", f"Failed to load split transactions: {str(e)}")
    
    def add_split_to_tree(self, split):
        """Add a split transaction to the tree (when no lines available)"""
        amount = float(split.get('total_amount', 0))
        transaction_type = split.get('type', 'expense').lower()

        # Determine income/expense display
        income_amount = f"${amount:.2f}" if transaction_type == 'income' else ""
        expense_amount = f"${amount:.2f}" if transaction_type == 'expense' else ""

        # Determine row tag for alternating colors
        row_count = len(self.tree.get_children())
        row_tag = 'evenrow' if row_count % 2 == 0 else 'oddrow'

        # Insert into tree with alternating row colors
        self.tree.insert("", "end", values=(
            f"S{split['id']}",  # Prefix with S for Split
            split['date'],
            "Split Transaction",
            "Multiple Categories",
            split['description'],
            income_amount,
            expense_amount,
            ""  # No balance for split transactions
        ), tags=(row_tag, "split"))
    
    def add_split_line_to_tree(self, split, line, line_index):
        """Add a split line to the tree"""
        amount = float(line.get('amount', 0))

        # Determine income/expense display
        income_amount = f"${amount:.2f}" if amount > 0 else ""
        expense_amount = f"${abs(amount):.2f}" if amount < 0 else ""

        # Create description showing this is part of a split
        description = f"Split {split['id']}.{line_index + 1}: {line.get('description', '')}"

        # Determine row tag for alternating colors
        row_count = len(self.tree.get_children())
        row_tag = 'evenrow' if row_count % 2 == 0 else 'oddrow'

        # Insert into tree with alternating row colors
        self.tree.insert("", "end", values=(
            f"S{split['id']}.{line_index + 1}",
            split['date'],
            "Split Line",
            line.get('category_name', 'Uncategorized'),
            description,
            income_amount,
            expense_amount,
            ""  # No balance for split lines
        ), tags=(row_tag, "split_line"))
    
    def create_new_split(self):
        """Create a new split transaction"""
        from view.simple_split_dialog import SimpleSplitDialog
        dialog = SimpleSplitDialog(
            parent=self,
            db_path=self.db_path,
            callback=self.load_split_transactions
        )
    
    def edit_selected_split(self):
        """Edit the selected split transaction"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a split transaction to edit")
            return
        
        # Get the split ID from the selected item
        item_id = self.tree.item(selection[0], "values")[0]
        
        # Extract split ID (remove S prefix and line number if present)
        if item_id.startswith("S"):
            split_id = item_id[1:].split(".")[0]  # Remove S and get base ID
            
            try:
                from view.simple_split_dialog import SimpleSplitDialog
                dialog = SimpleSplitDialog(
                    parent=self,
                    db_path=self.db_path,
                    split_transaction_id=int(split_id),
                    callback=self.load_split_transactions
                )
            except Exception as e:
                messagebox.showerror("Error", f"Failed to edit split transaction: {str(e)}")
    
    def view_split_details(self):
        """View details of the selected split transaction"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a split transaction to view")
            return
        
        # Get the split ID from the selected item
        item_id = self.tree.item(selection[0], "values")[0]
        
        if item_id.startswith("S"):
            split_id = item_id[1:].split(".")[0]
            messagebox.showinfo("Split Details", f"Viewing details for Split Transaction {split_id}\n\nThis feature will show detailed breakdown of the split.")
    
    def delete_selected_split(self):
        """Delete the selected split transaction"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a split transaction to delete")
            return
        
        # Get the split ID from the selected item
        item_id = self.tree.item(selection[0], "values")[0]
        
        if item_id.startswith("S"):
            split_id = item_id[1:].split(".")[0]
            
            from model.application_settings import SettingsManager
            result = not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Delete",
                                       f"Are you sure you want to delete Split Transaction {split_id}?\n\nThis action cannot be undone.")

            if result:
                try:
                    # Delete the split transaction
                    success = self.split_transaction_model.delete_split_transaction(int(split_id))
                    if success:
                        messagebox.showinfo("Success", "Split transaction deleted successfully")
                        self.load_split_transactions()
                    else:
                        messagebox.showerror("Error", "Failed to delete split transaction")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to delete split transaction: {str(e)}")
