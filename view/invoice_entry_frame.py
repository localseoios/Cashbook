import logging
logger = logging.getLogger(__name__)
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame

from model.invoice import Invoice
from model.client import Client
from view.components.date_picker import DatePicker
from view.components.invoice_item_entry import InvoiceItemEntry
from view.client_management_frame import ClientManagementFrame
from utils.responsive_utils import ResponsiveFrame


class InvoiceEntryFrame(ResponsiveFrame):
    """Frame for creating and editing invoices"""
    
    def __init__(self, parent, company_name, db_path, close_callback, invoice_id=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.invoice_id = invoice_id
        
        # Initialize models
        self.invoice_model = Invoice(db_path)
        self.client_model = Client(db_path)
        
        # Initialize variables
        self.invoice_number_var = tk.StringVar()
        self.client_id_var = tk.StringVar()
        self.client_name_var = tk.StringVar()
        self.issue_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.due_date_var = tk.StringVar(value=(datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"))
        self.status_var = tk.StringVar(value=Invoice.STATUS_DRAFT)
        self.notes_var = tk.StringVar()
        self.terms_var = tk.StringVar()
        self.subtotal_var = tk.StringVar(value="0.00")
        self.tax_amount_var = tk.StringVar(value="0.00")
        self.total_amount_var = tk.StringVar(value="0.00")
        
        # Invoice items
        self.invoice_items = []
        
        # Create UI
        self.create_widgets()
        
        # Generate invoice number if new invoice
        if not invoice_id:
            self.invoice_number_var.set(self.invoice_model.generate_invoice_number())
        else:
            # Load invoice data if editing
            self.load_invoice_data()
    
    def create_widgets(self):
        """Create the UI widgets"""
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_text = "Edit Invoice" if self.invoice_id else "Create New Invoice"
        title_label = ttk.Label(header_frame, text=title_text, font=("TkDefaultFont", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Create a notebook for different sections
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill="both", expand=True, pady=(0, 10))
        
        # Invoice details tab
        details_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(details_frame, text="Invoice Details")
        
        # Invoice items tab
        items_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(items_frame, text="Invoice Items")
        
        # Notes and terms tab
        notes_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(notes_frame, text="Notes & Terms")
        
        # Create invoice details form
        self.create_details_form(details_frame)
        
        # Create invoice items form
        self.create_items_form(items_frame)
        
        # Create notes and terms form
        self.create_notes_form(notes_frame)
        
        # Totals and buttons at the bottom
        totals_frame = ttk.Labelframe(main_frame, text="Invoice Totals", padding=10)
        totals_frame.pack(fill="x", pady=(0, 10))
        
        # Subtotal
        subtotal_frame = ttk.Frame(totals_frame)
        subtotal_frame.pack(fill="x", pady=2)
        
        ttk.Label(subtotal_frame, text="Subtotal:", width=15).pack(side="left")
        ttk.Label(subtotal_frame, textvariable=self.subtotal_var, width=15, anchor="e").pack(side="right")
        
        # Tax amount
        tax_frame = ttk.Frame(totals_frame)
        tax_frame.pack(fill="x", pady=2)
        
        ttk.Label(tax_frame, text="Tax:", width=15).pack(side="left")
        ttk.Label(tax_frame, textvariable=self.tax_amount_var, width=15, anchor="e").pack(side="right")
        
        # Total amount
        total_frame = ttk.Frame(totals_frame)
        total_frame.pack(fill="x", pady=2)
        
        ttk.Label(total_frame, text="Total:", width=15, font=("TkDefaultFont", 10, "bold")).pack(side="left")
        ttk.Label(total_frame, textvariable=self.total_amount_var, width=15, anchor="e", 
                 font=("TkDefaultFont", 10, "bold")).pack(side="right")
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")

        self.save_btn = ttk.Button(button_frame, text="Save Invoice", command=self.save_invoice, bootstyle=SUCCESS)
        self.save_btn.pack(side="left", padx=(0, 10))

        # Status-dependent action buttons (Mark as Sent / Cancel Invoice).
        # For an existing invoice, status_var still holds its __init__
        # default here - load_invoice_data() hasn't run yet - so this frame
        # is rebuilt from the real status once it loads (see
        # _refresh_action_buttons and its call at the end of
        # load_invoice_data).
        self.action_buttons_frame = ttk.Frame(button_frame)
        self.action_buttons_frame.pack(side="left")
        self._refresh_action_buttons()

    def _refresh_action_buttons(self):
        """(Re)build the Mark as Sent / Cancel Invoice buttons for the
        invoice's current status_var. Safe to call again after
        load_invoice_data() updates status_var from the database."""
        for widget in self.action_buttons_frame.winfo_children():
            widget.destroy()

        if not self.invoice_id:
            return

        if self.status_var.get() == Invoice.STATUS_DRAFT:
            send_button = ttk.Button(self.action_buttons_frame, text="Mark as Sent",
                                   command=lambda: self.update_status(Invoice.STATUS_SENT),
                                   bootstyle=INFO)
            send_button.pack(side="left", padx=(0, 10))

        if self.status_var.get() in [Invoice.STATUS_DRAFT, Invoice.STATUS_SENT]:
            cancel_button = ttk.Button(self.action_buttons_frame, text="Cancel Invoice",
                                     command=lambda: self.update_status(Invoice.STATUS_CANCELLED),
                                     bootstyle=DANGER)
            cancel_button.pack(side="left")
    
    def create_details_form(self, parent):
        """Create the invoice details form"""
        # Invoice number
        number_frame = ttk.Frame(parent)
        number_frame.pack(fill="x", pady=5)
        
        ttk.Label(number_frame, text="Invoice Number:", width=15).pack(side="left")
        number_state = "readonly" if self.invoice_id else "normal"
        number_entry = ttk.Entry(number_frame, textvariable=self.invoice_number_var,
                                 state=number_state)
        number_entry.pack(side="left", fill="x", expand=True)
        
        # Client selection
        client_frame = ttk.Frame(parent)
        client_frame.pack(fill="x", pady=5)
        
        ttk.Label(client_frame, text="Client:", width=15).pack(side="left")
        
        client_display_frame = ttk.Frame(client_frame)
        client_display_frame.pack(side="left", fill="x", expand=True)
        
        self.client_display = ttk.Label(client_display_frame, textvariable=self.client_name_var, 
                                      foreground="blue", cursor="hand2")
        self.client_display.pack(side="left", fill="x", expand=True)
        self.client_display.bind("<Button-1>", lambda e: self.select_client())
        
        select_client_button = ttk.Button(client_frame, text="Select Client", 
                                        command=self.select_client, bootstyle=INFO)
        select_client_button.pack(side="right")
        
        # Issue date
        issue_date_frame = ttk.Frame(parent)
        issue_date_frame.pack(fill="x", pady=5)
        
        ttk.Label(issue_date_frame, text="Issue Date:", width=15).pack(side="left")
        self.issue_date_picker = DatePicker(issue_date_frame, self.issue_date_var)
        self.issue_date_picker.pack(side="left")
        
        # Due date
        due_date_frame = ttk.Frame(parent)
        due_date_frame.pack(fill="x", pady=5)
        
        ttk.Label(due_date_frame, text="Due Date:", width=15).pack(side="left")
        self.due_date_picker = DatePicker(due_date_frame, self.due_date_var)
        self.due_date_picker.pack(side="left")
        
        # Status
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill="x", pady=5)
        
        ttk.Label(status_frame, text="Status:", width=15).pack(side="left")
        status_values = [Invoice.STATUS_DRAFT, Invoice.STATUS_SENT, 
                        Invoice.STATUS_PAID, Invoice.STATUS_OVERDUE, 
                        Invoice.STATUS_CANCELLED]
        status_combobox = ttk.Combobox(status_frame, textvariable=self.status_var, 
                                      values=status_values, state="readonly")
        status_combobox.pack(side="left")
    
    def create_items_form(self, parent):
        """Create the invoice items form"""
        # Header
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 5))
        
        ttk.Label(header_frame, text="Description", width=30).pack(side="left")
        ttk.Label(header_frame, text="Quantity", width=8).pack(side="left")
        ttk.Label(header_frame, text="Unit Price", width=10).pack(side="left")
        ttk.Label(header_frame, text="Tax %", width=6).pack(side="left")
        ttk.Label(header_frame, text="Amount", width=10).pack(side="left")
        ttk.Label(header_frame, text="", width=2).pack(side="left")  # For delete button
        
        # Scrollable frame for items
        self.items_container = ScrolledFrame(parent, autohide=True)
        self.items_container.pack(fill="both", expand=True, pady=(0, 10))
        
        # Add item button
        add_item_button = ttk.Button(parent, text="Add Item", command=self.add_item, bootstyle=SUCCESS)
        add_item_button.pack(side="left")
    
    def create_notes_form(self, parent):
        """Create the notes and terms form"""
        # Notes
        notes_frame = ttk.Frame(parent)
        notes_frame.pack(fill="x", pady=5)
        
        ttk.Label(notes_frame, text="Notes:", anchor="nw").pack(side="top", anchor="w")
        notes_text = ttk.Text(notes_frame, height=5)
        notes_text.pack(fill="both", expand=True, pady=(5, 0))
        
        # Connect text widget to StringVar
        def update_notes_var(event=None):
            self.notes_var.set(notes_text.get("1.0", "end-1c"))
        
        notes_text.bind("<KeyRelease>", update_notes_var)
        
        # Terms
        terms_frame = ttk.Frame(parent)
        terms_frame.pack(fill="x", pady=(15, 5))
        
        ttk.Label(terms_frame, text="Terms and Conditions:", anchor="nw").pack(side="top", anchor="w")
        terms_text = ttk.Text(terms_frame, height=5)
        terms_text.pack(fill="both", expand=True, pady=(5, 0))
        
        # Connect text widget to StringVar
        def update_terms_var(event=None):
            self.terms_var.set(terms_text.get("1.0", "end-1c"))
        
        terms_text.bind("<KeyRelease>", update_terms_var)
        
        # Set initial values if editing
        if self.invoice_id:
            notes_text.insert("1.0", self.notes_var.get())
            terms_text.insert("1.0", self.terms_var.get())
    
    def add_item(self, item_data=None):
        """Add a new item to the invoice"""
        def on_item_change(item_data):
            self.calculate_totals()
        
        def on_item_delete():
            self.invoice_items.remove(item_entry)
            item_frame.destroy()
            self.calculate_totals()
        
        # Create a frame for the item
        item_frame = ttk.Frame(self.items_container)
        item_frame.pack(fill="x", pady=2)
        
        # Create item entry component
        item_entry = InvoiceItemEntry(item_frame, on_item_change, on_item_delete, item_data)
        item_entry.pack(fill="x")
        
        # Add to items list
        self.invoice_items.append(item_entry)
        
        # Calculate totals
        self.calculate_totals()
    
    def calculate_totals(self):
        """Calculate invoice totals based on items"""
        subtotal = 0
        tax_amount = 0
        
        for item_entry in self.invoice_items:
            item_data = item_entry.get_item_data()
            
            # Calculate item amount without tax
            item_subtotal = item_data["quantity"] * item_data["unit_price"]
            subtotal += item_subtotal
            
            # Calculate tax amount
            item_tax = item_subtotal * (item_data["tax_rate"] / 100)
            tax_amount += item_tax
        
        # Update totals
        total_amount = subtotal + tax_amount
        
        self.subtotal_var.set(f"{subtotal:.2f}")
        self.tax_amount_var.set(f"{tax_amount:.2f}")
        self.total_amount_var.set(f"{total_amount:.2f}")
    
    def select_client(self):
        """Open client management frame to select a client"""
        # Get the main application container
        main_app = self.parent
        
        # Create client management frame
        client_mgmt_key = f"client_management_{self.company_name}"
        
        if client_mgmt_key in main_app.screens:
            # Remove existing client management frame
            main_app.remove_screen(client_mgmt_key)
        
        # Create new client management frame with select callback
        client_mgmt_frame = ClientManagementFrame(
            main_app,
            self.company_name,
            self.db_path,
            lambda: main_app.show_screen(f"invoice_entry_{self.company_name}" + 
                                        (f"_{self.invoice_id}" if self.invoice_id else "")),
            self.on_client_selected
        )
        main_app.add_screen(client_mgmt_key, client_mgmt_frame)
        
        # Show client management frame
        main_app.show_screen(client_mgmt_key)
    
    def on_client_selected(self, client):
        """Handle client selection"""
        if client:
            self.client_id_var.set(client["id"])
            
            # Set client display name
            client_name = client["name"]
            if client.get("company_name"):
                client_name += f" ({client['company_name']})"
            
            self.client_name_var.set(client_name)
    
    def load_invoice_data(self):
        """Load invoice data if editing"""
        invoice = self.invoice_model.get_invoice(self.invoice_id)
        if not invoice:
            messagebox.showerror("Error", f"Invoice with ID {self.invoice_id} not found")
            self.close_callback()
            return
        
        # Set form values
        self.invoice_number_var.set(invoice.get("invoice_number", ""))
        self.client_id_var.set(invoice.get("client_id", ""))
        
        # Set client display name
        client_name = invoice.get("client_name", "")
        if invoice.get("client_company"):
            client_name += f" ({invoice['client_company']})"
        
        self.client_name_var.set(client_name)
        self.issue_date_var.set(invoice.get("issue_date", ""))
        self.due_date_var.set(invoice.get("due_date", ""))
        self.status_var.set(invoice.get("status", Invoice.STATUS_DRAFT))
        self.notes_var.set(invoice.get("notes", ""))
        self.terms_var.set(invoice.get("terms", ""))
        self.subtotal_var.set(f"{invoice.get('subtotal', 0):.2f}")
        self.tax_amount_var.set(f"{invoice.get('tax_amount', 0):.2f}")
        self.total_amount_var.set(f"{invoice.get('total_amount', 0):.2f}")
        
        # Load invoice items
        for item in invoice.get("items", []):
            self.add_item(item)

        # Rebuild action buttons now that status_var reflects the real,
        # persisted status rather than the __init__ default.
        self._refresh_action_buttons()
    
    def save_invoice(self):
        """Save the invoice"""
        self.save_btn.config(state="disabled")
        # Validate required fields
        if not self.client_id_var.get():
            messagebox.showwarning("Missing Client", "Please select a client for this invoice.")
            self.save_btn.config(state="normal")
            return

        if not self.invoice_items:
            messagebox.showwarning("No Items", "Please add at least one item to the invoice.")
            self.save_btn.config(state="normal")
            return

        # Prepare invoice data
        invoice_data = {
            "invoice_number": self.invoice_number_var.get(),
            "client_id": self.client_id_var.get(),
            "issue_date": self.issue_date_var.get(),
            "due_date": self.due_date_var.get(),
            "status": self.status_var.get(),
            "subtotal": float(self.subtotal_var.get()),
            "tax_amount": float(self.tax_amount_var.get()),
            "total_amount": float(self.total_amount_var.get()),
            "notes": self.notes_var.get(),
            "terms": self.terms_var.get()
        }

        # Prepare items data
        items_data = []
        for item_entry in self.invoice_items:
            item_data = item_entry.get_item_data()
            items_data.append(item_data)

        try:
            if self.invoice_id:
                # Update existing invoice
                self.invoice_model.update_invoice(self.invoice_id, invoice_data, items_data)
                messagebox.showinfo("Success", "Invoice updated successfully")
            else:
                # Add new invoice
                self.invoice_model.add_invoice(invoice_data, items_data)
                messagebox.showinfo("Success", "Invoice created successfully")

            # Return to previous screen
            self.close_callback()
        except Exception as e:
            logger.exception("Failed to save invoice")

            messagebox.showerror("Error", "Could not save invoice. Please try again.")
            if self.winfo_exists():
                self.save_btn.config(state="normal")
    
    def update_status(self, status):
        """Update the invoice status"""
        if not self.invoice_id:
            return
        
        try:
            self.invoice_model.update_invoice_status(self.invoice_id, status)
            messagebox.showinfo("Success", f"Invoice status updated to {status}")
            
            # Update status in the form
            self.status_var.set(status)

            # Recreate widgets to update buttons
            for widget in self.winfo_children():
                widget.destroy()

            # invoice_items holds InvoiceItemEntry objects, not tkinter
            # widgets - destroying the widget tree above does not clear it.
            # Without resetting it here, load_invoice_data()'s add_item()
            # calls append fresh entries on top of the stale (destroyed)
            # ones still in the list, so calculate_totals() below double-
            # counts amounts and touches destroyed widgets.
            self.invoice_items = []

            self.create_widgets()
            self.load_invoice_data()
        except Exception as e:
            logger.exception("Failed to update invoice status")

            messagebox.showerror("Error", "Could not update invoice status. Please try again.")
