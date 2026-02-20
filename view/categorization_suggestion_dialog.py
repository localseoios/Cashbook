"""
Smart Categorization Dialog - Redesigned for better UX
Clean, efficient, and user-friendly interface for transaction categorization
"""
import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class NewCategoryDialog(tk.Toplevel):
    """Dialog for adding a new category with name, type, and GST percentage"""

    def __init__(self, parent, category_model):
        super().__init__(parent)
        self.title("Add Category")
        self.category_model = category_model
        self.result = None

        # Make dialog modal
        self.transient(parent)
        self.grab_set()

        # Set size
        self.geometry("560x420")
        self.minsize(520, 380)

        # Create widgets first
        self._create_widgets()

        # Center on parent AFTER widgets are created for reliable positioning
        self.update_idletasks()
        parent.update_idletasks()
        try:
            parent_x = parent.winfo_rootx()
            parent_y = parent.winfo_rooty()
            parent_width = parent.winfo_width()
            parent_height = parent.winfo_height()

            # Only use parent positioning if dimensions are valid
            if parent_width > 1 and parent_height > 1:
                x = parent_x + (parent_width - 560) // 2
                y = parent_y + (parent_height - 420) // 2
                # Ensure dialog stays on screen
                screen_width = self.winfo_screenwidth()
                screen_height = self.winfo_screenheight()
                x = max(0, min(x, screen_width - 560))
                y = max(0, min(y, screen_height - 420))
                self.geometry(f"560x420+{x}+{y}")
            else:
                raise ValueError("Invalid parent dimensions")
        except Exception:
            # Fallback to screen center
            x = (self.winfo_screenwidth() - 560) // 2
            y = (self.winfo_screenheight() - 420) // 2
            x = max(0, x)
            y = max(0, y)
            self.geometry(f"560x420+{x}+{y}")

        # Wait for dialog
        self.wait_window()

    def _create_widgets(self):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self, padding=30)
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(1, weight=1)

        # Category Name
        ttk.Label(main_frame, text="Category Name:", font=("TkDefaultFont", 11, "bold")).grid(
            row=0, column=0, sticky="w", pady=12, padx=(0, 15))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(main_frame, textvariable=self.name_var, font=("TkDefaultFont", 11))
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=12)
        self.name_entry.focus()

        # Category Type
        ttk.Label(main_frame, text="Category Type:", font=("TkDefaultFont", 11, "bold")).grid(
            row=1, column=0, sticky="w", pady=12, padx=(0, 15))
        self.type_var = tk.StringVar()
        category_types = ["Expense", "Revenue", "Current Asset", "Non-Current Asset",
                          "Current Liability", "Current/Non-Current Liability", "Equity"]
        self.type_combo = ttk.Combobox(main_frame, textvariable=self.type_var,
                                       values=category_types, state="readonly",
                                       font=("TkDefaultFont", 11))
        self.type_combo.grid(row=1, column=1, sticky="ew", pady=12)
        self.type_combo.set("Expense")

        # GST Percentage
        ttk.Label(main_frame, text="GST %:", font=("TkDefaultFont", 11, "bold")).grid(
            row=2, column=0, sticky="w", pady=12, padx=(0, 15))
        self.gst_var = tk.StringVar(value="0")
        self.gst_entry = ttk.Entry(main_frame, textvariable=self.gst_var, font=("TkDefaultFont", 11))
        self.gst_entry.grid(row=2, column=1, sticky="ew", pady=12)

        # Help text
        help_text = ttk.Label(main_frame, text="Enter GST percentage (0-100%)",
                              font=("TkDefaultFont", 9), foreground="gray")
        help_text.grid(row=3, column=1, sticky="w", pady=(0, 10))

        # Error message
        self.error_var = tk.StringVar()
        error_label = ttk.Label(main_frame, textvariable=self.error_var, foreground="red",
                                font=("TkDefaultFont", 10, "bold"))
        error_label.grid(row=4, column=0, columnspan=2, sticky="ew", pady=10)

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)

        ttk.Button(button_frame, text="Save", command=self._save,
                   bootstyle=SUCCESS, width=15).pack(side="left", padx=8)
        ttk.Button(button_frame, text="Cancel", command=self._cancel,
                   bootstyle=SECONDARY, width=15).pack(side="left", padx=5)

        # Bind Enter/Escape
        self.bind('<Return>', lambda e: self._save())
        self.bind('<Escape>', lambda e: self._cancel())

    def _save(self):
        """Save the category"""
        self.error_var.set("")

        name = self.name_var.get().strip()
        category_type = self.type_var.get()
        gst_str = self.gst_var.get().strip()

        if not name:
            self.error_var.set("Category name is required")
            return

        if not category_type:
            self.error_var.set("Category type is required")
            return

        try:
            gst_percentage = float(gst_str) if gst_str else 0.0
            if gst_percentage < 0 or gst_percentage > 100:
                self.error_var.set("GST percentage must be between 0 and 100")
                return
        except ValueError:
            self.error_var.set("GST percentage must be a valid number")
            return

        try:
            # Create category
            category_id = self.category_model.create_category(
                name=name,
                category_type=category_type,
                gst_percentage=gst_percentage
            )

            self.result = {
                'id': category_id,
                'name': name,
                'type': category_type,
                'gst_percentage': gst_percentage
            }
            self.destroy()

        except Exception as e:
            self.error_var.set(f"Error: {str(e)}")

    def _cancel(self):
        """Cancel the dialog"""
        self.result = None
        self.destroy()


