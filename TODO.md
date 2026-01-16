# Cashbook - Future Enhancements TODO

## Financial Year Configuration (Priority: High)

### Problem
- Current system uses calendar year (Jan-Dec) for "This Year" preset
- Accounting software needs configurable financial year (e.g., Apr-Mar for NZ/AU)
- When transactions exist in different year than system date, reports show empty

### Proposed Solution

**1. Company Settings - Financial Year Start Month**
```
Location: Settings > Company > Financial Year
Options: January, February, March, April (default for NZ), etc.
Storage: company_settings table or config file
```

**2. Smart Period Presets**
| Preset | Current Behavior | Proposed Behavior |
|--------|------------------|-------------------|
| Current FY | Calendar year 2026 | Apr 2025 - Mar 2026 (configurable) |
| Previous FY | Calendar year 2025 | Apr 2024 - Mar 2025 |
| This Quarter | Q1 2026 (Jan-Mar) | Q4 FY (Jan-Mar if Apr start) |

**3. Database Changes**
```sql
-- Add to company_settings or create new table
ALTER TABLE company_settings ADD COLUMN financial_year_start_month INTEGER DEFAULT 4;
-- 1=January, 4=April (NZ/AU), 7=July (AU alternate)
```

**4. Implementation Steps**
- [ ] Add financial_year_start_month to company settings
- [ ] Create settings UI for financial year configuration
- [ ] Modify `_get_date_range()` to use financial year logic
- [ ] Update period presets to show actual date ranges
- [ ] Add "Detect from transactions" auto-configuration option

### References
- NZ IRD Financial Year: 1 April - 31 March
- AU ATO Financial Year: 1 July - 30 June
- UK HMRC Financial Year: 6 April - 5 April

---

## Report UI Enhancements (Priority: Medium)

### Sidebar Improvements
- [ ] Add hover states to report buttons
- [ ] Show report description tooltip on hover
- [ ] Add icons to each report type
- [ ] Highlight currently selected report more prominently

### Empty State Design
- [ ] Design proper empty state when no transactions found
- [ ] Show helpful message with suggested actions
- [ ] Display transaction date range available in system

### Export Button Redesign
- [ ] Combine Print and Export into single dropdown
- [ ] Or make Export button more clearly a dropdown menu
- [ ] Add keyboard shortcuts for common exports

---

## Date Format Standardization

### Current Issue
- Mixed date formats across the application
- Need consistent DD/MM/YYYY format (NZ/AU/UK standard)

### Implementation
- [ ] Create central date formatting utility
- [ ] Update all date displays to use DD/MM/YYYY
- [ ] Ensure date inputs accept DD/MM/YYYY
- [ ] Calendar picker should default to correct format

---

## Distribution & Packaging (Priority: Low)

### Windows Installer (NSIS/Inno Setup)
- [ ] Create professional Windows installer using NSIS or Inno Setup
- [ ] Auto-install to Program Files with proper shortcuts
- [ ] Add Start Menu and Desktop shortcuts
- [ ] Include uninstaller
- [ ] Handle database file placement in AppData
- [ ] Code signing certificate for trusted installation
- [ ] Auto-update mechanism (optional)

### Benefits
- Single `.exe` installer instead of ZIP extraction
- Professional appearance for clients
- Proper Windows integration (Add/Remove Programs)
- Can handle first-run setup and migrations

### Resources
- Inno Setup: https://jrsoftware.org/isinfo.php
- NSIS: https://nsis.sourceforge.io/

---

## Google Drive Auto-Upload (Priority: Low)

- [ ] Set up Google Cloud service account for CI/CD
- [ ] Configure GitHub secrets for GDrive credentials
- [ ] Enable automatic upload of release ZIP to shared folder
- [ ] Create shareable link for client distribution

---

## Notes

- Financial year feature is critical for accounting compliance
- Should be implemented before next major release
- Consider migration path for existing users
