import csv
import concurrent.futures
import datetime
import json
import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import logging
log = logging.getLogger(__name__)

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.bank_format_template import BankFormatTemplate
from model.transaction import TransactionManager
from utils.bank_statement_importer import BankStatementImporter
from utils.duplicate_detector import DuplicateDetector
from utils.responsive_utils import ResponsiveFrame, responsive_pack
from utils.intelligent_qif_parser import IntelligentQIFParser
from utils.optimized_import_manager import get_import_manager
from utils.performance_logger import logger
from utils.error_handling import CashbookError
from utils.tooltip_utils import add_tooltip


class GradientProgressBar(tk.Canvas):
    """Custom progress bar with gradient colors and percentage display"""

    def __init__(self, parent, width=300, height=25, **kwargs):
        super().__init__(parent, width=width, height=height,
                         highlightthickness=0, **kwargs)
        self.width = width
        self.height = height
        self._progress = 0
        self._maximum = 100
        self._status_text = ""

        # Gradient colors (light green to dark green)
        self.start_color = (144, 238, 144)  # Light green
        self.end_color = (34, 139, 34)      # Forest green

        # Background and border colors
        self.bg_color = "#e0e0e0"
        self.border_color = "#999999"

        # Draw initial state
        self._draw()

        # Bind resize
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event):
        """Handle resize events"""
        self.width = event.width
        self.height = event.height
        self._draw()

    def _interpolate_color(self, progress_ratio):
        """Interpolate between start and end colors based on progress"""
        r = int(self.start_color[0] + (self.end_color[0] - self.start_color[0]) * progress_ratio)
        g = int(self.start_color[1] + (self.end_color[1] - self.start_color[1]) * progress_ratio)
        b = int(self.start_color[2] + (self.end_color[2] - self.start_color[2]) * progress_ratio)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _draw(self):
        """Draw the progress bar with gradient"""
        self.delete("all")

        # Draw background
        self.create_rectangle(0, 0, self.width, self.height,
                              fill=self.bg_color, outline=self.border_color)

        # Calculate progress width
        if self._maximum > 0:
            progress_ratio = min(1.0, self._progress / self._maximum)
        else:
            progress_ratio = 0

        progress_width = int((self.width - 4) * progress_ratio)

        # Draw gradient progress bar
        if progress_width > 0:
            # Draw gradient using multiple thin rectangles
            num_segments = max(1, progress_width)
            for i in range(num_segments):
                segment_ratio = i / max(1, progress_width - 1) if progress_width > 1 else 1
                color = self._interpolate_color(segment_ratio * progress_ratio)
                x1 = 2 + i
                x2 = 3 + i
                self.create_rectangle(x1, 2, x2, self.height - 2,
                                      fill=color, outline=color)

        # Calculate percentage
        percentage = int(progress_ratio * 100)

        # Build display text
        if self._status_text:
            display_text = f"{self._status_text} - {percentage}%"
        else:
            display_text = f"{percentage}%"

        # Draw percentage text centered
        text_x = self.width // 2
        text_y = self.height // 2

        # Draw text with adaptive colors for visibility over the progress bar
        if percentage > 40:
            shadow_color = "#333333"
            text_color = "#FFFFFF"
        else:
            shadow_color = "#666666"
            text_color = "#000000"
        self.create_text(text_x + 1, text_y + 1, text=display_text,
                         font=("TkDefaultFont", 10, "bold"), fill=shadow_color)
        self.create_text(text_x, text_y, text=display_text,
                         font=("TkDefaultFont", 10, "bold"), fill=text_color)

    def set_progress(self, value, maximum=None, status_text=None):
        """Set progress value and optionally maximum and status text"""
        if maximum is not None:
            self._maximum = maximum
        self._progress = value
        if status_text is not None:
            self._status_text = status_text
        self._draw()
        self.update_idletasks()

    def set_status(self, text):
        """Set status text without changing progress"""
        self._status_text = text
        self._draw()
        self.update_idletasks()

    def reset(self):
        """Reset progress bar to initial state"""
        self._progress = 0
        self._maximum = 100
        self._status_text = ""
        self._draw()

    def complete(self):
        """Set progress to 100%"""
        self._progress = self._maximum
        self._draw()
        self.update_idletasks()

    # Compatibility with ttk.Progressbar interface
    def config(self, **kwargs):
        """Handle config for compatibility with ttk.Progressbar"""
        if 'mode' in kwargs:
            pass  # Ignore mode
        if 'maximum' in kwargs:
            self._maximum = kwargs['maximum']
        if 'value' in kwargs:
            self._progress = kwargs['value']
        self._draw()

    def __setitem__(self, key, value):
        """Support bracket notation for compatibility"""
        if key == 'value':
            self._progress = value
            self._draw()
            self.update_idletasks()
        elif key == 'maximum':
            self._maximum = value
            self._draw()

    def __getitem__(self, key):
        """Support bracket notation for reading values"""
        if key == 'value':
            return self._progress
        elif key == 'maximum':
            return self._maximum
        return None

    def stop(self):
        """Stop any animation (compatibility method)"""
        pass

    def start(self):
        """Start indeterminate animation (compatibility method)"""
        pass


