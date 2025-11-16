"""
Custom Report Builder Interface for Cashbook Application
Provides drag-and-drop report builder with custom criteria, grouping, and sorting
"""
import tkinter as tk
from tkinter import ttk as tkinter_ttk, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip
import json
from typing import Dict, List, Any, Optional
from datetime import datetime


class ReportField:
    """Represents a field that can be used in reports"""
    
    def __init__(self, name: str, display_name: str, field_type: str, 
                 table: str = None, aggregatable: bool = True):
        self.name = name
        self.display_name = display_name
        self.field_type = field_type  # 'text', 'number', 'date', 'boolean'
        self.table = table
        self.aggregatable = aggregatable
    
    def to_dict(self):
        return {
            'name': self.name,
            'display_name': self.display_name,
            'field_type': self.field_type,
            'table': self.table,
            'aggregatable': self.aggregatable
        }


class ReportCriteria:
    """Represents a filter criteria for reports"""
    
    def __init__(self, field: ReportField, operator: str, value: Any):
        self.field = field
        self.operator = operator  # '=', '!=', '>', '<', '>=', '<=', 'LIKE', 'IN', 'BETWEEN'
        self.value = value
    
    def to_dict(self):
        return {
            'field': self.field.to_dict(),
            'operator': self.operator,
            'value': self.value
        }


