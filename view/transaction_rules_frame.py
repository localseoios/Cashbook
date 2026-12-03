import logging
logger = logging.getLogger(__name__)
import re
import tkinter as tk
from tkinter import messagebox, simpledialog
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.category import Category
from model.rules_engine import RulesEngine
from model.transaction import TransactionManager
from model.application_settings import SettingsManager
from view.mixins.context_menu_mixin import ContextMenuMixin
from utils.autocomplete_mixin import CategoryAutocompleteMixin


class TransactionRulesFrame(ContextMenuMixin, CategoryAutocompleteMixin, ttk.Frame):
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
                 font=("TkDefaultFont", 16, "bold")).pack(side="left")

        close_btn = ttk.Button(header_frame, text="Close", command=self.close_frame,
                              bootstyle=DANGER, width=10)
        close_btn.pack(side="right")
        
        # Main content
        content_frame = ttk.Frame(self)
        content_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        content_frame.grid_rowconfigure(0, weight=3)  # Give more weight to main content
        content_frame.grid_rowconfigure(1, weight=1)  # Less weight to bottom panel
        content_frame.grid_columnconfigure(0, weight=1)  # Left panel
        content_frame.grid_columnconfigure(1, weight=2)  # Right panel gets more space
        
        # Left panel - Rules list
        left_panel = ttk.Labelframe(content_frame, text="Existing Rules", padding=10)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        left_panel.grid_rowconfigure(1, weight=1)
        left_panel.grid_columnconfigure(0, weight=1)

        # Rules action buttons
        rules_actions = ttk.Frame(left_panel)
        rules_actions.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ttk.Button(rules_actions, text="New", command=self.new_rule,
                  bootstyle=SUCCESS, width=8).pack(side="left", padx=(0, 5))
        ttk.Button(rules_actions, text="Edit", command=self.edit_rule,
                  bootstyle=WARNING, width=8).pack(side="left", padx=(0, 5))
        ttk.Button(rules_actions, text="Delete", command=self.delete_rule,
                  bootstyle="danger-outline", width=8).pack(side="left", padx=(0, 5))
        
        # Rules list
        rules_frame = ttk.Frame(left_panel)
        rules_frame.grid(row=1, column=0, sticky="nsew")
        rules_frame.grid_rowconfigure(0, weight=1)
        rules_frame.grid_columnconfigure(0, weight=1)
        
        # Rules treeview
        columns = ("type", "name", "pattern", "category", "priority", "status", "effectiveness")
        self.rules_tree = ttk.Treeview(rules_frame, columns=columns, show="headings",
                                      style="Modern.Treeview")

        # Configure columns
        self.rules_tree.heading("type", text="Type", anchor="center")
        self.rules_tree.heading("name", text="Rule Name", anchor="w")
        self.rules_tree.heading("pattern", text="Pattern", anchor="w")
        self.rules_tree.heading("category", text="Category", anchor="w")
        self.rules_tree.heading("priority", text="Priority", anchor="center")
        self.rules_tree.heading("status", text="Status", anchor="center")
        self.rules_tree.heading("effectiveness", text="Effectiveness", anchor="center")

        self.rules_tree.column("type", width=60, anchor="center", stretch=False)
        self.rules_tree.column("name", width=140, anchor="w", stretch=True)
        self.rules_tree.column("pattern", width=180, anchor="w", stretch=True)
        self.rules_tree.column("category", width=110, anchor="w", stretch=False)
        self.rules_tree.column("priority", width=70, anchor="center", stretch=False)
        self.rules_tree.column("status", width=70, anchor="center", stretch=False)
        self.rules_tree.column("effectiveness", width=90, anchor="center", stretch=False)
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(rules_frame, orient="vertical", command=self.rules_tree.yview)
        self.rules_tree.configure(yscrollcommand=v_scrollbar.set)
        
        self.rules_tree.pack(side="left", fill="both", expand=True)
        v_scrollbar.pack(side="right", fill="y")

        # Alternating row colors
        self.rules_tree.tag_configure("oddrow", background="#f9f9f9")
        self.rules_tree.tag_configure("evenrow", background="#ffffff")

        # Bind selection and double-click
        self.rules_tree.bind("<<TreeviewSelect>>", self.on_rule_select)
        self.rules_tree.bind("<Double-1>", lambda e: self.edit_rule())

        # Add context menu
        self.create_context_menu()
        
        # Right panel - Rule editor
        right_panel = ttk.Labelframe(content_frame, text="Rule Editor", padding=10)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        right_panel.grid_columnconfigure(1, weight=1)
        # Configure rows to prevent button cutoff
        for i in range(7):
            right_panel.grid_rowconfigure(i, weight=0)
        
        # Rule form
        self.create_rule_form(right_panel)
        
        # Bottom panel - Test and Apply
        bottom_panel = ttk.Labelframe(content_frame, text="Test & Apply Rules", padding=10)
        bottom_panel.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        
        self.create_test_panel(bottom_panel)
    
    def create_rule_form(self, parent):
        """Create the rule editing form"""
        # Rule name
        ttk.Label(parent, text="Rule Name:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=5)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(parent, textvariable=self.name_var, width=30)
        name_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Pattern
        ttk.Label(parent, text="Reference Pattern:", font=("TkDefaultFont", 10, "bold")).grid(
            row=1, column=0, sticky="w", pady=5)
        self.pattern_var = tk.StringVar()
        pattern_entry = ttk.Entry(parent, textvariable=self.pattern_var, width=30)
        pattern_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Pattern help
        help_text = "Use * for wildcards (e.g., 'PAYPAL*' matches 'PAYPAL123', 'PAYPAL-STORE')"
        ttk.Label(parent, text=help_text, font=("TkDefaultFont", 8), foreground="gray").grid(
            row=2, column=1, sticky="w", padx=(10, 0))
        
        # Category
        ttk.Label(parent, text="Category:", font=("TkDefaultFont", 10, "bold")).grid(
            row=3, column=0, sticky="w", pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Entry(parent, textvariable=self.category_var, width=27)
        self.category_combo.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)
        self.category_combo.bind('<KeyRelease>', self._on_category_keypress)
        self.category_combo.bind('<FocusIn>', lambda event: self._show_category_choices())
        self.category_combo.bind('<FocusOut>', self._hide_category_choices_on_blur)
        self.category_combo.bind('<Down>', lambda event: self.autocomplete_arrow(event, self.category_combo, self.category_var))
        self.category_combo.bind('<Up>', lambda event: self.autocomplete_arrow(event, self.category_combo, self.category_var))
        self.category_combo.bind('<Return>', self._on_category_enter)
        self.category_combo.bind('<Escape>', lambda event: self.hide_autocomplete())

        # Priority
        ttk.Label(parent, text="Priority:", font=("TkDefaultFont", 10, "bold")).grid(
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
        
        self.save_btn = ttk.Button(button_frame, text="Save", command=self.save_rule,
                                  bootstyle=SUCCESS, state="disabled", width=10)
        self.save_btn.pack(side="left", padx=(0, 10))

        self.cancel_btn = ttk.Button(button_frame, text="Cancel", command=self.cancel_edit,
                                    bootstyle=SECONDARY, state="disabled", width=10)
        self.cancel_btn.pack(side="left")

        # Test button
        test_btn = ttk.Button(button_frame, text="Test Pattern", command=self.test_pattern,
                             bootstyle=INFO, width=12)
        test_btn.pack(side="right")
    
    def _on_category_keypress(self, event):
        self.autocomplete_keypress(event, self.category_combo, self._show_category_choices)

    def _show_category_choices(self):
        """Show matching categories while preserving the text being typed."""
        choices = list(getattr(self, 'category_map', {}))
        if not choices:
            self.hide_autocomplete()
            return
        query = self.category_var.get().strip()
        if query:
            matches = [name for name in choices if query.casefold() in name.casefold()]
            if matches:
                self.show_autocomplete(matches, self.category_combo, self.category_var)
            else:
                self.hide_autocomplete()
        else:
            self.show_autocomplete(choices, self.category_combo, self.category_var)

    def _on_category_enter(self, event):
        query = self.category_var.get().strip().casefold()
        choices = [name for name in self.category_map if query in name.casefold()]
        if not choices:
            self.hide_autocomplete()
            return "break"
        return self.autocomplete_enter(event, choices, self.category_combo, self.category_var)

    def _hide_category_choices_on_blur(self, event=None):
        def check_focus():
            focused = self._ac_focused_widget(self.category_combo)
            if focused not in (self.category_combo, self._ac_listbox):
                self.hide_autocomplete()

        self.after(100, check_focus)
        

    def create_test_panel(self, parent):
        """Create the test and apply panel"""
        # Test section
        test_frame = ttk.Frame(parent)
        test_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Label(test_frame, text="Test Reference:", font=("TkDefaultFont", 10, "bold")).pack(side="left")
        self.test_ref_var = tk.StringVar()
        test_entry = ttk.Entry(test_frame, textvariable=self.test_ref_var, width=30)
        test_entry.pack(side="left", padx=(10, 10))
        
        ttk.Button(test_frame, text="Test All Rules", command=self.test_all_rules,
                  bootstyle=INFO).pack(side="left", padx=(0, 10))

        # Apply section
        apply_frame = ttk.Frame(parent)
        apply_frame.pack(fill="x")

        ttk.Button(apply_frame, text="Apply to Uncategorized",
                  command=self.apply_rules_to_uncategorized, bootstyle=WARNING).pack(side="left")

        ttk.Button(apply_frame, text="Apply All Rules", command=self.apply_all_rules,
                  bootstyle=DANGER).pack(side="left", padx=(10, 0))
        
        # Results
        self.result_var = tk.StringVar()
        result_label = ttk.Label(apply_frame, textvariable=self.result_var, 
                                font=("TkDefaultFont", 10), foreground="blue")
        result_label.pack(side="right")
    
    def load_rules(self):
        """Load rules into the treeview. Effectiveness calculated in single pass."""
        # Clear existing items
        for item in self.rules_tree.get_children():
            self.rules_tree.delete(item)

        try:
            rules = self.rules_engine.get_all_rules()

            # Calculate effectiveness for ALL rules in a single pass
            usage_counts = self._calculate_all_rule_effectiveness(rules)

            for i, rule in enumerate(rules):
                # Get category name
                category_name = "Unknown"
                if rule['category_id']:
                    category = self.category_model.get_category(rule['category_id'])
                    if category:
                        category_name = category['name']

                # Determine rule type
                rule_type = "Auto" if rule['name'].startswith('Auto:') else "Manual"

                # Get pre-computed effectiveness
                matches = usage_counts.get(rule['id'], 0)
                effectiveness = f"{matches} matches" if matches > 0 else "0%"

                status = "Active" if rule.get('is_active', 1) else "Inactive"

                # Color coding for different rule types
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                tags = [str(rule['id']), row_tag]
                if rule['name'].startswith('Auto:'):
                    tags.append('auto_rule')
                else:
                    tags.append('manual_rule')

                self.rules_tree.insert("", "end", values=(
                    rule_type,
                    rule['name'],
                    rule['pattern'],
                    category_name,
                    rule['priority'],
                    status,
                    effectiveness
                ), tags=tuple(tags))

            # Configure tags for visual distinction (after row colors so they override)
            self.rules_tree.tag_configure('auto_rule', background='#e8f5e8')
            self.rules_tree.tag_configure('manual_rule', background='#f0f8ff')

            # Show/hide empty state
            if not self.rules_tree.get_children():
                if not hasattr(self, '_empty_label') or not self._empty_label:
                    self._empty_label = ttk.Label(
                        self.rules_tree.master,
                        text="No transaction rules",
                        font=("", 11),
                        foreground="gray"
                    )
                self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
            else:
                if hasattr(self, '_empty_label') and self._empty_label:
                    self._empty_label.place_forget()

        except Exception as e:
            logger.exception("Failed to load rules")

            messagebox.showerror("Error", "Could not load rules. Please try again.")

    def _calculate_all_rule_effectiveness(self, rules):
        """Calculate effectiveness for all rules in a single pass over transactions.
        Returns dict of {rule_id: match_count}."""
        usage = {rule['id']: 0 for rule in rules}
        try:
            transactions = self.transaction_manager.get_transactions()
            for transaction in transactions:
                description = transaction.get('description', '')
                if not description:
                    continue
                for rule in rules:
                    try:
                        if self.rules_engine.test_rule(
                            pattern=rule['pattern'],
                            description=description,
                            is_regex=rule['is_regex'],
                            is_case_sensitive=rule['is_case_sensitive']
                        ):
                            usage[rule['id']] += 1
                    except Exception:
                        pass
        except Exception:
            pass
        return usage
    
    def load_categories(self):
        """Load categories for the searchable rule editor field."""
        try:
            categories = self.category_model.get_all_categories()
            # Store category mapping
            self.category_map = {f"{cat['name']} ({cat['type']})": cat['id'] for cat in categories}
            
        except Exception as e:
            logger.exception("Failed to load categories")

            messagebox.showerror("Error", "Could not load categories. Please try again.")
    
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
        self.hide_autocomplete()
        self.load_rule_to_form(self.selected_rule_id)
        self.enable_form(True)

    def delete_rule(self):
        """Delete selected rule"""
        if not self.selected_rule_id:
            messagebox.showwarning("Warning", "Please select a rule to delete")
            return

        from model.application_settings import SettingsManager
        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this rule?"):
            try:
                self.rules_engine.delete_rule(self.selected_rule_id)
                self.load_rules()
                self.clear_form()
                self.result_var.set("Rule deleted successfully")
            except Exception as e:
                logger.exception("Failed to delete rule")

                messagebox.showerror("Error", "Could not delete rule. Please try again.")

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

            if self.regex_var.get():
                try:
                    re.compile(pattern)
                except re.error as exc:
                    messagebox.showerror("Error", f"Invalid regular expression: {exc}")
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
            logger.exception("Failed to save rule")

            messagebox.showerror("Error", "Could not save rule. Please try again.")

    def cancel_edit(self):
        """Cancel editing"""
        self.enable_form(False)
        self.clear_form()
        self.current_operation = None

    def clear_form(self):
        """Clear the form fields"""
        self.hide_autocomplete()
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
            logger.exception("Failed to load rule")

            messagebox.showerror("Error", "Could not load rule details. Please try again.")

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
            logger.exception("Failed to test patter")

            messagebox.showerror("Error", "Could not test pattern. Please try again.")

    def test_all_rules(self):
        """Test all rules against the test reference"""
        test_ref = self.test_ref_var.get().strip()

        if not test_ref:
            messagebox.showwarning("Warning", "Please enter a reference to test")
            return

        try:
            category_id = self.rules_engine.apply_rules("", test_ref)

            if category_id:
                category = self.category_model.get_category(category_id)
                category_name = category['name'] if category else "Unknown"
                self.result_var.set(f"Would categorize as: {category_name}")
            else:
                self.result_var.set("No matching rule found")

        except Exception as e:
            logger.exception("Failed to test rules")

            messagebox.showerror("Error", "Could not test rule. Please try again.")

    def apply_rules_to_uncategorized(self):
        """Apply rules to uncategorized transactions"""
        try:
            # Get uncategorized transactions
            transactions = [
                transaction for transaction in self.transaction_manager.get_transactions()
                if transaction.get('category_id') in (None, 0, 1)
            ]

            if not transactions:
                messagebox.showinfo("Info", "No uncategorized transactions found")
                return

            updated_count = 0
            for transaction in transactions:
                description = transaction.get('description', '')
                transaction_type = transaction.get('type', '')
                if description:
                    category_id = self.rules_engine.apply_rules(transaction_type, description)
                    if category_id:
                        self.transaction_manager.update_transaction_category(
                            transaction['id'], category_id)
                        updated_count += 1

            self.result_var.set(f"Updated {updated_count} transactions")
            messagebox.showinfo("Success", f"Applied rules to {updated_count} transactions")

        except Exception as e:
            logger.exception("Failed to apply rules")

            messagebox.showerror("Error", "Could not apply rule. Please try again.")

    def apply_all_rules(self):
        """Apply rules to all transactions"""
        if not messagebox.askyesno("Confirm",
                                  "This will re-categorize ALL transactions. Continue?"):
            return

        try:
            transactions = self.transaction_manager.get_transactions()

            updated_count = 0
            for transaction in transactions:
                description = transaction.get('description', '')
                transaction_type = transaction.get('type', '')
                if description:
                    category_id = self.rules_engine.apply_rules(transaction_type, description)
                    if category_id:
                        self.transaction_manager.update_transaction_category(
                            transaction['id'], category_id)
                        updated_count += 1

            self.result_var.set(f"Updated {updated_count} transactions")
            messagebox.showinfo("Success", f"Applied rules to {updated_count} transactions")

        except Exception as e:
            logger.exception("Failed to apply rules")

            messagebox.showerror("Error", "Could not apply rule. Please try again.")

    def create_context_menu(self):
        """Create context menu for rules"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Enable Rule", command=self.enable_selected_rule)
        self.context_menu.add_command(label="Disable Rule", command=self.disable_selected_rule)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Show Statistics", command=self.show_rule_statistics)
        self.context_menu.add_command(label="Test Rule", command=self.test_selected_rule)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Rule", command=self.delete_selected_rule)

        # Bind right-click
        self.rules_tree.bind("<Button-3>", lambda e: self.show_context_menu(e, self.rules_tree, self.context_menu))
        self.rules_tree.bind("<Shift-F10>", lambda e: self.show_context_menu_keyboard(e, self.rules_tree, self.context_menu))
        self.rules_tree.bind("<Menu>", lambda e: self.show_context_menu_keyboard(e, self.rules_tree, self.context_menu))

    def enable_selected_rule(self):
        """Enable selected rule"""
        self._set_rule_status(1)

    def disable_selected_rule(self):
        """Disable selected rule"""
        self._set_rule_status(0)

    def _set_rule_status(self, status):
        """Set rule status (1=active, 0=inactive)"""
        selection = self.rules_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a rule first")
            return

        try:
            item = selection[0]
            rule_id = int(self.rules_tree.item(item, "tags")[0])

            self._update_rule_status(rule_id, status)
            self.load_rules()

            status_text = "enabled" if status else "disabled"
            messagebox.showinfo("Success", f"Rule {status_text} successfully")

        except Exception as e:
            logger.exception("Failed to update rule status")

            messagebox.showerror("Error", "Could not update rule status. Please try again.")

    def _update_rule_status(self, rule_id, status):
        """Update rule status in database"""
        from utils.db_utils import get_db_connection

        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute(
                "UPDATE import_rules SET is_active = ? WHERE id = ?",
                (status, rule_id)
            )
            conn.commit()

    def show_rule_statistics(self):
        """Show detailed statistics for selected rule"""
        selection = self.rules_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a rule first")
            return

        try:
            item = selection[0]
            rule_id = int(self.rules_tree.item(item, "tags")[0])
            values = self.rules_tree.item(item, "values")

            rule_name = values[1]
            pattern = values[2]

            # Get detailed statistics
            stats = self._get_detailed_rule_statistics(rule_id, pattern)

            # Show statistics dialog
            self._show_statistics_dialog(rule_name, stats)

        except Exception as e:
            logger.exception("Failed to get rule statistics")

            messagebox.showerror("Error", "Could not retrieve rule statistics. Please try again.")

    def _get_detailed_rule_statistics(self, rule_id, pattern):
        """Get detailed statistics for a rule"""
        transactions = self.transaction_manager.get_transactions()

        stats = {
            'total_transactions': len(transactions),
            'matches': 0,
            'recent_matches': []
        }

        for transaction in transactions:
            description = transaction.get('description', '')

            # Test if this rule matches description
            is_match = self.rules_engine.test_rule(
                pattern=pattern,
                description=description,
                is_regex=False,
                is_case_sensitive=False
            )

            if is_match:
                stats['matches'] += 1
                if len(stats['recent_matches']) < 5:
                    stats['recent_matches'].append({
                        'date': transaction.get('date', ''),
                        'description': description[:50],
                        'amount': transaction.get('amount', 0)
                    })

        return stats

    def _show_statistics_dialog(self, rule_name, stats):
        """Show rule statistics in a dialog"""
        dialog = tk.Toplevel(self)
        dialog.title(f"Rule Statistics: {rule_name}")
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()

        def _close_stats():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_stats)
        dialog.bind("<Escape>", lambda e: _close_stats())

        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=f"Statistics for: {rule_name}",
                               font=("TkDefaultFont", 12, "bold"))
        title_label.pack(pady=(0, 20))

        # Statistics
        stats_frame = ttk.Labelframe(main_frame, text="Rule Performance", padding=15)
        stats_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(stats_frame, text=f"Total Transactions: {stats['total_transactions']}").pack(anchor="w")
        ttk.Label(stats_frame, text=f"Matching Transactions: {stats['matches']}").pack(anchor="w")

        if stats['total_transactions'] > 0:
            percentage = (stats['matches'] / stats['total_transactions']) * 100
            ttk.Label(stats_frame, text=f"Match Rate: {percentage:.1f}%").pack(anchor="w")

        # Recent matches
        if stats['recent_matches']:
            matches_frame = ttk.Labelframe(main_frame, text="Recent Matches", padding=15)
            matches_frame.pack(fill="both", expand=True)

            for match in stats['recent_matches']:
                match_text = f"{match['date']} - {match['description']} - ${match['amount']:.2f}"
                ttk.Label(matches_frame, text=match_text, font=("TkDefaultFont", 9)).pack(anchor="w")

        # Close button
        ttk.Button(main_frame, text="Close", command=_close_stats).pack(pady=(20, 0))

    def test_selected_rule(self):
        """Test selected rule with custom input"""
        selection = self.rules_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a rule first")
            return

        try:
            item = selection[0]
            values = self.rules_tree.item(item, "values")
            pattern = values[2]

            # Get test input from user
            test_input = simpledialog.askstring(
                "Test Rule",
                f"Enter text to test against pattern: {pattern}",
                parent=self
            )

            if test_input:
                # Test the pattern
                matches = self.rules_engine.test_rule(
                    pattern=pattern,
                    description=test_input,
                    is_regex=False,
                    is_case_sensitive=False
                )

                result = "✅ MATCHES" if matches else "❌ NO MATCH"
                messagebox.showinfo("Test Result", f"Pattern: {pattern}\nInput: {test_input}\n\nResult: {result}")

        except Exception as e:
            logger.exception("Failed to test rule")

            messagebox.showerror("Error", "Could not test rule. Please try again.")

    def delete_selected_rule(self):
        """Delete selected rule"""
        selection = self.rules_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a rule first")
            return

        try:
            item = selection[0]
            rule_id = int(self.rules_tree.item(item, "tags")[0])
            values = self.rules_tree.item(item, "values")
            rule_name = values[1]

            # Confirm deletion
            if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete the rule '{rule_name}'?"):
                self.rules_engine.delete_rule(rule_id)
                self.load_rules()
                messagebox.showinfo("Success", "Rule deleted successfully")

        except Exception as e:
            logger.exception("Failed to delete rule")

            messagebox.showerror("Error", "Could not delete rule. Please try again.")

    def close_frame(self):
        """Close the rules frame"""
        self.hide_autocomplete()
        if self.close_callback:
            self.close_callback()
        else:
            self.destroy()
