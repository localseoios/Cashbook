import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class ResponsiveFrame(ttk.Frame):
    """Base frame class with responsive design utilities"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        # Configure the frame to expand
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
    
    def configure_grid_weights(self, rows=1, columns=1):
        """Configure grid weights for responsive layout"""
        for i in range(rows):
            self.grid_rowconfigure(i, weight=1)
        for i in range(columns):
            self.grid_columnconfigure(i, weight=1)
    
    def create_responsive_treeview(self, parent, columns, **kwargs):
        """Create a treeview with responsive design"""
        # Remove fixed height if present
        if 'height' in kwargs:
            del kwargs['height']
        
        # Create frame for treeview and scrollbars
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True)
        
        # Create treeview
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", **kwargs)
        
        # Add scrollbars
        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        h_scroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        # Pack scrollbars and treeview
        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        tree.pack(side="left", fill="both", expand=True)
        
        return tree, tree_frame
    
    def configure_treeview_columns(self, tree, column_configs):
        """Configure treeview columns with responsive settings
        
        column_configs: list of dicts with keys:
            - name: column name
            - heading: column heading text
            - width: initial width
            - anchor: text alignment
            - stretch: whether column should stretch (at least one should be True)
        """
        # Ensure at least one column has stretch=True
        has_stretch = any(config.get('stretch', False) for config in column_configs)
        if not has_stretch and column_configs:
            # Make the last column stretchable by default
            column_configs[-1]['stretch'] = True
        
        for config in column_configs:
            col_name = config['name']
            tree.heading(col_name, text=config.get('heading', col_name), 
                        anchor=config.get('anchor', 'w'))
            tree.column(col_name, 
                       width=config.get('width', 100),
                       minwidth=config.get('minwidth', 50),
                       anchor=config.get('anchor', 'w'),
                       stretch=config.get('stretch', False))
    
    def create_responsive_button(self, parent, text, command, **kwargs):
        """Create a button without fixed width"""
        # Remove fixed width if present
        if 'width' in kwargs:
            del kwargs['width']
        
        button = ttk.Button(parent, text=text, command=command, **kwargs)
        return button
    
    def create_responsive_entry(self, parent, **kwargs):
        """Create an entry without fixed width"""
        # Remove fixed width if present
        if 'width' in kwargs:
            del kwargs['width']
        
        entry = ttk.Entry(parent, **kwargs)
        return entry
    
    def create_responsive_text(self, parent, **kwargs):
        """Create a text widget that resizes with the window"""
        # Store original dimensions for minimum size
        min_height = kwargs.pop('height', 5)
        min_width = kwargs.pop('width', 50)
        
        # Create frame for text widget
        text_frame = ttk.Frame(parent)
        
        # Create text widget
        text = tk.Text(text_frame, wrap="word", **kwargs)
        
        # Add scrollbars
        v_scroll = ttk.Scrollbar(text_frame, orient="vertical", command=text.yview)
        h_scroll = ttk.Scrollbar(text_frame, orient="horizontal", command=text.xview)
        text.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        # Pack scrollbars and text
        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        text.pack(side="left", fill="both", expand=True)
        
        # Set minimum size
        text.configure(height=min_height, width=min_width)
        
        return text, text_frame


def make_frame_responsive(frame):
    """Make an existing frame responsive"""
    # Configure grid weights for the frame
    frame.grid_rowconfigure(0, weight=1)
    frame.grid_columnconfigure(0, weight=1)
    
    # If the frame is packed, ensure it expands
    if frame.winfo_manager() == "pack":
        frame.pack_configure(fill="both", expand=True)
    elif frame.winfo_manager() == "grid":
        frame.grid_configure(sticky="nsew")


def responsive_grid(widget, row=0, column=0, **kwargs):
    """Grid a widget with responsive defaults"""
    defaults = {
        'sticky': 'nsew',
        'padx': 5,
        'pady': 5
    }
    defaults.update(kwargs)
    widget.grid(row=row, column=column, **defaults)


def responsive_pack(widget, **kwargs):
    """Pack a widget with responsive defaults"""
    defaults = {
        'fill': 'both',
        'expand': True,
        'padx': 5,
        'pady': 5
    }
    # Override defaults with any provided kwargs
    for key, value in kwargs.items():
        defaults[key] = value
    widget.pack(**defaults)