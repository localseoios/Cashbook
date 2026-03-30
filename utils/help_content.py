#!/usr/bin/env python3
"""Static help content repository for the Cashbook application."""

import logging

logger = logging.getLogger(__name__)


class HelpContent:
    """Central repository for all help content"""

    # Keyboard shortcuts
    KEYBOARD_SHORTCUTS = {
        "General": {
            "Ctrl+N": "Create new transaction",
            "Ctrl+S": "Save current changes",
            "Ctrl+F": "Search/Filter transactions",
            "Ctrl+E": "Export data",
            "Ctrl+I": "Import data",
            "F1": "Show help",
            "F5": "Refresh data",
            "Escape": "Close current dialog"
        },
        "Navigation": {
            "Ctrl+1": "Go to Dashboard",
            "Ctrl+2": "Go to Transactions",
            "Ctrl+3": "Go to Accounts",
            "Ctrl+4": "Go to Categories",
            "Ctrl+5": "Go to Reports",
            "Ctrl+6": "Go to Import/Export",
            "Ctrl+Tab": "Switch between tabs",
            "Alt+F4": "Exit application"
        },
        "Transaction Management": {
            "Ctrl+A": "Add new transaction",
            "Ctrl+D": "Delete selected transaction",
            "Ctrl+U": "Edit selected transaction",
            "Ctrl+R": "Reconcile transaction",
            "Ctrl+Shift+S": "Split transaction",
            "Enter": "Confirm transaction entry",
            "Delete": "Delete selected item"
        }
    }

    # Context-sensitive help content
    CONTEXT_HELP = {
        "dashboard": {
            "title": "Dashboard Overview",
            "content": """
The Dashboard provides a comprehensive overview of your financial status:

**Summary Cards**: Quick view of total income, expenses, and balance
**Charts**: Visual representation of your financial data
**Recent Transactions**: Latest transaction activity
**Quick Actions**: Fast access to common operations

**Tips:**
• Use the date range selector to view different periods
• Click on chart segments for detailed breakdowns
• Recent transactions are clickable for quick editing
            """,
            "shortcuts": ["F5: Refresh data", "Ctrl+1: Return to dashboard"]
        },
        "transactions": {
            "title": "Transaction Management",
            "content": """
Manage all your financial transactions in one place:

**Add Transactions**: Record income, expenses, and transfers
**Edit Transactions**: Modify existing transaction details
**Search & Filter**: Find specific transactions quickly
**Categories**: Organize transactions by type
**Accounts**: Track money across different accounts

**Transaction Types:**
• Income: Money coming in (salary, sales, etc.)
• Expense: Money going out (bills, purchases, etc.)
• Transfer: Moving money between accounts

**Tips:**
• Use categories to organize your spending
• Add notes for better record keeping
• Reconcile regularly with bank statements
            """,
            "shortcuts": ["Ctrl+A: Add transaction", "Ctrl+F: Search", "Ctrl+D: Delete"]
        },
        "accounts": {
            "title": "Account Management",
            "content": """
Track your money across different accounts:

**Bank Accounts**: Checking, savings, credit cards
**Business Accounts**: Separate business finances
**Cash Accounts**: Track cash transactions
**Investment Accounts**: Monitor investments

**Account Types:**
• Asset: Things you own (bank accounts, cash)
• Liability: Things you owe (credit cards, loans)
• Equity: Your net worth
• Income: Money sources
• Expense: Money destinations

**Tips:**
• Set up all your real accounts for complete tracking
• Use opening balances to start with current amounts
• Regular reconciliation keeps accounts accurate
            """,
            "shortcuts": ["Ctrl+N: New account", "Ctrl+E: Edit account"]
        },
        "categories": {
            "title": "Category Management",
            "content": """
Organize your transactions with categories:

**Expense Categories**: Housing, food, transportation, entertainment
**Income Categories**: Salary, business income, investments
**Transfer Categories**: Moving money between accounts

**Best Practices:**
• Keep categories simple and consistent
• Use subcategories for detailed tracking
• Review and adjust categories regularly
• Merge similar categories to avoid confusion

**Tips:**
• Start with basic categories and expand as needed
• Use descriptive names that make sense to you
• Consider your reporting needs when creating categories
            """,
            "shortcuts": ["Ctrl+N: New category", "Ctrl+E: Edit category"]
        },
        "reports": {
            "title": "Financial Reports",
            "content": """
Generate insights from your financial data:

**Income Statement**: Revenue and expenses over time
**Balance Sheet**: Assets, liabilities, and equity
**Cash Flow**: Money in and out by period
**Category Reports**: Spending by category
**Period Comparisons**: Compare different time periods

**Report Types:**
• Summary Reports: High-level overviews
• Detailed Reports: Transaction-level data
• Trend Reports: Changes over time
• Comparison Reports: Side-by-side analysis

**Tips:**
• Use date ranges to focus on specific periods
• Export reports for external analysis
• Schedule regular report reviews
• Customize reports for your needs
            """,
            "shortcuts": ["Ctrl+R: Generate report", "Ctrl+E: Export report"]
        },
        "import_export": {
            "title": "Import & Export",
            "content": """
Move data in and out of Cashbook:

**Import Options:**
• Bank statements (CSV, QIF)
• Transaction files
• Company data from other users

**Export Options:**
• Financial reports (PDF, Excel)
• Transaction data (CSV)
• Complete company data for sharing

**Cloud Integration:**
• Upload to Dropbox, Google Drive, OneDrive, AWS S3
• Share with collaborators via secure links
• Automatic backups to cloud storage

**Tips:**
• Map CSV columns correctly during import
• Review imported data before saving
• Use cloud sharing for collaboration
• Regular exports serve as backups
            """,
            "shortcuts": ["Ctrl+I: Import data", "Ctrl+E: Export data", "Ctrl+U: Cloud upload"]
        },
        "cloud_sharing": {
            "title": "Cloud Sharing & Collaboration",
            "content": """
Share your financial data securely:

**Cloud Providers:**
• Dropbox: Simple file sharing
• Google Drive: Integrated with Google Workspace
• OneDrive: Microsoft ecosystem integration
• AWS S3: Enterprise-grade storage

**Share Features:**
• Time-limited share links (1-365 days)
• Password protection options
• Download tracking and analytics
• Access revocation capabilities

**Security:**
• All uploads are encrypted
• Admin-controlled cloud settings
• No user API keys required
• Secure credential management

**Collaboration Workflow:**
1. Export company data
2. Upload to cloud storage
3. Share secure link with collaborators
4. Recipients download and import data
            """,
            "shortcuts": ["Ctrl+S: Share data", "Ctrl+U: Upload to cloud"]
        }
    }

    # Admin panel help content — separate from company-level help
    ADMIN_HELP = {
        "user_management": {
            "title": "User Management",
            "content": """
Managing users in Cashbook:

**Adding Users:**
Use the "Add User" button to create new accounts. Each user needs a unique username and a password. Assign either the Admin or Client role.

**Roles:**
- Admin: Full access to all companies, user management, system settings, and backups
- Client: Access only to assigned companies with permission levels (Owner, Editor, Viewer)

**Company Assignments:**
After creating a user, assign companies via the "Manage Companies" option in the user's context menu (right-click). Set permission levels per company.

**Security:**
- Passwords are hashed with PBKDF2-HMAC-SHA256
- Each user has a unique salt
- Failed login attempts are logged in the audit trail
            """,
        },
        "company_setup": {
            "title": "Company Setup & Management",
            "content": """
Companies in Cashbook represent separate accounting databases:

**Creating Companies:**
Click "New Company" to set up a new company database. Each company gets its own SQLite database file for complete data isolation.

**Company Properties:**
- Name, address, phone, email, TRD number
- Currency code (multi-currency support)
- Category for organization (color-coded)

**Data Management:**
- Export: Create portable .cbx archives with SHA256 integrity verification
- Import: Restore from .cbx files with data validation
- Archive: Move inactive companies to archived state

**Permissions:**
Admin users see all companies. Client users only see companies assigned to them.
            """,
        },
        "backup_restore": {
            "title": "Backup & Restore",
            "content": """
Protect your data with regular backups:

**Creating Backups:**
Click "Backup Now" to create a timestamped ZIP archive containing all databases (users.db, settings.db, and all company .db files).

**Backup Contents:**
- SHA256 integrity hash for verification
- Timestamped filename (cashbook_backup_YYYYMMDD_HHMMSS.zip)
- All user data, company data, and settings

**Restoring:**
Navigate to the Backup section, select a backup from the history list, and click Restore. The system validates ZIP integrity before restoring.

**Best Practices:**
- Back up before major changes (adding/removing companies, bulk imports)
- Keep backups on external storage
- The dashboard shows backup age — keep it under 7 days
            """,
        },
        "system_settings": {
            "title": "System Settings",
            "content": """
Configure Cashbook to your preferences:

**Appearance:**
- Theme: Choose from light and dark themes
- Font family and size
- Window size persistence

**Application Settings:**
- Default currency
- Date format preferences
- Auto-backup settings

**Database Maintenance:**
- Vacuum: Reclaim unused space in databases
- Optimize: Rebuild indexes for better performance
- Repair: Fix corrupted database files

**About Settings Changes:**
Most settings take effect immediately. Theme changes may require navigating to a different section to fully apply.
            """,
        },
        "system_health": {
            "title": "Understanding System Health",
            "content": """
The dashboard health indicators monitor four key areas:

**Database:** Checks connectivity to the users database. "Healthy" means the database responds to queries normally.

**Disk Space:** Monitors available storage. Green (>5GB), Warning (1-5GB), Critical (<1GB).

**Backup:** Tracks how recent your last backup is. Green (<=7 days), Warning (8-30 days), Critical (>30 days or never).

**Performance:** Measures database query response time and system memory. Green (<100ms), Warning (100-500ms), Critical (>500ms).

If any indicator shows Warning or Critical, take action:
- Database issues: Check if .db files are accessible and not corrupted
- Low disk: Free space or move backups to external storage
- Backup overdue: Run a backup immediately
- Performance: Close other applications or restart Cashbook
            """,
        },
    }

    # Combined article index for HelpTooltipManager F1 key flow
    HELP_ARTICLES = {**CONTEXT_HELP, **ADMIN_HELP}

    # Comprehensive guided tour steps with enhanced targeting and visual guidance
    GUIDED_TOUR = [
        {
            "step": 1,
            "target": "main_frame",
            "target_selector": "main_frame",
            "title": "Welcome to Cashbook!",
            "content": "Welcome to your financial management center! This is your main workspace where you'll manage all your finances.",
            "position": "center",
            "highlight": True,
            "highlight_color": "blue"
        },
        {
            "step": 2,
            "target": "toolbar_frame",
            "target_selector": "toolbar_frame",
            "title": "Main Navigation Toolbar",
            "content": "This is your command center! The toolbar contains all major features organized into logical groups for easy access.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "green"
        },
        {
            "step": 3,
            "target": "transaction_group",
            "target_selector": "transaction_group",
            "title": "Transaction Management",
            "content": "Manage your money here! Click 'Add' to create new transactions, 'Edit' to modify existing ones, and 'Delete' to remove entries.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "orange",
            "action_hint": "Try clicking the 'Add' button to create your first transaction!"
        },
        {
            "step": 4,
            "target": "tree",
            "target_selector": "tree",
            "title": "Transaction List",
            "content": "This table shows all your transactions. You can sort by clicking column headers, and double-click any row to edit it.",
            "position": "top",
            "highlight": True,
            "highlight_color": "purple",
            "action_hint": "Double-click any transaction row to edit it quickly!"
        },
        {
            "step": 5,
            "target": "search_button",
            "target_selector": "search_button",
            "title": "Search & Filter",
            "content": "Find transactions quickly! Click the search icon to open the search panel and filter your transactions.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "teal",
            "action_hint": "Click the search icon or press Ctrl+F to search!"
        },
        {
            "step": 6,
            "target": "navigation_group",
            "target_selector": "navigation_group",
            "title": "Navigation Hub",
            "content": "Navigate between sections: Dashboard for overview, Accounts for bank accounts, Categories for organization, and Reports for analysis.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "indigo"
        },
        {
            "step": 7,
            "target": "summary_frame",
            "target_selector": "summary_frame",
            "title": "Financial Summary",
            "content": "Your financial overview at a glance! See total income, expenses, and current balance updated in real-time.",
            "position": "top",
            "highlight": True,
            "highlight_color": "green"
        },
        {
            "step": 8,
            "target": "analysis_group",
            "target_selector": "analysis_group",
            "title": "Reports & Analysis",
            "content": "Generate powerful reports! Create detailed financial reports and view charts to understand your spending patterns.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "red",
            "action_hint": "Click 'Reports' to see your financial trends!"
        },
        {
            "step": 9,
            "target": "import_export_group",
            "target_selector": "import_export_group",
            "title": "Import & Export Data",
            "content": "Connect with your bank! Import bank statements, share data with others, and backup to the cloud.",
            "position": "bottom",
            "highlight": True,
            "highlight_color": "brown",
            "action_hint": "Click 'Import Tx' to import bank statements!"
        },
        {
            "step": 10,
            "target": "help_group",
            "target_selector": "help_group",
            "title": "Help & Support",
            "content": "Need help? Access context-sensitive help, keyboard shortcuts, and take this tour again anytime!",
            "position": "left",
            "highlight": True,
            "highlight_color": "navy",
            "action_hint": "Press F1 anywhere for context help!"
        },
        {
            "step": 11,
            "target": "status_bar",
            "target_selector": "status_bar",
            "title": "Status Information",
            "content": "Stay informed! The status bar shows current operations, tips, and application status.",
            "position": "top",
            "highlight": True,
            "highlight_color": "gray",
            "fallback_instruction": "Look at the bottom of the window for the status bar"
        },
        {
            "step": 12,
            "target": None,
            "target_selector": None,
            "title": "Keyboard Shortcuts",
            "content": "Work faster with shortcuts!\n\nEssential shortcuts:\n• Ctrl+N: New transaction\n• Ctrl+F: Search\n• Ctrl+S: Save\n• F1: Help\n• F5: Refresh\n\nPress F1 anytime for context help!",
            "position": "center",
            "highlight": False,
            "special_display": True,
            "action_hint": "Try pressing Ctrl+N to add a new transaction!"
        },
        {
            "step": 13,
            "target": None,
            "target_selector": None,
            "title": "Tour Complete!",
            "content": "Congratulations! You've completed the Cashbook tour.\n\nYou're now ready to:\n• Add your first transaction\n• Set up your accounts\n• Import bank data\n• Generate reports\n\nStart by clicking 'Add' to create your first transaction!",
            "position": "center",
            "highlight": False,
            "special_display": True,
            "completion": True
        }
    ]
