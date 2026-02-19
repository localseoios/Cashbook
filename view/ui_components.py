import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.toast import ToastNotification
from ttkbootstrap.scrolled import ScrolledFrame
from PIL import Image, ImageTk, ImageDraw
import os

class ModernUI:
    """
    Class to provide modern UI components for the dashboard
    """
    def __init__(self):
        # Define colors based on style guide
        self.colors = {
            'primary': '#0078D4',  # Windows Blue
            'secondary': '#EFF6FC',  # Light Blue
            'accent': '#107C10',  # Green (for income/positive)
            'destructive': '#D83B01',  # Red/Orange (for expenses/negative)
            'warning': '#FFB900',  # Yellow
            'text_primary': '#1C1C1C',  # Near Black
            'text_secondary': '#5E5E5E',  # Dark Gray
            'background_main': '#FFFFFF',  # White
            'background_subtle': '#F3F3F3',  # Light Gray
            'border': '#D1D1D1'  # Medium Gray
        }
    
    def create_sidebar(self, parent, items, callback, width=240):
        """
        Create a modern sidebar with icons and labels
        
        Args:
            parent: Parent widget
            items: List of dictionaries with 'id', 'text', and 'icon' keys
            callback: Function to call when an item is clicked
            width: Width of the sidebar
            
        Returns:
            Frame containing the sidebar
        """
        # Create sidebar frame
        sidebar_frame = ttk.Frame(parent, width=width)
        
        # Create style for sidebar items
        style = ttk.Style()
        style.configure("Sidebar.TFrame", background=self.colors['background_subtle'])
        style.configure("SidebarItem.TFrame", background=self.colors['background_subtle'])
        style.configure("SidebarItemActive.TFrame", background=self.colors['secondary'])
        style.configure("SidebarItemText.TLabel", 
                        background=self.colors['background_subtle'],
                        font=("Segoe UI", 11))
        style.configure("SidebarItemTextActive.TLabel", 
                        background=self.colors['secondary'],
                        foreground=self.colors['primary'],
                        font=("Segoe UI", 11, "bold"))
        
        # Set sidebar background
        sidebar_frame.configure(style="Sidebar.TFrame")
        
        # Store active item
        self.active_sidebar_item = None
        self.sidebar_items = {}
        
        # Create sidebar items
        for item in items:
            item_frame = ttk.Frame(sidebar_frame, style="SidebarItem.TFrame", cursor="hand2")
            item_frame.pack(fill="x", pady=2)
            
            # Create horizontal layout for icon and text
            icon_label = ttk.Label(item_frame, text=item.get('icon', '•'), 
                                  font=("Segoe UI", 14),
                                  style="SidebarItemText.TLabel",
                                  width=2)
            icon_label.pack(side="left", padx=(15, 10), pady=10)
            
            text_label = ttk.Label(item_frame, text=item['text'], 
                                  style="SidebarItemText.TLabel")
            text_label.pack(side="left", fill="x", expand=True, pady=10)
            
            # Store references to frames and labels
            self.sidebar_items[item['id']] = {
                'frame': item_frame,
                'icon_label': icon_label,
                'text_label': text_label
            }
            
            # Bind click event
            item_frame.bind("<Button-1>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))
            icon_label.bind("<Button-1>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))
            text_label.bind("<Button-1>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))
            
            # Add hover effect
            item_frame.bind("<Enter>", lambda e, f=item_frame: self._on_sidebar_item_enter(f))
            item_frame.bind("<Leave>", lambda e, f=item_frame, id=item['id']: self._on_sidebar_item_leave(f, id))
            
        return sidebar_frame
    
    def _on_sidebar_item_click(self, item_id, callback):
        """Handle sidebar item click"""
        # Deactivate previous item
        if self.active_sidebar_item:
            prev_item = self.sidebar_items[self.active_sidebar_item]
            prev_item['frame'].configure(style="SidebarItem.TFrame")
            prev_item['icon_label'].configure(style="SidebarItemText.TLabel")
            prev_item['text_label'].configure(style="SidebarItemText.TLabel")
        
        # Activate new item
        self.active_sidebar_item = item_id
        new_item = self.sidebar_items[item_id]
        new_item['frame'].configure(style="SidebarItemActive.TFrame")
        new_item['icon_label'].configure(style="SidebarItemTextActive.TLabel")
        new_item['text_label'].configure(style="SidebarItemTextActive.TLabel")
        
        # Call callback
        callback(item_id)
    
    def _on_sidebar_item_enter(self, frame):
        """Handle sidebar item hover enter"""
        if frame != self.sidebar_items.get(self.active_sidebar_item, {}).get('frame'):
            try:
                hover_color = ttk.Style().lookup("TFrame", "background", default="#E5E5E5")
                # Slightly darken the theme background for hover effect
                hover_color = "#E0E0E0"
            except Exception:
                hover_color = "#E0E0E0"
            frame.configure(background=hover_color)
            for child in frame.winfo_children():
                child.configure(background=hover_color)
    
    def _on_sidebar_item_leave(self, frame, item_id):
        """Handle sidebar item hover leave"""
        if item_id != self.active_sidebar_item:
            frame.configure(style="SidebarItem.TFrame")
            for child in frame.winfo_children():
                child.configure(style="SidebarItemText.TLabel")
    
    def create_card(self, parent, title, content=None, footer=None, width=None, height=None):
        """
        Create a modern card component
        
        Args:
            parent: Parent widget
            title: Card title
            content: Content to display in the card (widget or text)
            footer: Footer content (widget or text)
            width: Card width
            height: Card height
            
        Returns:
            Frame containing the card
        """
        # Create card frame
        card_frame = ttk.Frame(parent, padding=15)
        
        # Set card size if specified
        if width:
            card_frame.configure(width=width)
        if height:
            card_frame.configure(height=height)
        
        # Create card title
        title_label = ttk.Label(card_frame, text=title, font=("Segoe UI", 14, "bold"))
        title_label.pack(anchor="w", pady=(0, 10))
        
        # Add separator
        separator = ttk.Separator(card_frame, orient="horizontal")
        separator.pack(fill="x", pady=(0, 10))
        
        # Add content
        if content:
            if isinstance(content, str):
                content_label = ttk.Label(card_frame, text=content, wraplength=width-30 if width else 300)
                content_label.pack(fill="both", expand=True)
            else:
                content.pack(fill="both", expand=True)
        
        # Add footer
        if footer:
            footer_separator = ttk.Separator(card_frame, orient="horizontal")
            footer_separator.pack(fill="x", pady=10)
            
            if isinstance(footer, str):
                footer_label = ttk.Label(card_frame, text=footer, 
                                        font=("Segoe UI", 9),
                                        foreground=self.colors['text_secondary'])
                footer_label.pack(anchor="e")
            else:
                footer.pack(fill="x")
        
        return card_frame
    
    def create_stat_card(self, parent, title, value, subtitle=None, icon=None, color=None, width=None, height=None):
        """
        Create a card displaying a statistic
        
        Args:
            parent: Parent widget
            title: Statistic title
            value: Statistic value
            subtitle: Additional information
            icon: Icon character or text
            color: Color for the value
            width: Card width
            height: Card height
            
        Returns:
            Frame containing the stat card
        """
        # Create card frame
        card_frame = ttk.Frame(parent, padding=15)
        
        # Set card size if specified
        if width:
            card_frame.configure(width=width)
        if height:
            card_frame.configure(height=height)
        
        # Create horizontal layout
        if icon:
            # Create icon with circle background
            icon_size = 40
            icon_frame = ttk.Frame(card_frame, width=icon_size, height=icon_size)
            icon_frame.pack(side="left", padx=(0, 15))
            icon_frame.pack_propagate(False)
            
            icon_color = color if color else self.colors['primary']
            icon_label = ttk.Label(icon_frame, text=icon, 
                                  font=("Segoe UI", 16, "bold"),
                                  foreground="white",
                                  background=icon_color,
                                  anchor="center")
            icon_label.pack(fill="both", expand=True)
            
            # Make the label circular
            icon_label.bind("<Configure>", lambda e: self._make_circle(icon_label, icon_color))
        
        # Create content frame
        content_frame = ttk.Frame(card_frame)
        content_frame.pack(side="left", fill="both", expand=True)
        
        # Create title
        title_label = ttk.Label(content_frame, text=title, 
                               font=("Segoe UI", 11),
                               foreground=self.colors['text_secondary'])
        title_label.pack(anchor="w")
        
        # Create value
        value_color = color if color else self.colors['text_primary']
        value_label = ttk.Label(content_frame, text=value, 
                               font=("Segoe UI", 18, "bold"),
                               foreground=value_color)
        value_label.pack(anchor="w")
        
        # Create subtitle if provided
        if subtitle:
            subtitle_label = ttk.Label(content_frame, text=subtitle, 
                                      font=("Segoe UI", 9),
                                      foreground=self.colors['text_secondary'])
            subtitle_label.pack(anchor="w", pady=(5, 0))
        
        return card_frame
    
    def _make_circle(self, label, color):
        """Make a label circular with the given background color"""
        width = label.winfo_width()
        height = label.winfo_height()
        
        # Create a circular image
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Draw circle
        draw.ellipse((0, 0, width, height), fill=color)
        
        # Convert to PhotoImage and set as background
        photo_image = ImageTk.PhotoImage(image)
        label.configure(image=photo_image, compound="center")
        label.image = photo_image  # Keep a reference
    
    def create_date_range_selector(self, parent, callback):
        """
        Create a date range selector component
        
        Args:
            parent: Parent widget
            callback: Function to call when date range changes
            
        Returns:
            Frame containing the date range selector
        """
        frame = ttk.Frame(parent)
        
        # Create date range options
        options = ["Today", "Yesterday", "Last 7 Days", "Last 30 Days", 
                  "This Month", "Last Month", "This Year", "Custom..."]
        
        # Create combobox
        label = ttk.Label(frame, text="Date Range:")
        label.pack(side="left", padx=(0, 5))
        
        combobox = ttk.Combobox(frame, values=options, state="readonly", width=15)
        combobox.current(2)  # Default to "Last 7 Days"
        combobox.pack(side="left")
        
        # Bind change event
        combobox.bind("<<ComboboxSelected>>", lambda e: callback(combobox.get()))
        
        return frame
    
    def create_search_box(self, parent, callback, placeholder="Search..."):
        """
        Create a modern search box
        
        Args:
            parent: Parent widget
            callback: Function to call when search text changes
            placeholder: Placeholder text
            
        Returns:
            Frame containing the search box
        """
        frame = ttk.Frame(parent)
        
        # Create search icon
        search_icon = ttk.Label(frame, text="🔍", font=("Segoe UI", 11))
        search_icon.pack(side="left", padx=(0, 5))
        
        # Create search entry
        search_var = tk.StringVar()
        search_var.trace("w", lambda name, index, mode: callback(search_var.get()))
        
        search_entry = ttk.Entry(frame, textvariable=search_var, width=20)
        search_entry.pack(side="left", fill="x", expand=True)
        
        # Add placeholder behavior
        search_entry.insert(0, placeholder)
        search_entry.configure(foreground=self.colors['text_secondary'])
        
        def on_focus_in(event):
            if search_entry.get() == placeholder:
                search_entry.delete(0, "end")
                search_entry.configure(foreground=self.colors['text_primary'])
        
        def on_focus_out(event):
            if not search_entry.get():
                search_entry.insert(0, placeholder)
                search_entry.configure(foreground=self.colors['text_secondary'])
        
        search_entry.bind("<FocusIn>", on_focus_in)
        search_entry.bind("<FocusOut>", on_focus_out)
        
        # Create clear button
        clear_button = ttk.Label(frame, text="✕", cursor="hand2")
        clear_button.pack(side="left", padx=5)
        
        def clear_search():
            search_entry.delete(0, "end")
            search_entry.insert(0, placeholder)
            search_entry.configure(foreground=self.colors['text_secondary'])
            callback("")
        
        clear_button.bind("<Button-1>", lambda e: clear_search())
        
        return frame
    
    def show_toast(self, title, message, duration=3000, bootstyle="light"):
        """
        Show a toast notification
        
        Args:
            title: Toast title
            message: Toast message
            duration: Duration in milliseconds
            bootstyle: Toast style (light, dark, primary, secondary, success, info, warning, danger)
        """
        toast = ToastNotification(
            title=title,
            message=message,
            duration=duration,
            bootstyle=bootstyle,
            position=("se", 10, 10)
        )
        toast.show_toast()
        
    def create_scrollable_frame(self, parent):
        """
        Create a scrollable frame
        
        Args:
            parent: Parent widget
            
        Returns:
            ScrolledFrame that can contain other widgets
        """
        return ScrolledFrame(parent, autohide=True)