class ImportFrame(ResponsiveFrame):
    """Modern, user-friendly transaction import frame with full screen support"""

    def __init__(self, parent, company_name, db_path, close_callback, refresh_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.refresh_callback = refresh_callback
        self.title = f"Import Transactions - {company_name}"

        # Create transaction manager
        self.transaction_manager = TransactionManager(self.db_path)

        # Create bank import components
        self.bank_template_manager = BankFormatTemplate(self.db_path)
        self.bank_importer = BankStatementImporter(self.db_path)
        self.duplicate_detector = DuplicateDetector(self.db_path)
        self.intelligent_qif_parser = IntelligentQIFParser()

        # Initialize optimized import manager
        self.import_manager = get_import_manager(self.db_path)

        # Initialize currency manager
        from model.currency_manager import currency_service

        # Import data
        self.file_path = None
        self.csv_data = []
        self.headers = []
        self.preview_data = []
        self.mapping = {}
        self.mapping_profiles = {}
        self.bank_templates = {}
        self.selected_template_id = None
        self.detected_format = None
        self.detected_delimiter = None
        self.detected_template = None

        # Step tracking
        self.current_step = 0
        self.total_steps = 3

        # Pending after() callback IDs for cleanup on destroy
        self._poll_id = None
        self._poll_main_app = None  # reference to widget owning the poll

        # Thread pool for background operations (reused across imports)
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

        # Create widgets
        self.create_widgets()

        # Initialize bank templates
        self.load_bank_templates()

        # F1 help binding
        self.bind("<F1>", lambda e: self._show_help())

    def _show_help(self):
        """Show context-sensitive help for import/export"""
        try:
            from utils.help_dialogs import HelpCenter
            HelpCenter.show(context_id="import_export")
        except Exception:
            pass

    def destroy(self):
        """Cancel any pending after() polling callbacks and shut down thread pool before destroying."""
        if self._poll_id is not None:
            target = self._poll_main_app or self
            try:
                target.after_cancel(self._poll_id)
            except Exception:
                pass
            self._poll_id = None
            self._poll_main_app = None
        if hasattr(self, '_executor') and self._executor is not None:
            self._executor.shutdown(wait=False)
            self._executor = None
        super().destroy()

    def create_widgets(self):
        """Create modern, user-friendly interface with full screen support"""
        # Configure main grid for full screen support
        self.grid_rowconfigure(0, weight=0)  # Header
        self.grid_rowconfigure(1, weight=1)  # Content
        self.grid_rowconfigure(2, weight=0)  # Actions
        self.grid_columnconfigure(0, weight=1)

        # Header section
        header_frame = ttk.Frame(self, padding=(20, 15, 20, 10))
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.grid_columnconfigure(1, weight=1)

        # Title and company info
        title_label = ttk.Label(header_frame, text="Import Transactions",
                                font=("TkDefaultFont", 16, "bold"))
        title_label.grid(row=0, column=0, sticky="w")

        company_label = ttk.Label(header_frame, text=f"Company: {self.company_name}",
                                  font=("TkDefaultFont", 10), bootstyle="secondary")
        company_label.grid(row=1, column=0, sticky="w", pady=(5, 0))

        # Close button
        close_button = ttk.Button(header_frame, text="Close",
                                  command=self.close_callback, bootstyle=DANGER, width=10)
        close_button.grid(row=0, column=2, sticky="e")
        add_tooltip(close_button, "Close import view")

        # Content section with notebook for better organization
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 10))

        # Create tabs
        self.create_file_selection_tab()
        self.create_preview_tab()
        self.create_mapping_tab()

        # Action buttons section
        action_frame = ttk.Frame(self, padding=(20, 10, 20, 15))
        action_frame.grid(row=2, column=0, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1)

        # Progress and status
        self.status_frame = ttk.Frame(action_frame)
        self.status_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.status_label = ttk.Label(self.status_frame, text="Ready to import - Select a file to begin")
        self.status_label.pack(side="left")

        # Custom gradient progress bar with percentage display
        self.progress_bar = GradientProgressBar(self.status_frame, height=28)
        self.progress_bar.pack(side="right", fill="x", expand=True, padx=(20, 0))

        # Main action buttons
        button_frame = ttk.Frame(action_frame)
        button_frame.grid(row=1, column=0, sticky="ew")

        # Back button
        self.back_button = ttk.Button(button_frame, text="← Back",
                                      command=self.previous_step, state="disabled")
        self.back_button.pack(side="left")
        add_tooltip(self.back_button, "Go to previous step")

        # Next/Import button
        self.next_button = ttk.Button(button_frame, text="Select File",
                                      command=self.next_step, bootstyle="primary")
        self.next_button.pack(side="right")
        add_tooltip(self.next_button, "Proceed to next step")

        # Cancel button
        cancel_button = ttk.Button(button_frame, text="Cancel",
                                   command=self.close_callback, bootstyle="secondary")
        cancel_button.pack(side="right", padx=(0, 10))
        add_tooltip(cancel_button, "Cancel import and close")

    def create_file_selection_tab(self):
        """Create file selection tab with drag & drop"""
        file_tab = ttk.Frame(self.notebook)
        self.notebook.add(file_tab, text="Select File")

        # Main content frame
        content_frame = ttk.Frame(file_tab, padding=30)
        content_frame.pack(fill="both", expand=True)

        # Instructions
        instructions = ttk.Label(content_frame,
                                 text="Select your bank statement file to import transactions.\n" +
                                 "Supported formats: CSV, QIF, Excel (XLSX)\n" +
                                 "We'll automatically detect the format and map your data.",
                                 font=("TkDefaultFont", 11), justify="center")
        instructions.pack(pady=(0, 30))

        # Large drag & drop area
        self.drop_frame = ttk.Frame(content_frame, relief="solid", borderwidth=2,
                                    style="Card.TFrame", padding=50)
        self.drop_frame.pack(fill="both", expand=True, pady=(0, 30))

        # Drop area content
        drop_icon = ttk.Label(self.drop_frame, text="[FILE]", font=("TkDefaultFont", 24, "bold"))
        drop_icon.pack(pady=(0, 20))

        drop_title = ttk.Label(self.drop_frame, text="Drag & Drop Your File Here",
                               font=("TkDefaultFont", 14, "bold"))
        drop_title.pack(pady=(0, 10))

        drop_subtitle = ttk.Label(self.drop_frame, text="or click the button below to browse",
                                  font=("TkDefaultFont", 10), bootstyle="secondary")
        drop_subtitle.pack(pady=(0, 30))

        # Browse button
        browse_btn = ttk.Button(self.drop_frame, text="Browse Files",
                                command=self.browse_file, bootstyle="primary",
                                style="Large.TButton")
        browse_btn.pack()
        add_tooltip(browse_btn, "Browse for CSV, QIF, or Excel files")

        # File info section
        self.file_info_frame = ttk.Frame(content_frame)
        self.file_info_frame.pack(fill="x")

        # Enable drag and drop
        self.setup_drag_drop()

        # Selected file display (initially hidden)
        self.selected_file_frame = ttk.Labelframe(content_frame, text="Selected File",
                                                  padding=15)

        self.file_path_var = tk.StringVar()
        self.file_name_label = ttk.Label(self.selected_file_frame, text="",
                                         font=("TkDefaultFont", 11, "bold"))
        self.file_name_label.pack(anchor="w")

        self.file_details_label = ttk.Label(self.selected_file_frame, text="",
                                            font=("TkDefaultFont", 9), bootstyle="secondary")
        self.file_details_label.pack(anchor="w", pady=(5, 0))

    def create_preview_tab(self):
        """Create preview tab to show file contents matching transaction table format"""
        preview_tab = ttk.Frame(self.notebook)
        self.notebook.add(preview_tab, text="Preview", state="disabled")

        # Content frame
        content_frame = ttk.Frame(preview_tab, padding=20)
        content_frame.pack(fill="both", expand=True)
        content_frame.grid_rowconfigure(1, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)

        # Info section
        info_frame = ttk.Frame(content_frame)
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))

        info_label = ttk.Label(info_frame, text="Preview: How transactions will appear in your table",
                               font=("TkDefaultFont", 12, "bold"))
        info_label.pack(anchor="w")

        self.preview_info_label = ttk.Label(info_frame, text="",
                                            font=("TkDefaultFont", 10), bootstyle="secondary")
        self.preview_info_label.pack(anchor="w", pady=(5, 0))

        # Preview table with same styling as company frame
        self.preview_frame = ttk.Frame(content_frame, padding=5)
        self.preview_frame.grid(row=1, column=0, sticky="nsew")

        # Transaction table columns matching company frame exactly
        columns = ("selected", "id", "date", "type", "category", "description", "income", "expense", "balance")

        # Create custom style matching company frame
        style = ttk.Style()

        # Configure the custom Treeview style with striping and modern look
        style.configure("Preview.Treeview",
                        rowheight=28,
                        fieldbackground="white",
                        background="white",
                        foreground="#333333",
                        borderwidth=0)

        # Configure the heading style
        style.configure("Preview.Treeview.Heading",
                        font=("TkDefaultFont", 10, "bold"),
                        borderwidth=1,
                        relief="solid",
                        background="#f0f0f0",
                        foreground="#333333")

        # Configure selection colors
        style.map("Preview.Treeview",
                  background=[("selected", "#e6f2ff")],
                  foreground=[("selected", "#000000")])

        # Create the treeview with exact same style as company frame
        self.preview_tree = ttk.Treeview(self.preview_frame, columns=columns, show="headings",
                                         style="Preview.Treeview", selectmode="extended")

        # Define modern headings matching company frame
        self.preview_tree.heading("selected", text="Sel", anchor="center")
        self.preview_tree.heading("id", text="ID", anchor="center")
        self.preview_tree.heading("date", text="Date", anchor="center")
        self.preview_tree.heading("type", text="Type", anchor="center")
        self.preview_tree.heading("category", text="Category", anchor="w")
        self.preview_tree.heading("description", text="Notes", anchor="w")
        self.preview_tree.heading("income", text="Income", anchor="e")
        self.preview_tree.heading("expense", text="Expense", anchor="e")
        self.preview_tree.heading("balance", text="Balance", anchor="e")

        # Define columns with exact same widths and alignment as company frame
        self.preview_tree.column("selected", width=60, anchor="center", stretch=False, minwidth=60)
        self.preview_tree.column("id", width=80, anchor="center", stretch=False, minwidth=70)
        self.preview_tree.column("date", width=120, anchor="center", stretch=False, minwidth=100)
        self.preview_tree.column("type", width=100, anchor="center", stretch=False, minwidth=80)
        self.preview_tree.column("category", width=180, anchor="w", stretch=True, minwidth=150)
        self.preview_tree.column("description", width=300, anchor="w", stretch=True, minwidth=200)
        self.preview_tree.column("income", width=120, anchor="e", stretch=False, minwidth=100)
        self.preview_tree.column("expense", width=120, anchor="e", stretch=False, minwidth=100)
        self.preview_tree.column("balance", width=140, anchor="e", stretch=False, minwidth=120)

        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(self.preview_frame, orient="vertical",
                                    command=self.preview_tree.yview)
        h_scrollbar = ttk.Scrollbar(self.preview_frame, orient="horizontal",
                                    command=self.preview_tree.xview)

        self.preview_tree.configure(yscrollcommand=v_scrollbar.set,
                                    xscrollcommand=h_scrollbar.set)

        # Alternating row colors
        self.preview_tree.tag_configure("oddrow", background="#f9f9f9")
        self.preview_tree.tag_configure("evenrow", background="#ffffff")

        # Pack widgets
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        self.preview_tree.pack(fill="both", expand=True)

        self.preview_frame.grid_rowconfigure(0, weight=1)
        self.preview_frame.grid_columnconfigure(0, weight=1)

    def create_mapping_tab(self):
        """Create field mapping tab"""
        mapping_tab = ttk.Frame(self.notebook)
        self.notebook.add(mapping_tab, text="Field Mapping", state="disabled")

        # Content frame
        content_frame = ttk.Frame(mapping_tab, padding=20)
        content_frame.pack(fill="both", expand=True)
        content_frame.grid_rowconfigure(1, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)

        # Instructions
        instructions_frame = ttk.Frame(content_frame)
        instructions_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))

        instructions_label = ttk.Label(instructions_frame,
                                       text="Map your file columns to transaction fields:",
                                       font=("TkDefaultFont", 12, "bold"))
        instructions_label.pack(anchor="w")

        help_label = ttk.Label(instructions_frame,
                               text="We've automatically detected most mappings. Adjust if needed.",
                               font=("TkDefaultFont", 10), bootstyle="secondary")
        help_label.pack(anchor="w", pady=(5, 0))

        # Mapping frame
        self.mapping_frame = ttk.Frame(content_frame)
        self.mapping_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 15))

        # Template selection
        template_frame = ttk.Labelframe(content_frame, text="Bank Template (Optional)",
                                        padding=15)
        template_frame.grid(row=2, column=0, sticky="ew")
        template_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(template_frame, text="Template:").grid(row=0, column=0, sticky="w",
                                                         padx=(0, 10))

        self.template_var = tk.StringVar()
        self.template_combo = ttk.Combobox(template_frame, textvariable=self.template_var,
                                           state="readonly")
        self.template_combo.grid(row=0, column=1, sticky="ew")
        self.template_combo.bind('<<ComboboxSelected>>', self.on_template_selected)

    def setup_drag_drop(self):
        """Setup drag and drop functionality"""
        # Enable drag and drop on the drop frame
        self.drop_frame.bind("<Button-1>", lambda e: self.browse_file())

        # Add hover effects
        def on_enter(event):
            self.drop_frame.configure(relief="raised")

        def on_leave(event):
            self.drop_frame.configure(relief="solid")

        def on_drag_enter(event):
            self.drop_frame.configure(relief="raised", borderwidth=3)
            return "copy"

        def on_drag_leave(event):
            self.drop_frame.configure(relief="solid", borderwidth=2)

        def on_drop(event):
            self.drop_frame.configure(relief="solid", borderwidth=2)
            try:
                # Get the dropped file path - handle different formats
                file_data = event.data

                # Handle different data formats
                if isinstance(file_data, str):
                    # Split by spaces and take first file
                    files = file_data.split()
                    if files:
                        file_path = files[0].strip('{}').strip('"').strip("'")
                    else:
                        file_path = file_data.strip('{}').strip('"').strip("'")
                else:
                    file_path = str(file_data).strip('{}').strip('"').strip("'")

                # Validate file
                if os.path.exists(file_path):
                    # Check if it's a supported file type
                    ext = os.path.splitext(file_path)[1].lower()
                    if ext in ['.csv', '.qif', '.xlsx', '.xls']:
                        self.process_selected_file(file_path)
                    else:
                        messagebox.showerror(
                            "Error", f"Unsupported file format: {ext}\nSupported formats: CSV, QIF, Excel")
                else:
                    messagebox.showerror("Error", f"File not found: {file_path}")
            except Exception as e:
                log.exception("Error processing dropped file")

                messagebox.showerror("Error", "Could not process the dropped file. Please check the file and try again.")

        # Bind drag and drop events
        self.drop_frame.bind("<Enter>", on_enter)
        self.drop_frame.bind("<Leave>", on_leave)

        # Try to enable drag and drop using tkinterdnd2 if available
        try:
            import tkinterdnd2 as tkdnd

            # Check if the root window supports tkinterdnd2
            root_window = self.winfo_toplevel()

            # Check if tkdnd commands are available
            try:
                root_window.tk.call('package', 'require', 'tkdnd')
                tkdnd_available = True
            except Exception as e:
                log.debug(f"Suppressed: {e}")
                tkdnd_available = False

            if tkdnd_available:
                # Try to enable drag and drop
                self.drop_frame.drop_target_register(tkdnd.DND_FILES)
                self.drop_frame.dnd_bind('<<DropEnter>>', on_drag_enter)
                self.drop_frame.dnd_bind('<<DropLeave>>', on_drag_leave)
                self.drop_frame.dnd_bind('<<Drop>>', on_drop)
                self.drag_drop_enabled = True
            else:
                raise CashbookError("tkdnd not available")

        except ImportError:
            # tkinterdnd2 not installed - use click-to-browse instead (normal behavior)
            self.drag_drop_enabled = False
            self.setup_clipboard_monitoring()
        except Exception as e:
            # tkdnd package not available - fall back to click-to-browse (expected on most systems)
            log.debug(f"Suppressed: {e}")
            self.drag_drop_enabled = False
            self.setup_clipboard_monitoring()

        # Make all child widgets in drop frame clickable
        for child in self.drop_frame.winfo_children():
            child.bind("<Button-1>", lambda e: self.browse_file())
            child.bind("<Enter>", on_enter)
            child.bind("<Leave>", on_leave)

            # Try to enable drag and drop on child widgets too
            if self.drag_drop_enabled:
                try:
                    import tkinterdnd2 as tkdnd
                    # Check if tkdnd is actually working before trying to register
                    root_window = self.winfo_toplevel()
                    root_window.tk.call('package', 'require', 'tkdnd')

                    child.drop_target_register(tkdnd.DND_FILES)
                    child.dnd_bind('<<DropEnter>>', on_drag_enter)
                    child.dnd_bind('<<DropLeave>>', on_drag_leave)
                    child.dnd_bind('<<Drop>>', on_drop)
                except (ImportError, Exception):
                    pass  # Silently fail for child widgets

    def setup_alternative_drag_drop(self):
        """Alternative drag and drop setup using native OS integration"""
        try:
            import tkinterdnd2 as tkdnd

            # Create a hidden DnD-enabled window for handling drops
            self.dnd_window = tkdnd.Tk()
            self.dnd_window.withdraw()  # Hide the window

            # Register the main drop frame with the hidden window
            self.drop_frame.drop_target_register(tkdnd.DND_FILES)
            self.drop_frame.dnd_bind('<<Drop>>', self.handle_alternative_drop)

            self.drag_drop_enabled = True
        except Exception as e:
            # Alternative drag and drop not available
            log.debug(f"Suppressed: {e}")
            raise

    def handle_alternative_drop(self, event):
        """Handle drop events from alternative setup"""
        try:
            # Process the drop event similar to the main handler
            file_data = event.data

            # Handle different data formats
            if isinstance(file_data, str):
                files = file_data.split()
                if files:
                    file_path = files[0].strip('{}').strip('"').strip("'")
                else:
                    file_path = file_data.strip('{}').strip('"').strip("'")
            else:
                file_path = str(file_data).strip('{}').strip('"').strip("'")

            # Validate and process file
            if os.path.exists(file_path):
                ext = os.path.splitext(file_path)[1].lower()
                if ext in ['.csv', '.qif', '.xlsx', '.xls']:
                    self.process_selected_file(file_path)
                else:
                    messagebox.showerror("Error", f"Unsupported file format: {ext}\nSupported formats: CSV, QIF, Excel")
            else:
                messagebox.showerror("Error", f"File not found: {file_path}")
        except Exception as e:
            log.exception("Error processing dropped file")

            messagebox.showerror("Error", "Could not process the dropped file. Please check the file and try again.")

    def setup_clipboard_monitoring(self):
        """Setup basic clipboard monitoring as fallback for drag and drop"""
        # Add a paste button as alternative to drag and drop
        paste_frame = ttk.Frame(self.drop_frame)
        paste_frame.pack(pady=(10, 0))

        paste_btn = ttk.Button(paste_frame, text="Paste File Path",
                               command=self.paste_file_path, bootstyle="secondary")
        paste_btn.pack()
        add_tooltip(paste_btn, "Paste a copied file path from clipboard")

        # Add instruction
        paste_label = ttk.Label(paste_frame,
                                text="Copy file path and click 'Paste File Path'",
                                font=("TkDefaultFont", 8), bootstyle="secondary")
        paste_label.pack(pady=(5, 0))

    def paste_file_path(self):
        """Handle pasting file path from clipboard"""
        try:
            # Get clipboard content
            clipboard_content = self.clipboard_get()

            # Check if it's a valid file path
            if os.path.exists(clipboard_content):
                # Check if it's a supported file type
                ext = os.path.splitext(clipboard_content)[1].lower()
                if ext in ['.csv', '.qif', '.xlsx', '.xls']:
                    self.process_selected_file(clipboard_content)
                else:
                    messagebox.showerror("Error", f"Unsupported file format: {ext}")
            else:
                messagebox.showerror("Error", "Clipboard does not contain a valid file path")
        except tk.TclError:
            messagebox.showerror("Error", "No text found in clipboard")

    def browse_file(self):
        """Browse for file to import"""
        file_types = [
            ("All Supported", "*.csv *.qif *.xlsx *.xls"),
            ("CSV files", "*.csv"),
            ("QIF files", "*.qif"),
            ("Excel files", "*.xlsx *.xls"),
            ("All files", "*.*")
        ]

        filename = filedialog.askopenfilename(
            title="Select Bank Statement File",
            filetypes=file_types
        )

        if filename:
            self.process_selected_file(filename)

    def process_selected_file(self, filename):
        """Process the selected file"""
        self.file_path = filename
        self.file_path_var.set(filename)

        # Update file info
        file_name = os.path.basename(filename)
        file_size = os.path.getsize(filename)
        file_size_str = f"{file_size:,} bytes"

        if file_size > 1024:
            file_size_str = f"{file_size/1024:.1f} KB"
        if file_size > 1024 * 1024:
            file_size_str = f"{file_size/(1024*1024):.1f} MB"

        self.file_name_label.config(text=file_name)
        self.file_details_label.config(text=f"Size: {file_size_str}")

        # Show selected file frame
        self.selected_file_frame.pack(fill="x", pady=(20, 0))

        # Update status and enable next step
        self.status_label.config(text=f"File selected: {file_name}")
        self.next_button.config(text="Preview →")

        # Auto-detect format and load preview
        self.auto_detect_and_preview()

    def auto_detect_and_preview(self):
        """Auto-detect file format and load preview - Enhanced"""
        if not self.file_path or not os.path.exists(self.file_path):
            messagebox.showerror("Error", "Please select a valid file first.")
            return

        try:
            # Update status
            self.status_label.config(text="Analyzing file...")
            self.update_idletasks()

            # Detect format
            ext = os.path.splitext(self.file_path)[1].lower()
            log.info(f"File extension detected: {ext}")

            if ext == '.csv':
                self.detected_format = 'CSV'
                success = self.load_csv_preview()
            elif ext == '.qif':
                self.detected_format = 'QIF'
                success = self.load_qif_preview()
            elif ext in ['.xlsx', '.xls']:
                self.detected_format = 'Excel'
                success = self.load_excel_preview()
            else:
                messagebox.showerror("Error", f"Unsupported file format: {ext}")
                return

            if success:
                # Enable preview tab and switch to it
                self.notebook.tab(1, state="normal")
                self.notebook.select(1)  # Switch to preview tab
                self.status_label.config(text="File loaded successfully - Review the preview")

                # Update button text to show import is ready
                self.next_button.config(text="Import Transactions")
                self.current_step = 1
                self.back_button.config(state="normal")

                log.info("Preview tab enabled and selected")
            else:
                self.status_label.config(text="Failed to load file preview")

        except Exception as e:
            log.error(f"Error in auto_detect_and_preview: {e}")
            self.status_label.config(text="Error loading file")
            messagebox.showerror("Error", "Could not read file. Please check the file format and try again.")

    def load_csv_preview(self):
        """Load CSV file preview - Enhanced with better error handling"""
        try:
            log.info(f"Loading CSV file: {self.file_path}")

            # Try different encodings
            encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
            file_content = None

            for encoding in encodings:
                try:
                    with open(self.file_path, 'r', newline='', encoding=encoding) as file:
                        file_content = file.read()
                        log.info(f"Successfully read file with encoding: {encoding}")
                        break
                except UnicodeDecodeError:
                    continue

            if file_content is None:
                raise ValueError("Could not read file with any supported encoding")

            # Auto-detect delimiter
            sample = file_content[:1024]
            delimiter = ','
            max_count = 0

            for test_delimiter in [',', ';', '\t', '|']:
                count = sample.count(test_delimiter)
                if count > max_count:
                    max_count = count
                    delimiter = test_delimiter

            self.detected_delimiter = delimiter
            log.info(f"Detected delimiter: '{delimiter}' (count: {max_count})")

            # Parse CSV content
            import io
            csv_file = io.StringIO(file_content)
            reader = csv.reader(csv_file, delimiter=delimiter)
            rows = list(reader)

            if not rows:
                raise ValueError("File appears to be empty")

            log.info(f"Total rows read: {len(rows)}")

            # Filter out empty rows
            rows = [row for row in rows if any(cell.strip() for cell in row)]

            if not rows:
                raise ValueError("File contains no valid data")

            # Assume first row contains headers
            self.headers = rows[0]
            self.csv_data = rows[1:] if len(rows) > 1 else []

            log.info(f"Headers: {self.headers}")
            log.info(f"Data rows: {len(self.csv_data)}")
            if self.csv_data:
                log.info(f"First data row: {self.csv_data[0]}")

            # Update preview display
            success = self.update_preview_display()
            return success

        except Exception as e:
            log.error(f"Error in load_csv_preview: {e}")
            messagebox.showerror("Error", "Could not read CSV file. Please check the file format and try again.")
            return False

    def load_qif_preview(self):
        """Load QIF file preview - Enhanced"""
        try:
            log.info(f"Loading QIF file: {self.file_path}")

            with open(self.file_path, 'r', encoding='utf-8') as file:
                content = file.read()

            # Parse QIF format
            transactions = []
            current_transaction = {}

            for line in content.split('\n'):
                line = line.strip()
                if not line:
                    continue

                if line.startswith('D'):  # Date
                    current_transaction['date'] = line[1:]
                elif line.startswith('T'):  # Amount
                    current_transaction['amount'] = line[1:]
                elif line.startswith('P'):  # Payee - will be part of Notes/Description
                    current_transaction['payee'] = line[1:]
                elif line.startswith('M'):  # Memo/Description - will be part of Notes/Description
                    current_transaction['memo'] = line[1:]
                elif line.startswith('N'):  # Number field - could be transaction type or reference number
                    n_value = line[1:].strip()

                    # Check if this looks like a transaction type
                    # Common patterns: POS, DD, AP, BP, FEE, FT, DC, or with N prefix like NPOS, NBP
                    transaction_type_patterns = ['POS', 'DD', 'AP', 'BP', 'FEE',
                                                 'FT', 'DC', 'DEP', 'CHK', 'ATM', 'TFR', 'INT', 'DIV']

                    # Check if it's a known transaction type (with or without N prefix)
                    is_transaction_type = False
                    clean_type = n_value

                    # Check direct match
                    if n_value.upper() in transaction_type_patterns:
                        is_transaction_type = True
                        clean_type = n_value.upper()
                    # Check with N prefix (NPOS, NBP, etc.)
                    elif n_value.upper().startswith('N') and n_value[1:].upper() in transaction_type_patterns:
                        is_transaction_type = True
                        clean_type = n_value[1:].upper()  # Remove N prefix

                    if is_transaction_type:
                        # Store as transaction type
                        current_transaction['type'] = clean_type
                    else:
                        # Store as reference number
                        current_transaction['reference'] = n_value
                elif line.startswith('L'):  # QIF L field maps to Type (POS, DD, AP, BP)
                    current_transaction['type'] = line[1:]
                elif line.startswith('^'):  # End of transaction
                    if current_transaction:
                        # Build clean description like original Cashbook (no prefixes)
                        description_parts = []

                        # Add payee if available (no "Payee:" prefix)
                        payee = current_transaction.get('payee', '')
                        if payee:
                            description_parts.append(payee)

                        # Add memo if available (no "Memo:" prefix)
                        memo = current_transaction.get('memo', '')
                        if memo and memo != payee:
                            description_parts.append(memo)

                        # Add reference number if available (but not as "Ref: XXX")
                        if 'reference' in current_transaction and current_transaction['reference']:
                            description_parts.append(current_transaction['reference'])

                        # Combine all parts to create full description
                        if description_parts:
                            full_description = ' | '.join(description_parts)
                        else:
                            # Fallback to just payee or memo if available
                            full_description = payee or memo or 'QIF Import'

                        # Extract "Ref: XXX" from description and use XXX as type
                        import re
                        ref_match = re.search(r'\|\s*Ref:\s*([A-Z]+)', full_description)
                        if ref_match:
                            # Extract the reference type (POS, BP, DD, etc.)
                            ref_type = ref_match.group(1)
                            current_transaction['type'] = ref_type

                            # Check if the Ref was in the payee field
                            ref_in_payee = payee and '| Ref:' in payee

                            if ref_in_payee and memo:
                                # The Ref was in payee and we have a separate memo
                                # Use only the cleaned payee (without Ref) as the description
                                cleaned_payee = re.sub(r'\|\s*Ref:\s*[A-Z]+', '', payee).strip()
                                current_transaction['description'] = cleaned_payee
                            else:
                                # Remove the "| Ref: XXX" part from full description
                                clean_description = re.sub(r'\|\s*Ref:\s*[A-Z]+', '', full_description).strip()
                                # Also clean up any trailing separators
                                clean_description = re.sub(r'\s*\|\s*$', '', clean_description).strip()
                                current_transaction['description'] = clean_description
                        else:
                            # No Ref found, use the full description and default type
                            current_transaction['description'] = full_description
                            if 'type' not in current_transaction:
                                current_transaction['type'] = 'Unassigned'

                        transactions.append(current_transaction.copy())
                        current_transaction = {}

            # Convert to CSV-like format for preview
            self.headers = ["Date", "Description", "Amount", "Type"]
            self.csv_data = []

            for trans in transactions:
                row = [
                    trans.get('date', ''),
                    trans.get('description', ''),
                    trans.get('amount', '0'),
                    trans.get('type', 'Unassigned')
                ]
                self.csv_data.append(row)

            log.info(f"Parsed {len(self.csv_data)} QIF transactions")
            return self.update_preview_display()

        except Exception as e:
            log.error(f"Error in load_qif_preview: {e}")
            messagebox.showerror("Error", "Could not read QIF file. Please check the file format and try again.")
            return False

    def load_excel_preview(self):
        """Load Excel file preview - Enhanced"""
        try:
            log.info(f"Loading Excel file: {self.file_path}")

            import pandas as pd

            # Read first sheet with more rows for better preview
            df = pd.read_excel(self.file_path, nrows=100)

            # Convert to string and handle NaN values
            df = df.fillna('')  # Replace NaN with empty strings

            self.headers = [str(col) for col in df.columns]
            self.csv_data = df.astype(str).values.tolist()

            log.info(f"Excel file loaded: {len(self.headers)} columns, {len(self.csv_data)} rows")
            return self.update_preview_display()

        except ImportError:
            log.info("Pandas not available for Excel support")
            messagebox.showerror("Error", "Excel support requires pandas. Please install pandas or use CSV format.")
            return False
        except Exception as e:
            log.error(f"Error in load_excel_preview: {e}")
            messagebox.showerror("Error", "Could not read Excel file. Please check the file format and try again.")
            return False

    def update_preview_display(self):
        """Update the preview display to match transaction table format - Enhanced"""
        try:
            # Clear existing data
            for item in self.preview_tree.get_children():
                self.preview_tree.delete(item)

            # Check if we have data to display
            if not hasattr(self, 'csv_data') or not self.csv_data:
                self.preview_info_label.config(text="No data to preview")
                log.info("No CSV data available for preview")
                return False

            log.info(f"Updating preview with {len(self.csv_data)} rows")

            # Process data to match transaction table format
            running_balance = 0.0
            preview_rows = []
            successful_rows = 0

            # Limit preview to first 50 rows for performance
            preview_limit = min(50, len(self.csv_data))

            for i, row in enumerate(self.csv_data[:preview_limit]):
                # Try to auto-detect and format transaction data
                transaction_row = self.format_row_as_transaction(row, i + 1, running_balance)
                if transaction_row:
                    preview_rows.append(transaction_row)
                    successful_rows += 1

                    # Update running balance safely
                    try:
                        income_str = transaction_row[6].replace(',', '') if transaction_row[6] else '0'
                        expense_str = transaction_row[7].replace(',', '') if transaction_row[7] else '0'
                        income_amt = float(income_str) if income_str else 0
                        expense_amt = float(expense_str) if expense_str else 0

                        # Income adds to balance, expense subtracts from balance
                        amount = income_amt - expense_amt
                        running_balance += amount
                        # Update balance in the row
                        transaction_row[8] = f"{running_balance:,.2f}"
                    except (ValueError, IndexError) as e:
                        log.error(f"Error updating balance for row {i+1}: {e}")

            log.info(f"Successfully processed {successful_rows} out of {preview_limit} rows")

            # Insert formatted data into tree
            for i, row_data in enumerate(preview_rows):
                try:
                    # Determine row styling based on transaction type
                    row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                    if len(row_data) > 3 and row_data[3] == "Income":  # type column
                        tags = (row_tag, "income_row",)
                    else:
                        tags = (row_tag, "expense_row",)

                    item_id = self.preview_tree.insert("", "end", values=row_data, tags=tags)
                except Exception as e:
                    log.error(f"Error inserting row {i}: {e}")

            # Configure row styling to match company frame
            self.preview_tree.tag_configure("income_row", background="#f0fff0", foreground="#006400")
            self.preview_tree.tag_configure("expense_row", background="#fff5f5", foreground="#8b0000")

            # Update info
            total_rows = len(self.csv_data) if hasattr(self, 'csv_data') else 0
            self.preview_info_label.config(
                text=f"Format: {getattr(self, 'detected_format', 'Unknown')} | Preview: {len(preview_rows)} transactions | Total in file: {total_rows} rows"
            )

            log.info(f"Preview updated: {len(preview_rows)} transactions displayed")

            # Show/hide empty state
            if not self.preview_tree.get_children():
                if not hasattr(self, '_empty_label') or not self._empty_label:
                    self._empty_label = ttk.Label(
                        self.preview_tree.master,
                        text="No data to preview",
                        font=("", 11),
                        foreground="gray"
                    )
                self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
            else:
                if hasattr(self, '_empty_label') and self._empty_label:
                    self._empty_label.place_forget()

            return len(preview_rows) > 0

        except Exception as e:
            log.error(f"Error in update_preview_display: {e}")
            self.preview_info_label.config(text="Error displaying preview")
            return False

    def format_row_as_transaction(self, row, transaction_id, current_balance):
        """Format a data row to match transaction table structure - Enhanced"""
        try:
            # Skip empty rows
            if not row or all(not str(cell).strip() for cell in row):
                return None

            # Auto-detect likely fields from the raw data
            date_val = self.detect_date_field(row)
            amount_val = self.detect_amount_field(row)
            desc_val = self.detect_description_field(row)
            type_val = self.detect_type_field(row)  # Get QIF L field value

            log.info(f"Row {transaction_id}: date='{date_val}', amount='{amount_val}', desc='{desc_val}'")

            # Provide better defaults for missing fields
            if not date_val:
                # Try to use today's date
                date_val = datetime.datetime.now().strftime("%Y-%m-%d")
            if amount_val is None or amount_val == "":
                amount_val = 0
            if not desc_val:
                # Try to use other fields as description
                desc_val = " ".join(str(cell) for cell in row if str(cell).strip())[:50]
                if not desc_val:
                    desc_val = f"Transaction {transaction_id}"

            # Convert amount to float safely
            try:
                amount_float = float(amount_val)
            except (ValueError, TypeError):
                amount_float = 0.0

            # Use QIF L field value as transaction type, fallback to Income/Expense
            if type_val and type_val.strip():
                transaction_type = type_val.strip()
                # For QIF types, determine income/expense from amount for display
                is_income = amount_float > 0
            else:
                # Fallback to income/expense based on amount
                is_income = amount_float > 0
                transaction_type = "Income" if is_income else "Expense"

            # Format amounts with proper currency formatting
            if is_income:
                income_amount = f"{amount_float:,.2f}"
                expense_amount = ""
            else:
                income_amount = ""
                expense_amount = f"{abs(amount_float):,.2f}"

            # Format date properly
            formatted_date = self.format_date(date_val)

            # Return transaction row in exact format:
            # (selected, id, date, type, category, description, income, expense, balance)
            return [
                "☐",  # selected checkbox (unchecked)
                str(transaction_id),  # transaction ID
                formatted_date,  # formatted date
                transaction_type,  # QIF L field value (POS, DD, AP) or Income/Expense fallback
                "Uncategorized",  # category (default)
                str(desc_val),  # description (full length like original Cashbook)
                income_amount,  # income amount
                expense_amount,  # expense amount
                f"{current_balance:,.2f}"  # running balance (will be updated)
            ]

        except Exception as e:
            log.error(f"Error formatting row {transaction_id}: {e}")
            # Return a basic transaction even if there are errors
            return [
                "☐", str(transaction_id), datetime.datetime.now().strftime("%Y-%m-%d"),
                "Expense", "Uncategorized", f"Row {transaction_id} (parsing error)",
                "", "0.00", f"{current_balance:,.2f}"
            ]

    def detect_date_field(self, row):
        """Try to detect date field from row data - Enhanced"""
        date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # MM/DD/YYYY or DD/MM/YYYY
            r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',    # YYYY/MM/DD
            r'\d{1,2}\s+\w+\s+\d{4}',          # DD Month YYYY
            r'\d{4}-\d{2}-\d{2}',              # YYYY-MM-DD
            r'\d{2}-\d{2}-\d{4}',              # DD-MM-YYYY
        ]

        # First, look for fields that match date patterns
        for field in row:
            if isinstance(field, str) and field.strip():
                for pattern in date_patterns:
                    if re.search(pattern, field.strip()):
                        return field.strip()

        # If no pattern match, look for fields with date-like keywords
        date_keywords = ['date', 'time', 'day', 'month', 'year']
        for i, field in enumerate(row):
            if isinstance(field, str) and field.strip():
                field_lower = field.lower()
                if any(keyword in field_lower for keyword in date_keywords):
                    return field.strip()

        # Default to first column if it looks like a date
        if row and isinstance(row[0], str):
            return row[0].strip()

        return ""

    def detect_amount_field(self, row):
        """Try to detect amount/numeric field from row data - Enhanced with proper decimal handling"""
        best_amount = None
        best_confidence = 0

        for field in row:
            if isinstance(field, (int, float)) and field != 0:
                return field
            elif isinstance(field, str) and field.strip():
                # Enhanced amount parsing with better decimal/thousand separator handling
                amount_result = self.parse_amount_with_locale(field.strip())
                if amount_result['success']:
                    amount = amount_result['amount']
                    confidence = amount_result['confidence']

                    # Higher confidence for larger absolute values
                    if abs(amount) > 1:
                        confidence += 1

                    # Higher confidence for values with exactly 2 decimal places
                    if '.' in str(amount) and len(str(amount).split('.')[1]) == 2:
                        confidence += 1

                    if confidence > best_confidence:
                        best_confidence = confidence
                        best_amount = amount

        return best_amount if best_amount is not None else 0

    def parse_amount_with_locale(self, amount_str):
        """Parse amount string handling various decimal and thousand separators"""
        try:
            original = amount_str
            confidence = 1

            # Remove currency symbols and whitespace
            cleaned = amount_str.strip()

            # Check for currency symbols and increase confidence
            currency_symbols = ['$', '€', '£', '¥', '₹', 'NZ$', 'USD', 'EUR', 'GBP']
            for symbol in currency_symbols:
                if symbol in cleaned:
                    confidence += 2
                    cleaned = cleaned.replace(symbol, '')

            # Remove any remaining whitespace
            cleaned = cleaned.strip()

            if not cleaned:
                return {'success': False, 'amount': 0, 'confidence': 0}

            # Handle different decimal/thousand separator patterns
            # Pattern 1: American/UK format: 1,234.56 or 1234.56
            if re.match(r'^[+-]?\d{1,3}(,\d{3})*\.\d{2}$', cleaned):
                # Thousands with commas, decimal with dot
                cleaned = cleaned.replace(',', '')
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence + 2}

            # Pattern 2: European format: 1.234,56 or 1234,56
            elif re.match(r'^[+-]?\d{1,3}(\.\d{3})*,\d{2}$', cleaned):
                # Thousands with dots, decimal with comma
                cleaned = cleaned.replace('.', '').replace(',', '.')
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence + 2}

            # Pattern 3: Simple decimal with dot: 123.45
            elif re.match(r'^[+-]?\d+\.\d+$', cleaned):
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence + 1}

            # Pattern 4: Simple decimal with comma: 123,45
            elif re.match(r'^[+-]?\d+,\d+$', cleaned):
                cleaned = cleaned.replace(',', '.')
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence + 1}

            # Pattern 5: Whole number with thousand separators: 1,234 or 1.234
            elif re.match(r'^[+-]?\d{1,3}[,.](\d{3}[,.])*\d{3}$', cleaned):
                # Remove all separators for whole numbers
                cleaned = re.sub(r'[,.]', '', cleaned)
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence}

            # Pattern 6: Simple whole number
            elif re.match(r'^[+-]?\d+$', cleaned):
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence}

            # Pattern 7: Handle edge case like "20,625.00" which should be parsed correctly
            elif re.match(r'^[+-]?\d+,\d{3}\.\d{2}$', cleaned):
                # This is likely American format: 20,625.00
                cleaned = cleaned.replace(',', '')
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence + 1}

            # Pattern 8: Handle "0.89" or "0,89" type values
            elif re.match(r'^[+-]?0[,.]\d+$', cleaned):
                cleaned = cleaned.replace(',', '.')
                return {'success': True, 'amount': float(cleaned), 'confidence': confidence + 1}

            # If nothing matches, try removing all non-digit characters except last decimal separator
            digits_and_separators = re.findall(r'[\d,.]', cleaned)
            if digits_and_separators:
                numeric_part = ''.join(digits_and_separators)

                # Find the last decimal separator
                last_dot = numeric_part.rfind('.')
                last_comma = numeric_part.rfind(',')

                if last_dot > last_comma and last_dot > 0:
                    # Dot is likely decimal separator
                    before_dot = numeric_part[:last_dot].replace(',', '').replace('.', '')
                    after_dot = numeric_part[last_dot + 1:]
                    if len(after_dot) <= 3:  # Reasonable decimal places
                        numeric_part = before_dot + '.' + after_dot
                        return {'success': True, 'amount': float(numeric_part), 'confidence': confidence}

                elif last_comma > last_dot and last_comma > 0:
                    # Comma is likely decimal separator
                    before_comma = numeric_part[:last_comma].replace(',', '').replace('.', '')
                    after_comma = numeric_part[last_comma + 1:]
                    if len(after_comma) <= 3:  # Reasonable decimal places
                        numeric_part = before_comma + '.' + after_comma
                        return {'success': True, 'amount': float(numeric_part), 'confidence': confidence}

            return {'success': False, 'amount': 0, 'confidence': 0}

        except (ValueError, TypeError) as e:
            log.error(f"Amount parsing error for '{amount_str}': {e}")
            return {'success': False, 'amount': 0, 'confidence': 0}

    def detect_description_field(self, row):
        """Try to detect description field (usually longest text field) - Enhanced"""
        text_fields = []

        for field in row:
            if isinstance(field, str) and field.strip() and len(field.strip()) > 2:
                field_clean = field.strip()

                # Skip if it looks like a date
                if re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', field_clean):
                    continue

                # Skip if it looks like an amount
                if re.search(r'^\s*[\d.,\-$€£¥₹]+\s*$', field_clean):
                    continue

                # Skip if it's too short or just numbers
                if len(field_clean) < 3 or field_clean.isdigit():
                    continue

                text_fields.append(field_clean)

        # Return longest meaningful text field
        if text_fields:
            # Prefer fields with common transaction keywords
            transaction_keywords = ['payment', 'transfer', 'deposit', 'withdrawal', 'purchase', 'sale']
            for field in text_fields:
                if any(keyword in field.lower() for keyword in transaction_keywords):
                    return field

            # Otherwise return longest field
            return max(text_fields, key=len)

        # Fallback to any non-empty field
        for field in row:
            if isinstance(field, str) and field.strip():
                return field.strip()

        return "Imported Transaction"

    def detect_type_field(self, row):
        """Detect type field from row data (QIF L field)"""
        if not hasattr(self, 'headers') or not self.headers:
            return ""

        # Look for type in headers
        for i, header in enumerate(self.headers):
            if i < len(row) and header.lower() in ['type', 'category', 'class']:
                return str(row[i]).strip()

        return ""

    def _normalize_date_for_db(self, date_str):
        """Normalize date to YYYY-MM-DD format for database storage"""
        try:
            from datetime import datetime

            # Common input formats to try (prioritize DD/MM/YYYY for NZ/international)
            formats = [
                '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',  # DD/MM/YYYY variants
                '%Y-%m-%d', '%Y/%m/%d',              # ISO formats
                '%m/%d/%Y', '%m-%d-%Y',              # US formats
                '%d/%m/%y', '%d-%m-%y',              # 2-digit year DD/MM
                '%m/%d/%y', '%m-%d-%y'               # 2-digit year MM/DD
            ]

            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(str(date_str), fmt)
                    return parsed_date.strftime('%Y-%m-%d')
                except ValueError:
                    continue

            # If all parsing fails, return original
            return str(date_str)

        except Exception as e:
            log.debug(f"Suppressed: {e}")
            return str(date_str)

    def format_date(self, date_str):
        """Format date string to consistent format - respects regional settings"""
        try:
            from datetime import datetime
            from model.application_settings import ApplicationSettings

            # Get date format preference from settings
            try:
                settings = ApplicationSettings()
                date_format_setting = settings.get_setting('date_format', 'DD/MM/YYYY')

                # Map setting to output format
                if 'DD/MM' in date_format_setting:
                    output_format = '%d/%m/%Y'
                elif 'MM/DD' in date_format_setting:
                    output_format = '%m/%d/%Y'
                else:
                    output_format = '%Y-%m-%d'
            except Exception as e:
                # Default to DD/MM/YYYY for international users
                log.debug(f"Suppressed: {e}")
                output_format = '%d/%m/%Y'

            # Already in preferred format
            if output_format == '%d/%m/%Y' and re.match(r'\d{1,2}/\d{1,2}/\d{4}', str(date_str)):
                # Check if it's already DD/MM/YYYY by trying to parse
                try:
                    datetime.strptime(str(date_str), '%d/%m/%Y')
                    return str(date_str)
                except ValueError:
                    pass

            # Common input formats to try (prioritize DD/MM/YYYY for NZ/international)
            formats = [
                '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',  # DD/MM/YYYY variants
                '%Y-%m-%d', '%Y/%m/%d',              # ISO formats
                '%m/%d/%Y', '%m-%d-%Y',              # US formats
                '%d/%m/%y', '%d-%m-%y',              # 2-digit year DD/MM
                '%m/%d/%y', '%m-%d-%y'               # 2-digit year MM/DD
            ]

            for fmt in formats:
                try:
                    parsed_date = datetime.strptime(str(date_str), fmt)
                    return parsed_date.strftime(output_format)
                except ValueError:
                    continue

            # If all parsing fails, return original
            return str(date_str)

        except Exception as e:
            log.debug(f"Suppressed: {e}")
            return str(date_str)

    def next_step(self):
        """Handle next step button - Simplified for better UX"""
        if self.current_step == 0:  # File selection
            if not self.file_path:
                self.browse_file()
            else:
                self.notebook.select(1)  # Go to preview tab
                self.current_step = 1
                self.back_button.config(state="normal")
                self.next_button.config(text="Import Transactions")

        elif self.current_step == 1:  # Preview - Skip mapping, go directly to import
            self.import_transactions()

    def previous_step(self):
        """Handle back button - Simplified"""
        if self.current_step == 1:
            self.notebook.select(0)
            self.current_step = 0
            self.back_button.config(state="disabled")
            self.next_button.config(text="Select File" if not self.file_path else "Preview →")

    def create_mapping_fields(self):
        """Create field mapping interface"""
        # Clear existing mapping widgets
        for widget in self.mapping_frame.winfo_children():
            widget.destroy()

        if not self.headers:
            return

        # Required transaction fields
        required_fields = {
            "Date": "Transaction date",
            "Amount": "Transaction amount",
            "Description": "Transaction description"
        }

        optional_fields = {
            "Category": "Transaction category",
            "Account": "Account name",
            "Reference": "Reference number",
            "Notes": "Additional notes"
        }

        # Create mapping variables
        self.field_mappings = {}

        # Header
        header_frame = ttk.Frame(self.mapping_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(header_frame, text="Transaction Field",
                  font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(header_frame, text="Your File Column",
                  font=("TkDefaultFont", 10, "bold")).grid(row=0, column=1, sticky="w", padx=(150, 0))

        # Required fields
        req_frame = ttk.Labelframe(self.mapping_frame, text="Required Fields", padding=15)
        req_frame.pack(fill="x", pady=(0, 10))

        for i, (field, description) in enumerate(required_fields.items()):
            self.create_mapping_row(req_frame, field, description, i, required=True)

        # Optional fields
        opt_frame = ttk.Labelframe(self.mapping_frame, text="Optional Fields", padding=15)
        opt_frame.pack(fill="x")

        for i, (field, description) in enumerate(optional_fields.items()):
            self.create_mapping_row(opt_frame, field, description, i, required=False)

    def create_mapping_row(self, parent, field_name, description, row, required=False):
        """Create a mapping row"""
        # Field label
        field_frame = ttk.Frame(parent)
        field_frame.grid(row=row, column=0, sticky="ew", pady=5, padx=(0, 20))

        field_label = ttk.Label(field_frame, text=field_name,
                                font=("TkDefaultFont", 10, "bold" if required else "normal"))
        field_label.pack(anchor="w")

        desc_label = ttk.Label(field_frame, text=description,
                               font=("TkDefaultFont", 9), bootstyle="secondary")
        desc_label.pack(anchor="w")

        # Column selection
        self.field_mappings[field_name] = tk.StringVar()

        # Auto-detect mapping
        auto_value = "None"
        field_lower = field_name.lower()
        for header in self.headers:
            header_lower = header.lower()
            if (field_lower in header_lower or
                (field_name == "Amount" and any(word in header_lower for word in ["amount", "value", "total", "sum"])) or
                (field_name == "Date" and any(word in header_lower for word in ["date", "time"])) or
                    (field_name == "Description" and any(word in header_lower for word in ["desc", "details", "memo", "narration"]))):
                auto_value = header
                break

        self.field_mappings[field_name].set(auto_value)

        combo_values = ["None"] + self.headers
        combo = ttk.Combobox(parent, textvariable=self.field_mappings[field_name],
                             values=combo_values, state="readonly", width=30)
        combo.grid(row=row, column=1, sticky="w", pady=5)

        parent.grid_columnconfigure(0, weight=1)

    def import_transactions(self):
        """Import transactions with progress feedback - runs heavy work in background thread"""
        import_start_time = None
        try:
            import time
            import_start_time = time.time()

            # Log import initiation
            if hasattr(self, 'file_path') and self.file_path:
                import os
                logger.import_logger.info(f"Starting import from: {os.path.basename(self.file_path)}")

            # Check if we have data to import
            if not hasattr(self, 'csv_data') or not self.csv_data:
                messagebox.showerror(
                    "No Data", "No transaction data to import. Please select and preview a file first.")
                return

            # Get account for import first and store it
            account_id = self.get_account_for_import()
            if not account_id:
                return

            # Store the account ID to avoid asking again
            self._selected_account_id = account_id
            self._import_start_time = import_start_time

            # Perform duplicate detection in background thread
            self.status_label.config(text="Checking for duplicates...")
            total_rows = len(self.csv_data)
            self.progress_bar.set_progress(0, maximum=total_rows, status_text="Preparing")
            self.update_idletasks()

            self._executor.submit(self._import_prepare_worker, account_id, total_rows)

        except Exception as e:
            log.exception("Failed to start import")

            messagebox.showerror("Import Error", "Could not import data. Please check the file and try again.")

    def _import_prepare_worker(self, account_id, total_rows):
        """Background worker for import preparation and duplicate detection"""
        try:
            # Prepare transactions for duplicate check
            transactions_to_check = []
            for i, row in enumerate(self.csv_data):
                try:
                    if i % 10 == 0:
                        self.after(0, lambda idx=i: self.progress_bar.set_progress(idx, status_text="Preparing"))

                    transaction_row = self.format_row_as_transaction(row, i + 1, 0.0)
                    if transaction_row:
                        date_str = transaction_row[2]
                        description = transaction_row[5]
                        income_str = transaction_row[6]
                        expense_str = transaction_row[7]

                        normalized_date = self._normalize_date_for_db(date_str)

                        amount = 0.0
                        if income_str:
                            amount = float(income_str.replace(',', ''))
                        elif expense_str:
                            amount = -float(expense_str.replace(',', ''))

                        if amount != 0:
                            transactions_to_check.append({
                                'date': normalized_date,
                                'amount': abs(amount),
                                'description': description,
                                'row_index': i,
                                'original_amount': amount
                            })
                except Exception as e:
                    log.error(f"Error preparing transaction {i} for duplicate check: {e}")
                    continue

            self.after(0, lambda: self.progress_bar.set_progress(total_rows, status_text="Checking duplicates"))

            # Check for duplicates
            clean_transactions, duplicate_report = self.import_manager.check_duplicates_optimized(
                transactions_to_check,
                account_id,
                progress_callback=lambda curr, total: self.after(0,
                                                                 lambda c=curr, t=total: self.progress_bar.set_progress(c, maximum=t, status_text="Checking duplicates"))
            )

            # Continue import on main thread
            self.after(0, lambda: self._import_continue(clean_transactions, duplicate_report, account_id))

        except Exception as e:
            log.exception("Failed during preparation")
            self.after(0, lambda: messagebox.showerror("Import Error", "Import preparation failed. Please try again."))

    def _import_continue(self, clean_transactions, duplicate_report, account_id):
        """Continue the import process on the main thread after duplicate detection"""
        import time
        import_start_time = getattr(self, '_import_start_time', None)
        try:

            # Show duplicate detection results
            total_duplicates = len(duplicate_report['exact_duplicates']) + len(duplicate_report['session_duplicates'])
            additional_imports = []  # Transactions user chose to import from duplicates

            if total_duplicates > 0:
                if total_duplicates == duplicate_report['total_transactions']:
                    # All are duplicates - show review dialog to allow override
                    message = (f"All {total_duplicates} transactions appear to be duplicates.\n\n"
                               f"Would you like to review them and select any to import anyway?")

                    if messagebox.askyesno("All Duplicates", message):
                        # Show duplicate review dialog
                        review_dialog = DuplicateReviewDialog(self, duplicate_report, self.db_path)
                        result, selected_transactions = review_dialog.show()

                        if result == 'skip_all' or not selected_transactions:
                            messagebox.showinfo("Import Cancelled",
                                                "No transactions imported. All were identified as duplicates.")
                            return
                        else:
                            # Add selected duplicates to import list
                            additional_imports = selected_transactions
                            clean_transactions = additional_imports  # Only import selected duplicates
                    else:
                        messagebox.showinfo("Import Cancelled",
                                            "No transactions imported. All were identified as duplicates.")
                        return
                else:
                    # Some duplicates found - offer review option
                    message = (f"Duplicate Detection Results:\n\n"
                               f"Total transactions: {duplicate_report['total_transactions']}\n"
                               f"Duplicates found: {total_duplicates}\n"
                               f"  - Already in database: {len(duplicate_report['exact_duplicates'])}\n"
                               f"  - Within this file: {len(duplicate_report['session_duplicates'])}\n"
                               f"New transactions: {len(clean_transactions)}\n\n"
                               f"Would you like to review the duplicates?")

                    response = messagebox.askyesnocancel("Duplicates Found", message)

                    if response is None:  # Cancel
                        return
                    elif response:  # Yes - review duplicates
                        # Show duplicate review dialog
                        review_dialog = DuplicateReviewDialog(self, duplicate_report, self.db_path)
                        result, selected_transactions = review_dialog.show()

                        if result == 'skip_all':
                            # Proceed with only clean transactions
                            pass
                        elif result == 'import_selected' and selected_transactions:
                            # Add selected duplicates to import list
                            additional_imports = selected_transactions
                            clean_transactions.extend(additional_imports)
                    # else: No - proceed with clean transactions only

            # Update total duplicates count (excluding any that user chose to import)
            final_duplicate_count = total_duplicates - len(additional_imports)

            # Confirm import with final transaction count
            import_count = len(clean_transactions)
            if import_count == 0:
                messagebox.showinfo("Nothing to Import", "No transactions to import.")
                return

            confirm_message = f"Import {import_count} transactions?\n\n"
            confirm_message += f"This will add them to your {self.company_name} company."
            if final_duplicate_count > 0:
                confirm_message += f"\n({final_duplicate_count} duplicates will be skipped)"
            if additional_imports:
                confirm_message += f"\n({len(additional_imports)} selected from duplicates)"

            result = messagebox.askyesno("Confirm Import", confirm_message)
            if not result:
                return

            # Update status and reset progress bar
            total_transactions = len(clean_transactions)
            self.status_label.config(text="Importing transactions...")
            self.progress_bar.set_progress(0, maximum=total_transactions, status_text="Importing")
            self.update_idletasks()

            # Process ONLY clean transactions (duplicates already filtered out)
            imported_count = 0
            error_count = 0

            # Prepare batch data
            batch_data = []
            ref_types = []  # (index, qif_ref_type) for post-insert reference updates
            account_id = self._selected_account_id

            for i, transaction in enumerate(clean_transactions):
                try:
                    # Update progress with percentage
                    self.progress_bar.set_progress(i + 1, status_text="Preparing")

                    # Update UI every 10 transactions for responsiveness
                    if i % 10 == 0:
                        self.update_idletasks()

                    # Extract transaction data (already validated and normalized)
                    normalized_date = transaction['date']  # Already in YYYY-MM-DD format
                    amount = transaction['amount']  # Absolute value (always positive)
                    original_amount = transaction.get('original_amount', amount)  # Signed amount for type determination
                    description = transaction['description']
                    row_index = transaction.get('row_index', i)

                    # Get the original row to extract transaction type if available
                    transaction_type = 'Unassigned'
                    if row_index < len(self.csv_data):
                        original_row = self.csv_data[row_index]
                        transaction_row = self.format_row_as_transaction(original_row, row_index + 1, 0.0)
                        if transaction_row:
                            transaction_type = transaction_row[3]  # type

                    # Determine actual income/expense type based on original amount sign
                    actual_type = "income" if original_amount > 0 else "expense"
                    qif_ref_type = transaction_type if transaction_type not in [
                        'Income', 'Expense', 'Unassigned'] else ''

                    # Generate import hash for duplicate detection (amount is already absolute)
                    import_hash = self.duplicate_detector.generate_transaction_hash(
                        normalized_date,
                        amount,
                        description,
                        account_id
                    )

                    batch_data.append({
                        'date': normalized_date,
                        'amount': amount,
                        'description': description,
                        'category_id': None,
                        'type_name': actual_type,
                        'import_hash': import_hash,
                    })

                    if qif_ref_type:
                        ref_types.append((len(batch_data) - 1, qif_ref_type))

                    imported_count += 1

                except Exception as e:
                    log.error(f"Error processing transaction {i}: {e}")
                    error_count += 1

            # Batch insert all transactions at once
            if batch_data:
                try:
                    self.progress_bar.set_progress(0, maximum=total_transactions, status_text="Inserting")
                    self.update_idletasks()
                    transaction_ids = self.transaction_manager.add_transactions_batch(batch_data, account_id)

                    # Update bank references for transactions that need them
                    for idx, qif_ref_type in ref_types:
                        if idx < len(transaction_ids) and transaction_ids[idx]:
                            try:
                                self.transaction_manager.update_transaction_reference(transaction_ids[idx], qif_ref_type)
                            except Exception as e:
                                log.error(f"Error updating bank_reference: {e}")

                except Exception as e:
                    log.error(f"Error in batch insert: {e}")
                    imported_count = 0
                    error_count = len(batch_data)

            # Complete progress and show results
            self.progress_bar.set_progress(total_transactions, status_text="Complete")

            # Log completion
            if import_start_time:
                import_duration = time.time() - import_start_time
                logger.import_logger.info(
                    f"Import completed: {imported_count} imported, "
                    f"{error_count} errors, {import_duration:.2f}s total"
                )

            result_message = f"Import completed!\n\n"
            result_message += f"Successfully imported: {imported_count} transactions\n"
            if final_duplicate_count > 0:
                result_message += f"Duplicates skipped: {final_duplicate_count}\n"
            if len(additional_imports) > 0:
                result_message += f"Imported from duplicates: {len(additional_imports)}\n"
            if error_count > 0:
                result_message += f"Errors: {error_count}\n"

            # === SIMPLIFIED: Show simple import completion message ===
            messagebox.showinfo("Import Complete", result_message)

            # === PHASE 3: Trigger background categorization BEFORE closing ===
            # Capture all references needed by the callback while import frame is still alive
            _main_app = self.parent
            _db_path = self.db_path
            _company_name = self.company_name
            _refresh_callback = self.refresh_callback
            _close_callback = self.close_callback

            bg_scan_started = False
            if imported_count > 0:
                transactions = self.transaction_manager.get_transactions()
                uncategorized_ids = [t['id'] for t in transactions
                                     if not t.get('category_id') or t.get('category_id') == 1]

                log.debug(f"Found {len(uncategorized_ids)} uncategorized transactions after import")

                if uncategorized_ids:
                    bg_scan_started = True
                    self._trigger_background_categorization_safe(
                        uncategorized_ids, _main_app, _db_path,
                        _company_name, _refresh_callback, _close_callback)

            # Close import frame and refresh parent
            self.close_callback()

            if self.refresh_callback:
                self.refresh_callback()

        except Exception as e:
            self.progress_bar.set_progress(0, status_text="Error")

            # Log error with full context
            logger.log_error(
                e,
                context="import_transactions",
                file_path=getattr(self, 'file_path', 'unknown'),
                transaction_count=len(getattr(self, 'csv_data', [])) if hasattr(self, 'csv_data') else 0
            )

            # === PHASE 4: Enhanced error toast ===
            if hasattr(self.parent, 'show_toast'):
                error_summary = str(e)[:100]  # Truncate long errors
                self.parent.show_toast(
                    message=f"Import failed: {error_summary}",
                    style="danger",
                    duration=7000,
                    add_to_panel=True
                )

            # Show error with log file reference
            log_file = self.import_manager.get_log_file_path() if hasattr(self, 'import_manager') else None
            error_msg = f"Error during import: {str(e)}"
            if log_file:
                error_msg += f"\n\nCheck log file for details:\n{log_file}"

            messagebox.showerror("Import Error", error_msg)

    def _trigger_background_categorization(self, transaction_ids):
        """Legacy method — delegates to safe version with captured references."""
        self._trigger_background_categorization_safe(
            transaction_ids, self.parent, self.db_path,
            self.company_name, self.refresh_callback, self.close_callback)

    def _trigger_background_categorization_safe(self, transaction_ids, main_app,
                                                 db_path, company_name,
                                                 refresh_callback, close_callback):
        """Background categorization that does NOT depend on self.

        All references (main_app, db_path, etc.) are captured by the caller
        while the import frame is still alive so the callbacks work correctly
        even after the import frame is destroyed (common in exe builds).

        Uses queue-polling for thread-safe UI communication — the background
        thread puts results into a queue, and a main-thread polling loop
        reads them. This avoids all tkinter threading issues across platforms.
        """
        import queue as queue_mod

        try:
            from model.smart_categorization_manager import get_smart_categorization_manager

            log.info(f"Starting background categorization scan for {len(transaction_ids)} transactions...")
            manager = get_smart_categorization_manager(db_path)
            result_queue = queue_mod.Queue()

            # -- Main-thread handlers (called from _poll_result) --

            def _open_categorization(groups):
                """Open smart categorization frame using captured references."""
                try:
                    from view.smart_categorization_frame import SmartCategorizationFrame
                    categorization_key = "smart_categorization"

                    if categorization_key in main_app.screens:
                        main_app.remove_screen(categorization_key)

                    def _return_to_company():
                        company_key = f"company_{company_name}"
                        if company_key in main_app.screens:
                            main_app.show_screen(company_key)
                            company_frame = main_app.screens.get(company_key)
                            if company_frame and hasattr(company_frame, 'load_transactions'):
                                try:
                                    company_frame.load_transactions()
                                    company_frame.update_summary()
                                except Exception as e:
                                    log.debug(f"Suppressed: {e}")

                    log.info(f"Creating SmartCategorizationFrame with {len(groups)} groups...")
                    categorization_frame = SmartCategorizationFrame(
                        parent=main_app,
                        groups=groups,
                        db_path=db_path,
                        company_name=company_name,
                        close_callback=_return_to_company,
                        refresh_callback=refresh_callback)

                    main_app.add_screen(categorization_key, categorization_frame)
                    main_app.show_screen(categorization_key)
                    log.info("Smart categorization frame opened successfully")

                except Exception as e:
                    # Show error visibly — in exe builds log.error goes nowhere
                    log.error(f"Error opening categorization frame: {e}")
                    import traceback
                    log.error(traceback.format_exc())
                    try:
                        messagebox.showerror(
                            "Smart Categorization Error",
                            f"Failed to open categorization screen:\n\n{str(e)[:300]}",
                            parent=main_app)
                    except Exception as e2:
                        log.debug(f"Suppressed: {e2}")

            def _show_prompt(groups, total_similar, group_count, auto_count=0):
                """Show categorization prompt on main thread."""
                try:
                    if not main_app.winfo_exists():
                        log.warning("Main app destroyed before categorization prompt")
                        return

                    auto_msg = ""
                    if auto_count > 0:
                        auto_msg = f"\n\n{auto_count} transactions were auto-categorized based on existing patterns."

                    response = messagebox.askyesno(
                        "Smart Categorization",
                        f"Found {total_similar} similar transactions in {group_count} group(s)!{auto_msg}\n\n"
                        f"Would you like to categorize them now?\n\n"
                        f"This will help you quickly organize transactions with similar patterns.",
                        parent=main_app)

                    if response:
                        _open_categorization(groups)
                    else:
                        log.info("User declined smart categorization")
                except Exception as e:
                    log.error(f"Prompt failed: {e}")
                    # Try opening directly if messagebox fails
                    try:
                        _open_categorization(groups)
                    except Exception as e2:
                        log.debug(f"Suppressed: {e2}")

            def _poll_result():
                """Poll the result queue from the main thread."""
                try:
                    msg = result_queue.get_nowait()
                except queue_mod.Empty:
                    # Keep polling if main app still exists
                    if main_app.winfo_exists():
                        self._poll_id = main_app.after(200, _poll_result)
                    else:
                        self._poll_id = None
                    return

                # Message received — polling stops, clear the callback ID
                self._poll_id = None

                msg_type = msg[0]
                if msg_type == 'prompt':
                    _, groups, total_similar, group_count, auto_count = msg
                    _show_prompt(groups, total_similar, group_count, auto_count)
                elif msg_type == 'auto_only':
                    _, auto_count = msg
                    try:
                        if main_app.winfo_exists():
                            messagebox.showinfo(
                                "Smart Categorization",
                                f"{auto_count} transactions were auto-categorized based on existing patterns.",
                                parent=main_app)
                            if refresh_callback:
                                refresh_callback()
                    except Exception as e:
                        log.debug(f"Suppressed: {e}")
                elif msg_type == 'error':
                    try:
                        if main_app.winfo_exists():
                            messagebox.showerror(
                                "Categorization Error",
                                f"Background similarity scan failed:\n\n{msg[1][:200]}",
                                parent=main_app)
                    except Exception as e:
                        log.debug(f"Suppressed: {e}")
                # 'done' — no groups found, stop polling
                # (any unrecognized type also stops polling naturally)

            # -- Background thread --

            def _scan_thread():
                """Run scan in background thread, put results into queue."""
                try:
                    groups, stats = manager.scan_for_similar_groups(transaction_ids)
                    total_similar = stats.get('total_transactions_in_groups', 0)
                    group_count = stats.get('groups_found', 0)

                    log.info(f"Background scan complete: {group_count} groups, {total_similar} transactions")

                    # Auto-categorize exact description matches silently
                    auto_count = 0
                    if group_count > 0:
                        groups, auto_count = manager.auto_categorize_exact_matches(groups)
                        group_count = len(groups)
                        total_similar = sum(g.get_total_count() for g in groups)

                    if group_count > 0 and total_similar > 0:
                        result_queue.put(('prompt', groups, total_similar, group_count, auto_count))
                    elif auto_count > 0:
                        result_queue.put(('auto_only', auto_count))
                    else:
                        log.info("No similar transaction groups found")
                        result_queue.put(('done',))

                except Exception as e:
                    log.exception("Error during background categorization scan")
                    result_queue.put(('error', str(e)))

            # Start polling on main thread FIRST, then launch background scan
            self._poll_main_app = main_app
            self._poll_id = main_app.after(200, _poll_result)

            self._executor.submit(_scan_thread)

        except Exception as e:
            log.exception("Error triggering background categorization")

    def _trigger_manual_auto_categorization(self):
        """OLD METHOD - Kept for backward compatibility but not used in Phase 3+"""
        # This method is no longer called - replaced by _trigger_background_categorization
        pass

    def validate_transaction_data(self, data):
        """Validate transaction data"""
        try:
            # Check required fields
            if not data.get('date') or not data.get('amount') or not data.get('description'):
                return False

            # Validate amount is numeric
            float(data.get('amount', 0))

            # Basic date validation - should be implemented more thoroughly
            date_str = data.get('date', '')
            if len(date_str) < 8:  # Basic check
                return False

            return True

        except (ValueError, TypeError):
            return False

    def load_bank_templates(self):
        """Load available bank templates"""
        try:
            # Get all templates as a list
            templates_list = self.bank_template_manager.get_all_templates()

            # Convert to dictionary format for easier access
            self.bank_templates = {}
            for template in templates_list:
                template_key = f"{template['bank_name']} - {template['name']}"
                self.bank_templates[template_key] = template

            # Update combobox with template names
            template_names = ["Auto-detect"] + list(self.bank_templates.keys())
            self.template_combo.config(values=template_names)
            self.template_var.set("Auto-detect")
        except Exception as e:
            log.error(f"Error loading bank templates: {e}")
            # Initialize empty templates dict to prevent further errors
            self.bank_templates = {}

    def on_template_selected(self, event=None):
        """Handle template selection"""
        template_name = self.template_var.get()
        if template_name and template_name != "Auto-detect" and template_name in self.bank_templates:
            template = self.bank_templates[template_name]
            # Apply template mappings
            self.apply_template_mappings(template)

    def apply_template_mappings(self, template):
        """Apply template mappings to field mappings"""
        if hasattr(template, 'mapping') and self.field_mappings:
            for field, column in template.mapping.items():
                if field in self.field_mappings and column in self.headers:
                    self.field_mappings[field].set(column)

    def get_account_for_import(self):
        """Ask user to select account for importing transactions"""
        try:
            from model.account import Account
            account_manager = Account(self.db_path)

            # Get existing accounts
            accounts = account_manager.get_all_accounts()

            if not accounts:
                # No accounts exist, create a default one
                result = messagebox.askyesno("No Accounts Found",
                                             "No accounts found in this company.\n\n"
                                             "Would you like to create a default account for importing transactions?")
                if result:
                    # Get company currency
                    company_currency = self.get_company_currency()

                    account_id = account_manager.create_account(
                        name="Default Account",
                        account_type="checking",
                        currency=company_currency,
                        opening_balance=0.0,
                        description="Default account for imported transactions"
                    )
                    log.info(f"Created default account with ID: {account_id}")
                    return account_id
                else:
                    return None

            # Multiple accounts exist, ask user to choose
            if len(accounts) == 1:
                # Only one account, ask for confirmation
                account = accounts[0]
                result = messagebox.askyesno("Confirm Account",
                                             f"Import transactions to account:\n\n"
                                             f"Account: {account['name']}\n"
                                             f"Type: {account['type']}\n"
                                             f"Currency: {account.get('currency', 'USD')}\n\n"
                                             f"Continue with this account?")
                if result:
                    return account['id']
                else:
                    return None

            # Multiple accounts, show selection dialog
            return self.show_account_selection_dialog(accounts)

        except Exception as e:
            log.error(f"Error getting account for import: {e}")
            messagebox.showerror("Error", "Could not get account information. Please try again.")
            return None

    def get_company_currency(self):
        """Get the currency for the current company"""
        try:
            from model.currency_manager import currency_service
            return currency_service.get_company_currency(self.db_path)
        except Exception as e:
            log.error(f"Error getting company currency: {e}")
            return 'NZD'  # Default fallback

    def show_account_selection_dialog(self, accounts):
        """Show dialog for user to select account for import"""
        import tkinter as tk
        from tkinter import messagebox
        import ttkbootstrap as ttk

        # Create dialog
        dialog = tk.Toplevel(self)
        dialog.title("Select Account for Import")
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)

        def _close_acct():
            self.focus_set()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", _close_acct)

        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"500x400+{x}+{y}")

        selected_account_id = [None]  # Use list to avoid closure issues

        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Header
        header_label = ttk.Label(main_frame, text="Select Account for Import",
                                 font=("TkDefaultFont", 14, "bold"))
        header_label.pack(pady=(0, 10))

        info_label = ttk.Label(main_frame,
                               text="Double-click an account to import transactions:",
                               font=("TkDefaultFont", 10))
        info_label.pack(pady=(0, 15))

        # Account list frame
        list_frame = ttk.Labelframe(main_frame, text="Available Accounts", padding=10)
        list_frame.pack(fill="both", expand=True)

        # Treeview for accounts
        columns = ("name", "type", "currency", "balance")
        account_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)

        # Configure columns
        account_tree.heading("name", text="Account Name")
        account_tree.heading("type", text="Type")
        account_tree.heading("currency", text="Currency")
        account_tree.heading("balance", text="Balance")

        account_tree.column("name", width=150, anchor="w")
        account_tree.column("type", width=100, anchor="center")
        account_tree.column("currency", width=80, anchor="center")
        account_tree.column("balance", width=100, anchor="e")

        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=account_tree.yview)
        account_tree.configure(yscrollcommand=scrollbar.set)

        account_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Alternating row colors
        account_tree.tag_configure("oddrow", background="#f9f9f9")
        account_tree.tag_configure("evenrow", background="#ffffff")

        # Populate accounts
        # Store account ID mapping
        account_id_map = {}
        for i, account in enumerate(accounts):
            balance = account.get('current_balance', account.get('balance', 0.0))
            balance_str = f"${balance:,.2f}" if balance else "$0.00"

            row_tag = "evenrow" if i % 2 == 0 else "oddrow"
            item = account_tree.insert("", "end", values=(
                account['name'],
                account['type'],
                account.get('currency', 'USD'),
                balance_str
            ), tags=(row_tag,))
            # Store account ID in a mapping dictionary
            account_id_map[item] = account['id']

        # Select first account by default
        if account_tree.get_children():
            first_item = account_tree.get_children()[0]
            account_tree.selection_set(first_item)
            account_tree.focus(first_item)

        def on_double_click(event):
            selection = account_tree.selection()
            if selection:
                item = selection[0]
                account_id = account_id_map.get(item)
                if account_id is not None:
                    selected_account_id[0] = account_id
                    self.focus_set()
                    dialog.destroy()

        def on_key_press(event):
            if event.keysym == 'Return':
                selection = account_tree.selection()
                if selection:
                    item = selection[0]
                    account_id = account_id_map.get(item)
                    if account_id is not None:
                        selected_account_id[0] = account_id
                        self.focus_set()
                        dialog.destroy()
            elif event.keysym == 'Escape':
                _close_acct()

        # Bind events
        account_tree.bind("<Double-1>", on_double_click)
        account_tree.bind("<Return>", on_key_press)
        dialog.bind("<Escape>", on_key_press)

        # Instruction label at bottom
        instruction_label = ttk.Label(main_frame,
                                      text="Tip: Double-click to select or press Enter. Press Escape to cancel.",
                                      font=("TkDefaultFont", 9),
                                      foreground="gray")
        instruction_label.pack(pady=(10, 0))

        # Wait for dialog to close
        dialog.wait_window()

        return selected_account_id[0]


