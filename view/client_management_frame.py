import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame

from model.client import Client


class ClientManagementFrame(ttk.Frame):
    """Frame for managing clients"""
    
    def __init__(self, parent, company_name, db_path, close_callback, select_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.select_callback = select_callback
        
        # Initialize client model
        self.client_model = Client(db_path)
        
        # Create UI
        self.create_widgets()
        
        # Load clients
        self.load_clients()
    
    def create_widgets(self):
        """Create the UI widgets"""
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="Client Management", font=("TkDefaultFont", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Search and add client frame
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill="x", pady=(0, 10))
        
        # Search box
        search_frame = ttk.Frame(action_frame)
        search_frame.pack(side="left", fill="x", expand=True)
        
        search_icon = ttk.Label(search_frame, text="🔍", font=("TkDefaultFont", 11))
        search_icon.pack(side="left", padx=(0, 5))
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.search_clients())
        
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True)
        
        # Add client button
        add_button = ttk.Button(action_frame, text="Add Client", command=self.add_client, bootstyle=SUCCESS)
        add_button.pack(side="right", padx=(10, 0))
        
        # Client list
        list_frame = ttk.Labelframe(main_frame, text="Clients", padding=10)
        list_frame.pack(fill="both", expand=True)
        
        # Create treeview with scrollbars
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill="both", expand=True)
        
        # Scrollbars
        scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        
        # Treeview
        self.client_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "name", "company", "email", "phone"),
            show="headings",
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )
        
        # Configure scrollbars
        scrollbar_y.configure(command=self.client_tree.yview)
        scrollbar_x.configure(command=self.client_tree.xview)
        
        # Configure columns
        self.client_tree.heading("id", text="ID")
        self.client_tree.heading("name", text="Name")
        self.client_tree.heading("company", text="Company")
        self.client_tree.heading("email", text="Email")
        self.client_tree.heading("phone", text="Phone")
        
        self.client_tree.column("id", width=50, stretch=False)
        self.client_tree.column("name", width=150)
        self.client_tree.column("company", width=150)
        self.client_tree.column("email", width=200)
        self.client_tree.column("phone", width=120)
        
        # Pack treeview and scrollbars
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.client_tree.pack(fill="both", expand=True)
        
        # Bind events
        self.client_tree.bind("<Double-1>", self.on_client_double_click)
        self.client_tree.bind("<Return>", self.on_client_double_click)
        
        # Context menu
        self.context_menu = tk.Menu(self.client_tree, tearoff=0)
        self.context_menu.add_command(label="Edit Client", command=self.edit_selected_client)
        self.context_menu.add_command(label="Delete Client", command=self.delete_selected_client)
        if self.select_callback:
            self.context_menu.add_separator()
            self.context_menu.add_command(label="Select Client", command=self.select_client)
        
        self.client_tree.bind("<Button-3>", self.show_context_menu)
    
    def load_clients(self):
        """Load clients into the treeview"""
        # Clear existing items
        for item in self.client_tree.get_children():
            self.client_tree.delete(item)
        
        # Get all clients
        clients = self.client_model.get_all_clients()
        
        # Add clients to treeview
        for client in clients:
            self.client_tree.insert(
                "",
                "end",
                values=(
                    client["id"],
                    client["name"],
                    client.get("company_name", ""),
                    client.get("email", ""),
                    client.get("phone", "")
                )
            )
    
    def search_clients(self):
        """Search clients based on search term"""
        search_term = self.search_var.get()
        
        # If search term is empty, load all clients
        if not search_term:
            self.load_clients()
            return
        
        # Clear existing items
        for item in self.client_tree.get_children():
            self.client_tree.delete(item)
        
        # Search clients
        clients = self.client_model.search_clients(search_term)
        
        # Add clients to treeview
        for client in clients:
            self.client_tree.insert(
                "",
                "end",
                values=(
                    client["id"],
                    client["name"],
                    client.get("company_name", ""),
                    client.get("email", ""),
                    client.get("phone", "")
                )
            )
    
    def add_client(self):
        """Open client entry dialog to add a new client"""
        ClientEntryDialog(self, self.db_path, self.load_clients)
    
    def edit_selected_client(self):
        """Edit the selected client"""
        selected_item = self.client_tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a client to edit.")
            return
        
        # Get client ID
        client_id = self.client_tree.item(selected_item[0], "values")[0]
        
        # Open client entry dialog
        ClientEntryDialog(self, self.db_path, self.load_clients, client_id)
    
    def delete_selected_client(self):
        """Delete the selected client"""
        selected_item = self.client_tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a client to delete.")
            return
        
        # Get client ID and name
        values = self.client_tree.item(selected_item[0], "values")
        client_id = values[0]
        client_name = values[1]
        
        # Confirm deletion
        from model.application_settings import SettingsManager
        if SettingsManager().should_confirm_delete() and not messagebox.askyesno("Confirm Deletion",
                                  f"Are you sure you want to delete client '{client_name}'?\n\n"
                                  "This action cannot be undone."):
            return
        
        # Delete client
        try:
            self.client_model.delete_client(client_id)
            self.load_clients()
            messagebox.showinfo("Success", f"Client '{client_name}' deleted successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete client: {str(e)}")
    
    def select_client(self):
        """Select the client and return to the invoice form"""
        if not self.select_callback:
            return
        
        selected_item = self.client_tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a client.")
            return
        
        # Get client ID
        client_id = self.client_tree.item(selected_item[0], "values")[0]
        
        # Get client data
        client = self.client_model.get_by_id(client_id)
        
        # Call select callback
        self.select_callback(client)
        
        # Close the frame
        self.close_callback()
    
    def on_client_double_click(self, event):
        """Handle double click on client"""
        if self.select_callback:
            self.select_client()
        else:
            self.edit_selected_client()
    
    def show_context_menu(self, event):
        """Show context menu on right click"""
        # Select the item under the cursor
        item = self.client_tree.identify_row(event.y)
        if item:
            self.client_tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)


