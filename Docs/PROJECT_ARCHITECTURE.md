# Cashbook - Project Architecture & Understanding

## Project Overview

```
PROJECT: Cashbook v3.52.0
TYPE:    Desktop Financial Management Application
STACK:   Python 3.8+ | Tkinter + ttkbootstrap | SQLite
PATTERN: MVC (Model-View-Controller)
ENTRY:   main.py
SIZE:    ~120+ Python files | ~969MB total (incl. venv)
```

**Cashbook** is a comprehensive desktop finance application for personal and small-business use. It provides transaction management, multi-account support, reporting, bank reconciliation, invoicing, cloud storage integration, and more.

---

## Architecture Diagram

```
                         ┌──────────────┐
                         │   main.py    │  Entry Point
                         │ CashbookApp  │  (Tkinter root + splash screen)
                         └──────┬───────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                  │
     ┌────────▼───────┐ ┌──────▼──────┐ ┌────────▼────────┐
     │   view/        │ │  model/     │ │  controller/    │
     │   (GUI Layer)  │ │  (Data &    │ │  (Business      │
     │   55+ frames   │ │  Logic)     │ │   Logic)        │
     │   & dialogs    │ │  45+ models │ │  company.py     │
     └────────┬───────┘ └──────┬──────┘ └────────┬────────┘
              │                │                  │
              │         ┌──────▼──────┐           │
              └────────►│   SQLite    │◄──────────┘
                        │  Databases  │
                        └─────────────┘

     ┌────────────────────────────────────────────────┐
     │                  utils/                         │
     │  34 utility modules: import, export, email,     │
     │  PDF, cloud storage, validation, search, etc.   │
     └────────────────────────────────────────────────┘
```

---

## Directory Structure

