"""
Global Search Widget for Cashbook Application
Provides a comprehensive search interface with results display and navigation
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame
from utils.tooltip_utils import add_tooltip
import threading
from typing import List, Callable, Optional
from utils.global_search import GlobalSearchManager, SearchResult


class GlobalSearchWidget(ttk.Frame):
    """
    Comprehensive global search widget with real-time search and results display
    """

    def __init__(self, parent, db_path: str, on_result_selected: Callable = None):
        super().__init__(parent)
        self.db_path = db_path
        self.on_result_selected = on_result_selected
        self.search_manager = GlobalSearchManager(db_path)
        self.current_results = []
        self.search_thread = None
        self._destroyed = False

        self.setup_ui()

    def setup_ui(self):
        """Setup the search widget UI"""
        # Main container
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Search input section
        self.setup_search_input(main_frame)

        # Search options
        self.setup_search_options(main_frame)

        # Results section
        self.setup_results_section(main_frame)

        # Status bar
        self.setup_status_bar(main_frame)

    def setup_search_input(self, parent):
        """Setup search input with suggestions"""
        search_frame = ttk.Labelframe(parent, text="🔍 Global Search", padding=10)
        search_frame.pack(fill="x", pady=(0, 10))

        # Search entry with autocomplete
        input_frame = ttk.Frame(search_frame)
        input_frame.pack(fill="x")

        # Search icon
        search_icon = ttk.Label(input_frame, text="🔍", font=("TkDefaultFont", 12))
        search_icon.pack(side="left", padx=(0, 5))

        # Search entry
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.on_search_changed)

        self.search_entry = ttk.Entry(
            input_frame,
            textvariable=self.search_var,
            font=("TkDefaultFont", 11),
            width=40
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.search_entry.bind("<Return>", self.perform_search)
        self.search_entry.bind("<Down>", self.focus_results)

        # Clear button
        clear_btn = ttk.Button(
            input_frame,
            text="✕",
            width=3,
            command=self.clear_search,
            bootstyle="secondary-outline"
        )
        clear_btn.pack(side="right", padx=(5, 0))
        add_tooltip(clear_btn, "Clear search")

        # Search suggestions dropdown (initially hidden)
        self.suggestions_frame = ttk.Frame(search_frame)
        self.suggestions_listbox = tk.Listbox(
            self.suggestions_frame,
            height=8,
            font=("TkDefaultFont", 10),
            relief="solid",
            borderwidth=1
        )
        self.suggestions_listbox.bind("<Double-Button-1>", self.select_suggestion)
        self.suggestions_listbox.bind("<Return>", self.select_suggestion)

    def setup_search_options(self, parent):
        """Setup search type filters and options"""
        options_frame = ttk.Labelframe(parent, text="Search Options", padding=5)
        options_frame.pack(fill="x", pady=(0, 10))

        # Search type checkboxes
        types_frame = ttk.Frame(options_frame)
        types_frame.pack(fill="x")

        ttk.Label(types_frame, text="Search in:", font=("TkDefaultFont", 9, "bold")).pack(side="left", padx=(0, 10))

        self.search_types = {
            'transactions': tk.BooleanVar(value=True),
            'clients': tk.BooleanVar(value=True),
            'accounts': tk.BooleanVar(value=True),
            'categories': tk.BooleanVar(value=True),
            'invoices': tk.BooleanVar(value=True),
            'bills': tk.BooleanVar(value=True)
        }

        type_labels = {
            'transactions': '💰 Transactions',
            'clients': '👥 Clients',
            'accounts': '🏦 Accounts',
            'categories': '📂 Categories',
            'invoices': '📄 Invoices',
            'bills': '📋 Bills'
        }

        for search_type, var in self.search_types.items():
            cb = ttk.Checkbutton(
                types_frame,
                text=type_labels[search_type],
                variable=var,
                command=self.on_search_options_changed
            )
            cb.pack(side="left", padx=5)

        # Quick action buttons
        actions_frame = ttk.Frame(options_frame)
        actions_frame.pack(fill="x", pady=(5, 0))

        ttk.Button(
            actions_frame,
            text="Select All",
            command=self.select_all_types,
            bootstyle="info-outline",
            width=10
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            actions_frame,
            text="Clear All",
            command=self.clear_all_types,
            bootstyle="warning-outline",
            width=10
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            actions_frame,
            text="History",
            command=self.show_search_history,
            bootstyle="secondary-outline",
            width=10
        ).pack(side="right")

    def setup_results_section(self, parent):
        """Setup search results display"""
        results_frame = ttk.Labelframe(parent, text="Search Results", padding=5)
        results_frame.pack(fill="both", expand=True, pady=(0, 10))

        # Results header
        header_frame = ttk.Frame(results_frame)
        header_frame.pack(fill="x", pady=(0, 5))

        self.results_count_var = tk.StringVar(value="Enter search terms above")
        results_label = ttk.Label(
            header_frame,
            textvariable=self.results_count_var,
            font=("TkDefaultFont", 9)
        )
        results_label.pack(side="left")

        # Sort options
        sort_frame = ttk.Frame(header_frame)
        sort_frame.pack(side="right")

        ttk.Label(sort_frame, text="Sort by:", font=("TkDefaultFont", 9)).pack(side="left", padx=(0, 5))

        self.sort_var = tk.StringVar(value="relevance")
        sort_combo = ttk.Combobox(
            sort_frame,
            textvariable=self.sort_var,
            values=["relevance", "type", "date", "name"],
            state="readonly",
            width=10
        )
        sort_combo.pack(side="left")
        sort_combo.bind("<<ComboboxSelected>>", self.sort_results)

        # Results tree
        self.setup_results_tree(results_frame)

    def setup_results_tree(self, parent):
        """Setup the results treeview"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True)

        # Create treeview
        columns = ("type", "title", "description", "relevance")
        self.results_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            height=10
        )

        # Configure columns
        self.results_tree.heading("type", text="Type")
        self.results_tree.heading("title", text="Title")
        self.results_tree.heading("description", text="Description")
        self.results_tree.heading("relevance", text="Relevance")

        self.results_tree.column("type", width=100, minwidth=80)
        self.results_tree.column("title", width=200, minwidth=150)
        self.results_tree.column("description", width=250, minwidth=200)
        self.results_tree.column("relevance", width=80, minwidth=60)

        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.results_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.results_tree.xview)

        self.results_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        # Pack scrollbars and tree
        self.results_tree.pack(side="left", fill="both", expand=True)
        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")

        # Bind events
        self.results_tree.bind("<Double-Button-1>", self.on_result_double_click)
        self.results_tree.bind("<Return>", self.on_result_double_click)
        self.results_tree.bind("<Button-3>", self.show_result_context_menu)

        # Configure tags for different result types
        self.results_tree.tag_configure("transactions", background="#e8f5e8")
        self.results_tree.tag_configure("clients", background="#e8f0ff")
        self.results_tree.tag_configure("accounts", background="#fff8e8")
        self.results_tree.tag_configure("categories", background="#f0e8ff")
        self.results_tree.tag_configure("invoices", background="#ffe8e8")
        self.results_tree.tag_configure("bills", background="#f8f8f8")

    def setup_status_bar(self, parent):
        """Setup status bar"""
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill="x")

        self.status_var = tk.StringVar(value="Ready to search")
        status_label = ttk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("TkDefaultFont", 9),
            foreground="gray"
        )
        status_label.pack(side="left")

        # Progress bar (hidden by default)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            status_frame,
            variable=self.progress_var,
            mode="indeterminate",
            length=100
        )
        # Don't pack initially - will be shown during search

    def on_search_changed(self, *args):
        """Handle search text changes"""
        query = self.search_var.get()

        if len(query) >= 2:
            # Show suggestions
            self.show_suggestions(query)
            # Perform search with delay
            self.schedule_search()
        else:
            self.hide_suggestions()
            self.clear_results()

    def schedule_search(self):
        """Schedule search with debouncing"""
        # Cancel previous search
        if self.search_thread and self.search_thread.is_alive():
            return  # Let current search complete

        # Start new search thread
        self.search_thread = threading.Timer(0.5, self.perform_search)
        self.search_thread.start()

    def perform_search(self, event=None):
        """Perform the actual search"""
        if self._destroyed:
            return
        query = self.search_var.get().strip()
        if not query or len(query) < 2:
            return

        # Show progress
        self.status_var.set("Searching...")
        self.progress_bar.pack(side="right", padx=(10, 0))
        self.progress_bar.start()

        try:
            # Get selected search types
            selected_types = [
                search_type for search_type, var in self.search_types.items()
                if var.get()
            ]

            if not selected_types:
                self.status_var.set("Please select at least one search type")
                return

            # Perform search
            results = self.search_manager.search(
                query=query,
                search_types=selected_types,
                limit=100
            )

            # Update UI in main thread
            self.after(0, self.display_results, results)

        except Exception as e:
            self.after(0, lambda: self.status_var.set(f"Search error: {str(e)}"))
        finally:
            self.after(0, self.hide_progress)

    def display_results(self, results: List[SearchResult]):
        """Display search results in the tree"""
        self.current_results = results

        # Clear existing results
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)

        # Add new results
        for i, result in enumerate(results):
            # Format relevance as percentage
            relevance_pct = f"{result.relevance_score * 100:.0f}%"

            # Insert into tree
            item_id = self.results_tree.insert(
                "",
                "end",
                values=(
                    result.result_type.title(),
                    result.title,
                    result.description,
                    relevance_pct
                ),
                tags=(result.result_type,)
            )

            # Store result data
            self.results_tree.set(item_id, "result_data", i)

        # Update status
        count = len(results)
        self.results_count_var.set(f"Found {count} result{'s' if count != 1 else ''}")
        self.status_var.set(f"Search completed - {count} results")

    def hide_progress(self):
        """Hide progress bar"""
        self.progress_bar.stop()
        self.progress_bar.pack_forget()

    def show_suggestions(self, query: str):
        """Show search suggestions"""
        suggestions = self.search_manager.search_suggestions(query, limit=5)

        if suggestions:
            self.suggestions_listbox.delete(0, tk.END)
            for suggestion in suggestions:
                self.suggestions_listbox.insert(tk.END, suggestion)

            self.suggestions_frame.pack(fill="x", pady=(5, 0))
            self.suggestions_listbox.pack(fill="x")

    def hide_suggestions(self):
        """Hide search suggestions"""
        self.suggestions_frame.pack_forget()

    def select_suggestion(self, event=None):
        """Select a suggestion from the list"""
        selection = self.suggestions_listbox.curselection()
        if selection:
            suggestion = self.suggestions_listbox.get(selection[0])
            self.search_var.set(suggestion)
            self.hide_suggestions()
            self.perform_search()

    def on_result_double_click(self, event=None):
        """Handle double-click on search result"""
        selection = self.results_tree.selection()
        if selection and self.on_result_selected:
            item_id = selection[0]
            result_index = int(self.results_tree.set(item_id, "result_data"))
            result = self.current_results[result_index]
            self.on_result_selected(result)

    def destroy(self):
        """Cancel pending timers before destroying widget"""
        self._destroyed = True
        if self.search_thread and self.search_thread.is_alive():
            self.search_thread.cancel()
        super().destroy()

    def clear_search(self):
        """Clear search input and results"""
        self.search_var.set("")
        self.clear_results()
        self.hide_suggestions()

    def clear_results(self):
        """Clear search results"""
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        self.current_results = []
        self.results_count_var.set("Enter search terms above")
        self.status_var.set("Ready to search")

    def focus_results(self, event=None):
        """Focus on results tree"""
        if self.results_tree.get_children():
            self.results_tree.focus_set()
            self.results_tree.selection_set(self.results_tree.get_children()[0])

    def select_all_types(self):
        """Select all search types"""
        for var in self.search_types.values():
            var.set(True)
        self.on_search_options_changed()

    def clear_all_types(self):
        """Clear all search types"""
        for var in self.search_types.values():
            var.set(False)
        self.on_search_options_changed()

    def on_search_options_changed(self):
        """Handle search options change"""
        if self.search_var.get():
            self.schedule_search()

    def sort_results(self, event=None):
        """Sort search results"""
        if not self.current_results:
            return

        sort_by = self.sort_var.get()

        if sort_by == "relevance":
            self.current_results.sort(key=lambda x: x.relevance_score, reverse=True)
        elif sort_by == "type":
            self.current_results.sort(key=lambda x: x.result_type)
        elif sort_by == "name":
            self.current_results.sort(key=lambda x: x.title.lower())
        elif sort_by == "date":
            # Sort by date if available in data
            self.current_results.sort(
                key=lambda x: x.data.get('date', ''),
                reverse=True
            )

        self.display_results(self.current_results)

    def show_search_history(self):
        """Show search history dialog"""
        history = self.search_manager.get_search_history()
        if not history:
            self.status_var.set("No search history available")
            return

        # Create history dialog
        history_dialog = tk.Toplevel(self)
        history_dialog.title("Search History")
        history_dialog.geometry("400x300")
        history_dialog.transient(self)
        history_dialog.grab_set()

        def _close_history():
            self.focus_set()
            history_dialog.destroy()

        history_dialog.protocol("WM_DELETE_WINDOW", _close_history)
        history_dialog.bind("<Escape>", lambda e: _close_history())

        # History listbox
        listbox = tk.Listbox(history_dialog, font=("TkDefaultFont", 10))
        listbox.pack(fill="both", expand=True, padx=10, pady=10)

        for item in history:
            listbox.insert(tk.END, item)

        # Buttons
        btn_frame = ttk.Frame(history_dialog)
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        def use_selected():
            selection = listbox.curselection()
            if selection:
                selected_query = listbox.get(selection[0])
                self.search_var.set(selected_query)
                self.focus_set()
                history_dialog.destroy()
                self.perform_search()

        ttk.Button(btn_frame, text="Use Selected", command=use_selected).pack(side="left")
        ttk.Button(btn_frame, text="Close", command=_close_history).pack(side="right")

        listbox.bind("<Double-Button-1>", lambda e: use_selected())
        listbox.focus_set()

    def show_result_context_menu(self, event):
        """Show context menu for search results"""
        # This will be implemented with additional actions
        pass
