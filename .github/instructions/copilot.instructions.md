# Copilot Review Instructions for Cashbook

## Project Overview

Cashbook is a multi-user, multi-company desktop financial management application.
- **Stack**: Python 3.11, tkinter + ttkbootstrap (GUI), SQLite (data), Pillow (images), PyInstaller (EXE distribution)
- **Users**: Small businesses managing multiple company books — transactions, bank reconciliation, invoicing, reports, budgets
- **Distribution**: Windows EXE via GitHub Actions workflow triggered by `v*` tags

## Architecture

### Directory Structure (143 Python files)
- **model/** (41 files) — Data models inheriting from `BaseModel(ABC)`, SQLite operations
- **view/** (49 files) — tkinter/ttkbootstrap frames, each frame = one screen/feature
  - **view/admin/** (9 mixins) — Admin panel split into: overview, user, company, settings, backup, help, dialogs
- **utils/** (53 files) — Shared utilities: db_utils, theme_manager, error_handling, help_system, admin_icons, activity_logger, etc.
- **resources/** — PNG icons, fonts, static assets (bundled into EXE)
- **tests/** — pytest suite, 251+ tests
- **setup_files/** — PyInstaller spec, version info, build scripts

### Database Architecture
- **users.db** — User credentials (PBKDF2-HMAC-SHA256), company registry, user-company permissions, audit trail
- **settings.db** — Application settings, currencies, admin config (SettingsManager singleton)
- **qif_patterns.db** — Bank import pattern recognition
- **{company_name}.db** — Per-company: transactions, accounts, categories, invoices, bills, journal entries, bank reconciliation, budgets, reports

### Key Patterns

**Database access** — ALWAYS use context manager:
```python
from utils.db_utils import get_db_connection
with get_db_connection(db_path, timeout=30) as (conn, cursor):
    cursor.execute("SELECT * FROM table WHERE id = ?", (id,))
    conn.commit()  # Explicit commit required for writes
```
WAL mode, foreign keys, and busy timeout are auto-configured. Never use raw `sqlite3.connect()`.

**Model layer** — Inherit from BaseModel:
```python
class MyModel(BaseModel):
    def table_name(self): return "my_table"
    def fields(self): return ['id', 'name', 'value']
    def primary_key(self): return 'id'
```

**Frame/View layer** — Standard structure:
```python
class MyFrame(ttk.Frame):
    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.create_widgets()
        self.load_data()
```

**Settings** — Singleton pattern: `SettingsManager()` anywhere returns the same instance

**Admin panel** — Mixin architecture: `AdminFrame(OverviewMixin, UserManagementMixin, CompanyManagementMixin, SettingsMixin, BackupMixin, HelpMixin, ResponsiveFrame)`

**Error handling** — Custom hierarchy from `utils/error_handling.py`: `CashbookError > DatabaseError, ValidationError` with severity and recovery suggestions. Always `logger.exception()` not `traceback.print_exc()`.

**Logging** — Every module: `logger = logging.getLogger(__name__)` at module level

## Review Checklist

### 1. PyInstaller / EXE Compatibility (CRITICAL)
- [ ] All resource file paths use `get_resource_path()` from `utils.app_initialization` — this handles `sys._MEIPASS` for frozen EXE
- [ ] Writable file paths (databases, logs, backups) use `get_app_directory()` or `get_data_path()` — NOT `get_resource_path()`
- [ ] New Python modules added to `hiddenimports` in `setup_files/cashbook.spec`
- [ ] New resource files placed under `resources/` (auto-bundled by spec — spec includes entire `resources/admin/`, `resources/icons/`, etc.)
- [ ] No `os.path.abspath(".")` for resource loading — CWD is unreliable in frozen apps
- [ ] `AdminIconManager._find_resources_path()` uses `get_resource_path('resources')` first
- [ ] `file_version_info.txt` version matches `version_info.py` version

### 2. Security
- [ ] `users.db` NEVER shipped in releases — app creates it on first run with default admin/admin
- [ ] No hardcoded credentials, API keys, or tokens in source
- [ ] Passwords hashed with PBKDF2-HMAC-SHA256 + per-user salt (never plaintext, never MD5/SHA1 for passwords)
- [ ] SQL queries use parameterized `?` placeholders — NEVER string formatting/f-strings for values
- [ ] GitHub repo URL: `https://github.com/localseoios/Cashbook` (private repo)

### 3. Database
- [ ] All queries use `get_db_connection()` context manager — not raw `sqlite3.connect()`
- [ ] `conn.commit()` called explicitly after INSERT/UPDATE/DELETE — context manager does NOT auto-commit
- [ ] Column references in SQL views/joins qualified with table alias (e.g., `v.type` not `type`) to avoid ambiguity
- [ ] Activity/audit logging targets `users.db` path — NOT backup ZIPs, company DBs, or other non-audit databases
- [ ] Database paths resolved correctly: `self.db.users_db` for user operations, `company.db_filename` for company data

### 4. UI/UX Consistency
- [ ] Use `ttkbootstrap` widgets (`ttk.Button`, `ttk.Label`) — never `tkinter.ttk` directly
- [ ] `bootstyle` applied consistently: PRIMARY, SUCCESS, WARNING, DANGER, INFO, SECONDARY
- [ ] `tk.Canvas` widgets MUST set `bg` from `self._get_theme_colors()` — otherwise white squares appear on dark themes
- [ ] Colors from `utils.theme_manager.Colors` — not hardcoded hex values scattered in code
- [ ] Fonts from `utils.font_helper.FontHelper` or `utils.theme_manager.Fonts` — not raw tuples everywhere
- [ ] Hash-based colors (avatars, indicators) use `hashlib.md5` — NOT Python's `hash()` which is randomized per process (PYTHONHASHSEED)
- [ ] No emoji characters in UI — use text labels, PNG icons, or Canvas-drawn shapes
- [ ] Tooltips via `SafeToolTip` from `utils.tooltip_utils` — prevents orphaned tooltip windows
- [ ] Help content renders with rich text (bold, bullets, headings) via `_insert_rich_text()` — not raw text dump
- [ ] Dialogs: bind Escape to close, set `WM_DELETE_WINDOW`, call `transient()` and `grab_set()`, focus first input field

### 5. Import & Module Conventions
- [ ] Imports ordered: stdlib > third-party > local. Separated by blank lines.
- [ ] `import ttkbootstrap as ttk` and `from ttkbootstrap.constants import *` — standard pattern
- [ ] No circular imports — late imports wrapped in `try/except ImportError` where needed (e.g., `view/admin/help_mixin.py`)
- [ ] No `from module import *` except `ttkbootstrap.constants`

### 6. Error Handling
- [ ] User-facing errors shown via `messagebox.showerror()` with helpful message — not raw exception text
- [ ] All exceptions logged with `logger.exception()` (includes traceback) or `logger.error()`
- [ ] No bare `except:` — always `except Exception as e:` minimum, prefer specific exceptions
- [ ] No `traceback.print_exc()` in production code — use `logger.exception()`
- [ ] Try/except blocks don't silently swallow errors — at minimum log them

### 7. Testing
- [ ] Tests use `tmp_path` fixture for database files — not hardcoded paths
- [ ] Test classes named `Test*`, methods named `test_*`
- [ ] Database artifacts (.db-wal, .db-shm) cleaned by `conftest.py` session fixture
- [ ] New model/utility code has corresponding test coverage
- [ ] `pytest.ini` markers: `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.ui`

### 8. Code Style
- [ ] `logger = logging.getLogger(__name__)` at module level, not inside classes/functions
- [ ] Commit messages: `type: description` — `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`
- [ ] No unnecessary comments explaining obvious code — comments explain "why", not "what"
- [ ] Methods follow verb_noun naming: `load_data()`, `create_widgets()`, `on_button_click()`
- [ ] Private methods prefixed with `_`: `_internal_helper()`
- [ ] Class names PascalCase, method/variable names snake_case, constants UPPER_CASE

### 9. Build Workflow
- [ ] Workflow installs from `requirements.txt` — not manually listed packages
- [ ] `users.db` NOT copied into release package
- [ ] `file_version_info.txt` version synced with `version_info.py`
- [ ] New dependencies added to both `requirements.txt` AND `setup_files/cashbook.spec` hiddenimports
- [ ] No `scipy` in hiddenimports (not used in codebase despite being installable)
- [ ] `tkinterdnd2` in hiddenimports (used in `view/import_frame.py` for drag-and-drop)

## Common Pitfalls

1. **Resource paths in EXE**: `os.path.join("resources", "icon.png")` fails in frozen app — must use `get_resource_path()`
2. **`hash()` for colors**: Returns different values every Python process restart — use `hashlib.md5` for deterministic mapping
3. **Canvas without bg**: Defaults to white — visible as white square on dark themes
4. **Unqualified SQL columns**: `ORDER BY type` is ambiguous when views join tables with same column names — use `ORDER BY v.type`
5. **Activity logging to wrong DB**: Passing backup ZIP path or company DB path to audit logger — always use `self.db.users_db`
6. **Missing hiddenimports**: PyInstaller static analysis misses dynamically imported modules — add them explicitly to spec
7. **`users.db` in releases**: Contains credentials — the app auto-creates it on first run, never ship it