```
Cashbook/
├── main.py                    # App entry point - CashbookApp class
├── version_info.py            # Centralized version info (v3.52.0)
├── requirements.txt           # Python dependencies (Windows)
├── requirements-mac.txt       # Python dependencies (macOS)
│
├── model/                     # DATA LAYER (45+ files)
│   ├── base_model.py          # Abstract base with CRUD operations
│   ├── database.py            # Core DB: users, companies, schema init
│   ├── transaction.py         # Transaction management
│   ├── transaction_model.py   # Transaction data model
│   ├── account.py             # Account management
│   ├── category.py            # Category management
│   ├── journal_entry.py       # Double-entry journal system
│   ├── invoice.py             # Invoice management
│   ├── invoice_complete.py    # Complete invoice workflow
│   ├── invoice_payment.py     # Invoice payment tracking
│   ├── invoice_template.py    # Invoice templates
│   ├── bill.py                # Bill management
│   ├── bill_reminder.py       # Bill reminders
│   ├── bank_reconciliation.py # Bank reconciliation engine
│   ├── bank_statement_transaction.py  # Statement parsing
│   ├── bank_format_template.py # Bank import templates
│   ├── budget_management.py   # Budget tracking
│   ├── currency.py            # Currency definitions
│   ├── currency_manager.py    # Multi-currency operations
│   ├── chart_of_accounts.py   # Chart of accounts
│   ├── trial_balance.py       # Trial balance calculations
│   ├── gst_calculator.py      # GST/tax calculations
│   ├── gst_manager.py         # GST management
│   ├── gst_report.py          # GST reporting
│   ├── client.py              # Client management
│   ├── company_registry.py    # Company registration
│   ├── company_category.py    # Company categories
│   ├── audit_trail.py         # Audit trail logging
│   ├── split_transaction.py   # Split transaction logic
│   ├── share_history.py       # Sharing history
│   ├── data_visualization.py  # Data viz models
│   ├── rules_engine.py        # Transaction categorization rules
│   ├── similarity_engine.py   # Transaction similarity matching (consolidated)
│   ├── auto_categorization_service.py  # Auto-categorization
│   ├── smart_categorization_manager.py # Smart categorization
│   ├── service_manager.py     # Service initialization
│   ├── application_settings.py # App settings model
│   ├── report_framework.py    # Report generation framework
│   ├── user.py                # User model
│   │
│   └── reports/               # Report generators
│       ├── base_report.py     # Base report class
│       ├── profit_loss_report.py
│       ├── cash_flow_report.py
│       ├── trial_balance_report.py
│       ├── chart_of_accounts_report.py
│       ├── detailed_transaction_report.py
│       ├── audit_trail_report.py
│       ├── async_generator.py # Async report generation
│       ├── cache_manager.py   # Report caching
│       ├── db_manager.py      # Report DB operations
│       └── formatters.py      # Report formatting
│
├── view/                      # GUI LAYER (55+ files)
│   ├── main_app.py            # MainApplication - screen manager
│   ├── app.py                 # App configuration
│   ├── login.py               # Login logic
│   ├── login_frame.py         # Login UI
│   ├── admin_frame.py         # Admin dashboard (~870 lines, core + mixin imports)
│   ├── admin/                 # Admin mixin modules (split from admin_frame.py)
│   │   ├── __init__.py        # Package exports for all mixins
│   │   ├── overview_mixin.py  # Dashboard overview (462 lines)
│   │   ├── user_mixin.py      # User management (706 lines)
│   │   ├── company_mixin.py   # Company management (3,518 lines)
│   │   ├── settings_mixin.py  # Settings management (1,435 lines)
│   │   ├── backup_mixin.py    # Backup management (563 lines)
│   │   ├── help_mixin.py      # Help & support (386 lines)
│   │   └── dialogs.py         # All 11 admin dialog classes (1,911 lines)
│   ├── company_frame.py       # Company workspace (4437 lines)
│   ├── company.py             # Company UI helpers
│   ├── client_frame.py        # Client dashboard
│   ├── dashboard.py           # Dashboard widgets
│   ├── import_frame.py        # Bank statement import (2589 lines)
│   ├── reports_main_frame.py  # Reports hub (131KB)
│   ├── charts_frame.py        # Chart visualizations
│   ├── bank_reconciliation_frame.py  # Bank reconciliation UI
│   ├── journal_entry_frame.py       # Journal entry UI
│   ├── journal_entry_list_frame.py  # Journal list view
│   ├── invoice_dashboard_frame.py   # Invoice dashboard
│   ├── invoice_entry_frame.py       # Invoice creation
│   ├── invoice_payment_frame.py     # Payment recording
│   ├── invoice_template_frame.py    # Template management
│   ├── invoice_email_dialog.py      # Email invoices
│   ├── account_dashboard_frame.py   # Account overview
│   ├── account_management_frame.py  # Account CRUD
│   ├── category_management_frame.py # Category CRUD
│   ├── budget_management_frame.py   # Budget UI
│   ├── currency_management_frame.py # Currency UI
│   ├── bill_entry_frame.py          # Bill entry
│   ├── bill_payment_frame.py        # Bill payments
│   ├── bills_dashboard_frame.py     # Bills overview
│   ├── chart_of_accounts_frame.py   # CoA view
│   ├── trial_balance_frame.py       # Trial balance view
│   ├── client_management_frame.py   # Client CRUD
│   ├── share_frame.py               # Sharing features
│   ├── split_transaction_frame.py   # Transaction splitting
│   ├── simple_split_dialog.py       # Simple split UI
│   ├── simple_split_management_frame.py
│   ├── transaction_rules_frame.py   # Rules management
│   ├── simple_rules_frame.py        # Simplified rules
│   ├── rules_frame.py               # Rules UI
│   ├── smart_categorization_frame.py # Smart categorization
│   ├── categorization_suggestion_dialog.py
│   ├── processing_dialog.py         # Processing indicator
│   ├── improved_transaction_dialog.py
│   ├── multi_currency_transaction_frame.py
│   ├── application_settings_frame.py # Settings UI
│   ├── company_category_management_frame.py
│   ├── email_settings_frame.py      # Email config
│   ├── email_templates_frame.py     # Email templates
│   ├── email_history_frame.py       # Email history
│   ├── reminder_settings_frame.py   # Reminder config
│   ├── visualization.py             # Visualization widgets
│   ├── ui_components.py             # Reusable UI components
│   │
│   ├── dashboard_base.py      # Shared base for Invoice/Bills dashboards
│   ├── mixins/                # Shared UI mixins
│   │   └── autocomplete_mixin.py  # Category autocomplete popup
│   │
│   └── components/            # Reusable UI components
│       ├── date_picker.py
│       ├── search_results_manager.py
│       ├── global_search_widget.py
│       ├── advanced_search_dialog.py
│       ├── chart_visualization.py
│       ├── notification_system.py
│       ├── invoice_item_entry.py
│       └── validation_widgets.py
│
├── controller/                # CONTROLLER LAYER
│   ├── company.py             # Company business logic (12KB)
│   ├── auth.py                # Authentication (empty - logic in model)
│   └── transaction.py         # Transaction controller (empty)
│
├── utils/                     # UTILITIES (34 files)
│   ├── app_initialization.py  # App startup initialization
│   ├── database_migration.py  # Schema migration system
│   ├── bank_statement_importer.py   # Bank import engine
│   ├── bank_reconciliation_manager.py # Reconciliation logic
│   ├── intelligent_qif_parser.py    # QIF file parsing
│   ├── import_handlers.py     # Import file handlers
│   ├── optimized_import_manager.py  # Fast import
│   ├── export_handlers.py     # Export handlers (consolidated)
│   ├── company_export_import.py     # Company data transfer
│   ├── pdf_generator.py       # PDF report generation
│   ├── cloud_storage.py       # Cloud integration (44KB)
│   ├── email_service.py       # Email sending
│   ├── email_distribution.py  # Email distribution lists
│   ├── validation_framework.py # Input validation
│   ├── error_handling.py      # Error management
│   ├── global_search.py       # Full-text search
│   ├── help_system.py         # In-app help (39KB)
│   ├── activity_logger.py     # User activity logging
│   ├── performance_logger.py  # Performance monitoring
│   ├── performance_indexes.py # DB index optimization
│   ├── background_processor.py # Background tasks
│   ├── background_worker.py   # Worker threads
│   ├── duplicate_detector.py  # Duplicate detection
│   ├── transaction_matcher.py # Transaction matching
│   ├── visualization.py       # Chart generation (42KB)
│   ├── chart_performance_optimizer.py
│   ├── threaded_chart_generator.py
│   ├── font_helper.py         # Font utilities
│   ├── font_manager.py        # Font management
│   ├── admin_icons.py         # Icon management
│   ├── responsive_utils.py    # Responsive layout
│   ├── currency_utils.py      # Currency formatting (centralized)
│   ├── db_utils.py            # SQLite context manager (get_db_connection)
│   ├── dialog_utils.py        # Dialog creation/centering utility
│   ├── theme_manager.py       # Dark theme detection (unified)
│   ├── tooltip_utils.py       # Tooltip creation utility (add_tooltip)
│   └── error_handling.py      # Error management with domain exceptions
│
├── analytics/                 # ANALYTICS MODULE
│   └── advanced_analytics.py  # Advanced analytics (26KB)
│
├── tests/                     # TEST SUITE (172 tests passing)
│   ├── conftest.py            # Shared pytest fixtures (company_db, models)
│   ├── pytest.ini             # Pytest configuration
│   ├── test_account.py        # Account model tests
│   ├── test_account_model.py  # Account CRUD tests
│   ├── test_category_model.py # Category CRUD tests
│   ├── test_transaction_manager.py # Transaction tests
│   ├── test_rules_engine.py   # Rules engine tests
│   ├── test_client_model.py   # Client CRUD tests
│   ├── test_company_registry.py # Company registry tests
│   ├── test_settings_manager.py # Settings manager tests
│   ├── test_import.py         # Import/export tests
│   └── ...                    # 15+ more test files
│
├── resources/                 # STATIC RESOURCES
│   ├── logo.png / logo.ico    # App logo
│   ├── icon.ico               # Window icon
│   ├── admin/                 # Admin panel icons
│   ├── icons/                 # General icons
│   ├── Analysis/              # Analysis icons
│   ├── Data Management/       # Data icons
│   ├── Help/                  # Help icons
│   ├── Import Export/         # Import/Export icons
│   ├── Operations/            # Operations icons
│   ├── Transaction/           # Transaction icons
│   └── fonts/                 # Embedded fonts (Segoe UI, Arial, Consolas, Helvetica)
│
├── setup_files/               # BUILD & DISTRIBUTION
│   ├── cashbook.spec          # PyInstaller spec
│   ├── cashbook_installer.iss # Inno Setup installer
│   ├── build_*.py/bat         # Build scripts
│   └── RELEASE_NOTES_*.md     # Release documentation
│
├── development/               # DEVELOPMENT DOCS
│   ├── README.md
│   └── scripts/
│
├── Docs/                      # PROJECT DOCUMENTATION
│   ├── PROJECT_ARCHITECTURE.md
│   ├── BUILD_GUIDE.md
│   └── build.md
│
├── logs/                      # Application logs
├── archived_companies/        # Archived company DBs
└── reports/                   # Generated reports
    └── cache/                 # Report cache
```

