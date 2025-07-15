# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Cashbook is a professional financial management application built with Python using an MVC architecture. It provides multi-company financial tracking, invoicing, reporting, and cloud integration capabilities.

## Common Development Commands

### Running the Application
```bash
# Activate virtual environment first
# Windows: .venv\Scripts\activate
# Linux/Mac: source venv/bin/activate

python main.py
# Default login: admin/admin
```

### Testing
```bash
# Run all tests with custom runner
python tests/run_tests.py

# Run with pytest
pytest tests/
pytest tests/test_specific.py -v  # Run specific test file
```

### Building
```bash
# Windows - Complete build
setup_files\build_complete.bat

# Manual PyInstaller build
pyinstaller --clean setup_files/cashbook.spec
```

### Development Utilities
```bash
# Database migration
python development/scripts/migrate_databases.py
python development/scripts/migrate_all_companies.py

# Create distributions
python development/scripts/create_exe_distribution.py
python development/scripts/create_manual_dist.py
```

## High-Level Architecture

### MVC Structure
- **Model** (`/model`): Database models inheriting from `BaseModel` providing CRUD operations
- **View** (`/view`): tkinter/ttkbootstrap frames, single-window architecture with screen navigation
- **Controller** (`/controller`): Business logic, authentication, transaction management

### Key Architectural Patterns

1. **Single Window Navigation**: `MainApplication` in `view/main_app.py` manages all screens as frames
2. **Database Architecture**: 
   - SQLite databases: `users.db`, `settings.db`, and one database per company
   - `BaseModel` class provides abstraction layer with connection pooling
3. **Transaction Management**: `TransactionManager` handles multi-currency transactions with reconciliation
4. **Responsive UI**: Custom `ResponsiveFrame` base class for adaptive layouts
5. **Icon-based Interface**: Extensive icon usage from `/resources` directory

### Critical Entry Points
- `main.py`: Application entry, authentication flow
- `view/main_app.py`: Main window and screen navigation
- `view/company_frame.py`: Core financial management interface
- `model/base_model.py`: Database abstraction layer
- `controller/transaction_manager.py`: Transaction business logic

### Important Conventions
- All models inherit from `BaseModel` for consistent CRUD operations
- UI frames inherit from `ResponsiveFrame` for responsive design
- Icons stored in `/resources/icons/` organized by category
- Version info centralized in `version_info.py`
- Each company gets its own SQLite database file

### Testing Approach
- Unit tests in `/tests` directory
- Custom test runner at `tests/run_tests.py`
- Test files follow `test_*.py` naming convention
- Database fixtures and mocks for isolated testing

### Build Process
- PyInstaller creates Windows executables
- Build configuration in `setup_files/cashbook.spec`
- Version info updated in `setup_files/file_version_info.txt`
- Distribution includes sample data and QUICK_START.txt

### Key Dependencies
- Python 3.8+ (3.11 recommended)
- ttkbootstrap for modern UI
- matplotlib for charts
- reportlab for PDF generation
- Cloud SDKs: dropbox, google-api-python-client, onedrive-sdk-python, boto3