#!/usr/bin/env python3
"""
Comprehensive Help System for Cashbook Application
Provides context-sensitive help, tooltips, guided tours, and keyboard shortcuts
"""

import logging
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk

logger = logging.getLogger(__name__)
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip
import json
import os
from typing import Dict, List, Optional, Callable
from PIL import Image, ImageTk
from version_info import VersionInfo


class HelpContent:
    """Central repository for all help content"""
    
    # Keyboard shortcuts
    KEYBOARD_SHORTCUTS = {
        "General": {
            "Ctrl+N": "Create new transaction",
            "Ctrl+S": "Save current changes",
            "Ctrl+F": "Search/Filter transactions",
            "Ctrl+E": "Export data",
            "Ctrl+I": "Import data",
            "F1": "Show help",
            "F5": "Refresh data",
            "Escape": "Close current dialog"
        },
        "Navigation": {
            "Ctrl+1": "Go to Dashboard",
            "Ctrl+2": "Go to Transactions",
            "Ctrl+3": "Go to Accounts",
            "Ctrl+4": "Go to Categories",
            "Ctrl+5": "Go to Reports",
            "Ctrl+6": "Go to Import/Export",
            "Ctrl+Tab": "Switch between tabs",
            "Alt+F4": "Exit application"
        },
        "Transaction Management": {
            "Ctrl+A": "Add new transaction",
            "Ctrl+D": "Delete selected transaction",
            "Ctrl+U": "Edit selected transaction",
            "Ctrl+R": "Reconcile transaction",
            "Ctrl+Shift+S": "Split transaction",
            "Enter": "Confirm transaction entry",
            "Delete": "Delete selected item"
        }
    }
    
    # Context-sensitive help content
    CONTEXT_HELP = {
        "dashboard": {
            "title": "Dashboard Overview",
            "content": """
The Dashboard provides a comprehensive overview of your financial status:

📊 **Summary Cards**: Quick view of total income, expenses, and balance
📈 **Charts**: Visual representation of your financial data
📋 **Recent Transactions**: Latest transaction activity
🎯 **Quick Actions**: Fast access to common operations

**Tips:**
• Use the date range selector to view different periods
• Click on chart segments for detailed breakdowns
• Recent transactions are clickable for quick editing
            """,
            "shortcuts": ["F5: Refresh data", "Ctrl+1: Return to dashboard"]
        },
        "transactions": {
            "title": "Transaction Management",
            "content": """
Manage all your financial transactions in one place:

➕ **Add Transactions**: Record income, expenses, and transfers
✏️ **Edit Transactions**: Modify existing transaction details
🔍 **Search & Filter**: Find specific transactions quickly
📊 **Categories**: Organize transactions by type
💰 **Accounts**: Track money across different accounts

**Transaction Types:**
• Income: Money coming in (salary, sales, etc.)
• Expense: Money going out (bills, purchases, etc.)
• Transfer: Moving money between accounts

**Tips:**
• Use categories to organize your spending
• Add notes for better record keeping
• Reconcile regularly with bank statements
            """,
            "shortcuts": ["Ctrl+A: Add transaction", "Ctrl+F: Search", "Ctrl+D: Delete"]
        },
        "accounts": {
            "title": "Account Management",
            "content": """
Track your money across different accounts:

🏦 **Bank Accounts**: Checking, savings, credit cards
💼 **Business Accounts**: Separate business finances
💰 **Cash Accounts**: Track cash transactions
📈 **Investment Accounts**: Monitor investments

**Account Types:**
• Asset: Things you own (bank accounts, cash)
• Liability: Things you owe (credit cards, loans)
• Equity: Your net worth
• Income: Money sources
• Expense: Money destinations

**Tips:**
• Set up all your real accounts for complete tracking
• Use opening balances to start with current amounts
• Regular reconciliation keeps accounts accurate
            """,
            "shortcuts": ["Ctrl+N: New account", "Ctrl+E: Edit account"]
        },
        "categories": {
            "title": "Category Management",
            "content": """
Organize your transactions with categories:

🏠 **Expense Categories**: Housing, food, transportation, entertainment
💼 **Income Categories**: Salary, business income, investments
🔄 **Transfer Categories**: Moving money between accounts

**Best Practices:**
• Keep categories simple and consistent
• Use subcategories for detailed tracking
• Review and adjust categories regularly
• Merge similar categories to avoid confusion

**Tips:**
• Start with basic categories and expand as needed
• Use descriptive names that make sense to you
• Consider your reporting needs when creating categories
            """,
            "shortcuts": ["Ctrl+N: New category", "Ctrl+E: Edit category"]
        },
        "reports": {
            "title": "Financial Reports",
            "content": """
Generate insights from your financial data:

📊 **Income Statement**: Revenue and expenses over time
📈 **Balance Sheet**: Assets, liabilities, and equity
💰 **Cash Flow**: Money in and out by period
📋 **Category Reports**: Spending by category
📅 **Period Comparisons**: Compare different time periods

**Report Types:**
• Summary Reports: High-level overviews
• Detailed Reports: Transaction-level data
• Trend Reports: Changes over time
• Comparison Reports: Side-by-side analysis

**Tips:**
• Use date ranges to focus on specific periods
• Export reports for external analysis
• Schedule regular report reviews
• Customize reports for your needs
            """,
            "shortcuts": ["Ctrl+R: Generate report", "Ctrl+E: Export report"]
        },
        "import_export": {
            "title": "Import & Export",
            "content": """
Move data in and out of Cashbook:

📥 **Import Options:**
• Bank statements (CSV, QIF)
• Transaction files
• Company data from other users

📤 **Export Options:**
• Financial reports (PDF, Excel)
• Transaction data (CSV)
• Complete company data for sharing

☁️ **Cloud Integration:**
• Upload to Dropbox, Google Drive, OneDrive, AWS S3
• Share with collaborators via secure links
• Automatic backups to cloud storage

**Tips:**
• Map CSV columns correctly during import
• Review imported data before saving
• Use cloud sharing for collaboration
• Regular exports serve as backups
            """,
            "shortcuts": ["Ctrl+I: Import data", "Ctrl+E: Export data", "Ctrl+U: Cloud upload"]
        },
        "cloud_sharing": {
            "title": "Cloud Sharing & Collaboration",
            "content": """
Share your financial data securely:

☁️ **Cloud Providers:**
• Dropbox: Simple file sharing
• Google Drive: Integrated with Google Workspace
• OneDrive: Microsoft ecosystem integration
• AWS S3: Enterprise-grade storage

🔗 **Share Features:**
• Time-limited share links (1-365 days)
• Password protection options
• Download tracking and analytics
• Access revocation capabilities

🔒 **Security:**
• All uploads are encrypted
• Admin-controlled cloud settings
• No user API keys required
• Secure credential management

**Collaboration Workflow:**
1. Export company data
2. Upload to cloud storage
3. Share secure link with collaborators
4. Recipients download and import data
            """,
            "shortcuts": ["Ctrl+S: Share data", "Ctrl+U: Upload to cloud"]
        }
    }
    
    # Comprehensive guided tour steps with enhanced targeting and visual guidance
    GUIDED_TOUR = [
        {
            "step": 1,
            "target": "main_frame",
            "target_selector": "main_frame",
            "title": "Welcome to Cashbook!",
            "content": "🎉 Welcome to your financial management center! This is your main workspace where you'll manage all your finances.",
            "position": "center",
            "highlight": True,
            "highlight_color": "blue"
        },
        {
            "step": 2,
            "target": "toolbar_frame",
            "target_selector": "toolbar_frame",
            "title": "Main Navigation Toolbar",
            "content": "📊 This is your command center! The toolbar contains all major features organized into logical groups for easy access.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "green"
        },
        {
            "step": 3,
            "target": "transaction_group",
            "target_selector": "transaction_group",
            "title": "Transaction Management",
            "content": "💰 Manage your money here! Click 'Add' to create new transactions, 'Edit' to modify existing ones, and 'Delete' to remove entries.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "orange",
            "action_hint": "Try clicking the 'Add' button to create your first transaction!"
        },
        {
            "step": 4,
            "target": "tree",
            "target_selector": "tree",
            "title": "Transaction List",
            "content": "📋 This table shows all your transactions. You can sort by clicking column headers, and double-click any row to edit it.",
            "position": "top",
            "highlight": True,
            "highlight_color": "purple",
            "action_hint": "Double-click any transaction row to edit it quickly!"
        },
        {
            "step": 5,
            "target": "search_button",
            "target_selector": "search_button",
            "title": "Search & Filter",
            "content": "🔍 Find transactions quickly! Click the search icon to open the search panel and filter your transactions.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "teal",
            "action_hint": "Click the search icon or press Ctrl+F to search!"
        },
        {
            "step": 6,
            "target": "navigation_group",
            "target_selector": "navigation_group",
            "title": "Navigation Hub",
            "content": "🧭 Navigate between sections: Dashboard for overview, Accounts for bank accounts, Categories for organization, and Reports for analysis.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "indigo"
        },
        {
            "step": 7,
            "target": "summary_frame",
            "target_selector": "summary_frame",
            "title": "Financial Summary",
            "content": "📈 Your financial overview at a glance! See total income, expenses, and current balance updated in real-time.",
            "position": "top",
            "highlight": True,
            "highlight_color": "green"
        },
        {
            "step": 8,
            "target": "analysis_group",
            "target_selector": "analysis_group",
            "title": "Reports & Analysis",
            "content": "📊 Generate powerful reports! Create detailed financial reports and view charts to understand your spending patterns.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "red",
            "action_hint": "Click 'Reports' to see your financial trends!"
        },
        {
            "step": 9,
            "target": "import_export_group",
            "target_selector": "import_export_group",
            "title": "Import & Export Data",
            "content": "📁 Connect with your bank! Import bank statements, share data with others, and backup to the cloud.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "brown",
            "action_hint": "Click 'Import Tx' to import bank statements!"
        },
        {
            "step": 10,
            "target": "help_group",
            "target_selector": "help_group",
            "title": "Help & Support",
            "content": "❓ Need help? Access context-sensitive help, keyboard shortcuts, and take this tour again anytime!",
            "position": "left",
            "highlight": True,
            "highlight_color": "navy",
            "action_hint": "Press F1 anywhere for context help!"
        },
        {
            "step": 11,
            "target": "status_bar",
            "target_selector": "status_bar",
            "title": "Status Information",
            "content": "ℹ️ Stay informed! The status bar shows current operations, tips, and application status.",
            "position": "top",
            "highlight": True,
            "highlight_color": "gray",
            "fallback_instruction": "Look at the bottom of the window for the status bar"
        },
        {
            "step": 12,
            "target": None,
            "target_selector": None,
            "title": "Keyboard Shortcuts",
            "content": "⌨️ Work faster with shortcuts!\n\n🔥 Essential shortcuts:\n• Ctrl+N: New transaction\n• Ctrl+F: Search\n• Ctrl+S: Save\n• F1: Help\n• F5: Refresh\n\n💡 Press F1 anytime for context help!",
            "position": "center",
            "highlight": False,
            "special_display": True,
            "action_hint": "Try pressing Ctrl+N to add a new transaction!"
        },
        {
            "step": 13,
            "target": None,
            "target_selector": None,
            "title": "Tour Complete!",
            "content": "🎊 Congratulations! You've completed the Cashbook tour.\n\n✨ You're now ready to:\n• Add your first transaction\n• Set up your accounts\n• Import bank data\n• Generate reports\n\n🚀 Start by clicking 'Add' to create your first transaction!",
            "position": "center",
            "highlight": False,
            "special_display": True,
            "completion": True
        }
    ]


