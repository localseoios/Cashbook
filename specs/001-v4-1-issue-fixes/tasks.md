# Tasks: v4.1.0 Issue Fixes

**Input**: Design documents from `/specs/001-v4-1-issue-fixes/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md

**Organization**: Tasks are grouped by user story mapped to implementation phases from plan.md. All 10 issues across 7 phases, 9 user stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Exact file paths included in descriptions

---

## Phase 1: Setup

**Purpose**: Branch setup and schema migration groundwork

- [x] T001 Verify branch `001-v4-1-issue-fixes` is checked out and clean
- [x] T002 Add `user_companies` table creation to model/database.py schema init (CREATE TABLE IF NOT EXISTS)
- [x] T003 Add `created_by` column to companies table in model/database.py (ALTER TABLE wrapped in try/except)

**Checkpoint**: Schema migration code ready for use by user story phases

---

## Phase 2: Critical Bug Fixes — US1: Financial Reports (Priority: P1)

**Goal**: GST Return Report works correctly on all platforms
**Independent Test**: Generate GST Return Report on Windows EXE — all 3 sections render without errors

### Implementation

- [x] T004 [US1] Qualify all column references with `v.` alias in model/gst_report.py ORDER BY and GROUP BY clauses (lines ~143, ~200-201)
- [x] T005 [US1] Audit remaining SQL in model/gst_report.py for any unqualified ambiguous columns
- [x] T006 [US1] Add regression test tests/test_gst_report.py — verify report generates with GST transactions, empty state, and date range filter

**Checkpoint**: GST report generates without SQL ambiguity errors (SC-001)

---

## Phase 3: Critical Bug Fixes — US2: Reliable Backup and Restore (Priority: P1)

**Goal**: Backup creates valid ZIP, restore recovers all data, errors are specific
**Independent Test**: Create backup → delete company → restore → verify data intact

### Implementation

- [x] T007 [US2] Implement `perform_backup()` in view/admin/backup_mixin.py — create timestamped ZIP with all .db files and backup_metadata.json
- [x] T008 [US2] Implement `restore_from_backup()` in view/admin/backup_mixin.py — validate ZIP, verify integrity hash, extract files, prompt restart
- [x] T009 [US2] Add disk space check before backup in view/admin/backup_mixin.py
- [x] T010 [US2] Add database lock handling — close connections before file copy in view/admin/backup_mixin.py
- [x] T011 [US2] Replace generic error messages with specific failure reasons in view/admin/backup_mixin.py
- [x] T012 [US2] Integrate `log_backup_activity()` calls in view/admin/backup_mixin.py
- [x] T013 [US2] Fix backup history TreeView to correctly locate and display backup files in view/admin/backup_mixin.py
- [x] T014 [US2] Add regression test tests/test_backup_restore.py — backup creation, restore round-trip, error scenarios

**Checkpoint**: Backup/restore fully functional with clear error messages (SC-002, SC-003)

---

## Phase 4: Data Integrity — US3: Company Access Control (Priority: P1)

**Goal**: Client users only see assigned companies, admin sees all
**Independent Test**: Create 2 client users with different company assignments, verify isolation

### Implementation

- [x] T015 [US3] Add permission methods to model/user.py — assign_company(), remove_company(), get_user_companies(), get_permission_level()
- [x] T016 [US3] Add `get_companies_for_user(user_id)` method to model/company_registry.py filtering by user_companies table
- [x] T017 [US3] Update view/client_frame.py to filter company list by logged-in user's assignments
- [x] T018 [US3] Add company assignment section to user edit in view/admin/user_mixin.py
- [x] T019 [US3] Create CompanyAssignmentDialog in view/admin/dialogs.py with owner/editor/viewer selection
- [x] T020 [US3] Update main.py to pass user_id to company registry queries
- [x] T021 [US3] Auto-assign new companies to creator as Owner in model/company_registry.py
- [x] T022 [US3] Add empty state message "No companies assigned" for client users with zero assignments in view/client_frame.py
- [x] T023 [US3] Add tests tests/test_user_permissions.py — assignment CRUD, permission filtering, admin bypass, cascade on company delete

**Checkpoint**: Client users see only assigned companies, admin sees all (SC-005)

---

## Phase 5: Data Integrity — US4: Company Data Portability (Priority: P1)

**Goal**: Export/import round-trip preserves 100% of records across all tables
**Independent Test**: Export company with data in all 22+ tables, import on fresh system, compare row counts

### Implementation

- [x] T024 [US4] Audit utils/company_export_import.py against all 22+ tables in company database schema
- [x] T025 [US4] Add any missing tables to export logic in utils/company_export_import.py
- [x] T026 [US4] Add SHA256 integrity hash to export metadata in utils/company_export_import.py
- [x] T027 [US4] Add integrity validation on import before writing data in utils/company_export_import.py
- [x] T028 [US4] Fix or remove `export_selected_company()` dead code in utils/company_export_import.py
- [x] T029 [US4] Add round-trip test tests/test_export_import.py — export all tables, import, compare record counts and data

**Checkpoint**: Export/import preserves 100% of data with integrity verification (SC-004)

---

## Phase 6: Feature Consolidation — US8: Clean Backup/Export Structure (Priority: P2)

**Goal**: Remove duplicate backup/export features, clear distinct actions only
**Independent Test**: Verify company cards have one Export action, no duplicate Backup buttons

### Implementation

- [x] T030 [US8] Remove "Export Database" button from company cards in view/admin/company_mixin.py
- [x] T031 [US8] Remove or refactor `export_database_for_debugging()` in view/admin/company_mixin.py
- [x] T032 [US8] Remove per-company "Backup" action from company cards in view/admin/company_mixin.py (keep system-wide backup only)
- [x] T033 [US8] Update company card to show: Edit, Export (.cbx), Delete only in view/admin/company_mixin.py
- [x] T034 [US8] Update context menus to match consolidated actions in view/admin/company_mixin.py

**Checkpoint**: No duplicate backup/export buttons, clear feature separation (FR-014, FR-015)

---

## Phase 7: Emoji Replacement — US6: Consistent Visual Language (Priority: P2)

**Goal**: Zero emoji characters in UI, replaced with PNG icons or text labels
**Independent Test**: Open each major view, verify no Unicode emoji visible

### Implementation

- [x] T035 [P] [US6] Remove all emoji from GUIDED_TOUR steps in utils/help_content.py
- [x] T036 [P] [US6] Replace emoji in menu labels with text in utils/help_menu.py
- [x] T037 [P] [US6] Remove emoji from dialog titles in utils/help_dialogs.py
- [x] T038 [P] [US6] Remove emoji from tour UI in utils/help_tour.py
- [x] T039 [P] [US6] Replace unicode text icons with PNG loading in utils/admin_icons.py
- [x] T040 [P] [US6] Replace warning emoji with text labels in view/company_frame.py
- [x] T041 [P] [US6] Replace status emoji with colored labels in view/invoice_dashboard_frame.py
- [x] T042 [P] [US6] Replace checkmark/X emoji with text in view/trial_balance_frame.py
- [x] T043 [P] [US6] Replace checkmark/X emoji with text in view/bank_reconciliation_frame.py
- [x] T044 [P] [US6] Replace status emoji in view/journal_entry_list_frame.py
- [x] T045 [P] [US6] Replace warning emoji in utils/error_handling.py

**Checkpoint**: Zero emoji characters across all UI screens (SC-006)

---

## Phase 8: Help Section — US7: Bug Reporting from Application (Priority: P2)

**Goal**: Functional bug reporting via pre-filled GitHub Issue URL
**Independent Test**: Click Report Bug, fill form, verify browser opens with correct GitHub Issue URL

### Implementation

- [x] T046 [US7] Redesign view/admin/help_mixin.py — "Report Bug" form with title, description, steps to reproduce fields
- [x] T047 [US7] Add auto-filled system info (version, OS, Python) to bug report form in view/admin/help_mixin.py
- [x] T048 [US7] Build GitHub Issue URL and open via `webbrowser.open()` on submit in view/admin/help_mixin.py
- [x] T049 [US7] Add "Request Feature" type selector merged into same form in view/admin/help_mixin.py
- [x] T050 [US7] Remove or replace "Contact Support" with repo URL link in view/admin/help_mixin.py

**Checkpoint**: Bug report opens pre-filled GitHub Issue in browser (SC-007)

---

## Phase 9: Admin UI/UX — US5: Professional Admin Dashboard (Priority: P2)

**Goal**: Modern, clean admin and client dashboards with visual hierarchy
**Independent Test**: Load admin dashboard, verify statistics cards with icons, company cards styled consistently

### Implementation

- [x] T051 [US5] Redesign statistics cards with icons, colors, and spacing in view/admin/overview_mixin.py
- [x] T052 [US5] Add system health indicators (backup age, user count, company count) to view/admin/overview_mixin.py
- [x] T053 [US5] Improve company card layout with last accessed date and consistent action buttons in view/admin/company_mixin.py
- [x] T054 [US5] Audit and fix spacing, alignment, font hierarchy across admin tabs in view/admin_frame.py
- [x] T055 [US5] Fix inconsistencies in view/admin/settings_mixin.py
- [x] T056 [US5] Polish client company listing layout in view/client_frame.py
- [x] T057 [US5] Ensure responsive behavior on window resize in view/admin_frame.py

**Checkpoint**: Admin dashboard loads with professional visual design (SC-008)

---

## Phase 10: Test Infrastructure — US9: Reliable Test Suite (Priority: P3)

**Goal**: Clean test runs, proper markers, expanded coverage
**Independent Test**: Run `pytest`, verify zero artifacts in project root, markers work

### Implementation

- [x] T058 [US9] Add session-scoped fixture to tests/conftest.py for .db-wal and .db-shm artifact cleanup
- [x] T059 [US9] Apply `@pytest.mark.unit` and `@pytest.mark.integration` markers to all existing test files
- [x] T060 [P] [US9] Add tests/test_journal_entry.py for journal entry model
- [x] T061 [P] [US9] Add tests/test_budget_management.py for budget model
- [x] T062 [P] [US9] Add tests/test_split_transaction.py for split transaction model
- [x] T063 [US9] Update .gitignore with `tests/*.db*` pattern
- [x] T064 [US9] Verify model layer test coverage reaches 60%+ target

**Checkpoint**: `pytest` runs clean with zero artifacts, markers functional (SC-009, SC-010)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (US1 — GST Fix)**: Depends on Phase 1 — can run in parallel with Phase 3
- **Phase 3 (US2 — Backup)**: Depends on Phase 1 — can run in parallel with Phase 2
- **Phase 4 (US3 — Permissions)**: Depends on Phase 1 (schema) — can run in parallel with Phase 5
- **Phase 5 (US4 — Export/Import)**: Depends on Phase 1 — can run in parallel with Phase 4
- **Phase 6 (US8 — Consolidation)**: Depends on Phase 3 (backup rewrite) and Phase 5 (export fix)
- **Phase 7 (US6 — Emoji)**: No story dependencies — can start after Phase 1
- **Phase 8 (US7 — Bug Reporting)**: No story dependencies — can start after Phase 1
- **Phase 9 (US5 — Dashboard)**: Depends on Phase 6 (consolidated actions for company cards)
- **Phase 10 (US9 — Tests)**: Depends on all other phases (tests cover completed features)

### Within Each User Story

- Schema/model changes before view changes
- Core implementation before integration
- Tests after implementation (regression tests)
- Commit after each task or logical group

### Parallel Opportunities

**Independent phases (can run simultaneously):**
- Phase 2 (GST) + Phase 3 (Backup) + Phase 4 (Permissions) + Phase 5 (Export)
- Phase 7 (Emoji) can run in parallel with any phase
- Phase 8 (Bug Reporting) can run in parallel with any phase
- All [P] tasks within Phase 7 (Emoji) are fully parallel (different files)
- All [P] tasks within Phase 10 (new test files) are fully parallel

---

## Parallel Example: Phase 7 (Emoji Replacement)

```bash
# All emoji tasks target different files — launch in parallel:
Task T035: "Remove emoji from utils/help_content.py"
Task T036: "Replace emoji in utils/help_menu.py"
Task T037: "Remove emoji from utils/help_dialogs.py"
Task T038: "Remove emoji from utils/help_tour.py"
Task T039: "Replace icons in utils/admin_icons.py"
Task T040: "Replace emoji in view/company_frame.py"
Task T041: "Replace emoji in view/invoice_dashboard_frame.py"
Task T042: "Replace emoji in view/trial_balance_frame.py"
Task T043: "Replace emoji in view/bank_reconciliation_frame.py"
Task T044: "Replace emoji in view/journal_entry_list_frame.py"
Task T045: "Replace emoji in utils/error_handling.py"
```

---

## Implementation Strategy

### MVP First (P1 Critical Fixes)

1. Complete Phase 1: Setup (schema migration)
2. Complete Phase 2: US1 — GST Report Fix
3. Complete Phase 3: US2 — Backup/Restore
4. **STOP and VALIDATE**: Both P0-critical issues resolved
5. Complete Phase 4: US3 — Company Permissions
6. Complete Phase 5: US4 — Export/Import
7. **STOP and VALIDATE**: All P1 data integrity issues resolved

### Incremental Delivery

1. Setup → GST Fix → Backup Rewrite → **Milestone: Critical bugs fixed**
2. Permissions → Export/Import → **Milestone: Data integrity complete**
3. Consolidation → Emoji → Bug Reporting → **Milestone: Feature cleanup done**
4. Dashboard UI → Tests → **Milestone: v4.1.0 release ready**

---

## Summary

| Phase | Story | Tasks | Priority | Issue(s) |
|-------|-------|-------|----------|----------|
| 1 | Setup | T001-T003 | — | Schema groundwork |
| 2 | US1 | T004-T006 | P1 | ISSUE-001 |
| 3 | US2 | T007-T014 | P1 | ISSUE-002 |
| 4 | US3 | T015-T023 | P1 | ISSUE-004 |
| 5 | US4 | T024-T029 | P1 | ISSUE-008 |
| 6 | US8 | T030-T034 | P2 | ISSUE-009 |
| 7 | US6 | T035-T045 | P2 | ISSUE-005 |
| 8 | US7 | T046-T050 | P2 | ISSUE-006 |
| 9 | US5 | T051-T057 | P2 | ISSUE-003, ISSUE-007 |
| 10 | US9 | T058-T064 | P3 | ISSUE-010 |

**Total**: 64 tasks across 10 phases covering all 10 issues and 9 user stories
