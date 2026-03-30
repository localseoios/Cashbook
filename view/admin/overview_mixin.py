"""Overview/Dashboard section mixin for AdminFrame — bento grid layout."""
import logging
import math
import os
import shutil
import sqlite3
import tkinter as tk
from datetime import datetime, timedelta

import ttkbootstrap as ttk
from ttkbootstrap.constants import (
    DANGER,
    INFO,
    PRIMARY,
    SECONDARY,
    SUCCESS,
    WARNING,
)

from utils.db_utils import get_db_connection
from utils.tooltip_utils import add_tooltip

logger = logging.getLogger(__name__)

# Bento card accent colors
_CARD_COLORS = {
    'blue': {'bg': '#EBF5FB', 'accent': '#0078D4', 'fg': '#1B4F72'},
    'green': {'bg': '#EAFAF1', 'accent': '#27AE60', 'fg': '#1E8449'},
    'orange': {'bg': '#FEF5E7', 'accent': '#F39C12', 'fg': '#935116'},
    'red': {'bg': '#FDEDEC', 'accent': '#E74C3C', 'fg': '#922B21'},
    'purple': {'bg': '#F4ECF7', 'accent': '#8E44AD', 'fg': '#6C3483'},
    'teal': {'bg': '#E8F8F5', 'accent': '#1ABC9C', 'fg': '#148F77'},
}

_CARD_COLORS_DARK = {
    'blue': {'bg': '#1B2838', 'accent': '#3498DB', 'fg': '#AED6F1'},
    'green': {'bg': '#1B2E1B', 'accent': '#2ECC71', 'fg': '#ABEBC6'},
    'orange': {'bg': '#2E2415', 'accent': '#F39C12', 'fg': '#FAD7A0'},
    'red': {'bg': '#2E1B1B', 'accent': '#E74C3C', 'fg': '#F5B7B1'},
    'purple': {'bg': '#271B2E', 'accent': '#9B59B6', 'fg': '#D2B4DE'},
    'teal': {'bg': '#1B2E2B', 'accent': '#1ABC9C', 'fg': '#A3E4D7'},
}

# Health status styling
_HEALTH_STYLES = {
    'good': {
        'light': {'bg': '#E8F8F0', 'accent': '#27AE60', 'fg': '#1E8449', 'icon': '\u2713', 'label': 'Healthy'},
        'dark':  {'bg': '#1B2E1B', 'accent': '#2ECC71', 'fg': '#ABEBC6', 'icon': '\u2713', 'label': 'Healthy'},
    },
    'warning': {
        'light': {'bg': '#FEF5E7', 'accent': '#F39C12', 'fg': '#935116', 'icon': '\u26A0', 'label': 'Warning'},
        'dark':  {'bg': '#2E2415', 'accent': '#F39C12', 'fg': '#FAD7A0', 'icon': '\u26A0', 'label': 'Warning'},
    },
    'error': {
        'light': {'bg': '#FDEDEC', 'accent': '#E74C3C', 'fg': '#922B21', 'icon': '\u2717', 'label': 'Critical'},
        'dark':  {'bg': '#2E1B1B', 'accent': '#E74C3C', 'fg': '#F5B7B1', 'icon': '\u2717', 'label': 'Critical'},
    },
}


