#!/usr/bin/env python3
"""Help Center window with searchable two-panel layout for the Cashbook application."""

import logging
import tkinter as tk
from tkinter import font as tkfont
from typing import Dict, Optional

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_content import HelpContent
from utils.help_search import HelpSearchEngine
from utils.help_faq import FAQ_ENTRIES, TROUBLESHOOTING_GUIDES

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Build a structured catalog from HelpContent.CONTEXT_HELP
# ---------------------------------------------------------------------------

def _build_catalog():
    """Build categories and articles from HelpContent data."""
    categories = {}
    articles = dict(HelpContent.HELP_ARTICLES)

    # Build category -> article mapping
    for cat_id, cat_info in HelpContent.HELP_CATEGORIES.items():
        cat_articles = [
            aid for aid, art in articles.items()
            if art.get("category") == cat_id
        ]
        if cat_articles:
            categories[cat_id] = {
                "name": cat_info["name"],
                "articles": cat_articles,
            }

    # Keyboard shortcuts as a synthetic article
    shortcut_lines = []
    for group, keys in HelpContent.KEYBOARD_SHORTCUTS.items():
        shortcut_lines.append(f"\n{group}\n")
        for key, desc in keys.items():
            shortcut_lines.append(f"  {key}  --  {desc}")
    if hasattr(HelpContent, "KEYBOARD_SHORTCUTS_EXTENDED"):
        for group, entries in HelpContent.KEYBOARD_SHORTCUTS_EXTENDED.items():
            shortcut_lines.append(f"\n{group}\n")
            for entry in entries:
                shortcut_lines.append(
                    f"  {entry['key']}  --  {entry['description']}  ({entry['context']})"
                )
    articles["keyboard_shortcuts"] = {
        "title": "Keyboard Shortcuts Reference",
        "content": "\n".join(shortcut_lines),
        "category": "reference",
        "shortcuts": [],
        "keywords": ["shortcut", "hotkey", "key", "keyboard", "binding"],
        "related": [],
    }
    if "reference" not in categories:
        categories["reference"] = {"name": "Reference", "articles": []}
    categories["reference"]["articles"].append("keyboard_shortcuts")

    # ----- FAQ articles (one per topic) -------------------------------------
    faq_article_ids = []
    for topic, entries in FAQ_ENTRIES.items():
        # Derive a stable article id from the topic name
        topic_slug = topic.lower().replace("/", "_").replace(" ", "_")
        article_id = f"faq_{topic_slug}"
        # Build content by concatenating Q&A pairs
        lines = [f"**FAQ: {topic}**\n"]
        for entry in entries:
            lines.append(f"**Q: {entry['question']}**")
            lines.append(f"A: {entry['answer']}\n")
        articles[article_id] = {
            "title": f"FAQ: {topic}",
            "content": "\n".join(lines),
            "category": "faq",
            "shortcuts": [],
            "keywords": ["faq", "question", "answer", topic.lower()],
            "related": [],
        }
        faq_article_ids.append(article_id)
    if faq_article_ids:
        categories["faq"] = {
            "name": "Frequently Asked Questions",
            "articles": faq_article_ids,
        }

    # ----- Troubleshooting articles (one per guide) -------------------------
    ts_article_ids = []
    for guide_key, guide in TROUBLESHOOTING_GUIDES.items():
        article_id = f"ts_{guide_key}"
        # Build content: title, symptoms, numbered steps
        lines = [f"**{guide['title']}**\n"]
        lines.append(f"**Symptoms:** {guide['symptoms']}\n")
        lines.append("**Steps to resolve:**\n")
        for i, step in enumerate(guide["steps"], 1):
            lines.append(f"{i}. {step}")
        articles[article_id] = {
            "title": guide["title"],
            "content": "\n".join(lines),
            "category": "troubleshooting",
            "shortcuts": [],
            "keywords": ["troubleshooting", "fix", "problem", "issue",
                         guide.get("category", "").lower()],
            "related": [guide["related_article"]] if guide.get("related_article") else [],
        }
        ts_article_ids.append(article_id)
    if ts_article_ids:
        categories["troubleshooting"] = {
            "name": "Troubleshooting",
            "articles": ts_article_ids,
        }

    return categories, articles


CATEGORIES, ARTICLES = _build_catalog()

