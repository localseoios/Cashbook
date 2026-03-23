# Implementation Plan: Industry Grade Polish

**Branch**: `ui-ux-polish` | **Date**: 2026-03-24 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `specs/001-industry-grade-polish/spec.md`

## Summary

Fix all 65 GitHub issues (#286-#350) to achieve industry-grade application quality. Work is organized into 6 phases by user story priority. Each issue gets an individual commit with `type: description (#issue)` format. Final deliverable is a PR from `ui-ux-polish` to `master`.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: tkinter, ttkbootstrap, SQLite3, Pillow, matplotlib, reportlab
**Storage**: SQLite (per-company .db files, users.db, settings.db)
**Testing**: pytest (existing suite in tests/)
**Target Platform**: Windows exe (PyInstaller), also macOS/Linux
**Project Type**: Desktop application
**Performance Goals**: <200ms UI response, stable memory over 8+ hours
**Constraints**: Must work on 1366x768 screens, SQLite only, no new dependencies
**Scale/Scope**: ~70 view files, 30+ dialog types, 27+ treeviews, 65 issues

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Code Quality | PASS | All fixes follow linting, no bare except, parameterized SQL |
| II. Testing Standards | PASS | Existing test suite preserved; UI fixes are manual-test verified |
| III. UX Consistency | PASS | This is the primary focus of the work |
| IV. Performance | PASS | Issues #304, #308, #309, #313, #317 directly address this |
| V. Cross-Platform | PASS | Issues #297, #299, #301, #302, #310, #314 directly address this |
| VI. Data Integrity | PASS | Issues #295, #305, #306, #340 directly address this |
| VII. Error Handling | PASS | Issues #288, #296, #298, #311 directly address this |
| Windows Desktop Standards | PASS | Issues #293, #303, #336, #338 directly address this |
| Development Workflow | PASS | Individual commits per issue, PR to master |

## Project Structure

### Documentation (this feature)

```text
specs/001-industry-grade-polish/
├── plan.md              # This file
├── spec.md              # Feature specification
├── tasks.md             # Task breakdown
└── checklists/
    └── requirements.md  # Quality checklist
```

### Source Code (files to be modified)

```text
view/                        # Primary modification target (~40 files)
├── company_frame.py         # Largest file - treeview, inline edit, context menu
├── admin_frame.py           # Admin dashboard
├── admin/                   # Admin mixins (company, settings, overview, help)
├── reports_main_frame.py    # Report viewer
├── import_frame.py          # Data import with polling
├── smart_categorization_frame.py
├── improved_transaction_dialog.py
├── split_transaction_frame.py
├── ui_components.py         # Sidebar, shared widgets
├── components/              # Notification, date picker, search
├── charts_frame.py          # Matplotlib charts
├── visualization.py         # Chart rendering
└── [30+ other view files]

model/                       # Minor changes
├── category.py              # FK delete safety
├── client.py                # FK delete safety
└── invoice.py               # FK delete safety

utils/                       # Minor changes
├── global_search.py         # LIMIT clause
└── credential_manager.py    # Already fixed
```

## Complexity Tracking

No constitution violations. All changes are direct fixes to existing code — no new abstractions or architectural changes required.

## Research Summary

No external research needed. All issues are well-defined with specific files, line numbers, and fix directions documented in the GitHub issues. The codebase patterns are established.

Key decisions:
- **Income color**: #006400 (dark green) — already used in company_frame.py
- **Expense color**: #8b0000 (dark red) — already used in company_frame.py
- **Toast severity timeouts**: success=3s, info=4s, warning=6s, error=8s
- **Dialog max size**: 1024x768, minsize 400x300 minimum
- **Empty state**: Centered label "No records to display" in treeview frame
- **Sort indicator**: Unicode arrows (ascending: " ▲", descending: " ▼") appended to column heading text
