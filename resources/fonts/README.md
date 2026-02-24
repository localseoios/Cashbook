# Font Assets

This directory contains embedded font files for the Cashbook application to ensure consistent text rendering across all systems.

## Required Font Files

Place the following font files in this directory:

### Segoe UI (Primary Font)
- `segoeui.ttf` - Segoe UI Regular
- `segoeuib.ttf` - Segoe UI Bold
- `segoeuii.ttf` - Segoe UI Italic
- `segoeuiz.ttf` - Segoe UI Bold Italic

### Arial (Fallback Font)
- `arial.ttf` - Arial Regular
- `arialbd.ttf` - Arial Bold
- `ariali.ttf` - Arial Italic
- `arialbi.ttf` - Arial Bold Italic

### Consolas (Monospace Font)
- `consola.ttf` - Consolas Regular
- `consolab.ttf` - Consolas Bold
- `consolai.ttf` - Consolas Italic
- `consolaz.ttf` - Consolas Bold Italic

### Helvetica (Alternative Font)
- `helvetica.ttf` - Helvetica Regular
- `helvetica-bold.ttf` - Helvetica Bold

## Font Sources

### Windows Fonts
You can copy these fonts from a Windows system:
- Segoe UI fonts: `C:\Windows\Fonts\segoeui*.ttf`
- Arial fonts: `C:\Windows\Fonts\arial*.ttf`
- Consolas fonts: `C:\Windows\Fonts\consola*.ttf`

### Alternative Sources
- Google Fonts: https://fonts.google.com/
- Adobe Fonts: https://fonts.adobe.com/
- Font Squirrel: https://www.fontsquirrel.com/

## License Notes

Ensure you have proper licensing for any fonts you include:
- System fonts (Windows/Mac/Linux) may have redistribution restrictions
- Use open-source alternatives when possible
- Consider fonts like Inter, Roboto, or Open Sans as modern alternatives

## Installation

After adding font files to this directory, the application will automatically load and use them through the `FontManager` utility class.