class HelpTooltipManager:
    """Manages tooltips throughout the application"""
    
    def __init__(self):
        self.help_icon = None
        self.tooltips = {}
        self.load_help_icon()
    
    def load_help_icon(self):
        """Load the help icon for tooltips"""
        try:
            # Check if we have a root window before creating images
            import tkinter as tk
            if not tk._default_root:
                # No root window yet, skip icon loading
                return

            icon_path = os.path.join("resources", "Help", "icons8-help-48.png")
            if os.path.exists(icon_path):
                image = Image.open(icon_path)
                image = image.resize((16, 16), Image.Resampling.LANCZOS)
                self.help_icon = ImageTk.PhotoImage(image)
        except Exception as e:
            # Silently skip icon loading if there's an issue
            pass
    
    def add_help_tooltip(self, widget, help_text: str, context: str = None):
        """Add a help tooltip to a widget"""
        try:
            # Check if widget already has tooltip to prevent duplicates
            widget_id = id(widget)
            if widget_id in self.tooltips:
                return

            # Create enhanced tooltip with help icon
            tooltip_text = f"💡 {help_text}"
            if context:
                tooltip_text += f"\n\n🔗 Press F1 for detailed help about {context}"

            tooltip = ToolTip(
                widget,
                text=tooltip_text,
                delay=750,  # Slightly longer delay to reduce lag
                wraplength=300,
                bootstyle="info"
            )

            self.tooltips[widget_id] = tooltip

            # Add context help binding (only once)
            if context and not hasattr(widget, '_help_context_bound'):
                widget.bind("<F1>", lambda e: self.show_context_help(context))
                widget._help_context_bound = True

        except Exception as e:
            logger.error(f"Error adding tooltip: {e}")
    
    def add_button_help(self, button, help_text: str, context: str = None):
        """Add help tooltip specifically for buttons"""
        self.add_help_tooltip(button, help_text, context)
        
        # Add visual help indicator for important buttons
        if self.help_icon and hasattr(button, 'configure'):
            try:
                # Store original text
                original_text = button.cget('text')
                # Add help indicator to button text
                if not original_text.endswith(' ?'):
                    button.configure(text=f"{original_text}")
            except Exception:
                pass
    
    def show_context_help(self, context: str):
        """Show context-sensitive help dialog"""
        help_content = HelpContent.CONTEXT_HELP.get(context)
        if help_content:
            HelpDialog.show_context_help(context, help_content)
    
    def remove_tooltip(self, widget):
        """Remove tooltip from a widget"""
        widget_id = id(widget)
        if widget_id in self.tooltips:
            del self.tooltips[widget_id]


