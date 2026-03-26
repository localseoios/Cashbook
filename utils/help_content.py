#!/usr/bin/env python3
"""Static help content repository for the Cashbook application."""

import logging
from collections import OrderedDict

logger = logging.getLogger(__name__)


class HelpContent:
    """Central repository for all help content including articles, shortcuts,
    guided tour steps, and category definitions."""

    # ---------------------------------------------------------------------------
    # Keyboard shortcuts (original)
    # ---------------------------------------------------------------------------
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

    # ---------------------------------------------------------------------------
    # Extended keyboard shortcuts (new categories)
    # ---------------------------------------------------------------------------
    KEYBOARD_SHORTCUTS_EXTENDED = {
        "Dialogs": [
            {"key": "Tab", "description": "Move to next field", "context": "Any dialog"},
            {"key": "Shift+Tab", "description": "Move to previous field", "context": "Any dialog"},
            {"key": "Enter", "description": "Confirm and save", "context": "Any dialog"},
            {"key": "Escape", "description": "Cancel and close", "context": "Any dialog"},
            {"key": "Ctrl+S", "description": "Save without closing", "context": "Transaction dialog"},
            {"key": "Alt+C", "description": "Open category picker", "context": "Transaction dialog"},
            {"key": "Alt+A", "description": "Open account picker", "context": "Transaction dialog"},
            {"key": "Alt+D", "description": "Open date picker", "context": "Transaction dialog"},
            {"key": "Ctrl+Shift+S", "description": "Add split line", "context": "Split transaction dialog"},
            {"key": "Ctrl+Enter", "description": "Save and create another", "context": "Transaction dialog"},
        ],
        "Reports": [
            {"key": "Ctrl+P", "description": "Print current report", "context": "Report view"},
            {"key": "Ctrl+E", "description": "Export report to file", "context": "Report view"},
            {"key": "Ctrl+Left", "description": "Previous period", "context": "Report view"},
            {"key": "Ctrl+Right", "description": "Next period", "context": "Report view"},
            {"key": "Ctrl+Shift+E", "description": "Export as PDF", "context": "Report view"},
            {"key": "Ctrl+R", "description": "Refresh report data", "context": "Report view"},
            {"key": "Ctrl+G", "description": "Toggle chart/grid view", "context": "Report view"},
        ],
    }

    # ---------------------------------------------------------------------------
    # Help categories
    # ---------------------------------------------------------------------------
    HELP_CATEGORIES = OrderedDict([
        ("getting_started", {"name": "Getting Started", "icon": "[i]", "order": 1}),
        ("transactions", {"name": "Transactions", "icon": "[T]", "order": 2}),
        ("accounts", {"name": "Accounts", "icon": "[A]", "order": 3}),
        ("categories", {"name": "Categories", "icon": "[C]", "order": 4}),
        ("reports", {"name": "Reports", "icon": "[R]", "order": 5}),
        ("import_export", {"name": "Import and Export", "icon": "[IO]", "order": 6}),
        ("invoices", {"name": "Invoices", "icon": "[Inv]", "order": 7}),
        ("budgets", {"name": "Budgets", "icon": "[B]", "order": 8}),
        ("bank_reconciliation", {"name": "Bank Reconciliation", "icon": "[BR]", "order": 9}),
        ("multi_currency", {"name": "Multi-Currency", "icon": "[MC]", "order": 10}),
        ("email", {"name": "Email", "icon": "[E]", "order": 11}),
        ("cloud_sharing", {"name": "Cloud Sharing", "icon": "[CS]", "order": 12}),
        ("settings", {"name": "Settings", "icon": "[S]", "order": 13}),
        ("admin", {"name": "Administration", "icon": "[Ad]", "order": 14}),
    ])

    # ---------------------------------------------------------------------------
    # Help articles -- comprehensive, plain-language documentation
    # ---------------------------------------------------------------------------
    HELP_ARTICLES = {
        # === GETTING STARTED ===
        "getting_started_overview": {
            "id": "getting_started_overview",
            "title": "Getting Started with Cashbook",
            "category": "getting_started",
            "content": (
                "Cashbook is a desktop accounting application that helps you track "
                "income, expenses, and account balances for one or more companies.\n\n"
                "How To Get Started\n"
                "1. Launch the application and log in with your credentials.\n"
                "2. Select or create a company from the company list.\n"
                "3. Set up your chart of accounts (bank accounts, cash, credit cards).\n"
                "4. Add your first transaction using the Add button or Ctrl+N.\n"
                "5. Review the Dashboard to see your financial summary.\n\n"
                "Tips\n"
                "- Use the guided tour (Help > Guided Tour) for a walkthrough.\n"
                "- Press F1 on any screen for context-sensitive help.\n"
                "- Set opening balances on accounts so reports are accurate from day one."
            ),
            "keywords": ["start", "begin", "new", "setup", "first", "tutorial", "overview"],
            "related": ["getting_started_navigation", "accounts_overview"],
            "context_id": "dashboard",
        },
        "getting_started_navigation": {
            "id": "getting_started_navigation",
            "title": "Navigating the Application",
            "category": "getting_started",
            "content": (
                "The main window is divided into a toolbar at the top, a transaction "
                "list in the centre, and a status bar at the bottom.\n\n"
                "How To Navigate\n"
                "1. Use the toolbar buttons to switch between Transactions, Accounts, "
                "Categories, Reports, and Import/Export views.\n"
                "2. Press Ctrl+1 through Ctrl+6 to jump directly to a section.\n"
                "3. Use Ctrl+Tab to cycle between open tabs.\n"
                "4. Double-click any transaction row to open it for editing.\n\n"
                "Tips\n"
                "- The status bar shows helpful hints and the current operation.\n"
                "- Right-click items in lists for a context menu with common actions.\n"
                "- Keyboard shortcuts: Ctrl+1 Dashboard, Ctrl+2 Transactions, "
                "Ctrl+3 Accounts, Ctrl+4 Categories, Ctrl+5 Reports, Ctrl+6 Import/Export."
            ),
            "keywords": ["navigate", "toolbar", "menu", "tabs", "switch", "move"],
            "related": ["getting_started_overview"],
            "context_id": "dashboard",
        },

        # === TRANSACTIONS ===
        "transactions_overview": {
            "id": "transactions_overview",
            "title": "Transaction Management",
            "category": "transactions",
            "content": (
                "Transactions are the core records of money moving in and out of your "
                "accounts.  Each transaction has a date, account, category, amount, and "
                "optional description.\n\n"
                "How To Work with Transactions\n"
                "1. Click Add (or Ctrl+N) to create a new transaction.\n"
                "2. Choose the transaction type: Income, Expense, or Transfer.\n"
                "3. Fill in date, account, category, amount, and description.\n"
                "4. Click Save to record, or Save and New to continue entering.\n"
                "5. To edit, select a row and press Ctrl+U or double-click it.\n"
                "6. To delete, select a row and press Ctrl+D.\n\n"
                "Tips\n"
                "- Use the search bar (Ctrl+F) to filter by date, amount, or keyword.\n"
                "- Click a column header to sort the transaction list.\n"
                "- Reconcile transactions with bank statements using Ctrl+R.\n"
                "- Keyboard: Enter confirms, Escape cancels."
            ),
            "keywords": ["transaction", "add", "edit", "delete", "income", "expense", "transfer"],
            "related": ["transaction_dialog", "split_transaction", "advanced_search"],
            "context_id": "transactions",
        },
        "transaction_dialog": {
            "id": "transaction_dialog",
            "title": "Transaction Entry Dialog",
            "category": "transactions",
            "content": (
                "The transaction dialog is where you enter or edit the details of a "
                "single transaction.\n\n"
                "How To Use the Transaction Dialog\n"
                "1. Select the transaction type (Income, Expense, Transfer) at the top.\n"
                "2. Pick a date using the date field or press Alt+D for the calendar.\n"
                "3. Choose an account from the dropdown or press Alt+A.\n"
                "4. Select a category or press Alt+C to browse categories.\n"
                "5. Enter the amount. Positive values are used for all types.\n"
                "6. Add a description or reference for your records.\n"
                "7. Click Save (or press Enter) to store the transaction.\n\n"
                "Tips\n"
                "- Tab moves to the next field; Shift+Tab moves back.\n"
                "- Press Ctrl+Enter to save and immediately open a new blank dialog.\n"
                "- The dialog remembers the last-used account and category.\n"
                "- Shortcuts: Enter to save, Escape to cancel."
            ),
            "keywords": ["dialog", "entry", "form", "add transaction", "edit transaction"],
            "related": ["transactions_overview", "split_transaction"],
            "context_id": "transaction_dialog",
        },
        "split_transaction": {
            "id": "split_transaction",
            "title": "Split Transactions",
            "category": "transactions",
            "content": (
                "A split transaction lets you divide a single payment across multiple "
                "categories.  For example, a shopping trip receipt that includes both "
                "groceries and household supplies.\n\n"
                "How To Create a Split Transaction\n"
                "1. Open the transaction dialog and press Ctrl+Shift+S, or click the "
                "Split button.\n"
                "2. Enter the total amount in the main amount field.\n"
                "3. Add split lines -- each line has its own category and amount.\n"
                "4. The split total must equal the main transaction amount.\n"
                "5. Save when the totals balance.\n\n"
                "Tips\n"
                "- You can add as many split lines as needed.\n"
                "- Each split line may have its own description.\n"
                "- The remaining unallocated amount is shown as you add lines.\n"
                "- Shortcuts: Ctrl+Shift+S adds a split line inside the dialog."
            ),
            "keywords": ["split", "divide", "multiple categories", "partial"],
            "related": ["transaction_dialog", "category_management"],
            "context_id": "split_transaction",
        },
        "advanced_search": {
            "id": "advanced_search",
            "title": "Advanced Search and Filters",
            "category": "transactions",
            "content": (
                "Advanced search lets you locate transactions using multiple criteria "
                "at once -- date ranges, amount ranges, categories, accounts, and text.\n\n"
                "How To Search\n"
                "1. Press Ctrl+F or click the search icon.\n"
                "2. Enter keywords in the search box for a quick text search.\n"
                "3. Click Advanced to expand filter options.\n"
                "4. Set date range, minimum/maximum amount, account, or category.\n"
                "5. Press Enter or click Search to apply filters.\n"
                "6. Click Clear to remove all filters and show all transactions.\n\n"
                "Tips\n"
                "- Searches match against description, reference, and notes fields.\n"
                "- Combine multiple filters to narrow results precisely.\n"
                "- Filtered results can be exported directly.\n"
                "- Shortcut: Ctrl+F to open, Escape to close the search panel."
            ),
            "keywords": ["search", "filter", "find", "advanced", "date range", "query"],
            "related": ["transactions_overview"],
            "context_id": "advanced_search",
        },

        # === ACCOUNTS ===
        "accounts_overview": {
            "id": "accounts_overview",
            "title": "Account Management",
            "category": "accounts",
            "content": (
                "Accounts represent the places where your money lives -- bank accounts, "
                "cash drawers, credit cards, and more.  Each account has a type, name, "
                "and opening balance.\n\n"
                "How To Manage Accounts\n"
                "1. Navigate to the Accounts view (Ctrl+3).\n"
                "2. Click Add to create a new account and set its type.\n"
                "3. Enter the opening balance so your records match your bank.\n"
                "4. Use Edit to change account details at any time.\n"
                "5. Inactive accounts can be hidden without deleting history.\n\n"
                "Account Types\n"
                "- Asset: Bank accounts, cash, receivables.\n"
                "- Liability: Credit cards, loans, payables.\n"
                "- Equity: Owner capital and retained earnings.\n"
                "- Income: Revenue categories (salary, sales).\n"
                "- Expense: Cost categories (rent, utilities).\n\n"
                "Tips\n"
                "- Set up every real account for a complete financial picture.\n"
                "- Use opening balances so historical reports are accurate.\n"
                "- Reconcile each account monthly against bank statements."
            ),
            "keywords": ["account", "bank", "cash", "credit card", "asset", "liability"],
            "related": ["getting_started_overview", "bank_reconciliation_overview"],
            "context_id": "accounts",
        },

        # === CATEGORIES ===
        "categories_overview": {
            "id": "categories_overview",
            "title": "Understanding Categories",
            "category": "categories",
            "content": (
                "Categories classify your transactions so you can see where money comes "
                "from and where it goes.  Good categories make reports more useful.\n\n"
                "How To Manage Categories\n"
                "1. Navigate to the Categories view (Ctrl+4).\n"
                "2. Click Add to create a new category.\n"
                "3. Choose the category type: Income or Expense.\n"
                "4. Optionally assign a parent category to create a hierarchy.\n"
                "5. Use Edit to rename or reorganise categories.\n\n"
                "Tips\n"
                "- Start with broad categories and add subcategories as needed.\n"
                "- Keep names short and descriptive (e.g., Utilities, Groceries).\n"
                "- Review categories quarterly and merge duplicates.\n"
                "- Categories appear in reports, so plan them around the insights "
                "you need."
            ),
            "keywords": ["category", "classify", "organise", "subcategory", "type"],
            "related": ["category_management", "transactions_overview"],
            "context_id": "categories",
        },
        "category_management": {
            "id": "category_management",
            "title": "Category Management Dialog",
            "category": "categories",
            "content": (
                "The category management dialog lets you add, edit, and reorganise "
                "categories.\n\n"
                "How To Use the Dialog\n"
                "1. Open Categories view and click Add or Edit.\n"
                "2. Enter or modify the category name.\n"
                "3. Select the type (Income or Expense).\n"
                "4. Optionally choose a parent category for nesting.\n"
                "5. Save to apply changes.\n\n"
                "Tips\n"
                "- Renaming a category updates all linked transactions.\n"
                "- Deleting a category requires you to reassign its transactions first.\n"
                "- Drag and drop in the tree view to reorganise hierarchy.\n"
                "- Shortcut: Ctrl+N new category, Ctrl+E edit category."
            ),
            "keywords": ["manage categories", "add category", "edit category", "dialog"],
            "related": ["categories_overview"],
            "context_id": "category_management",
        },

        # === REPORTS ===
        "reports_overview": {
            "id": "reports_overview",
            "title": "Financial Reports",
            "category": "reports",
            "content": (
                "Reports turn your transaction data into useful summaries and charts "
                "so you can understand your financial position.\n\n"
                "Available Reports\n"
                "- Income Statement: Revenue minus expenses over a period.\n"
                "- Balance Sheet: Assets, liabilities, and equity at a point in time.\n"
                "- Cash Flow: Money in and money out grouped by period.\n"
                "- Category Breakdown: Spending by category with percentages.\n"
                "- Period Comparison: Side-by-side comparison of two date ranges.\n\n"
                "How To Generate a Report\n"
                "1. Go to Reports (Ctrl+5).\n"
                "2. Select the report type from the list.\n"
                "3. Choose a date range or comparison periods.\n"
                "4. Click Generate.\n"
                "5. Export to PDF or Excel with Ctrl+E.\n\n"
                "Tips\n"
                "- Use Ctrl+Left/Right to move to the previous or next period quickly.\n"
                "- Toggle between chart and table view with Ctrl+G.\n"
                "- Schedule a monthly review of your Income Statement to catch issues early."
            ),
            "keywords": ["report", "income statement", "balance sheet", "cash flow", "chart"],
            "related": ["transactions_overview"],
            "context_id": "reports",
        },

        # === IMPORT / EXPORT ===
        "import_export_overview": {
            "id": "import_export_overview",
            "title": "Importing and Exporting Data",
            "category": "import_export",
            "content": (
                "Cashbook can import bank statements and export data in several formats "
                "for backup or sharing.\n\n"
                "How To Import\n"
                "1. Go to Import/Export (Ctrl+6).\n"
                "2. Click Import and choose your file (CSV or QIF).\n"
                "3. Map the columns in your file to Cashbook fields.\n"
                "4. Preview the transactions and correct any issues.\n"
                "5. Click Confirm to save the imported transactions.\n\n"
                "How To Export\n"
                "1. Go to Import/Export and click Export.\n"
                "2. Choose the format: CSV, Excel, or PDF.\n"
                "3. Select a date range or specific accounts.\n"
                "4. Choose a destination folder and click Save.\n\n"
                "Tips\n"
                "- Always review imported data before confirming.\n"
                "- Export regularly as an additional backup.\n"
                "- Shortcuts: Ctrl+I import, Ctrl+E export."
            ),
            "keywords": ["import", "export", "csv", "qif", "bank statement", "backup"],
            "related": ["cloud_sharing_overview"],
            "context_id": "import_export",
        },

        # === INVOICES ===
        "invoices_overview": {
            "id": "invoices_overview",
            "title": "Creating and Managing Invoices",
            "category": "invoices",
            "content": (
                "The invoicing module lets you create professional invoices, track "
                "payments, and email invoices to clients.\n\n"
                "How To Create an Invoice\n"
                "1. Open the Invoices section from the toolbar.\n"
                "2. Click New Invoice.\n"
                "3. Select a client or create a new one.\n"
                "4. Add line items with descriptions, quantities, and rates.\n"
                "5. Review totals, taxes, and discounts.\n"
                "6. Save or Save and Email to send immediately.\n\n"
                "Tips\n"
                "- Overdue invoices are highlighted in the invoice list.\n"
                "- Use the email button to resend invoices at any time.\n"
                "- Payments recorded against an invoice update its status automatically."
            ),
            "keywords": ["invoice", "bill", "client", "payment", "send"],
            "related": ["invoice_entry", "invoice_email", "client_management"],
            "context_id": "invoices",
        },
        "invoice_entry": {
            "id": "invoice_entry",
            "title": "Invoice Entry Dialog",
            "category": "invoices",
            "content": (
                "The invoice entry dialog is where you build an individual invoice.\n\n"
                "How To Use the Dialog\n"
                "1. Select the client from the dropdown at the top.\n"
                "2. Set the invoice date and due date.\n"
                "3. Add line items -- each has a description, quantity, unit price, and tax.\n"
                "4. The subtotal, tax, and grand total update automatically.\n"
                "5. Add notes or terms in the notes field.\n"
                "6. Click Save to store the invoice as a draft, or Save and Email.\n\n"
                "Tips\n"
                "- Tab between fields for quick data entry.\n"
                "- You can reorder line items by dragging.\n"
                "- The invoice number is generated automatically but can be overridden."
            ),
            "keywords": ["invoice dialog", "create invoice", "line item", "entry"],
            "related": ["invoices_overview", "client_management"],
            "context_id": "invoice_entry",
        },
        "invoice_email": {
            "id": "invoice_email",
            "title": "Emailing Invoices",
            "category": "invoices",
            "content": (
                "You can email invoices directly from Cashbook if email settings are "
                "configured.\n\n"
                "How To Email an Invoice\n"
                "1. Open the invoice you want to send.\n"
                "2. Click the Email button.\n"
                "3. Review the recipient address, subject, and body.\n"
                "4. The invoice PDF is attached automatically.\n"
                "5. Click Send.\n\n"
                "Tips\n"
                "- Configure your SMTP server under Settings > Email first.\n"
                "- You can customise the email template in email settings.\n"
                "- A sent-date stamp is recorded on the invoice for your reference."
            ),
            "keywords": ["email invoice", "send invoice", "smtp", "pdf attachment"],
            "related": ["invoices_overview", "email_settings"],
            "context_id": "invoice_email",
        },
        "client_management": {
            "id": "client_management",
            "title": "Client Management",
            "category": "invoices",
            "content": (
                "Clients are the people or businesses you invoice. Keeping client "
                "records up to date ensures invoices are addressed correctly.\n\n"
                "How To Manage Clients\n"
                "1. Open the Clients list from the Invoices section.\n"
                "2. Click Add to create a new client.\n"
                "3. Enter name, address, email, phone, and tax ID.\n"
                "4. Save the client record.\n"
                "5. The client is now available in the invoice dialog dropdown.\n\n"
                "Tips\n"
                "- Edit a client record to update all future invoices automatically.\n"
                "- Inactive clients can be hidden without losing historical invoices.\n"
                "- Search clients by name or email using the filter bar."
            ),
            "keywords": ["client", "customer", "contact", "address", "manage clients"],
            "related": ["invoices_overview", "invoice_entry"],
            "context_id": "client_management",
        },

        # === BUDGETS ===
        "budgets_overview": {
            "id": "budgets_overview",
            "title": "Budgets",
            "category": "budgets",
            "content": (
                "Budgets let you set spending targets for each category and track "
                "actual spending against those targets.\n\n"
                "How To Create a Budget\n"
                "1. Open the Budgets section.\n"
                "2. Select the budget period (monthly, quarterly, annual).\n"
                "3. Enter budget amounts for each category.\n"
                "4. Save the budget.\n"
                "5. Review the budget vs. actual report to monitor progress.\n\n"
                "Tips\n"
                "- Start with a few important categories and expand over time.\n"
                "- The progress bar turns red when spending exceeds the budget.\n"
                "- Copy a previous period's budget as a starting point."
            ),
            "keywords": ["budget", "target", "spending limit", "plan", "forecast"],
            "related": ["budget_entry", "reports_overview"],
            "context_id": "budgets",
        },
        "budget_entry": {
            "id": "budget_entry",
            "title": "Budget Entry Dialog",
            "category": "budgets",
            "content": (
                "The budget entry dialog is where you assign amounts to categories "
                "for a given period.\n\n"
                "How To Enter Budget Amounts\n"
                "1. Select the period (e.g., March 2026).\n"
                "2. Each row shows a category with an input field for the amount.\n"
                "3. Enter the maximum you plan to spend in that category.\n"
                "4. The total budget is summed at the bottom.\n"
                "5. Click Save when finished.\n\n"
                "Tips\n"
                "- Leave a category at zero to exclude it from tracking.\n"
                "- Use Tab to move quickly between amount fields.\n"
                "- Compare budgets across periods to spot trends."
            ),
            "keywords": ["budget entry", "budget dialog", "set budget", "amount"],
            "related": ["budgets_overview"],
            "context_id": "budget_entry",
        },

        # === BANK RECONCILIATION ===
        "bank_reconciliation_overview": {
            "id": "bank_reconciliation_overview",
            "title": "Bank Reconciliation",
            "category": "bank_reconciliation",
            "content": (
                "Bank reconciliation is the process of matching your Cashbook records "
                "against your bank statement to ensure they agree.\n\n"
                "How To Reconcile\n"
                "1. Open the Reconciliation view.\n"
                "2. Select the bank account to reconcile.\n"
                "3. Enter the closing balance from your bank statement.\n"
                "4. Tick each transaction that appears on the statement.\n"
                "5. When the difference is zero, click Finish to mark the period as "
                "reconciled.\n\n"
                "Tips\n"
                "- Reconcile at least once a month.\n"
                "- Unmatched items often indicate missed entries or timing differences.\n"
                "- You can un-reconcile a transaction if you made a mistake.\n"
                "- Shortcut: Ctrl+R toggles the reconciled flag on a transaction."
            ),
            "keywords": ["reconcile", "bank statement", "match", "balance", "verify"],
            "related": ["accounts_overview", "transactions_overview"],
            "context_id": "bank_reconciliation",
        },

        # === MULTI-CURRENCY ===
        "multi_currency_overview": {
            "id": "multi_currency_overview",
            "title": "Multi-Currency Transactions",
            "category": "multi_currency",
            "content": (
                "If you deal with more than one currency, Cashbook can track exchange "
                "rates and convert amounts automatically.\n\n"
                "How To Use Multi-Currency\n"
                "1. Enable multi-currency in Settings.\n"
                "2. Set the base (home) currency for your company.\n"
                "3. When adding a transaction, choose the foreign currency.\n"
                "4. Enter the exchange rate or let the app look it up.\n"
                "5. The home-currency equivalent is calculated automatically.\n\n"
                "Tips\n"
                "- Exchange rates are stored per transaction for accurate history.\n"
                "- Reports can show amounts in the base currency or original currency.\n"
                "- Review exchange gains and losses in the dedicated report."
            ),
            "keywords": ["currency", "exchange rate", "foreign", "convert", "multi-currency"],
            "related": ["transactions_overview", "application_settings"],
            "context_id": "multi_currency",
        },

        # === EMAIL ===
        "email_overview": {
            "id": "email_overview",
            "title": "Email Integration",
            "category": "email",
            "content": (
                "Cashbook can send invoices and reports by email using your SMTP "
                "server settings.\n\n"
                "How To Set Up Email\n"
                "1. Go to Settings > Email.\n"
                "2. Enter your SMTP server address and port.\n"
                "3. Provide your email address and password.\n"
                "4. Choose TLS or SSL encryption.\n"
                "5. Send a test email to verify the configuration.\n\n"
                "Tips\n"
                "- Use an app-specific password if your provider supports it.\n"
                "- The test email confirms your settings before you send real mail.\n"
                "- Email templates can be customised in the Email Settings dialog."
            ),
            "keywords": ["email", "smtp", "send", "mail", "server"],
            "related": ["email_settings", "invoice_email"],
            "context_id": "email",
        },
        "email_settings": {
            "id": "email_settings",
            "title": "Email Settings Dialog",
            "category": "email",
            "content": (
                "The email settings dialog configures how Cashbook connects to your "
                "mail server.\n\n"
                "How To Configure\n"
                "1. Open Settings > Email Settings.\n"
                "2. Enter the SMTP host (e.g., smtp.gmail.com).\n"
                "3. Set the port (587 for TLS, 465 for SSL).\n"
                "4. Enter your email address and authentication password.\n"
                "5. Select the encryption method (TLS recommended).\n"
                "6. Click Test to send a verification email.\n"
                "7. Save when the test succeeds.\n\n"
                "Tips\n"
                "- Gmail users should enable 'Less secure apps' or use an app password.\n"
                "- The From name field controls the display name recipients see.\n"
                "- Credentials are stored locally and never transmitted to third parties."
            ),
            "keywords": ["email settings", "smtp config", "mail setup", "password"],
            "related": ["email_overview", "invoice_email"],
            "context_id": "email_settings",
        },

        # === CLOUD SHARING ===
        "cloud_sharing_overview": {
            "id": "cloud_sharing_overview",
            "title": "Cloud Sharing and Collaboration",
            "category": "cloud_sharing",
            "content": (
                "Upload company data to cloud storage and share secure links with "
                "collaborators.\n\n"
                "Supported Providers\n"
                "- Dropbox: Simple file sharing.\n"
                "- Google Drive: Integrated with Google accounts.\n"
                "- OneDrive: Works with Microsoft accounts.\n"
                "- AWS S3: Enterprise-grade object storage.\n\n"
                "How To Share Data\n"
                "1. Export the company data file.\n"
                "2. Click Upload to Cloud and select a provider.\n"
                "3. Authenticate if prompted.\n"
                "4. The file is uploaded and a share link is generated.\n"
                "5. Set link expiry (1 to 365 days) and optional password.\n"
                "6. Copy the link and send it to your collaborator.\n\n"
                "Tips\n"
                "- All uploads use encrypted connections.\n"
                "- Admin-configured API keys mean regular users need no cloud accounts.\n"
                "- Revoke a link at any time from the Cloud Sharing panel.\n"
                "- Shortcuts: Ctrl+U upload to cloud."
            ),
            "keywords": ["cloud", "share", "dropbox", "google drive", "onedrive", "s3", "link"],
            "related": ["import_export_overview"],
            "context_id": "cloud_sharing",
        },

        # === SETTINGS ===
        "settings_overview": {
            "id": "settings_overview",
            "title": "Application Settings",
            "category": "settings",
            "content": (
                "Settings control the appearance and behaviour of Cashbook.\n\n"
                "How To Access Settings\n"
                "1. Open the Settings menu from the toolbar or main menu.\n"
                "2. Adjust options such as date format, currency symbol, and theme.\n"
                "3. Save to apply changes immediately.\n\n"
                "Common Settings\n"
                "- Date format: Choose between DD/MM/YYYY, MM/DD/YYYY, etc.\n"
                "- Currency symbol: Set your local currency symbol.\n"
                "- Theme: Light or dark mode.\n"
                "- Decimal places: Number of decimal places for amounts.\n\n"
                "Tips\n"
                "- Changes take effect immediately after saving.\n"
                "- Company-specific settings override global defaults.\n"
                "- Restore defaults with the Reset button."
            ),
            "keywords": ["settings", "preferences", "config", "date format", "theme", "currency"],
            "related": ["application_settings", "admin_overview"],
            "context_id": "settings",
        },
        "application_settings": {
            "id": "application_settings",
            "title": "Application Settings Dialog",
            "category": "settings",
            "content": (
                "The application settings dialog gathers all configurable options in "
                "one place.\n\n"
                "How To Use the Dialog\n"
                "1. Open Settings > Application Settings.\n"
                "2. Navigate between tabs: General, Display, Data, and Advanced.\n"
                "3. Modify the settings you need.\n"
                "4. Click Apply to save without closing, or OK to save and close.\n\n"
                "Tips\n"
                "- Hover over a setting label for a tooltip explaining it.\n"
                "- The Reset tab button restores that tab to defaults.\n"
                "- Advanced settings are rarely needed for everyday use."
            ),
            "keywords": ["application settings", "dialog", "preferences", "configure"],
            "related": ["settings_overview"],
            "context_id": "application_settings",
        },

        # === ADMIN ===
        "admin_overview": {
            "id": "admin_overview",
            "title": "Administration",
            "category": "admin",
            "content": (
                "The admin panel is available to users with administrator privileges. "
                "It provides user management, company configuration, and system-wide "
                "settings.\n\n"
                "How To Access Admin Features\n"
                "1. Log in with an admin account.\n"
                "2. Click the Admin button on the toolbar.\n"
                "3. Use the tabs to manage Users, Companies, and Global Settings.\n\n"
                "Key Admin Tasks\n"
                "- Create or deactivate user accounts.\n"
                "- Assign user roles and permissions.\n"
                "- Configure cloud storage API keys.\n"
                "- Set company-wide defaults (currency, fiscal year).\n"
                "- View audit logs for compliance.\n\n"
                "Tips\n"
                "- Only admins can see the Admin button.\n"
                "- Use strong passwords and rotate them periodically.\n"
                "- Cloud API keys are encrypted at rest in the settings database."
            ),
            "keywords": ["admin", "administrator", "users", "permissions", "roles", "audit"],
            "related": ["settings_overview"],
            "context_id": "admin",
        },
    }

    # ---------------------------------------------------------------------------
    # Guided tour steps (original, preserved exactly)
    # ---------------------------------------------------------------------------
    GUIDED_TOUR = [
        {
            "step": 1,
            "target": "main_frame",
            "target_selector": "main_frame",
            "title": "Welcome to Cashbook!",
            "content": "Welcome to your financial management center! This is your main workspace where you will manage all your finances.",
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
            "content": (
                "Work faster with shortcuts!\n\n"
                "Essential shortcuts:\n"
                "  Ctrl+N: New transaction\n"
                "  Ctrl+F: Search\n"
                "  Ctrl+S: Save\n"
                "  F1: Help\n"
                "  F5: Refresh\n\n"
                "Press F1 anytime for context help!"
            ),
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
            "content": (
                "Congratulations! You have completed the Cashbook tour.\n\n"
                "You are now ready to:\n"
                "  Add your first transaction\n"
                "  Set up your accounts\n"
                "  Import bank data\n"
                "  Generate reports\n\n"
                "Start by clicking 'Add' to create your first transaction!"
            ),
            "position": "center",
            "highlight": False,
            "special_display": True,
            "completion": True
        }
    ]

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    @classmethod
    def get_article(cls, article_id):
        """Return a single help article by its id, or None."""
        return cls.HELP_ARTICLES.get(article_id)

    @classmethod
    def get_articles_for_category(cls, category_key):
        """Return a list of articles belonging to *category_key*."""
        return [
            a for a in cls.HELP_ARTICLES.values()
            if a["category"] == category_key
        ]

    @classmethod
    def search_articles(cls, query):
        """Return articles whose title, keywords, or content match *query*
        (case-insensitive substring search)."""
        query_lower = query.lower()
        results = []
        for article in cls.HELP_ARTICLES.values():
            if (query_lower in article["title"].lower()
                    or query_lower in article["content"].lower()
                    or any(query_lower in kw for kw in article["keywords"])):
                results.append(article)
        return results

    @classmethod
    def get_context_help(cls, context_id):
        """Return the first article matching *context_id*, or None."""
        for article in cls.HELP_ARTICLES.values():
            if article.get("context_id") == context_id:
                return article
        return None

    @classmethod
    def get_all_shortcuts(cls):
        """Return a merged dict of base and extended keyboard shortcuts."""
        merged = dict(cls.KEYBOARD_SHORTCUTS)
        for cat, items in cls.KEYBOARD_SHORTCUTS_EXTENDED.items():
            merged[cat] = {entry["key"]: entry["description"] for entry in items}
        return merged
