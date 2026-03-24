#!/usr/bin/env python3
"""Help menu integration for the Cashbook application."""

import logging
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_dialogs import HelpDialog
from utils.help_tour import GuidedTour
from version_info import VersionInfo

logger = logging.getLogger(__name__)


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

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Escape>", lambda e: dialog.destroy())

        # Main frame
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(
            main_frame,
            text="\U0001f4da Help & Support",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 20))

        # Help options
        options = [
            ("\U0001f3af Take Guided Tour", "Start interactive tour for new users", lambda: GuidedTour(dialog.master).start_tour()),
            ("\u2328\ufe0f Keyboard Shortcuts", "View all keyboard shortcuts", HelpDialog.show_keyboard_shortcuts),
            ("\U0001f4d6 Context Help", "Press F1 anywhere for context-sensitive help", None),
            ("\U0001f4a1 Tooltips", "Hover over buttons and fields for quick help", None),
            ("\u2139\ufe0f About Cashbook", "Application information and version", HelpMenuManager.show_about)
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