class HelpDialog:
    """Help dialog windows and popups"""

    _active_dialogs = {}  # Track active dialogs to prevent duplicates

    @staticmethod
    def show_context_help(context: str, help_content: Dict):
        """Show context-sensitive help dialog"""
        # Check if dialog for this context is already open
        if context in HelpDialog._active_dialogs:
            existing_dialog = HelpDialog._active_dialogs[context]
            if existing_dialog.winfo_exists():
                existing_dialog.lift()  # Bring to front
                existing_dialog.focus_set()
                return
            else:
                # Dialog was destroyed, remove from tracking
                del HelpDialog._active_dialogs[context]

        dialog = tk.Toplevel()
        dialog.title(f"Help - {help_content['title']}")
        dialog.geometry("600x500")
        dialog.resizable(True, True)

        # Track this dialog
        HelpDialog._active_dialogs[context] = dialog

        # Clean up when dialog is closed
        def on_close():
            if context in HelpDialog._active_dialogs:
                del HelpDialog._active_dialogs[context]
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", on_close)
        
        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (500 // 2)
        dialog.geometry(f"600x500+{x}+{y}")
        
        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text=f"📚 {help_content['title']}",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 20))
        
        # Content
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)
        
        # Scrollable text
        text_widget = tk.Text(
            content_frame,
            wrap="word",
            font=("Segoe UI", 10),
            padx=10,
            pady=10
        )
        
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Insert content
        text_widget.insert("1.0", help_content['content'])
        text_widget.configure(state="disabled")
        
        # Shortcuts section
        if 'shortcuts' in help_content:
            shortcuts_frame = ttk.Labelframe(main_frame, text="Keyboard Shortcuts", padding=10)
            shortcuts_frame.pack(fill="x", pady=(20, 0))
            
            for shortcut in help_content['shortcuts']:
                shortcut_label = ttk.Label(
                    shortcuts_frame,
                    text=f"⌨️ {shortcut}",
                    font=("Consolas", 9)
                )
                shortcut_label.pack(anchor="w", pady=2)
        
        # Close button
        close_button = ttk.Button(
            main_frame,
            text="Close",
            command=on_close,
            bootstyle=SECONDARY
        )
        close_button.pack(pady=(20, 0))
        
        # Focus and grab
        dialog.transient()
        dialog.grab_set()
        dialog.focus_set()
    
    @staticmethod
    def show_keyboard_shortcuts():
        """Show keyboard shortcuts reference"""
        # Check if shortcuts dialog is already open
        if "shortcuts" in HelpDialog._active_dialogs:
            existing_dialog = HelpDialog._active_dialogs["shortcuts"]
            if existing_dialog.winfo_exists():
                existing_dialog.lift()
                existing_dialog.focus_set()
                return
            else:
                del HelpDialog._active_dialogs["shortcuts"]

        dialog = tk.Toplevel()
        dialog.title("Keyboard Shortcuts Reference")
        dialog.geometry("700x600")
        dialog.resizable(True, True)

        # Track this dialog
        HelpDialog._active_dialogs["shortcuts"] = dialog

        # Clean up when dialog is closed
        def on_close():
            if "shortcuts" in HelpDialog._active_dialogs:
                del HelpDialog._active_dialogs["shortcuts"]
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", on_close)
        
        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (700 // 2)
        y = (dialog.winfo_screenheight() // 2) - (600 // 2)
        dialog.geometry(f"700x600+{x}+{y}")
        
        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text="⌨️ Keyboard Shortcuts Reference",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 20))
        
        # Notebook for categories
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill="both", expand=True)
        
        # Create tabs for each shortcut category
        for category, shortcuts in HelpContent.KEYBOARD_SHORTCUTS.items():
            tab_frame = ttk.Frame(notebook, padding=15)
            notebook.add(tab_frame, text=category)
            
            # Create shortcuts list
            for key, description in shortcuts.items():
                shortcut_frame = ttk.Frame(tab_frame)
                shortcut_frame.pack(fill="x", pady=5)
                
                key_label = ttk.Label(
                    shortcut_frame,
                    text=key,
                    font=("Consolas", 10, "bold"),
                    width=15,
                    anchor="w"
                )
                key_label.pack(side="left")
                
                desc_label = ttk.Label(
                    shortcut_frame,
                    text=description,
                    font=("Segoe UI", 10),
                    anchor="w"
                )
                desc_label.pack(side="left", padx=(20, 0))
        
        # Close button
        close_button = ttk.Button(
            main_frame,
            text="Close",
            command=on_close,
            bootstyle=SECONDARY
        )
        close_button.pack(pady=(20, 0))
        
        # Focus and grab
        dialog.transient()
        dialog.grab_set()
        dialog.focus_set()


