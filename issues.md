# Cashbook v4.1.0 — UI/UX Issues (Round 2)

> Updated: 2026-03-30

---

## ISSUE-006: Dashboard — Health Grid Too Small, Activity Feed Not Clear

**Priority:** P0 - Critical
**Files:** `view/admin/overview_mixin.py`

### Problem

The bento grid dashboard has two problems:
1. **Health grid** is tiny, cramped, and unclear — colored dots with abbreviations are not readable or useful. Needs proper visual treatment with clear labels and status text.
2. **Recent Activity feed** is just a plain Text widget dumping lines — not visually appealing. Needs proper row styling with timestamps, icons, and visual hierarchy like a professional activity log.

### Expected

- Health section: clear status cards or bars with full labels, colored backgrounds, and readable text — not tiny dots
- Activity feed: styled rows with proper spacing, timestamp formatting, action type indicators, and visual distinction between activity types
- Both sections should look intentionally designed, not afterthoughts
- Use ttkbootstrap widgets (Meter, Floodgauge, etc.) where they add value

---

## ISSUE-007: Login Screen — Use Provided eye.png and hidden.png Icons

**Priority:** P1 - High
**Files:** `view/login_frame.py`

### Problem

The login eye toggle currently uses Unicode symbols (\u25C9 / \u25CE) which are generic circles — not recognizable as show/hide password. The user has provided proper icons:
- `resources/admin/eye.png` — show password (blue eye icon)
- `resources/admin/hidden.png` — hide password (blue eye with slash)

### Expected

- Load and use `eye.png` / `hidden.png` via PIL for the password toggle button
- Size them appropriately for the entry field overlay
- Crisp, professional appearance

---

## ISSUE-008: Use Provided SVG/PNG Icons for User Profile, Company, System Status

**Priority:** P1 - High
**Files:** `utils/admin_icons.py`, `view/admin/user_mixin.py`, `view/admin/overview_mixin.py`

### Problem

The user has added professional icons that are not yet integrated:
- `resources/admin/user.svg` — user profile icon (1024x1024 SVG)
- `resources/admin/company.svg` — company/briefcase icon (1024x1024 SVG)
- `resources/admin/online.svg` — online/connectivity icon (1024x1024 SVG)

### Expected

- **user.svg**: Use as default profile icon for every user in user management cards/rows. Apply to new users automatically.
- **company.svg**: Use in company cards/listings as the company avatar
- **online.svg**: Use in system status indicator on the dashboard
- SVGs need to be rendered via PIL/cairosvg or converted to PNG at needed sizes
- Register these in `AdminIconManager.PNG_ICONS` once converted

---

## ISSUE-009: Help & Support — Not Actually Using Full Help System

**Priority:** P1 - High
**Files:** `view/admin/help_mixin.py`

### Problem

Despite the changelog saying "Full help system integration", the help section still does NOT properly use GuidedTour, HelpMenuManager, or HelpTooltipManager:

1. **Guided Tour** only works inside `company_frame.py` — the `GuidedTour` class targets widgets like "main_frame", "toolbar_frame", "transaction_group" that only exist in CompanyFrame. Calling `GuidedTour(self)` from admin panel will find no targets and show nothing useful.
2. **Help topics are the same basic 7 CONTEXT_HELP entries** (dashboard, transactions, accounts, etc.) — these are written for the company view, not the admin panel. Admin needs topics like: User Management, Company Setup, Backup & Restore, System Settings, Permissions.
3. **HelpMenuManager** is not used at all
4. **HelpTooltipManager** (help_manager) is not adding tooltips to any admin panel buttons

### Expected

- Either create admin-specific guided tour steps targeting admin panel widgets, or remove the Guided Tour button from admin help (don't show a button that does nothing)
- Add admin-relevant help content to CONTEXT_HELP or create admin-specific help content
- Use `help_manager.add_help_tooltip()` on key admin buttons for context-sensitive tooltips
- Help topics should be genuinely useful for admin users: how to manage users, set permissions, configure backups, manage companies, understand system health
- Integrate HelpMenuManager or use its pattern for the admin help menu

---

## ISSUE-010: Use ttkbootstrap Widgets and Icons Properly

**Priority:** P2 - Medium
**Files:** Multiple view files

### Problem

The app uses ttkbootstrap but doesn't leverage its advanced widgets. The `ttkbootstrap-icons` package is available but not installed/used. Many UI elements are built from scratch using plain tk.Frame/tk.Label when ttkbootstrap provides polished alternatives.

### Expected

- Install and use `ttkbootstrap-icons` for icon support where appropriate
- Use ttkbootstrap's `Meter` widget for health/progress indicators
- Use ttkbootstrap's `Floodgauge` for storage/capacity displays
- Use proper `bootstyle` on all buttons, labels, frames consistently
- Leverage ttkbootstrap's built-in theme-aware styling instead of hardcoding colors
- Read latest ttkbootstrap docs and use what's available

---

## Resolution Order

1. **ISSUE-007** — Login eye icons (quick fix, user-provided assets ready)
2. **ISSUE-008** — SVG icon integration (foundation for other UI)
3. **ISSUE-006** — Dashboard health + activity redesign
4. **ISSUE-009** — Help system proper integration
5. **ISSUE-010** — ttkbootstrap widget adoption
