"""
Apply Excel-like visual styling to ttk.Treeview widgets.

Uses ttk.Style properties (bordercolor, rowheight, alternating row
backgrounds) to create clear visual separation between rows and columns.

- On Windows (clam theme): bordercolor draws real internal grid lines.
- On macOS: alternating row colours and heading borders provide separation.

Usage:
    apply_grid_style(style_name="Grid.Treeview")
"""
import ttkbootstrap as ttk


def apply_grid_style(style_name, row_height=30, heading_bg="#e0e0e0",
                     line_color="#c0c0c0"):
    """Configure a Treeview style with grid-like visual appearance.

    Call once at startup; then use ``style=style_name`` on your Treeview.
    """
    style = ttk.Style()

    style.configure(
        style_name,
        rowheight=row_height,
        fieldbackground="white",
        background="white",
        bordercolor=line_color,
        lightcolor=line_color,
        darkcolor=line_color,
        borderwidth=1,
        relief="solid",
    )

    style.configure(
        f"{style_name}.Heading",
        font=("TkDefaultFont", 10, "bold"),
        background=heading_bg,
        foreground="#000000",
        bordercolor=line_color,
        lightcolor="#e8e8e8",
        darkcolor=line_color,
        borderwidth=1,
        relief="raised",
    )

    style.map(
        style_name,
        background=[("selected", "#cce5ff")],
        foreground=[("selected", "#004085")],
    )
