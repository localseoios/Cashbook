"""
Lightweight processing dialog for showing progress during long operations.
Used for smart categorization and other background tasks.
"""
import logging
import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

logger = logging.getLogger(__name__)


class ProcessingDialog:
    """
    Lightweight modal dialog showing processing progress.
    Does not block UI thread - shows progress while work happens in background.
    """

    def __init__(self, parent, title="Processing", message="Please wait...", timeout=120):
        """
        Create processing dialog.

        Args:
            parent: Parent window
            title: Dialog title
            message: Message to display
            timeout: Auto-close timeout in seconds (default 120, 0 to disable)
        """
        self.parent = parent
        self.result = None
        self.cancelled = False
        self._timeout_id = None

        # Create minimal dialog
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.transient(parent)
        self.dialog.resizable(False, False)
        self.dialog.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.dialog.bind("<Escape>", lambda e: self._on_cancel())

        # Set size
        width, height = 400, 200
        self.dialog.geometry(f"{width}x{height}")

        # Center on parent
        self._center_on_parent(width, height)

        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=30)
        main_frame.pack(fill="both", expand=True)

        # Message
        self.message_label = ttk.Label(
            main_frame,
            text=message,
            font=("TkDefaultFont", 11),
            wraplength=400
        )
        self.message_label.pack(pady=(0, 15))

        # Progress bar
        self.progress = ttk.Progressbar(
            main_frame,
            mode='indeterminate',
            bootstyle="info"
        )
        self.progress.pack(fill="x", pady=(0, 10))
        self.progress.start(10)

        # Status label
        self.status_label = ttk.Label(
            main_frame,
            text="",
            font=("TkDefaultFont", 10),
            foreground="#333333"
        )
        self.status_label.pack()

        # Cancel button
        self.cancel_button = ttk.Button(
            main_frame,
            text="Cancel",
            command=self._on_cancel,
            bootstyle="danger-outline",
            width=10
        )
        self.cancel_button.pack(pady=(10, 0))

        # Schedule auto-close timeout
        if timeout and timeout > 0:
            self._timeout_id = self.dialog.after(
                timeout * 1000, self._on_timeout
            )

        # Set modal grab
        self.dialog.grab_set()

        # Update display
        self.dialog.update_idletasks()

    def _center_on_parent(self, width, height):
        """Center dialog on parent window"""
        try:
            self.dialog.update_idletasks()
            parent_x = self.parent.winfo_rootx()
            parent_y = self.parent.winfo_rooty()
            parent_width = self.parent.winfo_width()
            parent_height = self.parent.winfo_height()

            if parent_width > 1 and parent_height > 1:
                x = parent_x + (parent_width - width) // 2
                y = parent_y + (parent_height - height) // 2

                # Keep on screen
                screen_width = self.dialog.winfo_screenwidth()
                screen_height = self.dialog.winfo_screenheight()
                x = max(0, min(x, screen_width - width))
                y = max(0, min(y, screen_height - height))

                self.dialog.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            # Fallback to center of screen
            x = (self.dialog.winfo_screenwidth() - width) // 2
            y = (self.dialog.winfo_screenheight() - height) // 2
            self.dialog.geometry(f"{width}x{height}+{x}+{y}")

    def update_status(self, message):
        """Update status message"""
        self.status_label.config(text=message)
        self.dialog.update_idletasks()

    def _on_cancel(self):
        """Handle cancel button click or window close."""
        self.cancelled = True
        logger.info("Processing cancelled by user")
        self.close()

    def _on_timeout(self):
        """Handle auto-close after timeout expires."""
        self.cancelled = True
        logger.warning("Processing dialog timed out — auto-closing")
        try:
            if self.dialog and self.dialog.winfo_exists():
                from tkinter import messagebox
                messagebox.showwarning(
                    "Operation Timed Out",
                    "The operation took too long and was automatically cancelled.",
                    parent=self.dialog
                )
        except Exception:
            pass
        self.close()

    def close(self):
        """Close the dialog"""
        try:
            # Cancel pending timeout if any
            if self._timeout_id is not None:
                try:
                    self.dialog.after_cancel(self._timeout_id)
                except Exception:
                    pass
                self._timeout_id = None
            self.progress.stop()
            if self.dialog and self.dialog.winfo_exists():
                self.dialog.grab_release()
                self.parent.focus_set()
                self.dialog.destroy()
        except Exception as e:
            logger.error(f"Error closing processing dialog: {e}")
