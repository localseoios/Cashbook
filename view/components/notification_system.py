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


class ToastNotification:
    """
    Toast notification that appears at bottom-right of screen.
    Auto-dismisses after timeout or can have action buttons.
    """

    def __init__(self, parent, message: str,
                 action_text: Optional[str] = None,
                 action_callback: Optional[Callable] = None,
                 dismiss_text: str = "Dismiss",
                 duration: int = 5000,
                 style: str = "info"):
        """
        Create a toast notification.

        Args:
            parent: Parent window/frame
            message: Message to display
            action_text: Text for action button (if any)
            action_callback: Callback when action button clicked
            dismiss_text: Text for dismiss button
            duration: Auto-dismiss duration in ms (0 = no auto-dismiss)
            style: Toast style (info, success, warning, danger)
        """
        self.parent = parent
        self.message = message
        self.action_callback = action_callback
        self.duration = duration
        self.dismissed = False

        # Determine style colors
        style_config = {
            'info': {'bg': '#3498db', 'fg': 'white'},
            'success': {'bg': '#2ecc71', 'fg': 'white'},
            'warning': {'bg': '#f39c12', 'fg': 'white'},
            'danger': {'bg': '#e74c3c', 'fg': 'white'}
        }
        colors = style_config.get(style, style_config['info'])

        # Create toast window
        self.toast = tk.Toplevel(parent)
        self.toast.withdraw()  # Hide initially
        self.toast.overrideredirect(True)  # No window decorations
        self.toast.attributes('-topmost', True)  # Always on top

        bg_color = colors['bg']
        fg_color = colors['fg']
        # Slightly darker shade for button backgrounds
        btn_bg = {
            'info': '#2980b9', 'success': '#27ae60',
            'warning': '#e67e22', 'danger': '#c0392b'
        }.get(style, '#2980b9')

        # Configure toast background
        self.toast.configure(bg=bg_color)

        # Main container with padding
        self.main_frame = tk.Frame(self.toast, bg=bg_color)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=16)

        # Row 1: Message
        message_label = tk.Label(
            self.main_frame,
            text=message,
            font=("TkDefaultFont", 13, "bold"),
            wraplength=500,
            justify="left",
            anchor="w",
            bg=bg_color,
            fg=fg_color
        )
        message_label.pack(fill="x", pady=(0, 12))

        # Row 2: Buttons right-aligned
        button_frame = tk.Frame(self.main_frame, bg=bg_color)
        button_frame.pack(fill="x")

        # Action button (styled with border for visibility)
        if action_text and action_callback:
            action_btn = tk.Button(
                button_frame,
                text=action_text,
                command=self._on_action_clicked,
                relief="solid",
                bd=1,
                bg=btn_bg,
                fg=fg_color,
                activebackground=bg_color,
                activeforeground=fg_color,
                font=("TkDefaultFont", 10, "bold"),
                padx=14,
                pady=4,
                cursor="hand2",
                highlightthickness=0
            )
            action_btn.pack(side="right", padx=(6, 0))

        # Dismiss button
        dismiss_btn = tk.Button(
            button_frame,
            text="Dismiss",
            command=self.dismiss,
            relief="solid",
            bd=1,
            bg=bg_color,
            fg=fg_color,
            activebackground=btn_bg,
            activeforeground=fg_color,
            font=("TkDefaultFont", 10),
            padx=12,
            pady=4,
            cursor="hand2",
            highlightthickness=0
        )
        dismiss_btn.pack(side="right")

        # Force minimum size, cap to 45% of screen width
        self.toast.update_idletasks()
        screen_w = self.toast.winfo_screenwidth()
        toast_w = min(600, int(screen_w * 0.45))
        self.toast.geometry(f"{toast_w}x{max(self.toast.winfo_reqheight(), 100)}")

        # Position at bottom-right
        self._position_toast()

        # Show toast
        self.toast.deiconify()

        # Start fade-in animation
        self.toast.attributes('-alpha', 0.0)
        self._fade_in()

        # Auto-dismiss after duration
        if duration > 0:
            self.toast.after(duration, self._auto_dismiss)

    def _position_toast(self):
        """Position toast at bottom-right of parent window"""
        try:
            self.toast.update_idletasks()

            # Get toast size
            toast_width = self.toast.winfo_reqwidth()
            toast_height = self.toast.winfo_reqheight()

            # Get parent window position and size
            parent_x = self.parent.winfo_rootx()
            parent_y = self.parent.winfo_rooty()
            parent_width = self.parent.winfo_width()
            parent_height = self.parent.winfo_height()

            # Calculate position (bottom-right with margin)
            margin = 20
            x = parent_x + parent_width - toast_width - margin
            y = parent_y + parent_height - toast_height - margin

            self.toast.geometry(f"+{x}+{y}")

        except Exception as e:
            print(f"Error positioning toast: {e}")
            # Fallback to screen bottom-right
            screen_width = self.toast.winfo_screenwidth()
            screen_height = self.toast.winfo_screenheight()
            toast_width = self.toast.winfo_reqwidth()
            toast_height = self.toast.winfo_reqheight()
            x = screen_width - toast_width - 20
            y = screen_height - toast_height - 80
            self.toast.geometry(f"+{x}+{y}")

    def _fade_in(self, alpha: float = 0.0):
        """Fade in animation (fast)"""
        if alpha < 1.0:
            alpha = min(1.0, alpha + 0.25)
            self.toast.attributes('-alpha', alpha)
            self.toast.after(15, lambda: self._fade_in(alpha))

    def _fade_out(self, alpha: float = 1.0):
        """Fade out animation"""
        if alpha > 0.0:
            alpha = max(0.0, alpha - 0.1)
            self.toast.attributes('-alpha', alpha)
            self.toast.after(20, lambda: self._fade_out(alpha))
        else:
            self.toast.destroy()

    def _on_action_clicked(self):
        """Handle action button click"""
        if self.action_callback and not self.dismissed:
            try:
                self.action_callback()
            except Exception as e:
                print(f"Error in toast action callback: {e}")
        self.dismiss()

    def _auto_dismiss(self):
        """Auto-dismiss after duration"""
        if not self.dismissed:
            self.dismiss()

    def dismiss(self):
        """Dismiss the toast notification"""
        if not self.dismissed:
            self.dismissed = True
            self._fade_out()


