import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

class MainApplication(ttk.Frame):
    """
    Main application container that manages all screens in a single window
    """
    def __init__(self, root, app_controller):
        super().__init__(root)
        self.root = root
        self.app_controller = app_controller
        
        # Configure the main frame
        self.pack(fill="both", expand=True)
        
        # Dictionary to store all screens
        self.screens = {}
        self.current_screen = None
        
    def add_screen(self, name, screen):
        """Add a screen to the application"""
        self.screens[name] = screen
        
    def show_screen(self, name):
        """Show a specific screen with smooth transition"""
        if name not in self.screens:
            return

        new_screen = self.screens[name]

        # If it's the same screen, don't do anything
        if self.current_screen == new_screen:
            return

        # Clean up orphaned tooltips from previous view
        try:
            from utils.tooltip_utils import cleanup_orphaned_tooltips
            cleanup_orphaned_tooltips()
        except Exception:
            pass

        # Show loading cursor during view switch
        self.root.configure(cursor="watch")
        self.root.update_idletasks()

        try:
            # Disable updates during transition to prevent flicker
            self.update_idletasks()

            # Hide current screen if exists
            if self.current_screen:
                self.current_screen.pack_forget()

            # Show new screen
            new_screen.pack(fill="both", expand=True)
            self.current_screen = new_screen

            # Update window title based on screen
            if hasattr(new_screen, "title"):
                self.root.title(new_screen.title)

            # Force update to complete the transition
            self.update_idletasks()
        finally:
            # Restore default cursor
            self.root.configure(cursor="")
            self.root.update_idletasks()
        
    def remove_screen(self, name):
        """Remove a screen from the application"""
        if name in self.screens:
            if self.current_screen == self.screens[name]:
                self.current_screen = None
            del self.screens[name]