class CustomReportBuilder(ttk.Toplevel):
    """Custom report builder with drag-and-drop interface"""
    
    def __init__(self, parent, db_path: str, on_report_created: callable = None):
        super().__init__(parent)
        self.db_path = db_path
        self.on_report_created = on_report_created
        
        # Report configuration
        self.selected_fields = []
        self.criteria_list = []
        self.grouping_fields = []
        self.sorting_fields = []
        self.calculated_fields = []
        
        # Available fields
        self.available_fields = self._initialize_available_fields()
        
        self.setup_dialog()
        self.setup_ui()
    
    def setup_dialog(self):
        """Setup dialog properties"""
        self.title("Custom Report Builder")
        self.geometry("1200x800")
        self.resizable(True, True)
        self.transient(self.master)
        self.grab_set()
        
        # Center the dialog
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text="📊 Custom Report Builder",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Create paned window for layout
        paned_window = ttk.PanedWindow(main_frame, orient="horizontal")
        paned_window.pack(fill="both", expand=True)
        
        # Left panel - Available fields and tools
        left_panel = ttk.Frame(paned_window)
        paned_window.add(left_panel, weight=1)
        
        # Right panel - Report configuration
        right_panel = ttk.Frame(paned_window)
        paned_window.add(right_panel, weight=2)
        
        self.setup_left_panel(left_panel)
        self.setup_right_panel(right_panel)
        
        # Bottom buttons
        self.setup_buttons(main_frame)
    
    def setup_left_panel(self, parent):
        """Setup left panel with available fields"""
        # Available Fields section
        fields_frame = ttk.Labelframe(parent, text="Available Fields", padding=10)
        fields_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        # Search box
        search_frame = ttk.Frame(fields_frame)
        search_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Label(search_frame, text="Search:").pack(side="left")
        self.field_search_var = tk.StringVar()
        self.field_search_var.trace_add("write", self.filter_fields)
        search_entry = ttk.Entry(search_frame, textvariable=self.field_search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Fields tree
        self.fields_tree = ttk.Treeview(fields_frame, columns=("type",), show="tree headings", height=15)
        self.fields_tree.heading("#0", text="Field Name")
        self.fields_tree.heading("type", text="Type")
        self.fields_tree.column("#0", width=200)
        self.fields_tree.column("type", width=80)
        
        # Scrollbar for fields tree
        fields_scrollbar = ttk.Scrollbar(fields_frame, orient="vertical", command=self.fields_tree.yview)
        self.fields_tree.configure(yscrollcommand=fields_scrollbar.set)
        
        self.fields_tree.pack(side="left", fill="both", expand=True)
        fields_scrollbar.pack(side="right", fill="y")
        
        # Populate fields tree
        self.populate_fields_tree()
        
        # Bind double-click to add field
        self.fields_tree.bind("<Double-Button-1>", self.add_field_from_tree)
        
        # Tools section
        tools_frame = ttk.Labelframe(parent, text="Report Tools", padding=10)
        tools_frame.pack(fill="x")
        
        ttk.Button(
            tools_frame,
            text="➕ Add Calculated Field",
            command=self.add_calculated_field,
            bootstyle="info"
        ).pack(fill="x", pady=2)
        
        ttk.Button(
            tools_frame,
            text="📋 Load Template",
            command=self.load_template,
            bootstyle="secondary"
        ).pack(fill="x", pady=2)
        
        ttk.Button(
            tools_frame,
            text="💾 Save Template",
            command=self.save_template,
            bootstyle="secondary"
        ).pack(fill="x", pady=2)
    
    def setup_right_panel(self, parent):
        """Setup right panel with report configuration"""
        # Create notebook for different configuration tabs
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)
        
        # Fields tab
        fields_tab = ttk.Frame(notebook)
        notebook.add(fields_tab, text="Fields")
        self.setup_fields_tab(fields_tab)
        
        # Criteria tab
        criteria_tab = ttk.Frame(notebook)
        notebook.add(criteria_tab, text="Criteria")
        self.setup_criteria_tab(criteria_tab)
        
        # Grouping tab
        grouping_tab = ttk.Frame(notebook)
        notebook.add(grouping_tab, text="Grouping")
        self.setup_grouping_tab(grouping_tab)
        
        # Sorting tab
        sorting_tab = ttk.Frame(notebook)
        notebook.add(sorting_tab, text="Sorting")
        self.setup_sorting_tab(sorting_tab)
        
        # Preview tab
        preview_tab = ttk.Frame(notebook)
        notebook.add(preview_tab, text="Preview")
        self.setup_preview_tab(preview_tab)
    
    def setup_fields_tab(self, parent):
        """Setup fields selection tab"""
        # Selected fields list
        selected_frame = ttk.Labelframe(parent, text="Selected Fields", padding=10)
        selected_frame.pack(fill="both", expand=True)
        
        # Fields listbox with drag-and-drop support
        self.selected_fields_listbox = tk.Listbox(
            selected_frame,
            font=("Segoe UI", 10),
            selectmode="extended"
        )
        self.selected_fields_listbox.pack(fill="both", expand=True, pady=(0, 10))
        
        # Buttons for field management
        buttons_frame = ttk.Frame(selected_frame)
        buttons_frame.pack(fill="x")
        
        ttk.Button(
            buttons_frame,
            text="🗑️ Remove",
            command=self.remove_selected_field,
            bootstyle="danger-outline"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            buttons_frame,
            text="⬆️ Move Up",
            command=self.move_field_up,
            bootstyle="secondary-outline"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            buttons_frame,
            text="⬇️ Move Down",
            command=self.move_field_down,
            bootstyle="secondary-outline"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            buttons_frame,
            text="🔧 Properties",
            command=self.edit_field_properties,
            bootstyle="info-outline"
        ).pack(side="right", padx=2)
    
    def setup_criteria_tab(self, parent):
        """Setup criteria/filters tab"""
        criteria_frame = ttk.Labelframe(parent, text="Filter Criteria", padding=10)
        criteria_frame.pack(fill="both", expand=True)
        
        # Criteria list
        self.criteria_tree = ttk.Treeview(
            criteria_frame,
            columns=("field", "operator", "value"),
            show="headings",
            height=10
        )
        
        self.criteria_tree.heading("field", text="Field")
        self.criteria_tree.heading("operator", text="Operator")
        self.criteria_tree.heading("value", text="Value")
        
        self.criteria_tree.column("field", width=150)
        self.criteria_tree.column("operator", width=100)
        self.criteria_tree.column("value", width=150)
        
        self.criteria_tree.pack(fill="both", expand=True, pady=(0, 10))
        
        # Criteria buttons
        criteria_buttons = ttk.Frame(criteria_frame)
        criteria_buttons.pack(fill="x")
        
        ttk.Button(
            criteria_buttons,
            text="➕ Add Criteria",
            command=self.add_criteria,
            bootstyle="success"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            criteria_buttons,
            text="✏️ Edit",
            command=self.edit_criteria,
            bootstyle="info-outline"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            criteria_buttons,
            text="🗑️ Remove",
            command=self.remove_criteria,
            bootstyle="danger-outline"
        ).pack(side="left", padx=2)
    
    def setup_grouping_tab(self, parent):
        """Setup grouping configuration tab"""
        grouping_frame = ttk.Labelframe(parent, text="Grouping Configuration", padding=10)
        grouping_frame.pack(fill="both", expand=True)
        
        # Group by fields
        self.grouping_listbox = tk.Listbox(
            grouping_frame,
            font=("Segoe UI", 10),
            height=8
        )
        self.grouping_listbox.pack(fill="both", expand=True, pady=(0, 10))
        
        # Grouping buttons
        grouping_buttons = ttk.Frame(grouping_frame)
        grouping_buttons.pack(fill="x")
        
        ttk.Button(
            grouping_buttons,
            text="➕ Add Group",
            command=self.add_grouping_field,
            bootstyle="success"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            grouping_buttons,
            text="🗑️ Remove",
            command=self.remove_grouping_field,
            bootstyle="danger-outline"
        ).pack(side="left", padx=2)
        
        # Aggregation options
        agg_frame = ttk.Labelframe(grouping_frame, text="Aggregation Options", padding=5)
        agg_frame.pack(fill="x", pady=(10, 0))
        
        self.show_totals_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            agg_frame,
            text="Show totals",
            variable=self.show_totals_var
        ).pack(anchor="w")
        
        self.show_subtotals_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            agg_frame,
            text="Show subtotals",
            variable=self.show_subtotals_var
        ).pack(anchor="w")
    
    def setup_sorting_tab(self, parent):
        """Setup sorting configuration tab"""
        sorting_frame = ttk.Labelframe(parent, text="Sorting Configuration", padding=10)
        sorting_frame.pack(fill="both", expand=True)
        
        # Sort fields list
        self.sorting_tree = ttk.Treeview(
            sorting_frame,
            columns=("field", "direction"),
            show="headings",
            height=10
        )
        
        self.sorting_tree.heading("field", text="Field")
        self.sorting_tree.heading("direction", text="Direction")
        
        self.sorting_tree.column("field", width=200)
        self.sorting_tree.column("direction", width=100)
        
        self.sorting_tree.pack(fill="both", expand=True, pady=(0, 10))
        
        # Sorting buttons
        sorting_buttons = ttk.Frame(sorting_frame)
        sorting_buttons.pack(fill="x")
        
        ttk.Button(
            sorting_buttons,
            text="➕ Add Sort",
            command=self.add_sorting_field,
            bootstyle="success"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            sorting_buttons,
            text="✏️ Edit",
            command=self.edit_sorting_field,
            bootstyle="info-outline"
        ).pack(side="left", padx=2)
        
        ttk.Button(
            sorting_buttons,
            text="🗑️ Remove",
            command=self.remove_sorting_field,
            bootstyle="danger-outline"
        ).pack(side="left", padx=2)
    
    def setup_preview_tab(self, parent):
        """Setup report preview tab"""
        preview_frame = ttk.Labelframe(parent, text="Report Preview", padding=10)
        preview_frame.pack(fill="both", expand=True)
        
        # Preview controls
        controls_frame = ttk.Frame(preview_frame)
        controls_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Button(
            controls_frame,
            text="🔄 Refresh Preview",
            command=self.refresh_preview,
            bootstyle="primary"
        ).pack(side="left", padx=2)
        
        ttk.Label(controls_frame, text="Limit:").pack(side="left", padx=(20, 5))
        self.preview_limit_var = tk.StringVar(value="50")
        limit_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.preview_limit_var,
            values=["10", "25", "50", "100", "All"],
            state="readonly",
            width=8
        )
        limit_combo.pack(side="left")
        
        # Preview tree
        self.preview_tree = ttk.Treeview(preview_frame, show="headings")
        
        # Scrollbars for preview
        preview_v_scroll = ttk.Scrollbar(preview_frame, orient="vertical", command=self.preview_tree.yview)
        preview_h_scroll = ttk.Scrollbar(preview_frame, orient="horizontal", command=self.preview_tree.xview)
        
        self.preview_tree.configure(
            yscrollcommand=preview_v_scroll.set,
            xscrollcommand=preview_h_scroll.set
        )
        
        # Pack preview components
        self.preview_tree.pack(side="left", fill="both", expand=True)
        preview_v_scroll.pack(side="right", fill="y")
        preview_h_scroll.pack(side="bottom", fill="x")
    
    def setup_buttons(self, parent):
        """Setup dialog buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill="x", pady=(20, 0))
        
        # Left side buttons
        left_buttons = ttk.Frame(button_frame)
        left_buttons.pack(side="left")
        
        ttk.Button(
            left_buttons,
            text="🔄 Reset",
            command=self.reset_report,
            bootstyle="warning"
        ).pack(side="left", padx=2)
        
        # Right side buttons
        right_buttons = ttk.Frame(button_frame)
        right_buttons.pack(side="right")
        
        ttk.Button(
            right_buttons,
            text="Cancel",
            command=self.destroy,
            bootstyle="secondary"
        ).pack(side="right", padx=2)
        
        ttk.Button(
            right_buttons,
            text="Create Report",
            command=self.create_report,
            bootstyle="primary"
        ).pack(side="right", padx=2)
    
    def _initialize_available_fields(self) -> List[ReportField]:
        """Initialize the list of available fields"""
        fields = [
            # Transaction fields
            ReportField("t.id", "Transaction ID", "number", "transactions"),
            ReportField("t.date", "Date", "date", "transactions"),
            ReportField("t.amount", "Amount", "number", "transactions"),
            ReportField("t.description", "Description", "text", "transactions"),
            ReportField("t.type", "Type", "text", "transactions"),
            ReportField("t.reconciled", "Reconciled", "boolean", "transactions"),
            ReportField("t.notes", "Notes", "text", "transactions"),
            
            # Account fields
            ReportField("a.name", "Account Name", "text", "accounts"),
            ReportField("a.type", "Account Type", "text", "accounts"),
            ReportField("a.currency", "Currency", "text", "accounts"),
            ReportField("a.current_balance", "Current Balance", "number", "accounts"),
            
            # Category fields
            ReportField("c.name", "Category Name", "text", "categories"),
            ReportField("c.type", "Category Type", "text", "categories"),
            
            # Client fields
            ReportField("cl.name", "Client Name", "text", "clients"),
            ReportField("cl.company_name", "Company Name", "text", "clients"),
            ReportField("cl.email", "Email", "text", "clients"),
            
            # Invoice fields
            ReportField("i.invoice_number", "Invoice Number", "text", "invoices"),
            ReportField("i.amount", "Invoice Amount", "number", "invoices"),
            ReportField("i.due_date", "Due Date", "date", "invoices"),
            ReportField("i.status", "Invoice Status", "text", "invoices"),
            
            # Bill fields
            ReportField("b.payee", "Payee", "text", "bills"),
            ReportField("b.amount", "Bill Amount", "number", "bills"),
            ReportField("b.due_date", "Bill Due Date", "date", "bills"),
            ReportField("b.status", "Bill Status", "text", "bills"),
        ]
        
        return fields

    def populate_fields_tree(self):
        """Populate the available fields tree"""
        # Clear existing items
        for item in self.fields_tree.get_children():
            self.fields_tree.delete(item)

        # Group fields by table
        tables = {}
        for field in self.available_fields:
            table = field.table or "Other"
            if table not in tables:
                tables[table] = []
            tables[table].append(field)

        # Add fields to tree
        for table_name, fields in tables.items():
            # Add table node
            table_node = self.fields_tree.insert("", "end", text=table_name.title(), open=True)

            # Add field nodes
            for field in fields:
                self.fields_tree.insert(
                    table_node,
                    "end",
                    text=field.display_name,
                    values=(field.field_type,),
                    tags=(field.name,)
                )

    def filter_fields(self, *args):
        """Filter available fields based on search"""
        search_term = self.field_search_var.get().lower()

        # Clear and repopulate tree
        for item in self.fields_tree.get_children():
            self.fields_tree.delete(item)

        if not search_term:
            self.populate_fields_tree()
            return

        # Filter fields
        filtered_fields = [
            field for field in self.available_fields
            if search_term in field.display_name.lower() or search_term in field.name.lower()
        ]

        # Add filtered fields
        for field in filtered_fields:
            self.fields_tree.insert(
                "",
                "end",
                text=field.display_name,
                values=(field.field_type,),
                tags=(field.name,)
            )

    def add_field_from_tree(self, event=None):
        """Add field from tree to selected fields"""
        selection = self.fields_tree.selection()
        if not selection:
            return

        item = selection[0]
        tags = self.fields_tree.item(item, "tags")

        if tags:
            field_name = tags[0]
            field = next((f for f in self.available_fields if f.name == field_name), None)

            if field and field not in self.selected_fields:
                self.selected_fields.append(field)
                self.update_selected_fields_display()

    def update_selected_fields_display(self):
        """Update the selected fields listbox"""
        self.selected_fields_listbox.delete(0, tk.END)
        for field in self.selected_fields:
            self.selected_fields_listbox.insert(tk.END, field.display_name)

    def remove_selected_field(self):
        """Remove selected field from the list"""
        selection = self.selected_fields_listbox.curselection()
        if selection:
            index = selection[0]
            del self.selected_fields[index]
            self.update_selected_fields_display()

    def move_field_up(self):
        """Move selected field up in the list"""
        selection = self.selected_fields_listbox.curselection()
        if selection and selection[0] > 0:
            index = selection[0]
            self.selected_fields[index], self.selected_fields[index - 1] = \
                self.selected_fields[index - 1], self.selected_fields[index]
            self.update_selected_fields_display()
            self.selected_fields_listbox.selection_set(index - 1)

    def move_field_down(self):
        """Move selected field down in the list"""
        selection = self.selected_fields_listbox.curselection()
        if selection and selection[0] < len(self.selected_fields) - 1:
            index = selection[0]
            self.selected_fields[index], self.selected_fields[index + 1] = \
                self.selected_fields[index + 1], self.selected_fields[index]
            self.update_selected_fields_display()
            self.selected_fields_listbox.selection_set(index + 1)

    def edit_field_properties(self):
        """Edit properties of selected field"""
        selection = self.selected_fields_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a field to edit.")
            return

        index = selection[0]
        field = self.selected_fields[index]

        # Create field properties dialog
        self.show_field_properties_dialog(field, index)

    def show_field_properties_dialog(self, field: ReportField, index: int):
        """Show field properties dialog"""
        dialog = tk.Toplevel(self)
        dialog.title("Field Properties")
        dialog.geometry("400x300")
        dialog.transient(self)
        dialog.grab_set()

        # Field name
        ttk.Label(dialog, text="Display Name:").pack(anchor="w", padx=10, pady=5)
        name_var = tk.StringVar(value=field.display_name)
        ttk.Entry(dialog, textvariable=name_var, width=40).pack(padx=10, pady=5)

        # Aggregation function (if applicable)
        if field.aggregatable and field.field_type == "number":
            ttk.Label(dialog, text="Aggregation:").pack(anchor="w", padx=10, pady=5)
            agg_var = tk.StringVar(value="SUM")
            agg_combo = ttk.Combobox(
                dialog,
                textvariable=agg_var,
                values=["SUM", "COUNT", "AVG", "MIN", "MAX"],
                state="readonly"
            )
            agg_combo.pack(padx=10, pady=5)

        # Buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill="x", padx=10, pady=20)

        def save_properties():
            # Update field properties
            field.display_name = name_var.get()
            if field.aggregatable and field.field_type == "number":
                field.aggregation = agg_var.get()

            self.update_selected_fields_display()
            dialog.destroy()

        ttk.Button(button_frame, text="Save", command=save_properties).pack(side="right", padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side="right")

    def add_criteria(self):
        """Add new filter criteria"""
        if not self.selected_fields:
            messagebox.showwarning("Warning", "Please select fields first.")
            return

        self.show_criteria_dialog()

    def show_criteria_dialog(self, criteria: ReportCriteria = None):
        """Show criteria configuration dialog"""
        dialog = tk.Toplevel(self)
        dialog.title("Add/Edit Criteria")
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()

        # Field selection
        ttk.Label(dialog, text="Field:").pack(anchor="w", padx=10, pady=5)
        field_var = tk.StringVar()
        field_combo = ttk.Combobox(
            dialog,
            textvariable=field_var,
            values=[f.display_name for f in self.available_fields],
            state="readonly"
        )
        field_combo.pack(padx=10, pady=5, fill="x")

        # Operator selection
        ttk.Label(dialog, text="Operator:").pack(anchor="w", padx=10, pady=5)
        operator_var = tk.StringVar()
        operator_combo = ttk.Combobox(
            dialog,
            textvariable=operator_var,
            values=["=", "!=", ">", "<", ">=", "<=", "LIKE", "IN", "BETWEEN"],
            state="readonly"
        )
        operator_combo.pack(padx=10, pady=5, fill="x")

        # Value entry
        ttk.Label(dialog, text="Value:").pack(anchor="w", padx=10, pady=5)
        value_var = tk.StringVar()
        value_entry = ttk.Entry(dialog, textvariable=value_var)
        value_entry.pack(padx=10, pady=5, fill="x")

        # Set existing values if editing
        if criteria:
            field_var.set(criteria.field.display_name)
            operator_var.set(criteria.operator)
            value_var.set(str(criteria.value))

        # Buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill="x", padx=10, pady=20)

        def save_criteria():
            field_name = field_var.get()
            field = next((f for f in self.available_fields if f.display_name == field_name), None)

            if not field:
                messagebox.showerror("Error", "Please select a valid field.")
                return

            new_criteria = ReportCriteria(field, operator_var.get(), value_var.get())

            if criteria:
                # Update existing criteria
                index = self.criteria_list.index(criteria)
                self.criteria_list[index] = new_criteria
            else:
                # Add new criteria
                self.criteria_list.append(new_criteria)

            self.update_criteria_display()
            dialog.destroy()

        ttk.Button(button_frame, text="Save", command=save_criteria).pack(side="right", padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side="right")

    def update_criteria_display(self):
        """Update the criteria tree display"""
        # Clear existing items
        for item in self.criteria_tree.get_children():
            self.criteria_tree.delete(item)

        # Add criteria
        for criteria in self.criteria_list:
            self.criteria_tree.insert(
                "",
                "end",
                values=(criteria.field.display_name, criteria.operator, str(criteria.value))
            )

    def edit_criteria(self):
        """Edit selected criteria"""
        selection = self.criteria_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select criteria to edit.")
            return

        index = self.criteria_tree.index(selection[0])
        criteria = self.criteria_list[index]
        self.show_criteria_dialog(criteria)

    def remove_criteria(self):
        """Remove selected criteria"""
        selection = self.criteria_tree.selection()
        if selection:
            index = self.criteria_tree.index(selection[0])
            del self.criteria_list[index]
            self.update_criteria_display()

    def add_grouping_field(self):
        """Add field for grouping"""
        if not self.selected_fields:
            messagebox.showwarning("Warning", "Please select fields first.")
            return

        # Show field selection dialog
        field_names = [f.display_name for f in self.selected_fields if f.field_type in ['text', 'date']]

        if not field_names:
            messagebox.showwarning("Warning", "No groupable fields available.")
            return

        # Simple selection dialog
        dialog = tk.Toplevel(self)
        dialog.title("Select Grouping Field")
        dialog.geometry("300x200")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text="Select field to group by:").pack(padx=10, pady=10)

        field_var = tk.StringVar()
        field_combo = ttk.Combobox(
            dialog,
            textvariable=field_var,
            values=field_names,
            state="readonly"
        )
        field_combo.pack(padx=10, pady=10, fill="x")

        def add_group():
            field_name = field_var.get()
            if field_name and field_name not in [f.display_name for f in self.grouping_fields]:
                field = next((f for f in self.selected_fields if f.display_name == field_name), None)
                if field:
                    self.grouping_fields.append(field)
                    self.update_grouping_display()
            dialog.destroy()

        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill="x", padx=10, pady=10)

        ttk.Button(button_frame, text="Add", command=add_group).pack(side="right", padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side="right")

    def update_grouping_display(self):
        """Update grouping fields display"""
        self.grouping_listbox.delete(0, tk.END)
        for field in self.grouping_fields:
            self.grouping_listbox.insert(tk.END, field.display_name)

    def remove_grouping_field(self):
        """Remove selected grouping field"""
        selection = self.grouping_listbox.curselection()
        if selection:
            index = selection[0]
            del self.grouping_fields[index]
            self.update_grouping_display()

    def add_sorting_field(self):
        """Add field for sorting"""
        if not self.selected_fields:
            messagebox.showwarning("Warning", "Please select fields first.")
            return

        self.show_sorting_dialog()

    def show_sorting_dialog(self, sort_field=None, index=None):
        """Show sorting configuration dialog"""
        dialog = tk.Toplevel(self)
        dialog.title("Add/Edit Sorting")
        dialog.geometry("400x250")
        dialog.transient(self)
        dialog.grab_set()

        # Field selection
        ttk.Label(dialog, text="Field:").pack(anchor="w", padx=10, pady=5)
        field_var = tk.StringVar()
        field_combo = ttk.Combobox(
            dialog,
            textvariable=field_var,
            values=[f.display_name for f in self.selected_fields],
            state="readonly"
        )
        field_combo.pack(padx=10, pady=5, fill="x")

        # Direction selection
        ttk.Label(dialog, text="Direction:").pack(anchor="w", padx=10, pady=5)
        direction_var = tk.StringVar(value="ASC")
        direction_combo = ttk.Combobox(
            dialog,
            textvariable=direction_var,
            values=["ASC", "DESC"],
            state="readonly"
        )
        direction_combo.pack(padx=10, pady=5, fill="x")

        # Set existing values if editing
        if sort_field:
            field_var.set(sort_field['field'])
            direction_var.set(sort_field['direction'])

        # Buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill="x", padx=10, pady=20)

        def save_sorting():
            field_name = field_var.get()
            direction = direction_var.get()

            if not field_name:
                messagebox.showerror("Error", "Please select a field.")
                return

            sort_config = {'field': field_name, 'direction': direction}

            if index is not None:
                # Update existing
                self.sorting_fields[index] = sort_config
            else:
                # Add new
                self.sorting_fields.append(sort_config)

            self.update_sorting_display()
            dialog.destroy()

        ttk.Button(button_frame, text="Save", command=save_sorting).pack(side="right", padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side="right")

    def update_sorting_display(self):
        """Update sorting fields display"""
        # Clear existing items
        for item in self.sorting_tree.get_children():
            self.sorting_tree.delete(item)

        # Add sorting fields
        for sort_field in self.sorting_fields:
            self.sorting_tree.insert(
                "",
                "end",
                values=(sort_field['field'], sort_field['direction'])
            )

    def edit_sorting_field(self):
        """Edit selected sorting field"""
        selection = self.sorting_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a sorting field to edit.")
            return

        index = self.sorting_tree.index(selection[0])
        sort_field = self.sorting_fields[index]
        self.show_sorting_dialog(sort_field, index)

    def remove_sorting_field(self):
        """Remove selected sorting field"""
        selection = self.sorting_tree.selection()
        if selection:
            index = self.sorting_tree.index(selection[0])
            del self.sorting_fields[index]
            self.update_sorting_display()

    def add_calculated_field(self):
        """Add a calculated field"""
        dialog = tk.Toplevel(self)
        dialog.title("Add Calculated Field")
        dialog.geometry("600x400")
        dialog.transient(self)
        dialog.grab_set()

        # Field name
        ttk.Label(dialog, text="Field Name:").pack(anchor="w", padx=10, pady=5)
        name_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=name_var, width=40).pack(padx=10, pady=5)

        # Formula
        ttk.Label(dialog, text="Formula:").pack(anchor="w", padx=10, pady=5)
        formula_text = tk.Text(dialog, height=8, width=60)
        formula_text.pack(padx=10, pady=5)

        # Help text
        help_text = """
