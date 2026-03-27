# Tasks: Industry-Grade Help & Support System

**Input**: Design documents from `specs/002-help-support-system/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md
**Branch**: `002-help-support-system` → PR to `master`

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1-US8)
- Each task = one commit with `type: description`

---

## Phase 1: Setup

**Purpose**: Prepare the new help system module structure

- [x] T001 Create help search module skeleton in utils/help_search.py
- [x] T002 [P] Create FAQ module skeleton in utils/help_faq.py
- [x] T003 [P] Create getting started module skeleton in utils/help_getting_started.py

**Checkpoint**: Three new empty modules exist and import without errors

---

## Phase 2: Foundational (Help Content Data Structures)

**Purpose**: Define the data structures and content repository that ALL user stories depend on

- [x] T004 Refactor help content data structures in utils/help_content.py — define HelpArticle, HelpCategory, FAQEntry dictionaries with id, title, category, content, keywords, related, context_id fields
- [x] T005 Define help category registry with ordered categories (Getting Started, Transactions, Accounts, Categories, Reports, Import/Export, Invoices, Budgets, Bank Reconciliation, Multi-Currency, Email, Cloud Sharing, Settings, Admin) in utils/help_content.py

**Checkpoint**: Help content data structures defined, importable, and used by subsequent phases

---

## Phase 3: User Story 1 — Searchable Help Center (Priority: P1)

**Goal**: Users can open a searchable help center from any screen via F1 or Help button, find articles instantly, and navigate by table of contents.

**Independent Test**: Press F1 from any screen → help center opens with search bar, TOC, and context-relevant article displayed.

### Implementation for User Story 1

- [x] T006 [US1] Implement search engine in utils/help_search.py — index articles by title, content, keywords; return ranked results with term highlighting; case-insensitive substring matching
- [x] T007 [US1] Build help center window in utils/help_dialogs.py — two-panel layout with left TreeView TOC, right scrollable Text content area, top search bar; singleton pattern; resizable with minsize(800, 600)
- [x] T008 [US1] Add rich text formatting to help center content panel in utils/help_dialogs.py — define Text widget tags for heading1, heading2, bold, italic, bullet, tip, shortcut, link; render article content with proper formatting
- [x] T009 [US1] Add real-time search filtering to help center in utils/help_dialogs.py — search bar filters TOC and shows result list as user types; highlight matching terms in results; click result navigates to article
- [x] T010 [US1] Add cross-reference link support in utils/help_dialogs.py — clickable links within article content navigate to referenced articles; tag_bind on link tags
- [x] T011 [US1] Add context-aware opening to help center in utils/help_dialogs.py — accept context_id parameter; open to matching article; integrate with F1 binding pattern
- [x] T012 [US1] Wire F1 key binding in view/company_frame.py to open new help center with context="transactions"
- [x] T013 [US1] Add session-persistent window size/position to help center in utils/help_dialogs.py — remember last geometry within app session

**Checkpoint**: Help center opens via F1, search works, TOC navigation works, context-aware opening works

---

## Phase 4: User Story 2 — Complete Feature Documentation (Priority: P1)

**Goal**: Every feature area and dialog has complete, plain-language help documentation.

**Independent Test**: Navigate to every major feature area, press F1, verify complete documentation exists.

### Implementation for User Story 2

- [x] T014 [P] [US2] Write help content for Dashboard and Transactions in utils/help_content.py — overview, step-by-step instructions, tips, related shortcuts, cross-references
- [x] T015 [P] [US2] Write help content for Accounts and Categories in utils/help_content.py
- [x] T016 [P] [US2] Write help content for Reports (Income Statement, Balance Sheet, Cash Flow, Period Comparisons) in utils/help_content.py
- [x] T017 [P] [US2] Write help content for Import/Export and Cloud Sharing in utils/help_content.py
- [x] T018 [P] [US2] Write help content for Invoices and Budgets in utils/help_content.py
- [x] T019 [P] [US2] Write help content for Bank Reconciliation and Multi-Currency in utils/help_content.py
- [x] T020 [P] [US2] Write help content for Email and Settings in utils/help_content.py
- [x] T021 [P] [US2] Write help content for Admin features (User Management, Company Setup, Data Backup) in utils/help_content.py
- [x] T022 [US2] Write dialog-specific help content for all dialogs (transaction entry, split transaction, category management, client management, budget entry, email settings, invoice entry, application settings) in utils/help_content.py
- [x] T023 [US2] Add F1 context help bindings to all dialogs — view/improved_transaction_dialog.py, view/split_transaction_frame.py, view/simple_split_dialog.py, view/category_management_frame.py, view/client_management_frame.py, view/budget_management_frame.py, view/email_settings_frame.py, view/invoice_entry_frame.py, view/application_settings_frame.py, view/invoice_email_dialog.py, view/components/advanced_search_dialog.py

**Checkpoint**: F1 from any screen/dialog shows relevant, complete documentation

---

## Phase 5: User Story 3 — Interactive Guided Tours (Priority: P2)

**Goal**: First-time users get an app-wide tour; any user can take feature-specific mini-tours.

**Independent Test**: Start app fresh → accept tour → complete all steps without confusion. Access feature tours from Help menu.

### Implementation for User Story 3

- [x] T024 [US3] Enhance existing guided tour in utils/help_tour.py — improve step descriptions, add robust widget detection with graceful fallback for missing widgets, improve visual highlighting
- [x] T025 [P] [US3] Create Transactions mini-tour (5-8 steps) in utils/help_tour.py — covers adding, editing, deleting, filtering, searching transactions
- [x] T026 [P] [US3] Create Reports mini-tour (5-8 steps) in utils/help_tour.py — covers generating, viewing, exporting reports
- [x] T027 [P] [US3] Create Import/Export mini-tour (5-8 steps) in utils/help_tour.py — covers CSV/QIF import, export options
- [x] T028 [P] [US3] Create Invoices mini-tour (5-8 steps) in utils/help_tour.py — covers creating, sending, tracking invoices
- [x] T029 [P] [US3] Create Settings mini-tour (5-8 steps) in utils/help_tour.py — covers app settings, email config, preferences

**Checkpoint**: General tour and all 5 mini-tours complete without errors

---

## Phase 6: User Story 4 — Contextual Tooltips & Inline Help (Priority: P2)

**Goal**: Every interactive element has a tooltip; complex fields have inline help; errors include guidance.

**Independent Test**: Hover over any button/field → tooltip appears. Complex form fields show help text. Errors include "Learn more" context.

### Implementation for User Story 4

- [x] T030 [US4] Add comprehensive tooltips to main toolbar buttons in view/company_frame.py — include keyboard shortcuts in tooltip text (e.g., "Add Transaction (Ctrl+A)")
- [x] T031 [P] [US4] Add tooltips to all form fields in view/improved_transaction_dialog.py, view/budget_management_frame.py, view/invoice_entry_frame.py
- [x] T032 [P] [US4] Add tooltips to all form fields in view/email_settings_frame.py, view/application_settings_frame.py, view/multi_currency_transaction_frame.py
- [x] T033 [P] [US4] Add tooltips to toolbar buttons and interactive elements in view/import_frame.py, view/invoice_dashboard_frame.py, view/bank_reconciliation_frame.py
- [x] T034 [P] [US4] Add tooltips to interactive elements in view/chart_of_accounts_frame.py, view/simple_rules_frame.py, view/transaction_rules_frame.py, view/currency_management_frame.py
- [x] T035 [US4] Add inline help text below complex form fields — account type selector, GST settings, currency conversion fields, reconciliation options in relevant view files
- [x] T036 [US4] Add contextual guidance to error messages — update error dialogs across view files to include help text or "Learn more" link that opens help center to relevant article

**Checkpoint**: Every button/field has tooltip. Complex fields have inline help. Error messages include guidance.

---

## Phase 7: User Story 5 — Keyboard Shortcuts Reference (Priority: P2)

**Goal**: Searchable, categorized keyboard shortcuts panel accessible via Ctrl+/ or Help menu.

**Independent Test**: Press Ctrl+/ → shortcuts panel opens with search, all shortcuts listed by category.

### Implementation for User Story 5

- [x] T037 [US5] Rebuild keyboard shortcuts panel in utils/help_dialogs.py — searchable/filterable list with categories (General, Navigation, Transactions, Reports, Dialogs); real-time search filter; show key combo, description, and context
- [x] T038 [US5] Update keyboard shortcuts data in utils/help_content.py — add all missing shortcuts, add context field (where shortcut is active), verify completeness against actual bindings
- [x] T039 [US5] Add Ctrl+/ global binding for shortcuts panel in view/company_frame.py

**Checkpoint**: Ctrl+/ opens searchable shortcuts panel, all shortcuts listed and accurate

---

## Phase 8: User Story 6 — Quick Start Guide (Priority: P3)

**Goal**: New users can follow a written getting-started guide to set up their first company, accounts, and transaction.

**Independent Test**: Follow getting started guide from scratch → successfully set up company with accounts and first transaction.

### Implementation for User Story 6

- [x] T040 [US6] Write getting started guide content in utils/help_getting_started.py — step-by-step: create company, set up accounts, add categories, enter first transaction, generate first report; plain language for absolute beginners
- [x] T041 [US6] Integrate getting started guide into help center TOC in utils/help_content.py — add as first category, link from help center home view

**Checkpoint**: "Getting Started" accessible from help center, content is complete and beginner-friendly

---

## Phase 9: User Story 7 — FAQ & Troubleshooting (Priority: P3)

**Goal**: Users can find answers to common questions and troubleshoot known issues.

**Independent Test**: Open FAQ → find "why doesn't my CSV import work" → get actionable troubleshooting steps.

### Implementation for User Story 7

- [x] T042 [US7] Write FAQ content in utils/help_faq.py — 25+ questions organized by topic (Getting Started, Transactions, Reports, Import/Export, Invoicing, Reconciliation, Settings); expandable Q&A format
- [x] T043 [US7] Write troubleshooting guides in utils/help_faq.py — 10+ diagnostic flows: CSV import failures, reconciliation mismatches, report discrepancies, login issues, backup/restore, email configuration, chart display, performance, currency formatting, print/export
- [x] T044 [US7] Build FAQ display in help center in utils/help_dialogs.py — expandable/collapsible questions using Text widget tags; click question to expand answer; topic grouping headers
- [x] T045 [US7] Integrate FAQ and troubleshooting into help center TOC in utils/help_content.py

**Checkpoint**: FAQ section shows 25+ organized questions, troubleshooting covers 10+ issue categories

---

## Phase 10: User Story 8 — About & System Information (Priority: P3)

**Goal**: Users can view version info and copy system diagnostics for support.

**Independent Test**: Open About → see version/build info → click "Copy System Info" → clipboard has diagnostic data.

### Implementation for User Story 8

- [x] T046 [US8] Enhance About dialog in utils/help_menu.py — clean layout showing app name, version, build date, system info; add "Copy System Info" button that copies version, OS, Python version, database path, log location to clipboard
- [x] T047 [US8] Add diagnostic information access in utils/help_menu.py — show database version, settings path, log file location, recent error count; accessible from About dialog or help menu

**Checkpoint**: About dialog shows accurate info, "Copy System Info" copies to clipboard

---

## Phase 11: Help Menu & Admin Integration

**Purpose**: Update help menu and admin panel to use all new help features

- [x] T048 Update help menu in utils/help_menu.py — add items: Help Center, Getting Started, FAQ, Troubleshooting, Feature Tours submenu (Transactions, Reports, Import/Export, Invoices, Settings), Keyboard Shortcuts, About
- [x] T049 Update admin help_mixin.py in view/admin/help_mixin.py — replace placeholder buttons with working implementations: User Guide → opens help center, Admin Guide → opens help center admin section, FAQ → opens FAQ in help center, Contact Support/Report Bug/Request Feature → show informational dialog with guidance
- [x] T050 Update help_system.py re-exports in utils/help_system.py — export new modules (help_search, help_faq, help_getting_started)

**Checkpoint**: Help menu fully functional, admin panel help section working

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: UI/UX consistency, testing, and release preparation

- [x] T051 UI/UX polish pass on help center in utils/help_dialogs.py — consistent fonts from SettingsManager, colors matching app theme, proper spacing, no emoji in labels, Escape to close, focus management on all help windows
- [x] T052 [P] Write help content completeness test in tests/test_help_content.py — verify every feature area has content, every dialog has content, all cross-references are valid
- [x] T053 [P] Write help search test in tests/test_help_search.py — verify search returns relevant results, handles empty queries, handles no-match queries
- [x] T054 [P] Write FAQ structure test in tests/test_help_faq.py — verify all topics have entries, all entries have question and answer, troubleshooting guides have steps
- [x] T055 Update CHANGELOG.md with help system improvements
- [x] T056 Create PR from 002-help-support-system to master

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1
- **Phase 3 (US1 — Help Center)**: Depends on Phase 2 — builds the window that all content displays in
- **Phase 4 (US2 — Documentation)**: Depends on Phase 3 — needs help center to display content
- **Phase 5 (US3 — Tours)**: Depends on Phase 2 only — tours are independent of help center
- **Phase 6 (US4 — Tooltips)**: Depends on Phase 2 only — tooltips are independent of help center
- **Phase 7 (US5 — Shortcuts)**: Depends on Phase 2 only — shortcuts panel is independent
- **Phase 8 (US6 — Getting Started)**: Depends on Phase 3 — displays in help center
- **Phase 9 (US7 — FAQ)**: Depends on Phase 3 — displays in help center
- **Phase 10 (US8 — About)**: No dependencies on other stories
- **Phase 11 (Menu & Admin)**: Depends on Phases 3-10 — wires everything together
- **Phase 12 (Polish)**: Depends on ALL prior phases

### User Story Dependencies

- **US1 (Help Center)**: Foundation — blocks US2, US6, US7
- **US2 (Documentation)**: Depends on US1
- **US3 (Tours)**: Independent after Phase 2
- **US4 (Tooltips)**: Independent after Phase 2
- **US5 (Shortcuts)**: Independent after Phase 2
- **US6 (Getting Started)**: Depends on US1
- **US7 (FAQ)**: Depends on US1
- **US8 (About)**: Fully independent

### Parallel Opportunities

- **After Phase 2**: US3, US4, US5, US8 can all start in parallel
- **After Phase 3**: US2, US6, US7 can start in parallel
- **Within Phase 4**: T014-T021 (content writing) are all parallel
- **Within Phase 5**: T025-T029 (mini-tours) are all parallel
- **Within Phase 6**: T031-T034 (tooltip tasks) are all parallel
- **Within Phase 12**: T052-T054 (test tasks) are all parallel

---

## Parallel Example: User Story 2 (Documentation Content)

```bash
# All content writing tasks can run in parallel (different feature areas):
Task T014: "Write help content for Dashboard and Transactions"
Task T015: "Write help content for Accounts and Categories"
Task T016: "Write help content for Reports"
Task T017: "Write help content for Import/Export and Cloud Sharing"
Task T018: "Write help content for Invoices and Budgets"
Task T019: "Write help content for Bank Reconciliation and Multi-Currency"
Task T020: "Write help content for Email and Settings"
Task T021: "Write help content for Admin features"
```

---

## Implementation Strategy

### MVP First (US1 Only)

1. Complete Phase 1: Setup (3 tasks)
2. Complete Phase 2: Foundational (2 tasks)
3. Complete Phase 3: User Story 1 — Searchable Help Center (8 tasks)
4. **STOP and VALIDATE**: Help center opens, search works, TOC works
5. This alone provides massive value over current help system

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. US1 (Help Center) → Searchable window with basic content → MVP
3. US2 (Documentation) → Complete content for all features
4. US3 + US4 + US5 (Tours, Tooltips, Shortcuts) → Enhanced discoverability (parallel)
5. US6 + US7 (Getting Started, FAQ) → Self-service support
6. US8 (About) → Diagnostics and system info
7. Menu + Admin integration → Everything wired together
8. Polish + Tests + PR → Ship

### Execution Order (Sequential)

1. Phase 1: T001-T003 (setup) — 3 tasks
2. Phase 2: T004-T005 (foundational) — 2 tasks
3. Phase 3: T006-T013 (help center) — 8 tasks
4. Phase 4: T014-T023 (documentation) — 10 tasks
5. Phase 5: T024-T029 (tours) — 6 tasks
6. Phase 6: T030-T036 (tooltips) — 7 tasks
7. Phase 7: T037-T039 (shortcuts) — 3 tasks
8. Phase 8: T040-T041 (getting started) — 2 tasks
9. Phase 9: T042-T045 (FAQ) — 4 tasks
10. Phase 10: T046-T047 (about) — 2 tasks
11. Phase 11: T048-T050 (menu & admin) — 3 tasks
12. Phase 12: T051-T056 (polish & ship) — 6 tasks

**Total**: 56 tasks across 12 phases covering 8 user stories

---

## Notes

- Every commit: `type: description` — no AI watermarks
- Each task = one commit with clear description
- Test after each phase checkpoint manually
- Constitution compliance: no emoji, Escape binding, focus management, no bare except, logging only
- Help content is in-memory Python data — no database, no file I/O at runtime
