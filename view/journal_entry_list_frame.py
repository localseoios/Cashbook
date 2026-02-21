import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.journal_entry import JournalEntry
from view.components.date_picker import DatePicker
from view.journal_entry_frame import JournalEntryFrame
from utils.responsive_utils import ResponsiveFrame


class JournalEntryListFrame(ResponsiveFrame):
    """Frame for viewing and managing journal entries"""

    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.title = f"Journal Entries - {company_name}"

        # Create model
        self.journal_entry_model = JournalEntry(self.db_path)

        self.create_widgets()
        self.load_journal_entries()

    def create_widgets(self):
        """Create the UI widgets"""
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        title_label = ttk.Label(
            header_frame,
            text=self.title,
            font=("TkDefaultFont", 16, "bold")
        )
        title_label.pack(side="left")

        # Close button
        close_button = ttk.Button(
            header_frame,
            text="Close",
            command=self.close_callback,
            bootstyle=SECONDARY
        )
        close_button.pack(side="right")

        # Filters frame
        filters_frame = ttk.Labelframe(main_frame, text="Filters", padding=10)
        filters_frame.pack(fill="x", pady=(0, 10))

        # Date range filters
        ttk.Label(filters_frame, text="From Date:").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.start_date_picker = DatePicker(filters_frame)
        self.start_date_picker.grid(row=0, column=1, sticky="w", padx=(0, 10))
        self.start_date_picker.set_date(datetime.now() - timedelta(days=30))

        ttk.Label(filters_frame, text="To Date:").grid(row=0, column=2, sticky="w", padx=(0, 5))
        self.end_date_picker = DatePicker(filters_frame)
        self.end_date_picker.grid(row=0, column=3, sticky="w", padx=(0, 10))
        self.end_date_picker.set_date(datetime.now())

        # Tags filter
        ttk.Label(filters_frame, text="Tags:").grid(row=0, column=4, sticky="w", padx=(0, 5))
        self.tags_var = tk.StringVar()
        tags_entry = ttk.Entry(filters_frame, textvariable=self.tags_var, width=15)
        tags_entry.grid(row=0, column=5, sticky="w", padx=(0, 10))

        # Filter button
        filter_button = ttk.Button(
            filters_frame,
            text="Apply Filters",
            command=self.load_journal_entries,
            bootstyle=PRIMARY
        )
        filter_button.grid(row=0, column=6, padx=10)

        # Clear filters button
        clear_button = ttk.Button(
            filters_frame,
            text="Clear",
            command=self.clear_filters,
            bootstyle=SECONDARY
        )
        clear_button.grid(row=0, column=7, padx=5)

        # Journal Entries Treeview
        tree_frame = ttk.Labelframe(main_frame, text="Journal Entries", padding=10)
        tree_frame.pack(fill="both", expand=True)

        # Create treeview
        columns = ("entry_number", "date", "description", "reference", "total_debits", "total_credits", "status", "created_by")
        self.journal_tree = ttk.Treeview(tree_frame, columns=columns, show="headings")

        # Define headings
        self.journal_tree.heading("entry_number", text="Entry #")
        self.journal_tree.heading("date", text="Date")
        self.journal_tree.heading("description", text="Description")
        self.journal_tree.heading("reference", text="Reference")
        self.journal_tree.heading("total_debits", text="Total Debits")
        self.journal_tree.heading("total_credits", text="Total Credits")
        self.journal_tree.heading("status", text="Status")
        self.journal_tree.heading("created_by", text="Created By")

        # Define columns
        self.journal_tree.column("entry_number", width=100, stretch=False)
        self.journal_tree.column("date", width=100, stretch=False)
        self.journal_tree.column("description", width=200, stretch=True)
        self.journal_tree.column("reference", width=100, stretch=True)
        self.journal_tree.column("total_debits", width=100, anchor="e")
        self.journal_tree.column("total_credits", width=100, anchor="e")
        self.journal_tree.column("status", width=80, anchor="center")
        self.journal_tree.column("created_by", width=100)

        # Add scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical", command=self.journal_tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.journal_tree.xview)
        self.journal_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Pack treeview and scrollbars
        self.journal_tree.pack(side="left", fill="both", expand=True)
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")

        # Bind double-click to view details
        self.journal_tree.bind("<Double-1>", self.view_journal_entry_details)

        # Context menu
        self.create_context_menu()

        # Action buttons frame
        actions_frame = ttk.Frame(main_frame)
        actions_frame.pack(fill="x", pady=(10, 0))

        # View Details button
        view_button = ttk.Button(
            actions_frame,
            text="View Details",
            command=self.view_journal_entry_details,
            bootstyle=INFO
        )
        view_button.pack(side="left", padx=(0, 5))

        # Edit button
        edit_button = ttk.Button(
            actions_frame,
            text="Edit Entry",
            command=self.edit_selected_entry,
            bootstyle=WARNING
        )
        edit_button.pack(side="left", padx=5)

        # Duplicate button
        duplicate_button = ttk.Button(
            actions_frame,
            text="Duplicate",
            command=self.duplicate_selected_entry,
            bootstyle=INFO
        )
        duplicate_button.pack(side="left", padx=5)

        # Reverse button
        reverse_button = ttk.Button(
            actions_frame,
            text="Reverse",
            command=self.reverse_selected_entry,
            bootstyle=WARNING
        )
        reverse_button.pack(side="left", padx=5)

        # Validate button
        validate_button = ttk.Button(
            actions_frame,
            text="Validate",
            command=self.validate_selected_entry,
            bootstyle=SUCCESS
        )
        validate_button.pack(side="left", padx=5)

        # Delete button
        delete_button = ttk.Button(
            actions_frame,
            text="Delete",
            command=self.delete_selected_entry,
            bootstyle=DANGER
        )
        delete_button.pack(side="left", padx=5)

        # Refresh button
        refresh_button = ttk.Button(
            actions_frame,
            text="Refresh",
            command=self.load_journal_entries,
            bootstyle=SECONDARY
        )
        refresh_button.pack(side="right")

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(10, 0))

    def create_context_menu(self):
        """Create context menu for the treeview"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(
            label="View Details",
            command=self.view_journal_entry_details
        )
        self.context_menu.add_command(
            label="Edit Entry",
            command=self.edit_selected_entry
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label="Duplicate Entry",
            command=self.duplicate_selected_entry
        )
        self.context_menu.add_command(
            label="Reverse Entry",
            command=self.reverse_selected_entry
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label="Validate Entry",
            command=self.validate_selected_entry
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label="Delete Entry",
            command=self.delete_selected_entry
        )

        # Bind right-click to show context menu
        self.journal_tree.bind("<Button-3>", self.show_context_menu)

    def show_context_menu(self, event):
        """Show context menu"""
        # Select the item under cursor
        item = self.journal_tree.identify_row(event.y)
        if item:
            self.journal_tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def clear_filters(self):
        """Clear all filters"""
        self.start_date_picker.set_date(datetime.now() - timedelta(days=30))
        self.end_date_picker.set_date(datetime.now())
        self.tags_var.set("")
        self.load_journal_entries()

    def load_journal_entries(self):
        """Load journal entries into the treeview"""
        # Clear existing items
        for item in self.journal_tree.get_children():
            self.journal_tree.delete(item)

        try:
            # Get filter values
            start_date = self.start_date_picker.get_date()
            end_date = self.end_date_picker.get_date()
            tags = self.tags_var.get().strip()

            start_date_str = start_date.strftime("%Y-%m-%d") if start_date else None
            end_date_str = end_date.strftime("%Y-%m-%d") if end_date else None
            tags_filter = tags if tags else None

            # Get journal entries
            entries = self.journal_entry_model.get_all_journal_entries(
                start_date=start_date_str,
                end_date=end_date_str,
                tags=tags_filter
            )

            # Add entries to treeview
            for entry in entries:
                # Show entry status (Draft, Posted, Reversed)
                entry_status = entry.get('status', 'posted')
                if entry_status == 'draft':
                    status_display = "Draft"
                    tag = "draft"
                elif entry_status == 'reversed':
                    status_display = "Reversed"
                    tag = "reversed"
                else:
                    status_display = "Posted"
                    tag = "posted"

                # Also indicate if unbalanced
                if not entry['is_balanced']:
                    status_display += " ⚠"
                    tag = "unbalanced"

                self.journal_tree.insert(
                    "", "end",
                    values=(
                        entry['entry_number'],
                        entry['date'],
                        entry['description'],
                        entry['reference'] or "",
                        f"${entry['total_debits']:.2f}",
                        f"${entry['total_credits']:.2f}",
                        status_display,
                        entry['created_by'] or ""
                    ),
                    tags=(tag,)
                )

            # Configure row colors for different statuses
            self.journal_tree.tag_configure("posted", background="#e6ffe6")
            self.journal_tree.tag_configure("draft", background="#fff3cd")
            self.journal_tree.tag_configure("reversed", background="#f0f0f0")
            self.journal_tree.tag_configure("unbalanced", background="#ffe6e6")

            self.status_var.set(f"Loaded {len(entries)} journal entries")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load journal entries: {str(e)}")
            self.status_var.set("Error loading journal entries")

    def view_journal_entry_details(self, event=None):
        """View details of the selected journal entry"""
        selection = self.journal_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a journal entry to view")
            return

        try:
            # Get the selected entry
            item = selection[0]
            entry_number = self.journal_tree.item(item)['values'][0]
            
            # Find the entry by entry number
            entries = self.journal_entry_model.get_all_journal_entries()
            selected_entry = None
            for entry in entries:
                if entry['entry_number'] == entry_number:
                    selected_entry = entry
                    break
            
            if not selected_entry:
                messagebox.showerror("Error", "Journal entry not found")
                return

            # Get full entry details with lines
            entry_details = self.journal_entry_model.get_journal_entry(selected_entry['id'])
            
            if entry_details:
                self.show_entry_details_dialog(entry_details)
            else:
                messagebox.showerror("Error", "Failed to load entry details")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to view entry details: {str(e)}")

    def show_entry_details_dialog(self, entry):
        """Show a dialog with journal entry details"""
        # Create details window
        details_window = tk.Toplevel(self)
        details_window.title(f"Journal Entry Details - {entry['entry_number']}")
        details_window.geometry("800x600")
        details_window.transient(self)
        details_window.grab_set()

        # Main frame
        main_frame = ttk.Frame(details_window, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header information
        header_frame = ttk.Labelframe(main_frame, text="Entry Information", padding=10)
        header_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(header_frame, text=f"Entry Number: {entry['entry_number']}", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        ttk.Label(header_frame, text=f"Date: {entry['date']}").pack(anchor="w")
        ttk.Label(header_frame, text=f"Description: {entry['description']}").pack(anchor="w")
        ttk.Label(header_frame, text=f"Reference: {entry['reference'] or 'N/A'}").pack(anchor="w")
        ttk.Label(header_frame, text=f"Created By: {entry['created_by'] or 'N/A'}").pack(anchor="w")
        ttk.Label(header_frame, text=f"Status: {'Balanced' if entry['is_balanced'] else 'Unbalanced'}").pack(anchor="w")

        # Lines information
        lines_frame = ttk.Labelframe(main_frame, text="Journal Lines", padding=10)
        lines_frame.pack(fill="both", expand=True, pady=(0, 10))

        # Create treeview for lines
        line_columns = ("line_number", "account", "description", "debit", "credit")
        lines_tree = ttk.Treeview(lines_frame, columns=line_columns, show="headings")

        # Define headings
        lines_tree.heading("line_number", text="Line #")
        lines_tree.heading("account", text="Account")
        lines_tree.heading("description", text="Description")
        lines_tree.heading("debit", text="Debit")
        lines_tree.heading("credit", text="Credit")

        # Define columns
        lines_tree.column("line_number", width=60, stretch=False)
        lines_tree.column("account", width=200, stretch=True)
        lines_tree.column("description", width=200, stretch=True)
        lines_tree.column("debit", width=100, anchor="e")
        lines_tree.column("credit", width=100, anchor="e")

        # Add lines to treeview
        for line in entry['lines']:
            debit_str = f"${line['debit_amount']:.2f}" if line['debit_amount'] > 0 else ""
            credit_str = f"${line['credit_amount']:.2f}" if line['credit_amount'] > 0 else ""
            
            lines_tree.insert(
                "", "end",
                values=(
                    line['line_number'],
                    line['account_name'],
                    line['description'] or "",
                    debit_str,
                    credit_str
                )
            )

        lines_tree.pack(fill="both", expand=True)

        # Totals frame
        totals_frame = ttk.Frame(main_frame)
        totals_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(totals_frame, text=f"Total Debits: ${entry['total_debits']:.2f}", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 20))
        ttk.Label(totals_frame, text=f"Total Credits: ${entry['total_credits']:.2f}", font=("TkDefaultFont", 10, "bold")).pack(side="left")

        # Close button
        close_button = ttk.Button(main_frame, text="Close", command=details_window.destroy, bootstyle=SECONDARY)
        close_button.pack(pady=10)

    def validate_selected_entry(self):
        """Validate the selected journal entry"""
        selection = self.journal_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a journal entry to validate")
            return

        try:
            # Get the selected entry
            item = selection[0]
            entry_number = self.journal_tree.item(item)['values'][0]
            
            # Find the entry by entry number
            entries = self.journal_entry_model.get_all_journal_entries()
            selected_entry = None
            for entry in entries:
                if entry['entry_number'] == entry_number:
                    selected_entry = entry
                    break
            
            if not selected_entry:
                messagebox.showerror("Error", "Journal entry not found")
                return

            # Validate the entry
            is_valid, message = self.journal_entry_model.validate_journal_entry(selected_entry['id'])
            
            if is_valid:
                messagebox.showinfo("Validation Result", f"✓ {message}")
            else:
                messagebox.showwarning("Validation Result", f"✗ {message}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to validate entry: {str(e)}")

    def delete_selected_entry(self):
        """Delete the selected journal entry"""
        selection = self.journal_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a journal entry to delete")
            return

        try:
            # Get the selected entry
            item = selection[0]
            entry_number = self.journal_tree.item(item)['values'][0]
            
            # Confirm deletion
            from model.application_settings import SettingsManager
            if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Deletion", f"Are you sure you want to delete journal entry {entry_number}?\n\nThis action cannot be undone and will reverse all account balance changes."):
                return
            
            # Find the entry by entry number
            entries = self.journal_entry_model.get_all_journal_entries()
            selected_entry = None
            for entry in entries:
                if entry['entry_number'] == entry_number:
                    selected_entry = entry
                    break
            
            if not selected_entry:
                messagebox.showerror("Error", "Journal entry not found")
                return

            # Delete the entry
            if self.journal_entry_model.delete_journal_entry(selected_entry['id']):
                messagebox.showinfo("Success", f"Journal entry {entry_number} deleted successfully")
                self.load_journal_entries()  # Refresh the list
                self.status_var.set(f"Journal entry {entry_number} deleted")
            else:
                messagebox.showerror("Error", "Failed to delete journal entry")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete entry: {str(e)}")

    def edit_selected_entry(self):
        """Edit the selected journal entry"""
        selection = self.journal_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a journal entry to edit")
            return

        try:
            # Get the selected entry
            item = selection[0]
            entry_number = self.journal_tree.item(item)['values'][0]

            # Find the entry by entry number
            entries = self.journal_entry_model.get_all_journal_entries()
            selected_entry = None
            for entry in entries:
                if entry['entry_number'] == entry_number:
                    selected_entry = entry
                    break

            if not selected_entry:
                messagebox.showerror("Error", "Journal entry not found")
                return

            # Check if entry is reversed - can't edit reversed entries
            entry_details = self.journal_entry_model.get_journal_entry(
                selected_entry['id']
            )
            if entry_details and entry_details.get('status') == 'reversed':
                messagebox.showwarning(
                    "Cannot Edit",
                    "Reversed entries cannot be edited."
                )
                return

            # Open journal entry frame in edit mode
            self._open_edit_frame(selected_entry['id'])

        except Exception as e:
            messagebox.showerror("Error", f"Failed to edit entry: {str(e)}")

    def _open_edit_frame(self, entry_id):
        """Open the journal entry frame for editing"""
        # Create edit window
        edit_window = tk.Toplevel(self)
        edit_window.title(f"Edit Journal Entry - {self.company_name}")
        edit_window.geometry("1000x700")
        edit_window.transient(self)
        edit_window.grab_set()

        def on_close():
            edit_window.destroy()
            self.load_journal_entries()  # Refresh list after editing

        # Create journal entry frame in edit mode
        edit_frame = JournalEntryFrame(
            edit_window,
            self.company_name,
            self.db_path,
            close_callback=on_close,
            edit_entry_id=entry_id
        )
        edit_frame.pack(fill="both", expand=True)

    def duplicate_selected_entry(self):
        """Duplicate the selected journal entry"""
        selection = self.journal_tree.selection()
        if not selection:
            messagebox.showwarning(
                "Warning",
                "Please select a journal entry to duplicate"
            )
            return

        try:
            # Get the selected entry
            item = selection[0]
            entry_number = self.journal_tree.item(item)['values'][0]

            # Find the entry by entry number
            entries = self.journal_entry_model.get_all_journal_entries()
            selected_entry = None
            for entry in entries:
                if entry['entry_number'] == entry_number:
                    selected_entry = entry
                    break

            if not selected_entry:
                messagebox.showerror("Error", "Journal entry not found")
                return

            # Confirm duplication
            if not messagebox.askyesno(
                "Confirm Duplicate",
                f"Create a copy of journal entry {entry_number}?\n\n"
                "The new entry will be created as a draft with today's date."
            ):
                return

            # Duplicate the entry
            new_entry_id = self.journal_entry_model.duplicate_journal_entry(
                selected_entry['id'],
                new_date=datetime.now().strftime("%Y-%m-%d"),
                as_draft=True
            )

            if new_entry_id:
                new_entry = self.journal_entry_model.get_journal_entry(new_entry_id)
                new_number = new_entry['entry_number'] if new_entry else new_entry_id

                messagebox.showinfo(
                    "Success",
                    f"Entry duplicated successfully!\n\n"
                    f"New entry number: {new_number}"
                )
                self.load_journal_entries()  # Refresh the list
                self.status_var.set(f"Entry {entry_number} duplicated as {new_number}")
            else:
                messagebox.showerror("Error", "Failed to duplicate entry")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to duplicate entry: {str(e)}")

    def reverse_selected_entry(self):
        """Create a reversal entry for the selected journal entry"""
        selection = self.journal_tree.selection()
        if not selection:
            messagebox.showwarning(
                "Warning",
                "Please select a journal entry to reverse"
            )
            return

        try:
            # Get the selected entry
            item = selection[0]
            entry_number = self.journal_tree.item(item)['values'][0]

            # Find the entry by entry number
            entries = self.journal_entry_model.get_all_journal_entries()
            selected_entry = None
            for entry in entries:
                if entry['entry_number'] == entry_number:
                    selected_entry = entry
                    break

            if not selected_entry:
                messagebox.showerror("Error", "Journal entry not found")
                return

            # Check if entry is already reversed
            entry_details = self.journal_entry_model.get_journal_entry(
                selected_entry['id']
            )
            if entry_details and entry_details.get('status') == 'reversed':
                messagebox.showwarning(
                    "Already Reversed",
                    "This entry has already been reversed."
                )
                return

            # Confirm reversal
            if not messagebox.askyesno(
                "Confirm Reversal",
                f"Create a reversal entry for {entry_number}?\n\n"
                "This will create a new entry with debits and credits swapped, "
                "effectively undoing the original entry.\n\n"
                "The original entry will be marked as 'Reversed'."
            ):
                return

            # Create reversal entry
            reversal_id = self.journal_entry_model.create_reversal_entry(
                selected_entry['id'],
                reversal_date=datetime.now().strftime("%Y-%m-%d"),
                description=f"Reversal of {entry_number}"
            )

            if reversal_id:
                reversal_entry = self.journal_entry_model.get_journal_entry(reversal_id)
                reversal_number = reversal_entry['entry_number'] if reversal_entry \
                    else reversal_id

                messagebox.showinfo(
                    "Success",
                    f"Reversal entry created!\n\n"
                    f"Reversal entry number: {reversal_number}\n"
                    f"Original entry {entry_number} is now marked as Reversed."
                )
                self.load_journal_entries()  # Refresh the list
                self.status_var.set(
                    f"Entry {entry_number} reversed with {reversal_number}"
                )
            else:
                messagebox.showerror("Error", "Failed to create reversal entry")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to reverse entry: {str(e)}")
