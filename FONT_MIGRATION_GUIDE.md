# Font Migration Guide

This guide shows how to migrate existing font usage to the new embedded font system.

## Overview

The new font system provides:
- **Embedded fonts**: Fonts are bundled with the application
- **Automatic fallback**: If a font isn't available, the system finds the best alternative
- **Consistent rendering**: Same appearance across all systems
- **Easy integration**: Drop-in replacement for existing font tuples

## Migration Steps

### 1. Import the Font Helper

Replace old font imports with the new font helper:

```python
# OLD
# No special imports needed

# NEW
from utils.font_helper import FontHelper
```

### 2. Update Font Tuple Usage

Replace font tuples with FontHelper methods:

```python
# OLD
font=("Segoe UI", 12, "bold")

# NEW
font=FontHelper.get_segoe_ui_font(12, "bold")
```

### 3. Common Font Replacements

Here are the most common font replacements:

#### Segoe UI Fonts
```python
# OLD → NEW
("Segoe UI", 10) → FontHelper.get_segoe_ui_font(10)
("Segoe UI", 12, "bold") → FontHelper.get_segoe_ui_font(12, "bold")
("Segoe UI", 16, "bold") → FontHelper.get_segoe_ui_font(16, "bold")
("Segoe UI", 18, "bold") → FontHelper.get_segoe_ui_font(18, "bold")
```

#### Arial Fonts
```python
# OLD → NEW
("Arial", 10) → FontHelper.get_arial_font(10)
("Arial", 12, "bold") → FontHelper.get_arial_font(12, "bold")
```

#### Consolas Fonts (Monospace)
```python
# OLD → NEW
("Consolas", 9) → FontHelper.get_consolas_font(9)
("Consolas", 10, "bold") → FontHelper.get_consolas_font(10, "bold")
```

#### Helvetica Fonts
```python
# OLD → NEW
("Helvetica", 11) → FontHelper.get_helvetica_font(11)
("Helvetica", 12, "bold") → FontHelper.get_helvetica_font(12, "bold")
```

### 4. Standard Font Configurations

For consistency, use predefined standard fonts:

```python
# Get all standard fonts
standard_fonts = FontHelper.get_standard_fonts()

# Use specific standard fonts
font=standard_fonts['page_title']    # 18pt bold Segoe UI
font=standard_fonts['section_header'] # 16pt bold Segoe UI
font=standard_fonts['form_label']     # 11pt Segoe UI
font=standard_fonts['body_text']      # 10pt Segoe UI
font=standard_fonts['table_header']   # 10pt bold Segoe UI
font=standard_fonts['small_text']     # 9pt Segoe UI
```

## Complete Migration Example

Here's how to migrate a typical view file:

### Before Migration
```python
import tkinter as tk
import ttkbootstrap as ttk

class ExampleFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.create_widgets()
    
    def create_widgets(self):
        # Title
        title_label = ttk.Label(
            self,
            text="Page Title",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # Form label
        label = ttk.Label(
            self,
            text="Field Label:",
            font=("Segoe UI", 11)
        )
        label.pack(pady=5)
        
        # Entry field
        entry = ttk.Entry(
            self,
            font=("Segoe UI", 11)
        )
        entry.pack(pady=5)
        
        # Data display
        data_label = ttk.Label(
            self,
            text="Important Data",
            font=("Segoe UI", 12, "bold")
        )
        data_label.pack(pady=5)
        
        # Small text
        help_text = ttk.Label(
            self,
            text="Help text",
            font=("Segoe UI", 9)
        )
        help_text.pack(pady=2)
```

### After Migration
```python
import tkinter as tk
import ttkbootstrap as ttk
from utils.font_helper import FontHelper

class ExampleFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.create_widgets()
    
    def create_widgets(self):
        # Title
        title_label = ttk.Label(
            self,
            text="Page Title",
            font=FontHelper.get_segoe_ui_font(16, "bold")
        )
        title_label.pack(pady=10)
        
        # Form label
        label = ttk.Label(
            self,
            text="Field Label:",
            font=FontHelper.get_segoe_ui_font(11)
        )
        label.pack(pady=5)
        
        # Entry field
        entry = ttk.Entry(
            self,
            font=FontHelper.get_segoe_ui_font(11)
        )
        entry.pack(pady=5)
        
        # Data display
        data_label = ttk.Label(
            self,
            text="Important Data",
            font=FontHelper.get_segoe_ui_font(12, "bold")
        )
        data_label.pack(pady=5)
        
        # Small text
        help_text = ttk.Label(
            self,
            text="Help text",
            font=FontHelper.get_segoe_ui_font(9)
        )
        help_text.pack(pady=2)
```

## Style Configuration Migration

For ttkbootstrap style configurations:

### Before
```python
self.style.configure('TLabel', font=("Segoe UI", 10))
self.style.configure('TButton', font=("Segoe UI", 10))
self.style.configure('Heading.TLabel', font=("Segoe UI", 14, "bold"))
```

### After
```python
self.style.configure('TLabel', font=FontHelper.get_segoe_ui_font(10))
self.style.configure('TButton', font=FontHelper.get_segoe_ui_font(10))
self.style.configure('Heading.TLabel', font=FontHelper.get_segoe_ui_font(14, "bold"))
```

## Font Object Creation

For creating actual Font objects (not just tuples):

### Before
```python
from tkinter import font as tkFont
custom_font = tkFont.Font(family="Segoe UI", size=12, weight="bold")
```

### After
```python
from utils.font_helper import FontHelper
custom_font = FontHelper.create_font_object("Segoe UI", 12, "bold")
```

## Testing Your Migration

1. **Run the font test script**:
   ```bash
   python test_fonts.py
   ```

2. **Check for missing fonts**: Look for any boxes or missing characters in the UI

3. **Test on different systems**: Verify consistent rendering across Windows, macOS, and Linux

4. **Build and test**: Create a build with PyInstaller and test the embedded fonts

## Adding New Fonts

To add new fonts to the system:

1. **Add font files** to `assets/fonts/` directory
2. **Update font mappings** in `utils/font_manager.py`
3. **Add helper methods** in `utils/font_helper.py`
4. **Update fallback lists** in `utils/font_manager.py`

## Troubleshooting

### Fonts Not Loading
- Check that font files are in `assets/fonts/`
- Verify font files are included in PyInstaller build
- Check console output for font loading errors

### Fallback Issues
- Verify fallback fonts are available on target systems
- Update fallback lists in font manager
- Test on systems without the primary fonts

### Performance Issues
- Font loading happens once at startup
- Consider lazy loading for large font sets
- Monitor memory usage with many fonts

## Best Practices

1. **Use standard fonts** when possible for consistency
2. **Test on multiple systems** to verify fallbacks work
3. **Keep font files small** to reduce build size
4. **Document custom fonts** used in the application
5. **Consider licensing** when bundling fonts

## Files to Update

Common files that need font migration:
- `view/*.py` - All view files
- `view/components/*.py` - UI components
- Any file using `font=()` tuples
- Style configuration files

## Quick Find and Replace

Use these patterns for bulk updates:

```bash
# Find all font usage
grep -r "font.*=.*(" view/

# Common replacements
("Segoe UI", 10) → FontHelper.get_segoe_ui_font(10)
("Segoe UI", 11) → FontHelper.get_segoe_ui_font(11)
("Segoe UI", 12, "bold") → FontHelper.get_segoe_ui_font(12, "bold")
```

Remember to import FontHelper in each file after making changes!