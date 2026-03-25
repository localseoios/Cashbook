import logging
import tkinter as tk
from tkinter import messagebox, simpledialog
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

logger = logging.getLogger(__name__)

from model.category import Category
from model.rules_engine import RulesEngine
from view.mixins.treeview_helpers import create_treeview
from model.transaction import TransactionManager
from utils.db_utils import get_db_connection
from view.mixins.context_menu_mixin import ContextMenuMixin


class SimpleRulesFrame(ContextMenuMixin, ttk.Frame):
    """
    Simplified rule management frame for non-technical users.
    Focuses on easy understanding and basic operations.
    """
    
    def __init__(self, parent, db_path, user_role="admin", close_callback=None):
        super().__init__(parent)
        self.db_path = db_path
        self.user_role = user_role
        self.close_callback = close_callback
        self.title = "Smart Rules - Easy Management"
        
        # Initialize models
        self.rules_engine = RulesEngine(db_path)
        self.category_model = Category(db_path)
        self.transaction_manager = TransactionManager(db_path)
        
        # Variables
        self.selected_rule_id = None
        
        # Create UI
        self.create_widgets()
        self.load_rules()
        self.load_categories()

        # Configure minimum size
        self.update_idletasks()
        self.configure(width=900, height=600)
    
    def create_widgets(self):
        """Create the simplified interface"""
        # Main container
        main_container = ttk.Frame(self, padding=20)
        main_container.pack(fill="both", expand=True)
        
        # Header
        self.create_header(main_container)
        
        # Content area
        content_frame = ttk.Frame(main_container)
        content_frame.pack(fill="both", expand=True, pady=(20, 0))
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_rowconfigure(1, weight=1)
        
        # Info panel
        self.create_info_panel(content_frame)
        
        # Rules list
        self.create_rules_list(content_frame)
        
        # Action buttons
        self.create_action_buttons(content_frame)
        
        # Bottom panel
        self.create_bottom_panel(main_container)
    
    def create_header(self, parent):
        """Create header section"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # Title
        title_label = ttk.Label(
            header_frame, 
            text="Smart Rules Manager",
            font=("TkDefaultFont", 18, "bold")
        )
        title_label.pack(side="left")
        
        # Help button
        help_btn = ttk.Button(
            header_frame, 
            text="Help",
            command=self.show_help,
            bootstyle=INFO
        )
        help_btn.pack(side="right")
    
    def create_info_panel(self, parent):
        """Create information panel"""
        info_frame = ttk.Labelframe(parent, text="What are Smart Rules?", padding=15)
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        info_text = (
            "Smart Rules automatically categorize your transactions based on patterns. "
            "For example, a rule can categorize all transactions containing 'VILLA FONTAINE' as 'Travel'. "
            "Rules marked 'Auto' are created automatically, rules marked 'Manual' are created manually."
        )
        
        info_label = ttk.Label(
            info_frame, 
            text=info_text, 
            wraplength=800,
            font=("TkDefaultFont", 10)
        )
        info_label.pack()
    
    def create_rules_list(self, parent):
        """Create simplified rules list"""
        rules_frame = ttk.Labelframe(parent, text="Your Smart Rules", padding=15)
        rules_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 15))
        rules_frame.grid_columnconfigure(0, weight=1)
        rules_frame.grid_rowconfigure(0, weight=1)
        
        # Rules treeview with simplified columns
        self.rules_tree, rules_tree_frame = create_treeview(
            rules_frame,
            columns={
                "status":   {"heading": "Active",            "width": 60,  "anchor": "center", "stretch": False},
                "type":     {"heading": "Type",              "width": 50,  "anchor": "center", "stretch": False},
                "name":     {"heading": "Rule Name",         "width": 180, "anchor": "w",      "stretch": True},
                "pattern":  {"heading": "Looks For",         "width": 200, "anchor": "w",      "stretch": True},
                "category": {"heading": "Assigns Category",  "width": 150, "anchor": "w",      "stretch": False},
                "matches":  {"heading": "Used",              "width": 80,  "anchor": "center", "stretch": False},
            },
            height=12,
            layout="grid",
            scrollbars="y",
        )
        rules_tree_frame.grid(row=0, column=0, sticky="nsew")

        # Alternating row colors
        self.rules_tree.tag_configure("oddrow", background="#f9f9f9")
        self.rules_tree.tag_configure("evenrow", background="#ffffff")

        # Bind events
        self.rules_tree.bind("<<TreeviewSelect>>", self.on_rule_select)
        self.rules_tree.bind("<Double-1>", lambda e: self.edit_selected_rule())
        self.rules_tree.bind("<Button-3>", lambda e: self.show_context_menu(e, self.rules_tree, self.context_menu))
        self.rules_tree.bind("<Shift-F10>", lambda e: self.show_context_menu_keyboard(e, self.rules_tree, self.context_menu))
        self.rules_tree.bind("<Menu>", lambda e: self.show_context_menu_keyboard(e, self.rules_tree, self.context_menu))
        
        # Create context menu
        self.create_context_menu()
    
    def create_action_buttons(self, parent):
        """Create action buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=2, column=0, sticky="ew", pady=(0, 15))
        
        # Left side - Rule actions
        left_buttons = ttk.Frame(button_frame)
        left_buttons.pack(side="left")
        
        ttk.Button(
            left_buttons, 
            text="Create New Rule",
            command=self.create_new_rule,
            bootstyle=SUCCESS
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            left_buttons, 
            text="Edit Selected",
            command=self.edit_selected_rule,
            bootstyle=PRIMARY
        ).pack(side="left", padx=(0, 10))
        
        ttk.Button(
            left_buttons, 
            text="Delete Selected",
            command=self.delete_selected_rule,
            bootstyle=DANGER
        ).pack(side="left", padx=(0, 10))
        
        # Right side - Apply actions
        right_buttons = ttk.Frame(button_frame)
        right_buttons.pack(side="right")
        
        ttk.Button(
            right_buttons, 
            text="Apply All Rules",
            command=self.apply_all_rules,
            bootstyle=WARNING
        ).pack(side="left", padx=(10, 0))
    
    def create_bottom_panel(self, parent):
        """Create bottom panel with statistics"""
        bottom_frame = ttk.Labelframe(parent, text="Statistics", padding=15)
        bottom_frame.pack(fill="x", pady=(20, 0))
        
        # Statistics labels
        stats_frame = ttk.Frame(bottom_frame)
        stats_frame.pack(fill="x")
        
        self.stats_label = ttk.Label(
            stats_frame, 
            text="Loading statistics...", 
            font=("TkDefaultFont", 10)
        )
        self.stats_label.pack(side="left")
        
        # Refresh button
        ttk.Button(
            stats_frame, 
            text="Refresh",
            command=self.refresh_all,
            bootstyle=SECONDARY
        ).pack(side="right")
    
    def create_context_menu(self):
        """Create right-click context menu"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Enable Rule", command=self.enable_selected_rule)
        self.context_menu.add_command(label="Disable Rule", command=self.disable_selected_rule)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Edit Rule", command=self.edit_selected_rule)
        self.context_menu.add_command(label="View Statistics", command=self.show_rule_statistics)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Rule", command=self.delete_selected_rule)
    
    def load_rules(self):
        """Load rules with simplified display. Usage counts calculated in single pass."""
        # Clear existing items
        for item in self.rules_tree.get_children():
            self.rules_tree.delete(item)

        try:
            rules = self.rules_engine.get_all_rules()

            # Calculate usage for ALL rules in a single pass over transactions
            usage_counts = self._calculate_all_rule_usage(rules)

            for i, rule in enumerate(rules):
                # Get category name
                category_name = "Unknown"
                if rule['category_id']:
                    category = self.category_model.get_category(rule['category_id'])
                    if category:
                        category_name = category['name']

                # Determine rule type and status
                rule_type = "Auto" if rule['name'].startswith('Auto:') else "Manual"
                status = "Yes" if rule.get('is_active', 1) else "No"

                # Get pre-computed usage
                match_count = usage_counts.get(rule['id'], 0)
                matches = f"{match_count} times" if match_count > 0 else "Not used"

                # Simplify rule name for display
                display_name = rule['name']
                if display_name.startswith('Auto:'):
                    display_name = display_name[5:].strip()  # Remove "Auto:" prefix

                # Color coding
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                tags = [str(rule['id']), row_tag]
                if rule['name'].startswith('Auto:'):
                    tags.append('auto_rule')
                else:
                    tags.append('manual_rule')

                if not rule.get('is_active', 1):
                    tags.append('disabled_rule')

                self.rules_tree.insert("", "end", values=(
                    status,
                    rule_type,
                    display_name,
                    rule['pattern'],
                    category_name,
                    matches
                ), tags=tuple(tags))

            # Configure visual styling (after row colors so they override)
            self.rules_tree.tag_configure('auto_rule', background='#e8f5e8')
            self.rules_tree.tag_configure('manual_rule', background='#f0f8ff')
            self.rules_tree.tag_configure('disabled_rule', foreground='gray')

            # Update statistics
            self.update_statistics()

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

    def _calculate_all_rule_usage(self, rules):
        """Calculate usage for all rules in a single pass over transactions.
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
                    except Exception as e:
                        logger.debug(f"Suppressed: {e}")
        except Exception as e:
            logger.debug(f"Suppressed: {e}")
        return usage

    def load_categories(self):
        """Load categories for dropdowns"""
        try:
            categories = self.category_model.get_all_categories()
            self.categories = {cat['name']: cat['id'] for cat in categories}
        except Exception as e:
            logger.error(f"Error loading categories: {e}")
            self.categories = {}

    def on_rule_select(self, event=None):
        """Handle rule selection"""
        selection = self.rules_tree.selection()
        if selection:
            item = selection[0]
            rule_id = self.rules_tree.item(item, "tags")[0]
            self.selected_rule_id = int(rule_id)

    def toggle_rule_status(self, event=None):
        """Toggle rule on/off with double-click"""
        selection = self.rules_tree.selection()
        if not selection:
            return

        try:
            item = selection[0]
            rule_id = int(self.rules_tree.item(item, "tags")[0])
            values = self.rules_tree.item(item, "values")
            current_status = values[0]  # Status column

            # Toggle status
            new_status = 0 if current_status == "Yes" else 1
            self._update_rule_status(rule_id, new_status)
            self.load_rules()

            status_text = "enabled" if new_status else "disabled"
            messagebox.showinfo("Success", f"Rule {status_text} successfully!")

        except Exception as e:
            logger.exception("Failed to toggle rule")

            messagebox.showerror("Error", "Could not toggle rule status. Please try again.")

    def enable_selected_rule(self):
        """Enable selected rule"""
        self._set_rule_status(1)

    def disable_selected_rule(self):
        """Disable selected rule"""
        self._set_rule_status(0)

    def _set_rule_status(self, status):
        """Set rule status"""
        if not self.selected_rule_id:
            messagebox.showwarning("No Selection", "Please select a rule first")
            return

        try:
            self._update_rule_status(self.selected_rule_id, status)
            self.load_rules()

            status_text = "enabled" if status else "disabled"
            messagebox.showinfo("Success", f"Rule {status_text} successfully!")

        except Exception as e:
            logger.exception("Failed to update rule")

            messagebox.showerror("Error", "Could not update. Please try again.")

    def _update_rule_status(self, rule_id, status):
        """Update rule status in database"""
        with get_db_connection(self.db_path) as (conn, cursor):
            cursor.execute("UPDATE import_rules SET is_active = ? WHERE id = ?", (status, rule_id))
            conn.commit()

    def create_new_rule(self):
        """Create a new rule with simple dialog"""
        dialog = SimpleRuleDialog(self, "Create New Rule", self.categories)
        result = dialog.show()

        if result:
            try:
                self.rules_engine.add_rule(
                    name=result['name'],
                    pattern=result['pattern'],
                    category_id=result['category_id'],
                    is_regex=False,
                    is_case_sensitive=False,
                    priority=5
                )
                self.load_rules()
                messagebox.showinfo("Success", "Rule created successfully!")
            except Exception as e:
                logger.exception("Failed to create rule")

                messagebox.showerror("Error", "Could not create rule. Please try again.")

    def edit_selected_rule(self):
        """Edit selected rule"""
        if not self.selected_rule_id:
            messagebox.showwarning("No Selection", "Please select a rule to edit")
            return

        try:
            # Get current rule data
            rules = self.rules_engine.get_all_rules()
            current_rule = next((r for r in rules if r['id'] == self.selected_rule_id), None)

            if not current_rule:
                messagebox.showerror("Error", "Rule not found")
                return

            dialog = SimpleRuleDialog(self, "Edit Rule", self.categories, current_rule)
            result = dialog.show()

            if result:
                self.rules_engine.update_rule(
                    rule_id=self.selected_rule_id,
                    name=result['name'],
                    pattern=result['pattern'],
                    category_id=result['category_id'],
                    is_regex=False,
                    is_case_sensitive=False,
                    priority=current_rule.get('priority', 5)
                )
                self.load_rules()
                messagebox.showinfo("Success", "Rule updated successfully!")

        except Exception as e:
            logger.exception("Failed to edit rule")

            messagebox.showerror("Error", "Could not edit rule. Please try again.")

    def delete_selected_rule(self):
        """Delete selected rule"""
        if not self.selected_rule_id:
            messagebox.showwarning("No Selection", "Please select a rule to delete")
            return

        try:
            selection = self.rules_tree.selection()
            if selection:
                values = self.rules_tree.item(selection[0], "values")
                rule_name = values[2]  # Rule name column

                from model.application_settings import SettingsManager
                if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete the rule '{rule_name}'?"):
                    self.rules_engine.delete_rule(self.selected_rule_id)
                    self.load_rules()
                    messagebox.showinfo("Success", "Rule deleted successfully!")

        except Exception as e:
            logger.exception("Failed to delete rule")

            messagebox.showerror("Error", "Could not delete rule. Please try again.")

    def show_rule_statistics(self):
        """Show statistics for selected rule"""
        if not self.selected_rule_id:
            messagebox.showwarning("No Selection", "Please select a rule first")
            return

        try:
            selection = self.rules_tree.selection()
            if selection:
                values = self.rules_tree.item(selection[0], "values")
                rule_name = values[2]
                pattern = values[3]
                usage = values[5]

                stats_text = f"Rule: {rule_name}\n"
                stats_text += f"Pattern: {pattern}\n"
                stats_text += f"Usage: {usage}\n\n"
                stats_text += "This rule automatically categorizes transactions that match the pattern."

                messagebox.showinfo("Rule Statistics", stats_text)

        except Exception as e:
            logger.exception("Failed to show statistics")

            messagebox.showerror("Error", "Could not show statistics. Please try again.")

    def apply_all_rules(self):
        """Apply all rules to uncategorized transactions"""
        if not messagebox.askyesno("Apply Rules",
                                  "This will apply all active rules to uncategorized transactions. Continue?"):
            return

        try:
            transactions = self.transaction_manager.get_transactions()
            uncategorized = [t for t in transactions if not t.get('category_id')]

            if not uncategorized:
                messagebox.showinfo("Apply Rules", "No uncategorized transactions found.")
                return

            updated_count = 0
            for transaction in uncategorized:
                description = transaction.get('description', '')
                transaction_type = transaction.get('type', '')

                category_id = self.rules_engine.apply_rules(transaction_type, description)
                if category_id:
                    self.transaction_manager.update_transaction_category(transaction['id'], category_id)
                    updated_count += 1

            messagebox.showinfo("Success", f"Applied rules to {updated_count} transactions!")
            self.load_rules()  # Refresh to update usage counts

        except Exception as e:
            logger.exception("Failed to apply rules")

            messagebox.showerror("Error", "Could not apply rule. Please try again.")

    def update_statistics(self):
        """Update statistics display"""
        try:
            rules = self.rules_engine.get_all_rules()
            transactions = self.transaction_manager.get_transactions()

            total_rules = len(rules)
            active_rules = len([r for r in rules if r.get('is_active', 1)])
            auto_rules = len([r for r in rules if r['name'].startswith('Auto:')])

            total_transactions = len(transactions)
            categorized = len([t for t in transactions if t.get('category_id')])

            stats_text = f"{total_rules} total rules ({active_rules} active, {auto_rules} automatic) | "
            stats_text += f"{categorized}/{total_transactions} transactions categorized"

            if total_transactions > 0:
                percentage = (categorized / total_transactions) * 100
                stats_text += f" ({percentage:.1f}%)"

            self.stats_label.config(text=stats_text)

        except Exception as e:
            self.stats_label.config(text="Error loading statistics")

    def refresh_all(self):
        """Refresh all data"""
        self.load_rules()
        self.load_categories()

    def show_help(self):
        """Show help dialog"""
        help_text = """Smart Rules Help

WHAT ARE SMART RULES?
Smart Rules automatically categorize your transactions based on patterns you define.

HOW TO USE:
• Double-click a rule to edit it
• Right-click for more options
• Green background = Automatic rules
• Blue background = Manual rules

CREATING RULES:
1. Click "Create New Rule"
2. Enter a name (e.g., "Hotel Expenses")
3. Enter what to look for (e.g., "VILLA FONTAINE")
4. Choose the category to assign

EXAMPLES:
• Pattern "VILLA FONTAINE" → Category "Travel"
• Pattern "AUTO ADVANCE" → Category "Transportation"
• Pattern "POS" → Category "General Expenses"

The system will automatically find transactions containing these patterns and categorize them!"""

        messagebox.showinfo("Smart Rules Help", help_text)

    def close_frame(self):
        """Close the frame"""
        if self.close_callback:
            self.close_callback()
        else:
            self.destroy()


