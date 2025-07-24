#!/usr/bin/env python3
"""
Font System Test Script

This script tests the font management system to ensure fonts are loaded correctly
and fallback mechanisms work properly.
"""

import tkinter as tk
from tkinter import ttk
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.font_manager import get_font_manager
from utils.font_helper import FontHelper

def test_font_system():
    """Test the font management system."""
    
    # Create a simple test window
    root = tk.Tk()
    root.title("Font System Test")
    root.geometry("800x600")
    
    # Initialize font manager
    font_manager = get_font_manager()
    
    # Create main frame
    main_frame = ttk.Frame(root, padding="20")
    main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    
    # Test different font configurations
    test_fonts = [
        ("Segoe UI Regular", FontHelper.get_segoe_ui_font(12)),
        ("Segoe UI Bold", FontHelper.get_segoe_ui_font(12, "bold")),
        ("Segoe UI Large", FontHelper.get_segoe_ui_font(16, "bold")),
        ("Arial Regular", FontHelper.get_arial_font(12)),
        ("Arial Bold", FontHelper.get_arial_font(12, "bold")),
        ("Consolas Regular", FontHelper.get_consolas_font(12)),
        ("Consolas Bold", FontHelper.get_consolas_font(12, "bold")),
        ("Helvetica Regular", FontHelper.get_helvetica_font(12)),
    ]
    
    # Title
    title_label = ttk.Label(
        main_frame, 
        text="Font System Test", 
        font=FontHelper.get_segoe_ui_font(18, "bold")
    )
    title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
    
    # Font information
    font_info = font_manager.get_font_info()
    info_text = f"""
Font System Status:
- Embedded fonts loaded: {font_info['embedded_fonts']}
- System fonts available: {font_info['system_fonts']}
- Loaded font files: {', '.join(font_info['loaded_font_files']) if font_info['loaded_font_files'] else 'None'}
"""
    
    info_label = ttk.Label(
        main_frame, 
        text=info_text,
        font=FontHelper.get_consolas_font(10),
        justify=tk.LEFT
    )
    info_label.grid(row=1, column=0, columnspan=2, pady=(0, 20), sticky=(tk.W, tk.E))
    
    # Test font rendering
    current_row = 2
    for font_name, font_tuple in test_fonts:
        # Label for font name
        name_label = ttk.Label(
            main_frame, 
            text=f"{font_name}:",
            font=FontHelper.get_segoe_ui_font(10, "bold")
        )
        name_label.grid(row=current_row, column=0, sticky=tk.W, pady=2)
        
        # Sample text with the font
        sample_label = ttk.Label(
            main_frame, 
            text="The quick brown fox jumps over the lazy dog 0123456789",
            font=font_tuple
        )
        sample_label.grid(row=current_row, column=1, sticky=tk.W, pady=2, padx=(20, 0))
        
        current_row += 1
    
    # Available fonts list
    available_fonts = font_manager.get_available_fonts()
    fonts_text = f"Available Fonts ({len(available_fonts)}): " + ", ".join(available_fonts[:10])
    if len(available_fonts) > 10:
        fonts_text += f"... and {len(available_fonts) - 10} more"
    
    available_label = ttk.Label(
        main_frame, 
        text=fonts_text,
        font=FontHelper.get_segoe_ui_font(9),
        wraplength=600
    )
    available_label.grid(row=current_row, column=0, columnspan=2, pady=(20, 0), sticky=(tk.W, tk.E))
    
    # Test button
    def test_font_fallback():
        """Test font fallback mechanism."""
        test_window = tk.Toplevel(root)
        test_window.title("Font Fallback Test")
        test_window.geometry("600x400")
        
        frame = ttk.Frame(test_window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Test different font requests
        test_requests = [
            ("Segoe UI", "System font - Should work"),
            ("NonExistentFont", "Non-existent font - Should fallback"),
            ("Arial", "Common font - Should work"),
            ("Comic Sans MS", "Less common font - May fallback"),
            ("Times New Roman", "Standard font - Should work"),
        ]
        
        for i, (font_request, description) in enumerate(test_requests):
            resolved_font = font_manager.get_font_family(font_request)
            
            request_label = ttk.Label(
                frame, 
                text=f"Requested: {font_request}",
                font=FontHelper.get_segoe_ui_font(10, "bold")
            )
            request_label.grid(row=i*3, column=0, sticky=tk.W, pady=(10, 2))
            
            resolved_label = ttk.Label(
                frame, 
                text=f"Resolved: {resolved_font}",
                font=FontHelper.get_segoe_ui_font(10)
            )
            resolved_label.grid(row=i*3+1, column=0, sticky=tk.W, pady=(0, 2))
            
            sample_label = ttk.Label(
                frame, 
                text=f"Sample text: {description}",
                font=font_manager.get_font_tuple(font_request, 11)
            )
            sample_label.grid(row=i*3+2, column=0, sticky=tk.W, pady=(0, 5))
    
    test_button = ttk.Button(
        main_frame, 
        text="Test Font Fallback", 
        command=test_font_fallback
    )
    test_button.grid(row=current_row+1, column=0, pady=(20, 0), sticky=tk.W)
    
    # Instructions
    instructions = """
Instructions:
1. All text should render properly without missing characters
2. Each font should appear distinct (bold vs regular, different families)
3. If you see missing characters or boxes, fonts may not be loaded correctly
4. Click 'Test Font Fallback' to test the fallback mechanism
"""
    
    instructions_label = ttk.Label(
        main_frame, 
        text=instructions,
        font=FontHelper.get_segoe_ui_font(9),
        justify=tk.LEFT
    )
    instructions_label.grid(row=current_row+2, column=0, columnspan=2, pady=(20, 0), sticky=(tk.W, tk.E))
    
    return root

if __name__ == "__main__":
    print("Testing Font System...")
    print("=" * 50)
    
    # Test font manager initialization
    try:
        font_manager = get_font_manager()
        font_info = font_manager.get_font_info()
        
        print(f"✓ Font Manager initialized successfully")
        print(f"✓ Embedded fonts loaded: {font_info['embedded_fonts']}")
        print(f"✓ System fonts available: {font_info['system_fonts']}")
        print(f"✓ Available font families: {len(font_manager.get_available_fonts())}")
        
        if font_info['loaded_font_files']:
            print(f"✓ Loaded font files: {', '.join(font_info['loaded_font_files'])}")
        else:
            print("⚠ No embedded font files found - using system fonts only")
        
    except Exception as e:
        print(f"✗ Error initializing font system: {e}")
        sys.exit(1)
    
    # Test font helper
    try:
        test_font = FontHelper.get_segoe_ui_font(12, "bold")
        print(f"✓ Font Helper working: {test_font}")
    except Exception as e:
        print(f"✗ Error with Font Helper: {e}")
        sys.exit(1)
    
    print("\nLaunching visual test window...")
    
    # Launch visual test
    root = test_font_system()
    root.mainloop()
    
    print("Font system test completed.")