class OverviewMixin:
    """Dashboard overview methods extracted from AdminFrame."""

    def create_dashboard_overview(self):
        """Create bento grid dashboard that fits without scrolling."""
        colors = self._get_theme_colors()
        is_dark = self._is_dark_theme()
        palette = _CARD_COLORS_DARK if is_dark else _CARD_COLORS

        # Main bento container using grid
        bento = ttk.Frame(self.content_frame)
        bento.pack(fill="both", expand=True)

        # Configure 4-column responsive grid
        for i in range(4):
            bento.grid_columnconfigure(i, weight=1, uniform="bento")
        # Row weights: metrics(0), main content(3), health(0), actions(0)
        bento.grid_rowconfigure(0, weight=0)
        bento.grid_rowconfigure(1, weight=3, minsize=220)
        bento.grid_rowconfigure(2, weight=0)
        bento.grid_rowconfigure(3, weight=0)

        # === ROW 0: Metric tiles ===
        self._create_metric_tiles(bento, palette, colors)

        # === ROW 1: Main content area (activity + chart) ===
        self._create_main_content(bento, palette, colors, is_dark)

        # === ROW 2: Health status cards ===
        self._create_health_row(bento, colors, is_dark)

        # === ROW 3: Quick action buttons ===
        self._create_quick_actions_row(bento, palette, colors)

    # Cache for metric tile icons
    _metric_icons = {}

    def _load_metric_icon(self, icon_path, size=32):
        """Load and cache a PNG icon for metric tiles."""
        cache_key = f"{icon_path}_{size}"
        if cache_key in self._metric_icons:
            return self._metric_icons[cache_key]
        try:
            from PIL import Image, ImageTk
            from utils.app_initialization import get_resource_path
            full_path = get_resource_path(icon_path)
            if os.path.exists(full_path):
                img = Image.open(full_path).resize((size, size), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self._metric_icons[cache_key] = photo
                return photo
        except Exception as e:
            logger.debug(f"Could not load metric icon {icon_path}: {e}")
        return None

    def _create_metric_tiles(self, parent, palette, colors):
        """Create the top row of compact metric cards with icons."""
        # Users
        user_count = self.get_user_count()
        active_today = self.get_active_user_count()
        self._bento_metric(parent, str(user_count), "Users",
                           f"{active_today} active today",
                           palette['blue'], 0, 0,
                           icon_path="resources/admin/user.png")

        # Companies
        company_count = self.get_company_count()
        self._bento_metric(parent, str(company_count), "Companies",
                           "Registered databases",
                           palette['teal'], 0, 1,
                           icon_path="resources/admin/companies.png")

        # Backup
        backup_age = self._get_backup_age_text()
        backup_color = 'green'
        if "Never" in backup_age or "30+" in backup_age:
            backup_color = 'red'
        elif "day" in backup_age and not backup_age.startswith("Today") and not backup_age.startswith("1 day"):
            backup_color = 'orange'
        self._bento_metric(parent, backup_age, "Last Backup",
                           "System backup status",
                           palette[backup_color], 0, 2,
                           icon_path="resources/admin/backup_icon.png")

        # System status
        system_ok, status_text, detail = self._compute_system_status()
        status_color = 'green' if system_ok else 'red'
        if "Warning" in status_text:
            status_color = 'orange'
        self._bento_metric(parent, status_text, "System",
                           detail, palette[status_color], 0, 3,
                           icon_path="resources/admin/system.png")

    def _bento_metric(self, parent, value, title, subtitle, color_scheme, row, col,
                      icon_path=None):
        """Create a single bento metric tile with colored accent and optional icon."""
        card = tk.Frame(parent, bg=color_scheme['bg'], highlightthickness=0)
        card.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")

        # Left accent bar
        accent = tk.Frame(card, bg=color_scheme['accent'], width=4)
        accent.pack(side="left", fill="y")

        # Content area
        content = tk.Frame(card, bg=color_scheme['bg'])
        content.pack(side="left", fill="both", expand=True, padx=12, pady=10)

        # Top row: title + icon
        top = tk.Frame(content, bg=color_scheme['bg'])
        top.pack(fill="x")

        tk.Label(top, text=title.upper(), font=("TkDefaultFont", 8),
                 fg=color_scheme['accent'], bg=color_scheme['bg']).pack(side="left", anchor="w")

        # Icon on the right
        if icon_path:
            icon = self._load_metric_icon(icon_path, 32)
            if icon:
                icon_label = tk.Label(top, image=icon, bg=color_scheme['bg'])
                icon_label.image = icon  # prevent GC
                icon_label.pack(side="right")

        # Value (large, bold)
        tk.Label(content, text=value, font=("TkDefaultFont", 20, "bold"),
                 fg=color_scheme['fg'], bg=color_scheme['bg']).pack(anchor="w")

        # Subtitle (small, muted)
        tk.Label(content, text=subtitle, font=("TkDefaultFont", 8),
                 fg=color_scheme['accent'], bg=color_scheme['bg']).pack(anchor="w")

    def _create_main_content(self, parent, palette, colors, is_dark):
        """Create the middle row: activity feed + company chart."""
        # Left: Recent Activity (spans 2 columns)
        activity_card = tk.Frame(parent, bg=colors['card'],
                                 highlightbackground=colors['border'],
                                 highlightthickness=1)
        activity_card.grid(row=1, column=0, columnspan=2, padx=6, pady=6,
                           sticky="nsew")
        self._build_activity_feed(activity_card, colors)

        # Right: Company distribution chart (spans 2 columns)
        chart_card = tk.Frame(parent, bg=colors['card'],
                              highlightbackground=colors['border'],
                              highlightthickness=1)
        chart_card.grid(row=1, column=2, columnspan=2, padx=6, pady=6,
                        sticky="nsew")
        self._build_company_chart(chart_card, colors, is_dark)

    def _build_activity_feed(self, parent, colors):
        """Build the recent activity feed with styled row items."""
        # Header
        header = tk.Frame(parent, bg=colors['card'])
        header.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(header, text="Recent Activity", font=("TkDefaultFont", 11, "bold"),
                 fg=colors['text'], bg=colors['card']).pack(side="left")

        refresh_btn = ttk.Button(header, text="Refresh",
                                 command=self.manual_refresh_activity,
                                 bootstyle="link", cursor="hand2")
        refresh_btn.pack(side="right")

        # Separator
        ttk.Separator(parent).pack(fill="x", padx=12)

        # Scrollable activity list container
        list_outer = tk.Frame(parent, bg=colors['card'])
        list_outer.pack(fill="both", expand=True, padx=0, pady=0)

        # Canvas + scrollbar for scrollable activity rows
        self._activity_canvas = tk.Canvas(
            list_outer, bg=colors['card'], highlightthickness=0, borderwidth=0
        )
        self._activity_canvas.pack(side="left", fill="both", expand=True)

        self._activity_inner = tk.Frame(self._activity_canvas, bg=colors['card'])
        self._activity_canvas_window = self._activity_canvas.create_window(
            (0, 0), window=self._activity_inner, anchor="nw"
        )

        def _on_activity_configure(event):
            self._activity_canvas.configure(scrollregion=self._activity_canvas.bbox("all"))

        def _on_canvas_configure(event):
            self._activity_canvas.itemconfig(self._activity_canvas_window, width=event.width)

        self._activity_inner.bind("<Configure>", _on_activity_configure)
        self._activity_canvas.bind("<Configure>", _on_canvas_configure)

        # Mouse wheel scrolling
        def _on_mousewheel(event):
            self._activity_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self._activity_canvas.bind("<MouseWheel>", _on_mousewheel)
        self._activity_inner.bind("<MouseWheel>", _on_mousewheel)

        self.load_recent_activity()

    def _build_company_chart(self, parent, colors, is_dark):
        """Build the company distribution donut chart using Canvas."""
        # Header
        header = tk.Frame(parent, bg=colors['card'])
        header.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(header, text="Company Distribution", font=("TkDefaultFont", 11, "bold"),
                 fg=colors['text'], bg=colors['card']).pack(side="left")

        # Separator
        ttk.Separator(parent).pack(fill="x", padx=12)

        # Chart + legend container
        chart_area = tk.Frame(parent, bg=colors['card'])
        chart_area.pack(fill="both", expand=True, padx=12, pady=8)

        company_counts = self._get_company_transaction_counts()

        if not company_counts:
            # Empty state
            tk.Label(chart_area, text="No transaction data yet",
                     font=("TkDefaultFont", 10), fg=colors['text_muted'],
                     bg=colors['card']).pack(expand=True)
            company_count = self.get_company_count()
            if company_count > 0:
                tk.Label(chart_area,
                         text=f"{company_count} companies registered — add transactions to see distribution",
                         font=("TkDefaultFont", 9), fg=colors['text_muted'],
                         bg=colors['card']).pack()
            return

        # Sort and take top 5
        sorted_companies = sorted(company_counts.items(), key=lambda x: x[1], reverse=True)
        top = sorted_companies[:5]
        other_count = sum(c for _, c in sorted_companies[5:])
        if other_count > 0:
            top.append(("Other", other_count))

        total = sum(c for _, c in top)
        chart_colors = ['#0078D4', '#27AE60', '#F39C12', '#E74C3C', '#8E44AD', '#95A5A6']

        # Canvas for donut chart
        canvas = tk.Canvas(chart_area, bg=colors['card'], highlightthickness=0,
                           width=160, height=160)
        canvas.pack(side="left", padx=(0, 15))

        # Draw donut arcs
        cx, cy, r_outer, r_inner = 80, 80, 65, 35
        start = 90  # Start from top
        for i, (name, count) in enumerate(top):
            extent = (count / total) * 360 if total > 0 else 0
            color = chart_colors[i % len(chart_colors)]
            # Outer arc
            canvas.create_arc(
                cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer,
                start=start, extent=-extent, fill=color, outline=colors['card'],
                width=2
            )
            start -= extent

        # Inner circle to make it a donut
        canvas.create_oval(
            cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner,
            fill=colors['card'], outline=colors['card']
        )
        # Center text
        canvas.create_text(cx, cy - 6, text=str(total),
                           font=("TkDefaultFont", 14, "bold"),
                           fill=colors['text'])
        canvas.create_text(cx, cy + 10, text="total",
                           font=("TkDefaultFont", 8), fill=colors['text_muted'])

        # Legend
        legend = tk.Frame(chart_area, bg=colors['card'])
        legend.pack(side="left", fill="both", expand=True)

        for i, (name, count) in enumerate(top):
            color = chart_colors[i % len(chart_colors)]
            pct = round((count / total) * 100) if total > 0 else 0

            row = tk.Frame(legend, bg=colors['card'])
            row.pack(fill="x", pady=2)

            # Color dot
            dot_canvas = tk.Canvas(row, width=10, height=10,
                                   bg=colors['card'], highlightthickness=0)
            dot_canvas.pack(side="left", padx=(0, 6), pady=2)
            dot_canvas.create_oval(1, 1, 9, 9, fill=color, outline=color)

            # Name + count
            display_name = name if len(name) <= 18 else name[:16] + ".."
            tk.Label(row, text=display_name, font=("TkDefaultFont", 9),
                     fg=colors['text'], bg=colors['card'],
                     anchor="w").pack(side="left")
            tk.Label(row, text=f"{pct}%", font=("TkDefaultFont", 9, "bold"),
                     fg=colors['text_secondary'], bg=colors['card']).pack(side="right")

    # ── Health status row ──────────────────────────────────────

    def _create_health_row(self, parent, colors, is_dark):
        """Create row 2: four health status cards spanning all columns."""
        theme_key = 'dark' if is_dark else 'light'

        checks = [
            ("Database", "Database connectivity and integrity", self.check_database_health()),
            ("Disk Space", "Available storage on system drive", self.check_disk_space()),
            ("Backup", "Backup recency and schedule status", self.check_backup_status()),
            ("Performance", "Query response time and memory", self.check_performance()),
        ]

        for col, (name, description, status) in enumerate(checks):
            style = _HEALTH_STYLES.get(status, _HEALTH_STYLES['warning'])[theme_key]

            card = tk.Frame(
                parent, bg=style['bg'],
                highlightbackground=style['accent'],
                highlightthickness=1,
            )
            card.grid(row=2, column=col, padx=6, pady=(0, 6), sticky="nsew")

            # Inner padding frame
            inner = tk.Frame(card, bg=style['bg'])
            inner.pack(fill="both", expand=True, padx=12, pady=10)

            # Top row: icon + status label
            top_row = tk.Frame(inner, bg=style['bg'])
            top_row.pack(fill="x")

            # Status icon (colored circle with checkmark/warning)
            icon_canvas = tk.Canvas(
                top_row, width=24, height=24,
                bg=style['bg'], highlightthickness=0,
            )
            icon_canvas.pack(side="left", padx=(0, 8))
            # Draw filled circle
            icon_canvas.create_oval(2, 2, 22, 22, fill=style['accent'], outline=style['accent'])
            # Draw icon text on circle
            icon_canvas.create_text(
                12, 12, text=style['icon'],
                font=("TkDefaultFont", 10, "bold"),
                fill="#FFFFFF",
            )

            # Status label on the right
            status_label_text = style['label']
            tk.Label(
                top_row, text=status_label_text,
                font=("TkDefaultFont", 9, "bold"),
                fg=style['accent'], bg=style['bg'],
            ).pack(side="right")

            # Check name (full, prominent)
            tk.Label(
                inner, text=name,
                font=("TkDefaultFont", 11, "bold"),
                fg=style['fg'], bg=style['bg'],
                anchor="w",
            ).pack(fill="x", pady=(6, 2))

            # Description
            tk.Label(
                inner, text=description,
                font=("TkDefaultFont", 8),
                fg=style['accent'], bg=style['bg'],
                anchor="w",
            ).pack(fill="x")

            add_tooltip(card, f"{name}: {status_label_text}")

    # ── Quick actions row ──────────────────────────────────────

    def _create_quick_actions_row(self, parent, palette, colors):
        """Create row 3: quick action buttons."""
        self._quick_action_tile(parent, "Add User", "Create account",
                                lambda: self.quick_add_user(), row=3, col=0)
        self._quick_action_tile(parent, "New Company", "Setup database",
                                lambda: self.quick_add_company(), row=3, col=1)
        self._quick_action_tile(parent, "Backup Now", "Create backup",
                                lambda: self.quick_backup(), row=3, col=2)

    def _create_bottom_row(self, parent, palette, colors):
        """Legacy method — no longer used, kept for compatibility."""
        pass

    def _quick_action_tile(self, parent, title, subtitle, command, row=0, col=0):
        """Create a quick action button tile."""
        btn = ttk.Button(parent, text=f"{title}\n{subtitle}",
                         command=command, bootstyle="outline")
        btn.grid(row=row, column=col, padx=6, pady=(0, 6), sticky="nsew", ipady=6)

    def _refresh_overview_stats(self):
        """Rebuild the overview to reflect latest data."""
        if self.current_section != "overview":
            return
        try:
            for widget in self.content_frame.winfo_children():
                widget.destroy()
            self.create_dashboard_overview()
        except Exception as e:
            logger.error(f"Error refreshing overview stats: {e}")

    # ── Data retrieval helpers ──────────────────────────────────

    def _get_weekly_transaction_data(self):
        """Get transaction counts per day for the last 7 days across all companies."""
        try:
            from model.company_registry import CompanyRegistry

            today = datetime.now().date()
            dates = [(today - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6, -1, -1)]
            counts = {d: 0 for d in dates}
            start_date = dates[0]

            registry = CompanyRegistry(self.db.users_db)
            companies = registry.get_all_companies()

            for company in companies:
                db_file = company.get('db_filename', '')
                if not db_file or not os.path.exists(db_file):
                    continue
                try:
                    with get_db_connection(db_file) as (conn, cursor):
                        cursor.execute("SELECT date FROM transactions LIMIT 1")
                        sample = cursor.fetchone()
                        if not sample or not sample[0]:
                            continue

                        sample_date = sample[0]
                        if '/' in sample_date:
                            date_expr = (
                                "substr(date,7,4)||'-'||substr(date,4,2)||'-'||substr(date,1,2)"
                            )
                        else:
                            date_expr = "date"

                        query = (
                            f"SELECT {date_expr} as norm_date, COUNT(*) "
                            f"FROM transactions "
                            f"WHERE {date_expr} >= ? "
                            f"GROUP BY norm_date"
                        )
                        cursor.execute(query, (start_date,))
                        for row in cursor.fetchall():
                            d = row[0]
                            if d in counts:
                                counts[d] += row[1]
                except Exception as e:
                    logger.debug(f"Error querying {db_file}: {e}")
                    continue

            return counts

        except Exception as e:
            logger.warning(f"Error getting weekly transaction data: {e}")
            return {}

    def _get_company_transaction_counts(self):
        """Get total transaction count per company."""
        try:
            from model.company_registry import CompanyRegistry

            registry = CompanyRegistry(self.db.users_db)
            companies = registry.get_all_companies()
            result = {}

            for company in companies:
                db_file = company.get('db_filename', '')
                name = company.get('name', db_file)
                if not db_file or not os.path.exists(db_file):
                    continue
                try:
                    with get_db_connection(db_file) as (conn, cursor):
                        cursor.execute("SELECT COUNT(*) FROM transactions")
                        count = cursor.fetchone()[0]
                        if count > 0:
                            result[name] = count
                except Exception as e:
                    logger.debug(f"Error counting transactions in {db_file}: {e}")
                    continue

            return result

        except Exception as e:
            logger.warning(f"Error getting company transaction counts: {e}")
            return {}

    def _get_backup_age_text(self):
        """Get human-readable backup age for the dashboard card."""
        try:
            import glob as _glob
            backup_dir = self.get_backup_directory() if hasattr(self, 'get_backup_directory') else os.path.join(os.getcwd(), "backups")
            if not os.path.exists(backup_dir):
                return "Never"
            zips = sorted(
                _glob.glob(os.path.join(backup_dir, "cashbook_backup_*.zip")),
                key=os.path.getmtime, reverse=True,
            )
            if not zips:
                return "Never"
            mod_time = datetime.fromtimestamp(os.path.getmtime(zips[0]))
            days = (datetime.now() - mod_time).days
            if days == 0:
                return "Today"
            elif days == 1:
                return "1 day ago"
            elif days <= 30:
                return f"{days} days ago"
            else:
                return "30+ days ago"
        except Exception:
            return "Unknown"

    # ── Health check methods ────────────────────────────────────

    def create_metric_card(self, parent, title, value, subtitle, style, row, col):
        """Create a metric display card (legacy — kept for compatibility)."""
        card = ttk.Labelframe(parent, text=title, padding=15, bootstyle=style)
        card.grid(row=row, column=col, padx=8, pady=5, sticky="nsew")
        value_label = ttk.Label(card, text=value, font=("TkDefaultFont", 18, "bold"))
        value_label.pack()
        subtitle_label = ttk.Label(card, text=subtitle, font=("TkDefaultFont", 9),
                                   bootstyle="secondary")
        subtitle_label.pack(pady=(3, 0))

    def _compute_system_status(self):
        """Compute actual system status."""
        db_health = self.check_database_health()
        disk_health = self.check_disk_space()

        if db_health == "error":
            return False, "Error", "Cannot reach database"
        if disk_health == "error":
            return False, "Low Disk", "Disk space critical"
        if disk_health == "warning":
            return True, "Warning", "Disk space low"
        return True, "Online", "All systems operational"

    def check_database_health(self):
        """Check database connectivity and health"""
        try:
            with get_db_connection(self.db.users_db) as (conn, cursor):
                cursor.execute("SELECT 1")
                return "good"
        except Exception:
            return "error"

    def check_disk_space(self):
        """Check available disk space"""
        try:
            total, used, free = shutil.disk_usage(".")
            free_gb = free // (1024**3)
            if free_gb > 5:
                return "good"
            elif free_gb > 1:
                return "warning"
            else:
                return "error"
        except Exception:
            return "warning"

    def check_backup_status(self):
        """Check backup status based on last backup date"""
        try:
            backup_locations = ['./backups', 'backups', '../backups']
            backup_folder = None

            for loc in backup_locations:
                if os.path.exists(loc) and os.path.isdir(loc):
                    backup_folder = loc
                    break

            if not backup_folder:
                return "warning"

            backup_files = []
            for item in os.listdir(backup_folder):
                item_path = os.path.join(backup_folder, item)
                if os.path.isdir(item_path) or item.endswith('.db'):
                    backup_files.append((item_path, os.path.getmtime(item_path)))

            if not backup_files:
                return "warning"

            most_recent = max(backup_files, key=lambda x: x[1])
            last_backup_time = datetime.fromtimestamp(most_recent[1])
            days_since_backup = (datetime.now() - last_backup_time).days

            if days_since_backup <= 7:
                return "good"
            elif days_since_backup <= 30:
                return "warning"
            else:
                return "error"

        except Exception as e:
            logger.error(f"Error checking backup status: {e}")
            return "warning"

    def check_performance(self):
        """Check system performance"""
        try:
            import time

            start_time = time.time()
            with get_db_connection(self.db.users_db) as (conn, cursor):
                cursor.execute("SELECT COUNT(*) FROM users")
                cursor.fetchone()
                response_time = time.time() - start_time

                try:
                    import psutil
                    memory_percent = psutil.virtual_memory().percent
                    if memory_percent > 90:
                        return "error"
                    elif memory_percent > 75:
                        return "warning"
                except ImportError:
                    pass

                if response_time < 0.1:
                    return "good"
                elif response_time < 0.5:
                    return "warning"
                else:
                    return "error"
        except Exception as e:
            logger.error(f"Error checking performance: {e}")
            return "warning"

    # ── Activity feed ───────────────────────────────────────────

    def load_recent_activity(self):
        """Load recent system activity into styled row frames."""
        # Check that the activity inner frame exists and is valid
        if not hasattr(self, '_activity_inner'):
            return
        try:
            if not self._activity_inner.winfo_exists():
                return
        except Exception:
            return

        colors = self._get_theme_colors()
        is_dark = self._is_dark_theme()

        # Clear existing rows
        for widget in self._activity_inner.winfo_children():
            widget.destroy()

        try:
            from utils.activity_logger import get_recent_activities

            activities = get_recent_activities(limit=10, db_path=self.db.users_db)

            if activities:
                # Alternating row colors
                if is_dark:
                    row_colors = [colors['card'], '#1E2A3A']
                else:
                    row_colors = [colors['card'], '#F8F9FA']

                for idx, activity in enumerate(activities):
                    row_bg = row_colors[idx % 2]
                    self._create_activity_row(
                        self._activity_inner, activity, row_bg, colors, idx
                    )
            else:
                self._create_empty_activity_state(self._activity_inner, colors)

        except Exception as e:
            logger.error(f"Error loading recent activities: {e}")
            # Fallback: show basic system info
            fallback_activities = [
                {
                    'time': datetime.now().strftime('%H:%M'),
                    'icon': '\u2713',
                    'description': 'System started successfully',
                },
                {
                    'time': datetime.now().strftime('%H:%M'),
                    'icon': '\u2192',
                    'description': f"Admin '{self.username}' logged in",
                },
            ]
            for idx, activity in enumerate(fallback_activities):
                if is_dark:
                    row_colors = [colors['card'], '#1E2A3A']
                else:
                    row_colors = [colors['card'], '#F8F9FA']
                row_bg = row_colors[idx % 2]
                self._create_activity_row(
                    self._activity_inner, activity, row_bg, colors, idx
                )

    def _create_activity_row(self, parent, activity, row_bg, colors, index):
        """Create a single styled activity row."""
        row_frame = tk.Frame(parent, bg=row_bg)
        row_frame.pack(fill="x", pady=0)

        # Bind mousewheel to row and children for scrolling
        def _on_mousewheel(event):
            if hasattr(self, '_activity_canvas'):
                self._activity_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        row_frame.bind("<MouseWheel>", _on_mousewheel)

        # Inner padding
        content = tk.Frame(row_frame, bg=row_bg)
        content.pack(fill="x", padx=12, pady=6)
        content.bind("<MouseWheel>", _on_mousewheel)

        # Left side: timestamp pill
        time_str = activity.get('time', '')
        # Format time nicely — if it looks like a full datetime, extract just H:M
        if len(time_str) > 5:
            try:
                # Try to parse various formats
                for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M:%S', '%d/%m/%Y %H:%M'):
                    try:
                        parsed = datetime.strptime(time_str, fmt)
                        time_str = parsed.strftime('%H:%M')
                        break
                    except ValueError:
                        continue
            except Exception:
                pass

        time_label = tk.Label(
            content, text=time_str,
            font=("TkDefaultFont", 8, "bold"),
            fg=colors['text_muted'], bg=row_bg,
            width=6, anchor="w",
        )
        time_label.pack(side="left", padx=(0, 10))
        time_label.bind("<MouseWheel>", _on_mousewheel)

        # Icon
        icon_text = activity.get('icon', '\u2022')
        icon_label = tk.Label(
            content, text=icon_text,
            font=("TkDefaultFont", 10),
            fg=colors['text_secondary'], bg=row_bg,
        )
        icon_label.pack(side="left", padx=(0, 8))
        icon_label.bind("<MouseWheel>", _on_mousewheel)

        # Description
        desc_text = activity.get('description', '')
        desc_label = tk.Label(
            content, text=desc_text,
            font=("TkDefaultFont", 9),
            fg=colors['text'], bg=row_bg,
            anchor="w",
        )
        desc_label.pack(side="left", fill="x", expand=True)
        desc_label.bind("<MouseWheel>", _on_mousewheel)

        # Subtle bottom separator (except for alternating rows, the color change acts as separator)
        sep = tk.Frame(row_frame, bg=colors['border'], height=1)
        sep.pack(fill="x", side="bottom")

    def _create_empty_activity_state(self, parent, colors):
        """Show an empty state message when no activities exist."""
        empty_frame = tk.Frame(parent, bg=colors['card'])
        empty_frame.pack(fill="both", expand=True, pady=20)

        tk.Label(
            empty_frame, text="No recent activities",
            font=("TkDefaultFont", 11),
            fg=colors['text_muted'], bg=colors['card'],
        ).pack()

        tk.Label(
            empty_frame,
            text="Activities will appear here as users interact with the system",
            font=("TkDefaultFont", 9),
            fg=colors['text_muted'], bg=colors['card'],
        ).pack(pady=(4, 0))

    def schedule_activity_refresh(self):
        """Schedule periodic refresh of activity feed"""
        self._activity_refresh_id = self.after(30000, self.refresh_activity_if_visible)

    def refresh_activity_if_visible(self):
        """Refresh activity feed if the overview section is visible"""
        try:
            if hasattr(self, 'current_section') and self.current_section == "overview":
                if hasattr(self, '_activity_inner'):
                    self.load_recent_activity()
        except Exception as e:
            logger.error(f"Error refreshing activity: {e}")
        finally:
            try:
                if self.winfo_exists() and getattr(self, 'current_section', None) == "overview":
                    self.schedule_activity_refresh()
            except Exception:
                pass

    def manual_refresh_activity(self):
        """Manually refresh activity feed"""
        self.load_recent_activity()
