import logging
import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.toast import ToastNotification
from ttkbootstrap.scrolled import ScrolledFrame
from PIL import Image, ImageTk, ImageDraw
import os

logger = logging.getLogger(__name__)


class DesignTokens:
    """Centralized UI Design System Tokens for Cashbook."""
    FONT_PAGE_TITLE = ("TkDefaultFont", 18, "bold")
    FONT_SECTION_HEADER = ("TkDefaultFont", 14, "bold")
    FONT_SUBTITLE = ("TkDefaultFont", 12, "bold")
    FONT_BODY = ("TkDefaultFont", 10)
    FONT_MUTED = ("TkDefaultFont", 9)
    FONT_AMOUNT = ("TkDefaultFont", 11, "bold")

    COLOR_PRIMARY = "#0078D4"
    COLOR_SUCCESS = "#006400"
    COLOR_DANGER = "#8B0000"
    COLOR_WARNING = "#FFB900"
    COLOR_MUTED = "#5E5E5E"

    @staticmethod
    def apply_treeview_theme(tree, row_height: int = 32):
        """Applies a high-readability row height and clean styling to a Treeview widget."""
        try:
            style = ttk.Style()
            style_name = f"CustomRow{row_height}.Treeview"
            style.configure(style_name, rowheight=row_height, font=DesignTokens.FONT_BODY)
            style.configure(f"{style_name}.Heading", font=DesignTokens.FONT_MUTED)
            tree.configure(style=style_name)
        except Exception as e:
            logger.debug(f"Error configuring treeview style: {e}")


