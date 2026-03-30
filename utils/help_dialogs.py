#!/usr/bin/env python3
"""Help dialog windows and popups for the Cashbook application."""

import logging
import re
import tkinter as tk
from typing import Dict

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_content import HelpContent

logger = logging.getLogger(__name__)


def _insert_rich_text(text_widget, content):
    """Insert content with simple markdown rendering into a tk.Text widget."""
    # Configure tags for rich text formatting
    text_widget.tag_configure("bold", font=("Segoe UI", 10, "bold"))
    text_widget.tag_configure(
        "heading",
        font=("Segoe UI", 12, "bold"),
        spacing1=8,
        spacing3=4,
    )
    text_widget.tag_configure("bullet", lmargin1=20, lmargin2=32)
    text_widget.tag_configure("numbered", lmargin1=20, lmargin2=32)
    text_widget.tag_configure(
        "code",
        font=("Consolas", 9),
        background="#f0f0f0",
        lmargin1=10,
        lmargin2=10,
    )
    text_widget.tag_configure("body", spacing1=2, spacing3=2)

    for line in content.split('\n'):
        stripped = line.strip()

        # Empty lines -> paragraph spacing
        if not stripped:
            text_widget.insert("end", "\n")
            continue

        # Bullet points: - item, * item, or bullet char
        if stripped.startswith(('- ', '\u2022 ', '* ')):
            text_widget.insert("end", "  \u2022  ", "bullet")
            _insert_inline_formatted(text_widget, stripped[2:], "bullet")
            text_widget.insert("end", "\n")

        # Numbered lists: 1. item, 10. item, etc.
        elif re.match(r'^\d+\.\s', stripped):
            match = re.match(r'^(\d+\.)\s+(.*)', stripped)
            num_prefix = match.group(1) if match else stripped[:2]
            num_text = match.group(2) if match else stripped[3:]
            text_widget.insert("end", f"  {num_prefix} ", "numbered")
            _insert_inline_formatted(text_widget, num_text, "numbered")
            text_widget.insert("end", "\n")

        # Bold-only lines like **Heading**
        elif stripped.startswith('**') and stripped.endswith('**') and ':**' not in stripped:
            clean = stripped.strip('*').strip(':')
            text_widget.insert("end", clean + "\n", "heading")

        # Heading with trailing text: **Title:** rest of text
        elif stripped.startswith('**') and ':**' in stripped:
            parts = stripped.split(':**', 1)
            heading = parts[0].strip('*')
            text_widget.insert("end", heading + ": ", "heading")
            if len(parts) > 1 and parts[1].strip():
                _insert_inline_formatted(text_widget, parts[1].strip(), "body")
            text_widget.insert("end", "\n")

        # Regular body text
        else:
            _insert_inline_formatted(text_widget, stripped, "body")
            text_widget.insert("end", "\n")


def _insert_inline_formatted(text_widget, text, base_tag):
    """Insert text with inline **bold** formatting."""
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            text_widget.insert("end", part[2:-2], ("bold", base_tag))
        else:
            text_widget.insert("end", part, base_tag)


class HelpDialog:
    """Help dialog windows and popups"""

    _active_dialogs = {}  # Track active dialogs to prevent duplicates

    @staticmethod
    def show_context_help(context: str, help_content: Dict):
        """Show context-sensitive help dialog with rich text rendering."""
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
            text=help_content['title'],
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 20))

        # Content
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill="both", expand=True)

        # Scrollable text with subtle background and generous padding
        text_widget = tk.Text(
            content_frame,
            wrap="word",
            font=("Segoe UI", 10),
            padx=16,
            pady=14,
            background="#fafafa",
            relief="flat",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground="#e0e0e0",
            highlightcolor="#e0e0e0",
            cursor="arrow",
        )

        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Insert content with rich text rendering
        _insert_rich_text(text_widget, help_content['content'])
        text_widget.configure(state="disabled")

        # Shortcuts section
        if 'shortcuts' in help_content:
            shortcuts_frame = ttk.Labelframe(main_frame, text="Keyboard Shortcuts", padding=10)
            shortcuts_frame.pack(fill="x", pady=(20, 0))

            for shortcut in help_content['shortcuts']:
                shortcut_label = ttk.Label(
                    shortcuts_frame,
                    text=shortcut,
                    font=("Consolas", 9)
                )
                shortcut_label.pack(anchor="w", pady=2)

        # Close button - wider and more prominent
        close_button = ttk.Button(
            main_frame,
            text="Close",
            command=on_close,
            bootstyle=SECONDARY,
            width=16,
        )
        close_button.pack(pady=(20, 0))

        # Focus and grab
        dialog.transient()
        dialog.grab_set()
        close_button.focus_set()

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
            text="Keyboard Shortcuts Reference",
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


