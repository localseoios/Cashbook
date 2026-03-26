# Feature Specification: Industry Grade Polish - Fix All GitHub Issues

**Feature Branch**: `001-industry-grade-polish`
**Created**: 2026-03-24
**Status**: Draft
**Input**: Fix all 65 GitHub issues (#286-#350) systematically, commit each fix without watermark, achieve error-proof application quality, create PR for review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Crash-Free Dialog Interaction (Priority: P1)

A user opens any dialog in the application (transaction entry, category edit, split transaction, settings). They interact with it normally — pressing Escape to cancel, clicking the X button to close, tabbing between fields. The application MUST NOT crash, freeze, or leak resources regardless of how the dialog is dismissed.

**Why this priority**: Crashes are the most visible quality problem. A single crash destroys user trust and makes the application feel unreliable. Issues #286, #287, #288, #291, #311 directly cause or mask crashes.

**Independent Test**: Open every dialog type in the application, press Escape, click X, resize, and close. Verify no errors in console and no orphan windows remain.

**Acceptance Scenarios**:

1. **Given** any dialog is open, **When** user presses Escape, **Then** the dialog closes cleanly and focus returns to parent window
2. **Given** any dialog is open, **When** user clicks the X (close) button, **Then** WM_DELETE_WINDOW fires, dialog destroys properly, no error in logs
3. **Given** any dialog opens, **When** it appears on screen, **Then** the first interactive field has keyboard focus
4. **Given** production code runs, **When** any error occurs, **Then** no traceback.print_exc() output appears — only logger calls

---

### User Story 2 - Error-Proof Data Entry (Priority: P1)

A user enters financial transactions, creates categories, manages clients, and saves records. The application MUST prevent duplicate submissions, validate input inline, and never show raw Python exceptions. If something goes wrong, the user sees a clear, human-readable message.

**Why this priority**: Data corruption and confusing error messages are the second most damaging quality issue. Issues #295, #296, #298, #300, #305, #306, #340, #344 address data safety.

**Independent Test**: Rapidly double-click Save on any form. Enter invalid data in numeric fields. Delete a category with transactions. Verify no duplicates, no crashes, and friendly error messages.

**Acceptance Scenarios**:

1. **Given** user clicks Save, **When** save is in progress, **Then** the Save button is disabled until completion — no duplicate records created
2. **Given** user enters non-numeric text in an amount field, **When** field loses focus, **Then** a validation message appears inline (not on submit)
3. **Given** user deletes a category with linked transactions, **When** delete executes, **Then** the check and delete happen atomically — no partial state
4. **Given** any database or file operation fails, **When** error is shown, **Then** user sees "Could not save transaction. Please try again." — not "TypeError: NoneType has no attribute..."
5. **Given** a form has unsaved changes, **When** user closes the window, **Then** a "Save changes?" prompt appears

---

### User Story 3 - Polished Visual Consistency (Priority: P2)

A user navigates across different views — transactions, reports, budgets, invoices, charts. Every screen uses the same color coding (green for income, red for expense), the same font hierarchy, consistent button styling, and alternating row colors in all tables. The application looks like one cohesive product, not a patchwork.

**Why this priority**: Visual inconsistency makes the app feel unprofessional. Issues #307, #316, #319, #320, #321, #332, #333, #334, #339, #346 address this.

**Independent Test**: Navigate through all major views and compare: row colors, income/expense colors, button padding, font sizes, label capitalization. All MUST be uniform.

**Acceptance Scenarios**:

1. **Given** any treeview displays data, **When** rows are rendered, **Then** alternating row colors (odd/even) are visible for readability
2. **Given** income amounts appear anywhere (table, chart, report), **When** rendered, **Then** they use the same green (#006400) everywhere
3. **Given** expense amounts appear anywhere, **When** rendered, **Then** they use the same red (#8b0000) everywhere
4. **Given** any dialog has OK/Cancel buttons, **When** displayed, **Then** button order follows Windows convention (OK left, Cancel right)
5. **Given** any view has labels, **When** rendered, **Then** capitalization is consistent (Title Case for headers, sentence case for descriptions)

---

### User Story 4 - Cross-Platform Windows Reliability (Priority: P2)

A user runs the application as a Windows exe on machines with varying screen sizes (1366x768 laptop to 4K monitor), different DPI settings, and different Windows versions. The application MUST render correctly, dialogs MUST fit the screen, and no platform-specific code crashes on non-Windows systems.

**Why this priority**: The primary distribution is Windows exe, but code must also run on macOS for development. Issues #297, #299, #301, #302, #303, #310, #314, #336, #337, #338, #341, #350 address this.

**Independent Test**: Run the application on a 1366x768 display. Open every dialog. Verify none exceed screen bounds. Resize dialogs and verify content adapts.

**Acceptance Scenarios**:

1. **Given** a dialog has geometry set, **When** opened on a small screen, **Then** it fits within screen bounds (no dialog exceeds 1024x768)
2. **Given** a resizable dialog is opened, **When** user shrinks it, **Then** minsize prevents it from becoming unusable
3. **Given** treeview columns are displayed, **When** window is resized, **Then** at least one column stretches to fill width, and minwidth prevents collapse
4. **Given** platform-specific code executes (calc.exe, -zoomed), **When** running on non-Windows, **Then** it gracefully falls back instead of crashing
5. **Given** any file path is constructed, **When** on Windows, **Then** it uses os.path.join — no hardcoded forward or back slashes

---

### User Story 5 - Responsive Workflow & Accessibility (Priority: P3)

A user navigates the application using keyboard only (Tab, Enter, Escape, arrow keys). Context menus are accessible via Shift+F10. Sidebar items respond to keyboard. Treeview columns show sort direction. Empty tables show a helpful message instead of blank space. Toast notifications vary by severity.

**Why this priority**: Keyboard accessibility and workflow polish differentiate a good app from a great one. Issues #289, #290, #292, #293, #294, #312, #322, #323, #324, #325, #327, #328, #329, #330, #331, #335, #342, #343, #347, #348, #349 address this.

**Independent Test**: Unplug mouse. Navigate entire application using only keyboard. Verify all features are reachable. Verify empty states, sort indicators, and toasts behave correctly.

**Acceptance Scenarios**:

1. **Given** a treeview has no data, **When** displayed, **Then** a centered message says "No records found" or equivalent
2. **Given** user clicks a sortable column header, **When** sorted, **Then** an arrow indicator shows current sort direction
3. **Given** context menu is needed, **When** user presses Shift+F10 or Menu key, **Then** context menu appears at selection
4. **Given** an error toast appears, **When** displayed, **Then** it stays visible longer (8s) than a success toast (3s)
5. **Given** user filters or refreshes a treeview, **When** data reloads, **Then** previous selection and scroll position are preserved where possible

---

### User Story 6 - Performance & Resource Efficiency (Priority: P3)

The application runs for extended periods (8+ hours) without memory growth. Background operations complete without leaking polling callbacks. Large datasets (10,000+ transactions) render without freezing the UI. Database queries are bounded and efficient.

**Why this priority**: Memory leaks and unbounded queries cause slow degradation that only surfaces in real-world usage. Issues #304, #308, #309, #313, #317 address this.

**Independent Test**: Open application, run several imports and report generations, monitor memory over 1 hour. Verify no steady growth. Query a company with 10,000 transactions — verify responsive UI.

**Acceptance Scenarios**:

1. **Given** an after() callback is scheduled, **When** the widget is destroyed, **Then** the callback is cancelled — no orphan polling
2. **Given** global search runs on a large database, **When** query executes, **Then** results are limited (LIMIT clause present)
3. **Given** hover bindings are applied to cards, **When** cards are recreated, **Then** old bindings are cleaned up — no accumulation
4. **Given** email history looks up an invoice, **When** query runs, **Then** it uses a direct lookup — not loading all invoices into memory

---

### Edge Cases

- What happens when a dialog opens partially off-screen on a multi-monitor setup where one monitor is disconnected?
- How does the app handle a corrupt or missing image file referenced by an invoice template?
- What if the user's system font is not installed — does the app fall back gracefully?
- What happens when a user pastes non-numeric text into a currency field?
- How does the application behave when SQLite database file is locked by another process?
- What if the user has Windows display scaling set to 150% or 200%?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: All dialogs MUST bind Escape key to close action (#286)
- **FR-002**: All dialogs MUST handle WM_DELETE_WINDOW protocol (#291)
- **FR-003**: All dialogs MUST set focus to first interactive field on open (#287)
- **FR-004**: All dialogs MUST return focus to parent window on close (#347)
- **FR-005**: All traceback.print_exc() calls MUST be replaced with logger calls (#288)
- **FR-006**: All user-facing error messages MUST be human-readable, not raw exceptions (#296)
- **FR-007**: All bare except:pass blocks MUST log the exception (#298)
- **FR-008**: All Image.open() calls MUST have try/except with fallback (#311)
- **FR-009**: All treeviews MUST display empty state message when no data (#289)
- **FR-010**: Processing dialogs MUST have cancel button or timeout (#290)
- **FR-011**: Sort direction indicators MUST appear on sortable treeview columns (#292)
- **FR-012**: Context menus MUST be clamped to screen bounds (#293)
- **FR-013**: Context menus MUST be accessible via Shift+F10 / Menu key (#294)
- **FR-014**: Save buttons MUST be disabled during save to prevent double-submit (#295)
- **FR-015**: Numeric input fields MUST validate inline, not only on submit (#300)
- **FR-016**: Delete operations MUST use atomic check-then-delete transactions (#305)
- **FR-017**: Window close with unsaved changes MUST prompt user (#306)
- **FR-018**: Delete in split dialog MUST confirm before executing (#340)
- **FR-019**: Read-only fields MUST be protected from editing (#344)
- **FR-020**: All treeviews MUST have alternating row colors (#320)
- **FR-021**: Income/expense colors MUST be consistent across all views (#332)
- **FR-022**: Emoji MUST be removed from UI labels — use text or icons (#333)
- **FR-023**: Label capitalization MUST be consistent (Title Case headers, sentence case body) (#334)
- **FR-024**: Button order MUST follow Windows convention (action left, cancel right) (#319)
- **FR-025**: Button padding and sizing MUST be consistent across all dialogs (#307)
- **FR-026**: Font sizes MUST follow a consistent hierarchy across views (#316)
- **FR-027**: Dialogs MUST center on parent window (#339)
- **FR-028**: Status indicators MUST use consistent color coding (#346)
- **FR-029**: Hardcoded platform fonts MUST use SettingsManager font config (#297)
- **FR-030**: calc.exe calls MUST have platform checks (#299)
- **FR-031**: File paths MUST use os.path.join, not hardcoded separators (#301)
- **FR-032**: File dialog patterns MUST use correct cross-platform syntax (#302)
- **FR-033**: Treeview columns MUST set minwidth and have stretch columns (#303)
- **FR-034**: Invalid -zoomed attribute MUST have platform fallback (#310)
- **FR-035**: Emoji fallback characters MUST use text labels on Windows (#314)
- **FR-036**: Dialog geometry MUST NOT exceed 1024x768 (#336)
- **FR-037**: Inline edit widgets MUST track with scroll/resize (#337)
- **FR-038**: Content-heavy non-resizable dialogs MUST be made resizable (#338)
- **FR-039**: Text widgets MUST resize with dialog (#341)
- **FR-040**: Grid layouts MUST have proper weight configuration (#350)
- **FR-041**: after() polling callbacks MUST be tracked and cancelled on destroy (#304)
- **FR-042**: Recursive event bindings MUST be cleaned up on widget recreation (#308)
- **FR-043**: Global search queries MUST include LIMIT clause (#309)
- **FR-044**: Invoice lookup MUST use direct query, not load-all pattern (#313)
- **FR-045**: Background threads SHOULD use thread pool for repeated operations (#317)
- **FR-046**: Sidebar navigation MUST be keyboard accessible (#312)
- **FR-047**: Treeviews MUST support double-click to edit where applicable (#323)
- **FR-048**: Sortable column headers MUST show hand cursor on hover (#324)
- **FR-049**: Password fields MUST have show/hide toggle (#325)
- **FR-050**: Forms MUST use inline validation for required and format rules (#326)
- **FR-051**: Toolbar buttons MUST be disabled when no selection exists (#327)
- **FR-052**: Filter/sort state MUST persist across view switches (#328)
- **FR-053**: Window position MUST be saved between sessions (#329)
- **FR-054**: Search results SHOULD highlight matching text (#330)
- **FR-055**: Heavy view switches MUST show loading indicator (#331)
- **FR-056**: Chart colors MUST be colorblind-friendly (#335)
- **FR-057**: Date fields MUST use date picker where applicable (#342)
- **FR-058**: Amount fields MUST format with currency symbol (#343)
- **FR-059**: Error state labels MUST have visual prominence (#345)
- **FR-060**: Toast timeouts MUST vary by severity (#348)
- **FR-061**: Empty form fields MUST show placeholder text (#349)
- **FR-062**: Date format MUST use admin setting, not hardcoded values (#321)
- **FR-063**: Treeview selection MUST persist after refresh/filter (#322)
- **FR-064**: Missing scrollbars MUST be added to overflowing panels (#315)
- **FR-065**: N+1 query in email history MUST be replaced with direct lookup (#313)

### Key Entities

- **Dialog**: Any Toplevel window (transaction entry, category edit, split, settings, processing). Must implement standard lifecycle (focus, escape, WM_DELETE_WINDOW, parent restore).
- **Treeview**: Any ttk.Treeview widget displaying tabular data. Must implement empty state, alternating rows, sort indicators, minwidth columns.
- **Form**: Any data entry surface with Save/Submit. Must implement double-submit protection, inline validation, unsaved changes tracking.
- **Toast Notification**: Non-blocking feedback shown via notification_system.py. Must vary duration by severity level.

## Assumptions

- The application is distributed as a Windows exe via PyInstaller. macOS and Linux are development/testing targets only.
- The primary user screen resolution range is 1366x768 to 1920x1080. 4K with scaling is a secondary target.
- The application uses SQLite as its sole database engine. No migration to another DB is planned.
- The existing test suite in `tests/` covers model layer. UI testing is manual.
- The `ttkbootstrap` theme system is used for styling. Custom styles are acceptable.
- Income color is #006400 (dark green) and expense color is #8b0000 (dark red) as established in the main transaction view.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero crashes when opening and closing any dialog via Escape, X button, or keyboard navigation across all 30+ dialog types
- **SC-002**: Zero raw Python exception text visible in any user-facing error dialog or toast notification
- **SC-003**: All 65 GitHub issues (#286-#350) closed with individual commits referencing issue numbers
- **SC-004**: Income/expense colors are identical across all views (verifiable by searching codebase for color hex values — only 2 values used)
- **SC-005**: All treeviews (27+) display empty state message when no data and alternating row colors when data exists
- **SC-006**: All dialogs fit within 1024x768 screen resolution without overflow or clipping
- **SC-007**: Application runs for 2+ hours with repeated report generation and import operations without measurable memory growth
- **SC-008**: Keyboard-only navigation can reach all major features (transactions, reports, categories, settings) without mouse
- **SC-009**: Every commit follows `type: description (#issue)` format with no AI watermarks
- **SC-010**: Final PR merges cleanly to master and passes all existing tests
