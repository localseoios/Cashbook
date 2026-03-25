"""
Notification System - Toast notifications and notification panel
Provides non-intrusive user notifications with action buttons
"""

import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from datetime import datetime
from typing import Callable, Optional, List, Dict
import threading
import logging
logger = logging.getLogger(__name__)


# Duration (ms) per severity — shorter for success, longer for errors
TOAST_DURATIONS = {
    "success": 3000,
    "info": 4000,
    "warning": 6000,
    "error": 8000,
    "danger": 8000,  # alias used by style_config
}


class ToastNotification:
    """
    Slim toast notification bar at bottom of parent window.
    Auto-dismisses after timeout. Compact, professional design.
    """

    def __init__(self, parent, message: str,
                 action_text: Optional[str] = None,
                 action_callback: Optional[Callable] = None,
                 dismiss_text: str = "Dismiss",
                 duration: int = 5000,
                 style: str = "info"):
        self.parent = parent
        self.message = message
        self.action_callback = action_callback
        self.duration = duration
        self.dismissed = False

        # Subtle, professional colors — dark backgrounds with white text
        style_config = {
            'info': {'bg': '#323232', 'fg': '#ffffff', 'accent': '#64B5F6'},
            'success': {'bg': '#323232', 'fg': '#ffffff', 'accent': '#81C784'},
            'warning': {'bg': '#323232', 'fg': '#ffffff', 'accent': '#FFB74D'},
            'danger': {'bg': '#323232', 'fg': '#ffffff', 'accent': '#E57373'}
        }
        colors = style_config.get(style, style_config['info'])

        bg_color = colors['bg']
        fg_color = colors['fg']
        accent = colors['accent']

        # Create toast window
        self.toast = tk.Toplevel(parent)
        self.toast.withdraw()
        self.toast.overrideredirect(True)
        self.toast.attributes('-topmost', True)
        self.toast.configure(bg=bg_color)

        # Single row: accent bar | message | [action btn] | dismiss X
        container = tk.Frame(self.toast, bg=bg_color)
        container.pack(fill="both", expand=True)

        # Left accent strip
        accent_bar = tk.Frame(container, bg=accent, width=4)
        accent_bar.pack(side="left", fill="y")

        # Message
        msg_label = tk.Label(
            container,
            text=message,
            font=("TkDefaultFont", 10),
            bg=bg_color,
            fg=fg_color,
            anchor="w",
            padx=12,
            pady=8
        )
        msg_label.pack(side="left", fill="x", expand=True)

        # Dismiss X button
        close_btn = tk.Label(
            container,
            text="\u2715",
            font=("TkDefaultFont", 10),
            bg=bg_color,
            fg="#999999",
            cursor="hand2",
            padx=10,
            pady=8
        )
        close_btn.pack(side="right")
        close_btn.bind("<Button-1>", lambda e: self.dismiss())
        close_btn.bind("<Enter>", lambda e: close_btn.config(fg="#ffffff"))
        close_btn.bind("<Leave>", lambda e: close_btn.config(fg="#999999"))

        # Action button (if provided)
        if action_text and action_callback:
            action_btn = tk.Label(
                container,
                text=action_text.upper(),
                font=("TkDefaultFont", 9, "bold"),
                bg=bg_color,
                fg=accent,
                cursor="hand2",
                padx=10,
                pady=8
            )
            action_btn.pack(side="right")
            action_btn.bind("<Button-1>", lambda e: self._on_action_clicked())

        # Size and position
        self.toast.update_idletasks()
        self._position_toast()

        # Show immediately (no slow fade)
        self.toast.deiconify()
        self.toast.attributes('-alpha', 0.95)

        # Auto-dismiss
        if duration > 0:
            self.toast.after(duration, self._auto_dismiss)

    def _position_toast(self):
        """Position toast as a slim bar at bottom of parent window"""
        try:
            self.toast.update_idletasks()

            # Get parent window geometry
            parent_x = self.parent.winfo_rootx()
            parent_y = self.parent.winfo_rooty()
            parent_w = self.parent.winfo_width()
            parent_h = self.parent.winfo_height()

            # Toast width = parent width (full-width bar), max 500px
            toast_w = min(parent_w - 40, 500)
            toast_h = self.toast.winfo_reqheight()

            # Bottom-right corner with margin
            x = parent_x + parent_w - toast_w - 20
            y = parent_y + parent_h - toast_h - 20

            self.toast.geometry(f"{toast_w}x{toast_h}+{x}+{y}")

        except Exception:
            # Fallback
            screen_w = self.toast.winfo_screenwidth()
            screen_h = self.toast.winfo_screenheight()
            toast_w = 400
            toast_h = 40
            self.toast.geometry(f"{toast_w}x{toast_h}+{screen_w - toast_w - 20}+{screen_h - toast_h - 60}")

    def _on_action_clicked(self):
        if self.action_callback and not self.dismissed:
            try:
                self.action_callback()
            except Exception as e:
                logger.error(f"Error in toast action callback: {e}")
        self.dismiss()

    def _auto_dismiss(self):
        if not self.dismissed:
            self.dismiss()

    def dismiss(self):
        if not self.dismissed:
            self.dismissed = True
            try:
                self.toast.destroy()
            except Exception:
                pass


