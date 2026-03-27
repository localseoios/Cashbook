#!/usr/bin/env python3
"""Interactive guided tour for the Cashbook application."""

import logging
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_content import HelpContent

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Feature mini-tours  (T024-T029)
# ---------------------------------------------------------------------------

FEATURE_TOURS = {
    "transactions": {
        "name": "Transactions Tour",
        "description": "Learn how to manage your financial transactions",
        "steps": [
            {
                "step": 1,
                "target": "transaction_group",
                "target_selector": "transaction_group",
                "title": "Transaction Toolbar",
                "content": "This group of buttons lets you add, edit, and delete transactions. Use the Add button to record income or expenses.",
                "position": "bottom",
                "highlight": True,
                "highlight_color": "blue"
            },
            {
                "step": 2,
                "target": "tree",
                "target_selector": "tree",
                "title": "Transaction List",
                "content": "All your transactions appear in this table. Click a column header to sort by that column. Double-click any row to open it for editing.",
                "position": "top",
                "highlight": True,
                "highlight_color": "purple"
            },
            {
                "step": 3,
                "target": "search_button",
                "target_selector": "search_button",
                "title": "Searching Transactions",
                "content": "Click the search icon or press Ctrl+F to open the search panel. You can filter transactions by date range, amount, category, or description.",
                "position": "bottom",
                "highlight": True,
                "highlight_color": "teal"
            },
            {
                "step": 4,
                "target": None,
                "target_selector": None,
                "title": "Adding a Transaction",
                "content": (
                    "When you click Add (or press Ctrl+N), a dialog appears with these fields:\n\n"
                    "  Date -- defaults to today\n"
                    "  Type -- Income or Expense\n"
                    "  Amount -- the transaction value\n"
                    "  Category -- how to classify it\n"
                    "  Description -- a short note\n\n"
                    "Fill in the details and click Save to record the transaction."
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 5,
                "target": None,
                "target_selector": None,
                "title": "Editing and Deleting",
                "content": (
                    "To edit: select a transaction in the list and click Edit, or double-click the row.\n\n"
                    "To delete: select one or more transactions and click Delete, or press the Delete key.\n\n"
                    "You can also right-click a transaction for a context menu with additional options."
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 6,
                "target": "summary_frame",
                "target_selector": "summary_frame",
                "title": "Financial Summary",
                "content": "The summary bar shows your total income, total expenses, and net balance. These figures update automatically when you add, edit, or delete transactions.",
                "position": "top",
                "highlight": True,
                "highlight_color": "green"
            },
        ]
    },
    "reports": {
        "name": "Reports Tour",
        "description": "Learn how to generate and analyze financial reports",
        "steps": [
            {
                "step": 1,
                "target": "analysis_group",
                "target_selector": "analysis_group",
                "title": "Reports and Analysis",
                "content": "Click the Reports button to access all available financial reports. You can generate income/expense summaries, category breakdowns, and trend analyses.",
                "position": "bottom",
                "highlight": True,
                "highlight_color": "red"
            },
            {
                "step": 2,
                "target": None,
                "target_selector": None,
                "title": "Report Types",
                "content": (
                    "Cashbook offers several report types:\n\n"
                    "  Income vs Expense -- compare earnings and spending\n"
                    "  Category Breakdown -- see where money goes\n"
                    "  Monthly Trends -- track changes over time\n"
                    "  Account Summary -- balances across accounts\n"
                    "  Cash Flow -- money in and out over a period"
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 3,
                "target": None,
                "target_selector": None,
                "title": "Date Range Selection",
                "content": "Each report lets you choose a date range. Use the preset options (This Month, Last Quarter, This Year) or pick custom start and end dates.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 4,
                "target": None,
                "target_selector": None,
                "title": "Charts and Visualizations",
                "content": "Reports include charts such as bar graphs, pie charts, and line charts. Use Ctrl+G to toggle between chart and table views where available.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 5,
                "target": None,
                "target_selector": None,
                "title": "Exporting Reports",
                "content": (
                    "You can export any report for sharing or archival:\n\n"
                    "  Ctrl+E -- export to CSV or Excel\n"
                    "  Ctrl+Shift+E -- export as PDF\n"
                    "  Ctrl+P -- print the current report\n\n"
                    "Exported files include the date range and report title in the filename."
                ),
                "position": "center",
                "highlight": False
            },
        ]
    },
    "import_export": {
        "name": "Import/Export Tour",
        "description": "Learn how to import bank statements and export your data",
        "steps": [
            {
                "step": 1,
                "target": "import_export_group",
                "target_selector": "import_export_group",
                "title": "Import and Export Tools",
                "content": "This toolbar group gives you access to importing bank statements and exporting your Cashbook data in various formats.",
                "position": "bottom",
                "highlight": True,
                "highlight_color": "brown"
            },
            {
                "step": 2,
                "target": None,
                "target_selector": None,
                "title": "Importing Bank Statements",
                "content": (
                    "Click Import Tx to bring in transactions from your bank. Supported formats include:\n\n"
                    "  CSV -- comma-separated values (most banks)\n"
                    "  OFX/QFX -- Open Financial Exchange\n"
                    "  Excel -- .xlsx spreadsheets\n\n"
                    "The import wizard helps you map columns from your file to Cashbook fields."
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 3,
                "target": None,
                "target_selector": None,
                "title": "Column Mapping",
                "content": "During import, you will see a preview of your data. Map each column (Date, Amount, Description) to the correct Cashbook field. The app remembers your mappings for future imports from the same bank.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 4,
                "target": None,
                "target_selector": None,
                "title": "Duplicate Detection",
                "content": "The import process checks for duplicate transactions based on date, amount, and description. You can choose to skip, overwrite, or import duplicates as new entries.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 5,
                "target": None,
                "target_selector": None,
                "title": "Exporting Data",
                "content": (
                    "Use Ctrl+E or the Export button to save your data:\n\n"
                    "  CSV -- for spreadsheet applications\n"
                    "  Excel -- formatted .xlsx with headers\n"
                    "  PDF -- printable reports\n\n"
                    "You can export all transactions or only the currently filtered set."
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 6,
                "target": None,
                "target_selector": None,
                "title": "Cloud Backup",
                "content": "Cashbook supports cloud backup to Dropbox, Google Drive, OneDrive, and AWS S3. Configure your cloud provider in Settings to enable automatic or manual backups.",
                "position": "center",
                "highlight": False
            },
        ]
    },
    "invoices": {
        "name": "Invoices Tour",
        "description": "Learn how to create and manage invoices",
        "steps": [
            {
                "step": 1,
                "target": None,
                "target_selector": None,
                "title": "Invoice Management",
                "content": "Cashbook includes a built-in invoicing system. You can create professional invoices, track payments, and send reminders to clients.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 2,
                "target": None,
                "target_selector": None,
                "title": "Creating an Invoice",
                "content": (
                    "To create an invoice:\n\n"
                    "  1. Navigate to the Invoices section\n"
                    "  2. Click New Invoice\n"
                    "  3. Fill in client details and line items\n"
                    "  4. Set payment terms and due date\n"
                    "  5. Save or send directly via email"
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 3,
                "target": None,
                "target_selector": None,
                "title": "Invoice Templates",
                "content": "Customize your invoice appearance with templates. Add your company logo, choose colors, and set default payment terms. Templates are reusable across all invoices.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 4,
                "target": None,
                "target_selector": None,
                "title": "Tracking Payments",
                "content": "Each invoice tracks its payment status: Draft, Sent, Viewed, Paid, or Overdue. When a client pays, mark the invoice as paid to update your transaction records automatically.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 5,
                "target": None,
                "target_selector": None,
                "title": "Sending and Reminders",
                "content": "Send invoices directly by email from within Cashbook. Configure email settings in the Settings section. You can also schedule automatic payment reminders for overdue invoices.",
                "position": "center",
                "highlight": False
            },
        ]
    },
    "settings": {
        "name": "Settings Tour",
        "description": "Learn how to configure Cashbook to suit your needs",
        "steps": [
            {
                "step": 1,
                "target": None,
                "target_selector": None,
                "title": "Application Settings",
                "content": "The Settings section lets you customize Cashbook for your workflow. Access it from the navigation bar or the toolbar.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 2,
                "target": None,
                "target_selector": None,
                "title": "General Preferences",
                "content": (
                    "General settings include:\n\n"
                    "  Default currency and date format\n"
                    "  Application theme (light or dark)\n"
                    "  Startup behavior and default view\n"
                    "  Number formatting and decimal places"
                ),
                "position": "center",
                "highlight": False
            },
            {
                "step": 3,
                "target": None,
                "target_selector": None,
                "title": "Account Setup",
                "content": "Create and manage your financial accounts (bank accounts, cash, credit cards). Each account has its own opening balance, currency, and transaction history.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 4,
                "target": None,
                "target_selector": None,
                "title": "Category Management",
                "content": "Organize your transactions with categories. Create custom categories, set colors for visual identification, and define default categories for recurring transaction types.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 5,
                "target": None,
                "target_selector": None,
                "title": "Email Configuration",
                "content": "Set up your email provider to send invoices and reports directly from Cashbook. Supports SMTP configuration with SSL/TLS encryption for secure delivery.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 6,
                "target": None,
                "target_selector": None,
                "title": "Cloud and Backup",
                "content": "Configure automatic backups to keep your data safe. Choose a cloud provider (Dropbox, Google Drive, OneDrive, or AWS S3) and set backup frequency.",
                "position": "center",
                "highlight": False
            },
            {
                "step": 7,
                "target": None,
                "target_selector": None,
                "title": "Multi-Currency",
                "content": "Enable multi-currency support to track transactions in different currencies. Set exchange rates manually or configure automatic rate updates from online sources.",
                "position": "center",
                "highlight": False
            },
        ]
    },
}


class GuidedTour:
    """Interactive guided tour for new users with visual highlighting"""

    def __init__(self, parent_window):
        self.parent = parent_window
        self.current_step = 0
        self.tour_window = None
        self.overlay = None
        self.highlight_frame = None
        self.is_active = False
        self._tour_steps = None  # custom steps for feature tours

    def start_tour(self):
        """Start the guided tour"""
        if self.is_active:
            return

        self.is_active = True
        self.current_step = 0
        self._tour_steps = None  # use default GUIDED_TOUR
        self.show_step()

    def start_feature_tour(self, feature_id):
        """Start a feature-specific mini-tour.

        Parameters
        ----------
        feature_id : str
            Key into the FEATURE_TOURS dict (e.g. "transactions", "reports").
        """
        if self.is_active:
            return

        tour_def = FEATURE_TOURS.get(feature_id)
        if not tour_def:
            messagebox.showwarning(
                "Tour Not Found",
                f"No tour found for '{feature_id}'."
            )
            return

        self.is_active = True
        self.current_step = 0
        self._tour_steps = tour_def["steps"]
        self.show_step()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_steps(self):
        """Return the active step list."""
        if self._tour_steps is not None:
            return self._tour_steps
        return HelpContent.GUIDED_TOUR

    def show_step(self):
        """Show current tour step"""
        steps = self._get_steps()
        if self.current_step >= len(steps):
            self.end_tour()
            return

        step = steps[self.current_step]

        # Create tour window
        if self.tour_window:
            self.tour_window.destroy()

        # Enhanced tour window with dynamic sizing
        window_width = 450 if step.get('special_display') else 420
        window_height = 450 if step.get('special_display') else 350

        self.tour_window = tk.Toplevel(self.parent)
        self.tour_window.title(f"Guided Tour - Step {step.get('step', self.current_step + 1)} of {len(steps)}")
        self.tour_window.geometry(f"{window_width}x{window_height}")
        self.tour_window.resizable(False, False)
        self.tour_window.attributes('-topmost', True)
        self.tour_window.protocol("WM_DELETE_WINDOW", self.end_tour)
        self.tour_window.bind("<Escape>", lambda e: self.end_tour())

        # Position based on step
        self.position_tour_window(step.get('position', 'center'))

        # Main frame
        main_frame = ttk.Frame(self.tour_window, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Step indicator
        step_label = ttk.Label(
            main_frame,
            text=f"Step {step.get('step', self.current_step + 1)} of {len(steps)}",
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9),
            foreground="gray"
        )
        step_label.pack(anchor="w", pady=(0, 10))

        # Title
        title_label = ttk.Label(
            main_frame,
            text=step['title'],
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 14, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 15))

        # Content
        content_label = ttk.Label(
            main_frame,
            text=step['content'],
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 10),
            wraplength=window_width - 60,
            justify="left"
        )
        content_label.pack(anchor="w", pady=(0, 15))

        # Action hint if available
        if step.get('action_hint'):
            hint_frame = ttk.Frame(main_frame)
            hint_frame.pack(fill="x", pady=(0, 10))

            hint_label = ttk.Label(
                hint_frame,
                text=f"Tip: {step['action_hint']}",
                font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9, "italic"),
                foreground="blue",
                wraplength=window_width - 60
            )
            hint_label.pack(anchor="w")

        # Fallback instruction for non-highlightable elements
        if step.get('fallback_instruction'):
            fallback_frame = ttk.Frame(main_frame)
            fallback_frame.pack(fill="x", pady=(0, 10))

            fallback_label = ttk.Label(
                fallback_frame,
                text=f"Look: {step['fallback_instruction']}",
                font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9),
                foreground="orange",
                wraplength=window_width - 60
            )
            fallback_label.pack(anchor="w")

        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", side="bottom")

        # Previous button
        if self.current_step > 0:
            prev_button = ttk.Button(
                button_frame,
                text="Previous",
                command=self.previous_step,
                bootstyle=SECONDARY
            )
            prev_button.pack(side="left")

        # Skip tour button
        skip_button = ttk.Button(
            button_frame,
            text="Skip Tour",
            command=self.end_tour,
            bootstyle=SECONDARY
        )
        skip_button.pack(side="left", padx=(10, 0))

        # Next/Finish button
        if self.current_step < len(steps) - 1:
            next_button = ttk.Button(
                button_frame,
                text="Next",
                command=self.next_step,
                bootstyle=PRIMARY
            )
            next_button.pack(side="right")
        else:
            finish_button = ttk.Button(
                button_frame,
                text="Finish Tour",
                command=self.end_tour,
                bootstyle=SUCCESS
            )
            finish_button.pack(side="right")

        # Focus and grab
        self.tour_window.transient(self.parent)
        self.tour_window.grab_set()
        self.tour_window.focus_set()

        # Highlight target element if possible
        if step.get('highlight', False):
            highlight_color = step.get('highlight_color', 'red')
            self.highlight_target(step.get('target_selector', step.get('target')), highlight_color)

    def position_tour_window(self, position: str):
        """Position the tour window based on specified position"""
        self.tour_window.update_idletasks()

        parent_x = self.parent.winfo_x()
        parent_y = self.parent.winfo_y()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()

        # Get current window size from geometry
        geometry = self.tour_window.geometry()
        window_width = int(geometry.split('x')[0])
        window_height = int(geometry.split('x')[1].split('+')[0])

        if position == "center":
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + (parent_height - window_height) // 2
        elif position == "top":
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + 50
        elif position == "bottom":
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + parent_height - window_height - 50
        elif position == "left":
            x = parent_x + 50
            y = parent_y + (parent_height - window_height) // 2
        elif position == "right":
            x = parent_x + parent_width - window_width - 50
            y = parent_y + (parent_height - window_height) // 2
        else:
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + (parent_height - window_height) // 2

        self.tour_window.geometry(f"{window_width}x{window_height}+{x}+{y}")

    def highlight_target(self, target_selector: str, color: str = "red"):
        """Highlight the target element with visual overlay"""
        try:
            # Remove previous highlight
            self.remove_highlight()

            if not target_selector:
                return

            # Find the target widget in the parent window
            target_widget = self.find_widget_by_name(self.parent, target_selector)

            if target_widget:
                try:
                    # Verify widget still exists before highlighting
                    if target_widget.winfo_exists():
                        # Create highlight overlay with specified color
                        self.create_highlight_overlay(target_widget, color)
                    else:
                        # Widget no longer exists, skip silently
                        pass
                except Exception:
                    # Widget might be destroyed, skip silently
                    pass
            else:
                # Only print debug message, don't show to user
                pass  # Silently skip missing widgets

        except Exception as e:
            # Silently handle errors to avoid disrupting tour
            pass

    def find_widget_by_name(self, parent, name):
        """Recursively find a widget by its name or attribute"""
        try:
            # Check if parent has the attribute
            if hasattr(parent, name):
                widget = getattr(parent, name)
                # Verify it's actually a widget
                if hasattr(widget, 'winfo_exists') and widget.winfo_exists():
                    return widget

            # Search through children
            try:
                for child in parent.winfo_children():
                    result = self.find_widget_by_name(child, name)
                    if result:
                        return result
            except Exception:
                pass  # Parent might not have children or be destroyed

            return None
        except Exception as e:
            # Silently handle errors to avoid tour disruption
            return None

    def create_highlight_overlay(self, target_widget, color="red"):
        """Create a visual highlight overlay around the target widget with specified color"""
        try:
            # Get widget position and size
            target_widget.update_idletasks()
            x = target_widget.winfo_rootx()
            y = target_widget.winfo_rooty()
            width = target_widget.winfo_width()
            height = target_widget.winfo_height()

            # Color mapping for different highlight colors
            color_map = {
                "red": "#FF4444",
                "blue": "#4444FF",
                "green": "#44FF44",
                "orange": "#FF8844",
                "purple": "#8844FF",
                "teal": "#44FFFF",
                "indigo": "#4488FF",
                "brown": "#AA6644",
                "navy": "#224488",
                "gray": "#888888"
            }

            highlight_color = color_map.get(color, "#FF4444")

            # Create highlight frame with animated border
            self.highlight_frame = tk.Toplevel(self.parent)
            self.highlight_frame.title("")
            self.highlight_frame.overrideredirect(True)
            self.highlight_frame.attributes('-topmost', True)
            self.highlight_frame.configure(bg=highlight_color)

            # Position highlight frame around target with thicker border
            border_width = 4
            self.highlight_frame.geometry(f"{width + 2*border_width}x{height + 2*border_width}+{x-border_width}+{y-border_width}")

            # Create inner area that matches parent background
            try:
                parent_bg = self.parent.cget('bg')
            except Exception:
                parent_bg = '#f0f0f0'

            inner_frame = tk.Frame(
                self.highlight_frame,
                bg=parent_bg,
                width=width,
                height=height
            )
            inner_frame.place(x=border_width, y=border_width)

            # Make it semi-transparent and add pulsing effect
            try:
                self.highlight_frame.attributes('-alpha', 0.9)
                self.start_highlight_animation()
            except Exception:
                pass

        except Exception as e:
            logger.error(f"Error creating highlight overlay: {e}")

    def start_highlight_animation(self):
        """Add a subtle pulsing animation to the highlight"""
        if self.highlight_frame:
            try:
                # Simple pulsing effect by changing alpha
                def pulse():
                    if self.highlight_frame and self.highlight_frame.winfo_exists():
                        try:
                            current_alpha = self.highlight_frame.attributes('-alpha')
                            new_alpha = 0.7 if current_alpha > 0.8 else 0.9
                            self.highlight_frame.attributes('-alpha', new_alpha)
                            self.highlight_frame.after(800, pulse)
                        except Exception:
                            pass

                pulse()
            except Exception:
                pass

    def remove_highlight(self):
        """Remove the current highlight overlay"""
        if self.highlight_frame:
            try:
                self.highlight_frame.destroy()
            except Exception:
                pass
            self.highlight_frame = None

    def next_step(self):
        """Go to next tour step"""
        self.current_step += 1
        self.show_step()

    def previous_step(self):
        """Go to previous tour step"""
        if self.current_step > 0:
            self.current_step -= 1
            self.show_step()

    def end_tour(self):
        """End the guided tour"""
        self.is_active = False

        # Clean up tour window
        if self.tour_window:
            self.parent.focus_set()
            self.tour_window.destroy()
            self.tour_window = None

        # Clean up highlight
        self.remove_highlight()

        # Show completion message
        if self._tour_steps is not None:
            # Feature tour completion
            messagebox.showinfo(
                "Tour Complete",
                "You have completed this feature tour.\n\n"
                "You can access help anytime by:\n"
                "  - Pressing F1 for context-sensitive help\n"
                "  - Clicking help icons throughout the app\n"
                "  - Using the Help menu for more tours"
            )
        else:
            # Main guided tour completion
            messagebox.showinfo(
                "Tour Complete",
                "Welcome to Cashbook!\n\n"
                "You have completed the guided tour. You can access help anytime by:\n"
                "  - Pressing F1 for context-sensitive help\n"
                "  - Clicking help icons throughout the app\n"
                "  - Using the Help menu for keyboard shortcuts\n\n"
                "Happy bookkeeping!"
            )

        self._tour_steps = None