class SimpleRuleDialog:
    """Simple dialog for creating/editing rules"""

    def __init__(self, parent, title, categories, existing_rule=None):
        self.parent = parent
        self.title = title
        self.categories = categories
        self.existing_rule = existing_rule
        self.result = None

    def show(self):
        """Show the dialog and return result"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(self.title)
        self.dialog.geometry("500x400")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        self.dialog.protocol("WM_DELETE_WINDOW", self.cancel)
        self.dialog.bind("<Escape>", lambda e: self.cancel())

        # Center dialog on parent window
        self.dialog.update_idletasks()
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_w = self.parent.winfo_width()
        parent_h = self.parent.winfo_height()
        dialog_w = self.dialog.winfo_width()
        dialog_h = self.dialog.winfo_height()
        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2
        self.dialog.geometry(f"+{x}+{y}")

        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text=self.title, font=("TkDefaultFont", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Form
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill="x", pady=(0, 20))

        # Rule name
        ttk.Label(form_frame, text="Rule Name:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=self.name_var, width=50)
        name_entry.pack(fill="x", pady=(5, 15))

        # Pattern
        ttk.Label(form_frame, text="Look for this text in transactions:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.pattern_var = tk.StringVar()
        pattern_entry = ttk.Entry(form_frame, textvariable=self.pattern_var, width=50)
        pattern_entry.pack(fill="x", pady=(5, 15))

        # Category
        ttk.Label(form_frame, text="Assign to this category:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.category_var = tk.StringVar()
        category_combo = ttk.Combobox(form_frame, textvariable=self.category_var,
                                     values=list(self.categories.keys()), state="readonly")
        category_combo.pack(fill="x", pady=(5, 15))

        # Example
        example_frame = ttk.Labelframe(form_frame, text="Example", padding=10)
        example_frame.pack(fill="x", pady=(10, 0))

        example_text = ("Example: If you enter 'VILLA FONTAINE' as the pattern, "
                       "all transactions containing 'VILLA FONTAINE KOBE', 'VILLA FONTAINE TOKYO', etc. "
                       "will be automatically categorized.")

        ttk.Label(example_frame, text=example_text, wraplength=450, font=("TkDefaultFont", 9)).pack()

        # Fill existing data if editing
        if self.existing_rule:
            self.name_var.set(self.existing_rule['name'])
            self.pattern_var.set(self.existing_rule['pattern'])

            # Find category name
            for cat_name, cat_id in self.categories.items():
                if cat_id == self.existing_rule['category_id']:
                    self.category_var.set(cat_name)
                    break

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        self.save_btn = ttk.Button(button_frame, text="Save", command=self.save, bootstyle=SUCCESS, width=10)
        self.save_btn.pack(side="right", padx=5, pady=5)
        ttk.Button(button_frame, text="Cancel", command=self.cancel, width=10).pack(side="right", padx=5, pady=5)

        # Focus on name entry
        name_entry.focus_set()

        # Wait for dialog
        self.dialog.wait_window()
        return self.result

    def save(self):
        """Save the rule"""
        self.save_btn.config(state="disabled")
        name = self.name_var.get().strip()
        pattern = self.pattern_var.get().strip()
        category_name = self.category_var.get()

        if not name or not pattern or not category_name:
            messagebox.showerror("Error", "Please fill in all fields")
            self.save_btn.config(state="normal")
            return

        category_id = self.categories.get(category_name)
        if not category_id:
            messagebox.showerror("Error", "Please select a valid category")
            self.save_btn.config(state="normal")
            return

        self.result = {
            'name': name,
            'pattern': pattern,
            'category_id': category_id
        }

        self.parent.focus_set()
        self.dialog.destroy()

    def cancel(self):
        """Cancel the dialog"""
        self.result = None
        self.parent.focus_set()
        self.dialog.destroy()