---

## Technology Stack

| Layer | Technology | Details |
|-------|-----------|---------|
| **Language** | Python 3.8+ | Recommended 3.11 |
| **GUI Framework** | Tkinter + ttkbootstrap 1.12 | Modern themed widgets |
| **Database** | SQLite3 | File-based, per-company DBs |
| **PDF Generation** | ReportLab 4.3.1 | Professional PDF reports |
| **Charts** | Matplotlib 3.10+ | Data visualization |
| **Data Processing** | Pandas, NumPy | Data manipulation |
| **ML/Analytics** | scikit-learn | Transaction categorization |
| **Image Processing** | Pillow 11.1 | Icons and images |
| **Cloud Storage** | Dropbox, Google Drive, OneDrive, S3 | Cloud backup/sync |
| **Email** | Built-in (SMTP) | Invoice/report distribution |
| **Testing** | pytest 8.3.5 | Unit and integration tests |
| **Packaging** | PyInstaller | Windows .exe builds |
| **Installer** | Inno Setup | Windows installer |

---

## Database Architecture

### Database Files

| Database | Purpose | Location |
|----------|---------|----------|
| `users.db` | User accounts, authentication, company registry, categories | Project root |
| `settings.db` | Application-wide settings, currencies, admin configuration | Project root |
| `qif_patterns.db` | QIF import pattern matching | Project root |
| `{company_name}.db` | Per-company financial data | Project root |

