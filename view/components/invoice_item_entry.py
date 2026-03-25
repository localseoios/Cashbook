import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class InvoiceItemEntry(ttk.Frame):
    """Component for entering invoice line items"""
    
    def __init__(self, parent, on_change=None, on_delete=None, item_data=None):
        """Initialize the invoice item entry component
        
        Args:
            parent: Parent widget
            on_change: Callback function when item data changes
            on_delete: Callback function when delete button is clicked
            item_data: Initial item data (optional)
        """
        super().__init__(parent)
        self.parent = parent
        self.on_change = on_change
        self.on_delete = on_delete
        
        # Initialize variables
        self.description_var = tk.StringVar()
        self.quantity_var = tk.StringVar(value="1")
        self.unit_price_var = tk.StringVar(value="0.00")
        self.tax_rate_var = tk.StringVar(value="0.0")
        self.amount_var = tk.StringVar(value="0.00")
        
        # Set initial values if provided
        if item_data:
            self.description_var.set(item_data.get("description", ""))
            self.quantity_var.set(str(item_data.get("quantity", 1)))
            self.unit_price_var.set(str(item_data.get("unit_price", 0.00)))
            self.tax_rate_var.set(str(item_data.get("tax_rate", 0.0)))
            self.amount_var.set(str(item_data.get("amount", 0.00)))
        
        # Create UI
        self.create_widgets()
        
        # Calculate initial amount
        self.calculate_amount()
    
    def create_widgets(self):
        """Create the UI widgets"""
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="x", expand=True, pady=2)
        
        # Description
        description_frame = ttk.Frame(main_frame)
        description_frame.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.description_entry = ttk.Entry(
            description_frame, 
            textvariable=self.description_var,
            width=30
        )
        self.description_entry.pack(fill="x", expand=True)
        self.description_var.trace("w", lambda *args: self.on_item_change())
        
        # Quantity
        quantity_frame = ttk.Frame(main_frame)
        quantity_frame.pack(side="left", padx=(0, 5))
        
        self.quantity_entry = ttk.Entry(
            quantity_frame,
            textvariable=self.quantity_var,
            width=8,
            justify="right"
        )
        self.quantity_entry.pack()
        self.quantity_entry.bind("<FocusOut>", lambda e: self._validate_numeric(self.quantity_entry, "Quantity"))
        self.quantity_var.trace("w", lambda *args: self.calculate_amount())
        
        # Unit price
        unit_price_frame = ttk.Frame(main_frame)
        unit_price_frame.pack(side="left", padx=(0, 5))
        
        self.unit_price_entry = ttk.Entry(
            unit_price_frame,
            textvariable=self.unit_price_var,
            width=10,
            justify="right"
        )
        self.unit_price_entry.pack()
        self.unit_price_entry.bind("<FocusOut>", lambda e: self._validate_numeric(self.unit_price_entry, "Unit Price"))
        self.unit_price_var.trace("w", lambda *args: self.calculate_amount())
        
        # Tax rate
        tax_rate_frame = ttk.Frame(main_frame)
        tax_rate_frame.pack(side="left", padx=(0, 5))
        
        self.tax_rate_entry = ttk.Entry(
            tax_rate_frame,
            textvariable=self.tax_rate_var,
            width=6,
            justify="right"
        )
        self.tax_rate_entry.pack()
        self.tax_rate_entry.bind("<FocusOut>", lambda e: self._validate_numeric(self.tax_rate_entry, "Tax Rate"))
        self.tax_rate_var.trace("w", lambda *args: self.calculate_amount())
        
        # Amount (calculated)
        amount_frame = ttk.Frame(main_frame)
        amount_frame.pack(side="left", padx=(0, 5))
        
        self.amount_label = ttk.Label(
            amount_frame, 
            textvariable=self.amount_var,
            width=10,
            anchor="e"
        )
        self.amount_label.pack()
        
        # Delete button
        if self.on_delete:
            delete_button = ttk.Button(
                main_frame, 
                text="×", 
                command=self.on_delete,
                bootstyle=DANGER,
                width=2
            )
            delete_button.pack(side="left")
    
    def _validate_numeric(self, entry, field_name="Value"):
        """Validate that entry contains a valid number on focus out."""
        val = entry.get().strip()
        if val and val != "":
            try:
                float(val.replace(",", ""))
                entry.configure(bootstyle="default")
            except ValueError:
                entry.configure(bootstyle="danger")
        else:
            entry.configure(bootstyle="default")

    def calculate_amount(self):
        """Calculate the line amount based on quantity, unit price, and tax rate"""
        try:
            quantity = float(self.quantity_var.get().replace(',', '.'))
            unit_price = float(self.unit_price_var.get().replace(',', '.'))
            tax_rate = float(self.tax_rate_var.get().replace(',', '.'))
            
            # Calculate amount including tax
            amount = quantity * unit_price * (1 + tax_rate / 100)
            self.amount_var.set(f"{amount:.2f}")
            
            # Notify parent of change
            self.on_item_change()
        except ValueError:
            # Handle invalid input
            self.amount_var.set("0.00")
    
    def on_item_change(self):
        """Notify parent of item data change"""
        if self.on_change:
            self.on_change(self.get_item_data())
    
    def get_item_data(self):
        """Get the current item data
        
        Returns:
            dict: Dictionary containing item data
        """
        try:
            quantity = float(self.quantity_var.get().replace(',', '.'))
            unit_price = float(self.unit_price_var.get().replace(',', '.'))
            tax_rate = float(self.tax_rate_var.get().replace(',', '.'))
            amount = float(self.amount_var.get().replace(',', '.'))
        except ValueError:
            quantity = 0
            unit_price = 0
            tax_rate = 0
            amount = 0
        
        return {
            "description": self.description_var.get(),
            "quantity": quantity,
            "unit_price": unit_price,
            "tax_rate": tax_rate,
            "amount": amount
        }