class CategorizationSuggestionDialog:
    """
    User-friendly dialog for transaction categorization suggestions.
    Redesigned with improved UX: table-based layout, better category selection,
    and consistent positioning.

    IMPORTANT: This class implements a singleton pattern to prevent multiple
    dialogs from opening simultaneously (critical for PyInstaller exe).
    """

    # Class-level dialog instance for reuse (SINGLETON PATTERN)
    _instance = None
    _dialog = None

    def __new__(cls, parent, suggestion_data, auto_categorization_service):
        """Enforce singleton pattern - only one dialog instance at a time"""
        # If an instance already exists and its dialog is still open, return None
        if cls._instance is not None:
            if cls._dialog is not None and cls._dialog.winfo_exists():
                print("Warning: Dialog already open, preventing duplicate")
                # Raise the existing dialog to top and notify user
                try:
                    cls._dialog.lift()
                    cls._dialog.focus_force()
                    cls._dialog.bell()  # Audio feedback
                except Exception:
                    pass
                return None

        # Create new instance
        instance = super().__new__(cls)
        cls._instance = instance
        return instance

    def __init__(self, parent, suggestion_data, auto_categorization_service):
        # Prevent re-initialization if this is the singleton returning
        if hasattr(self, '_initialized'):
            return

        self._initialized = True
        self.parent = parent
        self.suggestion_data = suggestion_data
        self.auto_categorization_service = auto_categorization_service
        self.result = None

        # Extract data
        self.target_transaction = suggestion_data['target_transaction']
        self.similar_transactions = suggestion_data['similar_transactions']
        self.suggested_patterns = suggestion_data['suggested_patterns']
        self.available_categories = suggestion_data['available_categories']

        # Validate minimum similar transactions
        if len(self.similar_transactions) < 2:
            raise ValueError(f"Need at least 2 similar transactions, got {len(self.similar_transactions)}")

        # Variables
        self.selected_category = tk.StringVar()
        self.create_rule_var = tk.BooleanVar(value=True)
        self.selected_transactions = {}  # Track which transactions to categorize

        # Build grouped category cache (Income, Expense, Balance Sheet)
        self._build_grouped_category_cache()

        # Create dialog
        self._create_dialog()

    def _create_dialog(self):
        """Create the suggestion dialog with improved positioning"""
        try:
            print("DEBUG: Creating Smart Categorization dialog...")

            self.dialog = tk.Toplevel(self.parent)
            self.dialog.title("Smart Categorization")

            # CRITICAL: Ensure dialog is visible before proceeding
            self.dialog.update_idletasks()

            self.dialog.transient(self.parent)

            # Store reference to class-level variable for singleton tracking
            CategorizationSuggestionDialog._dialog = self.dialog

            # Bind close event to cleanup singleton
            self.dialog.protocol("WM_DELETE_WINDOW", self._on_dialog_close)

            # Set size BEFORE creating widgets
            width, height = 950, 700
            self.dialog.geometry(f"{width}x{height}")
            self.dialog.resizable(True, True)
            self.dialog.minsize(800, 550)

            # Configure grid weights for responsive layout
            self.dialog.grid_rowconfigure(0, weight=1)
            self.dialog.grid_columnconfigure(0, weight=1)

            print("DEBUG: Creating main container...")
            # Main container
            main_frame = ttk.Frame(self.dialog, padding=15)
            main_frame.grid(row=0, column=0, sticky="nsew")
            main_frame.grid_rowconfigure(1, weight=1)
            main_frame.grid_columnconfigure(0, weight=1)

            print("DEBUG: Creating header...")
            # Header
            self._create_header(main_frame)

            print("DEBUG: Creating content area...")
            # Content area with two panels
            content_frame = ttk.Frame(main_frame)
            content_frame.grid(row=1, column=0, sticky="nsew", pady=(15, 0))
            content_frame.grid_rowconfigure(0, weight=1)
            content_frame.grid_columnconfigure(0, weight=2)
            content_frame.grid_columnconfigure(1, weight=3)

            print("DEBUG: Creating transaction panel...")
            # Left panel - Target transaction details
            self._create_transaction_panel(content_frame)

            print("DEBUG: Creating similar transactions panel...")
            # Right panel - Similar transactions table
            self._create_similar_transactions_panel(content_frame)

            print("DEBUG: Creating categorization panel...")
            # Bottom panel - Categorization options
            self._create_categorization_panel(main_frame)

            print("DEBUG: Creating buttons...")
            # Action buttons
            self._create_buttons(main_frame)

            print("DEBUG: Initializing selection...")
            # Initialize default category selection
            self._initialize_selection()

            # Force update to ensure all widgets are rendered
            print("DEBUG: Forcing widget update...")
            self.dialog.update_idletasks()
            main_frame.update_idletasks()

            # IMPORTANT: Center dialog AFTER all widgets are created
            # This ensures proper size calculations and consistent positioning
            print("DEBUG: Centering dialog...")
            self._center_on_parent(width, height)

            # Bind keyboard shortcuts
            self.dialog.bind('<Escape>', lambda e: self.cancel_dialog())
            self.dialog.bind('<Return>', lambda e: self.apply_categorization())

            # CRITICAL: Set grab AFTER all widgets are created and positioned
            # This prevents grab from blocking widget creation in exe
            print("DEBUG: Setting modal grab...")
            self.dialog.grab_set()

            # Force focus to dialog
            self.dialog.focus_force()

            print("DEBUG: Dialog creation completed successfully!")

        except Exception as e:
            print(f"CRITICAL ERROR during dialog creation: {e}")
            import traceback
            traceback.print_exc()
            # Cleanup and re-raise
            self._cleanup_and_close()
            raise

    def _center_on_parent(self, width, height):
        """Center dialog relative to parent window with reliable positioning"""
        # CRITICAL: Update both dialog and parent to ensure proper geometry calculations
        self.dialog.update_idletasks()

        try:
            # Get parent window geometry
            parent = self.parent
            parent.update_idletasks()

            # Verify parent has valid dimensions
            parent_x = parent.winfo_rootx()
            parent_y = parent.winfo_rooty()
            parent_width = parent.winfo_width()
            parent_height = parent.winfo_height()

            # Only use parent positioning if dimensions are valid
            if parent_width > 1 and parent_height > 1:
                # Calculate centered position
                x = parent_x + (parent_width - width) // 2
                y = parent_y + (parent_height - height) // 2

                # Ensure dialog stays on screen
                screen_width = self.dialog.winfo_screenwidth()
                screen_height = self.dialog.winfo_screenheight()

                x = max(0, min(x, screen_width - width))
                y = max(0, min(y, screen_height - height))

                self.dialog.geometry(f"{width}x{height}+{x}+{y}")
                return
        except Exception as e:
            print(f"Warning: Could not center on parent: {e}")

        # Fallback to screen center (always reliable)
        try:
            screen_width = self.dialog.winfo_screenwidth()
            screen_height = self.dialog.winfo_screenheight()
            x = (screen_width - width) // 2
            y = (screen_height - height) // 2
            # Ensure coordinates are non-negative
            x = max(0, x)
            y = max(0, y)
            self.dialog.geometry(f"{width}x{height}+{x}+{y}")
        except Exception as e:
            print(f"Warning: Could not center on screen: {e}")
            # Last resort: use default positioning
            self.dialog.geometry(f"{width}x{height}")

    def _create_header(self, parent):
        """Create dialog header"""
        try:
            header_frame = ttk.Frame(parent)
            header_frame.grid(row=0, column=0, sticky="ew")

            # Title - use fallback font if Segoe UI not available
            try:
                title_font = ("TkDefaultFont", 14, "bold")
                title_label = ttk.Label(
                    header_frame,
                    text="Smart Categorization",
                    font=title_font
                )
            except Exception:
                # Fallback to default font
                title_label = ttk.Label(
                    header_frame,
                    text="Smart Categorization",
                    font=("TkDefaultFont", 14, "bold")
                )
            title_label.pack(side="left")

            # Subtitle
            count = len(self.similar_transactions)
            info_text = f"Found {count} similar transaction{'s' if count != 1 else ''} to categorize together"
            try:
                info_font = ("TkDefaultFont", 10)
                info_label = ttk.Label(
                    header_frame,
                    text=info_text,
                    font=info_font,
                    foreground="#666666"
                )
            except Exception:
                # Fallback to default font
                info_label = ttk.Label(
                    header_frame,
                    text=info_text,
                    font=("TkDefaultFont", 10),
                    foreground="#666666"
                )
            info_label.pack(side="left", padx=(20, 0))

            print(f"DEBUG: Header created - {info_text}")
        except Exception as e:
            print(f"ERROR creating header: {e}")
            raise

    def _create_transaction_panel(self, parent):
        """Create target transaction details panel"""
        left_panel = ttk.LabelFrame(parent, text="New Transaction", padding=12)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        # Transaction details in a clean grid
        details_frame = ttk.Frame(left_panel)
        details_frame.pack(fill="both", expand=True)

        # Date
        ttk.Label(details_frame, text="Date:", font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=4)
        ttk.Label(details_frame, text=self.target_transaction.get('date', 'N/A'),
                  font=("TkDefaultFont", 10)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4)

        # Amount
        ttk.Label(details_frame, text="Amount:", font=("TkDefaultFont", 10, "bold")).grid(
            row=1, column=0, sticky="w", pady=4)
        amount = self.target_transaction.get('amount', 0)
        amount_label = ttk.Label(details_frame, text=f"${amount:,.2f}",
                                 font=("TkDefaultFont", 10, "bold"), foreground="#2e7d32")
        amount_label.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4)

        # Type
        ttk.Label(details_frame, text="Type:", font=("TkDefaultFont", 10, "bold")).grid(
            row=2, column=0, sticky="w", pady=4)
        trans_type = self.target_transaction.get('type', 'N/A')
        type_color = "#1565c0" if trans_type == 'income' else "#c62828"
        ttk.Label(details_frame, text=trans_type.title(), font=("TkDefaultFont", 10),
                  foreground=type_color).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)

        # Description label
        ttk.Label(details_frame, text="Description:", font=("TkDefaultFont", 10, "bold")).grid(
            row=3, column=0, sticky="nw", pady=4)

        # Description text (read-only)
        desc_frame = ttk.Frame(details_frame)
        desc_frame.grid(row=4, column=0, columnspan=2, sticky="nsew", pady=(5, 0))

        desc_text = tk.Text(desc_frame, height=4, width=35, wrap="word",
                            font=("TkDefaultFont", 9), relief="solid", borderwidth=1)
        desc_text.insert("1.0", self.target_transaction.get('description', 'N/A'))
        desc_text.config(state="disabled", bg="#f5f5f5")
        desc_text.pack(fill="both", expand=True)

        details_frame.grid_columnconfigure(1, weight=1)
        details_frame.grid_rowconfigure(4, weight=1)

    def _create_similar_transactions_panel(self, parent):
        """Create similar transactions panel with treeview table"""
        right_panel = ttk.LabelFrame(parent, text="Similar Transactions", padding=12)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_panel.grid_rowconfigure(1, weight=1)
        right_panel.grid_columnconfigure(0, weight=1)

        # Info label
        desc = self.target_transaction.get('description', 'Unknown')
        if len(desc) > 40:
            desc = desc[:37] + "..."
        info_text = f"Select transactions to categorize with '{desc}'"
        info_label = ttk.Label(right_panel, text=info_text, font=("TkDefaultFont", 9),
                               foreground="#666666", wraplength=450)
        info_label.grid(row=0, column=0, sticky="w", pady=(0, 8))

        # Create treeview for transactions
        tree_frame = ttk.Frame(right_panel)
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Columns
        columns = ("select", "date", "amount", "type", "description", "similarity")
        self.trans_tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                       selectmode="extended", height=10)

        # Column headings
        self.trans_tree.heading("select", text="")
        self.trans_tree.heading("date", text="Date")
        self.trans_tree.heading("amount", text="Amount")
        self.trans_tree.heading("type", text="Type")
        self.trans_tree.heading("description", text="Description")
        self.trans_tree.heading("similarity", text="Match")

        # Column widths
        self.trans_tree.column("select", width=40, anchor="center", stretch=False)
        self.trans_tree.column("date", width=90, anchor="center", stretch=False)
        self.trans_tree.column("amount", width=85, anchor="e", stretch=False)
        self.trans_tree.column("type", width=70, anchor="center", stretch=False)
        self.trans_tree.column("description", width=200, anchor="w", stretch=True)
        self.trans_tree.column("similarity", width=70, anchor="center", stretch=False)

        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.trans_tree.yview)
        self.trans_tree.configure(yscrollcommand=scrollbar.set)

        self.trans_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Tags for styling
        self.trans_tree.tag_configure("selected", background="#e8f5e9")
        self.trans_tree.tag_configure("high", foreground="#2e7d32")
        self.trans_tree.tag_configure("medium", foreground="#f57c00")
        self.trans_tree.tag_configure("low", foreground="#c62828")

        # Populate treeview
        self._populate_transactions_tree()

        # Bind click to toggle selection
        self.trans_tree.bind("<Button-1>", self._on_tree_click)
        self.trans_tree.bind("<space>", self._toggle_selected_rows)

        # Selection buttons
        btn_frame = ttk.Frame(right_panel)
        btn_frame.grid(row=2, column=0, sticky="w", pady=(10, 0))

        ttk.Button(btn_frame, text="Select All", command=self.select_all_transactions,
                   bootstyle="info-outline", width=10).pack(side="left")
        ttk.Button(btn_frame, text="Select None", command=self.select_no_transactions,
                   bootstyle="secondary-outline", width=10).pack(side="left", padx=(8, 0))

        # Selection count label
        self.selection_label = ttk.Label(btn_frame, text="", font=("TkDefaultFont", 9),
                                         foreground="#666666")
        self.selection_label.pack(side="left", padx=(15, 0))
        self._update_selection_count()

    def _populate_transactions_tree(self):
        """Populate the transactions treeview"""
        for transaction in self.similar_transactions:
            tid = transaction['id']

            # Store selection state
            self.selected_transactions[tid] = True

            # Format data
            date = transaction.get('date', 'N/A')
            amount = transaction.get('amount', 0)
            amount_str = f"${amount:,.2f}"
            trans_type = transaction.get('type', 'N/A').title()
            desc = transaction.get('description', 'N/A')
            if len(desc) > 35:
                desc = desc[:32] + "..."

            # Similarity
            similarity = transaction.get('similarity_score', 0)
            sim_percent = int(similarity * 100)

            if similarity >= 0.9:
                sim_text = f"{sim_percent}% High"
                sim_tag = "high"
            elif similarity >= 0.75:
                sim_text = f"{sim_percent}% Med"
                sim_tag = "medium"
            else:
                sim_text = f"{sim_percent}% Low"
                sim_tag = "low"

            # Checkbox indicator
            select_text = "[x]"

            # Insert row
            item_id = self.trans_tree.insert("", "end", iid=str(tid), values=(
                select_text, date, amount_str, trans_type, desc, sim_text
            ), tags=("selected", sim_tag))

    def _on_tree_click(self, event):
        """Handle click on treeview row"""
        region = self.trans_tree.identify("region", event.x, event.y)
        if region == "cell":
            item = self.trans_tree.identify_row(event.y)
            if item:
                self._toggle_transaction(item)

    def _toggle_selected_rows(self, event=None):
        """Toggle selection for currently focused rows"""
        for item in self.trans_tree.selection():
            self._toggle_transaction(item)

    def _toggle_transaction(self, item_id):
        """Toggle selection state of a transaction"""
        try:
            tid = int(item_id)
            current_state = self.selected_transactions.get(tid, False)
            new_state = not current_state
            self.selected_transactions[tid] = new_state

            # Update display
            values = list(self.trans_tree.item(item_id, "values"))
            values[0] = "[x]" if new_state else "[ ]"
            self.trans_tree.item(item_id, values=values)

            # Update tags
            current_tags = list(self.trans_tree.item(item_id, "tags"))
            # Keep similarity tag, toggle selected tag
            new_tags = [t for t in current_tags if t not in ("selected",)]
            if new_state:
                new_tags.insert(0, "selected")
            self.trans_tree.item(item_id, tags=new_tags)

            self._update_selection_count()
        except (ValueError, KeyError):
            pass

    def _update_selection_count(self):
        """Update the selection count label"""
        count = sum(1 for v in self.selected_transactions.values() if v)
        total = len(self.selected_transactions)
        self.selection_label.config(text=f"{count} of {total} selected")

    def _create_categorization_panel(self, parent):
        """Create categorization options panel with grouped categories"""
        cat_frame = ttk.LabelFrame(parent, text="Categorization", padding=12)
        cat_frame.grid(row=2, column=0, sticky="ew", pady=(15, 0))

        # Main row with category selection
        row_frame = ttk.Frame(cat_frame)
        row_frame.pack(fill="x")

        # Category label
        ttk.Label(row_frame, text="Category:", font=("TkDefaultFont", 10, "bold")).pack(side="left")

        # Category combobox with grouped categories
        self.category_combo = ttk.Combobox(
            row_frame,
            textvariable=self.selected_category,
            values=self._cached_categories_flat,
            width=40,
            font=("TkDefaultFont", 10)
        )
        self.category_combo.pack(side="left", padx=(10, 0))

        # Store search state
        self._category_search_text = ""

        # Bind events for type-ahead search
        self.category_combo.bind('<KeyRelease>', self._on_category_keypress)
        self.category_combo.bind('<FocusIn>', self._on_category_focus)
        self.category_combo.bind('<<ComboboxSelected>>', self._on_category_selected)
        self.category_combo.bind('<Return>', self._on_category_enter)

        # New category button
        ttk.Button(row_frame, text="+ New", command=self._add_new_category,
                   bootstyle="outline", width=8).pack(side="left", padx=(10, 0))

        # Auto-rule checkbox
        rule_frame = ttk.Frame(row_frame)
        rule_frame.pack(side="right")

        ttk.Checkbutton(
            rule_frame,
            text="Create auto-rule for future imports",
            variable=self.create_rule_var,
            bootstyle="success-round-toggle"
        ).pack(side="left")

        # Search hint
        hint_label = ttk.Label(
            cat_frame,
            text="Type to search categories (grouped by: Income, Expense, Balance Sheet)",
            font=("TkDefaultFont", 8),
            foreground="#999999"
        )
        hint_label.pack(anchor="w", pady=(5, 0))

    def _on_category_keypress(self, event):
        """Handle keyboard input for category search with fuzzy matching"""
        # Ignore special keys
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Return', 'Tab', 'Escape',
                            'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
            return

        # For BackSpace/Delete, the widget text is updated only after the key is fully
        # processed, so defer capture to ensure we read the post-deletion text.
        if event.keysym in ('BackSpace', 'Delete'):
            def _capture_and_filter():
                try:
                    t = self.category_combo.get()
                    cp = self.category_combo.index(tk.INSERT)
                except Exception:
                    t = ""
                    cp = 0
                self._last_typed_category_text = t
                self._last_typed_cursor_pos = cp
                self._filter_categories_by_text()
            self.dialog.after(10, _capture_and_filter)
            return

        # For all other printable keys, capture the widget text immediately
        # BEFORE the after() delay so the dropdown cannot overwrite _last_typed_category_text.
        # At KeyRelease time the new character is already present in the widget.
        try:
            typed = self.category_combo.get()
            cursor_pos = self.category_combo.index(tk.INSERT)
        except Exception:
            typed = self.selected_category.get()
            cursor_pos = len(typed)

        self._last_typed_category_text = typed
        self._last_typed_cursor_pos = cursor_pos
        self.dialog.after(10, self._filter_categories_by_text)

    def _filter_categories_by_text(self):
        """Filter categories based on typed text using fuzzy matching"""
        try:
            # Always use the tracked typed text — never call widget.get() here because
            # the dropdown may have replaced the entry field with a highlighted item name.
            raw_typed = getattr(self, '_last_typed_category_text', '')
            typed_text = raw_typed.strip().lower()
            cursor_pos = getattr(self, '_last_typed_cursor_pos', None)

            if not typed_text:
                # Reset to full grouped list
                self.category_combo['values'] = self._cached_categories_flat
                # Restore empty typed text so the entry stays blank
                try:
                    if self.category_combo.winfo_exists():
                        self.category_combo.set(raw_typed)
                except Exception:
                    pass
                return

            # Use fuzzy matching with scoring
            scored_matches = []
            for cat in self._cached_categories_selectable:
                score = self._fuzzy_match_score(typed_text, cat.lower())
                if score > 0:
                    scored_matches.append((cat, score))

            # Sort by score (highest first)
            scored_matches.sort(key=lambda x: x[1], reverse=True)

            # Extract category names
            matching = [cat for cat, score in scored_matches]

            if matching:
                self.category_combo['values'] = matching
            else:
                # No matches, show all
                self.category_combo['values'] = self._cached_categories_flat

            # Always restore the user's actual typed text and cursor position
            # after updating values, because setting ['values'] can reset the entry.
            try:
                if self.category_combo.winfo_exists():
                    self.category_combo.set(raw_typed)
                    self.category_combo.icursor(cursor_pos if cursor_pos is not None else len(raw_typed))
            except Exception:
                pass

        except Exception as e:
            print(f"Error filtering categories: {e}")

    def _fuzzy_match_score(self, query: str, target: str) -> int:
        """
        Calculate fuzzy match score between query and target string.
        Higher score = better match.
        """
        # Exact match
        if query == target:
            return 1000

        # Starts with query
        if target.startswith(query):
            return 500 + len(query) * 10

        # Contains query as substring
        if query in target:
            # Earlier position is better
            pos = target.find(query)
            return 300 - pos + len(query) * 5

        # Word boundary match (query matches start of a word)
        words = target.split()
        for i, word in enumerate(words):
            if word.startswith(query):
                return 200 - i * 10 + len(query) * 3

        # Character sequence match (all chars appear in order)
        query_idx = 0
        for char in target:
            if query_idx < len(query) and char == query[query_idx]:
                query_idx += 1
        if query_idx == len(query):
            return 100 + len(query) * 2

        return 0

    def _on_category_focus(self, event):
        """Reset category list when focused"""
        self.category_combo['values'] = self._cached_categories_flat

    def _on_category_selected(self, event=None):
        """Handle category selection from dropdown"""
        selected = self.category_combo.get()
        # Ignore header selections
        if selected.startswith("-- ") and selected.endswith(" --"):
            self.category_combo.set("")
            return

    def _on_category_enter(self, event=None):
        """Handle Enter key in category field"""
        selected = self.category_combo.get().strip()
        if selected and selected in self._cached_categories_selectable:
            # Valid category selected, apply categorization
            self.apply_categorization()
        elif not selected:
            # Empty, show dropdown
            self.category_combo.event_generate('<Button-1>')
        else:
            # Check if partial match exists
            values = self.category_combo['values']
            if values and len(values) > 0:
                first_match = values[0]
                if first_match and not first_match.startswith("-- "):
                    self.category_combo.set(first_match)

    def _add_new_category(self):
        """Add a new category using proper dialog with name, type, and GST"""
        try:
            # Check for duplicate before showing dialog
            category_model = self.auto_categorization_service.category_model

            dialog = NewCategoryDialog(self.dialog, category_model)

            if dialog.result:
                category_name = dialog.result['name']
                category_id = dialog.result['id']
                category_type = dialog.result['type']

                # Update available categories
                self.available_categories.append({
                    'id': category_id,
                    'name': category_name,
                    'type': category_type
                })

                # Rebuild grouped cache with new category
                self._build_grouped_category_cache()

                # Update combobox
                self.category_combo['values'] = self._cached_categories_flat

                # Select the new category
                self.selected_category.set(category_name)

                messagebox.showinfo("Success", f"Category '{category_name}' created.",
                                    parent=self.dialog)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to create category: {str(e)}",
                                 parent=self.dialog)

    def _create_buttons(self, parent):
        """Create action buttons"""
        btn_frame = ttk.Frame(parent)
        btn_frame.grid(row=3, column=0, sticky="ew", pady=(15, 0))

        # Left - Skip button
        ttk.Button(btn_frame, text="Skip", command=self.skip_categorization,
                   bootstyle="secondary", width=10).pack(side="left")

        # Right - Action buttons
        right_btns = ttk.Frame(btn_frame)
        right_btns.pack(side="right")

        ttk.Button(right_btns, text="Cancel", command=self.cancel_dialog,
                   bootstyle="danger-outline", width=10).pack(side="left", padx=(0, 10))

        ttk.Button(right_btns, text="Apply", command=self.apply_categorization,
                   bootstyle="success", width=12).pack(side="left")

    def _initialize_selection(self):
        """Initialize default category selection based on similar transactions"""
        if self.similar_transactions:
            # Find most common category among similar transactions
            categorized = [t for t in self.similar_transactions if t.get('category_name')]
            if categorized:
                category_counts = {}
                for trans in categorized:
                    cat_name = trans['category_name']
                    category_counts[cat_name] = category_counts.get(cat_name, 0) + 1

                if category_counts:
                    most_common = max(category_counts.items(), key=lambda x: x[1])
                    self.selected_category.set(most_common[0])

    def _build_grouped_category_cache(self):
        """Build category cache grouped by type (Income, Expense, Balance Sheet)"""
        try:
            # Group categories into 3 main types
            income_cats = []
            expense_cats = []
            balance_sheet_cats = []

            for cat in self.available_categories:
                if not cat or 'name' not in cat:
                    continue
                cat_type = cat.get('type', '').lower()
                cat_name = cat['name']

                # Map category types to 3 groups
                if cat_type in ('income', 'revenue', 'sales', 'other income'):
                    income_cats.append(cat_name)
                elif cat_type == 'expense':
                    expense_cats.append(cat_name)
                else:
                    # Everything else goes to Balance Sheet (Assets, Liabilities, Equity)
                    balance_sheet_cats.append(cat_name)

            # Sort each group alphabetically
            income_cats.sort(key=str.lower)
            expense_cats.sort(key=str.lower)
            balance_sheet_cats.sort(key=str.lower)

            # Store grouped structure
            self._cached_categories_grouped = {
                'income': income_cats,
                'expense': expense_cats,
                'balance_sheet': balance_sheet_cats
            }

            # Build flat list with group headers for display
            self._cached_categories_flat = []
            self._cached_categories_selectable = []

            if income_cats:
                self._cached_categories_flat.append("-- Income --")
                for cat in income_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            if expense_cats:
                self._cached_categories_flat.append("-- Expense --")
                for cat in expense_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            if balance_sheet_cats:
                self._cached_categories_flat.append("-- Balance Sheet --")
                for cat in balance_sheet_cats:
                    self._cached_categories_flat.append(cat)
                    self._cached_categories_selectable.append(cat)

            # Fallback if no categories
            if not self._cached_categories_flat:
                self._cached_categories_flat = ["Uncategorized"]
                self._cached_categories_selectable = ["Uncategorized"]

        except Exception as e:
            print(f"Error building category cache: {e}")
            self._cached_categories_flat = ["Uncategorized"]
            self._cached_categories_selectable = ["Uncategorized"]
            self._cached_categories_grouped = {}

    def select_all_transactions(self):
        """Select all transactions"""
        for tid in self.selected_transactions:
            self.selected_transactions[tid] = True
            item_id = str(tid)
            values = list(self.trans_tree.item(item_id, "values"))
            values[0] = "[x]"
            self.trans_tree.item(item_id, values=values)
            tags = list(self.trans_tree.item(item_id, "tags"))
            if "selected" not in tags:
                tags.insert(0, "selected")
            self.trans_tree.item(item_id, tags=tags)
        self._update_selection_count()

    def select_no_transactions(self):
        """Deselect all transactions"""
        for tid in self.selected_transactions:
            self.selected_transactions[tid] = False
            item_id = str(tid)
            values = list(self.trans_tree.item(item_id, "values"))
            values[0] = "[ ]"
            self.trans_tree.item(item_id, values=values)
            tags = list(self.trans_tree.item(item_id, "tags"))
            if "selected" in tags:
                tags.remove("selected")
            self.trans_tree.item(item_id, tags=tags)
        self._update_selection_count()

    def apply_categorization(self):
        """Apply the categorization choice"""
        category_name = self.selected_category.get().strip()
        if not category_name:
            messagebox.showwarning("Warning", "Please select a category first.",
                                   parent=self.dialog)
            return

        # Get category ID
        category_id = None
        for cat in self.available_categories:
            if cat['name'] == category_name:
                category_id = cat['id']
                break

        if not category_id:
            messagebox.showerror("Error", "Invalid category selected.",
                                 parent=self.dialog)
            return

        # Get selected transaction IDs
        selected_ids = [tid for tid, selected in self.selected_transactions.items() if selected]

        if not selected_ids:
            messagebox.showwarning("Warning", "Please select at least one transaction.",
                                   parent=self.dialog)
            return

        try:
            # Apply categorization
            self.auto_categorization_service.apply_categorization_choice(
                target_transaction_id=self.target_transaction['id'],
                category_id=category_id,
                similar_transaction_ids=selected_ids,
                create_rule=self.create_rule_var.get()
            )

            self.result = {
                'action': 'applied',
                'category_id': category_id,
                'category_name': category_name,
                'selected_count': len(selected_ids) + 1,
                'rule_created': self.create_rule_var.get()
            }

            self._cleanup_and_close()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply categorization: {str(e)}",
                                 parent=self.dialog)

    def skip_categorization(self):
        """Skip categorization for now"""
        self.result = {'action': 'skipped'}
        self._cleanup_and_close()

    def cancel_dialog(self):
        """Cancel the dialog"""
        self.result = {'action': 'cancelled'}
        self._cleanup_and_close()

    def _on_dialog_close(self):
        """Handle dialog close event (X button)"""
        self.result = {'action': 'cancelled'}
        self._cleanup_and_close()

    def _cleanup_and_close(self):
        """Cleanup singleton references and close dialog"""
        try:
            # Reset class-level singleton references
            CategorizationSuggestionDialog._instance = None
            CategorizationSuggestionDialog._dialog = None

            # Destroy dialog
            if self.dialog and self.dialog.winfo_exists():
                self.dialog.destroy()
        except Exception as e:
            print(f"Error during dialog cleanup: {e}")

    def show(self):
        """Show the dialog and return the result"""
        try:
            # Block until dialog closes (modal behavior)
            self.dialog.wait_window()
        except Exception as e:
            print(f"Error during wait_window: {e}")
            # Ensure cleanup even if wait_window fails
            self._cleanup_and_close()

        return self.result
