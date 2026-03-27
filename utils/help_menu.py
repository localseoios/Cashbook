#!/usr/bin/env python3
"""Help menu integration for the Cashbook application."""

import logging
import os
import platform
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_dialogs import HelpCenter, HelpDialog
from utils.help_tour import GuidedTour, FEATURE_TOURS
from version_info import (
    APP_TITLE,
    APP_DESCRIPTION,
    COPYRIGHT_NOTICE,
    LICENSE_NOTICE,
    SUPPORT_EMAIL,
    WEBSITE,
    FEATURES,
    VersionInfo,
)

logger = logging.getLogger(__name__)


class HelpMenuManager:
    """Manages help menu and global help functions"""

    # ------------------------------------------------------------------
    # About dialog  (T048)
    # ------------------------------------------------------------------

    @staticmethod
    def show_about(parent=None):
        """Show about dialog with Copy System Info button."""
        dialog = tk.Toplevel(parent)
        dialog.title("About Cashbook")
        dialog.geometry("480x520")
        dialog.resizable(False, False)

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() - 480) // 2
        y = (dialog.winfo_screenheight() - 520) // 2
        dialog.geometry(f"480x520+{x}+{y}")

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Escape>", lambda e: dialog.destroy())

        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Application title
        ttk.Label(
            main_frame,
            text=APP_TITLE,
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 16, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        # Version and build
        ttk.Label(
            main_frame,
            text=f"Version {VersionInfo.get_version_string()}  (Build {VersionInfo.get_full_version_string()})",
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 10),
            foreground="gray",
        ).pack(anchor="w", pady=(0, 12))

        # Description
        ttk.Label(
            main_frame,
            text=APP_DESCRIPTION,
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 10),
            wraplength=440,
            justify="left",
        ).pack(anchor="w", pady=(0, 12))

        # Key features
        ttk.Label(
            main_frame,
            text="Key Features:",
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 10, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        features_text = "\n".join(f"  - {f}" for f in FEATURES[:6])
        ttk.Label(
            main_frame,
            text=features_text,
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9),
            justify="left",
        ).pack(anchor="w", pady=(0, 12))

        # Copyright
        ttk.Label(
            main_frame,
            text=COPYRIGHT_NOTICE,
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9),
            foreground="gray",
        ).pack(anchor="w", pady=(0, 2))

        ttk.Label(
            main_frame,
            text=f"Contact: {SUPPORT_EMAIL}  |  {WEBSITE}",
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9),
            foreground="gray",
        ).pack(anchor="w", pady=(0, 16))

        # Separator
        ttk.Separator(main_frame).pack(fill="x", pady=(0, 12))

        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x")

        def _copy_system_info():
            info_lines = [
                f"Application: {APP_TITLE}",
                f"Version: {VersionInfo.get_full_version_string()}",
                f"OS: {platform.system()} {platform.release()} ({platform.machine()})",
                f"Python: {sys.version.split()[0]}",
                f"Tcl/Tk: {tk.TclVersion}",
                f"Working Directory: {os.getcwd()}",
                f"Executable: {sys.executable}",
            ]
            text = "\n".join(info_lines)
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
            messagebox.showinfo(
                "Copied",
                "System information has been copied to the clipboard.",
                parent=dialog,
            )

        ttk.Button(
            btn_frame,
            text="Copy System Info",
            command=_copy_system_info,
            bootstyle=INFO,
            width=18,
        ).pack(side="left")

        ttk.Button(
            btn_frame,
            text="Close",
            command=dialog.destroy,
            bootstyle=SECONDARY,
            width=10,
        ).pack(side="right")

        dialog.transient(parent)
        dialog.grab_set()
        dialog.focus_set()

    # ------------------------------------------------------------------
    # Help menu  (T048)
    # ------------------------------------------------------------------

    @staticmethod
    def show_help_menu(parent=None):
        """Show main help menu with full navigation."""
        dialog = tk.Toplevel(parent)
        dialog.title("Help and Support")
        dialog.geometry("520x560")
        dialog.resizable(False, False)

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() - 520) // 2
        y = (dialog.winfo_screenheight() - 560) // 2
        dialog.geometry(f"520x560+{x}+{y}")

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Escape>", lambda e: dialog.destroy())

        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Title
        ttk.Label(
            main_frame,
            text="Help and Support",
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 16, "bold"),
        ).pack(anchor="w", pady=(0, 20))

        # --- Helper to create a row ---
        def _menu_row(parent_frame, label, description, command):
            row = ttk.Frame(parent_frame)
            row.pack(fill="x", pady=6)

            btn = ttk.Button(
                row,
                text=label,
                command=lambda: [command(), dialog.destroy()] if command else None,
                bootstyle=INFO,
                width=25,
            )
            btn.pack(side="left")

            ttk.Label(
                row,
                text=description,
                font=(tkfont.nametofont("TkDefaultFont").actual("family"), 9),
                foreground="gray",
            ).pack(side="left", padx=(10, 0))

        # --- Primary items ---
        _menu_row(
            main_frame,
            "Help Center",
            "Browse help articles and documentation",
            lambda: HelpCenter.show(),
        )

        _menu_row(
            main_frame,
            "Getting Started",
            "First-time setup and orientation",
            lambda: HelpCenter.show(context_id="getting_started"),
        )

        _menu_row(
            main_frame,
            "FAQ",
            "Frequently asked questions",
            lambda: HelpCenter.show(context_id="faq"),
        )

        # Separator
        ttk.Separator(main_frame).pack(fill="x", pady=12)

        # --- Feature Tours submenu ---
        ttk.Label(
            main_frame,
            text="Feature Tours",
            font=(tkfont.nametofont("TkDefaultFont").actual("family"), 11, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        tour_parent = dialog.master if dialog.master else dialog

        for feature_id, tour_def in FEATURE_TOURS.items():
            _menu_row(
                main_frame,
                tour_def["name"],
                tour_def["description"],
                lambda fid=feature_id: GuidedTour(tour_parent).start_feature_tour(fid),
            )

        # Separator
        ttk.Separator(main_frame).pack(fill="x", pady=12)

        # --- Secondary items ---
        _menu_row(
            main_frame,
            "Keyboard Shortcuts",
            "Ctrl+/ to view all shortcuts",
            lambda: HelpDialog.show_keyboard_shortcuts(),
        )

        _menu_row(
            main_frame,
            "About Cashbook",
            "Version, license, and system info",
            lambda: HelpMenuManager.show_about(parent=tour_parent),
        )

        # Close button
        ttk.Button(
            main_frame,
            text="Close",
            command=dialog.destroy,
            bootstyle=SECONDARY,
            width=10,
        ).pack(pady=(20, 0), anchor="e")

        dialog.transient(parent)
        dialog.grab_set()
        dialog.focus_set()
