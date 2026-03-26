"""
Search Results Manager for Cashbook Application
Provides result highlighting, navigation, and jump-to functionality
"""
import logging
logger = logging.getLogger(__name__)
import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from utils.tooltip_utils import add_tooltip
import re
from typing import List, Dict, Any, Callable, Optional
from utils.global_search import SearchResult


class SearchResultsManager(ttk.Frame):
    """
    Comprehensive search results manager with highlighting and navigation
    """
    
    def __init__(self, parent, on_result_action: Callable = None):
        super().__init__(parent)
        self.on_result_action = on_result_action
        self.current_results = []
        self.current_search_query = ""
        self.current_criteria = {}
        self.selected_result_index = -1
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the results manager UI"""
        # Header frame
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Results info
        self.results_info_var = tk.StringVar(value="No search results")
        info_label = ttk.Label(
            header_frame,
            textvariable=self.results_info_var,
            font=("TkDefaultFont", 11, "bold")
        )
        info_label.pack(side="left")
        
        # Action buttons
        actions_frame = ttk.Frame(header_frame)
        actions_frame.pack(side="right")
        
        self.export_btn = ttk.Button(
            actions_frame,
            text="Export",
            command=self.export_results,
            bootstyle="info-outline",
            state="disabled"
        )
        self.export_btn.pack(side="left", padx=2)

        self.clear_btn = ttk.Button(
            actions_frame,
            text="Clear",
            command=self.clear_results,
            bootstyle="warning-outline",
            state="disabled"
        )
        self.clear_btn.pack(side="left", padx=2)

        add_tooltip(self.export_btn, "Export search results to CSV")
        add_tooltip(self.clear_btn, "Clear search results")
        
        # Search summary frame
        self.summary_frame = ttk.Labelframe(self, text="Search Summary", padding=5)
        # Initially hidden
        
        # Results tree frame
        tree_frame = ttk.Labelframe(self, text="Results", padding=5)
        tree_frame.pack(fill="both", expand=True)
        
        self.setup_results_tree(tree_frame)
        
        # Details frame
        self.details_frame = ttk.Labelframe(self, text="Result Details", padding=5)
        self.details_frame.pack(fill="x", pady=(10, 0))
        
        self.setup_details_panel()
    
    def setup_results_tree(self, parent):
        """Setup the results treeview with enhanced features"""
        # Create frame for tree and scrollbars
        tree_container = ttk.Frame(parent)
        tree_container.pack(fill="both", expand=True)
        
        # Create treeview
        columns = ("type", "title", "description", "relevance", "matched_fields")
        self.results_tree = ttk.Treeview(
            tree_container,
            columns=columns,
            show="headings",
            height=12
        )
        
        # Configure columns
        self.results_tree.heading("type", text="Type")
        self.results_tree.heading("title", text="Title")
        self.results_tree.heading("description", text="Description")
        self.results_tree.heading("relevance", text="Relevance")
        self.results_tree.heading("matched_fields", text="Matched Fields")
        
        self.results_tree.column("type", width=100, minwidth=80)
        self.results_tree.column("title", width=200, minwidth=150)
        self.results_tree.column("description", width=250, minwidth=200)
        self.results_tree.column("relevance", width=80, minwidth=60)
        self.results_tree.column("matched_fields", width=150, minwidth=100)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.results_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_container, orient="horizontal", command=self.results_tree.xview)
        
        self.results_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack tree and scrollbars
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)
        
        # Configure tags for highlighting
        self.results_tree.tag_configure("high_relevance", background="#e8f5e8", foreground="#2d5a2d")
        self.results_tree.tag_configure("medium_relevance", background="#fff8e8", foreground="#5a4d2d")
        self.results_tree.tag_configure("low_relevance", background="#f8f8f8", foreground="#666666")
        self.results_tree.tag_configure("selected", background="#0078d4", foreground="white")
        
        # Bind events
        self.results_tree.bind("<<TreeviewSelect>>", self.on_result_selected)
        self.results_tree.bind("<Double-Button-1>", self.on_result_double_click)
        self.results_tree.bind("<Return>", self.on_result_double_click)
        self.results_tree.bind("<Button-3>", self.show_context_menu)
        self.results_tree.bind("<Shift-F10>", self.show_context_menu_keyboard)
        self.results_tree.bind("<Menu>", self.show_context_menu_keyboard)
        self.results_tree.bind("<Up>", self.on_navigation_key)
        self.results_tree.bind("<Down>", self.on_navigation_key)
    
    def setup_details_panel(self):
        """Setup the result details panel"""
        # Create notebook for different detail views
        details_notebook = ttk.Notebook(self.details_frame)
        details_notebook.pack(fill="both", expand=True)
        
        # Basic info tab
        basic_frame = ttk.Frame(details_notebook)
        details_notebook.add(basic_frame, text="Basic Info")
        
        self.basic_info_text = tk.Text(
            basic_frame,
            height=4,
            wrap="word",
            font=("TkDefaultFont", 9),
            state="disabled"
        )
        self.basic_info_text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Raw data tab
        data_frame = ttk.Frame(details_notebook)
        details_notebook.add(data_frame, text="Raw Data")
        
        self.raw_data_text = tk.Text(
            data_frame,
            height=4,
            wrap="word",
            font=("Consolas", 8),
            state="disabled"
        )
        self.raw_data_text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Actions tab
        actions_frame = ttk.Frame(details_notebook)
        details_notebook.add(actions_frame, text="Actions")
        
        self.setup_action_buttons(actions_frame)
    
    def setup_action_buttons(self, parent):
        """Setup action buttons for selected result"""
        buttons_frame = ttk.Frame(parent)
        buttons_frame.pack(fill="x", padx=5, pady=5)
        
        self.view_btn = ttk.Button(
            buttons_frame,
            text="View",
            command=self.view_selected_result,
            bootstyle="primary",
            state="disabled"
        )
        self.view_btn.pack(side="left", padx=2)

        self.edit_btn = ttk.Button(
            buttons_frame,
            text="Edit",
            command=self.edit_selected_result,
            bootstyle="info",
            state="disabled"
        )
        self.edit_btn.pack(side="left", padx=2)

        self.copy_btn = ttk.Button(
            buttons_frame,
            text="Copy",
            command=self.copy_selected_result,
            bootstyle="secondary",
            state="disabled"
        )
        self.copy_btn.pack(side="left", padx=2)

        self.bookmark_btn = ttk.Button(
            buttons_frame,
            text="Bookmark",
            command=self.bookmark_selected_result,
            bootstyle="warning",
            state="disabled"
        )
        self.bookmark_btn.pack(side="left", padx=2)

        add_tooltip(self.view_btn, "View the selected item in its original context")
        add_tooltip(self.edit_btn, "Edit the selected item")
        add_tooltip(self.copy_btn, "Copy result details to clipboard")
        add_tooltip(self.bookmark_btn, "Bookmark this result for quick access")
    
    def display_results(self, results: List[SearchResult], search_query: str = "", criteria: Dict[str, Any] = None):
        """Display search results with highlighting"""
        self.current_results = results
        self.current_search_query = search_query
        self.current_criteria = criteria or {}
        
        # Clear existing results
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        # Update info
        count = len(results)
        self.results_info_var.set(f"Found {count} result{'s' if count != 1 else ''}")
        
        # Enable/disable buttons
        has_results = count > 0
        self.export_btn.config(state="normal" if has_results else "disabled")
        self.clear_btn.config(state="normal" if has_results else "disabled")
        
        # Show/hide summary
        if has_results and criteria:
            self.show_search_summary(criteria)
        else:
            self.summary_frame.pack_forget()
        
        # Add results to tree
        for i, result in enumerate(results):
            # Determine relevance tag
            relevance = result.relevance_score
            if relevance >= 0.8:
                tag = "high_relevance"
            elif relevance >= 0.5:
                tag = "medium_relevance"
            else:
                tag = "low_relevance"
            
            # Format matched fields
            matched_fields = ", ".join(result.matched_fields) if result.matched_fields else "N/A"
            
            # Highlight search terms in title and description
            highlighted_title = self.highlight_text(result.title, search_query)
            highlighted_desc = self.highlight_text(result.description, search_query)
            
            # Insert into tree
            item_id = self.results_tree.insert(
                "",
                "end",
                values=(
                    result.result_type.title(),
                    highlighted_title,
                    highlighted_desc,
                    f"{relevance * 100:.0f}%",
                    matched_fields
                ),
                tags=(tag,)
            )
            
            # Store result index
            self.results_tree.set(item_id, "result_index", i)
        
        # Select first result if available
        if results:
            first_item = self.results_tree.get_children()[0]
            self.results_tree.selection_set(first_item)
            self.results_tree.focus(first_item)
            self.on_result_selected()
    
    def highlight_text(self, text: str, query: str) -> str:
        """Highlight search terms in text (simple implementation)"""
        if not query or not text:
            return text
        
        # For now, return original text
        # In a real implementation, you might use rich text or HTML-like formatting
        return text
    
    def show_search_summary(self, criteria: Dict[str, Any]):
        """Show search criteria summary"""
        self.summary_frame.pack(fill="x", pady=(0, 10))
        
        # Clear existing summary
        for widget in self.summary_frame.winfo_children():
            widget.destroy()
        
        summary_text = self.build_criteria_summary(criteria)
        
        summary_label = ttk.Label(
            self.summary_frame,
            text=summary_text,
            font=("TkDefaultFont", 9),
            wraplength=600
        )
        summary_label.pack(anchor="w")
    
    def build_criteria_summary(self, criteria: Dict[str, Any]) -> str:
        """Build a human-readable summary of search criteria"""
        parts = []
        
        if criteria.get('query'):
            parts.append(f"Text: '{criteria['query']}'")
        
        if criteria.get('types'):
            types_str = ", ".join(criteria['types'])
            parts.append(f"Types: {types_str}")
        
        if criteria.get('amount_min') is not None or criteria.get('amount_max') is not None:
            amount_min = criteria.get('amount_min', 0)
            amount_max = criteria.get('amount_max', '∞')
            parts.append(f"Amount: ${amount_min} - ${amount_max}")
        
        if criteria.get('date_from') or criteria.get('date_to'):
            date_from = criteria.get('date_from', 'earliest')
            date_to = criteria.get('date_to', 'latest')
            parts.append(f"Date: {date_from} to {date_to}")
        
        if criteria.get('account'):
            parts.append(f"Account: {criteria['account']}")
        
        if criteria.get('category'):
            parts.append(f"Category: {criteria['category']}")
        
        return "Search criteria: " + " | ".join(parts) if parts else "No specific criteria"
    
    def on_result_selected(self, event=None):
        """Handle result selection"""
        selection = self.results_tree.selection()
        if not selection:
            self.selected_result_index = -1
            self.update_details_panel(None)
            return
        
        # Get selected result
        item_id = selection[0]
        result_index = int(self.results_tree.set(item_id, "result_index"))
        self.selected_result_index = result_index
        
        if 0 <= result_index < len(self.current_results):
            result = self.current_results[result_index]
            self.update_details_panel(result)
    
    def update_details_panel(self, result: Optional[SearchResult]):
        """Update the details panel with result information"""
        # Enable/disable action buttons
        has_result = result is not None
        self.view_btn.config(state="normal" if has_result else "disabled")
        self.edit_btn.config(state="normal" if has_result else "disabled")
        self.copy_btn.config(state="normal" if has_result else "disabled")
        self.bookmark_btn.config(state="normal" if has_result else "disabled")
        
        if not result:
            # Clear details
            self.basic_info_text.config(state="normal")
            self.basic_info_text.delete(1.0, tk.END)
            self.basic_info_text.config(state="disabled")
            
            self.raw_data_text.config(state="normal")
            self.raw_data_text.delete(1.0, tk.END)
            self.raw_data_text.config(state="disabled")
            return
        
        # Update basic info
        basic_info = f"""Type: {result.result_type.title()}