class ClientEntryDialog(tk.Toplevel):
    """Dialog for adding or editing a client"""
    
    def __init__(self, parent, db_path, callback, client_id=None):
        super().__init__(parent)
        self.parent = parent
        self.db_path = db_path
        self.callback = callback
        self.client_id = client_id
        
        # Initialize client model
        self.client_model = Client(db_path)
        
        # Configure dialog
        self.title("Add Client" if not client_id else "Edit Client")
        self.geometry("500x500")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        # Create UI
        self.create_widgets()
        
        # Load client data if editing
        if client_id:
            self.load_client_data()
    
    def create_widgets(self):
        """Create the UI widgets"""
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Form frame
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill="both", expand=True)
        
        # Client information fields
        # Name (required)
        name_frame = ttk.Frame(form_frame)
        name_frame.pack(fill="x", pady=5)
        
        ttk.Label(name_frame, text="Name*:", width=15).pack(side="left")
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(name_frame, textvariable=self.name_var)
        name_entry.pack(side="left", fill="x", expand=True)
        
        # Company name
        company_frame = ttk.Frame(form_frame)
        company_frame.pack(fill="x", pady=5)
        
        ttk.Label(company_frame, text="Company:", width=15).pack(side="left")
        self.company_var = tk.StringVar()
        company_entry = ttk.Entry(company_frame, textvariable=self.company_var)
        company_entry.pack(side="left", fill="x", expand=True)
        
        # Email
        email_frame = ttk.Frame(form_frame)
        email_frame.pack(fill="x", pady=5)
        
        ttk.Label(email_frame, text="Email:", width=15).pack(side="left")
        self.email_var = tk.StringVar()
        email_entry = ttk.Entry(email_frame, textvariable=self.email_var)
        email_entry.pack(side="left", fill="x", expand=True)
        
        # Phone
        phone_frame = ttk.Frame(form_frame)
        phone_frame.pack(fill="x", pady=5)
        
        ttk.Label(phone_frame, text="Phone:", width=15).pack(side="left")
        self.phone_var = tk.StringVar()
        phone_entry = ttk.Entry(phone_frame, textvariable=self.phone_var)
        phone_entry.pack(side="left", fill="x", expand=True)
        
        # Address
        address_frame = ttk.Frame(form_frame)
        address_frame.pack(fill="x", pady=5)
        
        ttk.Label(address_frame, text="Address:", width=15).pack(side="left")
        self.address_var = tk.StringVar()
        address_entry = ttk.Entry(address_frame, textvariable=self.address_var)
        address_entry.pack(side="left", fill="x", expand=True)
        
        # City
        city_frame = ttk.Frame(form_frame)
        city_frame.pack(fill="x", pady=5)
        
        ttk.Label(city_frame, text="City:", width=15).pack(side="left")
        self.city_var = tk.StringVar()
        city_entry = ttk.Entry(city_frame, textvariable=self.city_var)
        city_entry.pack(side="left", fill="x", expand=True)
        
        # State
        state_frame = ttk.Frame(form_frame)
        state_frame.pack(fill="x", pady=5)
        
        ttk.Label(state_frame, text="State:", width=15).pack(side="left")
        self.state_var = tk.StringVar()
        state_entry = ttk.Entry(state_frame, textvariable=self.state_var)
        state_entry.pack(side="left", fill="x", expand=True)
        
        # Zip code
        zip_frame = ttk.Frame(form_frame)
        zip_frame.pack(fill="x", pady=5)
        
        ttk.Label(zip_frame, text="Zip Code:", width=15).pack(side="left")
        self.zip_var = tk.StringVar()
        zip_entry = ttk.Entry(zip_frame, textvariable=self.zip_var)
        zip_entry.pack(side="left", fill="x", expand=True)
        
        # Country
        country_frame = ttk.Frame(form_frame)
        country_frame.pack(fill="x", pady=5)
        
        ttk.Label(country_frame, text="Country:", width=15).pack(side="left")
        self.country_var = tk.StringVar()
        country_entry = ttk.Entry(country_frame, textvariable=self.country_var)
        country_entry.pack(side="left", fill="x", expand=True)
        
        # Tax ID
        tax_id_frame = ttk.Frame(form_frame)
        tax_id_frame.pack(fill="x", pady=5)
        
        ttk.Label(tax_id_frame, text="Tax ID:", width=15).pack(side="left")
        self.tax_id_var = tk.StringVar()
        tax_id_entry = ttk.Entry(tax_id_frame, textvariable=self.tax_id_var)
        tax_id_entry.pack(side="left", fill="x", expand=True)
        
        # Notes
        notes_frame = ttk.Frame(form_frame)
        notes_frame.pack(fill="x", pady=5)
        
        ttk.Label(notes_frame, text="Notes:", width=15).pack(side="left", anchor="n")
        self.notes_var = tk.StringVar()
        notes_entry = ttk.Entry(notes_frame, textvariable=self.notes_var)
        notes_entry.pack(side="left", fill="x", expand=True)
        
        # Error message
        self.error_var = tk.StringVar()
        error_label = ttk.Label(form_frame, textvariable=self.error_var, foreground="red")
        error_label.pack(fill="x", pady=5)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=10)
        
        save_button = ttk.Button(button_frame, text="Save", command=self.save_client, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))
        
        cancel_button = ttk.Button(button_frame, text="Cancel", command=self.destroy, bootstyle=SECONDARY)
        cancel_button.pack(side="left")
    
    def load_client_data(self):
        """Load client data if editing"""
        client = self.client_model.get_by_id(self.client_id)
        if not client:
            messagebox.showerror("Error", f"Client with ID {self.client_id} not found")
            self.destroy()
            return
        
        # Set form values
        self.name_var.set(client.get("name", ""))
        self.company_var.set(client.get("company_name", ""))
        self.email_var.set(client.get("email", ""))
        self.phone_var.set(client.get("phone", ""))
        self.address_var.set(client.get("address", ""))
        self.city_var.set(client.get("city", ""))
        self.state_var.set(client.get("state", ""))
        self.zip_var.set(client.get("zip_code", ""))
        self.country_var.set(client.get("country", ""))
        self.tax_id_var.set(client.get("tax_id", ""))
        self.notes_var.set(client.get("notes", ""))
    
    def save_client(self):
        """Save the client data"""
        # Validate required fields
        if not self.name_var.get():
            self.error_var.set("Client name is required")
            return
        
        # Prepare client data
        client_data = {
            "name": self.name_var.get(),
            "company_name": self.company_var.get(),
            "email": self.email_var.get(),
            "phone": self.phone_var.get(),
            "address": self.address_var.get(),
            "city": self.city_var.get(),
            "state": self.state_var.get(),
            "zip_code": self.zip_var.get(),
            "country": self.country_var.get(),
            "tax_id": self.tax_id_var.get(),
            "notes": self.notes_var.get()
        }
        
        try:
            if self.client_id:
                # Update existing client
                self.client_model.update_client(self.client_id, client_data)
                messagebox.showinfo("Success", "Client updated successfully")
            else:
                # Add new client
                self.client_model.add_client(client_data)
                messagebox.showinfo("Success", "Client added successfully")
            
            # Refresh client list
            self.callback()
            
            # Close dialog
            self.destroy()
        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")