### Per-Company Database Schema (Key Tables)

```
{company}.db
├── transactions          # Financial transactions
├── accounts              # Bank/cash accounts
├── categories            # Transaction categories
├── journal_entries       # Double-entry journal
├── journal_lines         # Journal entry line items
├── journal_entry_templates
├── recurring_journal_entries
├── invoices              # Invoice management
├── invoice_items
├── invoice_payments
├── invoice_templates
├── bills                 # Bill tracking
├── bill_reminders
├── clients               # Client/vendor management
├── bank_statements       # Imported statements
├── reconciliation_sessions
├── split_transactions    # Split transaction records
├── budgets               # Budget management
├── chart_of_accounts     # Account chart
├── currency_rates        # Exchange rates
├── gst_settings          # Tax configuration
├── audit_trail           # Audit logging
├── transaction_rules     # Auto-categorization rules
├── metadata              # Company metadata (key-value)
└── ...
```

### Users Database Schema

```
users.db
├── users                 # id, username, password (SHA-256), role
├── companies             # Company registry with metadata
└── company_categories    # Company categorization
```

---

## Application Flow

### Startup Sequence

```
main.py
  1. Fix locale issues (monkey-patch for cross-platform)
  2. Import tkinter + ttkbootstrap
  3. Create root window (hidden)
  4. Show splash screen
  5. Run initialize_application() - DB migrations, templates
  6. Set application icon
  7. Create CashbookApp instance
  8. Log system startup
  9. Destroy splash, show main window
  10. Enter tkinter mainloop
```

