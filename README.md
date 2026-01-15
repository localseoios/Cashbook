<p align="center">
  <img src="resources/logo.png" alt="Cashbook Logo" width="120" height="120">
</p>

<h1 align="center">Cashbook</h1>

<p align="center">
  <strong>Professional Financial Management for Desktop</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#installation">Installation</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#screenshots">Screenshots</a> •
  <a href="#documentation">Documentation</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-3.32.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/python-3.8+-green.svg" alt="Python">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Platform">
  <img src="https://img.shields.io/badge/license-Proprietary-red.svg" alt="License">
</p>

---

## Overview

**Cashbook** is a comprehensive desktop finance application designed for personal and small-business use. Built with Python and featuring a modern GUI, it provides everything you need to manage your finances efficiently.

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   $$$$$$\                      $$\       $$\                    │
│  $$  __$$\                     $$ |      $$ |                   │
│  $$ /  \__| $$$$$$\   $$$$$$$\ $$$$$$$\  $$$$$$$\   $$$$$$\     │
│  $$ |       \____$$\ $$  _____|$$  __$$\ $$  __$$\ $$  __$$\    │
│  $$ |       $$$$$$$ |\$$$$$$\  $$ |  $$ |$$ |  $$ |$$ /  $$ |   │
│  $$ |  $$\ $$  __$$ | \____$$\ $$ |  $$ |$$ |  $$ |$$ |  $$ |   │
│  \$$$$$$  |\$$$$$$$ |$$$$$$$  |$$ |  $$ |$$$$$$$  |\$$$$$$  |   │
│   \______/  \_______|\_______/ \__|  \__|\_______/  \______/    │
│                                                                 │
│              Professional Financial Management                  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Features

### Core Functionality

| Feature | Description |
|---------|-------------|
| **Transaction Management** | Add, edit, delete, split transactions with bulk operations |
| **Multi-Account Support** | Manage unlimited accounts with default account settings |
| **Smart Categories** | Searchable, type-filtered category system |
| **Bank Import** | CSV, Excel, QIF support with intelligent field mapping |
| **Reconciliation** | Electronic bank reconciliation with auto-matching |
| **Multi-Currency** | Full currency support with exchange rate tracking |

### Reporting & Analytics

| Feature | Description |
|---------|-------------|
| **Built-in Reports** | P&L, Balance Sheet, Cash Flow, GST Returns |
| **Custom Reports** | Build your own reports with the report builder |
| **PDF Export** | Professional PDF generation with page numbering |
| **Excel Export** | Formatted spreadsheets with charts |
| **Visualizations** | Interactive charts and dashboards |

### Administration

| Feature | Description |
|---------|-------------|
| **Admin Dashboard** | Real-time system monitoring and statistics |
| **User Management** | Multi-user support with role-based access |
| **Backup System** | Automatic and manual backup with status monitoring |
| **Cloud Integration** | Dropbox, Google Drive, OneDrive support |

---

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Quick Install (Windows PowerShell)

```powershell
# Clone the repository
git clone https://github.com/localseoios/Cashbook
cd Cashbook

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Optional: Install visualization packages
pip install matplotlib pandas openpyxl
```

### Quick Install (macOS/Linux)

```bash
# Clone the repository
git clone https://github.com/localseoios/Cashbook
cd Cashbook

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Optional: Install visualization packages
pip install matplotlib pandas openpyxl
```

---

## Quick Start

### Running the Application

```bash
python main.py
```

### Default Login Credentials

```
┌────────────────────────────────┐
│  Username:  admin              │
│  Password:  admin              │
└────────────────────────────────┘
```

> **Important:** Change the default password after first login!

### First Steps

1. **Login** with default credentials
2. **Create a Company** - Set up your first business entity
3. **Add Accounts** - Create bank accounts, cash accounts, etc.
4. **Import Transactions** - Import from your bank statements
5. **Generate Reports** - View your financial data

---

## Project Structure

```
Cashbook/
├── main.py                 # Application entry point
├── version_info.py         # Version and build information
├── requirements.txt        # Python dependencies
│
├── model/                  # Data models & business logic
│   ├── database.py         # Database operations
│   ├── transaction.py      # Transaction model
│   ├── account.py          # Account model
│   └── ...
│
├── view/                   # GUI components
│   ├── main_app.py         # Main application window
│   ├── admin_frame.py      # Admin dashboard
│   ├── reports_main_frame.py
│   └── ...
│
├── controller/             # Application controllers
│   ├── auth.py             # Authentication
│   └── ...
│
├── utils/                  # Utility functions
│   ├── admin_icons.py      # Icon management
│   ├── pdf_generator.py    # PDF generation
│   └── ...
│
├── resources/              # Static resources
│   ├── admin/              # Admin panel icons
│   ├── icons/              # Application icons
│   └── logo.png            # Application logo
│
└── setup_files/            # Build configuration
    ├── cashbook.spec       # PyInstaller spec
    └── ...
```

---

## What's New in v3.32.0

### Highlights

- **PNG Icon System** - Professional icons for admin dashboard
- **Cross-Platform UI** - Removed emojis for better compatibility
- **PDF Page Numbering** - Correct "Page X of Y" on every page
- **Auto-Naming Exports** - Smart filenames for all exports
- **Performance Monitor** - Real-time system health tracking

### Technical Improvements

- New `AdminIconManager` class for centralized icon handling
- Two-pass PDF rendering for accurate page counts
- Enhanced backup status monitoring
- Improved activity logging system

---

## Building Windows Executable

The project includes GitHub Actions workflow for automated Windows builds:

```bash
# Tag a release to trigger automatic build
git tag v3.32.0
git push origin v3.32.0
```

Or build manually:

```bash
cd setup_files
pyinstaller --clean --noconfirm cashbook.spec
```

---

## Configuration

### Database Files

| File | Purpose |
|------|---------|
| `users.db` | User accounts and authentication |
| `settings.db` | Application settings |
| `admin_settings.db` | Admin configuration |
| `qif_patterns.db` | Import pattern matching |
| `{company}.db` | Company-specific data |

### Environment

The application automatically detects and adapts to:
- Windows 10/11
- macOS 10.14+
- Linux (Ubuntu 20.04+)

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: matplotlib` | `pip install matplotlib` |
| Excel import errors | `pip install pandas openpyxl` |
| Icons not displaying | Ensure `resources/` folder exists |
| Database locked | Close other instances of the app |

---

## Contributing

This is a private repository. For contributors:

1. Branch from `ubuntu` (main branch)
2. Create a feature branch
3. Implement changes with tests
4. Submit a merge request with clear description

---

## Support

- **Documentation:** See `CHANGELOG.md` for detailed history
- **Issues:** Report via GitHub Issues
- **Email:** support@cashbook.app

---

## License

**Proprietary Software** - All rights reserved.

This software is proprietary and confidential. Unauthorized copying, distribution, or use is strictly prohibited.

---

<p align="center">
  <strong>Developed by Akash Hasendra (HMAHD)</strong>
</p>

<p align="center">
  <sub>© 2026 Cashbook Application. All rights reserved.</sub>
</p>
