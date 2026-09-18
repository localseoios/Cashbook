import logging
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

logger = logging.getLogger(__name__)
from ttkbootstrap.scrolled import ScrolledFrame

from model.client import Client
from model.invoice import Invoice
from model.invoice_payment import InvoicePayment
from model.invoice_template import InvoiceTemplate
from utils.email_service import EmailService
from utils.pdf_generator import InvoicePDFGenerator
from view.email_history_frame import EmailHistoryFrame
from view.email_settings_frame import EmailSettingsFrame
from view.email_templates_frame import EmailTemplatesFrame
from view.invoice_email_dialog import InvoiceEmailDialog
from view.invoice_entry_frame import InvoiceEntryFrame
from view.invoice_payment_frame import InvoicePaymentFrame
from view.invoice_template_frame import InvoiceTemplateFrame
from utils.responsive_utils import responsive_grid, responsive_pack
from view.dashboard_base import DashboardBase


class InvoiceDashboardFrame(DashboardBase):
    """Dashboard for managing invoices"""

    def __init__(self, parent, company_name, db_path, close_callback=None):
        super().__init__(parent, company_name, db_path, close_callback)
        self.title = f"Invoices - {company_name}"

        from utils.currency_utils import get_currency_symbol
        self.currency_symbol = get_currency_symbol(db_path)

        # Initialize models
        self.invoice_model = Invoice(db_path)
        self.client_model = Client(db_path)
        self.template_model = InvoiceTemplate(db_path)
        self.invoice_payment_model = InvoicePayment(db_path)
        self.email_service = EmailService(db_path)

        # Check for overdue invoices
        self.check_overdue_invoices()

        # Create UI
        self.create_widgets()

        # Load invoices
        self.load_invoices()

    def create_widgets(self):
        """Create the UI widgets"""
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header with title and close button
        header_frame = self.create_header(main_frame, "Invoice Management")

        # Row 1: Primary action buttons
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill="x", pady=(0, 5))

        new_invoice_button = ttk.Button(action_frame, text="Create New Invoice",
                                        command=self.create_invoice, bootstyle=SUCCESS)
        new_invoice_button.pack(side="left", padx=(0, 10))

        templates_button = ttk.Button(action_frame, text="Templates",
                                      command=self.manage_templates, bootstyle=INFO)
        templates_button.pack(side="left", padx=(0, 10))

        # Email actions grouped in a menubutton
        email_mb = ttk.Menubutton(action_frame, text="Email", bootstyle="info-outline")
        email_menu = tk.Menu(email_mb, tearoff=0)
        email_menu.add_command(label="Email Settings", command=self.open_email_settings)
        email_menu.add_command(label="Email Templates", command=self.open_email_templates)
        email_menu.add_command(label="Email History", command=self.open_email_history)
        email_mb["menu"] = email_menu
        email_mb.pack(side="left", padx=(0, 10))

        # Row 2: Search and filters
        search_filter_frame = ttk.Frame(main_frame)
        search_filter_frame.pack(fill="x", pady=(0, 10))

        # Search box
        ttk.Label(search_filter_frame, text="Search:").pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_filter_frame, textvariable=self.search_var, width=20)
        search_entry.pack(side="left", padx=(0, 5))
        search_entry.bind("<Return>", lambda e: self.search_invoices())

        search_button = ttk.Button(search_filter_frame, text="Search",
                                   command=self.search_invoices, bootstyle=INFO)
        search_button.pack(side="left", padx=(0, 15))

        # Status filter
        ttk.Label(search_filter_frame, text="Status:").pack(side="left", padx=(0, 5))

        self.status_var = tk.StringVar(value="all")
        status_values = ["all", Invoice.STATUS_DRAFT, Invoice.STATUS_SENT,
                         Invoice.STATUS_PAID, Invoice.STATUS_OVERDUE,
                         Invoice.STATUS_CANCELLED]

        status_combobox = ttk.Combobox(search_filter_frame, textvariable=self.status_var,
                                       values=status_values, state="readonly", width=12)
        status_combobox.pack(side="left", padx=(0, 15))

        # Date range filter
        ttk.Label(search_filter_frame, text="Date:").pack(side="left", padx=(0, 5))

        self.date_filter_var = tk.StringVar(value="all")
        date_values = ["all", "this_month", "last_month", "this_year", "overdue"]
        date_labels = ["All Dates", "This Month", "Last Month", "This Year", "Overdue"]

        date_dropdown = ttk.Combobox(search_filter_frame, textvariable=self.date_filter_var,
                                     values=date_labels, state="readonly", width=12)
        date_dropdown.pack(side="left", padx=(0, 10))

        # Create mapping between labels and values
        self.date_filter_mapping = dict(zip(date_labels, date_values))

        # Apply/Reset filter buttons
        apply_filter_button = ttk.Button(search_filter_frame, text="Apply",
                                         command=self.load_invoices, bootstyle=INFO)
        apply_filter_button.pack(side="left", padx=(0, 5))

        reset_filter_button = ttk.Button(search_filter_frame, text="Reset",
                                         command=self.reset_filters, bootstyle=SECONDARY)
        reset_filter_button.pack(side="left")

        # Create notebook for different invoice views
        self.invoice_notebook = ttk.Notebook(main_frame)
        self.invoice_notebook.pack(fill="both", expand=True)

        # Create frames for each tab
        all_invoices_tab = ttk.Frame(self.invoice_notebook)
        draft_tab = ttk.Frame(self.invoice_notebook)
        sent_tab = ttk.Frame(self.invoice_notebook)
        overdue_tab = ttk.Frame(self.invoice_notebook)

        # Add tabs to notebook
        self.invoice_notebook.add(all_invoices_tab, text="All Invoices")
        self.invoice_notebook.add(draft_tab, text="Draft")
        self.invoice_notebook.add(sent_tab, text="Sent")
        self.invoice_notebook.add(overdue_tab, text="Overdue")

        # Create treeview for each tab
        self.create_invoice_treeview(all_invoices_tab, "all")
        self.create_invoice_treeview(draft_tab, Invoice.STATUS_DRAFT)
        self.create_invoice_treeview(sent_tab, Invoice.STATUS_SENT)
        self.create_invoice_treeview(overdue_tab, Invoice.STATUS_OVERDUE)

        # Bind tab change event
        self.invoice_notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def create_invoice_treeview(self, parent, status):
        """Create a treeview for displaying invoices

        Args:
            parent: Parent widget
            status: Invoice status to filter by
        """
        # Create frame for treeview
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Create scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")

        # Create treeview
        columns = ("id", "invoice_number", "client", "issue_date", "due_date",
                   "status", "total_amount")

        # Style treeview headings for visual distinction
        style = ttk.Style()
        style.configure("Invoice.Treeview.Heading",
                        font=("TkDefaultFont", 10, "bold"),
                        background="#e0e0e0")

        treeview = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            style="Invoice.Treeview",
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )

        # Configure scrollbars
        scrollbar_y.configure(command=treeview.yview)
        scrollbar_x.configure(command=treeview.xview)

        # Configure columns
        treeview.heading("id", text="ID")
        treeview.heading("invoice_number", text="Invoice #")
        treeview.heading("client", text="Client")
        treeview.heading("issue_date", text="Issue Date")
        treeview.heading("due_date", text="Due Date")
        treeview.heading("status", text="Status")
        treeview.heading("total_amount", text="Total")

        treeview.column("id", width=50, minwidth=30, stretch=False)
        treeview.column("invoice_number", width=100, minwidth=50, stretch=False)
        treeview.column("client", width=200, minwidth=80, stretch=True)
        treeview.column("issue_date", width=100, minwidth=50, stretch=False)
        treeview.column("due_date", width=100, minwidth=50, stretch=False)
        treeview.column("status", width=100, minwidth=50, stretch=False)
        treeview.column("total_amount", width=100, minwidth=50, anchor="e", stretch=False)

        # Pack treeview and scrollbars
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        treeview.pack(fill="both", expand=True)

        # Alternating row colors
        treeview.tag_configure("oddrow", background="#f9f9f9")
        treeview.tag_configure("evenrow", background="#ffffff")

        # Store treeview reference
        setattr(self, f"invoice_tree_{status}", treeview)

        # Bind events
        treeview.bind("<Double-1>", lambda e, s=status: self.on_invoice_double_click(e, s))
        treeview.bind("<Return>", lambda e, s=status: self.on_invoice_double_click(e, s))

        # Create context menu
        context_menu = tk.Menu(treeview, tearoff=0)
        context_menu.add_command(label="Edit Invoice",
                                 command=lambda s=status: self.edit_selected_invoice(s))
        context_menu.add_command(label="View/Print PDF",
                                 command=lambda s=status: self.generate_pdf(s))
        context_menu.add_command(label="Duplicate Invoice",
                                 command=lambda s=status: self.duplicate_invoice(s))
        context_menu.add_separator()

        # Email submenu
        email_menu = tk.Menu(context_menu, tearoff=0)
        email_menu.add_command(label="Send Invoice Email",
                               command=lambda s=status: self.send_invoice_email(s))
        email_menu.add_command(label="View Email History",
                               command=lambda s=status: self.view_email_history(s))
        context_menu.add_cascade(label="Email", menu=email_menu)

        context_menu.add_separator()

        # Payment options
        context_menu.add_command(label="Record Payment",
                                 command=lambda s=status: self.record_payment(s),
                                 foreground="#006400")
        context_menu.add_command(label="View Payment History",
                                 command=lambda s=status: self.view_payment_history(s))
        context_menu.add_separator()

        # Status options
        context_menu.add_command(label="Mark as Sent",
                                 command=lambda s=status: self.mark_as_sent(s))
        context_menu.add_command(label="Mark as Paid",
                                 command=lambda s=status: self.mark_as_paid(s))
        context_menu.add_command(label="Mark as Overdue",
                                 command=lambda s=status: self.mark_as_overdue(s))
        context_menu.add_separator()
        context_menu.add_command(label="Cancel Invoice",
                                 command=lambda s=status: self.cancel_invoice(s))

        # Store context menu reference
        setattr(self, f"context_menu_{status}", context_menu)

        # Bind right-click event
        treeview.bind("<Button-3>", lambda e, s=status: self.show_context_menu(e, s))
        treeview.bind("<Shift-F10>", lambda e, s=status: self.show_context_menu_keyboard(s))
        treeview.bind("<Menu>", lambda e, s=status: self.show_context_menu_keyboard(s))

    def load_invoices(self):
        """Load invoices into the treeviews"""
        # Get filter status
        filter_status = self.status_var.get()
        if filter_status == "all":
            filter_status = None

        # Get date filter
        date_filter = None
        if hasattr(self, 'date_filter_var'):
            date_label = self.date_filter_var.get()
            date_filter = self.date_filter_mapping.get(date_label)
            if date_filter == "all":
                date_filter = None

        # Get search term
        search_term = None
        if hasattr(self, 'search_var') and self.search_var.get():
            search_term = self.search_var.get()

        # Get all invoices
        invoices = self.invoice_model.get_all_invoices(status=filter_status)

        # Apply date filter if needed
        if date_filter:
            today = datetime.now().date()
            filtered_invoices = []

            for invoice in invoices:
                issue_date = datetime.strptime(invoice['issue_date'], "%Y-%m-%d").date()
                due_date = datetime.strptime(invoice['due_date'], "%Y-%m-%d").date()

                if date_filter == "this_month":
                    # This month
                    if issue_date.year == today.year and issue_date.month == today.month:
                        filtered_invoices.append(invoice)
                elif date_filter == "last_month":
                    # Last month
                    last_month = today.month - 1
                    year = today.year
                    if last_month == 0:
                        last_month = 12
                        year -= 1
                    if issue_date.year == year and issue_date.month == last_month:
                        filtered_invoices.append(invoice)
                elif date_filter == "this_year":
                    # This year
                    if issue_date.year == today.year:
                        filtered_invoices.append(invoice)
                elif date_filter == "overdue":
                    # Overdue
                    if due_date < today and invoice['status'] != Invoice.STATUS_PAID:
                        filtered_invoices.append(invoice)

            invoices = filtered_invoices

        # Apply search filter if needed
        if search_term:
            search_term = search_term.lower()
            filtered_invoices = []

            for invoice in invoices:
                # Search in invoice number, client name, and client company
                if (search_term in invoice['invoice_number'].lower() or
                    search_term in invoice.get('client_name', '').lower() or
                    search_term in invoice.get('client_company', '').lower() or
                    search_term in invoice.get('notes', '').lower() or
                        search_term in str(invoice['total_amount']).lower()):
                    filtered_invoices.append(invoice)

            invoices = filtered_invoices

        # Clear existing items in all treeviews
        for status in ["all", Invoice.STATUS_DRAFT, Invoice.STATUS_SENT, Invoice.STATUS_OVERDUE]:
            treeview = getattr(self, f"invoice_tree_{status}")
            for item in treeview.get_children():
                treeview.delete(item)

        # Show/hide empty state labels for all invoice treeviews
        def _update_invoice_empty_states():
            for status in ["all", Invoice.STATUS_DRAFT, Invoice.STATUS_SENT, Invoice.STATUS_OVERDUE]:
                treeview = getattr(self, f"invoice_tree_{status}")
                attr = f'_empty_label_{status}'
                if not treeview.get_children():
                    if not hasattr(self, attr) or not getattr(self, attr):
                        label = ttk.Label(
                            treeview.master,
                            text="No invoices found",
                            font=("", 11),
                            foreground="gray"
                        )
                        setattr(self, attr, label)
                    getattr(self, attr).place(relx=0.5, rely=0.5, anchor="center")
                else:
                    if hasattr(self, attr) and getattr(self, attr):
                        getattr(self, attr).place_forget()

        # Show message if no invoices found
        if not invoices:
            _update_invoice_empty_states()
            self._update_tab_counts()
            return

        # Add invoices to appropriate treeviews
        # Track row counters per treeview for alternating colors
        row_counters = {"all": 0, Invoice.STATUS_DRAFT: 0, Invoice.STATUS_SENT: 0, Invoice.STATUS_OVERDUE: 0}

        for invoice in invoices:
            # Format values
            client_name = invoice.get("client_name", "")
            if invoice.get("client_company"):
                client_name += f" ({invoice['client_company']})"

            # Format dates for display
            issue_date = invoice["issue_date"]
            due_date = invoice["due_date"]

            # Check payment status
            payment_status = ""
            if invoice["status"] == Invoice.STATUS_PAID:
                payment_status = "Paid "
            elif invoice["status"] == Invoice.STATUS_SENT:
                # Check if there are any partial payments
                try:
                    total_paid = self.invoice_payment_model.get_total_paid(invoice["id"])
                    if total_paid > 0:
                        payment_status = "Partial "
                except Exception:
                    pass

            # Add visual indicator for overdue invoices
            status_display = invoice["status"]
            if invoice["status"] == Invoice.STATUS_OVERDUE:
                status_display = "OVERDUE: " + status_display

            # Add payment status indicator
            if payment_status:
                status_display = payment_status + status_display

            # Format total amount
            total_amount = f"{self.currency_symbol}{invoice['total_amount']:.2f}"

            # Add remaining balance if partially paid
            try:
                if invoice["status"] in [Invoice.STATUS_SENT, Invoice.STATUS_OVERDUE]:
                    total_paid = self.invoice_payment_model.get_total_paid(invoice["id"])
                    if total_paid > 0:
                        remaining = invoice['total_amount'] - total_paid
                        total_amount = f"{self.currency_symbol}{remaining:.2f} (of {self.currency_symbol}{invoice['total_amount']:.2f})"
            except Exception:
                pass

            values = (
                invoice["id"],
                invoice["invoice_number"],
                client_name,
                issue_date,
                due_date,
                status_display,
                total_amount
            )

            # Add to all invoices treeview
            all_row_tag = "evenrow" if row_counters["all"] % 2 == 0 else "oddrow"
            row_counters["all"] += 1
            item_id = self.invoice_tree_all.insert("", "end", values=values, tags=(all_row_tag,))

            # Set tag for overdue invoices
            if invoice["status"] == Invoice.STATUS_OVERDUE:
                self.invoice_tree_all.tag_configure("overdue", foreground="#8b0000")
                self.invoice_tree_all.item(item_id, tags=(all_row_tag, "overdue"))

            # Add to status-specific treeview if applicable
            if invoice["status"] == Invoice.STATUS_DRAFT:
                draft_row_tag = "evenrow" if row_counters[Invoice.STATUS_DRAFT] % 2 == 0 else "oddrow"
                row_counters[Invoice.STATUS_DRAFT] += 1
                self.invoice_tree_draft.insert("", "end", values=values, tags=(draft_row_tag,))
            elif invoice["status"] == Invoice.STATUS_SENT:
                sent_row_tag = "evenrow" if row_counters[Invoice.STATUS_SENT] % 2 == 0 else "oddrow"
                row_counters[Invoice.STATUS_SENT] += 1
                item_id = self.invoice_tree_sent.insert("", "end", values=values, tags=(sent_row_tag,))

                # Check if due date is approaching (within 7 days)
                try:
                    due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
                    today = datetime.now().date()
                    days_until_due = (due_date_obj - today).days

                    if 0 < days_until_due <= 7:
                        self.invoice_tree_sent.tag_configure("approaching", foreground="orange")
                        self.invoice_tree_sent.item(item_id, tags=(sent_row_tag, "approaching"))
                except Exception:
                    pass

            elif invoice["status"] == Invoice.STATUS_OVERDUE:
                overdue_row_tag = "evenrow" if row_counters[Invoice.STATUS_OVERDUE] % 2 == 0 else "oddrow"
                row_counters[Invoice.STATUS_OVERDUE] += 1
                item_id = self.invoice_tree_overdue.insert("", "end", values=values, tags=(overdue_row_tag,))
                self.invoice_tree_overdue.tag_configure("overdue", foreground="#8b0000")
                self.invoice_tree_overdue.item(item_id, tags=(overdue_row_tag, "overdue"))

        self._update_tab_counts()
        _update_invoice_empty_states()

    def _update_tab_counts(self):
        """Update tab labels with item counts"""
        try:
            counts = {
                "all": len(self.invoice_tree_all.get_children()),
                "draft": len(self.invoice_tree_draft.get_children()),
                "sent": len(self.invoice_tree_sent.get_children()),
                "overdue": len(self.invoice_tree_overdue.get_children()),
            }
            self.invoice_notebook.tab(0, text=f"All Invoices ({counts['all']})")
            self.invoice_notebook.tab(1, text=f"Draft ({counts['draft']})")
            self.invoice_notebook.tab(2, text=f"Sent ({counts['sent']})")
            self.invoice_notebook.tab(3, text=f"Overdue ({counts['overdue']})")
        except Exception:
            pass

    def on_tab_changed(self, event):
        """Handle tab change event"""
        # Get the selected tab
        tab_id = self.invoice_notebook.index("current")

        # Update status filter based on selected tab
        if tab_id == 0:
            self.status_var.set("all")
        elif tab_id == 1:
            self.status_var.set(Invoice.STATUS_DRAFT)
        elif tab_id == 2:
            self.status_var.set(Invoice.STATUS_SENT)
        elif tab_id == 3:
            self.status_var.set(Invoice.STATUS_OVERDUE)

    def create_invoice(self):
        """Open the invoice entry form to create a new invoice"""
        self.open_screen(
            f"invoice_entry_{self.company_name}",
            InvoiceEntryFrame,
            self.company_name, self.db_path, self.return_to_invoices
        )

    def edit_selected_invoice(self, status):
        """Edit the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to edit.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        # Open invoice entry frame
        self.edit_invoice(invoice_id)

    def edit_invoice(self, invoice_id):
        """Open the invoice entry form to edit an existing invoice"""
        self.open_screen(
            f"invoice_entry_{self.company_name}_{invoice_id}",
            InvoiceEntryFrame,
            self.company_name, self.db_path, self.return_to_invoices, invoice_id
        )

    @property
    def dashboard_key(self):
        return f"invoice_dashboard_{self.company_name}"

    def load_data(self):
        self.load_invoices()

    def return_to_invoices(self):
        """Return to the invoice dashboard"""
        self.return_to_dashboard()

    def on_invoice_double_click(self, event, status):
        """Handle double click on invoice"""
        self.edit_selected_invoice(status)

    def show_context_menu(self, event, status):
        """Show context menu on right click"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")
        context_menu = getattr(self, f"context_menu_{status}")

        # Select the item under the cursor
        item = treeview.identify_row(event.y)
        if item:
            treeview.selection_set(item)
            # Clamp to screen bounds
            x, y = event.x_root, event.y_root
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            menu_w, menu_h = 200, 200
            if x + menu_w > screen_w:
                x = screen_w - menu_w
            if y + menu_h > screen_h:
                y = screen_h - menu_h
            context_menu.tk_popup(x, y)

    def show_context_menu_keyboard(self, status):
        """Show context menu via keyboard (Shift+F10 / Menu key)."""
        treeview = getattr(self, f"invoice_tree_{status}")
        context_menu = getattr(self, f"context_menu_{status}")

        selection = treeview.selection()
        if not selection:
            return "break"

        bbox = treeview.bbox(selection[0])
        if bbox:
            x = treeview.winfo_rootx() + bbox[0] + bbox[2] // 2
            y = treeview.winfo_rooty() + bbox[1] + bbox[3]
        else:
            x = treeview.winfo_rootx() + 40
            y = treeview.winfo_rooty() + 40

        # Clamp to screen bounds
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        context_menu.tk_popup(x, y)
        return "break"

    def update_invoice_status(self, status, new_status):
        """Update the status of the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice.")
            return

        # Get invoice ID and current status
        values = treeview.item(selected_item[0], "values")
        invoice_id = values[0]
        current_status = values[5]

        # Check if status change is valid
        if current_status == new_status:
            messagebox.showinfo("No Change", f"Invoice is already marked as {new_status}.")
            return

        # Confirm status change
        if not messagebox.askyesno("Confirm Status Change",
                                   f"Are you sure you want to mark this invoice as {new_status}?"):
            return

        # Update invoice status
        try:
            self.invoice_model.update_invoice_status(invoice_id, new_status)
            messagebox.showinfo("Success", f"Invoice status updated to {new_status}.")

            # Reload invoices
            self.load_invoices()
        except Exception as e:
            logger.exception("Failed to update invoice status")

            messagebox.showerror("Error", "Could not update invoice status. Please try again.")

    def mark_as_sent(self, status):
        """Mark the selected invoice as sent"""
        self.update_invoice_status(status, Invoice.STATUS_SENT)

    def mark_as_paid(self, status):
        """Mark the selected invoice as paid"""
        self.update_invoice_status(status, Invoice.STATUS_PAID)

    def mark_as_overdue(self, status):
        """Mark the selected invoice as overdue"""
        self.update_invoice_status(status, Invoice.STATUS_OVERDUE)

    def cancel_invoice(self, status):
        """Cancel the selected invoice"""
        self.update_invoice_status(status, Invoice.STATUS_CANCELLED)

    def record_payment(self, status):
        """Record a payment for the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to record payment.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        # Get invoice data
        invoice = self.invoice_model.get_by_id(invoice_id)
        if not invoice:
            messagebox.showerror("Error", f"Invoice with ID {invoice_id} not found")
            return

        # Check if invoice is in a valid state for payment
        if invoice['status'] == Invoice.STATUS_DRAFT:
            messagebox.showwarning("Invalid Status",
                                   "Cannot record payment for a draft invoice. Please mark it as sent first.")
            return

        if invoice['status'] == Invoice.STATUS_CANCELLED:
            messagebox.showwarning("Invalid Status", "Cannot record payment for a cancelled invoice.")
            return

        if invoice['status'] == Invoice.STATUS_PAID:
            # Check if there's any remaining balance
            remaining = self.invoice_payment_model.get_remaining_balance(invoice_id)
            if remaining <= 0:
                messagebox.showinfo("Fully Paid", "This invoice is already fully paid.")
                return

        # Open payment form
        self.open_payment_form(invoice_id)

    def open_payment_form(self, invoice_id):
        """Open the payment form for an invoice"""
        self.open_screen(
            f"invoice_payment_{self.company_name}_{invoice_id}",
            InvoicePaymentFrame,
            self.company_name, self.db_path, self.return_to_invoices, invoice_id
        )

    def search_invoices(self):
        """Search invoices based on the search term"""
        self.load_invoices()

    def reset_filters(self):
        """Reset all filters to default values"""
        self.status_var.set("all")
        self.date_filter_var.set("All Dates")
        self.search_var.set("")
        self.load_invoices()

    def check_overdue_invoices(self):
        """Check for overdue invoices and update their status"""
        try:
            # Update overdue invoices
            count = self.invoice_model.check_overdue_invoices()

            # Show notification if any invoices were marked as overdue
            if count > 0:
                messagebox.showinfo("Overdue Invoices",
                                    f"{count} invoice(s) have been marked as overdue.")
        except Exception as e:
            logger.error(f"Error checking overdue invoices: {str(e)}")

    def manage_templates(self):
        """Open the template management screen"""
        self.open_screen(
            f"invoice_templates_{self.company_name}",
            InvoiceTemplateFrame,
            self.company_name, self.db_path, self.return_to_invoices
        )

    def generate_pdf(self, status):
        """Generate a PDF for the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to generate PDF.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        # Get invoice data
        invoice = self.invoice_model.get_invoice(invoice_id)
        if not invoice:
            messagebox.showerror("Error", f"Invoice with ID {invoice_id} not found")
            return

        # Get default template
        template = self.template_model.get_default_template()
        if not template:
            messagebox.showerror("Error", "No default template found. Please create a template first.")
            return

        # Ask for save location
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"Invoice_{invoice['invoice_number']}.pdf"
        )

        if not file_path:
            return  # User cancelled

        try:
            # Generate PDF in background thread to avoid UI freeze
            import threading

            def _generate_pdf_worker():
                try:
                    pdf_generator = InvoicePDFGenerator(template, invoice, file_path)
                    pdf_path = pdf_generator.generate_pdf()
                    # Guard before scheduling: closing the invoice dashboard
                    # while a PDF is generating destroys this widget, and
                    # self.after() itself requires it to still exist.
                    if self.winfo_exists():
                        self.after(0, lambda: self._on_pdf_generated(pdf_path))
                except Exception as e:
                    logger.exception("Failed to generate PDF")
                    if self.winfo_exists():
                        self.after(0, lambda: messagebox.showerror("PDF Error", "Could not generate PDF. Please try again."))

            thread = threading.Thread(target=_generate_pdf_worker, daemon=True)
            thread.start()
        except Exception as e:
            logger.exception("Failed to generate PDF")

            messagebox.showerror("Error", "Could not generate PDF. Please try again.")

    def _on_pdf_generated(self, pdf_path):
        """Handle PDF generation completion on main thread"""
        if not self.winfo_exists():
            return
        if messagebox.askyesno("PDF Generated",
                               f"PDF invoice has been generated successfully.\n\n"
                               f"Would you like to open it now?"):
            import os
            import platform
            import subprocess

            if platform.system() == 'Windows':
                os.startfile(pdf_path)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.call(['open', pdf_path])
            else:  # Linux
                subprocess.call(['xdg-open', pdf_path])

    def duplicate_invoice(self, status):
        """Duplicate the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to duplicate.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        # Get invoice data
        invoice = self.invoice_model.get_invoice(invoice_id)
        if not invoice:
            messagebox.showerror("Error", f"Invoice with ID {invoice_id} not found")
            return

        # Confirm duplication
        if not messagebox.askyesno("Confirm Duplication",
                                   f"Are you sure you want to duplicate invoice {invoice['invoice_number']}?\n\n"
                                   f"A new invoice will be created with the same details but a new invoice number."):
            return

        try:
            # Create a copy of the invoice data
            new_invoice = invoice.copy()

            # Remove ID and set status to draft
            new_invoice.pop('id', None)
            new_invoice['status'] = Invoice.STATUS_DRAFT

            # Generate a new invoice number
            new_invoice['invoice_number'] = self.invoice_model.generate_invoice_number()

            # Update dates
            from datetime import datetime, timedelta
            today = datetime.now().date()
            new_invoice['issue_date'] = today.strftime("%Y-%m-%d")

            # Set due date to 30 days from today
            due_date = today + timedelta(days=30)
            new_invoice['due_date'] = due_date.strftime("%Y-%m-%d")

            # Add note about duplication
            notes = new_invoice.get('notes', '')
            if notes:
                notes += "\n\n"
            notes += f"Duplicated from invoice {invoice['invoice_number']} on {today.strftime('%Y-%m-%d')}"
            new_invoice['notes'] = notes

            # Create the new invoice
            new_id = self.invoice_model.create_invoice(
                new_invoice['client_id'],
                new_invoice['invoice_number'],
                new_invoice['issue_date'],
                new_invoice['due_date'],
                new_invoice['notes']
            )

            # Add invoice items
            for item in invoice['items']:
                item_copy = item.copy()
                item_copy.pop('id', None)
                item_copy.pop('invoice_id', None)

                self.invoice_model.add_invoice_item(
                    new_id,
                    item_copy['description'],
                    item_copy['quantity'],
                    item_copy['unit_price']
                )

            # Show success message
            messagebox.showinfo("Success",
                                f"Invoice duplicated successfully.\n\n"
                                f"New invoice number: {new_invoice['invoice_number']}")

            # Reload invoices
            self.load_invoices()

        except Exception as e:
            logger.exception("Failed to duplicate invoice")

            messagebox.showerror("Error", "Could not duplicate invoice. Please try again.")

    def send_invoice_email(self, status):
        """Send an email for the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to email.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        # Check if email settings are configured
        settings = self.email_service.get_email_settings()
        if not settings:
            if messagebox.askyesno("Email Settings Required",
                                   "Email settings are not configured. Would you like to configure them now?"):
                self.open_email_settings()
            return

        # Open email dialog
        email_dialog = InvoiceEmailDialog(self, self.db_path, invoice_id, self.load_invoices)

    def view_email_history(self, status):
        """View email history for the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to view email history.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        self.open_screen(
            f"email_history_{self.company_name}_{invoice_id}",
            EmailHistoryFrame,
            self.db_path, invoice_id, self.return_to_invoices
        )

    def view_payment_history(self, status):
        """View payment history for the selected invoice"""
        # Get the treeview for the current status
        treeview = getattr(self, f"invoice_tree_{status}")

        selected_item = treeview.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select an invoice to view payment history.")
            return

        # Get invoice ID
        invoice_id = treeview.item(selected_item[0], "values")[0]

        # Get invoice data
        invoice = self.invoice_model.get_by_id(invoice_id)
        if not invoice:
            messagebox.showerror("Error", f"Invoice with ID {invoice_id} not found")
            return

        # Get payment history
        payments = self.invoice_payment_model.get_payments_for_invoice(invoice_id)

        # Show payment history in a dialog
        self.show_payment_history_dialog(invoice, payments)

    def show_payment_history_dialog(self, invoice, payments):
        """Show payment history in a dialog"""
        # Create dialog
        dialog = tk.Toplevel(self)
        dialog.title(f"Payment History - Invoice {invoice['invoice_number']}")
        dialog.geometry("700x400")
        dialog.transient(self)
        dialog.grab_set()

        def _close_payments():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_payments)
        dialog.bind("<Escape>", lambda e: _close_payments())

        # Create main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ttk.Label(header_frame, text=f"Payment History - Invoice {invoice['invoice_number']}",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(side="left")

        # Invoice details
        details_frame = ttk.Labelframe(main_frame, text="Invoice Details", padding=10)
        details_frame.pack(fill="x", pady=(0, 20))

        # Create grid for invoice details
        ttk.Label(details_frame, text="Invoice Number:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        ttk.Label(
            details_frame,
            text=invoice['invoice_number'],
            font=(
                "TkDefaultFont",
                10,
                "bold")).grid(
            row=0,
            column=1,
            sticky="w",
            padx=5,
            pady=2)

        ttk.Label(details_frame, text="Total Amount:").grid(row=0, column=2, sticky="w", padx=5, pady=2)
        ttk.Label(
            details_frame,
            text=f"{self.currency_symbol}{invoice['total_amount']:.2f}",
            font=(
                "TkDefaultFont",
                10,
                "bold")).grid(
            row=0,
            column=3,
            sticky="w",
            padx=5,
            pady=2)

        ttk.Label(details_frame, text="Status:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        ttk.Label(details_frame, text=invoice['status']).grid(row=1, column=1, sticky="w", padx=5, pady=2)

        # Calculate total paid and remaining
        total_paid = self.invoice_payment_model.get_total_paid(invoice['id'])
        remaining = invoice['total_amount'] - total_paid

        ttk.Label(details_frame, text="Amount Paid:").grid(row=1, column=2, sticky="w", padx=5, pady=2)
        ttk.Label(
            details_frame,
            text=f"{self.currency_symbol}{total_paid:.2f}",
            foreground="#006400").grid(
            row=1,
            column=3,
            sticky="w",
            padx=5,
            pady=2)

        ttk.Label(details_frame, text="Remaining:").grid(row=2, column=2, sticky="w", padx=5, pady=2)
        ttk.Label(details_frame, text=f"{self.currency_symbol}{remaining:.2f}",
                  foreground="#8b0000" if remaining > 0 else "#006400").grid(row=2, column=3, sticky="w", padx=5, pady=2)

        # Payments list
        payments_frame = ttk.Labelframe(main_frame, text="Payment History", padding=10)
        payments_frame.pack(fill="both", expand=True, pady=(0, 20))

        # Create treeview for payments
        columns = ("id", "date", "amount", "method", "notes", "transaction")

        tree_frame = ttk.Frame(payments_frame)
        tree_frame.pack(fill="both", expand=True)

        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")

        payments_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )

        scrollbar_y.config(command=payments_tree.yview)
        scrollbar_x.config(command=payments_tree.xview)

        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        payments_tree.pack(fill="both", expand=True)

        # Configure columns
        payments_tree.heading("id", text="ID")
        payments_tree.heading("date", text="Payment Date")
        payments_tree.heading("amount", text="Amount")
        payments_tree.heading("method", text="Method")
        payments_tree.heading("notes", text="Notes")
        payments_tree.heading("transaction", text="Transaction")

        payments_tree.column("id", width=50, minwidth=30, stretch=False)
        payments_tree.column("date", width=100, minwidth=50, stretch=False)
        payments_tree.column("amount", width=100, minwidth=50, anchor="e", stretch=False)
        payments_tree.column("method", width=100, minwidth=50, stretch=False)
        payments_tree.column("notes", width=200, minwidth=80, stretch=True)
        payments_tree.column("transaction", width=100, minwidth=50, stretch=False)

        # Add payments to treeview
        if not payments:
            payments_tree.insert("", "end", values=("", "No payments recorded", "", "", "", ""))
        else:
            for payment in payments:
                # Format transaction info
                transaction_info = f"ID: {payment['transaction_id']}" if payment['transaction_id'] else "N/A"

                values = (
                    payment['id'],
                    payment['payment_date'],
                    f"{self.currency_symbol}{payment['amount']:.2f}",
                    payment['payment_method'],
                    payment['notes'] or "",
                    transaction_info
                )

                payments_tree.insert("", "end", values=values)

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        close_button = ttk.Button(
            button_frame,
            text="Close",
            command=_close_payments
        )
        close_button.pack(side="right", padx=5)

        record_button = ttk.Button(
            button_frame,
            text="Record New Payment",
            command=lambda: [dialog.destroy(), self.open_payment_form(invoice['id'])],
            bootstyle=SUCCESS
        )

        # Only show record button if there's a remaining balance
        if remaining > 0:
            record_button.pack(side="right", padx=5)

    def open_email_settings(self):
        """Open the email settings screen"""
        self.open_screen(
            f"email_settings_{self.company_name}",
            EmailSettingsFrame,
            self.db_path, self.return_to_invoices
        )

    def open_email_templates(self):
        """Open the email templates screen"""
        self.open_screen(
            f"email_templates_{self.company_name}",
            EmailTemplatesFrame,
            self.db_path, self.return_to_invoices
        )

    def open_email_history(self):
        """Open the email history screen"""
        self.open_screen(
            f"email_history_{self.company_name}",
            EmailHistoryFrame,
            self.db_path, None, self.return_to_invoices
        )