Available functions: SUM, AVG, COUNT, MIN, MAX
Available fields: Use field names in square brackets [field_name]
Examples:
  [amount] * 1.15  (add 15% tax)
  [income] - [expenses]  (net income)
  COUNT([transaction_id])  (count transactions)
        """

        ttk.Label(dialog, text=help_text, font=("Consolas", 8)).pack(padx=10, pady=5)

        # Buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill="x", padx=10, pady=10)

        def save_calculated_field():
            name = name_var.get().strip()
            formula = formula_text.get("1.0", tk.END).strip()

            if not name or not formula:
                messagebox.showerror("Error", "Please provide both name and formula.")
                return

            calc_field = {
                'name': name,
                'formula': formula,
                'type': 'calculated'
            }

            self.calculated_fields.append(calc_field)

            # Add to selected fields as well
            calc_report_field = ReportField(
                f"calc_{len(self.calculated_fields)}",
                name,
                "number",
                "calculated"
            )
            self.selected_fields.append(calc_report_field)
            self.update_selected_fields_display()

            dialog.destroy()

        ttk.Button(button_frame, text="Save", command=save_calculated_field).pack(side="right", padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side="right")

    def refresh_preview(self):
        """Refresh the report preview"""
        if not self.selected_fields:
            messagebox.showwarning("Warning", "Please select fields first.")
            return

        try:
            # Generate preview data
            preview_data = self.generate_preview_data()

            # Update preview tree
            self.update_preview_display(preview_data)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate preview: {str(e)}")

    def generate_preview_data(self):
        """Generate preview data based on current configuration"""
        # This is a simplified preview generation
        # In a real implementation, this would execute the actual SQL query

        limit = self.preview_limit_var.get()
        if limit == "All":
            limit = None
        else:
            limit = int(limit)

        # Mock data for preview
        preview_data = []
        for i in range(min(limit or 10, 10)):
            row = {}
            for field in self.selected_fields:
                if field.field_type == "text":
                    row[field.display_name] = f"Sample {field.display_name} {i+1}"
                elif field.field_type == "number":
                    row[field.display_name] = (i + 1) * 100.50
                elif field.field_type == "date":
                    row[field.display_name] = f"2024-01-{(i % 28) + 1:02d}"
                elif field.field_type == "boolean":
                    row[field.display_name] = "Yes" if i % 2 == 0 else "No"
            preview_data.append(row)

        return preview_data

    def update_preview_display(self, data):
        """Update the preview tree with data"""
        # Clear existing columns and data
        self.preview_tree.delete(*self.preview_tree.get_children())

        if not data:
            return

        # Configure columns
        columns = list(data[0].keys()) if data else []
        self.preview_tree["columns"] = columns

        # Configure headings
        for col in columns:
            self.preview_tree.heading(col, text=col)
            self.preview_tree.column(col, width=120)

        # Insert data
        for row in data:
            values = [str(row.get(col, "")) for col in columns]
            self.preview_tree.insert("", "end", values=values)

    def save_template(self):
        """Save current report configuration as template"""
        if not self.selected_fields:
            messagebox.showwarning("Warning", "No configuration to save.")
            return

        # Get template name
        name = tk.simpledialog.askstring("Save Template", "Enter template name:")
        if not name:
            return

        template = {
            'name': name,
            'selected_fields': [field.to_dict() for field in self.selected_fields],
            'criteria': [criteria.to_dict() for criteria in self.criteria_list],
            'grouping_fields': [field.to_dict() for field in self.grouping_fields],
            'sorting_fields': self.sorting_fields,
            'calculated_fields': self.calculated_fields,
            'show_totals': self.show_totals_var.get(),
            'show_subtotals': self.show_subtotals_var.get(),
            'created_date': datetime.now().isoformat()
        }

        # Save to file
        try:
            import os
            templates_dir = os.path.join(os.path.dirname(self.db_path), "report_templates")
            os.makedirs(templates_dir, exist_ok=True)

            template_file = os.path.join(templates_dir, f"{name}.json")
            with open(template_file, 'w') as f:
                json.dump(template, f, indent=2)

            messagebox.showinfo("Success", f"Template '{name}' saved successfully.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save template: {str(e)}")

    def load_template(self):
        """Load a saved report template"""
        try:
            import os
            from tkinter import filedialog

            templates_dir = os.path.join(os.path.dirname(self.db_path), "report_templates")

            if not os.path.exists(templates_dir):
                messagebox.showwarning("Warning", "No templates directory found.")
                return

            template_file = filedialog.askopenfilename(
                title="Load Report Template",
                initialdir=templates_dir,
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )

            if not template_file:
                return

            with open(template_file, 'r') as f:
                template = json.load(f)

            # Load template configuration
            self.load_template_configuration(template)

            messagebox.showinfo("Success", "Template loaded successfully.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load template: {str(e)}")

    def load_template_configuration(self, template):
        """Load template configuration into the builder"""
        # Clear current configuration
        self.reset_report()

        # Load selected fields
        for field_dict in template.get('selected_fields', []):
            field = ReportField(
                field_dict['name'],
                field_dict['display_name'],
                field_dict['field_type'],
                field_dict.get('table'),
                field_dict.get('aggregatable', True)
            )
            self.selected_fields.append(field)

        # Load criteria
        for criteria_dict in template.get('criteria', []):
            field_dict = criteria_dict['field']
            field = ReportField(
                field_dict['name'],
                field_dict['display_name'],
                field_dict['field_type'],
                field_dict.get('table'),
                field_dict.get('aggregatable', True)
            )
            criteria = ReportCriteria(field, criteria_dict['operator'], criteria_dict['value'])
            self.criteria_list.append(criteria)

        # Load other configurations
        self.sorting_fields = template.get('sorting_fields', [])
        self.calculated_fields = template.get('calculated_fields', [])
        self.show_totals_var.set(template.get('show_totals', True))
        self.show_subtotals_var.set(template.get('show_subtotals', True))

        # Update displays
        self.update_selected_fields_display()
        self.update_criteria_display()
        self.update_sorting_display()

    def reset_report(self):
        """Reset all report configuration"""
        self.selected_fields.clear()
        self.criteria_list.clear()
        self.grouping_fields.clear()
        self.sorting_fields.clear()
        self.calculated_fields.clear()

        # Update displays
        self.update_selected_fields_display()
        self.update_criteria_display()
        self.update_grouping_display()
        self.update_sorting_display()

        # Clear preview
        self.preview_tree.delete(*self.preview_tree.get_children())

    def create_report(self):
        """Create the custom report"""
        if not self.selected_fields:
            messagebox.showwarning("Warning", "Please select at least one field.")
            return

        # Build report configuration
        report_config = {
            'selected_fields': [field.to_dict() for field in self.selected_fields],
            'criteria': [criteria.to_dict() for criteria in self.criteria_list],
            'grouping_fields': [field.to_dict() for field in self.grouping_fields],
            'sorting_fields': self.sorting_fields,
            'calculated_fields': self.calculated_fields,
            'show_totals': self.show_totals_var.get(),
            'show_subtotals': self.show_subtotals_var.get()
        }

        # Call the callback with the report configuration
        if self.on_report_created:
            self.on_report_created(report_config)

        self.destroy()