_WELCOME_TEXT = (
    "Welcome to the Cashbook Help Center.\n\n"
    "Browse topics in the table of contents on the left, "
    "or use the search bar above to find what you need.\n\n"
    "Tip: Press F1 anywhere in the application for context-sensitive help."
)


# ---------------------------------------------------------------------------
# HelpCenter -- singleton two-panel help window
# ---------------------------------------------------------------------------

class HelpCenter:
    """Searchable two-panel Help Center window (singleton)."""

    _instance: Optional["HelpCenter"] = None
    _geometry: Optional[str] = None

    def __init__(self, context_id: Optional[str] = None):
        self._search_engine = HelpSearchEngine()
        self._search_engine.index_articles(ARTICLES)
        self._search_after_id = None
        self._current_article: Optional[str] = None
        self._build_window()
        self._populate_toc()
        article_id = self._resolve_context(context_id)
        if article_id:
            self._navigate_to(article_id)
        else:
            self._show_welcome()

    @staticmethod
    def _resolve_context(context_id):
        """Resolve a context_id to an article key. Checks direct match first,
        then looks up articles by their context_id field."""
        if not context_id:
            return None
        if context_id in ARTICLES:
            return context_id
        for aid, art in ARTICLES.items():
            if art.get("context_id") == context_id:
                return aid
        return None

    # ---- construction ------------------------------------------------------

    def _build_window(self):
        self.win = tk.Toplevel()
        self.win.title("Help Center - Cashbook")
        self.win.minsize(800, 600)
        if HelpCenter._geometry:
            self.win.geometry(HelpCenter._geometry)
        else:
            self.win.geometry("900x620")
            self.win.update_idletasks()
            x = (self.win.winfo_screenwidth() - 900) // 2
            y = (self.win.winfo_screenheight() - 620) // 2
            self.win.geometry(f"900x620+{x}+{y}")
        self.win.resizable(True, True)
        self.win.protocol("WM_DELETE_WINDOW", self._on_close)
        self.win.bind("<Escape>", lambda _e: self._on_close())

        # -- top search bar --------------------------------------------------
        search_frame = ttk.Frame(self.win, padding=(8, 6))
        search_frame.pack(fill="x")
        ttk.Label(search_frame, text="Search:").pack(side="left", padx=(0, 4))
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search_changed)
        self._search_entry = ttk.Entry(
            search_frame, textvariable=self._search_var, width=50
        )
        self._search_entry.pack(side="left", fill="x", expand=True)
        self._clear_btn = ttk.Button(
            search_frame, text="Clear", width=6, bootstyle=SECONDARY,
            command=self._clear_search,
        )
        self._clear_btn.pack(side="left", padx=(4, 0))

        # -- paned body ------------------------------------------------------
        paned = ttk.PanedWindow(self.win, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # left: TOC
        toc_frame = ttk.Frame(paned, width=240)
        self._toc_tree = ttk.Treeview(toc_frame, show="tree", selectmode="browse")
        toc_scroll = ttk.Scrollbar(toc_frame, orient="vertical",
                                   command=self._toc_tree.yview)
        self._toc_tree.configure(yscrollcommand=toc_scroll.set)
        self._toc_tree.pack(side="left", fill="both", expand=True)
        toc_scroll.pack(side="right", fill="y")
        self._toc_tree.bind("<<TreeviewSelect>>", self._on_toc_select)
        paned.add(toc_frame, weight=0)

        # right: content
        content_frame = ttk.Frame(paned)
        self._text = tk.Text(
            content_frame, wrap="word", padx=12, pady=10, state="disabled",
            cursor="arrow", relief="flat", borderwidth=0,
        )
        content_scroll = ttk.Scrollbar(
            content_frame, orient="vertical", command=self._text.yview
        )
        self._text.configure(yscrollcommand=content_scroll.set)
        self._text.pack(side="left", fill="both", expand=True)
        content_scroll.pack(side="right", fill="y")
        paned.add(content_frame, weight=1)

        self._configure_tags()
        self._search_entry.focus_set()

    def _configure_tags(self):
        default_family = tkfont.nametofont("TkDefaultFont").actual("family")
        fixed_family = tkfont.nametofont("TkFixedFont").actual("family")

        t = self._text
        t.tag_configure("heading1", font=(default_family, 14, "bold"),
                        spacing1=8, spacing3=4)
        t.tag_configure("heading2", font=(default_family, 12, "bold"),
                        spacing1=6, spacing3=2)
        t.tag_configure("bold", font=(default_family, 10, "bold"))
        t.tag_configure("italic", font=(default_family, 10, "italic"))
        t.tag_configure("bullet", lmargin1=20, lmargin2=34)
        t.tag_configure("tip", lmargin1=16, lmargin2=16, foreground="#006400")
        t.tag_configure("shortcut", font=(fixed_family, 10))
        t.tag_configure("link", foreground="#0066CC", underline=True)
        t.tag_configure("search_match", background="#FFFF80")
        t.tag_bind("link", "<Enter>",
                   lambda _e: self._text.configure(cursor="hand2"))
        t.tag_bind("link", "<Leave>",
                   lambda _e: self._text.configure(cursor="arrow"))
        t.tag_bind("link", "<Button-1>", self._on_link_click)

    # ---- TOC ---------------------------------------------------------------

    def _populate_toc(self, filter_ids=None):
        """Fill TOC tree. If filter_ids given, show only those articles."""
        self._toc_tree.delete(*self._toc_tree.get_children())
        first_article = None
        for cat_id, cat in CATEGORIES.items():
            visible = [a for a in cat["articles"]
                       if filter_ids is None or a in filter_ids]
            if not visible:
                continue
            parent = self._toc_tree.insert(
                "", "end", iid=f"cat_{cat_id}", text=cat["name"], open=True
            )
            for aid in visible:
                art = ARTICLES[aid]
                self._toc_tree.insert(
                    parent, "end", iid=aid, text=art["title"]
                )
                if first_article is None:
                    first_article = aid
        return first_article

    # ---- content rendering -------------------------------------------------

    def _show_welcome(self):
        self._set_text_content(lambda: self._render_welcome())

    def _render_welcome(self):
        t = self._text
        t.insert("end", "Help Center\n", "heading1")
        t.insert("end", "\n")
        for line in _WELCOME_TEXT.strip().split("\n"):
            if line.startswith("Tip:"):
                t.insert("end", line + "\n", "tip")
            else:
                t.insert("end", line + "\n")

    def _display_article(self, article_id, highlight_query=None):
        art = ARTICLES.get(article_id)
        if not art:
            return
        self._current_article = article_id
        self._set_text_content(
            lambda: self._render_article(art, highlight_query)
        )

    def _render_article(self, art, highlight_query=None):
        t = self._text
        t.insert("end", art["title"] + "\n", "heading1")
        t.insert("end", "\n")

        # Parse content -- simple markdown-like formatting
        for raw_line in art["content"].strip().split("\n"):
            line = raw_line.strip()
            if not line:
                t.insert("end", "\n")
                continue
            # Strip emoji sequences (unicode range)
            cleaned = self._strip_emoji(line)
            if cleaned.startswith("**") and cleaned.endswith("**"):
                t.insert("end", cleaned[2:-2] + "\n", "heading2")
            elif cleaned.startswith("**") and "**" in cleaned[2:]:
                # Bold prefix then normal text
                end_b = cleaned.index("**", 2)
                t.insert("end", cleaned[2:end_b], "bold")
                t.insert("end", cleaned[end_b + 2:] + "\n")
            elif cleaned.startswith("* ") or cleaned.startswith("- ") or cleaned.startswith("  "):
                bullet_text = cleaned.lstrip("*- ").strip()
                t.insert("end", "  " + bullet_text + "\n", "bullet")
            else:
                t.insert("end", cleaned + "\n")

        # Shortcuts section
        if art.get("shortcuts"):
            t.insert("end", "\n")
            t.insert("end", "Keyboard Shortcuts\n", "heading2")
            for s in art["shortcuts"]:
                t.insert("end", "  " + s + "\n", "shortcut")

        # Related articles as links
        if art.get("related"):
            t.insert("end", "\n")
            t.insert("end", "Related Topics\n", "heading2")
            for rel_id in art["related"]:
                rel = ARTICLES.get(rel_id)
                if rel:
                    tag_name = f"link_{rel_id}"
                    t.tag_configure(tag_name)
                    # Inherit link styling
                    for opt in ("foreground", "underline"):
                        val = t.tag_cget("link", opt)
                        if val:
                            t.tag_configure(tag_name, **{opt: val})
                    t.insert("end", "  " + rel["title"] + "\n",
                             ("link", tag_name))

        # Highlight search terms
        if highlight_query:
            self._apply_highlight(highlight_query)

    def _apply_highlight(self, query):
        """Highlight occurrences of search terms in the text widget."""
        positions = self._search_engine.highlight_terms(
            self._text.get("1.0", "end"), query
        )
        for start_idx, end_idx in positions:
            s = f"1.0+{start_idx}c"
            e = f"1.0+{end_idx}c"
            self._text.tag_add("search_match", s, e)

    @staticmethod
    def _strip_emoji(text):
        """Remove common emoji/unicode decorations from help text."""
        import re
        # Remove emoji sequences: surrogate pairs and common emoji ranges
        return re.sub(
            r'[\U0001F300-\U0001F9FF\u2600-\u27BF\u2328\uFE0F\u200D]+', '', text
        ).strip()

    def _set_text_content(self, render_fn):
        t = self._text
        t.configure(state="normal")
        t.delete("1.0", "end")
        render_fn()
        t.configure(state="disabled")
        t.yview_moveto(0)

    # ---- search ------------------------------------------------------------

    def _on_search_changed(self, *_args):
        if self._search_after_id:
            self.win.after_cancel(self._search_after_id)
        self._search_after_id = self.win.after(200, self._run_search)

    def _run_search(self):
        query = self._search_var.get().strip()
        if not query:
            self._populate_toc()
            self._show_welcome()
            return
        results = self._search_engine.search(query)
        if not results:
            self._populate_toc(filter_ids=set())
            self._set_text_content(
                lambda: self._text.insert("end", "No results found.\n")
            )
            return
        matched_ids = {r[0] for r in results}
        first = self._populate_toc(filter_ids=matched_ids)
        # Display top result
        top_id = results[0][0]
        self._display_article(top_id, highlight_query=query)
        # Select in tree
        if self._toc_tree.exists(top_id):
            self._toc_tree.selection_set(top_id)
            self._toc_tree.see(top_id)

    def _clear_search(self):
        self._search_var.set("")
        self._search_entry.focus_set()

    # ---- events ------------------------------------------------------------

    def _on_toc_select(self, _event):
        sel = self._toc_tree.selection()
        if not sel:
            return
        item_id = sel[0]
        if item_id.startswith("cat_"):
            return  # category node, ignore
        query = self._search_var.get().strip() or None
        self._display_article(item_id, highlight_query=query)

    def _on_link_click(self, event):
        idx = self._text.index(f"@{event.x},{event.y}")
        tags = self._text.tag_names(idx)
        for tag in tags:
            if tag.startswith("link_"):
                target_id = tag[5:]
                self._navigate_to(target_id)
                return

    def _navigate_to(self, article_id):
        """Select an article in the TOC and display it."""
        if not self._toc_tree.exists(article_id):
            # May need to restore full TOC first
            self._search_var.set("")
            self._populate_toc()
        if self._toc_tree.exists(article_id):
            self._toc_tree.selection_set(article_id)
            self._toc_tree.see(article_id)
        self._display_article(article_id)

    def _on_close(self):
        HelpCenter._geometry = self.win.geometry()
        HelpCenter._instance = None
        self.win.destroy()

    # ---- public API --------------------------------------------------------

    @classmethod
    def show(cls, context_id: Optional[str] = None):
        """Open or bring to front the Help Center. Optionally navigate to article."""
        if cls._instance is not None:
            try:
                cls._instance.win.lift()
                cls._instance.win.focus_set()
                if context_id:
                    resolved = cls._resolve_context(context_id)
                    if resolved:
                        cls._instance._navigate_to(resolved)
                return
            except tk.TclError:
                cls._instance = None
        cls._instance = cls(context_id=context_id)


# ---------------------------------------------------------------------------
# Backward-compatible wrappers
# ---------------------------------------------------------------------------

class HelpDialog:
    """Legacy wrapper -- delegates to HelpCenter."""

    _active_dialogs = {}

    @staticmethod
    def show_context_help(context: str, help_content: Dict):
        """Show context-sensitive help via the Help Center."""
        HelpCenter.show(context_id=context)

    @staticmethod
    def show_keyboard_shortcuts():
        """Show keyboard shortcuts in the Help Center."""
        HelpCenter.show(context_id="keyboard_shortcuts")


def show_context_help(context: str, help_content: Dict):
    """Module-level backward-compatible wrapper."""
    HelpCenter.show(context_id=context)


def show_keyboard_shortcuts():
    """Module-level backward-compatible wrapper."""
    HelpCenter.show(context_id="keyboard_shortcuts")
