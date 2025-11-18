# Cashbook

This repository contains the source code for Cashbook, a desktop finance application for personal and small-business use. The application provides transaction management, account and category administration, bank statement import, reconciliation, split transactions, reporting, and visualization.

This is a private repository. Treat credentials and company data as sensitive and do not publish database files or credentials publicly.

Current release: 3.13.26 (2025-11-18)

Summary

- Robust import system with bank templates, duplicate detection, and CSV/Excel/QIF support
- Full-featured split transactions with validation, inline editing, and correct net-amount handling
- Electronic bank reconciliation with an intelligent matching engine and session management
- Multi-currency support and currency-aware reporting
- Custom report builder, scheduled reports, and charting (requires `matplotlib`)
- Admin dashboard, consolidated settings, and REST API for integrations

Core features

- Transactions: add, edit, delete, split transactions, bulk operations, and advanced filtering
- Accounts: multi-account management, default account support, cascade delete option with transaction cleanup
- Categories: searchable, type-filtered category picker and management UI
- Import: bank-format templates, smart field mapping, duplicate detection (SHA-256 hashes + fuzzy matching), import preview
- Reconciliation: reconciliation sessions, automatic and manual matching, audit trail and reports
- Reporting & Analytics: built-in and custom reports, Excel export with formatting, scheduled report generation
- Visualization: charts and dashboards powered by `matplotlib` (install to enable)
- Distribution: standalone Windows executable builds are supported via PyInstaller (see `exe_dist/`)

Technical notes

- Python: requires Python 3.8+. See `requirements.txt` for pinned dependencies.
- Optional packages: `matplotlib`, `pandas`, `openpyxl`, and QIF-related libraries for extra import/visualization features.
- Database: each company uses its own SQLite database file; an application settings DB is used for global settings.
- Versioning: application metadata and build info are centralized in `version_info.py`.

Important update — 3.13.26 (2025-11-18)

- Critical duplicate-detection fix for imports: a complete rewrite of the import duplicate detection and import loop. This resolves cases where duplicate transactions were imported despite being detected.
- Key technical changes:
  - `import_hash` is now generated and stored for every transaction. The `add_transaction()` API accepts and stores `import_hash`.
  - Import logic now processes only `clean_transactions` (non-duplicates) and uses absolute amounts plus a normalized date (`YYYY-MM-DD`) when computing hashes.
  - Automatic migration: `utils/database_migration.py` contains an automatic `_migrate_import_hashes()` migration that runs when a company is opened and backfills `import_hash` values for existing transactions in batches.
  - Migration utilities and tests created: `utils/migrate_import_hashes.py`, `test_duplicate_fix.py`, `test_duplicate_detection.py`, and `DUPLICATE_DETECTION_FIX_SUMMARY.md`.
- Impact and recommended actions:
  - Duplicate detection now works correctly for new imports and prevents accidental re-imports.
  - Existing company databases are migrated automatically on next open; no user action is required in most cases.
  - If you need to run the migration manually (for offline or bulk operations), use the migration utility at `utils/migrate_import_hashes.py` (see `DUPLICATE_DETECTION_FIX_SUMMARY.md` for usage and diagnostics).

Quick install (Windows PowerShell)

1. Clone the repository (or use the local copy provided to you):

```powershell
git clone https://github.com/localseoios/Cashbook
Set-Location -Path Cashbook
```

2. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
# Optional extras for charts and Excel import:
pip install matplotlib pandas openpyxl
```

4. Run the application:

```powershell
python main.py
```

Developer notes

- Project layout (high level):

  - `main.py` — application entry point
  - `model/` — data models, database access, and business logic
  - `view/` — GUI frames and dialogs (company frame, import, reconciliation, management screens)
  - `report_templates/`, `reports/` — report templates and report output
  - `tests/` — unit and integration tests

- Recommended workflow for contributors (private repo): branch from `ubuntu`, implement changes on a feature branch, run tests, and open a merge request with a clear description and changelog entry.

Troubleshooting

- `ModuleNotFoundError: No module named 'matplotlib'`: install `matplotlib` to enable charts and visualization.
- Excel import errors: ensure `pandas` and `openpyxl` are installed.
- If imports are not appearing after import, confirm the import succeeded and that the company database was refreshed — the app auto-refreshes after import in current releases.

Where to find more

- Full change history and technical details: `CHANGELOG.md`
- Development notes and scripts: `development/` and `demos/`
