import tkinter as tk
from datetime import datetime
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame

from model.invoice import Invoice
from utils.email_service import EmailService


class EmailHistoryFrame(ttk.Frame):
    """Frame for viewing email history"""

    def __init__(self, parent, db_path, invoice_id=None, close_callback=None):
        """Initialize the email history frame"""
        super().__init__(parent)
        self.parent = parent
        self.db_path = db_path
        self.invoice_id = invoice_id
        self.close_callback = close_callback
        self.email_service = EmailService(db_path)
        self.invoice_model = Invoice(db_path)

        # Create widgets
        self.create_widgets()

        # Load email history
        self.load_history()

    def create_widgets(self):
        """Create the UI widgets"""
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        title_label = ttk.Label(main_frame, text="Email History", font=("TkDefaultFont", 16, "bold"))
        title_label.pack(pady=(0, 20), anchor="w")

        # Filter frame
        filter_frame = ttk.Frame(main_frame)
        filter_frame.pack(fill="x", pady=(0, 10))

        # Invoice filter (only if not viewing a specific invoice)
        if not self.invoice_id:
            # Get all invoices
            invoices = self.invoice_model.get_all_invoices()
            invoice_options = ["All Invoices"]
            invoice_options.extend([f"{inv['invoice_number']} - {inv.get('client_name', '')}" for inv in invoices])

            # Invoice dropdown
            invoice_label = ttk.Label(filter_frame, text="Filter by Invoice:")
            invoice_label.pack(side="left", padx=(0, 5))

            self.invoice_var = tk.StringVar(value="All Invoices")
            invoice_dropdown = ttk.Combobox(filter_frame, textvariable=self.invoice_var, 
                                          values=invoice_options, state="readonly", width=30)
            invoice_dropdown.pack(side="left", padx=(0, 10))
            invoice_dropdown.bind("<<ComboboxSelected>>", self.filter_history)

            # Store invoice mapping
            self.invoice_mapping = {"All Invoices": None}
            for inv in invoices:
                key = f"{inv['invoice_number']} - {inv.get('client_name', '')}"
                self.invoice_mapping[key] = inv['id']

        # Status filter
        status_label = ttk.Label(filter_frame, text="Filter by Status:")
        status_label.pack(side="left", padx=(0, 5))

        self.status_var = tk.StringVar(value="All")
        status_dropdown = ttk.Combobox(filter_frame, textvariable=self.status_var, 
                                     values=["All", "Sent", "Failed"], state="readonly", width=15)
        status_dropdown.pack(side="left")
        status_dropdown.bind("<<ComboboxSelected>>", self.filter_history)

        # Refresh button
        refresh_button = ttk.Button(filter_frame, text="Refresh", 
                                  command=self.load_history, bootstyle=INFO)
        refresh_button.pack(side="right")

        # Email history treeview
        treeview_frame = ttk.Frame(main_frame)
        treeview_frame.pack(fill="both", expand=True, pady=(10, 0))

        # Create treeview
        columns = ("id", "invoice_id", "recipient", "subject", "status", "sent_at")
        self.history_tree = ttk.Treeview(treeview_frame, columns=columns, show="headings", 
                                       selectmode="browse")
        self.history_tree.pack(side="left", fill="both", expand=True)

        # Add scrollbar
        scrollbar = ttk.Scrollbar(treeview_frame, orient="vertical", command=self.history_tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.history_tree.config(yscrollcommand=scrollbar.set)

        # Configure columns
        self.history_tree.heading("id", text="ID")
        self.history_tree.heading("invoice_id", text="Invoice")
        self.history_tree.heading("recipient", text="Recipient")
        self.history_tree.heading("subject", text="Subject")
        self.history_tree.heading("status", text="Status")
        self.history_tree.heading("sent_at", text="Sent At")

        # Set column widths
        self.history_tree.column("id", width=50, stretch=False)
        self.history_tree.column("invoice_id", width=100, stretch=False)
        self.history_tree.column("recipient", width=150)
        self.history_tree.column("subject", width=200)
        self.history_tree.column("status", width=80, stretch=False)
        self.history_tree.column("sent_at", width=150, stretch=False)

        # Alternating row colors
        self.history_tree.tag_configure("oddrow", background="#f9f9f9")
        self.history_tree.tag_configure("evenrow", background="#ffffff")

        # Bind double-click to view details
        self.history_tree.bind("<Double-1>", self.view_email_details)

        # Create context menu
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="View Details", command=self.view_selected_email)
        self.context_menu.add_command(label="Resend Email", command=self.resend_selected_email)

        # Bind right-click to show context menu
        self.history_tree.bind("<Button-3>", self.show_context_menu)
        self.history_tree.bind("<Shift-F10>", self.show_context_menu_keyboard)
        self.history_tree.bind("<Menu>", self.show_context_menu_keyboard)

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        if self.close_callback:
            close_button = ttk.Button(button_frame, text="Close", 
                                    command=self.close_callback, bootstyle=SECONDARY)
            close_button.pack(side="right")

    def load_history(self):
        """Load email history into the treeview"""
        # Clear existing items
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        # Get email history
        history = self.email_service.get_email_history(self.invoice_id)

        # Get invoice id-to-number mapping with a lightweight query
        invoice_mapping = {}
        rows = self.invoice_model.execute_query(
            "SELECT id, invoice_number FROM invoices"
        )
        for row in rows:
            invoice_mapping[row['id']] = row['invoice_number']

        # Add history to treeview
        row_counter = 0
        for email in history:
            # Apply filters
            if hasattr(self, 'invoice_var') and self.invoice_var.get() != "All Invoices":
                selected_id = self.invoice_mapping.get(self.invoice_var.get())
                if email['invoice_id'] != selected_id:
                    continue

            if self.status_var.get() != "All" and email['status'] != self.status_var.get():
                continue

            # Format date
            sent_at = email['sent_at']
            if sent_at:
                try:
                    dt = datetime.strptime(sent_at, "%Y-%m-%d %H:%M:%S.%f")
                    sent_at = dt.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    pass

            # Get invoice number
            invoice_number = invoice_mapping.get(email['invoice_id'], f"ID: {email['invoice_id']}")

            # Add to treeview
            row_tag = "evenrow" if row_counter % 2 == 0 else "oddrow"
            row_counter += 1
            self.history_tree.insert("", "end", values=(
                email['id'],
                invoice_number,
                email['recipient'],
                email['subject'],
                email['status'],
                sent_at
            ), tags=(row_tag,))

        # Show/hide empty state
        if not self.history_tree.get_children():
            if not hasattr(self, '_empty_label') or not self._empty_label:
                self._empty_label = ttk.Label(
                    self.history_tree.master,
                    text="No email history",
                    font=("", 11),
                    foreground="gray"
                )
            self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            if hasattr(self, '_empty_label') and self._empty_label:
                self._empty_label.place_forget()

    def filter_history(self, event=None):
        """Filter email history based on selected filters"""
        self.load_history()

    def view_email_details(self, event=None):
        """View details of the selected email"""
        self.view_selected_email()

    def view_selected_email(self):
        """View details of the selected email"""
        # Get selected item
        selection = self.history_tree.selection()
        if not selection:
            return

        # Get email ID
        email_id = self.history_tree.item(selection[0], "values")[0]

        # Get email details
        conn = self.email_service._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM email_history WHERE id = ?", (email_id,))
        email = cursor.fetchone()
        conn.close()

        if not email:
            return

        # Convert to dictionary
        columns = ["id", "invoice_id", "recipient", "subject", "body", 
                  "status", "error_message", "sent_at"]
        email_dict = dict(zip(columns, email))

        # Create details dialog
        details_dialog = tk.Toplevel(self)
        details_dialog.title("Email Details")
        details_dialog.geometry("600x500")
        details_dialog.minsize(400, 300)
        details_dialog.resizable(True, True)
        details_dialog.transient(self)
        details_dialog.grab_set()

        def _close_details():
            self.focus_set()
            details_dialog.destroy()

        details_dialog.protocol("WM_DELETE_WINDOW", _close_details)
        details_dialog.bind("<Escape>", lambda e: _close_details())

        # Create widgets
        details_frame = ttk.Frame(details_dialog, padding=20)
        details_frame.pack(fill="both", expand=True)

        # Email details
        ttk.Label(details_frame, text="Email Details", font=("TkDefaultFont", 14, "bold")).pack(anchor="w", pady=(0, 10))

        # Subject
        subject_frame = ttk.Frame(details_frame)
        subject_frame.pack(fill="x", pady=5)
        ttk.Label(subject_frame, text="Subject:", width=15, anchor="w").pack(side="left")
        ttk.Label(subject_frame, text=email_dict['subject']).pack(side="left", fill="x", expand=True)

        # Recipient
        recipient_frame = ttk.Frame(details_frame)
        recipient_frame.pack(fill="x", pady=5)
        ttk.Label(recipient_frame, text="Recipient:", width=15, anchor="w").pack(side="left")
        ttk.Label(recipient_frame, text=email_dict['recipient']).pack(side="left", fill="x", expand=True)

        # Status
        status_frame = ttk.Frame(details_frame)
        status_frame.pack(fill="x", pady=5)
        ttk.Label(status_frame, text="Status:", width=15, anchor="w").pack(side="left")
        status_color = "green" if email_dict['status'] == "Sent" else "red"
        ttk.Label(status_frame, text=email_dict['status'], foreground=status_color).pack(side="left", fill="x", expand=True)

        # Sent at
        sent_at_frame = ttk.Frame(details_frame)
        sent_at_frame.pack(fill="x", pady=5)
        ttk.Label(sent_at_frame, text="Sent At:", width=15, anchor="w").pack(side="left")
        ttk.Label(sent_at_frame, text=email_dict['sent_at']).pack(side="left", fill="x", expand=True)

        # Error message (if any)
        if email_dict['error_message']:
            error_frame = ttk.Labelframe(details_frame, text="Error Message")
            error_frame.pack(fill="x", pady=10)
            error_text = tk.Text(error_frame, height=3, width=50, wrap="word")
            error_text.pack(fill="x", padx=10, pady=10)
            error_text.insert("1.0", email_dict['error_message'])
            error_text.config(state="disabled")

        # Email body
        body_frame = ttk.Labelframe(details_frame, text="Email Body")
        body_frame.pack(fill="both", expand=True, pady=10)
        body_text = tk.Text(body_frame, height=10, width=50, wrap="word")
        body_text.pack(fill="both", expand=True, padx=10, pady=10)
        body_text.insert("1.0", email_dict['body'])
        body_text.config(state="disabled")

        # Add scrollbar to body text
        body_scrollbar = ttk.Scrollbar(body_text, orient="vertical", command=body_text.yview)
        body_scrollbar.pack(side="right", fill="y")
        body_text.config(yscrollcommand=body_scrollbar.set)

        # Close button
        close_button = ttk.Button(details_frame, text="Close",
                                command=_close_details, bootstyle=SECONDARY)
        close_button.pack(pady=(10, 0))

    def resend_selected_email(self):
        """Resend the selected email"""
        # Get selected item
        selection = self.history_tree.selection()
        if not selection:
            return

        # Get email ID and invoice ID
        values = self.history_tree.item(selection[0], "values")
        email_id = values[0]
        invoice_number = values[1]

        # Get invoice ID from invoice number via direct lookup
        invoice = self.invoice_model.get_invoice_by_number(invoice_number)
        if not invoice:
            invoice_id = None
        else:
            invoice_id = invoice['id']

        if not invoice_id:
            messagebox.showerror("Error", f"Invoice {invoice_number} not found")
            return

        # Open email dialog
        from view.invoice_email_dialog import InvoiceEmailDialog
        email_dialog = InvoiceEmailDialog(self, self.db_path, invoice_id, self.load_history)

    def show_context_menu(self, event):
        """Show context menu on right-click"""
        # Select the item under the cursor
        item = self.history_tree.identify_row(event.y)
        if item:
            self.history_tree.selection_set(item)
            # Clamp to screen bounds
            x, y = event.x_root, event.y_root
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            menu_w, menu_h = 200, 200
            if x + menu_w > screen_w:
                x = screen_w - menu_w
            if y + menu_h > screen_h:
                y = screen_h - menu_h
            self.context_menu.tk_popup(x, y)
        else:
            self.context_menu.unpost()

    def show_context_menu_keyboard(self, event=None):
        """Show context menu via keyboard (Shift+F10 / Menu key)."""
        selection = self.history_tree.selection()
        if not selection:
            return "break"

        bbox = self.history_tree.bbox(selection[0])
        if bbox:
            x = self.history_tree.winfo_rootx() + bbox[0] + bbox[2] // 2
            y = self.history_tree.winfo_rooty() + bbox[1] + bbox[3]
        else:
            x = self.history_tree.winfo_rootx() + 40
            y = self.history_tree.winfo_rooty() + 40

        # Clamp to screen bounds
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        self.context_menu.tk_popup(x, y)
        return "break"
