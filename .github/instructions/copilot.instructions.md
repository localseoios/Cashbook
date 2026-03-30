# Copilot Review Instructions for Cashbook

## Project Overview
Cashbook is a Python 3.11 desktop financial application built with tkinter + ttkbootstrap.
It uses SQLite databases (users.db for auth, per-company .db files, settings.db for config).
The app is distributed as a Windows EXE via PyInstaller (directory mode).

## Architecture
- **MVC pattern**: model/ (SQLite ORM), view/ (tkinter frames), utils/ (helpers)
- **Admin panel**: view/admin_frame.py uses mixins (overview_mixin, user_mixin, company_mixin, settings_mixin, backup_mixin, help_mixin)
- **Icon system**: utils/admin_icons.py loads PNGs from resources/admin/ with text fallbacks
- **Help system**: utils/help_system.py re-exports HelpContent, HelpDialog, GuidedTour, HelpTooltipManager
- **Theme**: ttkbootstrap with light/dark support via utils/theme_manager.py

## Key Review Checks

### PyInstaller / EXE Compatibility
- All resource file paths MUST use `get_resource_path()` from `utils.app_initialization` (handles `sys._MEIPASS`)
- New Python modules must be added to `hiddenimports` in `setup_files/cashbook.spec`
- New resource files in `resources/` are auto-bundled (spec includes entire directories)
- NEVER ship `users.db` in releases — it contains credentials. App creates it on first run.

### Security
- `users.db` must NEVER be committed to releases or copied into dist folders
- Passwords use PBKDF2-HMAC-SHA256 with per-user salt
- No hardcoded credentials in source code
- Bug report URLs use the private repo: `https://github.com/localseoios/Cashbook`

### UI/UX Standards
- Use ttkbootstrap `bootstyle` consistently (PRIMARY, SUCCESS, WARNING, DANGER, INFO)
- Canvas widgets must set `bg` from theme colors to avoid white squares on dark themes
- Avatar/hash colors must use `hashlib.md5` (stable across runs), NOT Python's `hash()` (randomized per process)
- All help content should render with rich text formatting (bold, bullets, headings) — not raw markdown

### Database
- SQLite column references in views must be qualified with table/view alias to avoid ambiguity
- Use `get_db_connection()` context manager from `utils.db_utils`
- Activity logging must target `users.db`, not backup ZIP paths or other non-database files

### Testing
- 251+ tests in tests/ directory
- Run `pytest tests/ -x -q` to verify
- Test artifacts (.db-wal, .db-shm) cleaned by conftest.py session fixture

### Code Style
- Python 3.11, follow standard conventions
- No emoji in code or UI — use text labels or PNG icons
- Commit style: `type: description` (feat:, fix:, docs:, chore:)
