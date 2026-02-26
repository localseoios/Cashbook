"""
Treeview setup helpers to reduce boilerplate in management frames.

Usage:
    tree, tree_frame = create_treeview(
        parent=list_frame,
        columns={
            "id":   {"heading": "ID",   "width": 50,  "anchor": "center", "stretch": False},
            "name": {"heading": "Name", "width": 200, "anchor": "w",      "stretch": True},
        },
        height=12,
        style="Accounts.Treeview",
        layout="pack",          # or "grid"
        scrollbars="both",      # "y", "x", or "both"
    )
"""
import ttkbootstrap as ttk


def create_treeview(parent, columns, height=None, style=None,
                    layout="pack", scrollbars="both"):
    """Create a Treeview with scrollbars, headings, and column config.

    Parameters
    ----------
    parent : tk widget
        The parent frame to place the treeview in.
    columns : dict
        Ordered dict of ``{col_name: {"heading": str, "width": int, ...}}``.
        Each value may contain: heading, width, minwidth, anchor, stretch.
    height : int, optional
        Number of visible rows.
    style : str, optional
        Treeview style name (e.g. ``"Accounts.Treeview"``).
    layout : str
        ``"pack"`` or ``"grid"``.
    scrollbars : str
        ``"y"``, ``"x"``, or ``"both"``.

    Returns
    -------
    tuple[ttk.Treeview, ttk.Frame]
        The treeview widget and its containing frame.
    """
    frame = ttk.Frame(parent)

    col_names = tuple(columns.keys())
    kw = {"columns": col_names, "show": "headings"}
    if height is not None:
        kw["height"] = height
    if style is not None:
        kw["style"] = style

    tree = ttk.Treeview(frame, **kw)

    # Headings and column config
    for name, cfg in columns.items():
        h_kw = {}
        if "heading" in cfg:
            h_kw["text"] = cfg["heading"]
        if "heading_anchor" in cfg:
            h_kw["anchor"] = cfg["heading_anchor"]
        elif "anchor" in cfg:
            h_kw["anchor"] = cfg["anchor"]
        tree.heading(name, **h_kw)

        c_kw = {}
        for key in ("width", "minwidth", "anchor", "stretch"):
            if key in cfg:
                c_kw[key] = cfg[key]
        tree.column(name, **c_kw)

    # Scrollbars
    show_y = scrollbars in ("y", "both")
    show_x = scrollbars in ("x", "both")

    if show_y:
        sb_y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb_y.set)
    if show_x:
        sb_x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(xscrollcommand=sb_x.set)

    # Layout
    if layout == "grid":
        tree.grid(row=0, column=0, sticky="nsew")
        if show_y:
            sb_y.grid(row=0, column=1, sticky="ns")
        if show_x:
            sb_x.grid(row=1, column=0, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
    else:  # pack
        if show_y:
            sb_y.pack(side="right", fill="y")
        if show_x:
            sb_x.pack(side="bottom", fill="x")
        tree.pack(fill="both", expand=True)

    return tree, frame