class DuplicateReviewDialog:
    """
    Dialog for reviewing and managing duplicate transactions during import.
    Allows users to view duplicates and select which ones to import anyway.
    """

    def __init__(self, parent, duplicate_report, db_path):
        """
        Initialize the duplicate review dialog.

        Args:
            parent: Parent window
            duplicate_report: Dictionary containing duplicate information
            db_path: Database path for fetching existing transaction details
        """
        self.parent = parent
        self.duplicate_report = duplicate_report
        self.db_path = db_path
        self.removed_from_duplicates = []  # Transactions to import despite being flagged as duplicates
        self.result = None  # Will be set to list of transactions to import

        # Combine all duplicates into a single list for display
        self.all_duplicates = []
        self._prepare_duplicates_list()

        # Create and show dialog
        self._create_dialog()

    def _prepare_duplicates_list(self):
        """Prepare combined list of all duplicates with their details"""
        # Add exact duplicates (from database)
        for dup in self.duplicate_report.get('exact_duplicates', []):
            self.all_duplicates.append({
                'type': 'exact',
                'reason': 'Already exists in database',
                'transaction': dup['transaction'],
                'existing': dup.get('existing_transactions', []),
                'selected': False
            })

        # Add session duplicates (within file)
        for dup in self.duplicate_report.get('session_duplicates', []):
            self.all_duplicates.append({
                'type': 'session',
                'reason': 'Duplicate within this file',
                'transaction': dup['transaction'],
                'existing': [],
                'selected': False
            })

    def _create_dialog(self):
        """Create the duplicate review dialog"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Review Duplicate Transactions")
        self.dialog.geometry("1024x600")
        self.dialog.minsize(600, 400)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        self.dialog.protocol("WM_DELETE_WINDOW", self._skip_all)
        self.dialog.bind("<Escape>", lambda e: self._skip_all())

        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (1024 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (600 // 2)
        self.dialog.geometry(f"+{x}+{y}")

        # Main container
        main_frame = ttk.Frame(self.dialog, padding=15)
        main_frame.pack(fill="both", expand=True)
        main_frame.grid_rowconfigure(2, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Header section
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))

        title_label = ttk.Label(header_frame,
                                text="Duplicate Transactions Detected",
                                font=("TkDefaultFont", 14, "bold"))
        title_label.pack(side="left")

        # Stats label
        exact_count = len(self.duplicate_report.get('exact_duplicates', []))
        session_count = len(self.duplicate_report.get('session_duplicates', []))
        stats_text = f"Exact duplicates: {exact_count} | File duplicates: {session_count}"
        stats_label = ttk.Label(header_frame, text=stats_text,
                                font=("TkDefaultFont", 10), foreground="gray")
        stats_label.pack(side="right")

        # Instructions
        instructions = ttk.Label(main_frame,
                                 text="Select transactions you want to import anyway, then click 'Import Selected'. "
                                 "Unselected duplicates will be skipped.",
                                 font=("TkDefaultFont", 10), foreground="#666666")
        instructions.grid(row=1, column=0, sticky="w", pady=(0, 10))

        # Create treeview for duplicates
        self._create_treeview(main_frame)

        # Button section
        self._create_buttons(main_frame)

        # Populate the treeview
        self._populate_treeview()

    def _create_treeview(self, parent):
        """Create the treeview to display duplicate transactions"""
        # Container frame for treeview and scrollbars
        tree_container = ttk.Frame(parent)
        tree_container.grid(row=2, column=0, sticky="nsew", pady=(0, 15))
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        # Columns definition
        columns = ("select", "date", "description", "amount", "type", "reason", "existing_info")

        self.tree = ttk.Treeview(tree_container, columns=columns, show="headings",
                                 selectmode="extended", height=15)

        # Column headings and widths
        self.tree.heading("select", text="Sel")
        self.tree.heading("date", text="Date")
        self.tree.heading("description", text="Description")
        self.tree.heading("amount", text="Amount")
        self.tree.heading("type", text="Type")
        self.tree.heading("reason", text="Duplicate Reason")
        self.tree.heading("existing_info", text="Existing Transaction")

        self.tree.column("select", width=50, anchor="center", stretch=False)
        self.tree.column("date", width=100, anchor="center", stretch=False)
        self.tree.column("description", width=250, anchor="w", stretch=True)
        self.tree.column("amount", width=100, anchor="e", stretch=False)
        self.tree.column("type", width=80, anchor="center", stretch=False)
        self.tree.column("reason", width=180, anchor="w", stretch=False)
        self.tree.column("existing_info", width=280, anchor="w", stretch=True)

        # Scrollbars
        y_scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        x_scrollbar = ttk.Scrollbar(tree_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)

        # Grid layout
        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scrollbar.grid(row=0, column=1, sticky="ns")
        x_scrollbar.grid(row=1, column=0, sticky="ew")

        # Alternating row colors
        self.tree.tag_configure("oddrow", background="#f9f9f9")
        self.tree.tag_configure("evenrow", background="#ffffff")

        # Tags for styling
        self.tree.tag_configure("selected", background="#e6ffe6")
        self.tree.tag_configure("exact", background="#fff5f5")
        self.tree.tag_configure("session", background="#fffbf0")

        # Bind click event for toggling selection
        self.tree.bind("<Button-1>", self._on_click)
        self.tree.bind("<space>", self._toggle_selected_items)

    def _create_buttons(self, parent):
        """Create action buttons"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=3, column=0, sticky="ew")

        # Left side - selection buttons
        left_buttons = ttk.Frame(button_frame)
        left_buttons.pack(side="left")

        select_all_btn = ttk.Button(left_buttons, text="Select All",
                                    command=self._select_all, bootstyle="info-outline")
        select_all_btn.pack(side="left", padx=(0, 5))
        add_tooltip(select_all_btn, "Select all transactions for import")

        deselect_all_btn = ttk.Button(left_buttons, text="Deselect All",
                                      command=self._deselect_all, bootstyle="secondary-outline")
        deselect_all_btn.pack(side="left", padx=(0, 5))
        add_tooltip(deselect_all_btn, "Deselect all transactions")

        # Selection count label
        self.selection_label = ttk.Label(left_buttons, text="0 selected for import",
                                         font=("TkDefaultFont", 10))
        self.selection_label.pack(side="left", padx=(15, 0))

        # Right side - action buttons
        right_buttons = ttk.Frame(button_frame)
        right_buttons.pack(side="right")

        skip_all_btn = ttk.Button(right_buttons, text="Skip All Duplicates",
                                  command=self._skip_all, bootstyle="warning")
        skip_all_btn.pack(side="left", padx=(0, 10))
        add_tooltip(skip_all_btn, "Skip all detected duplicate transactions")

        import_btn = ttk.Button(right_buttons, text="Import Selected",
                                command=self._import_selected, bootstyle="success")
        import_btn.pack(side="left")
        add_tooltip(import_btn, "Import selected transactions")

    def _populate_treeview(self):
        """Populate the treeview with duplicate transactions"""
        for idx, dup in enumerate(self.all_duplicates):
            trans = dup['transaction']

            # Format date
            date_str = trans.get('date', 'N/A')

            # Format amount
            amount = trans.get('amount', 0)
            original_amount = trans.get('original_amount', amount)
            if original_amount >= 0:
                amount_str = f"+{amount:,.2f}"
                trans_type = "Income"
            else:
                amount_str = f"-{amount:,.2f}"
                trans_type = "Expense"

            # Description
            description = trans.get('description', 'No description')[:50]

            # Reason
            reason = dup['reason']

            # Existing transaction info
            existing_info = ""
            if dup['existing']:
                if isinstance(dup['existing'][0], tuple):
                    # Format: (id, date, amount, description, import_hash)
                    existing = dup['existing'][0]
                    existing_info = f"ID:{existing[0]} | {existing[1]} | ${existing[2]:,.2f}"
                elif isinstance(dup['existing'][0], dict):
                    existing = dup['existing'][0]
                    existing_info = f"ID:{existing.get('id', 'N/A')} | {existing.get('date', 'N/A')}"
            elif dup['type'] == 'session':
                existing_info = "Appears earlier in this file"

            # Checkbox state
            select_str = "☐"  # Unchecked

            # Determine tag
            tag = dup['type']
            row_tag = "evenrow" if idx % 2 == 0 else "oddrow"

            # Insert row
            item_id = self.tree.insert("", "end", values=(
                select_str, date_str, description, amount_str,
                trans_type, reason, existing_info
            ), tags=(row_tag, tag,))

            # Store mapping
            dup['item_id'] = item_id

    def _on_click(self, event):
        """Handle click on treeview"""
        region = self.tree.identify("region", event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            item = self.tree.identify_row(event.y)

            if item and column == "#1":  # Click on checkbox column
                self._toggle_item(item)

    def _toggle_item(self, item):
        """Toggle selection state of an item"""
        current_values = list(self.tree.item(item, "values"))

        # Find the corresponding duplicate entry
        for dup in self.all_duplicates:
            if dup.get('item_id') == item:
                dup['selected'] = not dup['selected']
                current_values[0] = "☑" if dup['selected'] else "☐"

                # Update tag for visual feedback
                current_tags = list(self.tree.item(item, "tags"))
                if dup['selected']:
                    if "selected" not in current_tags:
                        current_tags.append("selected")
                else:
                    if "selected" in current_tags:
                        current_tags.remove("selected")

                self.tree.item(item, values=current_values, tags=current_tags)
                break

        self._update_selection_count()

    def _toggle_selected_items(self, event=None):
        """Toggle selection state of all currently selected items in treeview"""
        for item in self.tree.selection():
            self._toggle_item(item)

    def _select_all(self):
        """Select all duplicates for import"""
        for dup in self.all_duplicates:
            dup['selected'] = True
            item = dup.get('item_id')
            if item:
                values = list(self.tree.item(item, "values"))
                values[0] = "☑"
                tags = list(self.tree.item(item, "tags"))
                if "selected" not in tags:
                    tags.append("selected")
                self.tree.item(item, values=values, tags=tags)

        self._update_selection_count()

    def _deselect_all(self):
        """Deselect all duplicates"""
        for dup in self.all_duplicates:
            dup['selected'] = False
            item = dup.get('item_id')
            if item:
                values = list(self.tree.item(item, "values"))
                values[0] = "☐"
                tags = list(self.tree.item(item, "tags"))
                if "selected" in tags:
                    tags.remove("selected")
                self.tree.item(item, values=values, tags=tags)

        self._update_selection_count()

    def _update_selection_count(self):
        """Update the selection count label"""
        count = sum(1 for dup in self.all_duplicates if dup['selected'])
        self.selection_label.config(text=f"{count} selected for import")

    def _skip_all(self):
        """Skip all duplicates and proceed with clean transactions only"""
        self.removed_from_duplicates = []
        self.result = 'skip_all'
        self.parent.focus_set()
        self.dialog.destroy()

    def _import_selected(self):
        """Import selected duplicates along with clean transactions"""
        # Collect selected duplicates
        self.removed_from_duplicates = [
            dup['transaction'] for dup in self.all_duplicates if dup['selected']
        ]
        self.result = 'import_selected'
        self.parent.focus_set()
        self.dialog.destroy()

    def get_transactions_to_import(self):
        """
        Returns the list of transactions that were marked for import.
        Call this after dialog is closed.
        """
        return self.removed_from_duplicates

    def show(self):
        """Show the dialog and wait for user action"""
        self.dialog.wait_window()
        return self.result, self.removed_from_duplicates
