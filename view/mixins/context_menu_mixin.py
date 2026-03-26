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

    def show_context_menu(self, event, tree=None, menu=None):
        """Show context menu, preserving multi-selection when appropriate.

        Follows the standard behavior of professional applications:
        - If right-clicking on an already-selected item, keep the full selection
        - If right-clicking on an unselected item, select only that item
        - If right-clicking on empty space, do nothing

        Parameters
        ----------
        event : tk.Event
            The right-click event.
        tree : ttk.Treeview, optional
            The treeview widget. Falls back to self.tree if not provided.
        menu : tk.Menu, optional
            The context menu. Falls back to self.context_menu if not provided.
        """
        if tree is None:
            tree = getattr(self, 'tree', None)
        if menu is None:
            menu = getattr(self, 'context_menu', None)
        if tree is None or menu is None:
            return

        item = tree.identify_row(event.y)
        if not item:
            return

        current_selection = tree.selection()

        # Only change selection if clicking outside current selection
        if item not in current_selection:
            tree.selection_set(item)

        tree.focus(item)
        # Clamp to screen bounds
        x, y = event.x_root, event.y_root
        screen_w = tree.winfo_screenwidth()
        screen_h = tree.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        menu.tk_popup(x, y)

    def show_context_menu_keyboard(self, event=None, tree=None, menu=None):
        """Show context menu via keyboard (Shift+F10 / Menu key).

        Positions the menu at the selected treeview item instead of the
        mouse cursor.

        Parameters
        ----------
        event : tk.Event, optional
            The keyboard event.
        tree : ttk.Treeview, optional
            The treeview widget. Falls back to self.tree if not provided.
        menu : tk.Menu, optional
            The context menu. Falls back to self.context_menu if not provided.
        """
        if tree is None:
            tree = getattr(self, 'tree', None)
        if menu is None:
            menu = getattr(self, 'context_menu', None)
        if tree is None or menu is None:
            return "break"

        selection = tree.selection()
        if not selection:
            return "break"

        bbox = tree.bbox(selection[0])
        if bbox:
            x = tree.winfo_rootx() + bbox[0] + bbox[2] // 2
            y = tree.winfo_rooty() + bbox[1] + bbox[3]
        else:
            x = tree.winfo_rootx() + 40
            y = tree.winfo_rooty() + 40

        # Clamp to screen bounds
        screen_w = tree.winfo_screenwidth()
        screen_h = tree.winfo_screenheight()
        menu_w, menu_h = 200, 200
        if x + menu_w > screen_w:
            x = screen_w - menu_w
        if y + menu_h > screen_h:
            y = screen_h - menu_h
        menu.tk_popup(x, y)
        return "break"
