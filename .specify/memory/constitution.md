<!--
  Sync Impact Report
  ===================
  Version change: 0.0.0 (unset) → 1.0.0 (initial ratification)
  Added principles:
    - I. Code Quality & Maintainability
    - II. Testing Standards
    - III. User Experience Consistency
    - IV. Performance & Resource Efficiency
    - V. Cross-Platform Resilience
    - VI. Data Integrity & Security
    - VII. Error Handling & Observability
  Added sections:
    - Windows Desktop Standards
    - Development Workflow & Quality Gates
    - Governance
  Templates requiring updates:
    - .specify/templates/plan-template.md — ✅ no update needed (Constitution Check section is generic)
    - .specify/templates/spec-template.md — ✅ no update needed (user stories already support testability)
    - .specify/templates/tasks-template.md — ✅ no update needed (phase structure compatible)
  Follow-up TODOs: none
-->

# Cashbook Constitution

## Core Principles

### I. Code Quality & Maintainability

- All production code MUST pass linting (flake8/ruff) with zero warnings before merge.
- Functions MUST NOT exceed 50 lines. Files MUST NOT exceed 1,000 lines.
  When a file approaches the limit, extract into focused modules or mixins.
- No bare `except:` or `except Exception: pass`. Every catch block MUST
  either log the error or re-raise with context.
- No `print()` or `traceback.print_exc()` in production code. Use the
  `logging` module exclusively.
- String formatting for SQL MUST use parameterized queries (`?` placeholders).
  f-string SQL is a security violation.
- Dead code (unreachable branches, commented-out blocks, unused imports)
  MUST be removed, not commented.
- Every commit message follows `type: description` format
  (feat, fix, perf, refactor, test, docs, chore). No AI watermarks.

### II. Testing Standards

- All bug fixes MUST include a regression test or explicit justification
  for why one is impractical (e.g., tkinter widget interaction).
- Model and utility code MUST have unit tests covering:
  - Happy path
  - Edge cases (empty input, None, boundary values)
  - Error paths (invalid data, missing records)
- Database operations MUST be tested against real SQLite (no mocks for DB).
- Tests MUST run in isolation — no shared mutable state between test cases.
- Test files MUST mirror source structure: `model/foo.py` → `tests/test_foo.py`.
- CI pipeline MUST run `pytest` and block merge on any failure.

### III. User Experience Consistency

- All dialogs MUST bind `<Escape>` to close and handle `WM_DELETE_WINDOW`.
- All dialogs MUST set focus to the first interactive field on open.
- All dialogs MUST return focus to the parent window on close.
- Treeview widgets MUST display an empty-state message when no data exists.
- Success confirmations MUST use non-blocking toast notifications,
  not `messagebox.showinfo()`.
- Error messages shown to users MUST be human-readable. Raw Python
  exceptions MUST NOT appear in any dialog or status bar.
- Income MUST use a single green (`#006400`) and expense a single red
  (`#8b0000`) across all views, charts, and reports.
- No emoji in UI labels or buttons. Use text labels or icon images.
- Treeviews MUST have alternating row colors for readability.
- Button order in dialogs MUST follow Windows platform convention
  (OK/Save on left, Cancel on right).

### IV. Performance & Resource Efficiency

- All SELECT queries that return user-visible rows MUST include a
  `LIMIT` clause (default cap: 50,000 for reports, 10,000 for UI lists).
- Database connections MUST use WAL journal mode and be acquired via
  `get_db_connection()` context manager — never raw `sqlite3.connect()`.
- Background operations MUST use the queue-polling pattern:
  background thread → `queue.Queue` → main thread `after(200, poll)`.
- All `after()` callback IDs MUST be stored and cancelled in the
  widget's `destroy()` method to prevent memory leaks.
- Bulk database writes (>100 rows) MUST use `executemany()` with
  chunked batches of 500.
- Financial calculations MUST use `decimal.Decimal` with
  `ROUND_HALF_UP`, never `float`.

