import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.category import Category
from model.rules_engine import RulesEngine
from model.transaction import TransactionManager


class TransactionRulesFrame(ttk.Frame):
    """Frame for managing transaction categorization rules"""
    
    def __init__(self, parent, db_path, user_role="admin", close_callback=None):
        super().__init__(parent)
        self.db_path = db_path
        self.user_role = user_role
        self.close_callback = close_callback
        self.title = "Transaction Rules Management"
        
        # Initialize models
        self.rules_engine = RulesEngine(db_path)
        self.category_model = Category(db_path)
        self.transaction_manager = TransactionManager(db_path)
        
        # Variables
        self.selected_rule_id = None
        self.current_operation = None
        
        # Create UI
        self.create_widgets()
        self.load_rules()
        self.load_categories()

        # Configure minimum size to prevent button cutoff
        self.update_idletasks()
        self.configure(width=1000, height=700)
    
    def create_widgets(self):
        """Create the rules management interface"""
        # Configure grid
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        header_frame = ttk.Frame(self)
        header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        
        ttk.Label(header_frame, text="Transaction Rules Management", 
                 font=("Segoe UI", 16, "bold")).pack(side="left")
        
        close_btn = ttk.Button(header_frame, text="✕ Close", command=self.close_frame, 
                              bootstyle=DANGER)
        close_btn.pack(side="right")
        
        # Main content
        content_frame = ttk.Frame(self)
        content_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        content_frame.grid_rowconfigure(0, weight=3)  # Give more weight to main content
        content_frame.grid_rowconfigure(1, weight=1)  # Less weight to bottom panel
        content_frame.grid_columnconfigure(0, weight=1)  # Left panel
        content_frame.grid_columnconfigure(1, weight=2)  # Right panel gets more space
        
        # Left panel - Rules list
        left_panel = ttk.LabelFrame(content_frame, text="📋 Existing Rules", padding=10)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        left_panel.grid_rowconfigure(1, weight=1)
        left_panel.grid_columnconfigure(0, weight=1)
        
        # Rules action buttons
        rules_actions = ttk.Frame(left_panel)
        rules_actions.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ttk.Button(rules_actions, text="➕ New Rule", command=self.new_rule, 
                  bootstyle=SUCCESS).pack(side="left", padx=(0, 5))
        ttk.Button(rules_actions, text="✏️ Edit Rule", command=self.edit_rule, 
                  bootstyle=PRIMARY).pack(side="left", padx=(0, 5))
        ttk.Button(rules_actions, text="🗑️ Delete Rule", command=self.delete_rule, 
                  bootstyle=DANGER).pack(side="left", padx=(0, 5))
        
        # Rules list
        rules_frame = ttk.Frame(left_panel)
        rules_frame.grid(row=1, column=0, sticky="nsew")
        rules_frame.grid_rowconfigure(0, weight=1)
        rules_frame.grid_columnconfigure(0, weight=1)
        
        # Rules treeview
        columns = ("name", "pattern", "category", "priority", "status")
        self.rules_tree = ttk.Treeview(rules_frame, columns=columns, show="headings", 
                                      style="Modern.Treeview")
        
        # Configure columns
        self.rules_tree.heading("name", text="📝 Rule Name", anchor="w")
        self.rules_tree.heading("pattern", text="🔍 Pattern", anchor="w")
        self.rules_tree.heading("category", text="📂 Category", anchor="w")
        self.rules_tree.heading("priority", text="⭐ Priority", anchor="center")
        self.rules_tree.heading("status", text="✅ Status", anchor="center")
        
        self.rules_tree.column("name", width=150, anchor="w", stretch=True)
        self.rules_tree.column("pattern", width=200, anchor="w", stretch=True)
        self.rules_tree.column("category", width=120, anchor="w", stretch=False)
        self.rules_tree.column("priority", width=80, anchor="center", stretch=False)
        self.rules_tree.column("status", width=80, anchor="center", stretch=False)
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(rules_frame, orient="vertical", command=self.rules_tree.yview)
        self.rules_tree.configure(yscrollcommand=v_scrollbar.set)
        
        self.rules_tree.pack(side="left", fill="both", expand=True)
        v_scrollbar.pack(side="right", fill="y")
        
        # Bind selection
        self.rules_tree.bind("<<TreeviewSelect>>", self.on_rule_select)
        
        # Right panel - Rule editor
        right_panel = ttk.LabelFrame(content_frame, text="🔧 Rule Editor", padding=10)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        right_panel.grid_columnconfigure(1, weight=1)
        # Configure rows to prevent button cutoff
        for i in range(7):
            right_panel.grid_rowconfigure(i, weight=0)
        
        # Rule form
        self.create_rule_form(right_panel)
        
        # Bottom panel - Test and Apply
        bottom_panel = ttk.LabelFrame(content_frame, text="🧪 Test & Apply Rules", padding=10)
        bottom_panel.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        
        self.create_test_panel(bottom_panel)
    
    def create_rule_form(self, parent):
        """Create the rule editing form"""
        # Rule name
        ttk.Label(parent, text="Rule Name:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=5)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(parent, textvariable=self.name_var, width=30)
        name_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Pattern
        ttk.Label(parent, text="Reference Pattern:", font=("Segoe UI", 10, "bold")).grid(
            row=1, column=0, sticky="w", pady=5)
        self.pattern_var = tk.StringVar()
        pattern_entry = ttk.Entry(parent, textvariable=self.pattern_var, width=30)
        pattern_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Pattern help
        help_text = "Use * for wildcards (e.g., 'PAYPAL*' matches 'PAYPAL123', 'PAYPAL-STORE')"
        ttk.Label(parent, text=help_text, font=("Segoe UI", 8), foreground="gray").grid(
            row=2, column=1, sticky="w", padx=(10, 0))
        
        # Category
        ttk.Label(parent, text="Category:", font=("Segoe UI", 10, "bold")).grid(
            row=3, column=0, sticky="w", pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(parent, textvariable=self.category_var, 
                                          state="readonly", width=27)
        self.category_combo.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Priority
        ttk.Label(parent, text="Priority:", font=("Segoe UI", 10, "bold")).grid(
            row=4, column=0, sticky="w", pady=5)
        self.priority_var = tk.IntVar(value=0)
        priority_spin = ttk.Spinbox(parent, from_=0, to=100, textvariable=self.priority_var, 
                                   width=27)
        priority_spin.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Options
        options_frame = ttk.Frame(parent)
        options_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=10)
        
        self.case_sensitive_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="Case Sensitive", 
                       variable=self.case_sensitive_var).pack(side="left")
        
        self.regex_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="Use Regular Expression", 
                       variable=self.regex_var).pack(side="left", padx=(20, 0))
        
        # Action buttons
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(20, 0))
        
        self.save_btn = ttk.Button(button_frame, text="💾 Save Rule", command=self.save_rule, 
                                  bootstyle=SUCCESS, state="disabled")
        self.save_btn.pack(side="left", padx=(0, 10))
        
        self.cancel_btn = ttk.Button(button_frame, text="❌ Cancel", command=self.cancel_edit, 
                                    bootstyle=SECONDARY, state="disabled")
        self.cancel_btn.pack(side="left")
        
        # Test button
        test_btn = ttk.Button(button_frame, text="🧪 Test Pattern", command=self.test_pattern, 
                             bootstyle=INFO)
        test_btn.pack(side="right")
    
    def create_test_panel(self, parent):
        """Create the test and apply panel"""
        # Test section
        test_frame = ttk.Frame(parent)
        test_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Label(test_frame, text="Test Reference:", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.test_ref_var = tk.StringVar()
        test_entry = ttk.Entry(test_frame, textvariable=self.test_ref_var, width=30)
        test_entry.pack(side="left", padx=(10, 10))
        
        ttk.Button(test_frame, text="🔍 Test All Rules", command=self.test_all_rules, 
                  bootstyle=INFO).pack(side="left", padx=(0, 10))
        
        # Apply section
        apply_frame = ttk.Frame(parent)
        apply_frame.pack(fill="x")
        
        ttk.Button(apply_frame, text="🚀 Apply Rules to Uncategorized", 
                  command=self.apply_rules_to_uncategorized, bootstyle=WARNING).pack(side="left")
        
        ttk.Button(apply_frame, text="🔄 Apply All Rules", command=self.apply_all_rules, 
                  bootstyle=DANGER).pack(side="left", padx=(10, 0))
        
        # Results
        self.result_var = tk.StringVar()
        result_label = ttk.Label(apply_frame, textvariable=self.result_var, 
                                font=("Segoe UI", 10), foreground="blue")
        result_label.pack(side="right")
    
    def load_rules(self):
        """Load rules into the treeview"""
        # Clear existing items
        for item in self.rules_tree.get_children():
            self.rules_tree.delete(item)
        
        try:
            rules = self.rules_engine.get_all_rules()
            for rule in rules:
                # Get category name
                category_name = "Unknown"
                if rule['category_id']:
                    category = self.category_model.get_category(rule['category_id'])
                    if category:
                        category_name = category['name']
                
                status = "Active" if rule.get('is_active', 1) else "Inactive"
                
                self.rules_tree.insert("", "end", values=(
                    rule['name'],
                    rule['pattern'],
                    category_name,
                    rule['priority'],
                    status
                ), tags=(rule['id'],))
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load rules: {str(e)}")
    
    def load_categories(self):
        """Load categories into the combobox"""
        try:
            categories = self.category_model.get_all_categories()
            category_names = [f"{cat['name']} ({cat['type']})" for cat in categories]
            self.category_combo['values'] = category_names
            
            # Store category mapping
            self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load categories: {str(e)}")
    
    def on_rule_select(self, event=None):
        """Handle rule selection"""
        selection = self.rules_tree.selection()
        if selection:
            item = selection[0]
            rule_id = self.rules_tree.item(item, "tags")[0]
            self.selected_rule_id = int(rule_id)
        else:
            self.selected_rule_id = None

    def new_rule(self):
        """Start creating a new rule"""
        self.current_operation = "add"
        self.selected_rule_id = None
        self.clear_form()
        self.enable_form(True)

    def edit_rule(self):
        """Edit selected rule"""
        if not self.selected_rule_id:
            messagebox.showwarning("Warning", "Please select a rule to edit")
            return

        self.current_operation = "edit"
        self.load_rule_to_form(self.selected_rule_id)
        self.enable_form(True)

    def delete_rule(self):
        """Delete selected rule"""
        if not self.selected_rule_id:
            messagebox.showwarning("Warning", "Please select a rule to delete")
            return

        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this rule?"):
            try:
                self.rules_engine.delete_rule(self.selected_rule_id)
                self.load_rules()
                self.clear_form()
                self.result_var.set("Rule deleted successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete rule: {str(e)}")

    def save_rule(self):
        """Save the current rule"""
        try:
            # Validate inputs
            name = self.name_var.get().strip()
            pattern = self.pattern_var.get().strip()
            category_name = self.category_var.get()
            priority = self.priority_var.get()

            if not name:
                messagebox.showerror("Error", "Rule name is required")
                return

            if not pattern:
                messagebox.showerror("Error", "Pattern is required")
                return

            if not category_name:
                messagebox.showerror("Error", "Category is required")
                return

            # Get category ID
            category_id = self.category_map.get(category_name)
            if not category_id:
                messagebox.showerror("Error", "Invalid category selected")
                return

            # Save rule
            if self.current_operation == "add":
                self.rules_engine.add_rule(
                    name=name,
                    pattern=pattern,
                    category_id=category_id,
                    is_regex=self.regex_var.get(),
                    is_case_sensitive=self.case_sensitive_var.get(),
                    priority=priority
                )
                self.result_var.set("Rule added successfully")
            else:
                self.rules_engine.update_rule(
                    rule_id=self.selected_rule_id,
                    name=name,
                    pattern=pattern,
                    category_id=category_id,
                    is_regex=self.regex_var.get(),
                    is_case_sensitive=self.case_sensitive_var.get(),
                    priority=priority
                )
                self.result_var.set("Rule updated successfully")

            # Refresh and cleanup
            self.load_rules()
            self.enable_form(False)
            self.clear_form()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save rule: {str(e)}")

    def cancel_edit(self):
        """Cancel editing"""
        self.enable_form(False)
        self.clear_form()
        self.current_operation = None

    def clear_form(self):
        """Clear the form fields"""
        self.name_var.set("")
        self.pattern_var.set("")
        self.category_var.set("")
        self.priority_var.set(0)
        self.case_sensitive_var.set(False)
        self.regex_var.set(False)

    def enable_form(self, enabled):
        """Enable or disable form controls"""
        state = "normal" if enabled else "disabled"
        self.save_btn.configure(state=state)
        self.cancel_btn.configure(state=state)

    def load_rule_to_form(self, rule_id):
        """Load rule data to form"""
        try:
            rules = self.rules_engine.get_all_rules()
            rule = next((r for r in rules if r['id'] == rule_id), None)

            if rule:
                self.name_var.set(rule['name'])
                self.pattern_var.set(rule['pattern'])
                self.priority_var.set(rule['priority'])
                self.case_sensitive_var.set(rule['is_case_sensitive'])
                self.regex_var.set(rule['is_regex'])

                # Set category
                if rule['category_id']:
                    category = self.category_model.get_category(rule['category_id'])
                    if category:
                        category_name = f"{category['name']} ({category['type']})"
                        self.category_var.set(category_name)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load rule: {str(e)}")

    def test_pattern(self):
        """Test the current pattern"""
        pattern = self.pattern_var.get().strip()
        test_ref = self.test_ref_var.get().strip()

        if not pattern:
            messagebox.showwarning("Warning", "Please enter a pattern to test")
            return

        if not test_ref:
            messagebox.showwarning("Warning", "Please enter a reference to test")
            return

        try:
            is_match = self.rules_engine.test_rule(
                pattern=pattern,
                description=test_ref,
                is_regex=self.regex_var.get(),
                is_case_sensitive=self.case_sensitive_var.get()
            )

            result = "✅ MATCH" if is_match else "❌ NO MATCH"
            self.result_var.set(f"Test Result: {result}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to test pattern: {str(e)}")

    def test_all_rules(self):
        """Test all rules against the test reference"""
        test_ref = self.test_ref_var.get().strip()

        if not test_ref:
            messagebox.showwarning("Warning", "Please enter a reference to test")
            return

        try:
            category_id = self.rules_engine.apply_rules(test_ref)

            if category_id:
                category = self.category_model.get_category(category_id)
                category_name = category['name'] if category else "Unknown"
                self.result_var.set(f"Would categorize as: {category_name}")
            else:
                self.result_var.set("No matching rule found")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to test rules: {str(e)}")

    def apply_rules_to_uncategorized(self):
        """Apply rules to uncategorized transactions"""
        try:
            # Get uncategorized transactions
            transactions = self.transaction_manager.get_transactions(category_id=None)

            if not transactions:
                messagebox.showinfo("Info", "No uncategorized transactions found")
                return

            updated_count = 0
            for transaction in transactions:
                reference = transaction.get('bank_reference', '')
                if reference:
                    category_id = self.rules_engine.apply_rules(reference)
                    if category_id:
                        self.transaction_manager.update_transaction_category(
                            transaction['id'], category_id)
                        updated_count += 1

            self.result_var.set(f"Updated {updated_count} transactions")
            messagebox.showinfo("Success", f"Applied rules to {updated_count} transactions")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply rules: {str(e)}")

    def apply_all_rules(self):
        """Apply rules to all transactions"""
        if not messagebox.askyesno("Confirm",
                                  "This will re-categorize ALL transactions. Continue?"):
            return

        try:
            transactions = self.transaction_manager.get_transactions()

            updated_count = 0
            for transaction in transactions:
                reference = transaction.get('bank_reference', '')
                if reference:
                    category_id = self.rules_engine.apply_rules(reference)
                    if category_id:
                        self.transaction_manager.update_transaction_category(
                            transaction['id'], category_id)
                        updated_count += 1

            self.result_var.set(f"Updated {updated_count} transactions")
            messagebox.showinfo("Success", f"Applied rules to {updated_count} transactions")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply rules: {str(e)}")

    def close_frame(self):
        """Close the rules frame"""
        if self.close_callback:
            self.close_callback()
        else:
            self.destroy()