class NotificationItem:
    """Single notification item for the notification panel"""

    def __init__(self, id: str, message: str, timestamp: datetime,
                 action_text: Optional[str] = None,
                 action_callback: Optional[Callable] = None,
                 notification_type: str = "info",
                 data: Optional[Dict] = None):
        """
        Create a notification item.

        Args:
            id: Unique notification ID
            message: Notification message
            timestamp: When notification was created
            action_text: Text for action button
            action_callback: Callback for action button
            notification_type: Type of notification (info, success, warning, danger)
            data: Additional data attached to notification
        """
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
        """
        Create notification panel.

        Args:
            parent: Parent window/frame
        """
        self.parent = parent
        self.notifications: List[NotificationItem] = []
        self.panel_visible = False
        self.panel_window = None
        self._lock = threading.Lock()

    def add_notification(self, notification: NotificationItem):
        """Add a notification to the panel"""
        with self._lock:
            self.notifications.insert(0, notification)  # Newest first

    def remove_notification(self, notification_id: str):
        """Remove a notification by ID"""
        with self._lock:
            self.notifications = [n for n in self.notifications if n.id != notification_id]

    def get_unread_count(self) -> int:
        """Get count of undismissed notifications"""
        with self._lock:
            return sum(1 for n in self.notifications if not n.dismissed)

    def clear_all(self):
        """Clear all notifications"""
        with self._lock:
            self.notifications.clear()

    def show_panel(self, anchor_widget):
        """
        Show notification panel anchored to a widget (typically notification icon).

        Args:
            anchor_widget: Widget to anchor panel below
        """
        if self.panel_visible:
            self.hide_panel()
            return

        # Create panel window
        self.panel_window = tk.Toplevel(self.parent)
        self.panel_window.withdraw()
        self.panel_window.overrideredirect(True)
        self.panel_window.attributes('-topmost', True)

        # Main frame
        main_frame = ttk.Frame(self.panel_window, relief="solid", borderwidth=1)
        main_frame.pack(fill="both", expand=True)

        # Header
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

        # Notifications list
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True)

        # Scrollable area
        canvas = tk.Canvas(list_frame, width=400, height=300, highlightthickness=0)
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

        # Add notifications
        with self._lock:
            if not self.notifications:
                # Empty state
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

        # Position panel
        self._position_panel(anchor_widget)

        # Show panel
        self.panel_window.deiconify()
        self.panel_visible = True

        # Bind click outside to close
        self.panel_window.bind("<FocusOut>", lambda e: self.hide_panel())

    def _create_notification_widget(self, parent, notification: NotificationItem):
        """Create widget for a single notification"""
        # Notification frame
        notif_frame = ttk.Frame(parent, relief="flat")
        notif_frame.pack(fill="x", padx=5, pady=5)

        # Content frame
        content_frame = ttk.Frame(notif_frame)
        content_frame.pack(fill="x", padx=8, pady=8)

        # Icon based on type
        icon_map = {
            'info': 'ℹ️',
            'success': '✅',
            'warning': '⚠️',
            'danger': '❌'
        }
        icon = icon_map.get(notification.notification_type, 'ℹ️')

        icon_label = ttk.Label(content_frame, text=icon, font=("TkDefaultFont", 14))
        icon_label.pack(side="left", padx=(0, 8))

        # Message and timestamp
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

        # Action button
        if notification.action_text and notification.action_callback:
            action_btn = ttk.Button(
                content_frame,
                text=notification.action_text,
                command=lambda: self._on_notification_action(notification),
                bootstyle="info-outline",
                width=12
            )
            action_btn.pack(side="right", padx=4)

        # Dismiss button
        dismiss_btn = ttk.Button(
            content_frame,
            text="✕",
            command=lambda: self._on_dismiss_notification(notification),
            bootstyle="link",
            width=2
        )
        dismiss_btn.pack(side="right")

        ttk.Separator(notif_frame, orient="horizontal").pack(fill="x", pady=(0, 0))

    def _position_panel(self, anchor_widget):
        """Position panel below anchor widget"""
        try:
            self.panel_window.update_idletasks()

            # Get anchor position
            anchor_x = anchor_widget.winfo_rootx()
            anchor_y = anchor_widget.winfo_rooty()
            anchor_height = anchor_widget.winfo_height()

            # Position below anchor, aligned to right edge
            panel_width = self.panel_window.winfo_reqwidth()
            x = anchor_x - panel_width + anchor_widget.winfo_width()
            y = anchor_y + anchor_height + 5

            self.panel_window.geometry(f"+{x}+{y}")

        except Exception as e:
            print(f"Error positioning notification panel: {e}")

    def _on_notification_action(self, notification: NotificationItem):
        """Handle notification action button click"""
        try:
            if notification.action_callback:
                notification.action_callback()
            self._on_dismiss_notification(notification)
        except Exception as e:
            print(f"Error in notification action: {e}")

    def _on_dismiss_notification(self, notification: NotificationItem):
        """Dismiss a single notification"""
        notification.dismissed = True
        self.remove_notification(notification.id)
        self.hide_panel()

    def _on_clear_all(self):
        """Clear all notifications"""
        self.clear_all()
        self.hide_panel()

    def hide_panel(self):
        """Hide the notification panel"""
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
        """Singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize notification manager"""
        if self._initialized:
            return

        self._initialized = True
        self.notification_panel = None
        self._notification_counter = 0
        self._lock = threading.Lock()

    def set_notification_panel(self, panel: NotificationPanel):
        """Set the notification panel instance"""
        self.notification_panel = panel

    def show_toast(self, parent, message: str,
                   action_text: Optional[str] = None,
                   action_callback: Optional[Callable] = None,
                   style: str = "info",
                   duration: int = 5000,
                   add_to_panel: bool = True) -> ToastNotification:
        """
        Show a toast notification.

        Args:
            parent: Parent window
            message: Message to display
            action_text: Action button text
            action_callback: Action button callback
            style: Toast style (info, success, warning, danger)
            duration: Auto-dismiss duration in ms
            add_to_panel: Also add to notification panel

        Returns:
            ToastNotification instance
        """
        toast = ToastNotification(
            parent=parent,
            message=message,
            action_text=action_text,
            action_callback=action_callback,
            style=style,
            duration=duration
        )

        # Also add to notification panel if requested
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
        """Get count of unread notifications"""
        if self.notification_panel:
            return self.notification_panel.get_unread_count()
        return 0


# Global singleton instance
def get_notification_manager() -> NotificationManager:
    """Get the global notification manager instance"""
    return NotificationManager()
