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
        """Show a specific screen"""
        # Hide current screen if exists
        if self.current_screen:
            self.current_screen.pack_forget()
        
        # Show new screen
        self.screens[name].pack(fill="both", expand=True)
        self.current_screen = self.screens[name]
        
        # Update window title based on screen
        if hasattr(self.screens[name], "title"):
            self.root.title(self.screens[name].title)
        
    def remove_screen(self, name):
        """Remove a screen from the application"""
        if name in self.screens:
            if self.current_screen == self.screens[name]:
                self.current_screen = None
            del self.screens[name]