class NotificationItem:
    """Single notification item for the notification panel"""

    def __init__(self, id: str, message: str, timestamp: datetime,
                 action_text: Optional[str] = None,
                 action_callback: Optional[Callable] = None,
                 notification_type: str = "info",
                 data: Optional[Dict] = None):
        self.id = id
        self.message = message
        self.timestamp = timestamp
        self.action_text = action_text
        self.action_callback = action_callback
        self.notification_type = notification_type
        self.data = data or {}
        self.dismissed = False


class NotificationPanel:
    """
    Notification panel that drops down from notification icon.
    Shows list of notifications with actions.
    """

    def __init__(self, parent):
        self.parent = parent
        self.notifications: List[NotificationItem] = []
        self.panel_visible = False
        self.panel_window = None
        self._lock = threading.Lock()

    def add_notification(self, notification: NotificationItem):
        with self._lock:
            self.notifications.insert(0, notification)

    def remove_notification(self, notification_id: str):
        with self._lock:
            self.notifications = [n for n in self.notifications if n.id != notification_id]

    def get_unread_count(self) -> int:
        with self._lock:
            return sum(1 for n in self.notifications if not n.dismissed)

    def clear_all(self):
        with self._lock:
            self.notifications.clear()

    def show_panel(self, anchor_widget):
        if self.panel_visible:
            self.hide_panel()
            return

        self.panel_window = tk.Toplevel(self.parent)
        self.panel_window.withdraw()
        self.panel_window.overrideredirect(True)
        self.panel_window.attributes('-topmost', True)
        self.panel_window.minsize(320, 200)

        main_frame = ttk.Frame(self.panel_window, relief="solid", borderwidth=1)
        main_frame.pack(fill="both", expand=True)

        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", padx=10, pady=8)

        header_label = ttk.Label(
            header_frame,
            text="Notifications",
            font=("TkDefaultFont", 11, "bold")
        )
        header_label.pack(side="left")

        if self.get_unread_count() > 0:
            clear_btn = ttk.Button(
                header_frame,
                text="Clear All",
                command=self._on_clear_all,
                bootstyle="link",
                width=8
            )
            clear_btn.pack(side="right")

        ttk.Separator(main_frame, orient="horizontal").pack(fill="x")

        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        with self._lock:
            if not self.notifications:
                empty_label = ttk.Label(
                    scrollable_frame,
                    text="No notifications",
                    font=("TkDefaultFont", 10),
                    foreground="#999999"
                )
                empty_label.pack(pady=50)
            else:
                for notification in self.notifications:
                    if not notification.dismissed:
                        self._create_notification_widget(scrollable_frame, notification)

        self._position_panel(anchor_widget)

        self.panel_window.deiconify()
        self.panel_visible = True

        self.panel_window.bind("<FocusOut>", self._on_focus_out)

    def _create_notification_widget(self, parent, notification: NotificationItem):
        notif_frame = ttk.Frame(parent, relief="flat")
        notif_frame.pack(fill="x", padx=5, pady=5)

        content_frame = ttk.Frame(notif_frame)
        content_frame.pack(fill="x", padx=8, pady=8)

        text_frame = ttk.Frame(content_frame)
        text_frame.pack(side="left", fill="both", expand=True)

        message_label = ttk.Label(
            text_frame,
            text=notification.message,
            font=("TkDefaultFont", 9),
            wraplength=300,
            justify="left"
        )
        message_label.pack(anchor="w")

        time_str = notification.timestamp.strftime("%I:%M %p")
        time_label = ttk.Label(
            text_frame,
            text=time_str,
            font=("TkDefaultFont", 8),
            foreground="#999999"
        )
        time_label.pack(anchor="w")

        if notification.action_text and notification.action_callback:
            action_btn = ttk.Button(
                content_frame,
                text=notification.action_text,
                command=lambda: self._on_notification_action(notification),
                bootstyle="info-outline",
                width=12
            )
            action_btn.pack(side="right", padx=4)

        dismiss_btn = ttk.Button(
            content_frame,
            text="\u2715",
            command=lambda: self._on_dismiss_notification(notification),
            bootstyle="link",
            width=2
        )
        dismiss_btn.pack(side="right")

        ttk.Separator(notif_frame, orient="horizontal").pack(fill="x")

    def _on_focus_out(self, event):
        """Handle FocusOut with a delay to allow child widget clicks to register first.

        A plain FocusOut handler fires before the child Button's click event is
        processed, so clicking a button inside the panel would close the panel
        before the action runs.  We schedule the actual hide after 200 ms and
        cancel it if focus has moved to a widget that is still a descendant of
        the panel window.
        """
        def _delayed_hide():
            try:
                if not self.panel_window or not self.panel_window.winfo_exists():
                    return
                focused = self.panel_window.focus_get()
                # If focus is still inside the panel window, do not hide
                if focused is not None:
                    focused_widget = focused
                    while focused_widget is not None:
                        if focused_widget == self.panel_window:
                            return  # Focus stayed inside — keep panel open
                        try:
                            focused_widget = focused_widget.master
                        except Exception:
                            break
                self.hide_panel()
            except Exception:
                pass

        try:
            if self.panel_window and self.panel_window.winfo_exists():
                self.panel_window.after(200, _delayed_hide)
        except Exception:
            pass

    def _position_panel(self, anchor_widget):
        try:
            self.panel_window.update_idletasks()

            anchor_x = anchor_widget.winfo_rootx()
            anchor_y = anchor_widget.winfo_rooty()
            anchor_height = anchor_widget.winfo_height()

            panel_width = self.panel_window.winfo_reqwidth()
            x = anchor_x - panel_width + anchor_widget.winfo_width()
            y = anchor_y + anchor_height + 5

            self.panel_window.geometry(f"+{x}+{y}")

        except Exception as e:
            logger.error(f"Error positioning notification panel: {e}")

    def _on_notification_action(self, notification: NotificationItem):
        try:
            if notification.action_callback:
                notification.action_callback()
            self._on_dismiss_notification(notification)
        except Exception as e:
            logger.error(f"Error in notification action: {e}")

    def _on_dismiss_notification(self, notification: NotificationItem):
        notification.dismissed = True
        self.remove_notification(notification.id)
        self.hide_panel()

    def _on_clear_all(self):
        self.clear_all()
        self.hide_panel()

    def hide_panel(self):
        if self.panel_window:
            self.panel_window.destroy()
            self.panel_window = None
        self.panel_visible = False


