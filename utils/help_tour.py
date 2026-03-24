#!/usr/bin/env python3
"""Interactive guided tour for the Cashbook application."""

import logging
import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from utils.help_content import HelpContent

logger = logging.getLogger(__name__)


class GuidedTour:
    """Interactive guided tour for new users with visual highlighting"""

    def __init__(self, parent_window):
        self.parent = parent_window
        self.current_step = 0
        self.tour_window = None
        self.overlay = None
        self.highlight_frame = None
        self.is_active = False

    def start_tour(self):
        """Start the guided tour"""
        if self.is_active:
            return

        self.is_active = True
        self.current_step = 0
        self.show_step()

    def show_step(self):
        """Show current tour step"""
        if self.current_step >= len(HelpContent.GUIDED_TOUR):
            self.end_tour()
            return

        step = HelpContent.GUIDED_TOUR[self.current_step]

        # Create tour window
        if self.tour_window:
            self.tour_window.destroy()

        # Enhanced tour window with dynamic sizing
        window_width = 450 if step.get('special_display') else 420
        window_height = 450 if step.get('special_display') else 350

        self.tour_window = tk.Toplevel(self.parent)
        self.tour_window.title(f"Guided Tour - Step {step.get('step', self.current_step + 1)} of {len(HelpContent.GUIDED_TOUR)}")
        self.tour_window.geometry(f"{window_width}x{window_height}")
        self.tour_window.resizable(False, False)
        self.tour_window.attributes('-topmost', True)
        self.tour_window.protocol("WM_DELETE_WINDOW", self.end_tour)
        self.tour_window.bind("<Escape>", lambda e: self.end_tour())

        # Position based on step
        self.position_tour_window(step.get('position', 'center'))

        # Main frame
        main_frame = ttk.Frame(self.tour_window, padding=20)
        main_frame.pack(fill="both", expand=True)

        # Step indicator
        step_label = ttk.Label(
            main_frame,
            text=f"Step {step.get('step', self.current_step + 1)} of {len(HelpContent.GUIDED_TOUR)}",
            font=("Segoe UI", 9),
            foreground="gray"
        )
        step_label.pack(anchor="w", pady=(0, 10))

        # Title
        title_label = ttk.Label(
            main_frame,
            text=step['title'],
            font=("Segoe UI", 14, "bold")
        )
        title_label.pack(anchor="w", pady=(0, 15))

        # Content
        content_label = ttk.Label(
            main_frame,
            text=step['content'],
            font=("Segoe UI", 10),
            wraplength=window_width - 60,
            justify="left"
        )
        content_label.pack(anchor="w", pady=(0, 15))

        # Action hint if available
        if step.get('action_hint'):
            hint_frame = ttk.Frame(main_frame)
            hint_frame.pack(fill="x", pady=(0, 10))

            hint_label = ttk.Label(
                hint_frame,
                text=f"\U0001f4a1 {step['action_hint']}",
                font=("Segoe UI", 9, "italic"),
                foreground="blue",
                wraplength=window_width - 60
            )
            hint_label.pack(anchor="w")

        # Fallback instruction for non-highlightable elements
        if step.get('fallback_instruction'):
            fallback_frame = ttk.Frame(main_frame)
            fallback_frame.pack(fill="x", pady=(0, 10))

            fallback_label = ttk.Label(
                fallback_frame,
                text=f"\U0001f440 {step['fallback_instruction']}",
                font=("Segoe UI", 9),
                foreground="orange",
                wraplength=window_width - 60
            )
            fallback_label.pack(anchor="w")

        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", side="bottom")

        # Previous button
        if self.current_step > 0:
            prev_button = ttk.Button(
                button_frame,
                text="\u2190 Previous",
                command=self.previous_step,
                bootstyle=SECONDARY
            )
            prev_button.pack(side="left")

        # Skip tour button
        skip_button = ttk.Button(
            button_frame,
            text="Skip Tour",
            command=self.end_tour,
            bootstyle=SECONDARY
        )
        skip_button.pack(side="left", padx=(10, 0))

        # Next/Finish button
        if self.current_step < len(HelpContent.GUIDED_TOUR) - 1:
            next_button = ttk.Button(
                button_frame,
                text="Next \u2192",
                command=self.next_step,
                bootstyle=PRIMARY
            )
            next_button.pack(side="right")
        else:
            finish_button = ttk.Button(
                button_frame,
                text="Finish Tour",
                command=self.end_tour,
                bootstyle=SUCCESS
            )
            finish_button.pack(side="right")

        # Focus and grab
        self.tour_window.transient(self.parent)
        self.tour_window.grab_set()
        self.tour_window.focus_set()

        # Highlight target element if possible
        if step.get('highlight', False):
            highlight_color = step.get('highlight_color', 'red')
            self.highlight_target(step.get('target_selector', step.get('target')), highlight_color)

    def position_tour_window(self, position: str):
        """Position the tour window based on specified position"""
        self.tour_window.update_idletasks()

        parent_x = self.parent.winfo_x()
        parent_y = self.parent.winfo_y()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()

        # Get current window size from geometry
        geometry = self.tour_window.geometry()
        window_width = int(geometry.split('x')[0])
        window_height = int(geometry.split('x')[1].split('+')[0])

        if position == "center":
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + (parent_height - window_height) // 2
        elif position == "top":
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + 50
        elif position == "bottom":
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + parent_height - window_height - 50
        elif position == "left":
            x = parent_x + 50
            y = parent_y + (parent_height - window_height) // 2
        elif position == "right":
            x = parent_x + parent_width - window_width - 50
            y = parent_y + (parent_height - window_height) // 2
        else:
            x = parent_x + (parent_width - window_width) // 2
            y = parent_y + (parent_height - window_height) // 2

        self.tour_window.geometry(f"{window_width}x{window_height}+{x}+{y}")

    def highlight_target(self, target_selector: str, color: str = "red"):
        """Highlight the target element with visual overlay"""
        try:
            # Remove previous highlight
            self.remove_highlight()

            if not target_selector:
                return

            # Find the target widget in the parent window
            target_widget = self.find_widget_by_name(self.parent, target_selector)

            if target_widget:
                try:
                    # Verify widget still exists before highlighting
                    if target_widget.winfo_exists():
                        # Create highlight overlay with specified color
                        self.create_highlight_overlay(target_widget, color)
                    else:
                        # Widget no longer exists, skip silently
                        pass
                except Exception:
                    # Widget might be destroyed, skip silently
                    pass
            else:
                # Only print debug message, don't show to user
                pass  # Silently skip missing widgets

        except Exception as e:
            # Silently handle errors to avoid disrupting tour
            pass

    def find_widget_by_name(self, parent, name):
        """Recursively find a widget by its name or attribute"""
        try:
            # Check if parent has the attribute
            if hasattr(parent, name):
                widget = getattr(parent, name)
                # Verify it's actually a widget
                if hasattr(widget, 'winfo_exists') and widget.winfo_exists():
                    return widget

            # Search through children
            try:
                for child in parent.winfo_children():
                    result = self.find_widget_by_name(child, name)
                    if result:
                        return result
            except Exception:
                pass  # Parent might not have children or be destroyed

            return None
        except Exception as e:
            # Silently handle errors to avoid tour disruption
            return None

    def create_highlight_overlay(self, target_widget, color="red"):
        """Create a visual highlight overlay around the target widget with specified color"""
        try:
            # Get widget position and size
            target_widget.update_idletasks()
            x = target_widget.winfo_rootx()
            y = target_widget.winfo_rooty()
            width = target_widget.winfo_width()
            height = target_widget.winfo_height()

            # Color mapping for different highlight colors
            color_map = {
                "red": "#FF4444",
                "blue": "#4444FF",
                "green": "#44FF44",
                "orange": "#FF8844",
                "purple": "#8844FF",
                "teal": "#44FFFF",
                "indigo": "#4488FF",
                "brown": "#AA6644",
                "navy": "#224488",
                "gray": "#888888"
            }

            highlight_color = color_map.get(color, "#FF4444")

            # Create highlight frame with animated border
            self.highlight_frame = tk.Toplevel(self.parent)
            self.highlight_frame.title("")
            self.highlight_frame.overrideredirect(True)
            self.highlight_frame.attributes('-topmost', True)
            self.highlight_frame.configure(bg=highlight_color)

            # Position highlight frame around target with thicker border
            border_width = 4
            self.highlight_frame.geometry(f"{width + 2*border_width}x{height + 2*border_width}+{x-border_width}+{y-border_width}")

            # Create inner area that matches parent background
            try:
                parent_bg = self.parent.cget('bg')
            except Exception:
                parent_bg = '#f0f0f0'

            inner_frame = tk.Frame(
                self.highlight_frame,
                bg=parent_bg,
                width=width,
                height=height
            )
            inner_frame.place(x=border_width, y=border_width)

            # Make it semi-transparent and add pulsing effect
            try:
                self.highlight_frame.attributes('-alpha', 0.9)
                self.start_highlight_animation()
            except Exception:
                pass

        except Exception as e:
            logger.error(f"Error creating highlight overlay: {e}")

    def start_highlight_animation(self):
        """Add a subtle pulsing animation to the highlight"""
        if self.highlight_frame:
            try:
                # Simple pulsing effect by changing alpha
                def pulse():
                    if self.highlight_frame and self.highlight_frame.winfo_exists():
                        try:
                            current_alpha = self.highlight_frame.attributes('-alpha')
                            new_alpha = 0.7 if current_alpha > 0.8 else 0.9
                            self.highlight_frame.attributes('-alpha', new_alpha)
                            self.highlight_frame.after(800, pulse)
                        except Exception:
                            pass

                pulse()
            except Exception:
                pass

    def remove_highlight(self):
        """Remove the current highlight overlay"""
        if self.highlight_frame:
            try:
                self.highlight_frame.destroy()
            except Exception:
                pass
            self.highlight_frame = None

    def next_step(self):
        """Go to next tour step"""
        self.current_step += 1
        self.show_step()

    def previous_step(self):
        """Go to previous tour step"""
        if self.current_step > 0:
            self.current_step -= 1
            self.show_step()

    def end_tour(self):
        """End the guided tour"""
        self.is_active = False

        # Clean up tour window
        if self.tour_window:
            self.parent.focus_set()
            self.tour_window.destroy()
            self.tour_window = None

        # Clean up highlight
        self.remove_highlight()

        # Show completion message
        messagebox.showinfo(
            "Tour Complete",
            "\U0001f389 Welcome to Cashbook!\n\n"
            "You've completed the guided tour. You can access help anytime by:\n"
            "\u2022 Pressing F1 for context-sensitive help\n"
            "\u2022 Clicking help icons throughout the app\n"
            "\u2022 Using the Help menu for keyboard shortcuts\n\n"
            "Happy bookkeeping!"
        )
