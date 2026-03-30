#!/usr/bin/env python3
"""Generate PNG icons programmatically using PIL for the Cashbook application.

Creates clean, professional-looking icons at multiple sizes.
Run once to populate the resources/admin/ directory.
"""
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow is required: pip install Pillow")
    sys.exit(1)

ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources", "admin")


def _draw_eye_open(draw, size, color):
    """Draw an open eye icon (visibility on)."""
    w, h = size
    cx, cy = w // 2, h // 2
    # Eye outline (almond shape)
    eye_points = [
        (w * 0.1, cy), (w * 0.3, cy - h * 0.25),
        (cx, cy - h * 0.3), (w * 0.7, cy - h * 0.25),
        (w * 0.9, cy), (w * 0.7, cy + h * 0.25),
        (cx, cy + h * 0.3), (w * 0.3, cy + h * 0.25),
    ]
    draw.polygon(eye_points, outline=color, fill=None)
    # Pupil (circle)
    r = w * 0.15
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    # Inner highlight
    hr = w * 0.06
    hx, hy = cx - w * 0.04, cy - h * 0.04
    draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill="white")


def _draw_eye_closed(draw, size, color):
    """Draw a closed eye icon (visibility off)."""
    w, h = size
    cx, cy = w // 2, h // 2
    # Eye outline
    eye_points = [
        (w * 0.1, cy), (w * 0.3, cy - h * 0.25),
        (cx, cy - h * 0.3), (w * 0.7, cy - h * 0.25),
        (w * 0.9, cy), (w * 0.7, cy + h * 0.25),
        (cx, cy + h * 0.3), (w * 0.3, cy + h * 0.25),
    ]
    draw.polygon(eye_points, outline=color, fill=None)
    # Strike-through line
    lw = max(2, w // 16)
    draw.line([(w * 0.2, h * 0.2), (w * 0.8, h * 0.8)], fill=color, width=lw)


def _draw_warning(draw, size, color):
    """Draw a warning triangle icon."""
    w, h = size
    margin = w * 0.08
    points = [(w // 2, margin), (w - margin, h - margin), (margin, h - margin)]
    draw.polygon(points, outline=color, fill=None)
    # Exclamation mark
    cx = w // 2
    lw = max(2, w // 12)
    draw.line([(cx, h * 0.3), (cx, h * 0.55)], fill=color, width=lw)
    r = w * 0.04
    draw.ellipse([cx - r, h * 0.65 - r, cx + r, h * 0.65 + r], fill=color)


def _draw_success(draw, size, color):
    """Draw a checkmark circle icon."""
    w, h = size
    margin = w * 0.08
    draw.ellipse([margin, margin, w - margin, h - margin], outline=color, fill=None)
    # Checkmark
    lw = max(2, w // 10)
    draw.line([(w * 0.28, h * 0.50), (w * 0.42, h * 0.65)], fill=color, width=lw)
    draw.line([(w * 0.42, h * 0.65), (w * 0.72, h * 0.33)], fill=color, width=lw)


def _draw_error(draw, size, color):
    """Draw an X circle icon."""
    w, h = size
    margin = w * 0.08
    draw.ellipse([margin, margin, w - margin, h - margin], outline=color, fill=None)
    # X mark
    lw = max(2, w // 10)
    inner = w * 0.28
    draw.line([(inner, inner), (w - inner, h - inner)], fill=color, width=lw)
    draw.line([(w - inner, inner), (inner, h - inner)], fill=color, width=lw)


def _draw_info(draw, size, color):
    """Draw an info circle icon."""
    w, h = size
    margin = w * 0.08
    draw.ellipse([margin, margin, w - margin, h - margin], outline=color, fill=None)
    # i character
    cx = w // 2
    r = w * 0.04
    draw.ellipse([cx - r, h * 0.25 - r, cx + r, h * 0.25 + r], fill=color)
    lw = max(2, w // 10)
    draw.line([(cx, h * 0.38), (cx, h * 0.72)], fill=color, width=lw)


def _draw_chart(draw, size, color):
    """Draw a bar chart icon."""
    w, h = size
    margin = w * 0.12
    lw = max(2, w // 16)
    # Axes
    draw.line([(margin, margin), (margin, h - margin)], fill=color, width=lw)
    draw.line([(margin, h - margin), (w - margin, h - margin)], fill=color, width=lw)
    # Bars
    bar_w = w * 0.14
    bars = [(0.25, 0.55), (0.45, 0.35), (0.65, 0.70), (0.85, 0.25)]
    for bx, bh in bars:
        x = w * bx - bar_w / 2
        y = h - margin - (h - 2 * margin) * (1 - bh)
        draw.rectangle([x, y, x + bar_w, h - margin - 1], fill=color)


def _draw_document(draw, size, color):
    """Draw a document/file icon."""
    w, h = size
    margin = w * 0.15
    fold = w * 0.25
    # Document outline with folded corner
    points = [
        (margin, margin), (w - margin - fold, margin),
        (w - margin, margin + fold), (w - margin, h - margin),
        (margin, h - margin),
    ]
    draw.polygon(points, outline=color, fill=None)
    # Fold line
    draw.line([(w - margin - fold, margin), (w - margin - fold, margin + fold),
               (w - margin, margin + fold)], fill=color, width=max(1, w // 24))
    # Text lines
    lw = max(1, w // 16)
    for i, y_frac in enumerate([0.45, 0.55, 0.65]):
        x_end = w * 0.72 if i < 2 else w * 0.55
        draw.line([(w * 0.28, h * y_frac), (x_end, h * y_frac)], fill=color, width=lw)


def _draw_link(draw, size, color):
    """Draw a chain link icon."""
    w, h = size
    lw = max(2, w // 10)
    # Two overlapping rounded rectangles
    draw.rounded_rectangle([w * 0.1, h * 0.35, w * 0.55, h * 0.65],
                           radius=w * 0.12, outline=color, width=lw)
    draw.rounded_rectangle([w * 0.45, h * 0.35, w * 0.9, h * 0.65],
                           radius=w * 0.12, outline=color, width=lw)


def _draw_keyboard(draw, size, color):
    """Draw a keyboard/shortcut icon."""
    w, h = size
    margin = w * 0.1
    lw = max(1, w // 16)
    # Outer rectangle
    draw.rounded_rectangle([margin, h * 0.25, w - margin, h * 0.75],
                           radius=w * 0.06, outline=color, width=lw)
    # Key grid
    for row, y in enumerate([0.38, 0.52]):
        cols = 4 if row == 0 else 3
        for c in range(cols):
            kw = w * 0.12
            kh = h * 0.10
            x = margin + w * 0.08 + c * (kw + w * 0.05)
            draw.rectangle([x, h * y, x + kw, h * y + kh], outline=color, width=max(1, lw // 2))
    # Spacebar
    draw.rectangle([w * 0.3, h * 0.62, w * 0.7, h * 0.68], outline=color, width=max(1, lw // 2))


ICON_DEFINITIONS = {
    "eye_open": (_draw_eye_open, "#555555"),
    "eye_closed": (_draw_eye_closed, "#999999"),
    "warning": (_draw_warning, "#E8A317"),
    "success": (_draw_success, "#2E8B57"),
    "error": (_draw_error, "#CC3333"),
    "info": (_draw_info, "#0078D4"),
    "chart": (_draw_chart, "#0078D4"),
    "document": (_draw_document, "#555555"),
    "link": (_draw_link, "#0078D4"),
    "keyboard": (_draw_keyboard, "#555555"),
}

SIZES = {
    "": 48,      # Default (48x48)
    "_24": 24,   # Card size
    "_16": 16,   # Button size
    "_32": 32,   # Large size
}


def generate_all():
    """Generate all icons at all sizes."""
    os.makedirs(ICON_DIR, exist_ok=True)
    generated = []

    for name, (draw_func, color) in ICON_DEFINITIONS.items():
        for suffix, px in SIZES.items():
            img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw_func(draw, (px, px), color)

            filename = f"{name}{suffix}.png"
            filepath = os.path.join(ICON_DIR, filename)
            img.save(filepath, "PNG")
            generated.append(filename)

    return generated


if __name__ == "__main__":
    icons = generate_all()
    print(f"Generated {len(icons)} icons in {ICON_DIR}")
    for icon in sorted(icons):
        print(f"  {icon}")