class HelpCenter:
    """Browsable help center with all articles in a sidebar + content view."""

    _instance = None

    @staticmethod
    def show(context_id=None):
        """Open the Help Center. Optionally select a topic by context_id."""
        if HelpCenter._instance and HelpCenter._instance.winfo_exists():
            HelpCenter._instance.lift()
            HelpCenter._instance.focus_set()
            if context_id:
                HelpCenter._select_topic(context_id)
            return

        dialog = tk.Toplevel()
        dialog.title("Help Center")
        dialog.geometry("800x550")
        dialog.resizable(True, True)
        HelpCenter._instance = dialog

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 400
        y = (dialog.winfo_screenheight() // 2) - 275
        dialog.geometry(f"800x550+{x}+{y}")

        def on_close():
            HelpCenter._instance = None
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", on_close)
        dialog.bind("<Escape>", lambda e: on_close())

        # Main horizontal layout
        main = ttk.Frame(dialog)
        main.pack(fill="both", expand=True)

        # Sidebar
        sidebar = ttk.Frame(main, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ttk.Label(sidebar, text="Topics", font=("Segoe UI", 12, "bold")).pack(
            anchor="w", padx=12, pady=(12, 8))

        # Content area
        content_area = ttk.Frame(main)
        content_area.pack(side="left", fill="both", expand=True)

        content_title = ttk.Label(content_area, text="Select a topic",
                                  font=("Segoe UI", 14, "bold"))
        content_title.pack(anchor="w", padx=16, pady=(12, 8))

        ttk.Separator(content_area).pack(fill="x", padx=16)

        text_widget = tk.Text(content_area, wrap="word", font=("Segoe UI", 10),
                              padx=16, pady=12, relief="flat",
                              background="#fafafa", highlightthickness=0,
                              cursor="arrow", state="disabled")
        text_scroll = ttk.Scrollbar(content_area, orient="vertical",
                                    command=text_widget.yview)
        text_widget.configure(yscrollcommand=text_scroll.set)
        text_scroll.pack(side="right", fill="y", pady=(8, 0))
        text_widget.pack(fill="both", expand=True, padx=(0, 0), pady=(8, 0))

        # Build topic list from all articles
        articles = getattr(HelpContent, 'HELP_ARTICLES', {})
        topic_buttons = {}

        # Admin topics first
        admin_keys = list(getattr(HelpContent, 'ADMIN_HELP', {}).keys())
        context_keys = list(HelpContent.CONTEXT_HELP.keys())

        if admin_keys:
            ttk.Label(sidebar, text="ADMIN", font=("TkDefaultFont", 8),
                      bootstyle="secondary").pack(anchor="w", padx=12, pady=(6, 2))

        for key in admin_keys:
            article = articles.get(key, {})
            title = article.get('title', key.replace('_', ' ').title())
            btn = ttk.Button(sidebar, text=title,
                             bootstyle="link", cursor="hand2",
                             command=lambda k=key: _show_article(k))
            btn.pack(fill="x", padx=8, pady=1)
            topic_buttons[key] = btn

        if context_keys:
            ttk.Label(sidebar, text="FEATURES", font=("TkDefaultFont", 8),
                      bootstyle="secondary").pack(anchor="w", padx=12, pady=(10, 2))

        for key in context_keys:
            article = articles.get(key, {})
            title = article.get('title', key.replace('_', ' ').title())
            btn = ttk.Button(sidebar, text=title,
                             bootstyle="link", cursor="hand2",
                             command=lambda k=key: _show_article(k))
            btn.pack(fill="x", padx=8, pady=1)
            topic_buttons[key] = btn

        def _show_article(key):
            article = articles.get(key, {})
            content_title.configure(text=article.get('title', key))
            text_widget.configure(state="normal")
            text_widget.delete("1.0", "end")
            _insert_rich_text(text_widget, article.get('content', 'No content available.'))
            text_widget.configure(state="disabled")

        HelpCenter._select_topic = staticmethod(_show_article)

        # Select initial topic
        if context_id and context_id in articles:
            _show_article(context_id)
        elif admin_keys:
            _show_article(admin_keys[0])

        dialog.transient()
        dialog.focus_set()
