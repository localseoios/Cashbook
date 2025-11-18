# Cashbook v3.13.25 - Release Notes

**Release Date:** November 16, 2025  
**Build Number:** 2025.11.16.001  
**Version:** 3.13.25

---

## 🎉 What's New

### Account Management Enhancements

#### Quick Account Switcher
- **NEW:** Inline account filter in transaction controls
- Added "Change Account:" dropdown next to Category/Type/Status filters
- Now 4 dropdowns in transaction controls for quick filtering
- Auto-filters transactions instantly when account is selected
- Dropdown width: 18 characters for better visibility
- Seamless integration with existing filter system

#### Modern Table Styling
- **ENHANCED:** Account Management table now matches Category Management design
- Row height: 25px for better readability
- Header background: #f8f9fa (light gray)
- Header text: #495057 (dark gray), bold font
- Selection colors: #e3f2fd background with #1976d2 text
- Alternating row colors: white and #f8f9fa
- Added emoji icons to column headers:
  - 🆔 ID
  - 🔢 Account Number
  - 💼 Account Name
  - 📊 Classification
  - 🏷️ Account Type
  - 💰 Currency
  - 💵 Current Balance

#### Default Account Feature
- **NEW:** Set a default account that auto-loads when opening company
- Right-click context menu options:
  - "Set as Default Account"
  - "Clear Default Account"
- Visual indicator: ⭐ gold star with golden background (#fffbea)
- Dark text (#333333) for excellent contrast
- Auto-loads default account transactions on company open
- Status shows "(Default)" in dropdown

#### Auto-Show/Hide Details Panel
- **IMPROVED:** Smart panel visibility in Account & Category Management
- Removed manual toggle button for cleaner interface
- Details panel automatically shows when:
  - User clicks "➕ Add Account/Category"
  - User clicks "✏️ Edit Account/Category"
- Details panel automatically hides when:
  - User clicks "Cancel" button
  - User clicks "Save" button (after successful save)
- Panel initially hidden for maximum table space
- Does not interfere with Add/Edit/Delete button functionality

---

## 🐛 Bug Fixes

### Import & Transaction Fixes

#### Double Account Selection Bug
- **FIXED:** Removed redundant account selection inside import loop
- Account selection dialog now appears only once
- Import proceeds immediately after account selection
- Enhanced account selection dialog with:
  - Double-click to select account
  - Enter key to confirm selection
  - Escape key to cancel
  - First account pre-selected by default

#### Invalid Column Index Error
- **FIXED:** Removed reference to non-existent "selected" column
- Fixed `reconfigure_tree_columns()` method in company_frame.py
- Now only configures 8 existing columns
- Eliminated debug error message

#### Cascade Delete for Accounts
- **ENHANCED:** Safe account deletion with transaction cleanup
- Added `cascade=True` parameter (default)
- Automatically deletes all associated transactions
- Enhanced confirmation dialog shows transaction count
- Clear warning when account has transactions
- Success message with number of transactions deleted

---

## 🔧 Technical Improvements

### ttkbootstrap Compatibility
- **FIXED:** Corrected widget naming conventions
- Changed all `ttk.PanedWindow` → `ttk.Panedwindow` (lowercase 'w')
- Fixed in 5 files:
  - view/reconciliation_frame.py
  - view/rules_frame.py
  - view/charts_frame.py
  - view/reports_frame.py
  - view/components/custom_report_builder.py
- Resolved `AttributeError: module 'ttkbootstrap' has no attribute 'PanedWindow'`

### matplotlib Dependency
- **ADDED:** Installed matplotlib 3.10.7 for visualization features
- Dependencies installed:
  - contourpy 1.3.3
  - cycler 0.12.1
  - fonttools 4.60.1
  - kiwisolver 1.4.9
  - packaging 25.0
  - pyparsing 3.2.5
- Fixed `ModuleNotFoundError: No module named 'matplotlib'`
- Enables Charts Dashboard and all visualization features

### Code Cleanup
- **REMOVED:** Unused account switcher code
- Removed standalone account switcher frame
- Removed `create_quick_account_switcher()` method
- Removed all `account_status_label` references
- Simplified `on_quick_account_change()` method

---

## 📝 Files Modified

- `view/company_frame.py` - Account switcher, default account loading
- `view/account_management_frame.py` - Styling, auto-show/hide panel
- `view/category_management_frame.py` - Auto-show/hide panel
- `model/account.py` - Cascade delete, default account methods
- `view/reconciliation_frame.py` - PanedWindow fix
- `view/rules_frame.py` - PanedWindow fix
- `view/charts_frame.py` - PanedWindow fix
- `view/reports_frame.py` - PanedWindow fix
- `view/components/custom_report_builder.py` - PanedWindow fix
- `version_info.py` - Version update to 3.13.25
- `setup_files/file_version_info.txt` - Version update

---

## 🎨 User Experience Improvements

- Cleaner, more professional interface across all management screens
- Consistent modern styling with proper spacing and colors
- Intuitive auto-show/hide behavior for details panels
- Quick account switching without leaving transaction view
- Safe account deletion with cascade option
- Default account for faster workflow
- Real-time dropdown updates
- All visualization features now functional

---

## 📋 System Requirements

- **Operating System:** Windows 10 or later (64-bit)
- **Processor:** Intel Core i5 or equivalent
- **RAM:** 4 GB minimum (8 GB recommended)
- **Disk Space:** 200 MB for installation + space for databases
- **Display:** 1366x768 or higher resolution

---

## 🚀 Installation Instructions

### For New Users
1. Extract the Cashbook folder to your desired location
2. Double-click Cashbook.exe to start the application
3. Follow the setup wizard to create your first company

### For Existing Users (Upgrading)
1. **IMPORTANT:** Backup your current Cashbook folder
2. Extract the new version to a new location
3. Copy your company database files (*.db) from old folder to new folder
4. Run Cashbook.exe to start using the new version

---

## ⚠️ Known Issues

None reported at this time.

---

## 📞 Support

For issues or questions:
1. Check the README.txt file
2. Review the CHANGELOG.md for detailed change history
3. Ensure all database files are present in the folder

---

**© 2025 Cashbook Application. All rights reserved.**