class ModernUI:
    """
    Class to provide modern UI components for the dashboard
    """

    def __init__(self):
        # Define colors based on style guide
        self.colors = {
            'primary': '#0078D4',  # Windows Blue
            'secondary': '#EFF6FC',  # Light Blue
            'accent': '#006400',  # Green (for income/positive)
            'destructive': '#8b0000',  # Red (for expenses/negative)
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
                        font=("TkDefaultFont", 11))
        style.configure("SidebarItemTextActive.TLabel",
                        background=self.colors['secondary'],
                        foreground=self.colors['primary'],
                        font=("TkDefaultFont", 11, "bold"))

        # Focus indicator styles
        style.configure("SidebarItemFocused.TFrame",
                        background=self.colors['background_subtle'],
                        borderwidth=2,
                        relief="solid")
        style.configure("SidebarItemTextFocused.TLabel",
                        background=self.colors['background_subtle'],
                        foreground=self.colors['primary'],
                        font=("TkDefaultFont", 11))

        # Set sidebar background
        sidebar_frame.configure(style="Sidebar.TFrame")

        # Store active item
        self.active_sidebar_item = None
        self.sidebar_items = {}
        self._sidebar_item_order = []
        self._sidebar_callback = callback

        # Create sidebar items
        for idx, item in enumerate(items):
            item_frame = ttk.Frame(sidebar_frame, style="SidebarItem.TFrame", cursor="hand2")
            item_frame.pack(fill="x", pady=2)

            # Make item focusable for keyboard navigation
            item_frame.configure(takefocus=True)

            # Create horizontal layout for icon and text
            icon_label = ttk.Label(item_frame, text=item.get('icon', '•'),
                                   font=("TkDefaultFont", 14),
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
            self._sidebar_item_order.append(item['id'])

            # Bind click event
            item_frame.bind("<Button-1>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))
            icon_label.bind("<Button-1>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))
            text_label.bind("<Button-1>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))

            # Keyboard bindings: activate on Return/Space
            item_frame.bind("<Return>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))
            item_frame.bind("<space>", lambda e, id=item['id']: self._on_sidebar_item_click(id, callback))

            # Keyboard bindings: navigate with Up/Down arrows
            item_frame.bind("<Up>", lambda e, i=idx: self._focus_prev_sidebar_item(i))
            item_frame.bind("<Down>", lambda e, i=idx: self._focus_next_sidebar_item(i))

            # Visual focus indicator
            item_frame.bind("<FocusIn>", lambda e, id=item['id']: self._on_sidebar_item_focus_in(id))
            item_frame.bind("<FocusOut>", lambda e, id=item['id']: self._on_sidebar_item_focus_out(id))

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
            except Exception as e:
                logger.debug(f"Suppressed: {e}")
                hover_color = "#E0E0E0"
            frame.configure(background=hover_color)
            for child in frame.winfo_children():
                child.configure(background=hover_color)

    def _on_sidebar_item_leave(self, frame, item_id):
        """Handle sidebar item hover leave"""
        if item_id != self.active_sidebar_item:
            # Preserve focus style if the item currently has keyboard focus
            try:
                if frame.focus_displayof() and frame == frame.focus_get():
                    return
            except Exception:
                pass
            frame.configure(style="SidebarItem.TFrame")
            for child in frame.winfo_children():
                child.configure(style="SidebarItemText.TLabel")

    def _focus_prev_sidebar_item(self, current_idx):
        """Move keyboard focus to the previous sidebar item"""
        if current_idx > 0:
            prev_id = self._sidebar_item_order[current_idx - 1]
            self.sidebar_items[prev_id]['frame'].focus_set()
        return "break"

    def _focus_next_sidebar_item(self, current_idx):
        """Move keyboard focus to the next sidebar item"""
        if current_idx < len(self._sidebar_item_order) - 1:
            next_id = self._sidebar_item_order[current_idx + 1]
            self.sidebar_items[next_id]['frame'].focus_set()
        return "break"

    def _on_sidebar_item_focus_in(self, item_id):
        """Show visual focus indicator on sidebar item"""
        if item_id != self.active_sidebar_item:
            item = self.sidebar_items[item_id]
            item['frame'].configure(style="SidebarItemFocused.TFrame")
            item['icon_label'].configure(style="SidebarItemTextFocused.TLabel")
            item['text_label'].configure(style="SidebarItemTextFocused.TLabel")

    def _on_sidebar_item_focus_out(self, item_id):
        """Remove visual focus indicator from sidebar item"""
        if item_id != self.active_sidebar_item:
            item = self.sidebar_items[item_id]
            item['frame'].configure(style="SidebarItem.TFrame")
            item['icon_label'].configure(style="SidebarItemText.TLabel")
            item['text_label'].configure(style="SidebarItemText.TLabel")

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
        title_label = ttk.Label(card_frame, text=title, font=("TkDefaultFont", 14, "bold"))
        title_label.pack(anchor="w", pady=(0, 10))

        # Add separator
        separator = ttk.Separator(card_frame, orient="horizontal")
        separator.pack(fill="x", pady=(0, 10))

        # Add content
        if content:
            if isinstance(content, str):
                content_label = ttk.Label(card_frame, text=content, wraplength=width - 30 if width else 300)
                content_label.pack(fill="both", expand=True)
            else:
                content.pack(fill="both", expand=True)

        # Add footer
        if footer:
            footer_separator = ttk.Separator(card_frame, orient="horizontal")
            footer_separator.pack(fill="x", pady=10)

            if isinstance(footer, str):
                footer_label = ttk.Label(card_frame, text=footer,
                                         font=("TkDefaultFont", 9),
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
                                   font=("TkDefaultFont", 16, "bold"),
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
                                font=("TkDefaultFont", 11),
                                foreground=self.colors['text_secondary'])
        title_label.pack(anchor="w")

        # Create value
        value_color = color if color else self.colors['text_primary']
        value_label = ttk.Label(content_frame, text=value,
                                font=("TkDefaultFont", 18, "bold"),
                                foreground=value_color)
        value_label.pack(anchor="w")

        # Create subtitle if provided
        if subtitle:
            subtitle_label = ttk.Label(content_frame, text=subtitle,
                                       font=("TkDefaultFont", 9),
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
        search_icon = ttk.Label(frame, text="🔍", font=("TkDefaultFont", 11))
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