### Authentication Flow

```
LoginFrame → CashbookApp.authenticate_user()
  → Database.authenticate_user(username, sha256(password))
  → Role check:
     ├── "Admin" → AdminFrame (full system management)
     └── "Client" → ClientFrame (company access only)
```

### Navigation Flow

```
Login → Admin Dashboard ──→ Company List → Open Company → CompanyFrame
  │         │                                                 │
  │         ├── User Management                               ├── Transactions
  │         ├── System Settings                               ├── Accounts
  │         ├── Backup Management                             ├── Reports
  │         ├── Activity Logs                                 ├── Bank Import
  │         └── Cloud Storage                                 ├── Reconciliation
  │                                                           ├── Invoices
  └── Client Dashboard ──→ Company List → Open Company        ├── Journal Entries
                                              │               ├── Budgets
                                              └───────────────├── Charts
                                                              ├── Categories
                                                              └── Settings
```

### Screen Management

`MainApplication` (`view/main_app.py`) manages screens using a dictionary:
- Screens are added with `add_screen(key, frame)`
- Switched with `show_screen(key)` - hides current, shows new
- Each screen is a tkinter Frame subclass

---

## Key Patterns & Conventions

### Model Pattern (BaseModel)

All models extend `BaseModel` which provides:
- `_get_connection()` - SQLite connection with proper settings (row_factory, foreign keys, timeouts)
- Abstract methods: `table_name()`, `fields()`, `primary_key()`
- Common CRUD operations via `execute_query()`

```python
class SomeModel(BaseModel):
    def __init__(self, db_path):
        super().__init__(db_path)
        self._create_tables()

    def table_name(self):
        return "some_table"

    def fields(self):
        return ['id', 'name', ...]

    def primary_key(self):
        return 'id'
```

### View Pattern

Views are tkinter Frame subclasses with:
- Constructor receives parent, data dependencies, callbacks
- Internal method naming: `_private_method()`, `public_method()`
- UI built in `__init__` or `_create_widgets()`
- Data loading in separate methods: `load_data()`, `refresh()`
- Callbacks passed from parent for navigation

### Service Initialization

`model/service_manager.py` → `initialize_services(db_path, app)` is called when a company is opened, setting up all services for that company database.

### Error Handling

- `utils/error_handling.py` - Centralized error management
- `root.report_callback_exception` - Catches uncaught tkinter errors
- Shows error dialogs with full tracebacks

### Database Migration

`utils/database_migration.py` - `DatabaseMigration` class:
- `check_database_health(db_path)` - Validates schema
- `migrate_company_database(db_path)` - Applies migrations
- Runs automatically when opening a company

---

## Feature Modules

### 1. Transaction Management
- **Model**: `model/transaction.py`, `model/transaction_model.py`
- **View**: `view/company_frame.py` (main transaction table)
- **Features**: Add/edit/delete, bulk operations, split transactions, inline editing

### 2. Bank Import
- **Model**: `model/bank_statement_transaction.py`, `model/bank_format_template.py`
- **View**: `view/import_frame.py`
- **Utils**: `utils/bank_statement_importer.py`, `utils/intelligent_qif_parser.py`
- **Formats**: CSV, Excel (xlsx), QIF
- **Features**: Field mapping, duplicate detection, auto-categorization

### 3. Bank Reconciliation
- **Model**: `model/bank_reconciliation.py` (46KB)
- **View**: `view/bank_reconciliation_frame.py` (75KB)
- **Utils**: `utils/bank_reconciliation_manager.py`
- **Features**: Auto-matching, manual matching, session management

### 4. Reporting System
- **Framework**: `model/report_framework.py`, `model/reports/base_report.py`
- **Reports**: P&L, Cash Flow, Trial Balance, CoA, Audit Trail, Detailed Transactions
- **View**: `view/reports_main_frame.py` (131KB)
- **Export**: PDF (`utils/pdf_generator.py`), Excel, CSV
- **Features**: Async generation, caching, date filtering

