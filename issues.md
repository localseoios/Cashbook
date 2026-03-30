# Cashbook v4.1.0 — UI/UX Quality Issues

> These issues document UI/UX problems that need expert-level professional fixes.
> Every fix must meet the standard of a senior UI/UX engineer building commercial desktop software.
> Last updated: 2026-03-29

---

## ISSUE-001: Login Screen — Password Field Misaligned, Eye Icon Broken

**Priority:** P1 - High
**Files:** `view/login_frame.py`, `utils/generate_icons.py`, `resources/admin/eye_*.png`

### Problem

The password field is visually shorter/narrower than the username field. The eye toggle button sits beside the password entry in a horizontal frame (`password_container`), consuming width that makes the password entry appear narrower than the username entry above it. Both fields must be pixel-identical in perceived width.

The generated eye icon (`eye_open_16.png`, `eye_closed_16.png`) is an 8-point PIL polygon at 16x16 pixels — it is unrecognizable as an eye. At 16px, the polygon collapses into a few dark pixels that look like a random shape, not a professional icon.

### Current Implementation

```python
# Username: packed directly in self.frame, fills full width
self.username_entry = ttk.Entry(self.frame, width=35)
self.username_entry.pack(fill="x", pady=(0, 15), ipady=6)

# Password: packed inside password_container with eye button beside it
password_container = ttk.Frame(self.frame)
self.password_entry = ttk.Entry(password_container, show="•", width=35)
self.password_entry.pack(side="left", fill="x", expand=True, ipady=6)
self._pw_toggle_btn = ttk.Button(password_container, image=icon_img, ...)
self._pw_toggle_btn.pack(side="left", padx=(2, 0))
```

The eye button steals ~30px from the password entry's available width.

### Expected Behavior

- Username and password fields appear identical in width, height, padding, and alignment
- Eye icon is positioned INSIDE the password field (overlaid on the right edge) — this is the standard modern pattern
- Password entry text has right padding so it doesn't overlap the overlaid icon
- Eye icon is crisp and immediately recognizable at display size
- The login form looks like a polished commercial application

### Design Approach (think carefully before implementing)

- Use `place()` to overlay the toggle button inside the entry, or use a `tk.Canvas` compound widget
- Add right-side internal padding to the entry so text doesn't run under the icon
- For the icon: consider a clean Unicode glyph, or a carefully hand-crafted PNG with anti-aliasing and appropriate line weight for 16-20px display
- Test the final result visually — screenshot it and verify alignment is pixel-perfect

---

## ISSUE-002: Admin Dashboard — Matplotlib Charts Freeze App, Dashboard Needs Creative Redesign

**Priority:** P0 - Critical (app freezes on login)
**Files:** `view/admin/overview_mixin.py`

### Problem

The dashboard overview uses matplotlib `FigureCanvasTkAgg` to render a bar chart and donut chart. This causes:

1. **App freeze:** After login, the admin dashboard hangs for 3-5 seconds while matplotlib renders. The entire UI is unresponsive during this time — users think the app crashed.
2. **Visual quality:** Default matplotlib styling produces charts that look like Jupyter notebook output, not a professional dashboard. Gray backgrounds, thin lines, default fonts — nothing matches the app's design language.
3. **Wrong approach entirely:** matplotlib is a data science library, not a dashboard component. It must be removed completely.

### Current Implementation

```python
def create_activity_charts(self):
    fig = Figure(figsize=(10, 3), dpi=80)  # Heavy matplotlib Figure
    ax1 = fig.add_subplot(121)  # Bar chart
    ax2 = fig.add_subplot(122)  # Donut chart
    canvas = FigureCanvasTkAgg(fig, master=chart_frame)  # Embeds in tkinter — FREEZES
```

### Design Requirements

**This is NOT a copy of any reference image.** The dashboard must be an original, creative design tailored specifically to this application — a financial management tool for managing multiple companies, users, transactions, and accounting data. The designer (implementer) must think about what information is genuinely useful to an admin of THIS application and present it elegantly.

