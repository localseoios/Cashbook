"""Shared base class for dashboard frames (Invoice, Bills, etc.)."""

import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from utils.responsive_utils import ResponsiveFrame


class DashboardBase(ResponsiveFrame):
    """Base class providing shared dashboard patterns.

    Subclasses must implement:
        create_widgets() — build the dashboard UI
        load_data() — load/refresh data from database
        dashboard_key — property returning the screen key for this dashboard
    """

    def __init__(self, parent, company_name, db_path, close_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback

    # --- Shared UI helpers ---

    def create_header(self, parent_frame, title_text):
        """Create a standard dashboard header with title and optional close button.
        Returns the header frame."""
        header_frame = ttk.Frame(parent_frame)
        header_frame.pack(fill="x", pady=(0, 20))

        ttk.Label(header_frame, text=title_text,
                  font=("TkDefaultFont", 16, "bold")).pack(side="left")

        if self.close_callback:
            ttk.Button(header_frame, text="Close",
                       command=self.close_callback, bootstyle=DANGER).pack(side="right")

        return header_frame

    def create_status_bar(self, parent_frame, initial_text="Ready"):
        """Create a status bar at the bottom of the dashboard.
        Returns the StringVar for updating status text."""
        status_display_var = tk.StringVar(value=initial_text)
        ttk.Label(parent_frame, textvariable=status_display_var,
                  relief="sunken", anchor="w").pack(fill="x")
        return status_display_var

    # --- Screen management ---

    def open_screen(self, screen_key, frame_class, *args, **kwargs):
        """Open a child screen, replacing any existing one with the same key.

        Args:
            screen_key: unique key for the screen
            frame_class: the Frame class to instantiate
            *args, **kwargs: passed to frame_class(parent, *args, **kwargs)
        """
        main_app = self.parent
        if screen_key in main_app.screens:
            main_app.remove_screen(screen_key)

        frame = frame_class(main_app, *args, **kwargs)
        main_app.add_screen(screen_key, frame)
        main_app.show_screen(screen_key)

    @property
    def dashboard_key(self):
        """Override in subclass to return the screen key for this dashboard."""
        raise NotImplementedError

    def return_to_dashboard(self):
        """Return to this dashboard and reload data."""
        self.parent.show_screen(self.dashboard_key)
        self.load_data()

    def load_data(self):
        """Override in subclass to load/refresh data."""
        raise NotImplementedError
