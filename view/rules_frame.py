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


class RulesFrame(ttk.Frame):
    """Frame for managing import rules"""

    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Import Rules - {company_name}"

        # Create models
        self.rules_engine = RulesEngine(self.db_path)
        self.transaction_manager = TransactionManager(self.db_path)
        self.category_model = Category(self.db_path)

        # Selected rule
        self.selected_rule_id = None

        # Create widgets
        self.create_widgets()

        # Load rules
        self.load_rules()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text="Import Rules Management", font=("TkDefaultFont", 16, "bold"))
        title_label.pack(side="left")

        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")

        # Split view: Rules list and rule editor
        paned_window = ttk.Panedwindow(main_frame, orient="horizontal")
        paned_window.pack(fill="both", expand=True, pady=(0, 20))

        # Rules list frame
        rules_list_frame = ttk.Frame(paned_window)
        paned_window.add(rules_list_frame, weight=1)

        # Rules list label
        ttk.Label(rules_list_frame, text="Rules", font=("TkDefaultFont", 12, "bold")).pack(fill="x", pady=5)

        # Rules list with scrollbar
        rules_tree_frame = ttk.Frame(rules_list_frame)
        rules_tree_frame.pack(fill="both", expand=True)

        columns = ("id", "name", "pattern", "category", "priority")
        self.rules_tree = ttk.Treeview(rules_tree_frame, columns=columns, show="headings", height=15, selectmode="browse")

        # Define headings
        self.rules_tree.heading("id", text="ID")
        self.rules_tree.heading("name", text="Name")
        self.rules_tree.heading("pattern", text="Pattern")
        self.rules_tree.heading("category", text="Category")
        self.rules_tree.heading("priority", text="Priority")

        # Define columns
        self.rules_tree.column("id", width=50, stretch=False)
        self.rules_tree.column("name", width=150)
        self.rules_tree.column("pattern", width=200)
        self.rules_tree.column("category", width=150)
        self.rules_tree.column("priority", width=80, anchor="center")

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(rules_tree_frame, orient="vertical", command=self.rules_tree.yview)
        scrollbar_x = ttk.Scrollbar(rules_tree_frame, orient="horizontal", command=self.rules_tree.xview)
        self.rules_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack scrollbars and treeview
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.rules_tree.pack(fill="both", expand=True)

        # Alternating row colors
        self.rules_tree.tag_configure("oddrow", background="#f9f9f9")
        self.rules_tree.tag_configure("evenrow", background="#ffffff")

        # Bind selection event
        self.rules_tree.bind("<<TreeviewSelect>>", self.on_rule_selected)

        # Buttons for rules list
        rules_buttons_frame = ttk.Frame(rules_list_frame)
        rules_buttons_frame.pack(fill="x", pady=5)

        add_button = ttk.Button(rules_buttons_frame, text="Add Rule", command=self.add_rule, bootstyle=SUCCESS)
        add_button.pack(side="left", padx=5)

        self.edit_button = ttk.Button(rules_buttons_frame, text="Edit Rule", command=self.edit_rule, state="disabled")
        self.edit_button.pack(side="left", padx=5)

        self.delete_button = ttk.Button(rules_buttons_frame, text="Delete Rule", command=self.delete_rule, bootstyle=DANGER, state="disabled")
        self.delete_button.pack(side="left", padx=5)

        # Rule editor frame
        self.rule_editor_frame = ttk.Labelframe(paned_window, text="Rule Editor", padding=10)
        paned_window.add(self.rule_editor_frame, weight=1)

        # Rule form
        form_frame = ttk.Frame(self.rule_editor_frame)
        form_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Rule name
        name_frame = ttk.Frame(form_frame)
        name_frame.pack(fill="x", pady=5)

        ttk.Label(name_frame, text="Rule Name:").pack(side="left", padx=5)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(name_frame, textvariable=self.name_var, width=30)
        name_entry.pack(side="left", padx=5, fill="x", expand=True)

        # Pattern
        pattern_frame = ttk.Frame(form_frame)
        pattern_frame.pack(fill="x", pady=5)

        ttk.Label(pattern_frame, text="Pattern:").pack(side="left", padx=5)
        self.pattern_var = tk.StringVar()
        pattern_entry = ttk.Entry(pattern_frame, textvariable=self.pattern_var, width=30)
        pattern_entry.pack(side="left", padx=5, fill="x", expand=True)

        # Category
        category_frame = ttk.Frame(form_frame)
        category_frame.pack(fill="x", pady=5)

        ttk.Label(category_frame, text="Category:").pack(side="left", padx=5)

        # Get categories
        categories = self.category_model.get_all_categories()
        category_names = [category["name"] for category in categories]
        self.category_map = {category["name"]: category["id"] for category in categories}

        self.category_var = tk.StringVar()
        category_combo = ttk.Combobox(category_frame, textvariable=self.category_var, values=category_names, width=30)
        category_combo.pack(side="left", padx=5)

        # Priority
        priority_frame = ttk.Frame(form_frame)
        priority_frame.pack(fill="x", pady=5)

        ttk.Label(priority_frame, text="Priority:").pack(side="left", padx=5)
        self.priority_var = tk.IntVar(value=0)
        priority_spin = ttk.Spinbox(priority_frame, from_=0, to=100, textvariable=self.priority_var, width=5)
        priority_spin.pack(side="left", padx=5)

        ttk.Label(priority_frame, text="(Higher values are processed first)").pack(side="left", padx=5)

        # Options
        options_frame = ttk.Frame(form_frame)
        options_frame.pack(fill="x", pady=5)

        self.regex_var = tk.BooleanVar(value=False)
        regex_check = ttk.Checkbutton(options_frame, text="Use Regular Expression", variable=self.regex_var)
        regex_check.pack(side="left", padx=5)

        self.case_var = tk.BooleanVar(value=False)
        case_check = ttk.Checkbutton(options_frame, text="Case Sensitive", variable=self.case_var)
        case_check.pack(side="left", padx=5)

        # Test section
        test_frame = ttk.Labelframe(form_frame, text="Test Rule", padding=10)
        test_frame.pack(fill="x", pady=10)

        # Test input
        test_input_frame = ttk.Frame(test_frame)
        test_input_frame.pack(fill="x", pady=5)

        ttk.Label(test_input_frame, text="Test Description:").pack(side="left", padx=5)
        self.test_var = tk.StringVar()
        test_entry = ttk.Entry(test_input_frame, textvariable=self.test_var, width=40)
        test_entry.pack(side="left", padx=5, fill="x", expand=True)

        test_button = ttk.Button(test_input_frame, text="Test", command=self.test_rule)
        test_button.pack(side="left", padx=5)

        # Test result
        result_frame = ttk.Frame(test_frame)
        result_frame.pack(fill="x", pady=5)

        ttk.Label(result_frame, text="Result:").pack(side="left", padx=5)
        self.result_var = tk.StringVar(value="Not tested")
        result_label = ttk.Label(result_frame, textvariable=self.result_var, foreground="blue")
        result_label.pack(side="left", padx=5)

        # Form buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill="x", pady=10)

        self.save_button = ttk.Button(button_frame, text="Save Rule", command=self.save_rule, bootstyle=SUCCESS)
        self.save_button.pack(side="right", padx=5)

        self.cancel_button = ttk.Button(button_frame, text="Cancel", command=self.cancel_edit)
        self.cancel_button.pack(side="right", padx=5)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(10, 0))

        # Disable form initially
        self.enable_form(False)

    def load_rules(self):
        """Load rules into the treeview"""
        # Clear existing items
        for item in self.rules_tree.get_children():
            self.rules_tree.delete(item)

        try:
            # Get all rules
            rules = self.rules_engine.get_all_rules()

            # Add to treeview
            for i, rule in enumerate(rules):
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.rules_tree.insert(
                    "", "end",
                    values=(
                        rule["id"],
                        rule["name"],
                        rule["pattern"],
                        rule.get("category_name", "None"),
                        rule["priority"]
                    ),
                    tags=(row_tag,)
                )

            # Update status
            self.status_var.set(f"Loaded {len(rules)} rules")

            # Show/hide empty state
            if not self.rules_tree.get_children():
                if not hasattr(self, '_empty_label') or not self._empty_label:
                    self._empty_label = ttk.Label(
                        self.rules_tree.master,
                        text="No rules defined",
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
            self.status_var.set("Error loading rules")

    def on_rule_selected(self, event):
        """Handle rule selection"""
        selected = self.rules_tree.selection()
        if not selected:
            self.selected_rule_id = None
            self.edit_button.configure(state="disabled")
            self.delete_button.configure(state="disabled")
            return

        # Get selected rule ID
        rule_id = self.rules_tree.item(selected[0], "values")[0]
        self.selected_rule_id = rule_id

        # Enable buttons
        self.edit_button.configure(state="normal")
        self.delete_button.configure(state="normal")

    def add_rule(self):
        """Add a new rule"""
        # Clear form
        self.name_var.set("")
        self.pattern_var.set("")
        self.category_var.set("")
        self.priority_var.set(0)
        self.regex_var.set(False)
        self.case_var.set(False)
        self.test_var.set("")
        self.result_var.set("Not tested")

        # Enable form
        self.enable_form(True)

        # Clear selected rule
        self.selected_rule_id = None

        # Update status
        self.status_var.set("Adding new rule")

    def edit_rule(self):
        """Edit the selected rule"""
        if not self.selected_rule_id:
            return

        try:
            # Get rule
            rule = self.rules_engine.get_rule(self.selected_rule_id)
            if not rule:
                messagebox.showerror("Error", "Rule not found")
                return

            # Populate form
            self.name_var.set(rule["name"])
            self.pattern_var.set(rule["pattern"])

            # Set category
            if rule["category_id"]:
                for name, category_id in self.category_map.items():
                    if category_id == rule["category_id"]:
                        self.category_var.set(name)
                        break
            else:
                self.category_var.set("")

            self.priority_var.set(rule["priority"])
            self.regex_var.set(rule["is_regex"] == 1)
            self.case_var.set(rule["is_case_sensitive"] == 1)

            # Enable form
            self.enable_form(True)

            # Update status
            self.status_var.set(f"Editing rule {rule['name']}")

        except Exception as e:
            logger.exception("Failed to load rule")

            messagebox.showerror("Error", "Could not load rule details. Please try again.")
            self.status_var.set("Error loading rule")

    def delete_rule(self):
        """Delete the selected rule"""
        if not self.selected_rule_id:
            return

        # Confirm deletion
        from model.application_settings import SettingsManager
        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm", "Are you sure you want to delete this rule?"):
            return

        try:
            # Delete rule
            self.rules_engine.delete_rule(self.selected_rule_id)

            # Reload rules
            self.load_rules()

            # Clear selection
            self.selected_rule_id = None
            self.edit_button.configure(state="disabled")
            self.delete_button.configure(state="disabled")

            # Update status
            self.status_var.set("Rule deleted")

        except Exception as e:
            logger.exception("Failed to delete rule")

            messagebox.showerror("Error", "Could not delete rule. Please try again.")
            self.status_var.set("Error deleting rule")

    def save_rule(self):
        """Save the current rule"""
        # Get form values
        name = self.name_var.get().strip()
        pattern = self.pattern_var.get().strip()
        category_name = self.category_var.get()
        category_id = self.category_map.get(category_name)
        priority = self.priority_var.get()
        is_regex = self.regex_var.get()
        is_case_sensitive = self.case_var.get()

        # Validate required fields
        if not name:
            messagebox.showerror("Error", "Rule name is required")
            return

        if not pattern:
            messagebox.showerror("Error", "Pattern is required")
            return

        try:
            # Test regex pattern
            if is_regex:
                try:
                    re.compile(pattern)
                except re.error:
                    messagebox.showerror("Error", "Invalid regular expression pattern")
                    return

            # Save rule
            if self.selected_rule_id:
                # Update existing rule
                self.rules_engine.update_rule(
                    self.selected_rule_id, name, pattern, category_id,
                    is_regex, is_case_sensitive, priority
                )
                success_message = "Rule updated successfully"
            else:
                # Add new rule
                self.rules_engine.add_rule(
                    name, pattern, category_id,
                    is_regex, is_case_sensitive, priority
                )
                success_message = "Rule added successfully"

            # Reload rules
            self.load_rules()

            # Disable form
            self.enable_form(False)

            # Update status
            self.status_var.set(success_message)

            # Show success message
            messagebox.showinfo("Success", success_message)

        except Exception as e:
            logger.exception("Failed to save rule")

            messagebox.showerror("Error", "Could not save rule. Please try again.")
            self.status_var.set("Error saving rule")

    def cancel_edit(self):
        """Cancel the current edit"""
        # Disable form
        self.enable_form(False)

        # Clear selection
        self.selected_rule_id = None
        self.edit_button.configure(state="disabled")
        self.delete_button.configure(state="disabled")

        # Update status
        self.status_var.set("Edit cancelled")

    def test_rule(self):
        """Test the current rule against the test description"""
        # Get form values
        pattern = self.pattern_var.get().strip()
        test_description = self.test_var.get().strip()
        is_regex = self.regex_var.get()
        is_case_sensitive = self.case_var.get()

        # Validate required fields
        if not pattern:
            messagebox.showerror("Error", "Pattern is required")
            return

        if not test_description:
            messagebox.showerror("Error", "Test description is required")
            return

        try:
            # Test regex pattern
            if is_regex:
                try:
                    re.compile(pattern)
                except re.error:
                    messagebox.showerror("Error", "Invalid regular expression pattern")
                    return

            # Test rule
            result = self.rules_engine.test_rule(pattern, test_description, is_regex, is_case_sensitive)

            # Update result
            if result:
                self.result_var.set("Match")
                self.status_var.set("Rule matches the test description")
            else:
                self.result_var.set("No Match")
                self.status_var.set("Rule does not match the test description")

        except Exception as e:
            logger.exception("Failed to test rule")

            messagebox.showerror("Error", "Could not test rule. Please try again.")
            self.status_var.set("Error testing rule")

    def enable_form(self, enabled):
        """Enable or disable the rule form"""
        state = "normal" if enabled else "disabled"

        # Enable/disable form fields
        for widget in self.rule_editor_frame.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, (ttk.Entry, ttk.Combobox, ttk.Spinbox, ttk.Checkbutton)):
                        child.configure(state=state)
            elif isinstance(widget, ttk.Labelframe):
                for frame in widget.winfo_children():
                    if isinstance(frame, ttk.Frame):
                        for child in frame.winfo_children():
                            if isinstance(child, (ttk.Entry, ttk.Combobox, ttk.Spinbox, ttk.Checkbutton)):
                                child.configure(state=state)

        # Enable/disable form buttons
        self.save_button.configure(state=state)
        self.cancel_button.configure(state=state)