class GuidedTour:
    """Interactive guided tour for new users with visual highlighting"""

    def __init__(self, parent_window):
        self.parent = parent_window
        self.current_step = 0
        self.tour_window = None
        self.overlay = None
        self.highlight_frame = None
        self.is_active = False

    def start_tour(self):
        """Start the guided tour"""
        if self.is_active:
            return

        self.is_active = True
        self.current_step = 0
        self.show_step()

    def show_step(self):
        """Show current tour step"""
        if self.current_step >= len(HelpContent.GUIDED_TOUR):
            self.end_tour()
            return

        step = HelpContent.GUIDED_TOUR[self.current_step]

        # Create tour window
        if self.tour_window:
            self.tour_window.destroy()

        # Enhanced tour window with dynamic sizing
        window_width = 450 if step.get('special_display') else 420
        window_height = 450 if step.get('special_display') else 350

        self.tour_window = tk.Toplevel(self.parent)
        self.tour_window.title(f"Guided Tour - Step {step.get('step', self.current_step + 1)} of {len(HelpContent.GUIDED_TOUR)}")
        self.tour_window.geometry(f"{window_width}x{window_height}")
        self.tour_window.resizable(False, False)
        self.tour_window.attributes('-topmost', True)

        # Position based on step
        self.position_tour_window(step.get('position', 'center'))

        # Main frame
        main_frame = ttk.Frame(self.tour_window, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Step indicator
        step_label = ttk.Label(
            main_frame,
            text=f"Step {step.get('step', self.current_step + 1)} of {len(HelpContent.GUIDED_TOUR)}",
            font=("Segoe UI", 9),
            foreground="gray"
        )
        step_label.pack(anchor="w", pady=(0, 10))

        # Title
        title_label = ttk.Label(
            main_frame,
            text=step['title'],
            font=("Segoe UI", 14, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 15))

        # Content
        content_label = ttk.Label(
            main_frame,
            text=step['content'],
            font=("Segoe UI", 10),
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
                text=f"💡 {step['action_hint']}",
                font=("Segoe UI", 9, "italic"),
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
                text=f"👀 {step['fallback_instruction']}",
                font=("Segoe UI", 9),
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
                text="← Previous",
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
        if self.current_step < len(HelpContent.GUIDED_TOUR) - 1:
            next_button = ttk.Button(
                button_frame,
                text="Next →",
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
            self.tour_window.destroy()
            self.tour_window = None

        # Clean up highlight
        self.remove_highlight()

        # Show completion message
        messagebox.showinfo(
            "Tour Complete",
            "🎉 Welcome to Cashbook!\n\n"
            "You've completed the guided tour. You can access help anytime by:\n"
            "• Pressing F1 for context-sensitive help\n"
            "• Clicking help icons throughout the app\n"
            "• Using the Help menu for keyboard shortcuts\n\n"
            "Happy bookkeeping!"
        )


class HelpMenuManager:
    """Manages help menu and global help functions"""

    @staticmethod
    def show_about():
        """Show about dialog"""
        about_text = VersionInfo.get_short_about_text()
        messagebox.showinfo("About Cashbook", about_text)

    @staticmethod
    def show_help_menu():
        """Show main help menu"""
        dialog = tk.Toplevel()
        dialog.title("Help & Support")
        dialog.geometry("500x400")
        dialog.resizable(False, False)

        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"500x400+{x}+{y}")

        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(
            main_frame,
            text="📚 Help & Support",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 20))

        # Help options
        options = [
            ("🎯 Take Guided Tour", "Start interactive tour for new users", lambda: GuidedTour(dialog.master).start_tour()),
            ("⌨️ Keyboard Shortcuts", "View all keyboard shortcuts", HelpDialog.show_keyboard_shortcuts),
            ("📖 Context Help", "Press F1 anywhere for context-sensitive help", None),
            ("💡 Tooltips", "Hover over buttons and fields for quick help", None),
            ("ℹ️ About Cashbook", "Application information and version", HelpMenuManager.show_about)
        ]

        for title, description, command in options:
            option_frame = ttk.Frame(main_frame)
            option_frame.pack(fill="x", pady=10)

            if command:
                option_button = ttk.Button(
                    option_frame,
                    text=title,
                    command=lambda cmd=command: [cmd(), dialog.destroy()] if cmd else None,
                    bootstyle=INFO,
                    width=25
                )
                option_button.pack(side="left")
            else:
                option_label = ttk.Label(
                    option_frame,
                    text=title,
                    font=("Segoe UI", 10, "bold")
                )
                option_label.pack(side="left")

            desc_label = ttk.Label(
                option_frame,
                text=description,
                font=("Segoe UI", 9),
                foreground="gray"
            )
            desc_label.pack(side="left", padx=(10, 0))

        # Close button
        close_button = ttk.Button(
            main_frame,
            text="Close",
            command=dialog.destroy,
            bootstyle=SECONDARY
        )
        close_button.pack(pady=(30, 0))

        # Focus and grab
        dialog.transient()
        dialog.grab_set()
        dialog.focus_set()


# Global help manager instance
help_manager = HelpTooltipManager()