### V. Cross-Platform Resilience

- Primary target is Windows exe (PyInstaller). All code MUST also run
  on macOS and Linux without crashes.
- No `padding=` in `ttk.Frame()` or `ttk.LabelFrame()` constructors.
  Use `pack(padx=, pady=)` or `grid(padx=, pady=)` instead.
- File paths MUST use `os.path.join()` or `pathlib.Path`, never
  hardcoded `/` or `\\` separators.
- Platform-specific calls (e.g., `calc.exe`, `-zoomed`) MUST be
  guarded with `sys.platform` checks.
- Font names MUST come from the SettingsManager font configuration,
  not hardcoded values like `"Consolas"` or `"Helvetica"`.
- `Image.open()` calls MUST be wrapped in try/except with a
  graceful fallback (text label or placeholder).

### VI. Data Integrity & Security

- Passwords MUST be hashed with PBKDF2-HMAC-SHA256 (minimum 100,000
  iterations) with per-user salt. SHA-256 is not acceptable.
- Delete operations that check for related records MUST wrap the
  check-then-delete in a single `BEGIN IMMEDIATE` transaction.
- All user-facing forms with Save/Submit MUST implement double-submit
  protection (disable button during save, re-enable on completion).
- Credential values MUST NOT appear in log output at any level.
- Database migrations MUST be forward-only and idempotent
  (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`).

### VII. Error Handling & Observability

- All exceptions in background threads MUST be caught, logged, and
  surfaced to the user via the result queue — never silently swallowed.
- `logger.exception()` MUST be used instead of `logger.error(str(e))`
  to preserve stack traces.
- Every model method that hits the database MUST log at DEBUG level
  on entry and on error.
- Silent `except: pass` blocks are prohibited. If an exception is
  intentionally ignored, it MUST include a comment explaining why
  and a `logger.debug()` call.

## Windows Desktop Standards

- Dialog geometry MUST NOT exceed 1024x768. Dialogs larger than
  800x600 MUST set `minsize()` to prevent unusable shrinking.
- All resizable dialogs MUST call `minsize()` with sensible minimums.
- Dialogs that display tabular data MUST be resizable (not
  `resizable(False, False)`).
- Context menus MUST use `tk_popup()`, not `menu.post()`, for
  proper dismiss-on-click-away behavior.
- Context menus MUST be clamped to screen bounds before display.
- Treeview columns MUST set `minwidth` and at least one column
  MUST have `stretch=True` to fill available width.

## Development Workflow & Quality Gates

- **Branch strategy**: `master` is the release branch. All feature
  work happens on topic branches and merges via PR.
- **PR requirements**: Every PR MUST have a description summarizing
  changes and a test plan. PRs MUST reference GitHub issue numbers.
- **Commit discipline**: One logical change per commit. Each commit
  MUST leave the application in a runnable state.
- **Code review**: All PRs MUST be reviewed before merge. Review
  MUST verify constitution compliance for touched files.
- **CHANGELOG**: Every user-visible change MUST be recorded in
  CHANGELOG.md before tagging a release.
- **Tagging**: Release tags follow `vMAJOR.MINOR.PATCH` semver.
  Tags trigger the exe build workflow.

## Governance

- This constitution supersedes all ad-hoc practices. When a
  constitution rule conflicts with convenience, the rule wins.
- Amendments require: (1) a GitHub issue describing the change,
  (2) update to this file, (3) version bump per semver rules below.
- Version policy:
  - MAJOR: Principle removed or fundamentally redefined.
  - MINOR: New principle added or existing principle materially expanded.
  - PATCH: Wording clarification, typo fix, non-semantic refinement.
- Every PR review MUST include a constitution compliance check for
  the files touched. Non-compliance MUST be flagged as a blocker.
- Use `CLAUDE.md` for runtime development guidance that supplements
  but does not override this constitution.

**Version**: 1.0.0 | **Ratified**: 2026-03-24 | **Last Amended**: 2026-03-24
