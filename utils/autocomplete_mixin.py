"""
Shared autocomplete popup mixin for category entry widgets.

Usage: Add CategoryAutocompleteMixin to your class's inheritance list.
For plain classes (not tk widgets), the mixin auto-detects and uses
the appropriate `after()` scheduler.
"""
import logging
import tkinter as tk
from tkinter import ttk
from utils.theme_manager import get_theme_colors

logger = logging.getLogger(__name__)


class CategoryAutocompleteMixin:
    """Mixin providing autocomplete popup behavior for category entry widgets.

    Works with both tk widget subclasses (Frame, etc.) and plain classes
    that own a dialog (self.dialog = tk.Toplevel(...)).
    """

    _ac_popup = None
    _ac_listbox = None
    _ac_entry = None
    _ac_arrow_original = None

    # ── helpers ──────────────────────────────────────────────────────

    def _ac_after(self, ms, func):
        """Schedule *func* after *ms* milliseconds, regardless of class type.

        Returns the scheduled id (for _ac_after_cancel), or None if run
        immediately.
        """
        if hasattr(self, 'after'):
            return self.after(ms, func)
        elif hasattr(self, 'dialog') and self.dialog:
            return self.dialog.after(ms, func)
        else:
            # last resort – run immediately
            func()
            return None

    def _ac_after_cancel(self, after_id):
        """Cancel a pending _ac_after() callback, regardless of class type."""
        if after_id is None:
            return
        try:
            if hasattr(self, 'after_cancel'):
                self.after_cancel(after_id)
            elif hasattr(self, 'dialog') and self.dialog:
                self.dialog.after_cancel(after_id)
        except Exception:
            pass

    def _ac_toplevel(self, entry_widget):
        """Return the Toplevel to use as popup parent."""
        return entry_widget.winfo_toplevel()

    def _ac_focused_widget(self, entry_widget):
        """Return the currently focused widget."""
        try:
            return entry_widget.winfo_toplevel().focus_get()
        except Exception as e:
            logger.debug(f"Suppressed: {e}")
            return None

    # ── theme detection ──────────────────────────────────────────────

    @staticmethod
    def _ac_theme_colors():
        colors = get_theme_colors()
        return colors['popup_bg'], colors['popup_fg'], colors['sel_bg'], colors['sel_fg']

    # ── value get/set helpers ────────────────────────────────────────

    @staticmethod
    def _ac_get_value(entry_widget, string_var):
        if string_var is not None:
            return string_var.get()
        try:
            return entry_widget.get()
        except Exception as e:
            logger.debug(f"Suppressed: {e}")
            return ""

    @staticmethod
    def _ac_set_value(entry_widget, string_var, value):
        if string_var is not None:
            string_var.set(value)
        else:
            entry_widget.delete(0, tk.END)
            entry_widget.insert(0, value)
            entry_widget.icursor(tk.END)

    # ── public API ───────────────────────────────────────────────────

    def show_autocomplete(self, matches, entry_widget, string_var=None, on_select=None):
        """Show or update the autocomplete popup below *entry_widget*."""
        try:
            if not entry_widget or not entry_widget.winfo_exists():
                return

            entry_x = entry_widget.winfo_rootx()
            entry_y = entry_widget.winfo_rooty() + entry_widget.winfo_height()
            entry_width = entry_widget.winfo_width()

            if self._ac_popup and self._ac_popup.winfo_exists():
                self._ac_listbox.delete(0, tk.END)
                for item in matches:
                    self._ac_listbox.insert(tk.END, item)
                visible = min(len(matches), 8)
                self._ac_listbox.configure(height=visible)
                self._ac_popup.geometry(f"{entry_width}x{visible * 20 + 4}+{entry_x}+{entry_y}")
            else:
                self._ac_popup = tk.Toplevel(self._ac_toplevel(entry_widget))
                self._ac_popup.overrideredirect(True)
                self._ac_popup.attributes("-topmost", True)

                bg, fg, sel_bg, sel_fg = self._ac_theme_colors()

                frame = tk.Frame(self._ac_popup, bg=bg, bd=1, relief="solid")
                frame.pack(fill="both", expand=True)

                visible = min(len(matches), 8)
                self._ac_listbox = tk.Listbox(
                    frame, selectmode=tk.SINGLE, activestyle="none", height=visible,
                    bg=bg, fg=fg, selectbackground=sel_bg, selectforeground=sel_fg,
                    bd=0, highlightthickness=0, font=("TkDefaultFont", 10),
                )
                self._ac_listbox.pack(side="left", fill="both", expand=True)

                if len(matches) > 8:
                    scrollbar = tk.Scrollbar(frame, command=self._ac_listbox.yview)
                    scrollbar.pack(side="right", fill="y")
                    self._ac_listbox.configure(yscrollcommand=scrollbar.set)

                for item in matches:
                    self._ac_listbox.insert(tk.END, item)

                self._ac_popup.geometry(f"{entry_width}x{visible * 20 + 4}+{entry_x}+{entry_y}")

                # click handler
                def _on_click(event):
                    try:
                        if not self._ac_listbox:
                            return
                        sel = self._ac_listbox.curselection()
                        if sel:
                            value = self._ac_listbox.get(sel[0])
                            self._ac_set_value(entry_widget, string_var, value)
                            self.hide_autocomplete()
                            if on_select:
                                on_select(value)
                    except Exception as e:
                        logger.error(f"Error in autocomplete click: {e}")

                self._ac_listbox.bind("<ButtonRelease-1>", _on_click)

                # focus management
                def _check_focus(event=None):
                    try:
                        focused = self._ac_focused_widget(entry_widget)
                        if focused is None:
                            return
                        if focused == entry_widget:
                            return
                        if self._ac_listbox and focused == self._ac_listbox:
                            return
                        self.hide_autocomplete()
                    except Exception:
                        pass

                self._ac_popup.bind("<FocusOut>", lambda e: self._ac_after(100, _check_focus))

            self._ac_entry = entry_widget
        except Exception as e:
            logger.error(f"Error showing autocomplete popup: {e}")

    def hide_autocomplete(self):
        """Destroy the popup if it exists. Safe to call any time."""
        try:
            popup = self._ac_popup
            if popup and popup.winfo_exists():
                popup.destroy()
        except Exception:
            pass
        self._ac_popup = None
        self._ac_listbox = None
        self._ac_entry = None

    def autocomplete_arrow(self, event, entry_widget=None, string_var=None):
        """Handle Up/Down arrow keys in the popup. Returns ``"break"``."""
        try:
            if not self._ac_listbox or not self._ac_popup:
                return "break"
            try:
                if not self._ac_popup.winfo_exists():
                    return "break"
            except Exception:
                return "break"

            size = self._ac_listbox.size()
            if size == 0:
                return "break"

            if entry_widget is None:
                entry_widget = self._ac_entry

            if self._ac_arrow_original is None:
                self._ac_arrow_original = self._ac_get_value(entry_widget, string_var)

            sel = self._ac_listbox.curselection()
            current_idx = sel[0] if sel else -1

            if event.keysym == 'Down':
                new_idx = current_idx + 1 if current_idx < size - 1 else 0
            else:
                new_idx = current_idx - 1 if current_idx > 0 else size - 1

            self._ac_listbox.selection_clear(0, tk.END)
            self._ac_listbox.selection_set(new_idx)
            self._ac_listbox.see(new_idx)

            value = self._ac_listbox.get(new_idx)
            self._ac_set_value(entry_widget, string_var, value)

            return "break"
        except Exception as e:
            logger.error(f"Error in autocomplete arrow navigation: {e}")

    def autocomplete_enter(self, event, selectable_list, entry_widget=None,
                           string_var=None, on_select=None):
        """Handle Enter key: use popup selection or fuzzy-match fallback.

        Returns ``"break"``.
        """
        try:
            if entry_widget is None:
                entry_widget = self._ac_entry

            # 1) if popup has a selection, use it
            if (self._ac_listbox and self._ac_popup
                    and self._ac_popup.winfo_exists()):
                sel = self._ac_listbox.curselection()
                if sel:
                    value = self._ac_listbox.get(sel[0])
                    self._ac_set_value(entry_widget, string_var, value)
                    self.hide_autocomplete()
                    if on_select:
                        on_select(value)
                    return "break"

            # 2) best-match fallback
            selected = self._ac_get_value(entry_widget, string_var).strip()
            if selected.startswith("──"):
                return "break"

            if selected and selected not in selectable_list:
                typed_lower = selected.lower()
                best_match = None
                for cat in selectable_list:
                    if cat.lower().startswith(typed_lower):
                        best_match = cat
                        break
                if not best_match:
                    for cat in selectable_list:
                        if typed_lower in cat.lower():
                            best_match = cat
                            break
                if best_match:
                    self._ac_set_value(entry_widget, string_var, best_match)

            self.hide_autocomplete()
            if on_select:
                on_select(self._ac_get_value(entry_widget, string_var))
            return "break"
        except Exception as e:
            logger.error(f"Error in autocomplete enter: {e}")

    def autocomplete_keypress(self, event, entry_widget, filter_callback):
        """Handle KeyRelease: ignore specials, call *filter_callback* after
        a short delay.

        Cancels any previous pending call first, so rapid typing (or a
        paste) coalesces into a single lookup instead of stacking several
        overlapping filter_callback/show_autocomplete calls back-to-back.
        """
        try:
            if event.keysym in ('Return', 'Escape', 'Up', 'Down', 'Left', 'Right', 'Tab',
                                'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
                return

            self._ac_after_cancel(getattr(self, '_ac_keypress_after_id', None))
            self._ac_arrow_original = None
            self._ac_keypress_after_id = self._ac_after(10, filter_callback)
        except Exception as e:
            logger.error(f"Error in autocomplete keypress: {e}")

    # ── fuzzy matching ───────────────────────────────────────────────

    @staticmethod
    def fuzzy_match_score(query, target):
        """Fuzzy score *query* against *target* (both should be lowercase).

        Tiers: exact=1000, prefix=500+, substring=300+, fuzzy=100+.
        """
        if not query or not target:
            return 0
        if query == target:
            return 1000
        if target.startswith(query):
            return 500 + len(query) * 10
        if query in target:
            pos = target.index(query)
            return 300 + (100 - min(pos, 100))

        # character-by-character fuzzy
        query_idx = 0
        target_idx = 0
        consecutive_bonus = 0
        last_match_idx = -2
        word_boundary_bonus = 0

        while query_idx < len(query) and target_idx < len(target):
            if query[query_idx] == target[target_idx]:
                if target_idx == 0 or target[target_idx - 1] in ' -_':
                    word_boundary_bonus += 20
                if target_idx == last_match_idx + 1:
                    consecutive_bonus += 15
                last_match_idx = target_idx
                query_idx += 1
            target_idx += 1

        if query_idx == len(query):
            length_bonus = max(0, 50 - (len(target) - len(query)))
            return 100 + consecutive_bonus + word_boundary_bonus + length_bonus
        return 0

    # ── category cache building ──────────────────────────────────────

    @staticmethod
    def build_grouped_category_cache(categories, skip_uncategorized=False):
        """Build grouped category cache from a list of category dicts.

        Parameters
        ----------
        categories : list[dict]
            Each dict must have ``'name'`` and ``'type'`` keys.
        skip_uncategorized : bool
            If *True*, skip categories with ``id == 1``.

        Returns
        -------
        tuple(flat, selectable, grouped)
            - *flat*: list with ``"── Income ──"`` style headers
            - *selectable*: list of category names only (no headers)
            - *grouped*: dict ``{'income': [...], 'expense': [...], 'balance_sheet': [...]}``
        """
        income_cats = []
        expense_cats = []
        balance_sheet_cats = []

        for cat in categories:
            if not cat or 'name' not in cat:
                continue
            if skip_uncategorized and cat.get('id') == 1:
                continue
            cat_type = cat.get('type', '').lower()
            cat_name = cat['name']

            if cat_type in ('income', 'revenue', 'sales', 'other income'):
                income_cats.append(cat_name)
            elif cat_type == 'expense':
                expense_cats.append(cat_name)
            else:
                balance_sheet_cats.append(cat_name)

        income_cats.sort(key=str.lower)
        expense_cats.sort(key=str.lower)
        balance_sheet_cats.sort(key=str.lower)

        grouped = {
            'income': income_cats,
            'expense': expense_cats,
            'balance_sheet': balance_sheet_cats,
        }

        flat = []
        selectable = []
        for label, cats in (("── Income ──", income_cats),
                            ("── Expense ──", expense_cats),
                            ("── Balance Sheet ──", balance_sheet_cats)):
            if cats:
                flat.append(label)
                for c in cats:
                    flat.append(c)
                    selectable.append(c)

        if not flat:
            flat = ["Uncategorized"]
            selectable = ["Uncategorized"]

        return flat, selectable, grouped

    # ── convenience ──────────────────────────────────────────────────

    def filter_and_show(self, typed_text, selectable_list, entry_widget,
                        string_var=None, on_select=None):
        """Fuzzy-filter *selectable_list* by *typed_text*, show/hide popup."""
        try:
            text = typed_text.strip().lower() if typed_text else ""
            if not text:
                self.hide_autocomplete()
                return

            scored = []
            for cat in selectable_list:
                score = self.fuzzy_match_score(text, cat.lower())
                if score > 0:
                    scored.append((cat, score))
            scored.sort(key=lambda x: x[1], reverse=True)
            matches = [cat for cat, _ in scored]

            if matches:
                self.show_autocomplete(matches, entry_widget, string_var, on_select)
            else:
                self.hide_autocomplete()
        except Exception as e:
            logger.error(f"Error in filter_and_show: {e}")