**Layout philosophy: Bento Grid**
- Use a bento-grid style layout where content tiles fill the available space
- On larger displays: NO scrolling — everything fits within the admin panel viewport
- On smaller displays: graceful scrolling if needed, but content should adapt/reflow first
- This layout approach applies across the ENTIRE admin panel, not just overview

**Content must be genuinely useful.** Think about what an admin of a multi-company financial app actually needs at a glance:
- How many companies? How many users? System health?
- Recent activity across all companies — what's happening?
- Financial summary — totals, trends, anything that gives a quick pulse
- Backup status — is data safe?
- Quick actions — what does the admin do most often?

The implementer should be creative here. The goal is to design something modern, elegant, and information-dense without feeling cluttered. Every tile/card in the bento grid should earn its place by showing genuinely useful information.

### Expected Behavior

- Dashboard renders INSTANTLY — zero perceptible delay after login
- Remove matplotlib entirely — use only tkinter Canvas for any visualizations
- Bento grid layout: tiles of varying sizes that fill the viewport without scrolling (on normal displays)
- Modern aesthetic: clean white background, accent-colored elements, proper spacing, visual hierarchy
- Information displayed must reflect the actual application's data and be useful to an admin
- Any charts/visualizations: `tk.Canvas` with `create_arc()`, `create_rectangle()`, `create_text()` — lightweight, instant rendering
- The dashboard should feel like opening a modern fintech admin panel — elegant, informative, zero friction

### Design Approach

- **Be creative.** Don't copy a template. Think about THIS app's data model and what matters.
- Bento grid: mix of small metric tiles, medium info panels, and possibly one larger visualization
- Use app colors: PRIMARY=#0078D4, ACCENT=#107C10, white background, plus tasteful accent colors for variety
- Canvas-based visualizations only — no external charting libraries
- Test on different window sizes to ensure the layout works without scrolling on reasonable displays (1280x720+)
- Think like a senior product designer: what would make an admin's life easier at first glance?

---

## ISSUE-003: Help Section — Not Using Existing Help System, Bug Report Form Wastes Space

**Priority:** P1 - High
**Files:** `view/admin/help_mixin.py`

### Problem

The help section was rewritten but does NOT integrate with the comprehensive help system already built into the application. The existing system provides:

```python
# In utils/help_system.py:
help_manager  # HelpTooltipManager singleton — context-sensitive tooltips
HelpDialog    # Rich help dialog with topic navigation
HelpMenuManager  # Menu-based help access
GuidedTour    # Step-by-step guided tour for new users
```

The company frame (`view/company_frame.py` line 14) already imports and uses this system:
```python
from utils.help_system import help_manager, HelpDialog, HelpMenuManager, GuidedTour
```

It uses `help_manager.add_help_tooltip()` for enhanced tooltips and has a full help menu button.

Instead, the current admin help section shows 8 static cards linking to `HelpContent.CONTEXT_HELP` topics — this is superficial and does not use the rich infrastructure already built.

Additionally, the bug report form is displayed inline in the help section, consuming a large portion of the screen. It should be a compact button that opens a dialog when clicked.

### Expected Behavior

- **Guided Tour:** A prominent "Start Guided Tour" button that launches `GuidedTour` for the admin panel
- **Keyboard Shortcuts:** A button that launches `HelpDialog.show_keyboard_shortcuts()`
- **Context Help:** Quick-help links that open `HelpDialog.show_context_help()` with the relevant topic
- **Report Bug:** A single button that either:
  - Opens a compact Toplevel dialog with the bug form, OR
  - Opens a pre-filled GitHub Issue URL in the browser via `webbrowser.open()`
- The inline bug report form must NOT take up screen space in the help section
- Layout: clean, organized, professional — not a wall of cards

### Design Approach

- Top section: 2-3 action buttons (Guided Tour, Shortcuts, Report Bug) — styled prominently
- Below: categorized help topic links using the existing HelpDialog infrastructure
- Bug report: button -> opens dialog or browser, NOT inline form
- Import from `utils.help_system` the same way company_frame does
- Match the professional quality of the rest of the application

