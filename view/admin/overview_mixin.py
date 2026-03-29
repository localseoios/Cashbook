"""Overview/Dashboard section mixin for AdminFrame."""
import logging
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


class OverviewMixin:
    """Dashboard overview methods extracted from AdminFrame."""

    def create_dashboard_overview(self):
        """Create modern dashboard overview"""
        # System status cards
        self.create_status_cards()

        # Activity overview charts
        self.create_activity_charts()

        # Quick actions
        self.create_quick_actions_section()

        # Recent activity
        self.create_recent_activity_section()

        # System health monitoring
        self.create_system_health_section()

    def _refresh_overview_stats(self):
        """Rebuild the overview status cards to reflect the latest data.

        Called after quick-action wizards complete so that the user counts and
        company counts on the overview dashboard are immediately up-to-date.
        """
        if self.current_section != "overview":
            return
        # Recreate the full overview to update all stats
        try:
            for widget in self.content_frame.winfo_children():
                widget.destroy()
            self.create_dashboard_overview()
        except Exception as e:
            logger.error(f"Error refreshing overview stats: {e}")

    def create_status_cards(self):
        """Create status cards showing key metrics"""
        cards_frame = ttk.Frame(self.content_frame)
        cards_frame.pack(fill="x", pady=(0, 25))

        # Configure responsive grid
        for i in range(4):
            cards_frame.grid_columnconfigure(i, weight=1)

        # System Status Card - compute actual system health
        system_ok, system_status_text, system_detail = self._compute_system_status()
        status_icon, _ = self.icon_manager.get_status_indicator('online' if system_ok else 'warning')
        card_style = SUCCESS if system_ok else WARNING
        self.create_metric_card(cards_frame, "System Status",
                                f"{status_icon} {system_status_text}",
                                system_detail, card_style, 0, 0)

        # Users Card
        user_count = self.get_user_count()
        self.create_metric_card(cards_frame, "Active Users", str(user_count),
                                "Registered accounts", INFO, 0, 1)

        # Companies Card
        company_count = self.get_company_count()
        self.create_metric_card(cards_frame, "Companies", str(company_count),
                                "Company databases", PRIMARY, 0, 2)

        # Backup Age Card
        backup_age = self._get_backup_age_text()
        backup_style = SUCCESS if "day" not in backup_age or backup_age.startswith("Today") else WARNING
        if "Never" in backup_age or "30+" in backup_age:
            backup_style = DANGER
        self.create_metric_card(cards_frame, "Last Backup", backup_age,
                                "System backup status", backup_style, 0, 3)

    def create_activity_charts(self):
        """Create graphical charts for dashboard overview."""
        try:
            import matplotlib
            matplotlib.use('TkAgg')
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

            charts_frame = ttk.Labelframe(
                self.content_frame, text="Activity Overview", padding=15
            )
            charts_frame.pack(fill="x", pady=(0, 25))

            # Detect dark theme for chart styling
            is_dark = self._is_dark_theme()
            text_color = '#e9ecef' if is_dark else '#333333'
            grid_color = '#495057' if is_dark else '#e0e0e0'
            face_color = '#2b3035' if is_dark else '#ffffff'

            fig = Figure(figsize=(10, 3), dpi=80)
            fig.patch.set_facecolor(face_color)

            # -- Left chart: 7-day transaction activity (bar chart) --
            ax1 = fig.add_subplot(121)
            ax1.set_facecolor(face_color)
            weekly_data = self._get_weekly_transaction_data()

            if weekly_data:
                dates = list(weekly_data.keys())
                counts = list(weekly_data.values())
                # Format date labels as short day names
                date_labels = []
                for d in dates:
                    try:
                        dt = datetime.strptime(d, '%Y-%m-%d')
                        date_labels.append(dt.strftime('%a\n%d'))
                    except ValueError:
                        date_labels.append(d[-5:])

                bars = ax1.bar(
                    range(len(dates)), counts,
                    color='#0078D4', edgecolor='#0078D4',
                    width=0.6, zorder=3
                )
                ax1.set_xticks(range(len(dates)))
                ax1.set_xticklabels(date_labels, fontsize=7, color=text_color)
                ax1.set_ylabel('Transactions', fontsize=8, color=text_color)
            else:
                ax1.text(
                    0.5, 0.5, 'No data available',
                    ha='center', va='center', fontsize=10,
                    color=text_color, transform=ax1.transAxes
                )

            ax1.set_title('7-Day Transaction Activity', fontsize=9,
                          fontweight='bold', color=text_color, pad=8)
            ax1.tick_params(axis='y', labelsize=7, colors=text_color)
            ax1.tick_params(axis='x', colors=text_color)
            ax1.spines['top'].set_visible(False)
            ax1.spines['right'].set_visible(False)
            ax1.spines['left'].set_color(grid_color)
            ax1.spines['bottom'].set_color(grid_color)
            ax1.yaxis.grid(True, linestyle='--', alpha=0.3, color=grid_color, zorder=0)
            ax1.set_axisbelow(True)

            # -- Right chart: Company distribution (donut chart) --
            ax2 = fig.add_subplot(122)
            ax2.set_facecolor(face_color)
            company_counts = self._get_company_transaction_counts()

            if company_counts:
                # Top 5 companies, rest grouped as "Other"
                sorted_companies = sorted(
                    company_counts.items(), key=lambda x: x[1], reverse=True
                )
                top = sorted_companies[:5]
                other_count = sum(c for _, c in sorted_companies[5:])
                labels = [name for name, _ in top]
                sizes = [count for _, count in top]
                if other_count > 0:
                    labels.append('Other')
                    sizes.append(other_count)

                palette = ['#0078D4', '#00B294', '#FFB900', '#E74856',
                           '#8764B8', '#767676']
                colors = palette[:len(labels)]

                wedges, texts, autotexts = ax2.pie(
                    sizes, labels=labels, autopct='%1.0f%%',
                    colors=colors, startangle=90,
                    wedgeprops=dict(width=0.45, edgecolor=face_color, linewidth=1.5),
                    textprops=dict(fontsize=7, color=text_color),
                    pctdistance=0.75
                )
                for at in autotexts:
                    at.set_fontsize(6)
                    at.set_color(text_color)
            else:
                ax2.text(
                    0.5, 0.5, 'No data available',
                    ha='center', va='center', fontsize=10,
                    color=text_color, transform=ax2.transAxes
                )

            ax2.set_title('Company Distribution', fontsize=9,
                          fontweight='bold', color=text_color, pad=8)

            fig.tight_layout(pad=2.0)

            canvas = FigureCanvasTkAgg(fig, master=charts_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="x", expand=True)

            # Store reference so it doesn't get garbage-collected
            self._chart_canvas = canvas
            self._chart_figure = fig

        except Exception as e:
            logger.warning(f"Could not create activity charts: {e}")

    def _get_weekly_transaction_data(self):
        """Get transaction counts per day for the last 7 days across all companies.

        Returns:
            dict: {date_str: count} ordered by date, or empty dict on failure.
        """
        try:
            from model.company_registry import CompanyRegistry

            # Build date range for last 7 days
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
                        # Detect date format from sample
                        cursor.execute("SELECT date FROM transactions LIMIT 1")
                        sample = cursor.fetchone()
                        if not sample or not sample[0]:
                            continue

                        sample_date = sample[0]
                        if '/' in sample_date:
                            # DD/MM/YYYY format - convert in SQL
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
        """Get total transaction count per company.

        Returns:
            dict: {company_name: tx_count} or empty dict on failure.
        """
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

    def create_metric_card(self, parent, title, value, subtitle, style, row, col):
        """Create a metric display card with visual hierarchy."""
        card = ttk.Labelframe(parent, text=title, padding=15, bootstyle=style)
        card.grid(row=row, column=col, padx=8, pady=5, sticky="nsew")

        # Value display — large bold text
        value_label = ttk.Label(card, text=value, font=("TkDefaultFont", 18, "bold"))
        value_label.pack()

        # Subtitle — smaller muted text
        subtitle_label = ttk.Label(card, text=subtitle, font=("TkDefaultFont", 9),
                                   bootstyle="secondary")
        subtitle_label.pack(pady=(3, 0))

    def create_quick_actions_section(self):
        """Create quick actions for common tasks"""
        actions_frame = ttk.Labelframe(self.content_frame, text="Quick Actions",
                                       padding=20)
        actions_frame.pack(fill="x", pady=(0, 25))

        # Actions grid
        actions_grid = ttk.Frame(actions_frame)
        actions_grid.pack(fill="x")

        # Configure responsive grid
        for i in range(3):
            actions_grid.grid_columnconfigure(i, weight=1)

        # Common administrative tasks with PNG icons
        self.create_action_card(actions_grid, "Add User",
                                "Create new user account",
                                lambda: self.quick_add_user(), 0, 0,
                                icon_name='add')

        self.create_action_card(actions_grid, "New Company",
                                "Set up company database",
                                lambda: self.quick_add_company(), 0, 1,
                                icon_name='company')

        self.create_action_card(actions_grid, "Backup Now",
                                "Create system backup",
                                lambda: self.quick_backup(), 0, 2,
                                icon_name='backup')

    def create_action_card(self, parent, title, description, command, row, col,
                           icon_name=None):
        """Create an action card with icon and description"""
        card_frame = ttk.Frame(parent, style="Card.TFrame")
        card_frame.grid(row=row, column=col, padx=10, pady=5, sticky="ew")

        # Try to get PNG icon
        icon_image = None
        if icon_name:
            icon_image = self.icon_manager.get_button_icon(icon_name)

        # Action button with or without icon
        if icon_image:
            action_btn = ttk.Button(card_frame, text=f" {title}",
                                    image=icon_image, compound="left",
                                    command=command,
                                    bootstyle="outline", width=18)
            action_btn.image = icon_image
        else:
            # Fallback to text icon
            text_icon = self.icon_manager.get_text_icon(icon_name) if icon_name else ""
            display_title = f"{text_icon} {title}" if text_icon else title
            action_btn = ttk.Button(card_frame, text=display_title, command=command,
                                    bootstyle="outline", width=18)
        action_btn.pack(pady=(10, 5))

        # Description
        desc_label = ttk.Label(card_frame, text=description,
                               font=("TkDefaultFont", 9), bootstyle="secondary")
        desc_label.pack(pady=(0, 10))

        add_tooltip(action_btn, description)

    def create_recent_activity_section(self):
        """Create recent activity monitoring"""
        activity_frame = ttk.Labelframe(self.content_frame, text="Recent Activity",
                                        padding=15)
        activity_frame.pack(fill="both", expand=True, pady=(0, 25))

        # Create header with refresh button
        header_frame = ttk.Frame(activity_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        # Refresh button with PNG icon
        refresh_icon = self.icon_manager.get_button_icon('refresh')
        if refresh_icon:
            refresh_button = ttk.Button(header_frame, text=" Refresh",
                                        image=refresh_icon, compound="left",
                                        command=self.manual_refresh_activity,
                                        width=12)
            refresh_button.image = refresh_icon
        else:
            text_icon = self.icon_manager.get_text_icon('refresh')
            refresh_button = ttk.Button(header_frame, text=f"{text_icon} Refresh",
                                        command=self.manual_refresh_activity,
                                        width=12)
        refresh_button.pack(side="right")

        # Activity display container
        text_frame = ttk.Frame(activity_frame)
        text_frame.pack(fill="both", expand=True)

        # Activity display
        colors = self._get_theme_colors()
        self.activity_text = tk.Text(text_frame, height=8, wrap=tk.WORD,
                                     font=("TkDefaultFont", 10), state=tk.DISABLED,
                                     bg=colors['text_bg'], fg=colors['text'],
                                     relief="flat")

        # Scrollbar for activity
        activity_scroll = ttk.Scrollbar(text_frame, orient="vertical",
                                        command=self.activity_text.yview)
        self.activity_text.configure(yscrollcommand=activity_scroll.set)

        # Pack activity widgets
        self.activity_text.pack(side="left", fill="both", expand=True)
        activity_scroll.pack(side="right", fill="y")

        # Load activity
        self.load_recent_activity()

    def create_system_health_section(self):
        """Create system health monitoring"""
        health_frame = ttk.Labelframe(self.content_frame, text="System Health",
                                      padding=15)
        health_frame.pack(fill="x")

        # Health indicators grid
        health_grid = ttk.Frame(health_frame)
        health_grid.pack(fill="x")

        # Configure grid
        for i in range(4):
            health_grid.grid_columnconfigure(i, weight=1)

        # Health checks
        db_status = self.check_database_health()
        self.create_health_indicator(health_grid, "Database", db_status, 0, 0)

        disk_status = self.check_disk_space()
        self.create_health_indicator(health_grid, "Disk Space", disk_status, 0, 1)

        backup_status = self.check_backup_status()
        self.create_health_indicator(health_grid, "Backups", backup_status, 0, 2)

        performance_status = self.check_performance()
        self.create_health_indicator(health_grid, "Performance", performance_status, 0, 3)

    def create_health_indicator(self, parent, name, status, row, col):
        """Create a health status indicator"""
        indicator_frame = ttk.Frame(parent)
        indicator_frame.grid(row=row, column=col, padx=5, pady=5, sticky="ew")

        # Get status indicator from icon manager
        icon, color = self.icon_manager.get_status_indicator(status)

        # Map status to style and text
        if status == "good":
            text_style = SUCCESS
            status_text = "Good"
        elif status == "warning":
            text_style = WARNING
            status_text = "Warning"
        else:
            text_style = DANGER
            status_text = "Issue"

        # Status label with colored indicator
        status_label = ttk.Label(indicator_frame, text=f"{icon} {name}",
                                 font=("TkDefaultFont", 10, "bold"),
                                 foreground=color)
        status_label.pack()

        # Status text
        status_desc = ttk.Label(indicator_frame, text=status_text,
                                font=("TkDefaultFont", 9), bootstyle=text_style)
        status_desc.pack()

    def _compute_system_status(self):
        """Compute actual system status by checking database health and disk space.

        Returns:
            tuple: (is_ok: bool, status_text: str, detail_text: str)
        """
        db_health = self.check_database_health()
        disk_health = self.check_disk_space()

        if db_health == "error":
            return False, "Database Error", "Cannot reach users database"
        if disk_health == "error":
            return False, "Low Disk Space", "Disk space critically low"
        if disk_health == "warning":
            return True, "Warning", "Disk space running low"
        return True, "Online", "All systems operational"

    # Health check methods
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
            # Check for backup folder
            backup_locations = ['./backups', 'backups', '../backups']
            backup_folder = None

            for loc in backup_locations:
                if os.path.exists(loc) and os.path.isdir(loc):
                    backup_folder = loc
                    break

            if not backup_folder:
                return "warning"  # No backup folder found

            # Find most recent backup
            backup_files = []
            for item in os.listdir(backup_folder):
                item_path = os.path.join(backup_folder, item)
                if os.path.isdir(item_path) or item.endswith('.db'):
                    backup_files.append((item_path, os.path.getmtime(item_path)))

            if not backup_files:
                return "warning"  # No backups found

            # Check age of most recent backup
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
        """Check system performance based on memory and response time"""
        try:
            import time

            # Simple performance check - measure database response time
            start_time = time.time()
            with get_db_connection(self.db.users_db) as (conn, cursor):
                cursor.execute("SELECT COUNT(*) FROM users")
                cursor.fetchone()
                response_time = time.time() - start_time

                # Check memory usage if psutil available
                try:
                    import psutil
                    memory_percent = psutil.virtual_memory().percent
                    if memory_percent > 90:
                        return "error"
                    elif memory_percent > 75:
                        return "warning"
                except ImportError:
                    pass  # psutil not available

                # Check database response time
                if response_time < 0.1:
                    return "good"
                elif response_time < 0.5:
                    return "warning"
                else:
                    return "error"
        except Exception as e:
            logger.error(f"Error checking performance: {e}")
            return "warning"

    def load_recent_activity(self):
        """Load recent system activity from audit trail"""
        # Use helper method to check widget validity
        if not self._is_widget_valid('activity_text'):
            if not self._ensure_section_initialized('overview', 'activity_text'):
                return

        self.activity_text.configure(state=tk.NORMAL)
        self.activity_text.delete(1.0, tk.END)

        try:
            # Import activity logger
            from utils.activity_logger import get_recent_activities

            # Get recent activities from audit trail
            activities = get_recent_activities(limit=15, db_path=self.db.users_db)

            if activities:
                for activity in activities:
                    activity_line = f"{activity['icon']} {activity['time']} - {activity['description']}\n"
                    self.activity_text.insert(tk.END, activity_line)
            else:
                # Show a message if no activities found
                list_icon = self.icon_manager.get_text_icon('list')
                info_icon = self.icon_manager.get_text_icon('info')
                self.activity_text.insert(tk.END, f"{list_icon} No recent activities found\n")
                self.activity_text.insert(
                    tk.END, f"{info_icon} Activities will appear here as users interact with the system\n")

        except Exception as e:
            # Fallback to sample data if there's an error
            logger.error(f"Error loading recent activities: {e}")
            success_icon = self.icon_manager.get_text_icon('success')
            user_icon = self.icon_manager.get_text_icon('users')
            chart_icon = self.icon_manager.get_text_icon('chart')
            refresh_icon = self.icon_manager.get_text_icon('refresh')

            activities = [
                f"{success_icon} {datetime.now().strftime('%H:%M')} - System started successfully",
                f"{user_icon} {datetime.now().strftime('%H:%M')} - Admin user '{self.username}' logged in",
                f"{chart_icon} {datetime.now().strftime('%H:%M')} - Dashboard accessed",
                f"{refresh_icon} {datetime.now().strftime('%H:%M')} - System health check completed",
            ]

            for activity in activities:
                self.activity_text.insert(tk.END, f"{activity}\n")

        self.activity_text.configure(state=tk.DISABLED)

    def schedule_activity_refresh(self):
        """Schedule periodic refresh of activity feed"""
        # Refresh activity every 30 seconds
        self._activity_refresh_id = self.after(30000, self.refresh_activity_if_visible)

    def refresh_activity_if_visible(self):
        """Refresh activity feed if the overview section is visible"""
        try:
            # Only refresh if the overview section is currently visible
            if hasattr(self, 'current_section') and self.current_section == "overview":
                if self._is_widget_valid('activity_text'):
                    self.load_recent_activity()
        except Exception as e:
            logger.error(f"Error refreshing activity: {e}")
        finally:
            # Only reschedule if we are still on the overview section and the
            # widget still exists, to avoid running the timer indefinitely when
            # the user has navigated away or the frame has been destroyed.
            try:
                if self.winfo_exists() and getattr(self, 'current_section', None) == "overview":
                    self.schedule_activity_refresh()
            except Exception:
                pass

    def manual_refresh_activity(self):
        """Manually refresh activity feed (for refresh button)"""
        self.load_recent_activity()
