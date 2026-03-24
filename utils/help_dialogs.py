#!/usr/bin/env python3
"""Help dialog windows and popups for the Cashbook application."""

import logging
import tkinter as tk
from typing import Dict

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_content import HelpContent

logger = logging.getLogger(__name__)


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
        dialog.bind("<Escape>", lambda e: on_close())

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
            text=f"\U0001f4da {help_content['title']}",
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
                    text=f"\u2328\ufe0f {shortcut}",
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
        dialog.bind("<Escape>", lambda e: on_close())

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
            text="\u2328\ufe0f Keyboard Shortcuts Reference",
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