---

## ISSUE-004: Generated PNG Icons Are Broken and Unprofessional

**Priority:** P1 - High
**Files:** `utils/generate_icons.py`, `resources/admin/*.png`

### Problem

The `generate_icons.py` script uses PIL `ImageDraw` to create icons via polygon/ellipse/line drawing at 16-48px. The results are crude, pixelated shapes that are unrecognizable at small sizes:

- `_draw_eye_open()`: 8-point polygon for "almond shape" + tiny ellipse for pupil. At 16px, the entire eye is ~6px across — a few dark pixels, not a recognizable eye
- `_draw_eye_closed()`: same broken polygon + diagonal strike line
- Other icons (warning, success, error, info, chart, document, link, keyboard) have similar quality problems at 16px — too few pixels to convey meaning through polygon drawing

40 PNG files were generated (10 icons x 4 sizes) in `resources/admin/`. Most are used as fallback icons in `utils/admin_icons.py`.

### Expected Behavior

- Every icon must be immediately recognizable at its display size
- Icons should look like they belong in a commercial application — not student project output
- At 16px, simpler is better: clean strokes, high contrast, minimal detail

### Design Approach (think before implementing)

- **Audit icon usage:** Determine which icons are actually displayed and at what sizes
- **For 16px button icons:** Consider using Unicode characters rendered as text labels — they're designed for small sizes and render crisply. Examples: eye (U+1F441 or simpler), checkmark, X, info circle
- **For 24-48px card icons:** If generating PNGs, use much thicker lines (3-4px minimum), simpler geometry, and test at actual display size
- **Alternative:** Use ttkbootstrap's built-in icon support or icon fonts
- **Delete broken icons** that are not actually used anywhere
- Each icon decision should be intentional — sometimes well-styled text is better than a bad icon

---

## ISSUE-005: Admin Panel — Lacks Consistent Expert-Level Visual Polish

**Priority:** P2 - Medium
**Files:** `view/admin_frame.py`, `view/admin/*.py`

### Problem

The admin panel has accumulated inconsistencies that make it feel unpolished:

- User management rows/cards may lack proper icons or have broken icon references
- Inconsistent spacing and padding across sections (some use `pady=5`, others `pady=2`, others `pady=10`)
- Cards and panels lack consistent visual treatment (some have borders, some don't; no consistent shadow/elevation)
- Color usage varies — some sections use the theme colors, others use hardcoded values
- Visual hierarchy doesn't guide the eye: headings, content, and actions don't have clear differentiation
- Empty states may lack helpful messages or visuals

### Expected Behavior

- Every section of the admin panel uses consistent styling
- Cards have uniform border treatment, padding, corner radius
- Text hierarchy is clear: headings (14-16pt bold) > subheadings (12pt semibold) > body (11pt) > captions (9pt muted)
- Interactive elements have proper hover/focus/active states
- Spacing follows a consistent grid (e.g., multiples of 4 or 8px)
- The entire admin experience feels like a single, cohesive, intentionally-designed product

### Design Approach

- Audit each section: Overview, Users, Companies, Help, Settings, Backup
- Define a small palette of reusable component styles (card, panel, button, list-item, heading)
- Apply consistently across all sections
- Test the full user flow: login -> dashboard -> each section -> back
- Every screen should look intentionally designed by the same designer

---

## Cross-Reference Matrix

| Issue | Blocks | Related |
|-------|--------|---------|
| 001 | — | 004 (icon quality) |
| 002 | — | 005 (admin polish) |
| 003 | — | 005 (admin polish) |
| 004 | 001, 003, 005 | All icon consumers |
| 005 | — | 001, 002, 003, 004 |

## Resolution Order

1. **ISSUE-004** first — fix icon strategy before other UI work depends on icons
2. **ISSUE-002** next — critical app freeze, highest user impact
3. **ISSUE-001** — login is the first screen users see
4. **ISSUE-003** — help section integration
5. **ISSUE-005** — final polish pass across all sections
