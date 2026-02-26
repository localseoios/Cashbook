"""
Mixin for treeview right-click context menu handling.

Usage:
    class MyFrame(ContextMenuMixin, ttk.Frame):
        def create_widgets(self):
            self.my_tree = ttk.Treeview(...)
            self.my_context_menu = tk.Menu(self, tearoff=0)
            self.my_tree.bind("<Button-3>",
                lambda e: self.show_context_menu(e, self.my_tree, self.my_context_menu))
"""


class ContextMenuMixin:
    """Provides a standard show_context_menu for treeview right-click menus."""

    def show_context_menu(self, event, tree, menu):
        """Select the row under cursor and post the context menu.

        Parameters
        ----------
        event : tk.Event
            The right-click event.
        tree : ttk.Treeview
            The treeview widget to select the item in.
        menu : tk.Menu
            The context menu to display.
        """
        item = tree.identify_row(event.y)
        if item:
            tree.selection_set(item)
            menu.post(event.x_root, event.y_root)
