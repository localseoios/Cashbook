# Cashbook v3.32.0 Release Notes
**Release Date:** January 15, 2026
**Build Number:** 2026.01.15.001

---

## Overview

Cashbook v3.32.0 is a major update focusing on UI/UX improvements, cross-platform compatibility, and enhanced admin dashboard functionality. This release removes all emoji characters for better cross-platform support and introduces a comprehensive PNG icon system.

---

## What's New

### Admin Dashboard - PNG Icon Integration
- **14 Professional PNG Icons** added to the admin panel
- Icons automatically resize based on context (navigation, buttons, cards)
- Smooth fallback to Unicode symbols if images unavailable
- Improved visual consistency across all platforms

### Admin Dashboard - Complete Emoji Removal
- Removed ALL emoji characters from the application
- Replaced with cross-platform Unicode text symbols
- Updated 50+ UI locations for consistency
- Better rendering on Windows, macOS, and Linux

### Functionality Enhancements

1. **User Activity Tracking**
   - Real-time tracking of active users
   - Queries audit trail for today's logins
   - Accurate dashboard statistics

2. **Backup Status Monitoring**
   - Automatic backup folder scanning
   - Visual status indicators (Good/Warning/Error)
   - Alerts for backups older than 7/30 days

3. **Performance Monitoring**
   - Database response time measurement
   - Memory usage monitoring (with psutil)
   - System health indicators

### Reports System Improvements

1. **PDF Page Numbering Fix**
   - Correct "Page X of Y" format on every page
   - Two-pass rendering for accurate page counts
   - Print date on every page footer

2. **Auto-Naming Feature**
   - Automatic filename generation for exports
   - Format: `{ReportName}_{CompanyName}_{DateRange}.{ext}`
   - Example: `GST_Return_MyCompany_01Apr24-30Jun24.pdf`

### Chart of Accounts Enhancement
- Account codes with proper formatting (1000, 2000, etc.)
- Statistics summary in report header
- Improved categorization display

---

## Technical Changes

### New Files
- `utils/admin_icons.py` - Centralized icon management system
- `resources/admin/*.png` - 14 professional icons

### Modified Files
- `view/admin_frame.py` - Complete UI overhaul
- `view/reports_main_frame.py` - PDF and export improvements
- `utils/activity_logger.py` - Unicode symbol support
- `main.py` - Application icon support
- `version_info.py` - Version 3.32.0

### Icon System
| Icon | Size (Nav) | Size (Button) | Size (Card) |
|------|------------|---------------|-------------|
| dashboard | 20x20 | 16x16 | 24x24 |
| users | 20x20 | 16x16 | 24x24 |
| company | 20x20 | 16x16 | 24x24 |
| settings | 20x20 | 16x16 | 24x24 |
| backup | 20x20 | 16x16 | 24x24 |
| help | 20x20 | 16x16 | 24x24 |
| add | 20x20 | 16x16 | 24x24 |
| edit | 20x20 | 16x16 | 24x24 |
| delete | 20x20 | 16x16 | 24x24 |
| search | 20x20 | 16x16 | 24x24 |
| save | 20x20 | 16x16 | 24x24 |
| refresh | 20x20 | 16x16 | 24x24 |
| export | 20x20 | 16x16 | 24x24 |
| import | 20x20 | 16x16 | 24x24 |

---

## System Requirements

### Minimum Requirements
- **OS:** Windows 10/11, macOS 10.14+, Linux (Ubuntu 20.04+)
- **RAM:** 4 GB
- **Disk Space:** 500 MB
- **Display:** 1024x768 resolution

### Recommended Requirements
- **RAM:** 8 GB
- **Disk Space:** 1 GB
- **Display:** 1920x1080 resolution

### Dependencies
- Python 3.8+ (bundled in executable)
- SQLite 3.x (bundled)
- All required libraries included in distribution

---

## Installation

### Windows
1. Download `Cashbook.exe` from the release
2. Run the executable - no installation required
3. Windows may show a security warning on first run - click "More info" then "Run anyway"

### First Run
- Default admin credentials: `admin` / `admin`
- Change password immediately after first login
- Create your first company database

---

## Upgrade Notes

### From v3.31.x
- Direct upgrade supported
- All settings and data preserved
- New icons will appear automatically

### From v3.30.x or earlier
- Database migration automatic
- Backup recommended before upgrade
- Check admin dashboard after upgrade

---

## Known Issues

1. **macOS Dock Icon:** Custom dock icon requires app bundling (.app)
2. **High-DPI Displays:** Some icons may appear small on 4K displays

---

## Bug Fixes

- Fixed PDF page numbering showing "Page 1 of 1" on last page
- Fixed emoji rendering issues on Windows
- Fixed activity indicator colors
- Fixed backup status detection
- Fixed performance monitoring accuracy

---

## Changelog Summary

| Version | Date | Changes |
|---------|------|---------|
| 3.32.0 | Jan 15, 2026 | PNG icon integration |
| 3.31.0 | Jan 15, 2026 | Complete emoji removal, functionality enhancements |
| 3.30.0 | Jan 15, 2026 | Icon system overhaul |
| 3.29.0 | Jan 15, 2026 | PDF page numbering fix |
| 3.28.0 | Jan 15, 2026 | Report auto-naming feature |

---

## Support

- **Email:** support@cashbook.app
- **Documentation:** https://docs.cashbook.app
- **Issues:** Report bugs through the application's Help menu

---

## Credits

**Developed by:** Akash Hasendra (HMAHD)
**Company:** Cashbook Development Team
**Copyright:** © 2026 Cashbook Application

---

*Thank you for using Cashbook!*
