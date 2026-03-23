# Tasks: Industry Grade Polish

**Input**: Design documents from `specs/001-industry-grade-polish/`
**Prerequisites**: plan.md (required), spec.md (required)
**Branch**: `ui-ux-polish` → PR to `master`

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1-US6)
- Each task = one commit with `type: description (#issue)`

---

## Phase 1: Crash-Free Dialog Interaction (P1) — US1

**Goal**: Zero crashes from dialog open/close/dismiss across all dialog types
**Independent Test**: Open and close every dialog via Escape, X, and keyboard

- [ ] T001 [US1] Bind Escape key to close on all dialogs (#286)
  Files: view/improved_transaction_dialog.py, view/split_transaction_frame.py, view/components/processing_dialog.py, view/simple_split_dialog.py, view/categorization_suggestion_dialog.py, view/category_management_frame.py, view/client_management_frame.py, view/budget_management_frame.py, view/invoice_email_dialog.py, view/components/advanced_search_dialog.py, view/journal_entry_frame.py, view/bank_reconciliation_frame.py, view/share_frame.py, view/simple_rules_frame.py, view/transaction_rules_frame.py, view/email_history_frame.py, view/invoice_dashboard_frame.py, view/company_frame.py

- [ ] T002 [US1] Set focus to first interactive field on dialog open (#287)
  Files: same dialog files as T001 — add .focus_set() on first Entry/Combobox

- [ ] T003 [US1] Replace all traceback.print_exc() with logger calls (#288)
  Files: grep all .py files for traceback.print_exc()

- [ ] T004 [US1] Handle WM_DELETE_WINDOW on all Toplevel dialogs (#291)
  Files: same dialog files as T001 — add protocol("WM_DELETE_WINDOW", on_close)

- [ ] T005 [P] [US1] Wrap Image.open() with try/except fallback (#311)
  Files: view/admin_frame.py, view/company_frame.py, view/invoice_template_frame.py, view/login_frame.py

- [ ] T006 [US1] Return focus to parent window on dialog close (#347)
  Files: same dialog files — add self.master.focus_set() before destroy()

**Checkpoint**: All dialogs open, interact, and close without errors

---

## Phase 2: Error-Proof Data Entry (P1) — US2

**Goal**: No duplicate submissions, friendly errors, atomic deletes, unsaved protection

- [ ] T007 [US2] Add double-submit protection to all Save buttons (#295)
  Files: view/improved_transaction_dialog.py, view/category_management_frame.py, view/client_management_frame.py, view/budget_management_frame.py, view/invoice_entry_frame.py, view/simple_rules_frame.py, view/email_settings_frame.py, view/application_settings_frame.py

- [ ] T008 [US2] Replace raw exceptions in error dialogs with friendly messages (#296)
  Files: view/charts_frame.py, view/transaction_rules_frame.py, view/email_settings_frame.py, view/invoice_entry_frame.py, view/improved_transaction_dialog.py, +20 more

- [ ] T009 [P] [US2] Replace bare except:pass with logged exceptions (#298)
  Files: grep for "except:" across all .py files

- [ ] T010 [P] [US2] Add input validation on numeric fields (#300)
  Files: view/improved_transaction_dialog.py, view/budget_management_frame.py, view/invoice_entry_frame.py, view/multi_currency_transaction_frame.py

- [ ] T011 [US2] Wrap delete operations in atomic transactions (#305)
  Files: model/category.py, model/client.py, model/invoice.py

- [ ] T012 [US2] Add unsaved changes prompt on window close (#306)
  Files: main.py, view/improved_transaction_dialog.py

- [ ] T013 [P] [US2] Add delete confirmation in split dialog (#340)
  Files: view/split_transaction_frame.py

- [ ] T014 [P] [US2] Protect read-only fields from editing (#344)
  Files: view/invoice_entry_frame.py, view/invoice_payment_frame.py

**Checkpoint**: All forms validate, protect against double-submit, and prompt on unsaved close

---

## Phase 3: Polished Visual Consistency (P2) — US3

**Goal**: Uniform colors, fonts, buttons, row striping across all views

- [ ] T015 [US3] Add alternating row colors to all treeviews (#320)
  Files: all 26 files with ttk.Treeview (see issue #320 for full list)

- [ ] T016 [P] [US3] Unify income/expense colors to #006400/#8b0000 (#332)
  Files: view/charts_frame.py, view/visualization.py, view/bank_reconciliation_frame.py, view/budget_management_frame.py

- [ ] T017 [P] [US3] Remove emoji from UI labels, use text/icons (#333)
  Files: view/improved_transaction_dialog.py, view/company_category_management_frame.py, view/client_frame.py

- [ ] T018 [P] [US3] Standardize label capitalization (#334)
  Files: audit all view/ files for inconsistent casing

- [ ] T019 [P] [US3] Fix button order to Windows convention (#319)
  Files: all dialog files with OK/Cancel buttons

- [ ] T020 [P] [US3] Standardize button padding and sizing (#307)
  Files: all dialog files

- [ ] T021 [P] [US3] Standardize font size hierarchy (#316)
  Files: view/ files with hardcoded font sizes

- [ ] T022 [P] [US3] Center dialogs on parent window (#339)
  Files: all Toplevel dialog files

- [ ] T023 [P] [US3] Standardize status indicator colors (#346)
  Files: view/ files with status labels

- [ ] T024 [US3] Add empty state messages to all treeviews (#289)
  Files: all 26 treeview files (see issue #289 for full list)

**Checkpoint**: Navigate all views — colors, fonts, buttons, row striping uniform

---

## Phase 4: Cross-Platform Windows Reliability (P2) — US4

**Goal**: All dialogs fit 1024x768, platform-safe code, responsive layouts

- [ ] T025 [US4] Replace hardcoded fonts with SettingsManager config (#297)
  Files: grep for "Consolas", "Helvetica", "Arial" in view/ files

- [ ] T026 [P] [US4] Add platform check for calc.exe (#299)
  Files: view/split_transaction_frame.py

- [ ] T027 [P] [US4] Replace hardcoded paths with os.path.join (#301)
  Files: grep for "./backups", "./exports" etc.

- [ ] T028 [P] [US4] Fix file dialog filter patterns (#302)
  Files: view/import_frame.py, view/invoice_template_frame.py

- [ ] T029 [US4] Add minwidth and stretch to treeview columns (#303)
  Files: view/budget_management_frame.py, view/bank_reconciliation_frame.py, view/chart_of_accounts_frame.py, view/invoice_dashboard_frame.py

- [ ] T030 [P] [US4] Add platform fallback for -zoomed attribute (#310)
  Files: main.py or wherever wm_attributes("-zoomed") is called

- [ ] T031 [P] [US4] Replace emoji fallback chars with text labels (#314)
  Files: view/admin/company_mixin.py

- [ ] T032 [US4] Cap dialog geometry to 1024x768, add minsize (#336)
  Files: view/split_transaction_frame.py, view/admin/company_mixin.py, view/import_frame.py, view/journal_entry_list_frame.py, view/bank_reconciliation_frame.py, view/components/advanced_search_dialog.py

- [ ] T033 [P] [US4] Fix inline edit widget alignment on scroll/resize (#337)
  Files: view/company_frame.py

- [ ] T034 [US4] Make content-heavy non-resizable dialogs resizable (#338)
  Files: view/invoice_email_dialog.py, view/client_management_frame.py, view/email_history_frame.py, view/share_frame.py

- [ ] T035 [P] [US4] Make text widgets resize with dialog (#341)
  Files: view/categorization_suggestion_dialog.py, view/email_history_frame.py, view/improved_transaction_dialog.py, view/invoice_email_dialog.py, view/email_templates_frame.py

- [ ] T036 [US4] Add grid weight configuration to non-expanding layouts (#350)
  Files: view/reports_main_frame.py, view/multi_currency_transaction_frame.py, view/invoice_entry_frame.py, view/import_frame.py

**Checkpoint**: Run on 1366x768. All dialogs fit. No platform crashes on macOS.

---

## Phase 5: Responsive Workflow & Accessibility (P3) — US5

**Goal**: Keyboard-navigable, smart toasts, empty states, sort indicators

- [ ] T037 [US5] Add cancel button/timeout to processing dialogs (#290)
  Files: view/components/processing_dialog.py

- [ ] T038 [US5] Add sort direction indicators to treeview columns (#292)
  Files: view/company_frame.py (main transaction tree), view/import_frame.py, others with sortable columns

- [ ] T039 [US5] Clamp context menus to screen bounds (#293)
  Files: view/company_frame.py, view/ui_components.py, any file using tk_popup

- [ ] T040 [P] [US5] Add Shift+F10/Menu key binding for context menus (#294)
  Files: view/company_frame.py, view/import_frame.py, view/invoice_dashboard_frame.py

- [ ] T041 [P] [US5] Make sidebar keyboard navigable (#312)
  Files: view/ui_components.py

- [ ] T042 [P] [US5] Add double-click to edit on treeviews (#323)
  Files: view/bank_reconciliation_frame.py, view/chart_of_accounts_frame.py, view/simple_rules_frame.py, view/transaction_rules_frame.py, view/currency_management_frame.py

- [ ] T043 [P] [US5] Add hand cursor to sortable column headers (#324)
  Files: all treeview files with sortable columns

- [ ] T044 [P] [US5] Add show/hide toggle to password fields (#325)
  Files: view/login_frame.py, view/admin/dialogs.py

- [ ] T045 [US5] Add inline validation to forms (#326)
  Files: view/email_settings_frame.py, view/application_settings_frame.py, view/multi_currency_transaction_frame.py

- [ ] T046 [P] [US5] Disable toolbar buttons when no selection (#327)
  Files: view/company_frame.py, view/invoice_dashboard_frame.py

- [ ] T047 [US5] Persist filter/sort state across view switches (#328)
  Files: view/company_frame.py, view/reports_main_frame.py

- [ ] T048 [US5] Save window position between sessions (#329)
  Files: main.py, model/application_settings.py

- [ ] T049 [P] [US5] Highlight matching text in search results (#330)
  Files: view/company_frame.py

- [ ] T050 [P] [US5] Add loading indicator for heavy view switches (#331)
  Files: main.py or view switching logic

- [ ] T051 [P] [US5] Use colorblind-friendly chart palette (#335)
  Files: view/visualization.py, view/charts_frame.py

- [ ] T052 [P] [US5] Add date picker to date fields (#342)
  Files: view/ files with manual date entry

- [ ] T053 [P] [US5] Add currency formatting to amount fields (#343)
  Files: view/improved_transaction_dialog.py, view/budget_management_frame.py

- [ ] T054 [P] [US5] Add visual prominence to error state labels (#345)
  Files: view/ files with error feedback labels

- [ ] T055 [US5] Vary toast notification timeout by severity (#348)
  Files: view/components/notification_system.py

- [ ] T056 [P] [US5] Add placeholder text to empty form fields (#349)
  Files: view/improved_transaction_dialog.py, view/email_settings_frame.py

- [ ] T057 [US5] Use admin date format setting instead of hardcoded (#321)
  Files: view/ files with strftime("%d/%m/%Y") or similar hardcoded formats

- [ ] T058 [US5] Preserve treeview selection after refresh (#322)
  Files: view/company_frame.py, view/invoice_dashboard_frame.py

- [ ] T059 [P] [US5] Add scrollbars to overflowing panels (#315)
  Files: view/smart_categorization_frame.py, view/invoice_entry_frame.py

**Checkpoint**: Full keyboard-only navigation works. Toasts vary by severity. Sort arrows visible.

---

## Phase 6: Performance & Resource Efficiency (P3) — US6

**Goal**: No memory leaks, bounded queries, clean event bindings

- [ ] T060 [US6] Track and cancel after() polling callbacks on destroy (#304)
  Files: view/import_frame.py

- [ ] T061 [P] [US6] Clean up recursive event bindings on widget recreation (#308)
  Files: view/client_frame.py

- [ ] T062 [P] [US6] Add LIMIT clause to global search queries (#309)
  Files: utils/global_search.py

- [ ] T063 [P] [US6] Replace load-all invoice lookup with direct query (#313)
  Files: view/email_history_frame.py

- [ ] T064 [US6] Use ThreadPoolExecutor for repeated background operations (#317)
  Files: view/import_frame.py, view/share_frame.py, view/admin/settings_mixin.py

**Checkpoint**: Memory stable over 2+ hours. No unbounded queries.

---

## Phase 7: Finalize & Ship

**Goal**: CHANGELOG update, PR creation, issue closure

- [ ] T065 Update CHANGELOG.md with all fixes
- [ ] T066 Push ui-ux-polish branch to origin
- [ ] T067 Create PR from ui-ux-polish to master
- [ ] T068 Close all 65 GitHub issues (#286-#350)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1** (Crash-Free): No dependencies — start immediately
- **Phase 2** (Data Entry): No dependencies on Phase 1 — can start in parallel
- **Phase 3** (Visual): Depends on Phase 1 (dialog escape/focus must work before styling)
- **Phase 4** (Cross-Platform): No dependencies — can start in parallel with Phase 3
- **Phase 5** (Accessibility): Depends on Phase 3 (empty states/row striping before sort indicators)
- **Phase 6** (Performance): No dependencies — can start in parallel
- **Phase 7** (Ship): Depends on ALL prior phases

### Parallel Opportunities

- Within each phase, tasks marked [P] can run in parallel
- Phase 1 + Phase 2 can run in parallel
- Phase 3 + Phase 4 can run in parallel
- Phase 5 + Phase 6 can run in parallel
- **Optimal grouping**: (P1+P2) → (P3+P4) → (P5+P6) → P7

### Within Each Phase

- Complete all tasks before moving to next phase
- Commit after each task (one commit = one issue closed)
- Run application manually after each phase checkpoint to verify

## Implementation Strategy

### Execution Order (Sequential)

1. Phase 1: T001-T006 (dialog lifecycle) — 6 tasks
2. Phase 2: T007-T014 (data safety) — 8 tasks
3. Phase 3: T015-T024 (visual polish) — 10 tasks
4. Phase 4: T025-T036 (cross-platform) — 12 tasks
5. Phase 5: T037-T059 (accessibility) — 23 tasks
6. Phase 6: T060-T064 (performance) — 5 tasks
7. Phase 7: T065-T068 (ship) — 4 tasks

**Total**: 68 tasks, 65 issues, 65+ commits

## Notes

- Every commit: `type: description (#issue)` — no AI watermarks
- Each task maps to exactly one GitHub issue (except T065-T068)
- Test after each phase checkpoint manually
- If a fix touches multiple files, still one commit per issue
- Constitution compliance verified at plan level — all 7 principles satisfied