Title: {result.title}
Description: {result.description}
Relevance: {result.relevance_score * 100:.1f}%
Matched Fields: {', '.join(result.matched_fields) if result.matched_fields else 'None'}
Item ID: {result.item_id}
Table: {result.table_name or 'N/A'}"""
        
        self.basic_info_text.config(state="normal")
        self.basic_info_text.delete(1.0, tk.END)
        self.basic_info_text.insert(1.0, basic_info)
        self.basic_info_text.config(state="disabled")
        
        # Update raw data
        import json
        raw_data = json.dumps(result.data, indent=2, default=str)
        
        self.raw_data_text.config(state="normal")
        self.raw_data_text.delete(1.0, tk.END)
        self.raw_data_text.insert(1.0, raw_data)
        self.raw_data_text.config(state="disabled")

    def on_result_double_click(self, event=None):
        """Handle double-click on result"""
        if self.selected_result_index >= 0:
            self.view_selected_result()

    def on_navigation_key(self, event):
        """Handle navigation keys"""
        # Let the default behavior handle the selection change
        self.after_idle(self.on_result_selected)

    def view_selected_result(self):
        """View the selected result in its original context"""
        if self.selected_result_index < 0:
            return

        result = self.current_results[self.selected_result_index]

        if self.on_result_action:
            self.on_result_action('view', result)
        else:
            messagebox.showinfo("View Result", f"Viewing {result.result_type}: {result.title}")

    def edit_selected_result(self):
        """Edit the selected result"""
        if self.selected_result_index < 0:
            return

        result = self.current_results[self.selected_result_index]

        if self.on_result_action:
            self.on_result_action('edit', result)
        else:
            messagebox.showinfo("Edit Result", f"Editing {result.result_type}: {result.title}")

    def copy_selected_result(self):
        """Copy selected result details to clipboard"""
        if self.selected_result_index < 0:
            return

        result = self.current_results[self.selected_result_index]

        # Create formatted text for clipboard
        clipboard_text = f"""Search Result Details
