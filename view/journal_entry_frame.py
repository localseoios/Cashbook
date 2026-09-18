"""
Enhanced Journal Entry Frame with professional accounting features:
- Edit existing entries
- Draft/Posted status workflow
- Templates support
- Account numbers and type hints
- Duplicate and Reversal entries
"""
import logging
logger = logging.getLogger(__name__)
import datetime
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.account import Account
from model.category import Category
from model.journal_entry import JournalEntry
from view.components.date_picker import DatePicker


class JournalEntryFrame(ttk.Frame):
    """Enhanced journal entry frame with professional accounting features"""

    def __init__(self, parent, company_name, db_path, close_callback,
                 edit_entry_id=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.edit_entry_id = edit_entry_id  # If set, we're editing
        self.title = f"Journal Entry - {company_name}"

        from utils.currency_utils import get_currency_symbol
        self.currency_symbol = get_currency_symbol(self.db_path)

        # Create models
        self.account_model = Account(self.db_path)
        self.category_model = Category(self.db_path)
        self.journal_entry_model = JournalEntry(self.db_path)

        # Entry lines
        self.entry_lines = []
        self.next_line_id = 1

        # Load data
        self._load_accounts()
        self._load_categories()
        self._load_templates()

        self.create_widgets()

        # If editing, load the existing entry
        if self.edit_entry_id:
            self._load_existing_entry()

    def _load_accounts(self):
        """Load accounts with account numbers for display"""
        accounts = self.account_model.get_all_accounts()
        self.accounts = accounts
        self.account_map = {}
        self.account_display_list = []

        for acc in accounts:
            # Format: "1010 - Cash" or just name if no account number
            acc_num = acc.get('account_number', '')
            if acc_num:
                display = f"{acc_num} - {acc['name']}"
            else:
                display = acc['name']

            # Truncate long display names
            if len(display) > 40:
                display = display[:37] + "..."

            self.account_display_list.append(display)
            self.account_map[display] = {
                'id': acc['id'],
                'name': acc['name'],
                'classification': acc.get('classification', ''),
                'account_number': acc_num
            }

    def _load_categories(self):
        """Load categories"""
        categories = self.category_model.get_all_categories()
        self.categories = categories
        self.category_names = ["None"] + [cat["name"] for cat in categories]
        self.category_map = {cat["name"]: cat["id"] for cat in categories}

    def _load_templates(self):
        """Load available templates"""
        self.templates = self.journal_entry_model.get_all_templates()
        self.template_names = ["-- Select Template --"] + \
            [t['name'] for t in self.templates]
        self.template_map = {t['name']: t['id'] for t in self.templates}

    def create_widgets(self):
        """Create the UI widgets"""
        # Main frame
        main_frame = ttk.Frame(self, padding=15)
        main_frame.pack(fill="both", expand=True)

        # Header with title, status, and buttons
        self._create_header(main_frame)

        # Template selection (for new entries)
        if not self.edit_entry_id:
            self._create_template_section(main_frame)

        # Journal entry form
        self._create_form_section(main_frame)

        # Journal lines
        self._create_lines_section(main_frame)

        # Totals frame
        self._create_totals_section(main_frame)

        # Action buttons
        self._create_action_buttons(main_frame)

        # Status bar
        self._create_status_bar(main_frame)

        # Add initial journal lines
        if not self.edit_entry_id:
            self.add_journal_line()
            self.add_journal_line()

    def _create_header(self, parent):
        """Create header with title and status"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 15))

        # Title
        title_text = "Edit Journal Entry" if self.edit_entry_id \
            else "New Journal Entry"
        title_label = ttk.Label(
            header_frame,
            text=title_text,
            font=("TkDefaultFont", 16, "bold")
        )
        title_label.pack(side="left")

        # Status badge for editing
        if self.edit_entry_id:
            self.status_badge = ttk.Label(
                header_frame,
                text="DRAFT",
                font=("TkDefaultFont", 10, "bold"),
                foreground="orange"
            )
            self.status_badge.pack(side="left", padx=15)

        # Close button
        close_button = ttk.Button(
            header_frame,
            text="Close",
            command=self.close_callback,
            bootstyle=DANGER
        )
        close_button.pack(side="right")

        # Help button
        help_button = ttk.Button(
            header_frame,
            text="Help",
            command=self._show_help,
            bootstyle="info-outline"
        )
        help_button.pack(side="right", padx=5)

    def _create_template_section(self, parent):
        """Create template selection section"""
        template_frame = ttk.Frame(parent)
        template_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            template_frame,
            text="Quick Entry:",
            font=("TkDefaultFont", 10, "bold")
        ).pack(side="left")

        self.template_var = tk.StringVar(value="-- Select Template --")
        template_combo = ttk.Combobox(
            template_frame,
            textvariable=self.template_var,
            values=self.template_names,
            width=30,
            state="readonly"
        )
        template_combo.pack(side="left", padx=10)
        template_combo.bind("<<ComboboxSelected>>", self._on_template_selected)

        # Save as template button
        ttk.Button(
            template_frame,
            text="Save as Template",
            command=self._save_as_template,
            bootstyle="outline"
        ).pack(side="right")

    def _create_form_section(self, parent):
        """Create the journal entry form section"""
        form_frame = ttk.Labelframe(
            parent,
            text="Entry Details",
            padding=10
        )
        form_frame.pack(fill="x", pady=(0, 15))

        # Row 1: Date, Reference, Status
        row1 = ttk.Frame(form_frame)
        row1.pack(fill="x", pady=5)

        # Date
        ttk.Label(row1, text="Date:", width=10).pack(side="left")
        date_frame = ttk.Frame(row1)
        date_frame.pack(side="left")
        self.date_picker = DatePicker(date_frame)

        # Reference
        ttk.Label(row1, text="Reference:", width=12).pack(side="left", padx=(20, 0))
        self.reference_var = tk.StringVar()
        ttk.Entry(
            row1,
            textvariable=self.reference_var,
            width=20
        ).pack(side="left")

        # Status (for new entries)
        if not self.edit_entry_id:
            ttk.Label(row1, text="Save as:", width=10).pack(side="left", padx=(20, 0))
            self.save_as_draft_var = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                row1,
                text="Draft",
                variable=self.save_as_draft_var,
                bootstyle="info-round-toggle"
            ).pack(side="left")

        # Row 2: Description
        row2 = ttk.Frame(form_frame)
        row2.pack(fill="x", pady=5)

        ttk.Label(row2, text="Description:", width=10).pack(side="left")
        self.description_var = tk.StringVar()
        ttk.Entry(
            row2,
            textvariable=self.description_var,
            width=70
        ).pack(side="left", fill="x", expand=True)

        # Row 3: Memo (optional)
        row3 = ttk.Frame(form_frame)
        row3.pack(fill="x", pady=5)

        ttk.Label(row3, text="Memo:", width=10).pack(side="left")
        self.memo_var = tk.StringVar()
        ttk.Entry(
            row3,
            textvariable=self.memo_var,
            width=70
        ).pack(side="left", fill="x", expand=True)

    def _create_lines_section(self, parent):
        """Create the journal lines section"""
        lines_frame = ttk.Labelframe(
            parent,
            text="Journal Lines",
            padding=10
        )
        lines_frame.pack(fill="both", expand=True)

        # Column headers with hints
        headers_frame = ttk.Frame(lines_frame)
        headers_frame.pack(fill="x", pady=(0, 5))

        # Header labels with widths matching entry fields
        headers = [
            ("Account", 25, "Account (Number - Name)"),
            ("Type", 8, "Dr/Cr"),
            ("Description", 25, "Line description"),
            ("Category", 15, "Optional category"),
            ("Debit", 12, "Debit amount"),
            ("Credit", 12, "Credit amount"),
            ("", 5, "")
        ]

        for text, width, tooltip in headers:
            lbl = ttk.Label(
                headers_frame,
                text=text,
                width=width,
                font=("TkDefaultFont", 9, "bold")
            )
            lbl.pack(side="left", padx=2)

        # Scrollable lines container
        canvas_frame = ttk.Frame(lines_frame)
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_frame, highlightthickness=0, height=200)
        scrollbar = ttk.Scrollbar(
            canvas_frame,
            orient="vertical",
            command=self.canvas.yview
        )

        self.lines_container = ttk.Frame(self.canvas)
        self.lines_container.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas.create_window((0, 0), window=self.lines_container, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Add line button
        btn_frame = ttk.Frame(lines_frame)
        btn_frame.pack(fill="x", pady=(10, 0))

        ttk.Button(
            btn_frame,
            text="+ Add Line",
            command=self.add_journal_line,
            bootstyle=SUCCESS
        ).pack(side="left")

        ttk.Button(
            btn_frame,
            text="Clear All Lines",
            command=self._clear_all_lines,
            bootstyle="secondary-outline"
        ).pack(side="left", padx=10)

    def _create_totals_section(self, parent):
        """Create the totals section"""
        totals_frame = ttk.Frame(parent)
        totals_frame.pack(fill="x", pady=10)

        # Spacer to align with debit/credit columns
        ttk.Label(totals_frame, text="", width=60).pack(side="left")

        # Totals label
        ttk.Label(
            totals_frame,
            text="Totals:",
            font=("TkDefaultFont", 10, "bold")
        ).pack(side="left", padx=5)

        # Debit total
        self.debit_total_var = tk.StringVar(value=f"{self.currency_symbol}0.00")
        ttk.Label(
            totals_frame,
            textvariable=self.debit_total_var,
            width=12,
            font=("TkDefaultFont", 10, "bold"),
            foreground="blue"
        ).pack(side="left", padx=5)

        # Credit total
        self.credit_total_var = tk.StringVar(value=f"{self.currency_symbol}0.00")
        ttk.Label(
            totals_frame,
            textvariable=self.credit_total_var,
            width=12,
            font=("TkDefaultFont", 10, "bold"),
            foreground="blue"
        ).pack(side="left", padx=5)

        # Balance indicator
        self.balance_frame = ttk.Frame(totals_frame)
        self.balance_frame.pack(side="right", padx=10)

        self.balance_indicator = ttk.Label(
            self.balance_frame,
            text="Not Balanced",
            font=("TkDefaultFont", 10, "bold"),
            foreground="red"
        )
        self.balance_indicator.pack()

        self.difference_var = tk.StringVar(value=f"Difference: {self.currency_symbol}0.00")
        ttk.Label(
            self.balance_frame,
            textvariable=self.difference_var,
            font=("TkDefaultFont", 9)
        ).pack()

    def _create_action_buttons(self, parent):
        """Create action buttons"""
        buttons_frame = ttk.Frame(parent)
        buttons_frame.pack(fill="x", pady=10)

        # Left side - Save buttons
        left_buttons = ttk.Frame(buttons_frame)
        left_buttons.pack(side="left")

        if self.edit_entry_id:
            # Update button for editing
            ttk.Button(
                left_buttons,
                text="Update Entry",
                command=self._update_entry,
                bootstyle=SUCCESS,
                width=15
            ).pack(side="left", padx=(0, 5))

            # Post button (if draft)
            ttk.Button(
                left_buttons,
                text="Post Entry",
                command=self._post_entry,
                bootstyle=PRIMARY,
                width=12
            ).pack(side="left", padx=5)
        else:
            # Save button for new entries
            ttk.Button(
                left_buttons,
                text="Save Entry",
                command=self.save_journal_entry,
                bootstyle=SUCCESS,
                width=15
            ).pack(side="left", padx=(0, 5))

        # Clear button
        ttk.Button(
            left_buttons,
            text="Clear Form",
            command=self.clear_form,
            bootstyle=SECONDARY,
            width=12
        ).pack(side="left", padx=5)

    def _create_status_bar(self, parent):
        """Create status bar"""
        self.status_var = tk.StringVar(value="Ready - Enter journal entry details")
        status_bar = ttk.Label(
            parent,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=5
        )
        status_bar.pack(fill="x", pady=(10, 0))

    def add_journal_line(self):
        """Add a new journal line to the form"""
        line_id = self.next_line_id
        self.next_line_id += 1

        line_frame = ttk.Frame(self.lines_container)
        line_frame.pack(fill="x", pady=2)

        # Account dropdown with account numbers
        account_var = tk.StringVar()
        account_combo = ttk.Combobox(
            line_frame,
            textvariable=account_var,
            values=self.account_display_list,
            width=25,
            state="readonly"
        )
        account_combo.pack(side="left", padx=2)

        # Bind account selection to show type hint
        account_combo.bind(
            "<<ComboboxSelected>>",
            lambda e, av=account_var, lf=line_frame:
                self._on_account_selected(av, lf)
        )

        # Account type hint (Dr/Cr)
        type_var = tk.StringVar(value="")
        type_label = ttk.Label(
            line_frame,
            textvariable=type_var,
            width=8,
            foreground="gray"
        )
        type_label.pack(side="left", padx=2)

        # Description
        description_var = tk.StringVar()
        ttk.Entry(
            line_frame,
            textvariable=description_var,
            width=25
        ).pack(side="left", padx=2)

        # Category dropdown
        category_var = tk.StringVar(value="None")
        ttk.Combobox(
            line_frame,
            textvariable=category_var,
            values=self.category_names,
            width=15,
            state="readonly"
        ).pack(side="left", padx=2)

        # Debit amount
        debit_var = tk.StringVar()
        debit_entry = ttk.Entry(
            line_frame,
            textvariable=debit_var,
            width=12,
            justify="right"
        )
        debit_entry.pack(side="left", padx=2)

        # Credit amount
        credit_var = tk.StringVar()
        credit_entry = ttk.Entry(
            line_frame,
            textvariable=credit_var,
            width=12,
            justify="right"
        )
        credit_entry.pack(side="left", padx=2)

        # Delete button
        delete_button = ttk.Button(
            line_frame,
            text="X",
            command=lambda lid=line_id: self.delete_journal_line(lid),
            bootstyle=DANGER,
            width=3
        )
        delete_button.pack(side="left", padx=2)

        # Add trace to update totals
        debit_var.trace_add("write", lambda *args: self.update_totals())
        credit_var.trace_add("write", lambda *args: self.update_totals())

        # Mutual exclusion: clear credit when debit entered and vice versa
        debit_var.trace_add(
            "write",
            lambda *args, dv=debit_var, cv=credit_var:
                self._handle_debit_credit_exclusion(dv, cv, 'debit')
        )
        credit_var.trace_add(
            "write",
            lambda *args, dv=debit_var, cv=credit_var:
                self._handle_debit_credit_exclusion(dv, cv, 'credit')
        )

        # Store line data
        line_data = {
            "id": line_id,
            "frame": line_frame,
            "account_var": account_var,
            "type_var": type_var,
            "description_var": description_var,
            "category_var": category_var,
            "debit_var": debit_var,
            "credit_var": credit_var
        }

        self.entry_lines.append(line_data)

        # Update canvas scroll region
        self.lines_container.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_account_selected(self, account_var, line_frame):
        """Handle account selection - show type hint"""
        account_display = account_var.get()
        if account_display in self.account_map:
            acc_info = self.account_map[account_display]
            classification = acc_info.get('classification', '')

            # Find the type_var for this line
            for line in self.entry_lines:
                if line['account_var'] is account_var:
                    if classification in ['Asset', 'Expense']:
                        line['type_var'].set("(Debit)")
                    elif classification in ['Liability', 'Equity', 'Revenue']:
                        line['type_var'].set("(Credit)")
                    else:
                        line['type_var'].set("")
                    break

    def _handle_debit_credit_exclusion(self, debit_var, credit_var, changed):
        """Ensure only debit or credit is entered, not both - clear the
        other field as soon as the user starts typing in this one.

        Each var's own trace re-enters this method when .set("") clears
        it below, but that re-entrant call's own condition is then false
        (the field it's checking is now empty), so this always settles
        after one bounce - no explicit re-entrancy guard needed.
        """
        if changed == 'debit':
            if debit_var.get().strip() and credit_var.get().strip():
                credit_var.set("")
        else:
            if credit_var.get().strip() and debit_var.get().strip():
                debit_var.set("")

    def delete_journal_line(self, line_id):
        """Delete a journal line"""
        for i, line in enumerate(self.entry_lines):
            if line["id"] == line_id:
                line["frame"].destroy()
                self.entry_lines.pop(i)
                break

        self.update_totals()
        self.lines_container.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _clear_all_lines(self):
        """Clear all journal lines"""
        if messagebox.askyesno("Confirm", "Clear all journal lines?"):
            for line in self.entry_lines:
                line["frame"].destroy()
            self.entry_lines = []
            self.add_journal_line()
            self.add_journal_line()
            self.update_totals()

    def update_totals(self):
        """Update the debit and credit totals"""
        debit_total = 0.0
        credit_total = 0.0

        for line in self.entry_lines:
            try:
                debit_str = line["debit_var"].get().strip()
                if debit_str:
                    debit_total += float(debit_str)
            except ValueError:
                pass

            try:
                credit_str = line["credit_var"].get().strip()
                if credit_str:
                    credit_total += float(credit_str)
            except ValueError:
                pass

        # Update displays
        self.debit_total_var.set(f"{self.currency_symbol}{debit_total:,.2f}")
        self.credit_total_var.set(f"{self.currency_symbol}{credit_total:,.2f}")

        # Calculate difference and update balance indicator
        difference = debit_total - credit_total

        if abs(difference) < 0.01:
            self.balance_indicator.configure(
                text="BALANCED",
                foreground="green"
            )
            self.difference_var.set("Entry is balanced")
            self.status_var.set("Entry is balanced - Ready to save")
        else:
            self.balance_indicator.configure(
                text="NOT BALANCED",
                foreground="red"
            )
            self.difference_var.set(f"Difference: {self.currency_symbol}{difference:,.2f}")
            self.status_var.set(
                f"Entry not balanced - Difference: {self.currency_symbol}{difference:,.2f}"
            )

    def validate_form(self):
        """Validate the journal entry form"""
        # Check date
        if not self.date_picker.get_date():
            messagebox.showerror("Validation Error", "Please enter a valid date")
            return False

        # Check description
        if not self.description_var.get().strip():
            messagebox.showerror(
                "Validation Error",
                "Please enter a description"
            )
            return False

        # Check if there are any valid lines
        valid_lines = 0
        debit_total = 0.0
        credit_total = 0.0

        for line in self.entry_lines:
            account = line["account_var"].get()
            debit_str = line["debit_var"].get().strip()
            credit_str = line["credit_var"].get().strip()

            if not account:
                continue

            # Validate amounts
            debit_amount = 0.0
            credit_amount = 0.0

            if debit_str:
                try:
                    debit_amount = float(debit_str)
                except ValueError:
                    messagebox.showerror(
                        "Validation Error",
                        f"Invalid debit amount: {debit_str}"
                    )
                    return False

            if credit_str:
                try:
                    credit_amount = float(credit_str)
                except ValueError:
                    messagebox.showerror(
                        "Validation Error",
                        f"Invalid credit amount: {credit_str}"
                    )
                    return False

            # Check that line has either debit or credit, not both
            if debit_amount > 0 and credit_amount > 0:
                messagebox.showerror(
                    "Validation Error",
                    "A line cannot have both debit and credit amounts.\n"
                    f"Account: {account}"
                )
                return False

            if debit_amount > 0 or credit_amount > 0:
                valid_lines += 1
                debit_total += debit_amount
                credit_total += credit_amount

        if valid_lines < 2:
            messagebox.showerror(
                "Validation Error",
                "A journal entry must have at least 2 lines with amounts"
            )
            return False

        # Check balance
        if abs(debit_total - credit_total) > 0.01:
            messagebox.showerror(
                "Validation Error",
                f"Debits ({self.currency_symbol}{debit_total:,.2f}) must equal "
                f"Credits ({self.currency_symbol}{credit_total:,.2f})"
            )
            return False

        return True

    def _get_lines_data(self):
        """Get lines data for saving"""
        lines = []
        for line in self.entry_lines:
            account_display = line["account_var"].get()
            if not account_display:
                continue

            if account_display not in self.account_map:
                continue

            account_id = self.account_map[account_display]['id']
            description = line["description_var"].get().strip()
            category_name = line["category_var"].get()
            category_id = None
            if category_name and category_name != "None":
                category_id = self.category_map.get(category_name)

            debit_str = line["debit_var"].get().strip()
            credit_str = line["credit_var"].get().strip()

            debit_amount = float(debit_str) if debit_str else 0.0
            credit_amount = float(credit_str) if credit_str else 0.0

            if debit_amount > 0 or credit_amount > 0:
                lines.append({
                    'account_id': account_id,
                    'description': description,
                    'debit_amount': debit_amount,
                    'credit_amount': credit_amount,
                    'category_id': category_id
                })

        return lines

    def save_journal_entry(self):
        """Save the journal entry"""
        try:
            if not self.validate_form():
                return

            date = self.date_picker.get_date()
            reference = self.reference_var.get().strip()
            description = self.description_var.get().strip()
            memo = self.memo_var.get().strip()
            lines = self._get_lines_data()

            # Determine status
            status = JournalEntry.STATUS_DRAFT if self.save_as_draft_var.get() \
                else JournalEntry.STATUS_POSTED

            # Create the entry
            entry_id = self.journal_entry_model.create_journal_entry(
                date=date.strftime("%Y-%m-%d"),
                description=description,
                lines=lines,
                reference=reference,
                tags="",
                created_by="admin",
                status=status
            )

            if entry_id:
                # Update memo if provided
                if memo:
                    self.journal_entry_model.update_journal_entry(
                        entry_id,
                        memo=memo
                    )

                entry = self.journal_entry_model.get_journal_entry(entry_id)
                entry_number = entry['entry_number'] if entry else str(entry_id)

                status_text = "as Draft" if status == JournalEntry.STATUS_DRAFT \
                    else ""

                messagebox.showinfo(
                    "Success",
                    f"Journal entry {entry_number} saved {status_text}!"
                )
                self.clear_form()
                self.status_var.set(f"Entry {entry_number} saved successfully")
            else:
                messagebox.showerror("Error", "Failed to save journal entry")

        except Exception as e:
            logger.exception("Failed to save")

            messagebox.showerror("Error", "Could not save. Please try again.")

    def _save_form_changes(self):
        """Validate and persist the current form state to self.edit_entry_id.

        Shared by _update_entry() and _post_entry() so posting can never
        act on stale saved data while the form itself holds unsaved edits
        - it always saves the current form first, exactly like clicking
        Update Entry would.

        Returns True on success. Returns False if validation failed (no
        dialog shown here - validate_form() already showed one) or the
        save itself errored (an error dialog is shown here in that case).
        """
        if not self.validate_form():
            return False

        try:
            date = self.date_picker.get_date()
            reference = self.reference_var.get().strip()
            description = self.description_var.get().strip()
            memo = self.memo_var.get().strip()
            lines = self._get_lines_data()

            self.journal_entry_model.update_journal_entry(
                self.edit_entry_id,
                date=date.strftime("%Y-%m-%d"),
                description=description,
                lines=lines,
                reference=reference,
                memo=memo
            )
            return True

        except Exception as e:
            logger.exception("Failed to update")

            messagebox.showerror("Error", "Could not update. Please try again.")
            return False

    def _update_entry(self):
        """Update an existing journal entry"""
        if not self.edit_entry_id:
            return

        if not self._save_form_changes():
            return

        entry = self.journal_entry_model.get_journal_entry(self.edit_entry_id)
        entry_number = entry['entry_number'] if entry else str(self.edit_entry_id)

        messagebox.showinfo(
            "Success",
            f"Journal entry {entry_number} updated successfully!"
        )
        self.status_var.set(f"Entry {entry_number} updated")

    def _post_entry(self):
        """Save any in-progress form edits, then post the entry.

        Posting used to read self.edit_entry_id straight from the
        database without saving first, so editing lines and clicking
        Post Entry (instead of Update Entry first) posted the old saved
        data and silently discarded the user's edits.
        """
        if not self.edit_entry_id:
            return

        if not self._save_form_changes():
            return

        try:
            self.journal_entry_model.post_entry(
                self.edit_entry_id,
                approved_by="admin"
            )

            entry = self.journal_entry_model.get_journal_entry(self.edit_entry_id)
            entry_number = entry['entry_number'] if entry else str(self.edit_entry_id)

            self.status_badge.configure(text="POSTED", foreground="green")

            messagebox.showinfo(
                "Success",
                f"Journal entry {entry_number} has been posted!"
            )

        except Exception as e:
            logger.exception("Failed to post")

            messagebox.showerror("Error", "Could not post entry. Please try again.")

    def _load_existing_entry(self):
        """Load an existing entry for editing"""
        entry = self.journal_entry_model.get_journal_entry(self.edit_entry_id)
        if not entry:
            messagebox.showerror("Error", "Entry not found")
            return

        # Set form fields
        try:
            date = datetime.datetime.strptime(entry['date'], "%Y-%m-%d").date()
            self.date_picker.set_date(date)
        except Exception:
            pass

        self.reference_var.set(entry.get('reference', '') or '')
        self.description_var.set(entry.get('description', ''))
        self.memo_var.set(entry.get('memo', '') or '')

        # Update status badge
        status = entry.get('status', 'posted')
        if status == JournalEntry.STATUS_DRAFT:
            self.status_badge.configure(text="DRAFT", foreground="orange")
        elif status == JournalEntry.STATUS_POSTED:
            self.status_badge.configure(text="POSTED", foreground="green")
        elif status == JournalEntry.STATUS_REVERSED:
            self.status_badge.configure(text="REVERSED", foreground="red")

        # Load lines
        for line_data in entry['lines']:
            self.add_journal_line()
            line = self.entry_lines[-1]

            # Find account display name
            for display, info in self.account_map.items():
                if info['id'] == line_data['account_id']:
                    line['account_var'].set(display)
                    self._on_account_selected(line['account_var'], line['frame'])
                    break

            line['description_var'].set(line_data.get('description', ''))

            # Set category
            if line_data.get('category_name'):
                line['category_var'].set(line_data['category_name'])

            # Set amounts
            if line_data.get('debit_amount', 0) > 0:
                line['debit_var'].set(f"{line_data['debit_amount']:.2f}")
            if line_data.get('credit_amount', 0) > 0:
                line['credit_var'].set(f"{line_data['credit_amount']:.2f}")

        self.update_totals()

    def _on_template_selected(self, event=None):
        """Handle template selection"""
        template_name = self.template_var.get()
        if template_name == "-- Select Template --":
            return

        if template_name not in self.template_map:
            return

        template_id = self.template_map[template_name]
        template = self.journal_entry_model.get_template(template_id)

        if not template:
            return

        # Clear current lines
        for line in self.entry_lines:
            line["frame"].destroy()
        self.entry_lines = []

        # Set description
        if template.get('default_description'):
            self.description_var.set(template['default_description'])

        # Add template lines
        for tl in template['lines']:
            self.add_journal_line()
            line = self.entry_lines[-1]

            # Find account display name
            for display, info in self.account_map.items():
                if info['id'] == tl['account_id']:
                    line['account_var'].set(display)
                    self._on_account_selected(line['account_var'], line['frame'])
                    break

            line['description_var'].set(tl.get('description', ''))

            # Set amounts (if not variable)
            if tl.get('debit_amount', 0) > 0 and not tl.get('is_debit_variable'):
                line['debit_var'].set(f"{tl['debit_amount']:.2f}")
            if tl.get('credit_amount', 0) > 0 and not tl.get('is_credit_variable'):
                line['credit_var'].set(f"{tl['credit_amount']:.2f}")

        self.update_totals()
        self.status_var.set(f"Loaded template: {template_name}")

    def _save_as_template(self):
        """Save current entry as a template"""
        lines = self._get_lines_data()
        if not lines:
            messagebox.showwarning(
                "Warning",
                "Please add some journal lines first"
            )
            return

        # Ask for template name
        dialog = tk.Toplevel(self)
        dialog.title("Save as Template")
        dialog.geometry("400x200")
        dialog.transient(self)
        dialog.grab_set()

        def _close_tmpl():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_tmpl)
        dialog.bind("<Escape>", lambda e: _close_tmpl())

        frame = ttk.Frame(dialog, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Template Name:",
            font=("TkDefaultFont", 10, "bold")
        ).pack(anchor="w")

        name_var = tk.StringVar()
        name_entry = ttk.Entry(frame, textvariable=name_var, width=40)
        name_entry.pack(fill="x", pady=(5, 10))

        ttk.Label(
            frame,
            text="Description:",
            font=("TkDefaultFont", 10, "bold")
        ).pack(anchor="w")

        desc_var = tk.StringVar()
        ttk.Entry(frame, textvariable=desc_var, width=40).pack(
            fill="x", pady=(5, 10)
        )

        def save():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Warning", "Please enter a template name")
                return

            try:
                template_lines = []
                for line_data in lines:
                    template_lines.append({
                        'account_id': line_data['account_id'],
                        'description': line_data.get('description', ''),
                        'debit_amount': line_data.get('debit_amount', 0.0),
                        'credit_amount': line_data.get('credit_amount', 0.0),
                        'category_id': line_data.get('category_id'),
                        'is_debit_variable': False,
                        'is_credit_variable': False
                    })

                self.journal_entry_model.create_template(
                    name=name,
                    description=desc_var.get().strip(),
                    lines=template_lines,
                    default_description=self.description_var.get().strip()
                )

                # Refresh templates
                self._load_templates()

                messagebox.showinfo("Success", f"Template '{name}' saved!")
                self.focus_set()
                dialog.destroy()

            except Exception as e:
                logger.exception("Failed to save template")

                messagebox.showerror("Error", "Could not save template. Please try again.")

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=10)

        ttk.Button(
            btn_frame,
            text="Save",
            command=save,
            bootstyle=SUCCESS
        ).pack(side="left", padx=5)

        ttk.Button(
            btn_frame,
            text="Cancel",
            command=_close_tmpl,
            bootstyle=SECONDARY
        ).pack(side="left")

        name_entry.focus_set()

    def clear_form(self):
        """Clear the form"""
        self.date_picker.set_date(datetime.date.today())
        self.reference_var.set("")
        self.description_var.set("")
        self.memo_var.set("")

        for line in self.entry_lines:
            line["frame"].destroy()
        self.entry_lines = []

        self.debit_total_var.set(f"{self.currency_symbol}0.00")
        self.credit_total_var.set(f"{self.currency_symbol}0.00")
        self.difference_var.set(f"Difference: {self.currency_symbol}0.00")
        self.balance_indicator.configure(text="Not Balanced", foreground="red")

        self.add_journal_line()
        self.add_journal_line()

        self.status_var.set("Form cleared")

    def _show_help(self):
        """Show help dialog"""
        help_text = """
JOURNAL ENTRY HELP

DOUBLE-ENTRY BASICS:
• Every transaction must have equal debits and credits
• Debits increase Asset and Expense accounts
• Credits increase Liability, Equity, and Revenue accounts

ACCOUNT TYPE HINTS:
• (Debit) - This account normally has a debit balance
• (Credit) - This account normally has a credit balance

USING TEMPLATES:
• Select a template from the dropdown to pre-fill common entries
• Save your own templates using "Save as Template"

KEYBOARD SHORTCUTS:
• Tab - Move between fields
• Enter - Add new line (when in last field)

STATUS:
• Draft - Entry is saved but not posted to accounts
• Posted - Entry is finalized and affects account balances
• Reversed - Entry has been reversed

TIPS:
• A journal entry must have at least 2 lines
• Each line can only have a debit OR credit, not both
• Use descriptive line descriptions for audit trail
        """

        dialog = tk.Toplevel(self)
        dialog.title("Journal Entry Help")
        dialog.geometry("500x500")
        dialog.transient(self)

        def _close_help():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_help)
        dialog.bind("<Escape>", lambda e: _close_help())

        text = tk.Text(dialog, wrap="word", padx=20, pady=20)
        text.insert("1.0", help_text.strip())
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)

        ttk.Button(
            dialog,
            text="Close",
            command=_close_help,
            bootstyle=SECONDARY
        ).pack(pady=10)
