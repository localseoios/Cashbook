"""
Font Manager for Cashbook Application

This module provides functionality to load and manage embedded fonts
to ensure consistent text rendering across all systems.
"""

import os
import sys
import tkinter as tk
from tkinter import font as tkFont
import logging
from typing import Dict, List, Optional, Tuple
import platform

class FontManager:
    """Manages embedded fonts for the Cashbook application."""
    
    def __init__(self):
        self.loaded_fonts: Dict[str, str] = {}
        self.font_directory = self._get_font_directory()
        self.system_fonts = self._get_system_fonts()
        self.font_mappings = {
            'Segoe UI': ['segoeui.ttf', 'segoeuib.ttf', 'segoeuii.ttf', 'segoeuiz.ttf'],
            'Arial': ['arial.ttf', 'arialbd.ttf', 'ariali.ttf', 'arialbi.ttf'],
            'Consolas': ['consola.ttf', 'consolab.ttf', 'consolai.ttf', 'consolaz.ttf'],
            'Helvetica': ['helvetica.ttf', 'helvetica-bold.ttf']
        }
        self.fallback_fonts = {
            'Segoe UI': ['Arial', 'Helvetica', 'DejaVu Sans', 'Liberation Sans'],
            'Arial': ['Helvetica', 'DejaVu Sans', 'Liberation Sans'],
            'Consolas': ['Courier New', 'Monaco', 'DejaVu Sans Mono', 'Liberation Mono'],
            'Helvetica': ['Arial', 'DejaVu Sans', 'Liberation Sans']
        }
        
        # Initialize font loading
        self._load_embedded_fonts()
    
    def _get_font_directory(self) -> str:
        """Get the path to the fonts directory."""
        if getattr(sys, 'frozen', False):
            # Running as PyInstaller executable
            base_path = sys._MEIPASS
        else:
            # Running as script
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        return os.path.join(base_path, 'resources', 'fonts')
    
    def _get_system_fonts(self) -> List[str]:
        """Get list of available system fonts."""
        try:
            root = tk.Tk()
            root.withdraw()  # Hide the window
            system_fonts = list(tkFont.families())
            root.destroy()
            return system_fonts
        except Exception as e:
            logging.warning(f"Could not retrieve system fonts: {e}")
            return []
    
    def _load_embedded_fonts(self) -> None:
        """Load embedded font files."""
        if not os.path.exists(self.font_directory):
            logging.warning(f"Font directory not found: {self.font_directory}")
            return
        
        # Get all font files in the directory
        font_files = [f for f in os.listdir(self.font_directory) 
                     if f.lower().endswith(('.ttf', '.otf'))]
        
        for font_file in font_files:
            font_path = os.path.join(self.font_directory, font_file)
            
            try:
                # Try to load the font
                if platform.system() == "Windows":
                    self._load_font_windows(font_path, font_file)
                else:
                    self._load_font_cross_platform(font_path, font_file)
                
                logging.info(f"Loaded embedded font: {font_file}")
                
            except Exception as e:
                logging.warning(f"Failed to load font {font_file}: {e}")
    
    def _load_font_windows(self, font_path: str, font_file: str) -> None:
        """Load font on Windows system."""
        try:
            import ctypes
            from ctypes import wintypes
            
            # Load the font into memory
            gdi32 = ctypes.windll.gdi32
            FR_PRIVATE = 0x10
            
            # Add font resource
            result = gdi32.AddFontResourceExW(
                ctypes.c_wchar_p(font_path),
                ctypes.c_uint32(FR_PRIVATE),
                ctypes.c_void_p(0)
            )
            
            if result > 0:
                self.loaded_fonts[font_file] = font_path
            else:
                logging.warning(f"Failed to load font resource: {font_file}")
                
        except ImportError:
            logging.warning("Windows font loading not available")
            self._load_font_cross_platform(font_path, font_file)
    
    def _load_font_cross_platform(self, font_path: str, font_file: str) -> None:
        """Load font on non-Windows systems."""
        # For cross-platform compatibility, we'll rely on tkinter's font handling
        # and font file availability
        if os.path.exists(font_path):
            self.loaded_fonts[font_file] = font_path
    
    def get_font_family(self, requested_font: str) -> str:
        """
        Get the best available font family for the requested font.
        
        Args:
            requested_font: The requested font family name
            
        Returns:
            The best available font family name
        """
        # Check if the requested font is available in system fonts
        if requested_font in self.system_fonts:
            return requested_font
        
        # Check if we have embedded fonts for this family
        if requested_font in self.font_mappings:
            for font_file in self.font_mappings[requested_font]:
                if font_file in self.loaded_fonts:
                    return requested_font  # Font is loaded, use original name
        
        # Try fallback fonts
        if requested_font in self.fallback_fonts:
            for fallback in self.fallback_fonts[requested_font]:
                if fallback in self.system_fonts:
                    logging.info(f"Using fallback font '{fallback}' for '{requested_font}'")
                    return fallback
        
        # Last resort: return a generic font
        generic_fonts = ['Arial', 'Helvetica', 'DejaVu Sans', 'Liberation Sans', 'sans-serif']
        for generic in generic_fonts:
            if generic in self.system_fonts:
                logging.warning(f"Using generic font '{generic}' for '{requested_font}'")
                return generic
        
        # Ultimate fallback
        logging.warning(f"No suitable font found for '{requested_font}', using default")
        return 'TkDefaultFont'
    
    def create_font(self, family: str, size: int, weight: str = 'normal', 
                   slant: str = 'roman') -> tkFont.Font:
        """
        Create a tkinter Font object with the best available font family.
        
        Args:
            family: Font family name
            size: Font size
            weight: Font weight ('normal', 'bold')
            slant: Font slant ('roman', 'italic')
            
        Returns:
            tkinter Font object
        """
        best_family = self.get_font_family(family)
        
        return tkFont.Font(
            family=best_family,
            size=size,
            weight=weight,
            slant=slant
        )
    
    def get_font_tuple(self, family: str, size: int, weight: str = 'normal',
                      slant: str = 'roman') -> Tuple[str, int, str]:
        """
        Get a font tuple for use with tkinter widgets.
        
        Args:
            family: Font family name
            size: Font size
            weight: Font weight ('normal', 'bold')
            slant: Font slant ('roman', 'italic')
            
        Returns:
            Tuple of (family, size, style)
        """
        best_family = self.get_font_family(family)
        
        # Build style string
        style_parts = []
        if weight == 'bold':
            style_parts.append('bold')
        if slant == 'italic':
            style_parts.append('italic')
        
        if style_parts:
            return (best_family, size, ' '.join(style_parts))
        else:
            return (best_family, size)
    
    def get_available_fonts(self) -> List[str]:
        """Get list of all available fonts (system + embedded)."""
        available = set(self.system_fonts)
        
        # Add embedded fonts that are loaded
        for font_family, font_files in self.font_mappings.items():
            if any(font_file in self.loaded_fonts for font_file in font_files):
                available.add(font_family)
        
        return sorted(list(available))
    
    def is_font_available(self, font_family: str) -> bool:
        """Check if a font family is available."""
        return font_family in self.get_available_fonts()
    
    def get_font_info(self) -> Dict[str, any]:
        """Get information about loaded fonts."""
        return {
            'embedded_fonts': len(self.loaded_fonts),
            'system_fonts': len(self.system_fonts),
            'loaded_font_files': list(self.loaded_fonts.keys()),
            'available_families': self.get_available_fonts()
        }


# Global font manager instance
_font_manager = None

def get_font_manager() -> FontManager:
    """Get the global font manager instance."""
    global _font_manager
    if _font_manager is None:
        _font_manager = FontManager()
    return _font_manager

def get_font_family(requested_font: str) -> str:
    """Convenience function to get the best available font family."""
    return get_font_manager().get_font_family(requested_font)

def create_font(family: str, size: int, weight: str = 'normal', 
               slant: str = 'roman') -> tkFont.Font:
    """Convenience function to create a font with the best available family."""
    return get_font_manager().create_font(family, size, weight, slant)

def get_font_tuple(family: str, size: int, weight: str = 'normal',
                  slant: str = 'roman') -> Tuple[str, int, str]:
    """Convenience function to get a font tuple with the best available family."""
    return get_font_manager().get_font_tuple(family, size, weight, slant)