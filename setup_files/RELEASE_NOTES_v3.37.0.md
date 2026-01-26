# Cashbook v3.37.0 Release Notes
**Release Date:** January 26, 2026
**Build Number:** 2026.01.26.001

---

## Overview

Cashbook v3.37.0 is a major update focusing on UI/UX professional refinements, complete cloud storage implementation, enhanced bank reconciliation system, and major journal entry system overhaul. This release removes decorative emojis for professional desktop standards while preserving functional status indicators.

---

## What's New

### UI/UX Refinements - Professional Desktop Standards (v3.37.0)

**Account Management Frame**
- Removed decorative emojis from title, buttons, and table headings
- Title: "Banking Accounts" (clean, professional)
- Buttons: "New", "Edit", "Delete" with proper styling
- Table headings: ID, Account Number, Account Name, Classification, Type, Currency, Balance
- Close button: Red (DANGER style), right-aligned in header

**Transaction Rules Frame**
- Removed decorative emojis from title, labels, and table headings
- Rule type indicator changed from emoji to text: "Auto" / "Manual"
- Professional button labels: "New", "Edit", "Delete", "Save", "Cancel"
- Test panel buttons: "Test Pattern", "Test All Rules", "Apply to Uncategorized", "Apply All Rules"
- Clean labelframe titles: "Existing Rules", "Rule Editor", "Test & Apply Rules"

**Import Frame**
- Removed decorative emojis from tabs, table headings, and dialogs
- Tab names: "Select File", "Preview", "Field Mapping"
- Preview table headings: Sel, ID, Date, Type, Category, Notes, Income, Expense, Balance
- Duplicate detection dialog: Clean professional headings
- File drop area: Text-based icon replacing emoji

**Preserved Functional Status Indicators**
- Star indicator (⭐) for default account - retained as functional
- Match indicators (✅ MATCH / ❌ NO MATCH) - retained as status
- Checkbox characters (☑/☐) for selection state - retained as functional

### Complete Share Company Data System (v3.36.0)

**Database-Backed Share History**
- All share history stored in SQLite database
- New share_history table with comprehensive audit trail
- New share_access_log table for tracking downloads/views
- Track file size, record counts, data hash for integrity

**Cloud Storage Implementation**
- Full Dropbox integration with chunked uploads
- Full Google Drive integration with OAuth
- Full OneDrive integration with Microsoft Graph API
- Full AWS S3 integration with presigned URLs
- Test connection methods for admin panel validation

**Share History Management**
- Filter by status or method
- Color-coded status display
- Copy share links directly from history
- Revoke access to active shares

### Major Bank Reconciliation System (v3.35.0)

**Cleared/Outstanding Transaction Tracking**
- Mark book transactions as cleared
- Track outstanding checks and deposits in transit
- Visual indicators: ● = cleared, ○ = outstanding

**Reconciliation Features**
- Add adjustments directly during reconciliation
- Outstanding Items Report with aging analysis
- Professional Reconciliation Statement generation
- Reconciliation locking with audit compliance
- Comprehensive audit trail

### Major Journal Entry System (v3.34.0)

**New Features**
- Edit existing journal entries
- Duplicate journal entries with one click
- Create reversal entries
- Journal entry templates
- Draft/Posted status workflow

**Improvements**
- Account dropdown shows account numbers
- Account type hints (Debit/Credit)
- Memo field for additional notes
- Enhanced context menu

---

## Installation

1. Download and extract the ZIP file
2. Run `Cashbook.exe` or `Launch_Cashbook.bat`
3. Default login: `admin` / `admin`

---

## Package Contents

- `Cashbook.exe` - Main application (single executable)
- `resources/` - Icons, images, and admin panel assets
- `*.db` - Database files (users, settings, admin_settings, qif_patterns)
- `RELEASE_NOTES_v3.37.0.md` - This file
- `README.txt` - Quick start guide

---

## System Requirements

- **Operating System:** Windows 10 or later (64-bit)
- **RAM:** 4GB minimum, 8GB recommended
- **Storage:** 500MB free space
- **Display:** 1280x720 minimum resolution

---

## Known Issues

None reported for this version.

---

## Upgrade Notes

- Backup your data before upgrading
- Database migrations are automatic
- Settings are preserved during upgrade

---

## Support

For issues or feature requests, please contact support@cashbook.app

---

© 2026 Cashbook Application. All rights reserved.