class NotificationManager:
    """
    Global notification manager.
    Coordinates toasts and notification panel.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self.notification_panel = None
        self._notification_counter = 0
        self._lock = threading.Lock()

    def set_notification_panel(self, panel: NotificationPanel):
        self.notification_panel = panel

    def show_toast(self, parent, message: str,
                   action_text: Optional[str] = None,
                   action_callback: Optional[Callable] = None,
                   style: str = "info",
                   duration: Optional[int] = None,
                   add_to_panel: bool = True) -> ToastNotification:
        # Use severity-based duration when caller doesn't specify one
        if duration is None:
            duration = TOAST_DURATIONS.get(style, 5000)

        toast = ToastNotification(
            parent=parent,
            message=message,
            action_text=action_text,
            action_callback=action_callback,
            style=style,
            duration=duration
        )

        if add_to_panel and self.notification_panel:
            with self._lock:
                self._notification_counter += 1
                notif_id = f"notif_{self._notification_counter}"

            notification = NotificationItem(
                id=notif_id,
                message=message,
                timestamp=datetime.now(),
                action_text=action_text,
                action_callback=action_callback,
                notification_type=style
            )
            self.notification_panel.add_notification(notification)

        return toast

    def get_unread_count(self) -> int:
        if self.notification_panel:
            return self.notification_panel.get_unread_count()
        return 0


# Global singleton instance
def get_notification_manager() -> NotificationManager:
    return NotificationManager()