### 5. Invoice System
- **Model**: `model/invoice.py`, `model/invoice_complete.py`, `model/invoice_payment.py`
- **View**: `view/invoice_dashboard_frame.py`, `view/invoice_entry_frame.py`
- **Features**: Templates, payments, email delivery, PDF generation

### 6. Smart Categorization
- **Model**: `model/auto_categorization_service.py`, `model/smart_categorization_manager.py`
- **Model**: `model/similarity_engine.py`, `model/rules_engine.py`
- **View**: `view/smart_categorization_frame.py`, `view/categorization_suggestion_dialog.py`
- **Features**: ML-based similarity, rule engine, background processing

### 7. Cloud Storage
- **Utils**: `utils/cloud_storage.py` (44KB)
- **Providers**: Dropbox, Google Drive, OneDrive, AWS S3
- **Features**: Backup, sync, restore

### 8. Multi-Currency
- **Model**: `model/currency.py`, `model/currency_manager.py`
- **View**: `view/currency_management_frame.py`, `view/multi_currency_transaction_frame.py`
- **Features**: Exchange rates, multi-currency transactions, NZD default

### 9. Journal Entries
- **Model**: `model/journal_entry.py` (53KB)
- **View**: `view/journal_entry_frame.py`, `view/journal_entry_list_frame.py`
- **Features**: Double-entry, templates, recurring, reversals, draft/posted workflow

### 10. Admin Dashboard
- **View**: `view/admin_frame.py` (9761 lines / 410KB)
- **Features**: System stats, user management, backup, cloud config, activity logs

---

## Build & Distribution

### PyInstaller (Windows .exe)

```bash
cd setup_files
pyinstaller --clean --noconfirm cashbook.spec
```

- Spec file: `setup_files/cashbook.spec`
- Bundles all resources, models, views, utils
- Creates single-folder distribution

### Inno Setup (Windows Installer)

- Script: `setup_files/cashbook_installer.iss`
- Creates `.exe` installer with desktop shortcuts

### CI/CD

- GitHub Actions for automated Windows builds
- Tag-triggered releases: `git tag v3.x.x && git push origin v3.x.x`

---

## Git Workflow

| Branch | Purpose |
|--------|---------|
| `Mac` | Current development branch (active) |
| `ubuntu` | Main/production branch |
| `origin/main` | Legacy main branch |
| `Category-Management` | Feature branch |

---

## Key Insights

1. **Monolithic Desktop App**: Single Python process, all-in-one architecture
2. **Heavy View Layer**: `admin_frame.py` alone is 9,761 lines; views contain significant business logic
3. **Per-Company Databases**: Each company gets its own SQLite file, enabling data isolation
4. **NZ-Focused**: Default currency NZD, GST calculations, IRD number support
5. **Cross-Platform**: Runs on Windows, macOS, Linux with platform-specific handling
6. **No Web Component**: Purely desktop, no API server or web frontend
7. **Controller Layer Minimal**: Most business logic lives in models and views directly
8. **Extensive Feature Set**: 100+ features including invoicing, reconciliation, cloud sync, ML categorization
9. **Large Codebase**: ~150+ Python files, 7000+ total (incl. venv) - mature, feature-rich application
10. **SQLite Row Factory**: Models use `sqlite3.Row` for dict-like access to query results

---

## Development Quick Reference

### Run Application
```bash
python main.py
```

### Run Tests
```bash
python -m pytest tests/
# or
python tests/run_tests.py
```

### Default Credentials
```
Username: admin
Password: admin
```

### Add a New Model
1. Create `model/new_feature.py` extending `BaseModel`
2. Implement `table_name()`, `fields()`, `primary_key()`
3. Add `_create_tables()` for schema
4. Register in `service_manager.py` if needed

### Add a New View
1. Create `view/new_feature_frame.py` as tkinter Frame subclass
2. Accept parent, data deps, and callbacks in constructor
3. Register screen in parent frame or `main_app.py`
4. Add navigation from appropriate dashboard

### Add a New Report
1. Create in `model/reports/` extending `base_report.py`
2. Register in `view/reports_main_frame.py`
3. Add export handlers if needed