Type: {result.result_type.title()}
Title: {result.title}
Description: {result.description}
Relevance: {result.relevance_score * 100:.1f}%
ID: {result.item_id}

Raw Data:
{result.data}"""

        # Copy to clipboard
        self.clipboard_clear()
        self.clipboard_append(clipboard_text)

        messagebox.showinfo("Copied", "Result details copied to clipboard")

    def bookmark_selected_result(self):
        """Bookmark the selected result"""
        if self.selected_result_index < 0:
            return

        result = self.current_results[self.selected_result_index]

        # Simple bookmark implementation - could be enhanced
        bookmark_data = {
            'type': result.result_type,
            'id': result.item_id,
            'title': result.title,
            'description': result.description,
            'timestamp': tk.datetime.now().isoformat()
        }

        # Save bookmark (simple file-based implementation)
        try:
            import json
            import os

            bookmarks_file = "search_bookmarks.json"
            bookmarks = []

            if os.path.exists(bookmarks_file):
                with open(bookmarks_file, 'r') as f:
                    bookmarks = json.load(f)

            # Check if already bookmarked
            for bookmark in bookmarks:
                if bookmark['type'] == result.result_type and bookmark['id'] == result.item_id:
                    messagebox.showinfo("Bookmark", "This result is already bookmarked")
                    return

            bookmarks.append(bookmark_data)

            with open(bookmarks_file, 'w') as f:
                json.dump(bookmarks, f, indent=2)

            messagebox.showinfo("Bookmark", "Result bookmarked successfully")

        except Exception as e:
            logger.exception("Failed to bookmark result")

            messagebox.showerror("Error", "Could not bookmark result. Please try again.")

    def show_context_menu(self, event):
        """Show context menu for results"""
        if not self.current_results:
            return

        # Create context menu
        context_menu = tk.Menu(self, tearoff=0)

        context_menu.add_command(
            label="View",
            command=self.view_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_command(
            label="Edit",
            command=self.edit_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_separator()

        context_menu.add_command(
            label="Copy Details",
            command=self.copy_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_command(
            label="Bookmark",
            command=self.bookmark_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_separator()

        context_menu.add_command(
            label="Export All Results",
            command=self.export_results
        )

        context_menu.add_command(
            label="Clear Results",
            command=self.clear_results
        )

        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h

        # Show menu
        try:
            context_menu.tk_popup(x, y)
        finally:
            context_menu.grab_release()

    def show_context_menu_keyboard(self, event=None):
        """Show context menu via keyboard (Shift+F10 / Menu key)."""
        if not self.current_results:
            return "break"

        selection = self.results_tree.selection()
        if not selection:
            return "break"

        # Create context menu (same as show_context_menu)
        context_menu = tk.Menu(self, tearoff=0)

        context_menu.add_command(
            label="View",
            command=self.view_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_command(
            label="Edit",
            command=self.edit_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_separator()

        context_menu.add_command(
            label="Copy Details",
            command=self.copy_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_command(
            label="Bookmark",
            command=self.bookmark_selected_result,
            state="normal" if self.selected_result_index >= 0 else "disabled"
        )

        context_menu.add_separator()

        context_menu.add_command(
            label="Export All Results",
            command=self.export_results
        )

        context_menu.add_command(
            label="Clear Results",
            command=self.clear_results
        )

        bbox = self.results_tree.bbox(selection[0])
        if bbox:
            x = self.results_tree.winfo_rootx() + bbox[0] + bbox[2] // 2
            y = self.results_tree.winfo_rooty() + bbox[1] + bbox[3]
        else:
            x = self.results_tree.winfo_rootx() + 40
            y = self.results_tree.winfo_rooty() + 40

        # Clamp to screen bounds
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h

        try:
            context_menu.tk_popup(x, y)
        finally:
            context_menu.grab_release()
        return "break"

    def export_results(self):
        """Export search results to CSV"""
        if not self.current_results:
            messagebox.showwarning("Warning", "No results to export")
            return

        from tkinter import filedialog
        import csv

        # Ask for save location
        filename = filedialog.asksaveasfilename(
            title="Export Search Results",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )

        if not filename:
            return

        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)

                # Write header
                writer.writerow([
                    'Type', 'Title', 'Description', 'Relevance', 'Item ID',
                    'Matched Fields', 'Raw Data'
                ])

                # Write results
                for result in self.current_results:
                    writer.writerow([
                        result.result_type,
                        result.title,
                        result.description,
                        f"{result.relevance_score * 100:.1f}%",
                        result.item_id,
                        ', '.join(result.matched_fields) if result.matched_fields else '',
                        str(result.data)
                    ])

            messagebox.showinfo("Export Complete", f"Results exported to {filename}")

        except Exception as e:
            logger.exception("Failed to export results")

            messagebox.showerror("Export Error", "Could not export results. Please try again.")

    def clear_results(self):
        """Clear all search results"""
        if not self.current_results:
            return

        if messagebox.askyesno("Clear Results", "Are you sure you want to clear all search results?"):
            self.current_results = []
            self.current_search_query = ""
            self.current_criteria = {}
            self.selected_result_index = -1

            # Clear tree
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)

            # Update UI
            self.results_info_var.set("No search results")
            self.summary_frame.pack_forget()
            self.update_details_panel(None)

            # Disable buttons
            self.export_btn.config(state="disabled")
            self.clear_btn.config(state="disabled")

    def get_selected_result(self) -> Optional[SearchResult]:
        """Get the currently selected result"""
        if 0 <= self.selected_result_index < len(self.current_results):
            return self.current_results[self.selected_result_index]
        return None

    def navigate_to_result(self, result_index: int):
        """Navigate to a specific result by index"""
        if 0 <= result_index < len(self.current_results):
            # Select the item in the tree
            children = self.results_tree.get_children()
            if result_index < len(children):
                item_id = children[result_index]
                self.results_tree.selection_set(item_id)
                self.results_tree.focus(item_id)
                self.results_tree.see(item_id)
                self.on_result_selected()

    def find_in_results(self, search_text: str) -> List[int]:
        """Find results that contain specific text"""
        matching_indices = []
        search_text_lower = search_text.lower()

        for i, result in enumerate(self.current_results):
            # Search in title, description, and data
            if (search_text_lower in result.title.lower() or
                search_text_lower in result.description.lower() or
                search_text_lower in str(result.data).lower()):
                matching_indices.append(i)

        return matching_indices

    def highlight_search_terms(self, text_widget: tk.Text, search_terms: List[str]):
        """Highlight search terms in a text widget"""
        text_widget.tag_remove("highlight", "1.0", tk.END)

        for term in search_terms:
            if not term:
                continue

            start_pos = "1.0"
            while True:
                pos = text_widget.search(term, start_pos, tk.END, nocase=True)
                if not pos:
                    break

                end_pos = f"{pos}+{len(term)}c"
                text_widget.tag_add("highlight", pos, end_pos)
                start_pos = end_pos

        # Configure highlight tag
        text_widget.tag_configure("highlight", background="yellow", foreground="black")

    def get_results_summary(self) -> Dict[str, Any]:
        """Get a summary of current search results"""
        if not self.current_results:
            return {}

        # Count by type
        type_counts = {}
        total_relevance = 0

        for result in self.current_results:
            result_type = result.result_type
            type_counts[result_type] = type_counts.get(result_type, 0) + 1
            total_relevance += result.relevance_score

        return {
            'total_results': len(self.current_results),
            'type_counts': type_counts,
            'average_relevance': total_relevance / len(self.current_results) if self.current_results else 0,
            'search_query': self.current_search_query,
            'search_criteria': self.current_criteria
        }
