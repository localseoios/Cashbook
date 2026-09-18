"""Company Management mixin for AdminFrame — extracted from admin_frame.py lines 1850-5328."""
import hashlib
import os
import sys
import shutil
import logging
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, simpledialog, filedialog

import ttkbootstrap as ttk

from model.application_settings import SettingsManager
from utils.db_utils import get_db_connection
from utils.dialog_utils import create_modal_dialog
from utils.tooltip_utils import add_tooltip
from view.processing_dialog import ProcessingDialog

logger = logging.getLogger(__name__)


class CompanyManagementMixin:
    """Mixin providing all company-management functionality for AdminFrame."""

    # ------------------------------------------------------------------
    # Top-level entry points
    # ------------------------------------------------------------------

    def create_company_management(self):
        """Create company management interface"""
        # Company summary
        self.create_company_summary()

        # Company actions
        self.create_company_actions()

        # Company list
        self.create_company_list()

    def create_company_list_view(self):
        """Create company list view with direct content container access to maximize space"""
        # CRITICAL FIX: Access the content_container directly, bypassing the content_canvas height restrictions
        content_container = self.content_header.master

        # Clear the existing content_frame content
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Create a NEW full-height frame that replaces the scrollable content for company list
        # This bypasses the content_canvas height limitations
        company_main_frame = ttk.Frame(content_container)
        company_main_frame.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)

        # Hide the original content_canvas when showing company list
        if hasattr(self, 'content_canvas'):
            self.content_canvas.grid_remove()

        # Store reference to restore later
        self.company_main_frame = company_main_frame

        # Now create the company list layout in this full-height frame
        self.setup_company_list_layout(company_main_frame)

        # Initialize data and load companies
        self.initialize_company_list_data()
        self.load_companies_optimized()

    def setup_company_list_layout(self, parent):
        """Setup the complete company list layout in the given parent"""
        # === STATS BAR (Fixed Height) ===
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x", padx=5, pady=(5, 10))

        inner_stats = ttk.Frame(stats_frame)
        inner_stats.pack(fill="x", padx=15, pady=10)

        # Initialize stats variables
        if not hasattr(self, 'total_companies_var'):
            self.total_companies_var = tk.StringVar(value="0")
            self.active_companies_var = tk.StringVar(value="0")
            self.recent_companies_var = tk.StringVar(value="0")

        # Total companies stat
        total_frame = ttk.Frame(inner_stats)
        total_frame.pack(side="left", padx=(0, 30))
        ttk.Label(total_frame, text="#", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active companies stat
        active_frame = ttk.Frame(inner_stats)
        active_frame.pack(side="left", padx=(0, 30))
        ttk.Label(active_frame, text="*", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent companies stat
        recent_frame = ttk.Frame(inner_stats)
        recent_frame.pack(side="left")
        ttk.Label(recent_frame, text="~", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

        # === SEARCH & CONTROLS BAR (Fixed Height) ===
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", padx=5, pady=(0, 10))

        # Search container
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="Search:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))

        if not hasattr(self, 'search_var'):
            self.search_var = tk.StringVar()

        search_entry = ttk.Entry(search_container, textvariable=self.search_var, font=("TkDefaultFont", 11), width=40)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Search placeholder
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Controls on the right
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort dropdown
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'sort_var'):
            self.sort_var = tk.StringVar(value="Recent Activity")

        sort_combo = ttk.Combobox(controls_frame, textvariable=self.sort_var,
                                  values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
                                  state="readonly", width=15)
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # Items per page dropdown
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'items_per_page_var'):
            self.items_per_page_var = tk.StringVar(value="100")

        items_combo = ttk.Combobox(controls_frame, textvariable=self.items_per_page_var,
                                   values=["50", "100", "200", "500"],
                                   state="readonly", width=8)
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

        # === COMPANY LIST AREA (Expands to fill ALL remaining space) ===
        # This is the critical part - it gets ALL remaining vertical space
        list_container = ttk.Frame(parent)
        list_container.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        # Canvas setup - this will now have maximum possible height
        self.company_canvas = tk.Canvas(list_container, highlightthickness=0, background=self._get_theme_colors()['card'])
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.company_canvas.yview)
        self.company_canvas.configure(yscrollcommand=scrollbar.set)

        # Frame for company items
        self.company_list_frame = ttk.Frame(self.company_canvas)
        self.company_canvas_window = self.company_canvas.create_window(
            (0, 0), window=self.company_list_frame, anchor="nw")

        # Pack scrollbar and canvas
        scrollbar.pack(side="right", fill="y")
        self.company_canvas.pack(side="left", fill="both", expand=True)

        # Bind canvas events
        self.company_list_frame.bind('<Configure>', self.on_company_frame_configure)
        self.company_canvas.bind('<Configure>', self.on_company_canvas_configure)
        self.company_canvas.bind('<MouseWheel>', self.on_company_mousewheel)
        self.company_canvas.bind('<Button-4>', lambda e: self.company_canvas.yview_scroll(-1, "units") if self.company_canvas.winfo_exists() else None)
        self.company_canvas.bind('<Button-5>', lambda e: self.company_canvas.yview_scroll(1, "units") if self.company_canvas.winfo_exists() else None)

        # === PAGINATION BAR (Fixed Height) ===
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(fill="x", padx=5, pady=(5, 5))

        # Page info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        if not hasattr(self, 'page_info_var'):
            self.page_info_var = tk.StringVar(value="Showing 0 companies")

        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Navigation controls
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        self.first_btn = ttk.Button(
            nav_frame,
            text="<<",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3)
        self.first_btn.pack(side="left", padx=(0, 2))

        self.prev_btn = ttk.Button(
            nav_frame,
            text="<",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3)
        self.prev_btn.pack(side="left", padx=(0, 10))

        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        self.next_btn = ttk.Button(
            nav_frame,
            text=">",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3)
        self.next_btn.pack(side="left", padx=(0, 2))

        self.last_btn = ttk.Button(
            nav_frame,
            text=">>",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3)
        self.last_btn.pack(side="left")

    # ------------------------------------------------------------------
    # Alternate stats / search / canvas / pagination setup helpers
    # ------------------------------------------------------------------

    def create_stats_section(self, parent):
        """Create the statistics bar at the top"""
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x", pady=(0, 10))

        inner_frame = ttk.Frame(stats_frame)
        inner_frame.pack(fill="x", padx=15, pady=10)

        # Initialize stats variables if not exists
        if not hasattr(self, 'total_companies_var'):
            self.total_companies_var = tk.StringVar(value="0")
            self.active_companies_var = tk.StringVar(value="0")
            self.recent_companies_var = tk.StringVar(value="0")

        # Total companies
        total_frame = ttk.Frame(inner_frame)
        total_frame.pack(side="left", padx=(0, 30))
        ttk.Label(total_frame, text="#", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active companies
        active_frame = ttk.Frame(inner_frame)
        active_frame.pack(side="left", padx=(0, 30))
        ttk.Label(active_frame, text="*", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent companies
        recent_frame = ttk.Frame(inner_frame)
        recent_frame.pack(side="left")
        ttk.Label(recent_frame, text="~", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

    def create_search_section(self, parent):
        """Create the search and filter controls"""
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", pady=(0, 10))

        # Left side - Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="Search:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))

        # Initialize search variable if not exists
        if not hasattr(self, 'search_var'):
            self.search_var = tk.StringVar()

        search_entry = ttk.Entry(search_container, textvariable=self.search_var, font=("TkDefaultFont", 11), width=40)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Placeholder functionality
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Right side - Controls
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort dropdown
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'sort_var'):
            self.sort_var = tk.StringVar(value="Recent Activity")

        sort_combo = ttk.Combobox(controls_frame, textvariable=self.sort_var,
                                  values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
                                  state="readonly", width=15)
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # Items per page dropdown
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        if not hasattr(self, 'items_per_page_var'):
            self.items_per_page_var = tk.StringVar(value="100")

        items_combo = ttk.Combobox(controls_frame, textvariable=self.items_per_page_var,
                                   values=["50", "100", "200", "500"],
                                   state="readonly", width=8)
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

    def setup_company_canvas(self, parent):
        """Setup the scrollable canvas for company list - this is the critical part"""
        # Create canvas that fills ALL the available space in the parent
        self.company_canvas = tk.Canvas(parent, highlightthickness=0, background=self._get_theme_colors()['card'])

        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.company_canvas.yview)
        self.company_canvas.configure(yscrollcommand=scrollbar.set)

        # Frame inside the canvas to hold company items
        self.company_list_frame = ttk.Frame(self.company_canvas)
        self.company_canvas_window = self.company_canvas.create_window(
            (0, 0), window=self.company_list_frame, anchor="nw")

        # Pack canvas and scrollbar - CRITICAL: canvas must expand to fill all space
        scrollbar.pack(side="right", fill="y")
        self.company_canvas.pack(side="left", fill="both", expand=True)

        # Bind events for proper scrolling and resizing
        self.company_list_frame.bind('<Configure>', self.on_company_frame_configure)
        self.company_canvas.bind('<Configure>', self.on_company_canvas_configure)
        self.company_canvas.bind('<MouseWheel>', self.on_company_mousewheel)
        self.company_canvas.bind('<Button-4>', lambda e: self.company_canvas.yview_scroll(-1, "units") if self.company_canvas.winfo_exists() else None)
        self.company_canvas.bind('<Button-5>', lambda e: self.company_canvas.yview_scroll(1, "units") if self.company_canvas.winfo_exists() else None)

    def create_pagination_section(self, parent):
        """Create pagination controls at the bottom"""
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(fill="x", pady=(5, 0))

        # Left side - Info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        if not hasattr(self, 'page_info_var'):
            self.page_info_var = tk.StringVar(value="Showing 0 companies")

        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Right side - Navigation
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        # Navigation buttons
        self.first_btn = ttk.Button(
            nav_frame,
            text="<<",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3)
        self.first_btn.pack(side="left", padx=(0, 2))

        self.prev_btn = ttk.Button(
            nav_frame,
            text="<",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3)
        self.prev_btn.pack(side="left", padx=(0, 10))

        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        self.next_btn = ttk.Button(
            nav_frame,
            text=">",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3)
        self.next_btn.pack(side="left", padx=(0, 2))

        self.last_btn = ttk.Button(
            nav_frame,
            text=">>",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3)
        self.last_btn.pack(side="left")

    def initialize_company_list_data(self):
        """Initialize variables for company list functionality"""
        if not hasattr(self, 'companies_per_page'):
            self.companies_per_page = 100
        if not hasattr(self, 'current_page'):
            self.current_page = 1
        if not hasattr(self, 'total_companies'):
            self.total_companies = 0
        if not hasattr(self, 'total_pages'):
            self.total_pages = 1
        if not hasattr(self, 'filtered_companies'):
            self.filtered_companies = []
        if not hasattr(self, 'search_query'):
            self.search_query = ""
        if not hasattr(self, 'sort_by'):
            self.sort_by = "recent_access"
        if not hasattr(self, 'sort_order'):
            self.sort_order = "desc"
        if not hasattr(self, '_search_after_id'):
            self._search_after_id = None

    # ------------------------------------------------------------------
    # Stats bar content variants
    # ------------------------------------------------------------------

    def create_company_stats_bar_content(self, parent):
        """Create compact statistics bar showing company metrics"""
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x")

        # Inner frame with reduced padding
        inner_frame = ttk.Frame(stats_frame)
        inner_frame.pack(fill="x", padx=15, pady=10)

        # Stats variables
        self.total_companies_var = tk.StringVar(value="0")
        self.active_companies_var = tk.StringVar(value="0")
        self.recent_companies_var = tk.StringVar(value="0")

        # Total companies
        total_frame = ttk.Frame(inner_frame)
        total_frame.pack(side="left", padx=(0, 30))

        ttk.Label(total_frame, text="#", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active this month
        active_frame = ttk.Frame(inner_frame)
        active_frame.pack(side="left", padx=(0, 30))

        ttk.Label(active_frame, text="*", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent access
        recent_frame = ttk.Frame(inner_frame)
        recent_frame.pack(side="left")

        ttk.Label(recent_frame, text="~", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

    def create_company_search_bar_content(self, parent):
        """Create compact search and filter controls"""
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x")

        # Left side - Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        # Search icon and entry
        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="Search:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(
            search_container,
            textvariable=self.search_var,
            font=("TkDefaultFont", 11),
            width=40
        )
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Search placeholder
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Right side - Sort and view options
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort options
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.sort_var = tk.StringVar(value="Recent Activity")
        sort_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.sort_var,
            values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
            state="readonly",
            width=15
        )
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # View options
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.items_per_page_var = tk.StringVar(value="100")
        items_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.items_per_page_var,
            values=["50", "100", "200", "500"],
            state="readonly",
            width=8
        )
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

    def create_pagination_controls_content(self, parent):
        """Create pagination controls at bottom"""
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(fill="x")

        # Left side - Page info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        self.page_info_var = tk.StringVar(value="Showing 0 companies")
        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Right side - Navigation controls
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        # First page
        self.first_btn = ttk.Button(
            nav_frame,
            text="<<",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.first_btn.pack(side="left", padx=(0, 2))

        # Previous page
        self.prev_btn = ttk.Button(
            nav_frame,
            text="<",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.prev_btn.pack(side="left", padx=(0, 10))

        # Page numbers
        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        # Next page
        self.next_btn = ttk.Button(
            nav_frame,
            text=">",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.next_btn.pack(side="left", padx=(0, 2))

        # Last page
        self.last_btn = ttk.Button(
            nav_frame,
            text=">>",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.last_btn.pack(side="left")

    def create_company_stats_bar(self, parent):
        """Create compact statistics bar showing company metrics"""
        stats_frame = ttk.Frame(parent, style="Card.TFrame")
        stats_frame.pack(fill="x", pady=(0, 10))

        # Inner frame with reduced padding
        inner_frame = ttk.Frame(stats_frame)
        inner_frame.pack(fill="x", padx=15, pady=10)

        # Stats variables
        self.total_companies_var = tk.StringVar(value="0")
        self.active_companies_var = tk.StringVar(value="0")
        self.recent_companies_var = tk.StringVar(value="0")

        # Total companies
        total_frame = ttk.Frame(inner_frame)
        total_frame.pack(side="left", padx=(0, 30))

        ttk.Label(total_frame, text="#", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            total_frame,
            text="Total Companies",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="secondary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            total_frame,
            textvariable=self.total_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="info").pack(
            side="left",
            padx=(
                5,
                 0))

        # Active this month
        active_frame = ttk.Frame(inner_frame)
        active_frame.pack(side="left", padx=(0, 30))

        ttk.Label(active_frame, text="*", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            active_frame,
            text="Active (30 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            active_frame,
            textvariable=self.active_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="success").pack(
            side="left",
            padx=(
                5,
                 0))

        # Recent access
        recent_frame = ttk.Frame(inner_frame)
        recent_frame.pack(side="left")

        ttk.Label(recent_frame, text="~", font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(
            recent_frame,
            text="Recent (7 days)",
            font=(
                "TkDefaultFont",
                9,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                8,
                 0))
        ttk.Label(
            recent_frame,
            textvariable=self.recent_companies_var,
            font=(
                "TkDefaultFont",
                14,
                "bold"),
            bootstyle="primary").pack(
            side="left",
            padx=(
                5,
                 0))

    def create_company_search_bar(self, parent):
        """Create compact search and filter controls"""
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill="x", pady=(0, 10))

        # Left side - Search
        search_left = ttk.Frame(search_frame)
        search_left.pack(side="left", fill="x", expand=True)

        # Search icon and entry
        search_container = ttk.Frame(search_left)
        search_container.pack(side="left", fill="x", expand=True)

        ttk.Label(search_container, text="Search:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(
            search_container,
            textvariable=self.search_var,
            font=("TkDefaultFont", 11),
            width=40
        )
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind('<KeyRelease>', self.on_search_changed)

        # Search placeholder
        search_entry.insert(0, "Search companies by name, IRD, or description...")
        search_entry.bind('<FocusIn>', lambda e: self.clear_search_placeholder(e))
        search_entry.bind('<FocusOut>', lambda e: self.restore_search_placeholder(e))
        search_entry.configure(foreground="gray")

        # Right side - Sort and view options
        controls_frame = ttk.Frame(search_frame)
        controls_frame.pack(side="right", padx=(20, 0))

        # Sort options
        ttk.Label(controls_frame, text="Sort:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.sort_var = tk.StringVar(value="Recent Activity")
        sort_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.sort_var,
            values=["Recent Activity", "Company Name", "Created Date", "IRD Number"],
            state="readonly",
            width=15
        )
        sort_combo.pack(side="left", padx=(0, 15))
        sort_combo.bind("<<ComboboxSelected>>", self.on_sort_changed)

        # View options
        ttk.Label(controls_frame, text="Show:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 5))

        self.items_per_page_var = tk.StringVar(value="100")
        items_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.items_per_page_var,
            values=["50", "100", "200", "500"],
            state="readonly",
            width=8
        )
        items_combo.pack(side="left")
        items_combo.bind("<<ComboboxSelected>>", self.on_items_per_page_changed)

    def create_company_list_container(self, parent):
        """Create scrollable container for minimal numbered company list"""
        # Container frame - use full width and height, no padding
        container_frame = ttk.Frame(parent)
        container_frame.pack(fill="both", expand=True, padx=0, pady=0)

        # Ensure container frame expands properly
        container_frame.grid_rowconfigure(0, weight=1)
        container_frame.grid_columnconfigure(0, weight=1)

        # Create canvas for scrolling with explicit height configuration
        self.company_canvas = tk.Canvas(
            container_frame,
            highlightthickness=0,
            background=self._get_theme_colors()['card']
        )

        # Scrollbar
        scrollbar = ttk.Scrollbar(container_frame, orient="vertical", command=self.company_canvas.yview)
        self.company_canvas.configure(yscrollcommand=scrollbar.set)

        # Scrollable frame
        self.company_list_frame = ttk.Frame(self.company_canvas)
        self.company_canvas_window = self.company_canvas.create_window(
            (0, 0), window=self.company_list_frame, anchor="nw")

        # Pack scrollbar and canvas - ensure full expansion
        scrollbar.pack(side="right", fill="y")
        self.company_canvas.pack(side="left", fill="both", expand=True)

        # Bind events for scrolling
        self.company_list_frame.bind('<Configure>', self.on_company_frame_configure)
        self.company_canvas.bind('<Configure>', self.on_company_canvas_configure)
        self.company_canvas.bind('<MouseWheel>', self.on_company_mousewheel)
        self.company_canvas.bind('<Button-4>', lambda e: self.company_canvas.yview_scroll(-1, "units") if self.company_canvas.winfo_exists() else None)
        self.company_canvas.bind('<Button-5>', lambda e: self.company_canvas.yview_scroll(1, "units") if self.company_canvas.winfo_exists() else None)

    def create_pagination_controls(self, parent):
        """Create pagination controls at bottom"""
        pagination_frame = ttk.Frame(parent)
        pagination_frame.pack(side="bottom", fill="x", pady=(5, 0))

        # Left side - Page info
        info_frame = ttk.Frame(pagination_frame)
        info_frame.pack(side="left")

        self.page_info_var = tk.StringVar(value="Showing 0 companies")
        ttk.Label(info_frame, textvariable=self.page_info_var, font=("TkDefaultFont", 10), bootstyle="secondary").pack()

        # Right side - Navigation controls
        nav_frame = ttk.Frame(pagination_frame)
        nav_frame.pack(side="right")

        # First page
        self.first_btn = ttk.Button(
            nav_frame,
            text="<<",
            command=self.go_to_first_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.first_btn.pack(side="left", padx=(0, 2))

        # Previous page
        self.prev_btn = ttk.Button(
            nav_frame,
            text="<",
            command=self.go_to_previous_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.prev_btn.pack(side="left", padx=(0, 10))

        # Page numbers
        self.page_frame = ttk.Frame(nav_frame)
        self.page_frame.pack(side="left", padx=(0, 10))

        # Next page
        self.next_btn = ttk.Button(
            nav_frame,
            text=">",
            command=self.go_to_next_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.next_btn.pack(side="left", padx=(0, 2))

        # Last page
        self.last_btn = ttk.Button(
            nav_frame,
            text=">>",
            command=self.go_to_last_page,
            bootstyle="secondary-outline",
            width=3
        )
        self.last_btn.pack(side="left")

    def load_companies_optimized(self):
        """Load companies with optimized performance for large datasets"""
        try:
            # Initialize search query if not set
            if not hasattr(self, 'search_query'):
                self.search_query = ""

            # Show loading indicator
            self.show_loading_indicator("Loading companies...")

            # Get companies using optimized query
            companies = self.get_companies_with_metadata()

            # Update statistics
            self.update_company_statistics(companies)

            # Apply search filter if active
            if self.search_query:
                companies = self.filter_companies_by_search(companies, self.search_query)

            # Sort companies
            companies = self.sort_companies(companies)

            # Store filtered results
            self.filtered_companies = companies
            self.total_companies = len(companies)

            # Calculate pagination
            self.total_pages = max(1, (self.total_companies + self.companies_per_page - 1) // self.companies_per_page)

            # Ensure current page is valid
            if self.current_page > self.total_pages:
                self.current_page = max(1, self.total_pages)

            # Display current page
            self.display_current_page()

            # Update pagination controls
            self.update_pagination_controls()

            # Hide loading indicator
            self.hide_loading_indicator()

        except Exception as e:
            logger.exception("Error in load_companies_optimized")
            self.hide_loading_indicator()
            # Ensure we show something even if there's an error
            if hasattr(self, 'filtered_companies'):
                try:
                    self.display_current_page()
                except Exception as e2:
                    logger.error(f"Error in display_current_page during exception handling: {e2}")
                    self.show_error_message(f"Error loading companies: {str(e)}")
            else:
                self.show_error_message(f"Error loading companies: {str(e)}")

    def get_companies_with_metadata(self):
        """Get all companies with their metadata efficiently"""
        companies = []

        try:
            # Get companies from registry
            from model.company_registry import CompanyRegistry
            self.company_registry = CompanyRegistry(self.db.users_db)  # Store as instance variable
            registry_companies = self.company_registry.get_all_companies()


            # Process each company to get metadata
            for company in registry_companies:
                try:
                    db_file = company['db_filename']

                    if not os.path.exists(db_file):
                        continue

                    # Get enhanced metadata
                    metadata = self.get_enhanced_company_metadata(company, db_file)
                    if metadata:
                        companies.append(metadata)
                    else:
                        pass

                except Exception as e:
                    logger.error(f"Error processing company {company.get('name', 'Unknown')}: {e}")
                    continue

            return companies

        except Exception as e:
            logger.exception("Error getting companies with metadata")
            return []

    def get_enhanced_company_metadata(self, company, db_file):
        """Get enhanced metadata for a company with caching"""
        try:
            # Basic company info from registry
            metadata = {
                'name': company['name'],
                'ird_no': company.get('trd_no', 'Not set'),
                'email': company.get('email', ''),
                'phone': company.get('phone', ''),
                'description': company.get('description', ''),
                'category_name': company.get('category_name', 'Uncategorized'),
                'db_filename': db_file,
                'registry_id': company.get('id'),
                'last_accessed': '1900-01-01',
                'created_date': '1900-01-01',
                'transaction_count': 0,
                'account_count': 0,
                'total_balance': 0.0,
                'currency': 'NZD'
            }

            # Connect to company database for metadata
            with get_db_connection(db_file) as (conn, cursor):

                # Get metadata in a single query for efficiency
                cursor.execute("""
                    SELECT key, value FROM metadata
                    WHERE key IN ('last_accessed', 'created_date', 'company_name', 'currency_code')
                """)

                db_metadata = dict(cursor.fetchall())

                # Update metadata
                metadata['last_accessed'] = db_metadata.get('last_accessed', metadata['last_accessed'])
                metadata['created_date'] = db_metadata.get('created_date', metadata['created_date'])
                metadata['currency'] = db_metadata.get('currency_code', 'NZD')

                # Get transaction count
                cursor.execute("SELECT COUNT(*) FROM transactions")
                result = cursor.fetchone()
                metadata['transaction_count'] = result[0] if result else 0

                # Get account count and total balance
                cursor.execute("SELECT COUNT(*), COALESCE(SUM(current_balance), 0) FROM accounts")
                result = cursor.fetchone()
                if result:
                    metadata['account_count'] = result[0]
                    metadata['total_balance'] = result[1]

            # Calculate activity score for sorting
            metadata['activity_score'] = self.calculate_activity_score(metadata)

            return metadata

        except Exception as e:
            logger.error(f"Error getting enhanced metadata for {company.get('name', 'Unknown')}: {e}")
            return None

    def calculate_activity_score(self, metadata):
        """Calculate activity score for intelligent sorting"""
        try:
            score = 0

            # Recent access weight (most important)
            last_accessed = metadata['last_accessed']
            if last_accessed != '1900-01-01':
                try:
                    last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
                    days_ago = (datetime.now() - last_dt).days

                    if days_ago == 0:
                        score += 1000  # Today
                    elif days_ago <= 7:
                        score += 500 - (days_ago * 50)  # This week
                    elif days_ago <= 30:
                        score += 200 - (days_ago * 5)  # This month
                    else:
                        score += max(0, 100 - days_ago)  # Older

                except Exception:
                    pass

            # Transaction count weight
            score += min(metadata['transaction_count'], 100)

            # Account activity weight
            score += min(metadata['account_count'] * 10, 50)

            return score

        except Exception:
            return 0

    def filter_companies_by_search(self, companies, query):
        """Filter companies by search query"""
        if not query.strip():
            return companies

        query = query.lower().strip()
        filtered = []

        for company in companies:
            # Search in multiple fields
            searchable_text = f"""
                {company['name'].lower()}
                {company['ird_no'].lower()}
                {company['email'].lower()}
                {company['description'].lower()}
                {company['category_name'].lower()}
            """

            if query in searchable_text:
                filtered.append(company)

        return filtered

    def sort_companies(self, companies):
        """Sort companies based on current sort criteria"""
        if not companies:
            return companies

        try:
            sort_by = getattr(self, 'sort_by', 'recent_access')
            sort_order = getattr(self, 'sort_order', 'desc')


            if sort_by == 'recent_access':
                # Sort by activity score (higher scores first)
                companies.sort(key=lambda x: x.get('activity_score', 0), reverse=(sort_order == 'desc'))
            elif sort_by == 'name':
                # Sort by company name
                companies.sort(key=lambda x: x.get('name', '').lower(), reverse=(sort_order == 'desc'))
            elif sort_by == 'created_date':
                # Sort by creation date
                companies.sort(key=lambda x: x.get('created_date', '1900-01-01'), reverse=(sort_order == 'desc'))
            elif sort_by == 'ird_number':
                # Sort by IRD number
                companies.sort(key=lambda x: x.get('ird_no', '').lower(), reverse=(sort_order == 'desc'))
            else:
                # Default to activity score
                companies.sort(key=lambda x: x.get('activity_score', 0), reverse=True)

            return companies

        except Exception as e:
            logger.error(f"Error sorting companies: {e}")
            # Return unsorted companies if sorting fails
            return companies

    # Event handlers and UI methods
    def on_search_changed(self, event=None):
        """Handle search input changes with debouncing"""
        # Cancel any previously scheduled search
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
            self._search_after_id = None

        # Schedule the actual search after 300ms of inactivity
        self._search_after_id = self.after(300, self._execute_search)

    def _execute_search(self):
        """Execute the debounced search"""
        self._search_after_id = None

        query = self.search_var.get()

        # Ignore placeholder text
        if query == "Search companies by name, IRD, or description...":
            query = ""

        # Update search query and reload if changed
        if query != self.search_query:
            self.search_query = query
            self.current_page = 1  # Reset to first page
            self.load_companies_optimized()

    def on_sort_changed(self, event=None):
        """Handle sort option changes"""
        sort_text = self.sort_var.get()

        # Map display text to internal values
        sort_mapping = {
            "Recent Activity": "recent_access",
            "Company Name": "name",
            "Created Date": "created_date",
            "IRD Number": "ird_number"
        }

        new_sort = sort_mapping.get(sort_text, "recent_access")

        if new_sort != self.sort_by:
            self.sort_by = new_sort
            self.current_page = 1  # Reset to first page
            self.load_companies_optimized()

    def on_items_per_page_changed(self, event=None):
        """Handle items per page changes"""
        try:
            new_count = int(self.items_per_page_var.get())
            if new_count != self.companies_per_page:
                self.companies_per_page = new_count
                self.current_page = 1  # Reset to first page
                self.load_companies_optimized()
        except ValueError:
            pass

    def clear_search_placeholder(self, event):
        """Clear search placeholder on focus"""
        entry = event.widget
        if entry.get() == "Search companies by name, IRD, or description...":
            entry.delete(0, tk.END)
            entry.configure(foreground="")

    def restore_search_placeholder(self, event):
        """Restore search placeholder on focus out if empty"""
        entry = event.widget
        if not entry.get().strip():
            entry.insert(0, "Search companies by name, IRD, or description...")
            entry.configure(foreground="gray")

    # Pagination methods
    def go_to_first_page(self):
        """Go to first page"""
        if self.current_page != 1:
            self.current_page = 1
            self.display_current_page()
            self.update_pagination_controls()

    def go_to_previous_page(self):
        """Go to previous page"""
        if self.current_page > 1:
            self.current_page -= 1
            self.display_current_page()
            self.update_pagination_controls()

    def go_to_next_page(self):
        """Go to next page"""
        if hasattr(self, 'total_pages') and self.current_page < self.total_pages:
            self.current_page += 1
            self.display_current_page()
            self.update_pagination_controls()

    def go_to_last_page(self):
        """Go to last page"""
        if hasattr(self, 'total_pages') and self.current_page != self.total_pages:
            self.current_page = self.total_pages
            self.display_current_page()
            self.update_pagination_controls()

    def display_current_page(self):
        """Display the current page of companies"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()


        if not hasattr(self, 'filtered_companies') or not self.filtered_companies:
            self.show_empty_state()
            self.update_page_info(0, 0, 0)
            return

        # Calculate pagination
        start_idx = (self.current_page - 1) * self.companies_per_page
        end_idx = min(start_idx + self.companies_per_page, len(self.filtered_companies))
        page_companies = self.filtered_companies[start_idx:end_idx]


        # Update page info
        self.update_page_info(start_idx + 1, end_idx, len(self.filtered_companies))

        # Display companies
        if page_companies:
            cards_created = 0
            for i, company in enumerate(page_companies):
                try:
                    self.create_modern_company_card(company, i)
                    cards_created += 1
                except Exception as e:
                    # Try simple fallback card
                    try:
                        self.create_simple_fallback_card(company, i)
                        cards_created += 1
                    except Exception as e2:
                        continue


            # Force update the canvas scroll region multiple times to ensure it works
            try:
                self.company_list_frame.update_idletasks()
                self.update_idletasks()
                self.company_canvas.configure(scrollregion=self.company_canvas.bbox("all"))
            except Exception as e:
                pass

            # Verify cards are actually in the frame
            card_count = len(self.company_list_frame.winfo_children())

        else:
            self.show_empty_state()

    def create_modern_company_card(self, company, index):
        """Create a minimal numbered list item for company display"""
        # Calculate the actual number based on pagination
        company_number = (self.current_page - 1) * self.companies_per_page + index + 1

        # Main list item frame with minimal styling
        item_frame = ttk.Frame(self.company_list_frame)
        item_frame.pack(fill="x", padx=5, pady=1)

        # Inner content frame with minimal padding
        content_frame = ttk.Frame(item_frame, relief="flat", borderwidth=1)
        content_frame.pack(fill="x", padx=2, pady=1)

        # Single row layout: Number + Company Name + Open button
        row_frame = ttk.Frame(content_frame)
        row_frame.pack(fill="x", padx=8, pady=6)

        # Left side - Number and company name
        left_frame = ttk.Frame(row_frame)
        left_frame.pack(side="left", fill="x", expand=True)

        # Company number
        number_label = ttk.Label(
            left_frame,
            text=f"{company_number}.",
            font=("TkDefaultFont", 11, "bold"),
            bootstyle="secondary",
            width=4
        )
        number_label.pack(side="left", padx=(0, 8))

        # Company name
        name_label = ttk.Label(
            left_frame,
            text=company['name'],
            font=("TkDefaultFont", 11),
            bootstyle="info"
        )
        name_label.pack(side="left", anchor="w")

        # Right side - Open button (compact)
        open_btn = ttk.Button(
            row_frame,
            text="Open",
            command=lambda: self.open_company_optimized(company),
            bootstyle="primary-outline",
            width=8
        )
        open_btn.pack(side="right")

        # Add hover effects for better UX
        self.add_minimal_hover_effects(content_frame)

        # Double-click to open
        def on_double_click(event):
            self.open_company_optimized(company)

        for widget in [content_frame, row_frame, left_frame, number_label, name_label]:
            widget.bind("<Double-Button-1>", on_double_click)

    def add_minimal_hover_effects(self, widget):
        """Add subtle hover effects for minimal list items"""
        def on_enter(event):
            widget.configure(relief="solid", borderwidth=1)

        def on_leave(event):
            widget.configure(relief="flat", borderwidth=1)

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def create_simple_fallback_card(self, company, index):
        """Create a minimal fallback list item when full item creation fails"""
        # Calculate the actual number based on pagination
        company_number = (self.current_page - 1) * self.companies_per_page + index + 1

        # Very simple frame
        item_frame = ttk.Frame(self.company_list_frame)
        item_frame.pack(fill="x", padx=5, pady=1)

        # Single line with number and name
        line_frame = ttk.Frame(item_frame)
        line_frame.pack(fill="x", padx=10, pady=4)

        # Simple label with number and company name
        text = f"{company_number}. {company['name']}"
        name_label = ttk.Label(
            line_frame,
            text=text,
            font=("TkDefaultFont", 11),
            bootstyle="secondary"
        )
        name_label.pack(side="left", anchor="w")

        # Simple open button
        open_btn = ttk.Button(
            line_frame,
            text="Open",
            command=lambda: self.open_company_optimized(company),
            width=6
        )
        open_btn.pack(side="right")

        # Double-click to open
        def on_double_click(event):
            self.open_company_optimized(company)

        item_frame.bind("<Double-Button-1>", on_double_click)
        name_label.bind("<Double-Button-1>", on_double_click)

    def update_pagination_controls(self):
        """Update pagination button states"""
        if not hasattr(self, 'total_pages'):
            return

        # Update button states
        if self.current_page <= 1:
            self.first_btn.configure(state="disabled")
            self.prev_btn.configure(state="disabled")
        else:
            self.first_btn.configure(state="normal")
            self.prev_btn.configure(state="normal")

        if self.current_page >= self.total_pages:
            self.next_btn.configure(state="disabled")
            self.last_btn.configure(state="disabled")
        else:
            self.next_btn.configure(state="normal")
            self.last_btn.configure(state="normal")

        # Update page numbers
        self.update_page_numbers()

    def update_page_numbers(self):
        """Update page number buttons"""
        # Clear existing page numbers
        for widget in self.page_frame.winfo_children():
            widget.destroy()

        if not hasattr(self, 'total_pages') or self.total_pages <= 1:
            return

        # Show up to 5 page numbers
        start_page = max(1, self.current_page - 2)
        end_page = min(self.total_pages, start_page + 4)

        # Adjust start if we're near the end
        if end_page - start_page < 4:
            start_page = max(1, end_page - 4)

        for page in range(start_page, end_page + 1):
            style = "primary" if page == self.current_page else "secondary-outline"

            page_btn = ttk.Button(
                self.page_frame,
                text=str(page),
                command=lambda p=page: self.go_to_page(p),
                bootstyle=style,
                width=3
            )
            page_btn.pack(side="left", padx=1)

    def go_to_page(self, page):
        """Go to specific page"""
        if hasattr(self, 'total_pages') and 1 <= page <= self.total_pages and page != self.current_page:
            self.current_page = page
            self.display_current_page()
            self.update_pagination_controls()

    def update_page_info(self, start, end, total):
        """Update page information display"""
        if total == 0:
            info_text = "No companies found"
        elif total == 1:
            info_text = "Showing 1 company"
        else:
            info_text = f"Showing {start}-{end} of {total} companies"

        self.page_info_var.set(info_text)

    # UI Helper methods
    def get_activity_indicator(self, company):
        """Get activity indicator symbol based on last access"""
        try:
            last_accessed = company['last_accessed']
            if last_accessed == '1900-01-01':
                return "*"  # New

            last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
            days_ago = (datetime.now() - last_dt).days

            if days_ago == 0:
                return "o"  # Today - green
            elif days_ago <= 7:
                return "o"  # This week - yellow
            elif days_ago <= 30:
                return "o"  # This month - orange
            else:
                return "o"  # Older - red

        except Exception:
            return "*"  # New

    def format_last_accessed(self, last_accessed):
        """Format last accessed time for display"""
        try:
            if last_accessed == '1900-01-01':
                return "Never accessed"

            last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
            days_ago = (datetime.now() - last_dt).days

            if days_ago == 0:
                return "Today"
            elif days_ago == 1:
                return "Yesterday"
            elif days_ago <= 7:
                return f"{days_ago} days ago"
            elif days_ago <= 30:
                return f"{days_ago} days ago"
            else:
                return last_dt.strftime("%b %d, %Y")

        except Exception:
            return "Unknown"

    def add_hover_effects(self, widget):
        """Add hover effects to a widget"""
        def on_enter(event):
            widget.configure(style="Hover.TFrame")

        def on_leave(event):
            widget.configure(style="Card.TFrame")

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def show_loading_indicator(self, message="Loading..."):
        """Show loading indicator"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        # Show loading message
        loading_frame = ttk.Frame(self.company_list_frame)
        loading_frame.pack(fill="both", expand=True, pady=50)

        ttk.Label(
            loading_frame,
            text="Loading...",
            font=("TkDefaultFont", 14)
        ).pack()

        ttk.Label(
            loading_frame,
            text=message,
            font=("TkDefaultFont", 12),
            bootstyle="secondary"
        ).pack(pady=(10, 0))

    def hide_loading_indicator(self):
        """Hide loading indicator"""
        # Loading will be hidden when content is displayed
        pass

    def show_empty_state(self):
        """Show empty state when no companies found"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        empty_frame = ttk.Frame(self.company_list_frame)
        empty_frame.pack(fill="both", expand=True, pady=50)

        # Center content
        center_frame = ttk.Frame(empty_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="No Results",
            font=("TkDefaultFont", 18, "bold")
        ).pack()

        # Check if there are any companies in registry vs filtered
        total_companies = getattr(self, 'total_companies', 0)
        search_query = getattr(self, 'search_query', "")

        if hasattr(self, 'company_registry'):
            try:
                registry_companies = self.company_registry.get_all_companies()
                registry_count = len(registry_companies)
            except Exception:
                registry_count = 0
        else:
            registry_count = 0

        # Determine the appropriate message
        if registry_count == 0:
            # No companies at all
            title = "No companies found"
            message = "Get started by creating your first company using the '+ New Company' button above."
        elif search_query:
            # Companies exist but search returned no results
            title = "No companies match your search"
            message = f"Try adjusting your search criteria. Found {registry_count} total companies."
        else:
            # Companies exist but not loading properly
            title = "Companies not loading"
            message = f"Found {registry_count} companies in database but they're not displaying properly. Try refreshing the page."

        # Title
        ttk.Label(
            center_frame,
            text=title,
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="secondary"
        ).pack(pady=(10, 5))

        # Message
        ttk.Label(
            center_frame,
            text=message,
            font=("TkDefaultFont", 11),
            bootstyle="secondary",
            wraplength=400,
            justify="center"
        ).pack()


    def show_error_message(self, message):
        """Show error message"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        # Show error
        error_frame = ttk.Frame(self.company_list_frame)
        error_frame.pack(fill="both", expand=True, pady=50)

        # Center content
        center_frame = ttk.Frame(error_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="!",
            font=("TkDefaultFont", 48)
        ).pack()

        # Error message
        ttk.Label(
            center_frame,
            text="Error Loading Companies",
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="danger"
        ).pack(pady=(10, 5))

        # Error details
        ttk.Label(
            center_frame,
            text=message,
            font=("TkDefaultFont", 11),
            bootstyle="secondary",
            wraplength=400
        ).pack()

    def update_company_statistics(self, companies):
        """Update company statistics display"""
        total = len(companies)

        # Calculate active companies (accessed in last 30 days)
        active_count = 0
        recent_count = 0

        current_time = datetime.now()

        for company in companies:
            try:
                last_accessed = company['last_accessed']
                if last_accessed != '1900-01-01':
                    last_dt = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
                    days_ago = (current_time - last_dt).days

                    if days_ago <= 30:
                        active_count += 1
                    if days_ago <= 7:
                        recent_count += 1
            except Exception:
                continue

        # Update statistics
        self.total_companies_var.set(str(total))
        self.active_companies_var.set(str(active_count))
        self.recent_companies_var.set(str(recent_count))

    # Canvas event handlers
    def on_company_frame_configure(self, event):
        """Update scroll region when frame size changes"""
        self.company_canvas.configure(scrollregion=self.company_canvas.bbox("all"))

    def on_company_canvas_configure(self, event):
        """Update frame width when canvas size changes"""
        canvas_width = event.width
        self.company_canvas.itemconfig(self.company_canvas_window, width=canvas_width)

    def on_company_mousewheel(self, event):
        """Handle mouse wheel scrolling with error protection"""
        try:
            # Check if the canvas still exists and is valid
            if hasattr(self, 'company_canvas') and self.company_canvas.winfo_exists():
                self.company_canvas.yview_scroll((-1 * event.delta) if __import__("platform").system() == "Darwin" else int(-1 * (event.delta / 120)), "units")
        except (tk.TclError, AttributeError):
            # Canvas may have been destroyed or recreated, ignore the error
            pass

    def open_company_optimized(self, company):
        """Open company with optimized access tracking"""
        try:
            # Update last accessed time
            self.update_company_last_accessed(company['db_filename'])

            # Open company using existing method
            if hasattr(self, 'main_app') and self.main_app:
                self.main_app.open_company(company['name'])
            else:
                # Fallback to direct company opening
                messagebox.showinfo("Info", f"Opening {company['name']}...")

            # Refresh the list to update sorting
            self.load_companies_optimized()

        except Exception as e:
            logger.exception("Failed to open company")

            messagebox.showerror("Error", "Could not open company. Please try again.")

    def refresh_company_list_optimized(self):
        """Refresh company list with current settings"""
        self.load_companies_optimized()

    def create_simple_company_list(self):
        """Create the simple responsive company list"""
        # Main container
        list_container = ttk.Frame(self.content_frame)
        list_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Create scrollable area
        canvas = tk.Canvas(list_container, highlightthickness=0, bg=self._get_theme_colors()['card'])
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
        self.company_list_frame = ttk.Frame(canvas)

        # Configure scrolling
        self.company_list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.company_list_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind mousewheel with error protection
        def _on_mousewheel(event):
            try:
                if canvas.winfo_exists():
                    canvas.yview_scroll((-1 * event.delta) if __import__("platform").system() == "Darwin" else int(-1 * (event.delta / 120)), "units")
            except (tk.TclError, AttributeError):
                # Canvas may have been destroyed, ignore the error
                pass
        canvas.bind("<MouseWheel>", _on_mousewheel)
        canvas.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units") if canvas.winfo_exists() else None)
        canvas.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units") if canvas.winfo_exists() else None)

        # Load companies
        self.load_simple_company_list()

    def load_simple_company_list(self):
        """Legacy method - redirects to optimized implementation"""
        # Redirect to new optimized method
        if hasattr(self, 'load_companies_optimized'):
            self.load_companies_optimized()
        else:
            # Fallback to original implementation if optimized version not available
            self.load_simple_company_list_original()

    def load_simple_company_list_original(self):
        """Original simple company list loading - kept as fallback"""
        # Clear existing content
        for widget in self.company_list_frame.winfo_children():
            widget.destroy()

        try:
            # Get all companies
            companies = self.company_registry.get_all_companies()

            # Get company metadata and sort by last accessed
            companies_data = []
            for company in companies:
                metadata = self.get_simple_company_metadata(company)
                if metadata:
                    companies_data.append(metadata)

            # Sort by last accessed (most recent first)
            companies_data.sort(key=lambda x: x.get('last_accessed', '1900-01-01'), reverse=True)

            if len(companies_data) == 0:
                self.show_empty_company_list()
            else:
                # Create header
                self.create_company_list_header(len(companies_data))

                # Create company items
                for company in companies_data:
                    self.create_simple_company_item(company)

        except Exception as e:
            logger.error(f"Error loading companies: {e}")
            self.show_company_list_error(str(e))

    def refresh_company_list(self):
        """Refresh the company list using optimized method"""
        if hasattr(self, 'load_companies_optimized'):
            self.load_companies_optimized()
        else:
            self.load_simple_company_list_original()

    def get_simple_company_metadata(self, company):
        """Get simple company metadata for list display"""
        try:
            db_file = company['db_filename']
            if not os.path.exists(db_file):
                return None

            # Get basic info
            company_data = {
                'name': company['name'],
                'ird_no': company.get('trd_no', 'Not set'),  # Use trd_no from registry
                'db_filename': db_file
            }

            # Get last accessed time
            try:
                with get_db_connection(db_file) as (conn, cursor):
                    cursor.execute("SELECT value FROM metadata WHERE key = 'last_accessed'")
                    result = cursor.fetchone()
                    if result:
                        company_data['last_accessed'] = result[0]
                    else:
                        # Use file modification time as fallback
                        file_stats = os.stat(db_file)
                        last_modified = datetime.fromtimestamp(file_stats.st_mtime)
                        company_data['last_accessed'] = last_modified.isoformat()
            except Exception:
                # Fallback to file modification time
                file_stats = os.stat(db_file)
                last_modified = datetime.fromtimestamp(file_stats.st_mtime)
                company_data['last_accessed'] = last_modified.isoformat()

            return company_data

        except Exception as e:
            logger.error(f"Error getting metadata for {company['name']}: {e}")
            return None

    def create_company_list_header(self, count):
        """Create header for company list"""
        header_frame = ttk.Frame(self.company_list_frame)
        header_frame.pack(fill="x", pady=(0, 15))

        # Count label
        count_text = f"{count} {'company' if count == 1 else 'companies'}"
        if count > 0:
            count_text += " (sorted by recent access)"

        count_label = ttk.Label(
            header_frame,
            text=count_text,
            font=("TkDefaultFont", 12, "bold"),
            bootstyle="secondary"
        )
        count_label.pack(side="left")

    def create_simple_company_item(self, company):
        """Create a simple company list item with just name and IRD"""
        # Main item container
        item_frame = ttk.Frame(self.company_list_frame)
        item_frame.pack(fill="x", pady=2)

        # Card with clean design
        card = ttk.Frame(item_frame, relief="solid", borderwidth=1)
        card.pack(fill="x", padx=5)

        # Content with proper padding
        content = ttk.Frame(card)
        content.pack(fill="x", padx=20, pady=12)

        # Company name (left side)
        name_label = ttk.Label(
            content,
            text=company['name'],
            font=("TkDefaultFont", 13, "bold"),
            bootstyle="info"
        )
        name_label.pack(side="left")

        # IRD number (right side)
        ird_label = ttk.Label(
            content,
            text=f"IRD: {company['ird_no']}",
            font=("TkDefaultFont", 11),
            bootstyle="secondary"
        )
        ird_label.pack(side="right")

        # Double-click functionality
        def on_double_click(event):
            self.open_company_from_list(company)

        # Bind double-click to all elements
        for widget in [card, content, name_label, ird_label]:
            widget.bind("<Double-Button-1>", on_double_click)

        # Hover effects
        def on_enter(event):
            card.configure(relief="solid", borderwidth=2)

        def on_leave(event):
            card.configure(relief="solid", borderwidth=1)

        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)

    def open_company_from_list(self, company):
        """Open company dashboard and update last accessed time"""
        try:
            # Update last accessed time
            self.update_company_last_accessed(company['db_filename'])

            # Open company dashboard (reuse existing method)
            self.open_company_dashboard_by_name(company['name'])

            # Refresh the list to update sorting
            self.load_simple_company_list()

        except Exception as e:
            logger.exception("Failed to open company")

            messagebox.showerror("Error", "Could not open company. Please try again.")

    def update_company_last_accessed(self, db_filename):
        """Update the last accessed time for a company"""
        try:
            with get_db_connection(db_filename) as (conn, cursor):

                # Update or insert last accessed time
                current_time = datetime.now().isoformat()
                cursor.execute("""
                    INSERT OR REPLACE INTO metadata (key, value)
                    VALUES ('last_accessed', ?)
                """, (current_time,))

                conn.commit()

        except Exception as e:
            logger.error(f"Error updating last accessed time: {e}")

    def show_empty_company_list(self):
        """Show empty state for company list"""
        empty_frame = ttk.Frame(self.company_list_frame)
        empty_frame.pack(fill="both", expand=True, pady=50)

        # Center content using place only (not mixed with pack)
        center_frame = ttk.Frame(empty_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="--",
            font=("TkDefaultFont", 24, "bold")
        ).pack(pady=(0, 20))

        # Message
        ttk.Label(
            center_frame,
            text="No companies found",
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="secondary"
        ).pack()

        ttk.Label(
            center_frame,
            text="Create companies in Company Management to see them here",
            font=("TkDefaultFont", 10),
            bootstyle="secondary"
        ).pack(pady=(10, 0))

    def show_company_list_error(self, error_message):
        """Show error state for company list"""
        error_frame = ttk.Frame(self.company_list_frame)
        error_frame.pack(fill="both", expand=True, pady=50)

        # Center content using place only (not mixed with pack)
        center_frame = ttk.Frame(error_frame)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Icon
        ttk.Label(
            center_frame,
            text="!",
            font=("TkDefaultFont", 48)
        ).pack(pady=(0, 20))

        # Message
        ttk.Label(
            center_frame,
            text="Error loading companies",
            font=("TkDefaultFont", 16, "bold"),
            bootstyle="danger"
        ).pack()

        ttk.Label(
            center_frame,
            text=error_message,
            font=("TkDefaultFont", 10),
            bootstyle="secondary"
        ).pack(pady=(10, 0))

    def create_category_management_section(self):
        """Create company category management section"""
        category_frame = ttk.Labelframe(self.content_frame, text="Company Categories", padding=15)
        category_frame.pack(fill="x", pady=(10, 0))

        # Category management description
        desc_label = ttk.Label(category_frame,
                               text="Manage company categories to organize your companies by type or industry.",
                               font=("TkDefaultFont", 10), bootstyle="secondary")
        desc_label.pack(anchor="w", pady=(0, 10))

        # Category management button
        manage_categories_btn = ttk.Button(category_frame, text="Manage Categories",
                                           command=self.show_category_management,
                                           bootstyle="info", width=20)
        manage_categories_btn.pack(anchor="w")

    def show_category_management(self):
        """Show company category management interface"""
        try:
            # Get the main application container
            main_app = self.parent

            # Create category management frame
            from view.company_category_management_frame import CompanyCategoryManagementFrame
            category_key = "company_category_management"

            if category_key in main_app.screens:
                # Remove existing category management frame
                main_app.remove_screen(category_key)

            # Create new category management frame
            category_frame = CompanyCategoryManagementFrame(
                main_app,
                self.db.users_db,
                lambda: main_app.show_screen("admin_dashboard")
            )
            main_app.add_screen(category_key, category_frame)

            # Show category management frame
            main_app.show_screen(category_key)

        except Exception as e:
            logger.exception("Failed to open category management")

            messagebox.showerror("Error", "Could not open category management. Please try again.")

    def create_company_summary(self):
        """Create company summary section"""
        summary_frame = ttk.Labelframe(self.content_frame, text="Company Overview",
                                       padding=15)
        summary_frame.pack(fill="x", pady=(0, 20))

        # Company statistics
        stats_grid = ttk.Frame(summary_frame)
        stats_grid.pack(fill="x")

        for i in range(3):
            stats_grid.grid_columnconfigure(i, weight=1)

        total_companies = self.get_company_count()
        active_companies = self.get_active_company_count()
        storage_used = self.get_storage_info()

        self.create_mini_stat(stats_grid, "Total Companies", str(total_companies), 0, 0)
        self.create_mini_stat(stats_grid, "Active Companies", str(active_companies), 0, 1)
        self.create_mini_stat(stats_grid, "Storage Used", storage_used, 0, 2)

    def create_company_actions(self):
        """Create company management actions"""
        actions_frame = ttk.Labelframe(self.content_frame, text="Company Actions",
                                       padding=15)
        actions_frame.pack(fill="x", pady=(0, 20))

        # Action buttons
        btn_frame = ttk.Frame(actions_frame)
        btn_frame.pack(fill="x")

        # Add company button
        add_btn = ttk.Button(btn_frame, text="Create New Company",
                             command=self.show_add_company_wizard,
                             bootstyle="success",
                             width=20)
        add_btn.pack(side="left", padx=(0, 10), pady=5)

        # Import company button
        import_btn = ttk.Button(btn_frame, text="Import Company",
                                command=self.import_company,
                                bootstyle="info-outline",
                                width=15)
        import_btn.pack(side="left", padx=(0, 10), pady=5)

        # Category management button
        category_btn = ttk.Button(btn_frame, text="Manage Categories",
                                  command=self.show_category_management,
                                  bootstyle="warning-outline",
                                  width=18)
        category_btn.pack(side="left", padx=(0, 10), pady=5)

        # Archive companies button
        archive_btn = ttk.Button(btn_frame, text="Archive Companies",
                                 command=self.archive_companies,
                                 bootstyle="secondary-outline",
                                 width=17)
        archive_btn.pack(side="left", padx=(0, 10), pady=5)

        # Category filter
        category_label = ttk.Label(btn_frame, text="Category:")
        category_label.pack(side="left", padx=(0, 5), pady=5)

        self.category_filter_var = tk.StringVar()
        category_combo = ttk.Combobox(btn_frame, textvariable=self.category_filter_var,
                                      width=15, state="readonly")
        category_combo.pack(side="left", padx=(0, 10), pady=5)
        self.category_filter_combo = category_combo

        # Apply filter button
        filter_btn = ttk.Button(btn_frame, text="Apply Filter",
                                command=self.apply_company_filters,
                                bootstyle="primary-outline",
                                width=12)
        filter_btn.pack(side="left", pady=5)

        # Initialize filter options
        self.load_filter_options()

    def create_company_list(self):
        """Create company list with modern card-based interface"""
        list_frame = ttk.Labelframe(self.content_frame, text="Company Databases",
                                    padding=15)
        list_frame.pack(fill="both", expand=True)

        # Instructions for companies
        instructions = ttk.Label(list_frame,
                                 text="Double-click on a company to open dashboard - Right-click for more options",
                                 font=("TkDefaultFont", 9), bootstyle="secondary",
                                 wraplength=800)
        instructions.pack(pady=(0, 10), anchor="w")

        # Search bar to filter company cards by name
        company_search_bar = ttk.Frame(list_frame)
        company_search_bar.pack(fill="x", pady=(0, 10))

        ttk.Label(company_search_bar, text="Search Companies:", font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 8))
        self.company_card_search_var = tk.StringVar()
        company_search_entry = ttk.Entry(company_search_bar, textvariable=self.company_card_search_var, width=30)
        company_search_entry.pack(side="left")
        company_search_entry.bind("<KeyRelease>", lambda e: self._filter_company_cards())

        clear_company_search_btn = ttk.Button(
            company_search_bar, text="Clear", bootstyle="secondary-outline", width=6,
            command=lambda: (self.company_card_search_var.set(""), self._filter_company_cards())
        )
        clear_company_search_btn.pack(side="left", padx=(8, 0))

        # Company cards container with responsive layout
        self.company_cards_container = ttk.Frame(list_frame)
        self.company_cards_container.pack(fill="both", expand=True, padx=10, pady=10)

        # Configure responsive grid - this will be updated dynamically
        self.company_cards_container.grid_columnconfigure(0, weight=1)
        self.company_cards_container.grid_columnconfigure(1, weight=1)
        self.company_cards_container.grid_rowconfigure(0, weight=1)

        # Create scrollable frame for better handling of many companies
        self.company_scrollable_frame = ttk.Frame(self.company_cards_container)
        self.company_scrollable_frame.grid(row=0, column=0, columnspan=2, sticky="nsew")

        # Configure scrollable frame grid
        for i in range(3):  # Support up to 3 columns
            self.company_scrollable_frame.grid_columnconfigure(i, weight=1)

        # Allow rows to expand
        for i in range(10):  # Support up to 10 rows
            self.company_scrollable_frame.grid_rowconfigure(i, weight=1)

        self.company_frame = self.company_scrollable_frame

        # Load companies
        self.load_companies()

    def get_active_company_count(self):
        """Get number of active companies from registry"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()
            # Count only companies with existing database files
            active_count = 0
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"
                if os.path.exists(db_file):
                    active_count += 1
            return active_count
        except Exception as e:
            logger.error(f"Error getting active company count: {e}")
            return 0

    def load_companies(self):
        """Load companies into card-based interface using filters"""
        # Ensure company_frame is valid, reinitialize section if needed
        if not self._is_widget_valid('company_frame'):
            if not self._ensure_section_initialized('companies', 'company_frame'):
                # Cannot initialize, silently return (section not active)
                return

        # Initialize filter options if they exist
        if hasattr(self, 'category_filter_var'):
            # Load filter options (in case new categories were added)
            self.load_filter_options()

            # Reset filters to show all companies
            self.category_filter_var.set("All Categories")

            # Clear any stored filters
            self.current_category_filter = "All Categories"

            # Load all companies
            self._load_companies_with_filters()
        else:
            # Fallback to original loading method if filters not initialized yet
            self._load_companies_fallback()

    def _load_companies_fallback(self):
        """Fallback method to load companies without filters - now uses registry"""
        # Validate widget before accessing
        if not self._is_widget_valid('company_frame'):
            return

        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()

        try:
            # Use registry instead of file listing
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            # Filter to only companies with existing database files
            valid_companies = []
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"
                if os.path.exists(db_file):
                    valid_companies.append(company)

            # Calculate optimal number of columns based on company count and available space
            company_count = len(valid_companies)
            if company_count <= 2:
                cols_per_row = company_count if company_count > 0 else 1
            elif company_count <= 4:
                cols_per_row = 2
            elif company_count <= 9:
                cols_per_row = 3
            else:
                cols_per_row = 3

            # Configure grid for responsive cards
            for i in range(cols_per_row):
                self.company_frame.grid_columnconfigure(i, weight=1)

            row = 0
            col = 0

            for company in valid_companies:
                # Create company card using registry data
                if self.create_company_card_from_registry(company, row, col):
                    col += 1
                    if col >= cols_per_row:
                        col = 0
                        row += 1

        except Exception as e:
            logger.exception("Failed to load companies")

            messagebox.showerror("Error", "Could not load companies. Please try again.")

    def _filter_company_cards(self):
        """Filter displayed company cards based on the company card search entry."""
        query = getattr(self, 'company_card_search_var', None)
        query_text = query.get().strip().lower() if query else ""

        if not self._is_widget_valid('company_frame'):
            return

        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()

        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            # Filter to only companies with existing database files
            valid_companies = []
            for company in companies:
                company_name = company['name']
                db_file = f"{company_name.lower().replace(' ', '_')}.db"
                if os.path.exists(db_file):
                    valid_companies.append(company)

            # Apply name search filter
            if query_text:
                valid_companies = [c for c in valid_companies if query_text in c['name'].lower()]

            company_count = len(valid_companies)
            if company_count <= 2:
                cols_per_row = company_count if company_count > 0 else 1
            elif company_count <= 4:
                cols_per_row = 2
            elif company_count <= 9:
                cols_per_row = 3
            else:
                cols_per_row = 3

            for i in range(cols_per_row):
                self.company_frame.grid_columnconfigure(i, weight=1)

            row = 0
            col = 0
            for company in valid_companies:
                if self.create_company_card_from_registry(company, row, col):
                    col += 1
                    if col >= cols_per_row:
                        col = 0
                        row += 1

            if not valid_companies:
                no_results = ttk.Label(self.company_frame, text="No companies match the search.",
                                       font=("TkDefaultFont", 10), bootstyle="secondary")
                no_results.grid(row=0, column=0, pady=20)

        except Exception as e:
            logger.exception("Failed to filter companies")

            messagebox.showerror("Error", "Could not filter companies. Please try again.")

    def create_company_card(self, company_name, created_date, db_size, tx_count, row, col,
                           company_status=None, last_accessed=None):
        """Create a company card widget.

        company_status: optional tuple (status_text: str, color: str).
        If None, defaults to ("Active", "#006400").
        last_accessed: optional string for last accessed date display.
        """
        # Get company currency
        company_currency = self.get_company_currency(company_name)

        # Get company category information
        category_info = self.get_company_category(company_name)

        # Create a subtle background color based on category
        card_bg_color = self.get_subtle_category_color(category_info)

        # Main card frame with category-based background using ttk with custom style
        # Create custom styles for this card with the background color
        style = ttk.Style()
        card_style = f"CategoryCard{row}{col}.TFrame"
        inner_style = f"CategoryCardInner{row}{col}.TFrame"
        label_style = f"CategoryCard{row}{col}.TLabel"
        try:
            # Card outer frame has border
            style.configure(card_style, background=card_bg_color, relief="raised", borderwidth=1)
            # Inner frames have no border, just background color
            style.configure(inner_style, background=card_bg_color)
            style.configure(label_style, background=card_bg_color)
        except Exception:
            card_style = "AdminCard.TFrame"
            inner_style = "TFrame"
            label_style = "TLabel"

        card_frame = ttk.Frame(self.company_frame, style=card_style, padding=20)
        card_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

        # Set minimum size for proper visibility - compact width with icon buttons
        card_frame.configure(width=340, height=200)
        card_frame.grid_propagate(False)

        # Company header - use inner style (no border)
        header_frame = ttk.Frame(card_frame, style=inner_style)
        header_frame.pack(fill="x", pady=(0, 15))

        # Company icon with category indicator
        icon_frame = ttk.Frame(header_frame, style=inner_style)
        icon_frame.pack(side="left")

        # Company avatar — colored circle with initial (stable hash for consistent color)
        import hashlib
        _co_colors = ['#0078D4', '#1ABC9C', '#8E44AD', '#E67E22', '#2ECC71', '#E74C3C']
        _co_stable = int(hashlib.md5(company_name.encode()).hexdigest(), 16)
        _co_color = _co_colors[_co_stable % len(_co_colors)]
        _co_initial = company_name[0].upper() if company_name else "C"
        _avatar = tk.Canvas(icon_frame, width=36, height=36, highlightthickness=0,
                            bg=card_bg_color)
        _avatar.pack()
        _avatar.create_oval(2, 2, 34, 34, fill=_co_color, outline=_co_color)
        _avatar.create_text(18, 18, text=_co_initial, fill="white",
                            font=("TkDefaultFont", 14, "bold"))

        # Category color indicator (small circle) - now more prominent since card has subtle background
        if category_info:
            category_indicator = ttk.Label(icon_frame, text="●",
                                           font=("TkDefaultFont", 12),
                                           foreground=category_info['color'],
                                           style=label_style)
            category_indicator.pack(pady=(2, 0))

        # Company info
        info_frame = ttk.Frame(header_frame, style=inner_style)
        info_frame.pack(side="left", fill="x", expand=True, padx=(15, 0))

        # Company name
        name_label = ttk.Label(info_frame, text=company_name,
                               font=("TkDefaultFont", 14, "bold"), style=label_style)
        name_label.pack(anchor="w")

        # Category (if available)
        if category_info:
            category_label = ttk.Label(info_frame, text=f"Category: {category_info['name']}",
                                       font=("TkDefaultFont", 9), foreground=category_info['color'],
                                       style=label_style)
            category_label.pack(anchor="w")

        # Status — use provided status tuple or default to Active (DB file is accessible)
        _comp_status_text, _comp_status_color = (company_status if company_status
                                                 else ("Active", "#006400"))
        status_label = ttk.Label(info_frame, text=f"Status: {_comp_status_text}",
                                 font=("TkDefaultFont", 10), foreground=_comp_status_color,
                                 style=label_style)
        status_label.pack(anchor="w")

        # Created date
        created_label = ttk.Label(info_frame, text=f"Created: {created_date}",
                                  font=("TkDefaultFont", 9), style=label_style)
        created_label.pack(anchor="w")

        # Statistics
        stats_frame = ttk.Frame(card_frame, style=inner_style)
        stats_frame.pack(fill="x", pady=(0, 15))

        # Stats grid
        stats_grid = ttk.Frame(stats_frame, style=inner_style)
        stats_grid.pack(fill="x")

        # Configure stats grid - now 4 columns to include currency
        stats_grid.grid_columnconfigure(0, weight=1)
        stats_grid.grid_columnconfigure(1, weight=1)
        stats_grid.grid_columnconfigure(2, weight=1)
        stats_grid.grid_columnconfigure(3, weight=1)

        # Database size
        size_frame = ttk.Frame(stats_grid, style=inner_style)
        size_frame.grid(row=0, column=0, sticky="w")

        ttk.Label(size_frame, text="-", font=("TkDefaultFont", 10, "bold"), style=label_style).pack(side="left")
        ttk.Label(size_frame, text=f"Size: {db_size}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Transaction count
        tx_frame = ttk.Frame(stats_grid, style=inner_style)
        tx_frame.grid(row=0, column=1, sticky="w")

        ttk.Label(tx_frame, text="-", font=("TkDefaultFont", 10, "bold"), style=label_style).pack(side="left")
        ttk.Label(tx_frame, text=f"Transactions: {tx_count}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Currency
        currency_frame = ttk.Frame(stats_grid, style=inner_style)
        currency_frame.grid(row=0, column=2, sticky="w")

        ttk.Label(currency_frame, text="-", font=("TkDefaultFont", 10, "bold"), style=label_style).pack(side="left")
        ttk.Label(currency_frame, text=f"Currency: {company_currency}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Last access
        access_frame = ttk.Frame(stats_grid, style=inner_style)
        access_frame.grid(row=0, column=3, sticky="w")

        last_text = last_accessed if last_accessed else "Unknown"
        ttk.Label(access_frame, text="-", font=("TkDefaultFont", 10, "bold"), style=label_style).pack(side="left")
        ttk.Label(access_frame, text=f"Last: {last_text}",
                  font=("TkDefaultFont", 9), style=label_style).pack(side="left", padx=(5, 0))

        # Action buttons - clean layout with main button + icon buttons
        button_frame = ttk.Frame(card_frame, style=inner_style)
        button_frame.pack(fill="x")

        # Open dashboard button - main action button
        open_btn = ttk.Button(button_frame, text="Open Dashboard",
                              command=lambda: self.open_company_dashboard_by_name(company_name),
                              bootstyle="success", width=16)
        open_btn.pack(side="left", padx=(0, 10))

        # Icon buttons container (right side)
        icon_btn_frame = ttk.Frame(button_frame, style=inner_style)
        icon_btn_frame.pack(side="left", padx=(5, 0))

        # Load icons for buttons (using 'button' size = 16x16)
        edit_icon = self.icon_manager.get_icon('edit', 'button')
        backup_icon = self.icon_manager.get_icon('backup', 'button')
        export_icon = self.icon_manager.get_icon('export', 'button')
        delete_icon = self.icon_manager.get_icon('delete', 'button')

        # Edit button with icon
        edit_btn = ttk.Button(icon_btn_frame, image=edit_icon if edit_icon else None,
                              text="" if edit_icon else "Edit",
                              command=lambda: self.edit_company_by_name(company_name),
                              bootstyle="info-outline", width=3)
        if edit_icon:
            edit_btn.image = edit_icon
        edit_btn.pack(side="left", padx=(0, 5))
        add_tooltip(edit_btn, "Edit Company")

        # Export button with icon — portable .cbx export
        export_btn = ttk.Button(icon_btn_frame, image=export_icon if export_icon else None,
                                text="" if export_icon else "Export",
                                command=lambda: self.export_company_by_name(company_name),
                                bootstyle="secondary-outline", width=3)
        if export_icon:
            export_btn.image = export_icon
        export_btn.pack(side="left", padx=(0, 5))
        add_tooltip(export_btn, "Export Company (.cbx)")

        # Delete button with icon
        delete_btn = ttk.Button(icon_btn_frame, image=delete_icon if delete_icon else None,
                                text="" if delete_icon else "Del",
                                command=lambda: self.delete_company_by_name(company_name),
                                bootstyle="danger-outline", width=3)
        if delete_icon:
            delete_btn.image = delete_icon
        delete_btn.pack(side="left")
        add_tooltip(delete_btn, "Delete Company")

        # Bind double-click to open dashboard
        card_frame.bind("<Double-Button-1>", lambda e: self.open_company_dashboard_by_name(company_name))

        # Bind right-click to context menu
        card_frame.bind("<Button-3>", lambda e: self.show_company_context_menu_by_name(e, company_name))

    def get_company_category(self, company_name):
        """Get company category information"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            company_info = company_registry.get_company_by_name(company_name)

            if company_info and company_info.get('category_name'):
                return {
                    'name': company_info['category_name'],
                    'color': company_info.get('category_color', '#3498db')
                }
            return None
        except Exception as e:
            logger.error(f"Error getting company category: {e}")
            return None

    def get_subtle_category_color(self, category_info):
        """Convert category color to a subtle background shade (theme-aware)"""
        is_dark = self._is_dark_theme()
        default_color = self._get_theme_colors()['card']

        if not category_info:
            return default_color

        try:
            # Get the category color
            color = category_info['color']

            # Convert hex to RGB
            if color.startswith('#'):
                color = color[1:]

            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)

            if is_dark:
                # Dark theme: mix with dark background (90% dark, 10% color)
                r = int(r * 0.10 + 52 * 0.90)
                g = int(g * 0.10 + 58 * 0.90)
                b = int(b * 0.10 + 64 * 0.90)
            else:
                # Light theme: mix with white (95% white, 5% color)
                r = int(r * 0.05 + 255 * 0.95)
                g = int(g * 0.05 + 255 * 0.95)
                b = int(b * 0.05 + 255 * 0.95)

            return f"#{r:02x}{g:02x}{b:02x}"

        except Exception:
            return default_color

    def load_filter_options(self):
        """Load filter options for categories"""
        try:
            # Load categories
            from model.company_category import CompanyCategory
            category_model = CompanyCategory(self.db.users_db)
            categories = category_model.get_all_categories()

            category_options = ["All Categories"] + [cat['name'] for cat in categories]
            self.category_filter_combo['values'] = category_options
            self.category_filter_var.set("All Categories")

        except Exception as e:
            logger.error(f"Error loading filter options: {e}")

    def apply_company_filters(self):
        """Apply filter criteria to company list"""
        try:
            # Get filter criteria
            category_filter = self.category_filter_var.get()

            # Store current filters for use in load_companies
            self.current_category_filter = category_filter

            # Reload companies with filters applied
            self._load_companies_with_filters()

        except Exception as e:
            logger.error(f"Error applying filters: {e}")
            messagebox.showerror("Error", "Could not apply filters. Please try again.")

    def _load_companies_with_filters(self):
        """Load companies with current filters applied"""
        try:
            # Get all companies from registry
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            # Apply filters
            filtered_companies = []
            for company in companies:
                # Category filter
                if hasattr(self, 'current_category_filter') and self.current_category_filter != "All Categories":
                    if company.get('category_name') != self.current_category_filter:
                        continue

                filtered_companies.append(company)

            # Use the existing fallback method but with filtered companies
            self._display_companies_from_registry(filtered_companies, len(companies))

        except Exception as e:
            logger.error(f"Error loading companies with filters: {e}")
            # Fallback to original method
            self._load_companies_fallback()

    def _display_companies_from_registry(self, companies, total_count):
        """Display companies from registry data"""
        # Validate widget before accessing
        if not self._is_widget_valid('company_frame'):
            return

        # Clear existing cards
        for widget in self.company_frame.winfo_children():
            widget.destroy()

        if not companies:
            # No results
            no_results_label = ttk.Label(self.company_frame,
                                         text="No companies match the current filters",
                                         font=("TkDefaultFont", 12), bootstyle="secondary")
            no_results_label.pack(pady=50)
            return

        # Calculate grid layout
        company_count = len(companies)
        if company_count <= 2:
            cols_per_row = company_count if company_count > 0 else 1
        elif company_count <= 4:
            cols_per_row = 2
        else:
            cols_per_row = 3

        # Configure grid
        for i in range(cols_per_row):
            self.company_frame.grid_columnconfigure(i, weight=1)

        # Display companies (only those with existing database files)
        row = 0
        col = 0
        cards_created = 0
        for company in companies:
            # Create company card using registry data (only if database exists)
            if self.create_company_card_from_registry(company, row, col):
                cards_created += 1
                col += 1
                if col >= cols_per_row:
                    col = 0
                    row += 1

        # Update status and show message if some companies were skipped
        if cards_created < len(companies):
            skipped_count = len(companies) - cards_created
            logger.info(f"Displaying {cards_created} companies, skipped {skipped_count} (missing database files)")
            # Optionally show a message to user about cleanup
            if skipped_count > 0:
                self.cleanup_orphaned_registry_entries()
        else:
            logger.info(f"Displaying {cards_created} of {total_count} companies")

    def create_company_card_from_registry(self, company, row, col):
        """Create company card from registry data - only if database file exists"""
        try:
            company_name = company['name']
            # Check if database file exists
            db_file = f"{company_name.lower().replace(' ', '_')}.db"

            # Only create card if database file exists
            if not os.path.exists(db_file):
                logger.warning(f"Warning: Database file {db_file} not found for company {company_name}")
                return False  # Don't create card for non-existent database

            # Get company stats
            db_size = "Unknown"
            tx_count = 0

            # Try to get actual stats
            try:
                db_size = f"{os.path.getsize(db_file) / (1024*1024):.1f} MB"

                # Get transaction count
                with get_db_connection(db_file) as (conn, cursor):
                    cursor.execute("SELECT COUNT(*) FROM transactions")
                    tx_count = cursor.fetchone()[0]
            except Exception as e:
                logger.error(f"Error getting stats for {company_name}: {e}")
                # Still create card but with default values

            # Create the card using existing method
            # Use created_at field from registry, format it properly
            created_date = company.get('created_at', 'Unknown')
            if created_date and created_date != 'Unknown':
                try:
                    # Parse and format the date
                    from datetime import datetime
                    if isinstance(created_date, str):
                        # Try to parse the date string
                        dt = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                        created_date = dt.strftime('%Y-%m-%d')
                except Exception:
                    created_date = 'Unknown'

            # Compute company status: db file exists (already confirmed above),
            # try a quick connectivity check to determine "Active" vs "Error"
            _db_accessible = True
            try:
                with get_db_connection(db_file, timeout=3) as (_test_conn, _test_cursor):
                    _test_cursor.execute("SELECT 1")
            except Exception:
                _db_accessible = False

            _company_status = ("Active", "#006400") if _db_accessible else ("DB Error", "#8b0000")

            # Get last accessed date from company metadata
            _last_accessed_text = "Unknown"
            try:
                with get_db_connection(db_file) as (_meta_conn, _meta_cursor):
                    _meta_cursor.execute("SELECT value FROM metadata WHERE key='last_accessed'")
                    _meta_row = _meta_cursor.fetchone()
                    if _meta_row:
                        _last_accessed_text = self.format_last_accessed(_meta_row[0])
            except Exception:
                pass

            self.create_company_card(company['name'], created_date,
                                     db_size, tx_count, row, col,
                                     company_status=_company_status,
                                     last_accessed=_last_accessed_text)
            return True  # Card created successfully

        except Exception as e:
            logger.error(f"Error creating company card from registry: {e}")
            return False  # Card creation failed

    def cleanup_orphaned_registry_entries(self):
        """Remove registry entries for companies whose database files don't exist"""
        try:
            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies = company_registry.get_all_companies()

            orphaned_companies = []
            for company in companies:
                db_file = company.get('db_filename')
                if not db_file or not os.path.exists(db_file):
                    orphaned_companies.append(company)

            if orphaned_companies:
                logger.info(f"Found {len(orphaned_companies)} orphaned registry entries")
                for company in orphaned_companies:
                    try:
                        company_registry.delete_company(company['id'])
                        logger.info(f"Removed orphaned registry entry for: {company['name']}")
                    except Exception as e:
                        logger.error(f"Error removing orphaned entry for {company['name']}: {e}")

                # Update sidebar stats after cleanup
                self.update_sidebar_stats()

        except Exception as e:
            logger.error(f"Error during registry cleanup: {e}")

    def open_company_dashboard_by_name(self, company_name):
        """Open company dashboard by name using main app system"""
        try:
            # Use the main app reference if available
            if self.main_app and hasattr(self.main_app, 'open_company'):
                self.main_app.open_company(company_name)
                return

            # Fallback to window approach but with proper navigation
            company_db_path = self.db.get_company_db_path(company_name)

            from view.company_frame import CompanyFrame
            from model.transaction import TransactionManager

            transaction_manager = TransactionManager(company_db_path)

            dashboard_window = tk.Toplevel(self)
            dashboard_window.title(f"Company Dashboard - {company_name}")
            dashboard_window.geometry("1024x700")
            dashboard_window.minsize(600, 400)
            # Maximize window (platform-safe)
            if sys.platform == "win32":
                dashboard_window.state("zoomed")
            else:
                try:
                    dashboard_window.attributes("-zoomed", True)
                except tk.TclError:
                    dashboard_window.geometry(f"{dashboard_window.winfo_screenwidth()}x{dashboard_window.winfo_screenheight()}+0+0")

            def close_callback():
                self.focus_set()
                dashboard_window.destroy()

            dashboard_window.protocol("WM_DELETE_WINDOW", close_callback)
            dashboard_window.bind("<Escape>", lambda e: close_callback())

            company_frame = CompanyFrame(dashboard_window, company_name, transaction_manager, close_callback)
            company_frame.pack(fill="both", expand=True)

        except Exception as e:
            logger.exception("Failed to open company dashboard")

            messagebox.showerror("Error", "Could not open company dashboard. Please try again.")

    def edit_company_by_name(self, company_name):
        """Edit company by name"""
        from view.admin.dialogs import CompanyEditDialog
        dialog = CompanyEditDialog(self, self.db, company_name)
        dialog.show()

        if dialog.result:
            # Force refresh the company list to show updated categories
            self.after_idle(self.load_companies)
            # Also refresh the sidebar stats
            self.after_idle(self.update_sidebar_stats)

    def backup_company_by_name(self, company_name):
        """Backup company by name"""
        from view.admin.dialogs import CompanyBackupDialog
        dialog = CompanyBackupDialog(self, company_name)
        dialog.show()

    def _delete_company_completely(self, company_name):
        """Delete a company's database file and registry entry.

        Resolves the filename from the registry's own db_filename column
        rather than re-deriving it by guessing name.lower().replace(' ',
        '_') + '.db' - that guess can drift from the real filename (the
        sanitizer used at company-creation time is a separate code path),
        which previously let the registry entry get deleted while the real
        .db file (with all transactions) silently survived, orphaned on
        disk, or vice versa.

        Returns (success: bool, message: str). success is True whenever the
        registry entry was resolved and removed; the message says whether
        the on-disk file was actually found and deleted, or was already
        missing, so callers never report "deleted successfully" for data
        that was never touched.
        """
        from model.company_registry import CompanyRegistry
        company_registry = CompanyRegistry(self.db.users_db)
        company = company_registry.get_company_by_name(company_name)

        if not company:
            return False, f"Company '{company_name}' not found in registry."

        db_filename = company.get('db_filename')
        file_existed = bool(db_filename) and os.path.exists(db_filename)

        if file_existed:
            os.remove(db_filename)
            logger.info(f"Deleted database file: {db_filename}")
        else:
            logger.warning(
                f"Database file not found for '{company_name}' "
                f"(registry db_filename={db_filename!r})"
            )

        company_registry.delete_company(company['id'])
        logger.info(f"Removed company '{company_name}' from registry")

        if file_existed:
            return True, f"Company '{company_name}' deleted successfully!"
        return True, (
            f"Company '{company_name}' was removed from the list, but its "
            f"database file was already missing on disk - no data was deleted."
        )

    def delete_company_by_name(self, company_name):
        """Delete company by name - removes both database file and registry entry"""

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Deletion",
                               f"Are you sure you want to delete company '{company_name}'?\n\n" +
                               "This will permanently delete all company data including:\n" +
                               "• All transactions\n• All accounts\n• All invoices\n• All reports\n\n" +
                               "This action cannot be undone!"):
            try:
                success, message = self._delete_company_completely(company_name)
                if success:
                    messagebox.showinfo("Success", message)
                else:
                    messagebox.showerror("Error", message)
                self.load_companies()
                self.update_sidebar_stats()

            except Exception as e:
                logger.exception("Failed to delete company")

                messagebox.showerror("Error", "Could not delete company. Please try again.")

    def show_company_context_menu_by_name(self, event, company_name):
        """Show context menu for specific company"""
        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Open Dashboard",
                                 command=lambda: self.open_company_dashboard_by_name(company_name))
        context_menu.add_command(label="Edit Company", command=lambda: self.edit_company_by_name(company_name))
        context_menu.add_command(label="Delete Company", command=lambda: self.delete_company_by_name(company_name))
        context_menu.add_separator()
        context_menu.add_command(label="Export Company (.cbx)", command=lambda: self.export_company_by_name(company_name))

        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h

        # Show context menu
        try:
            context_menu.tk_popup(x, y)
        finally:
            context_menu.grab_release()

    def show_add_company_wizard(self):
        """Show company creation wizard"""
        from view.admin.dialogs import CompanyWizardDialog
        dialog = CompanyWizardDialog(self, self.db)
        dialog.show()

        if dialog.result:
            self.load_companies()
            self.update_sidebar_stats()
            # Refresh overview stats if the overview section is currently shown
            if self.current_section == "overview":
                self._refresh_overview_stats()

    def import_company(self):
        """Import complete company data from another user"""
        try:
            from tkinter import filedialog, simpledialog
            from utils.company_export_import import CompanyExportImport

            # Ask user to select import file
            import_path = filedialog.askopenfilename(
                title="Import Company Data",
                filetypes=[
                    ("Cashbook Export Files", "*.cbx"),
                    ("ZIP Files", "*.zip"),
                    ("All Files", "*.*")
                ]
            )

            if not import_path:
                return  # User cancelled

            # Validate the import file first
            temp_importer = CompanyExportImport("")  # Empty path for validation
            validation_result = temp_importer.validate_export_file(import_path)

            if not validation_result['valid']:
                messagebox.showerror(
                    "Invalid Import File",
                    f"The selected file is not a valid company export:\n{validation_result['error']}"
                )
                return

            # Show import preview
            metadata = validation_result['metadata']
            preview_message = (
                f"Company Export File Information:\n\n"
                f"Company Name: {metadata['company_name']}\n"
                f"Export Date: {metadata['export_date']}\n"
                f"Total Records: {metadata['total_records']}\n"
                f"Total Tables: {metadata['total_tables']}\n\n"
                f"Do you want to import this company data?"
            )

            if not messagebox.askyesno("Confirm Import", preview_message):
                return

            # Ask for new company name (optional)
            new_name = simpledialog.askstring(
                "Company Name",
                f"Enter name for imported company:\n(Leave empty to use: {metadata['company_name']})",
                initialvalue=metadata['company_name']
            )

            if new_name is None:  # User cancelled
                return

            # Show progress dialog
            progress = ProcessingDialog(self, "Importing Company Data", "Importing company data...")

            # Perform import
            importer = CompanyExportImport("")  # Empty path for import
            result = importer.import_company(import_path, new_name)

            progress.close()

            if result['success']:
                messagebox.showinfo(
                    "Import Successful",
                    f"Company data imported successfully!\n\n"
                    f"Company: {result['company_name']}\n"
                    f"Records imported: {result['import_results']['total_imported']}\n"
                    f"Tables imported: {result['import_results']['tables_imported']}\n\n"
                    f"The imported company is now available in the company list."
                )
                # Refresh the company list to show the new company
                self.load_companies()
                self.update_sidebar_stats()
            else:
                messagebox.showerror(
                    "Import Failed",
                    f"Failed to import company data:\n{result['message']}"
                )

        except ImportError:
            messagebox.showerror(
                "Error",
                "The import functionality is not available. Please ensure all required modules are installed."
            )
        except Exception as e:
            logger.exception("An error occurred during import")

            messagebox.showerror("Import Error", "Could not import data. Please check the file and try again.")

    @staticmethod
    def _find_archive_candidates(company_registry, cutoff_date):
        """Return registered companies whose db file exists and is older
        than cutoff_date. Sources candidates from the registry's own
        db_filename + real file mtime, not a filename guess - company
        files are named "<slug>.db" with no 'company_' substring in the
        real naming convention (main.py / dialogs.py), so the old
        os.walk + "'company_' in file" check matched nothing, ever.
        """
        candidates = []
        for company in company_registry.get_all_companies():
            db_filename = company.get('db_filename')
            if not db_filename or not os.path.exists(db_filename):
                continue
            try:
                mod_time = datetime.fromtimestamp(os.path.getmtime(db_filename))
                if mod_time < cutoff_date:
                    candidates.append(company)
            except OSError:
                pass
        return candidates

    def archive_companies(self):
        """Archive old companies"""
        try:
            import os
            import shutil
            from datetime import datetime, timedelta

            dialog = create_modal_dialog(self, "Archive Companies", 400, 200)

            # Content frame
            content = ttk.Frame(dialog, padding=20)
            content.pack(fill="both", expand=True)

            ttk.Label(content, text="Archive companies older than how many days?",
                      font=("TkDefaultFont", 11)).pack(pady=(0, 5))
            ttk.Label(content, text="(Companies not accessed for this period will be archived)",
                      font=("TkDefaultFont", 9), bootstyle="secondary").pack(pady=(0, 15))

            # Days input
            days_var = tk.StringVar(value="365")
            days_entry = ttk.Entry(content, textvariable=days_var, width=10, font=("TkDefaultFont", 12))
            days_entry.pack(pady=(0, 20))
            days_entry.focus_set()
            days_entry.select_range(0, tk.END)

            result = {'days': None}

            def on_ok():
                try:
                    days = int(days_var.get())
                    if 30 <= days <= 3650:
                        result['days'] = days
                        dialog.destroy()
                    else:
                        messagebox.showwarning("Invalid Input", "Please enter a value between 30 and 3650 days.")
                except ValueError:
                    messagebox.showwarning("Invalid Input", "Please enter a valid number.")

            def on_cancel():
                dialog.destroy()

            # Button frame
            btn_frame = ttk.Frame(content)
            btn_frame.pack(fill="x")

            ttk.Button(btn_frame, text="Archive", command=on_ok,
                       bootstyle="primary", width=12).pack(side="left", padx=(0, 10))
            ttk.Button(btn_frame, text="Cancel", command=on_cancel,
                       bootstyle="secondary-outline", width=12).pack(side="left")

            # Handle Enter key
            dialog.bind('<Return>', lambda e: on_ok())
            dialog.bind('<Escape>', lambda e: on_cancel())

            dialog.wait_window()
            days_old = result['days']

            if not days_old:
                return

            # Create archive directory
            archive_dir = "archived_companies"
            os.makedirs(archive_dir, exist_ok=True)

            # Get cutoff date
            cutoff_date = datetime.now() - timedelta(days=days_old)

            from model.company_registry import CompanyRegistry
            company_registry = CompanyRegistry(self.db.users_db)
            companies_to_archive = self._find_archive_candidates(company_registry, cutoff_date)

            if not companies_to_archive:
                messagebox.showinfo("Archive Complete", f"No companies found older than {days_old} days.")
                return

            # Confirm archiving
            if not messagebox.askyesno("Confirm Archive",
                                       f"Found {len(companies_to_archive)} companies to archive.\n"
                                       f"These will be moved to '{archive_dir}' folder. Continue?"):
                return

            # Archive companies. The registry's db_filename is updated to
            # the new location (not deleted) so the entry stays consistent
            # with an on-disk file, instead of becoming an orphaned
            # registry row pointing at a path that no longer exists.
            archived_count = 0
            for company in companies_to_archive:
                company_file = company['db_filename']
                try:
                    filename = os.path.basename(company_file)
                    archive_path = os.path.join(archive_dir, filename)
                    shutil.move(company_file, archive_path)
                    company_registry.update_company(company['id'], db_filename=archive_path)
                    archived_count += 1
                except Exception as e:
                    logger.error(f"Failed to archive {company_file}: {e}")

            messagebox.showinfo("Archive Complete",
                                f"Successfully archived {archived_count} companies to '{archive_dir}' folder.")

            # Refresh company list
            self.load_companies()

        except Exception as e:
            logger.exception("Failed to archive companies")

            messagebox.showerror("Archive Error", "Could not archive companies. Please try again.")

    def export_database_for_debugging(self, company_name):
        """Export company database for debugging purposes"""
        try:
            from tkinter import filedialog
            import shutil
            import datetime

            # Get the database file path
            db_filename = f"{company_name.lower().replace(' ', '_')}.db"
            db_path = os.path.join(os.getcwd(), db_filename)

            if not os.path.exists(db_path):
                messagebox.showerror("Error", f"Database file not found: {db_filename}")
                return

            # Ask user where to save the export
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{company_name}_database_export_{timestamp}.db"

            export_path = filedialog.asksaveasfilename(
                title="Export Database for Debugging",
                defaultextension=".db",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")],
                initialfile=default_filename
            )

            if export_path:
                # Copy the database file
                shutil.copy2(db_path, export_path)

                # Get database info for the user
                db_size = os.path.getsize(export_path)
                db_size_mb = db_size / (1024 * 1024)

                messagebox.showinfo(
                    "Export Complete",
                    f"Database exported successfully!\n\n"
                    f"File: {os.path.basename(export_path)}\n"
                    f"Location: {export_path}\n"
                    f"Size: {db_size_mb:.2f} MB\n\n"
                    f"You can now share this file for debugging purposes."
                )

        except Exception as e:
            logger.exception("Failed to export database")

            messagebox.showerror("Export Error", "Could not export database. Please try again.")

    def export_database_selected_company(self):
        """Export database for selected company from context menu"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to export.")
            return

        # Get company name from tree
        company_name = self.company_tree.item(selection[0], "values")[0]
        self.export_database_for_debugging(company_name)

    def show_company_context_menu(self, event):
        """Show context menu for company management"""
        # Get selected item
        selection = self.company_tree.selection()
        if not selection:
            return

        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(label="Open Company Dashboard", command=self.open_company_dashboard)
        context_menu.add_command(label="Edit Company", command=self.edit_selected_company)
        context_menu.add_command(label="Delete Company", command=self.delete_selected_company)
        context_menu.add_separator()
        context_menu.add_command(label="Export Company (.cbx)", command=self.export_selected_company)

        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h

        # Show context menu
        try:
            context_menu.tk_popup(x, y)
        finally:
            context_menu.grab_release()

    def open_company_details(self, event):
        """Open company dashboard when double-clicked"""
        self.open_company_dashboard()

    def open_company_dashboard(self):
        """Open company dashboard"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to open.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        try:
            # Get company database path
            company_db_path = self.db.get_company_db_path(company_name)

            # Import necessary modules
            from view.company_frame import CompanyFrame
            from model.transaction import TransactionManager

            # Create transaction manager for the company
            transaction_manager = TransactionManager(company_db_path)

            # Create new window for company dashboard
            dashboard_window = tk.Toplevel(self)
            dashboard_window.title(f"Company Dashboard - {company_name}")
            dashboard_window.geometry("1024x700")
            dashboard_window.minsize(600, 400)

            def close_callback():
                self.focus_set()
                dashboard_window.destroy()

            dashboard_window.protocol("WM_DELETE_WINDOW", close_callback)
            dashboard_window.bind("<Escape>", lambda e: close_callback())

            # Create company frame
            company_frame = CompanyFrame(dashboard_window, company_name, transaction_manager, close_callback)
            company_frame.pack(fill="both", expand=True)

        except Exception as e:
            logger.exception("Failed to open company dashboard")

            messagebox.showerror("Error", "Could not open company dashboard. Please try again.")

    def edit_selected_company(self):
        """Edit selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to edit.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        # Open edit dialog
        from view.admin.dialogs import CompanyEditDialog
        dialog = CompanyEditDialog(self, self.db, company_name)
        dialog.show()

        if dialog.result:
            self.load_companies()

    def delete_selected_company(self):
        """Delete selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to delete.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        # Confirm deletion

        if not SettingsManager().should_confirm_delete() or messagebox.askyesno("Confirm Deletion",
                               f"Are you sure you want to delete company '{company_name}'?\n\n" +
                               "This will permanently delete all company data including:\n" +
                               "• All transactions\n• All accounts\n• All invoices\n• All reports\n\n" +
                               "This action cannot be undone!"):
            try:
                success, message = self._delete_company_completely(company_name)
                if success:
                    messagebox.showinfo("Success", message)
                else:
                    messagebox.showwarning("Warning", message)
                self.load_companies()
                self.update_sidebar_stats()

            except Exception as e:
                logger.exception("Failed to delete company")

                messagebox.showerror("Error", "Could not delete company. Please try again.")

    def backup_selected_company(self):
        """Backup selected company"""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to backup.")
            return

        # Get selected company data
        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]

        # Show backup dialog
        from view.admin.dialogs import CompanyBackupDialog
        dialog = CompanyBackupDialog(self, company_name)
        dialog.show()

    def export_company_by_name(self, company_name):
        """Export a company by name as a portable .cbx file."""
        import re
        safe_name = re.sub(r'[^a-z0-9_]', '', company_name.lower().replace(' ', '_'))
        db_filename = f"{safe_name}.db"

        if not os.path.exists(db_filename):
            messagebox.showerror("Error", f"Company database file not found: {db_filename}")
            return

        export_path = filedialog.asksaveasfilename(
            title=f"Export {company_name}",
            defaultextension=".cbx",
            initialfile=f"{safe_name}_export.cbx",
            filetypes=[("Cashbook Export", "*.cbx"), ("Zip files", "*.zip"), ("All files", "*.*")],
        )
        if not export_path:
            return

        try:
            from utils.company_export_import import CompanyExportImport
            exporter = CompanyExportImport(db_filename)
            result = exporter.export_company(export_path)

            if result.get('success'):
                meta = result.get('metadata', {})
                messagebox.showinfo(
                    "Export Complete",
                    f"Company '{company_name}' exported successfully!\n\n"
                    f"Tables: {meta.get('total_tables', 0)}\n"
                    f"Records: {meta.get('total_records', 0)}\n"
                    f"File: {export_path}",
                )
            else:
                messagebox.showerror("Export Failed", result.get('message', 'Unknown error'))
        except Exception as e:
            logger.exception("Failed to export company")
            messagebox.showerror("Export Failed", f"Could not export company:\n{e}")

    def export_selected_company(self):
        """Export selected company data as a portable .cbx file (treeview selection)."""
        selection = self.company_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a company to export.")
            return

        item = self.company_tree.item(selection[0])
        company_name = item['values'][0]
        self.export_company_by_name(company_name)

