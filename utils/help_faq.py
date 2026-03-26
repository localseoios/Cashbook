"""
Help FAQ & Troubleshooting - Frequently asked questions and diagnostic guides
Provides organized FAQ entries and step-by-step troubleshooting for common issues.
"""
import logging

logger = logging.getLogger(__name__)


# FAQ entries organized by topic
FAQ_ENTRIES = {
    "Getting Started": [
        {
            "question": "How do I create my first company?",
            "answer": (
                "Go to the Admin panel and click 'Add Company'. Enter the company name, "
                "financial year start date, and base currency. The application will create "
                "a dedicated database file for the company and set up the default chart of "
                "accounts automatically."
            ),
            "related_article": "getting_started_company",
        },
        {
            "question": "How do I add bank accounts?",
            "answer": (
                "Open the company you want to work with, then navigate to Settings > "
                "Bank Accounts. Click 'Add Account' and fill in the account name, account "
                "number, bank name, and opening balance. You can add as many accounts as "
                "needed for cash, savings, and current accounts."
            ),
            "related_article": "getting_started_accounts",
        },
        {
            "question": "What is the chart of accounts?",
            "answer": (
                "The chart of accounts is a structured list of all financial categories "
                "used to classify your transactions. It includes income categories (such as "
                "Sales, Interest), expense categories (such as Rent, Utilities), asset "
                "accounts, and liability accounts. You can customise it under Settings > "
                "Chart of Accounts to match your business needs."
            ),
            "related_article": "getting_started_chart",
        },
        {
            "question": "How do I set up multiple users?",
            "answer": (
                "From the Admin panel, go to User Management. Click 'Add User' and enter "
                "a username and password. You can assign roles such as Admin or Standard "
                "User. Standard users have restricted access to sensitive settings and "
                "administrative functions."
            ),
            "related_article": "getting_started_users",
        },
        {
            "question": "How do I switch between companies?",
            "answer": (
                "Use the company selector dropdown at the top of the main window, or "
                "return to the Admin panel and select a different company from the list. "
                "Each company has its own independent database, so switching companies "
                "loads a completely separate set of transactions and settings."
            ),
            "related_article": None,
        },
    ],
    "Transactions": [
        {
            "question": "How do I record income?",
            "answer": (
                "Navigate to the Transactions view and click 'Add Transaction'. Select "
                "'Receipt' as the transaction type, choose the bank account receiving the "
                "funds, enter the amount, date, and select the appropriate income category "
                "from the chart of accounts. Add a reference or description for your records."
            ),
            "related_article": "transactions_income",
        },
        {
            "question": "How do I record an expense or payment?",
            "answer": (
                "In the Transactions view, click 'Add Transaction' and select 'Payment' "
                "as the transaction type. Choose the bank account the money is leaving, "
                "enter the amount, date, and assign the correct expense category. You can "
                "also attach a reference number for the cheque or payment."
            ),
            "related_article": "transactions_expense",
        },
        {
            "question": "How do I split a transaction across multiple categories?",
            "answer": (
                "When adding or editing a transaction, click the 'Split' button to divide "
                "the amount across multiple categories. Enter each category and its portion "
                "of the total. The split amounts must add up to the full transaction amount. "
                "This is useful for payments that cover several expense types."
            ),
            "related_article": "transactions_split",
        },
        {
            "question": "Can I edit or delete old transactions?",
            "answer": (
                "Yes. Select the transaction in the list and click 'Edit' to modify its "
                "details or 'Delete' to remove it. Note that editing or deleting transactions "
                "in a reconciled period may affect your reconciliation status. The application "
                "will warn you if the transaction falls within a reconciled period."
            ),
            "related_article": "transactions_edit",
        },
        {
            "question": "How do I search for a specific transaction?",
            "answer": (
                "Use the search bar at the top of the Transactions view. You can search by "
                "description, reference number, or amount. You can also use the date filter "
                "and category filter to narrow down results. The treeview will update in "
                "real time as you type."
            ),
            "related_article": None,
        },
    ],
    "Reports": [
        {
            "question": "How do I generate an income statement?",
            "answer": (
                "Go to the Reports section and select 'Income Statement' (also known as "
                "Profit and Loss). Choose the date range you want to report on and click "
                "'Generate'. The report will show all income and expense totals for that "
                "period, grouped by category, with a net profit or loss at the bottom."
            ),
            "related_article": "reports_income_statement",
        },
        {
            "question": "Can I compare two periods side by side?",
            "answer": (
                "Yes. When generating a report, enable the 'Comparison' option and select "
                "a second date range. The report will display both periods in adjacent "
                "columns along with the variance between them, making it easy to spot "
                "trends and changes."
            ),
            "related_article": "reports_comparison",
        },
        {
            "question": "How do I export reports to PDF or Excel?",
            "answer": (
                "After generating any report, click the 'Export' button in the toolbar. "
                "Choose your preferred format: PDF for a print-ready document or Excel "
                "for further analysis in a spreadsheet application. The exported file will "
                "be saved to your chosen location."
            ),
            "related_article": "reports_export",
        },
        {
            "question": "What does the Trial Balance show?",
            "answer": (
                "The Trial Balance lists every account in your chart of accounts along "
                "with its debit or credit balance for the selected period. It is used to "
                "verify that total debits equal total credits, which confirms that your "
                "books are in balance."
            ),
            "related_article": "reports_trial_balance",
        },
    ],
    "Import/Export": [
        {
            "question": "What file formats are supported for import?",
            "answer": (
                "The application supports CSV (comma-separated values) and Excel (.xlsx) "
                "files for importing transactions. CSV files must use UTF-8 encoding for "
                "best results. Each row in the file should represent one transaction with "
                "columns for date, description, amount, and optionally a category."
            ),
            "related_article": "import_formats",
        },
        {
            "question": "Why does my CSV import fail?",
            "answer": (
                "Common reasons for CSV import failure include: incorrect date format "
                "(check that dates match the format specified in Settings), missing required "
                "columns (date and amount are mandatory), extra header rows or footer rows "
                "in the file, non-numeric characters in amount fields, or incorrect file "
                "encoding. Open the file in a text editor to inspect its contents."
            ),
            "related_article": "import_csv_troubleshoot",
        },
        {
            "question": "How do I map columns during import?",
            "answer": (
                "During the import process, the column mapping screen lets you match each "
                "column in your file to the corresponding field in the application. Use the "
                "dropdown next to each detected column header to assign it to Date, "
                "Description, Amount, Reference, or Category. Unmapped columns will be "
                "ignored."
            ),
            "related_article": "import_mapping",
        },
        {
            "question": "How do I export my data for backup?",
            "answer": (
                "Go to Settings > Backup and click 'Export Backup'. This creates a copy "
                "of your company database file. You can also export individual reports or "
                "transaction lists to CSV or Excel from their respective views using the "
                "'Export' button."
            ),
            "related_article": "export_backup",
        },
    ],
    "Invoicing": [
        {
            "question": "How do I create an invoice?",
            "answer": (
                "Navigate to the Invoicing section and click 'New Invoice'. Select the "
                "customer, enter the invoice date and due date, then add line items with "
                "descriptions, quantities, and unit prices. The total will be calculated "
                "automatically. Click 'Save' to store the invoice or 'Save and Send' to "
                "email it directly."
            ),
            "related_article": "invoicing_create",
        },
        {
            "question": "How do I track payments against invoices?",
            "answer": (
                "When you receive a payment, open the invoice and click 'Record Payment'. "
                "Enter the amount received and the date. Partial payments are supported. "
                "The invoice status will update automatically to 'Paid' or 'Partially Paid'. "
                "You can also match bank transactions to invoices from the Transactions view."
            ),
            "related_article": "invoicing_payments",
        },
        {
            "question": "Can I email invoices directly from the application?",
            "answer": (
                "Yes, provided you have configured your email settings under Settings > "
                "Email Configuration. Once set up, you can email invoices as PDF attachments "
                "directly to your customers. The email body will use your customisable "
                "template."
            ),
            "related_article": "invoicing_email",
        },
        {
            "question": "How do I customise my invoice template?",
            "answer": (
                "Go to Settings > Invoice Template. You can add your company logo, adjust "
                "the layout, change colours, and edit the default text for terms and "
                "conditions, payment instructions, and footer notes. Changes apply to all "
                "new invoices generated after saving."
            ),
            "related_article": "invoicing_template",
        },
    ],
    "Bank Reconciliation": [
        {
            "question": "What is bank reconciliation?",
            "answer": (
                "Bank reconciliation is the process of matching the transactions in your "
                "cashbook against your actual bank statement. This ensures that every "
                "deposit and withdrawal recorded in the application corresponds to a real "
                "bank transaction, helping you identify missing entries, duplicates, or "
                "errors."
            ),
            "related_article": "reconciliation_overview",
        },
        {
            "question": "How do I reconcile my bank account?",
            "answer": (
                "Go to the Bank Reconciliation view, select the bank account, and enter "
                "the closing balance and date from your bank statement. The application "
                "will display all unreconciled transactions. Tick each transaction that "
                "appears on your statement. When the difference shows zero, click "
                "'Complete Reconciliation' to finalise."
            ),
            "related_article": "reconciliation_howto",
        },
        {
            "question": "What if my balance does not match after reconciliation?",
            "answer": (
                "If the difference is not zero, check for: transactions recorded in the "
                "cashbook but not yet on the bank statement (outstanding items), "
                "transactions on the bank statement that have not been entered in the "
                "cashbook (missing entries), amount discrepancies where the recorded value "
                "differs from the bank, or duplicate entries. Review each unmatched item "
                "carefully."
            ),
            "related_article": "reconciliation_mismatch",
        },
        {
            "question": "Can I undo a completed reconciliation?",
            "answer": (
                "Yes. Open the Bank Reconciliation view, select the account, and click "
                "'View History'. Find the reconciliation you want to reverse and click "
                "'Undo'. This will mark all transactions from that reconciliation as "
                "unreconciled again so you can re-reconcile them."
            ),
            "related_article": None,
        },
    ],
    "Settings": [
        {
            "question": "How do I change the date format?",
            "answer": (
                "Go to Settings > General and look for the Date Format option. Choose "
                "from the available formats such as DD/MM/YYYY, MM/DD/YYYY, or "
                "YYYY-MM-DD. The change will apply throughout the application, including "
                "transaction lists, reports, and imported data parsing."
            ),
            "related_article": "settings_date_format",
        },
        {
            "question": "How do I set up email for sending invoices?",
            "answer": (
                "Navigate to Settings > Email Configuration. Enter your SMTP server "
                "address, port number, username, and password. For Gmail, use "
                "smtp.gmail.com on port 587 with an app-specific password. Click 'Test "
                "Connection' to verify your settings before saving."
            ),
            "related_article": "settings_email",
        },
        {
            "question": "How do I change the default currency?",
            "answer": (
                "Open Settings > General and find the Currency option. Select your "
                "preferred currency from the list. This sets the currency symbol and "
                "decimal formatting used across the application. For multi-currency "
                "support, enable the Multi-Currency option and configure exchange rates "
                "under Settings > Currencies."
            ),
            "related_article": "settings_currency",
        },
        {
            "question": "How do I create a backup of my data?",
            "answer": (
                "Go to Settings > Backup. Click 'Create Backup' to save a timestamped "
                "copy of all your company databases and settings. Choose a safe location "
                "such as an external drive or cloud-synced folder. It is recommended to "
                "back up regularly, especially before major changes."
            ),
            "related_article": "settings_backup",
        },
    ],
}

# Troubleshooting guides
TROUBLESHOOTING_GUIDES = {
    "csv_import_failure": {
        "title": "CSV Import Fails or Shows Errors",
        "symptoms": (
            "Import process stops with an error message, rows are skipped, or the "
            "imported data appears garbled or misaligned."
        ),
        "steps": [
            "Open the CSV file in a plain text editor (not Excel) and verify it is "
            "comma-delimited with consistent columns on every row.",
            "Check that the first row contains column headers and that there are no "
            "extra blank rows at the top or bottom of the file.",
            "Verify that all date values use the same format and that the format "
            "matches the one configured in Settings > General > Date Format.",
            "Ensure amount fields contain only numbers, decimal points, and optional "
            "minus signs. Remove any currency symbols, spaces, or thousand separators.",
            "Save the file with UTF-8 encoding. In most text editors this is available "
            "under Save As > Encoding.",
            "Re-attempt the import. On the column mapping screen, double-check that "
            "each column is mapped to the correct field.",
            "If specific rows fail, note the row numbers from the error log and inspect "
            "those rows for unusual characters or formatting.",
        ],
        "category": "Import/Export",
        "related_article": "import_csv_troubleshoot",
    },
    "reconciliation_mismatch": {
        "title": "Bank Balance Does Not Match After Reconciliation",
        "symptoms": (
            "The reconciliation difference is not zero even after ticking all visible "
            "transactions. The closing balance does not agree with the bank statement."
        ),
        "steps": [
            "Confirm that the closing balance you entered matches the exact figure on "
            "your bank statement, including cents.",
            "Check for outstanding cheques or deposits that appear in the cashbook but "
            "have not yet cleared at the bank.",
            "Look for transactions on the bank statement that have not been entered in "
            "the cashbook, such as bank fees, interest, or direct debits.",
            "Verify that no transaction amounts were entered incorrectly by comparing "
            "each ticked item against the bank statement line by line.",
            "Check whether any transactions were duplicated in the cashbook. Sort by "
            "amount to find potential duplicates quickly.",
            "Review the opening balance for the reconciliation period. If the previous "
            "reconciliation was incorrect, the current one will carry forward the error.",
            "If the difference is small and cannot be traced, consider creating an "
            "adjustment entry to correct the discrepancy, clearly noting the reason.",
        ],
        "category": "Bank Reconciliation",
        "related_article": "reconciliation_mismatch",
    },
    "report_discrepancy": {
        "title": "Report Numbers Look Wrong or Do Not Add Up",
        "symptoms": (
            "Totals on the income statement or trial balance are unexpected, categories "
            "show incorrect amounts, or the report does not match manual calculations."
        ),
        "steps": [
            "Verify the date range selected for the report. An incorrect start or end "
            "date is the most common cause of unexpected totals.",
            "Check that all transactions for the period have been entered. Look for "
            "any transactions saved as drafts that have not been posted.",
            "Confirm that transactions are assigned to the correct categories. A "
            "misclassified transaction will appear under the wrong heading.",
            "If using accrual-based reporting, ensure that income and expenses are "
            "recorded in the period they were earned or incurred, not when cash moved.",
            "Look for reversed or voided transactions that may be offsetting real values.",
            "Regenerate the report after making any corrections to see updated figures.",
        ],
        "category": "Reports",
        "related_article": "reports_troubleshoot",
    },
    "login_issues": {
        "title": "Cannot Log In or Forgot Password",
        "symptoms": (
            "The login screen rejects your credentials, displays an error, or you have "
            "forgotten your password and cannot access the application."
        ),
        "steps": [
            "Double-check that you are entering the correct username. Usernames are "
            "case-sensitive.",
            "Verify that the Caps Lock key is not enabled, as passwords are also "
            "case-sensitive.",
            "If you have forgotten your password, ask an administrator to reset it "
            "from the Admin panel under User Management.",
            "If you are the only administrator and have forgotten the password, locate "
            "the users.db file in the application directory. A database tool can be "
            "used to reset the password hash, but exercise caution.",
            "Ensure the users.db file exists in the application directory and has not "
            "been moved, renamed, or corrupted.",
            "If the error mentions a database lock, close any other instances of the "
            "application that may be running and try again.",
        ],
        "category": "Getting Started",
        "related_article": "getting_started_users",
    },
    "backup_restore": {
        "title": "Backup or Restore Problems",
        "symptoms": (
            "Backup creation fails, restore does not complete, or restored data appears "
            "incomplete or outdated."
        ),
        "steps": [
            "Ensure you have write permissions to the backup destination folder. Try "
            "saving to a different location such as your Desktop.",
            "Check that there is sufficient disk space available for the backup file.",
            "Close all other programs that might have the database files open, as locked "
            "files cannot be copied.",
            "When restoring, verify that the backup file is a valid database by checking "
            "its file extension and size. A zero-byte file indicates a corrupt backup.",
            "Always close the application before restoring from a backup to avoid "
            "conflicts with open database connections.",
            "After restoring, reopen the application and verify that your transactions "
            "and settings are intact.",
            "Keep multiple dated backups so that you can fall back to an earlier version "
            "if the most recent backup is corrupt.",
        ],
        "category": "Settings",
        "related_article": "settings_backup",
    },
    "email_config": {
        "title": "Email Sending Not Working",
        "symptoms": (
            "Invoices fail to send by email, the test connection fails, or you receive "
            "authentication or timeout errors."
        ),
        "steps": [
            "Open Settings > Email Configuration and verify that the SMTP server "
            "address and port number are correct for your email provider.",
            "For Gmail, use smtp.gmail.com with port 587 (TLS). You must generate an "
            "app-specific password in your Google Account security settings, as regular "
            "passwords will be rejected.",
            "For Outlook/Office 365, use smtp.office365.com with port 587.",
            "Ensure your username is your full email address, not just the name portion.",
            "Check that your firewall or antivirus software is not blocking outbound "
            "connections on the SMTP port.",
            "Click 'Test Connection' to isolate whether the problem is with the "
            "connection or with the email composition.",
            "If the test succeeds but sending fails, check the recipient email address "
            "for typos and ensure the invoice PDF was generated correctly.",
        ],
        "category": "Settings",
        "related_article": "settings_email",
    },
    "chart_display": {
        "title": "Charts and Graphs Not Rendering Correctly",
        "symptoms": (
            "Charts appear blank, show incorrect data, render with visual glitches, "
            "or fail to update when the date range changes."
        ),
        "steps": [
            "Ensure that there is data available for the selected date range. Charts "
            "will appear empty if no transactions exist in the chosen period.",
            "Try resizing the application window. Some chart rendering issues are "
            "resolved when the display area is redrawn.",
            "Close and reopen the Reports section to force a fresh render of the charts.",
            "Check that your display scaling settings (DPI) in your operating system "
            "are set to 100% or a standard value. Non-standard scaling can cause "
            "rendering issues.",
            "If charts show incorrect data, verify that the underlying report figures "
            "are correct first using the table view.",
            "Restart the application if charts remain blank after trying the above steps.",
        ],
        "category": "Reports",
        "related_article": None,
    },
    "performance": {
        "title": "Application Running Slowly",
        "symptoms": (
            "The application takes a long time to load, switching views is sluggish, "
            "or generating reports causes the interface to freeze temporarily."
        ),
        "steps": [
            "Check the size of your company database file. Databases with tens of "
            "thousands of transactions may benefit from archiving old financial years.",
            "Close other resource-intensive applications running on your computer to "
            "free up memory and CPU.",
            "Ensure your computer meets the minimum requirements: at least 4 GB of RAM "
            "and a modern processor.",
            "If report generation is slow, try reducing the date range to a shorter "
            "period rather than running a full-year report.",
            "Check whether your database file is stored on a network drive. Moving it "
            "to a local drive will significantly improve read and write speeds.",
            "Restart the application periodically during long working sessions to clear "
            "accumulated memory usage.",
            "If the problem persists, create a backup, then compact the database by "
            "going to Settings > Database Maintenance > Compact.",
        ],
        "category": "Settings",
        "related_article": None,
    },
    "currency_format": {
        "title": "Currency Symbols or Decimal Places Displaying Incorrectly",
        "symptoms": (
            "Amounts show the wrong currency symbol, decimal places are missing or "
            "excessive, or thousand separators are not appearing."
        ),
        "steps": [
            "Go to Settings > General and verify that the correct currency is selected "
            "for your company.",
            "Check the Decimal Places setting. Most currencies use 2 decimal places, "
            "but some (such as Japanese Yen) use 0.",
            "Verify the Thousand Separator and Decimal Separator settings. Different "
            "regions use different conventions (comma vs. period).",
            "If using multi-currency features, check that exchange rates are up to date "
            "under Settings > Currencies.",
            "After changing currency settings, close and reopen the current view to "
            "refresh the displayed values.",
            "For imported transactions, ensure the source file uses the same decimal "
            "format as your application settings.",
        ],
        "category": "Settings",
        "related_article": "settings_currency",
    },
    "print_export": {
        "title": "PDF or Excel Export Problems",
        "symptoms": (
            "Export produces a blank or incomplete file, the PDF layout is incorrect, "
            "Excel files fail to open, or the export process hangs."
        ),
        "steps": [
            "Ensure you have selected a valid destination folder with write permissions "
            "when saving the export file.",
            "Check that the report or transaction list generated correctly on screen "
            "before attempting to export. If the data is wrong on screen, it will be "
            "wrong in the export.",
            "For PDF exports, verify that the page size and orientation settings are "
            "appropriate for the content. Wide reports may need landscape orientation.",
            "For Excel exports, ensure no other application has the destination file "
            "open. An open file cannot be overwritten.",
            "If the export hangs, try exporting a smaller date range first to determine "
            "whether the issue is related to data volume.",
            "Check the application log file for specific error messages. The log is "
            "located in the application directory under the logs folder.",
            "As a workaround, you can copy data from the on-screen table and paste it "
            "into a spreadsheet manually.",
        ],
        "category": "Reports",
        "related_article": "reports_export",
    },
}


def get_faq_topics():
    """Get list of FAQ topic names in display order."""
    return list(FAQ_ENTRIES.keys())


def get_faq_entries(topic=None):
    """
    Get FAQ entries, optionally filtered by topic.

    Returns list of dicts with: question, answer, related_article
    """
    if topic:
        return FAQ_ENTRIES.get(topic, [])
    all_entries = []
    for entries in FAQ_ENTRIES.values():
        all_entries.extend(entries)
    return all_entries


def get_troubleshooting_guides():
    """Get all troubleshooting guides."""
    return TROUBLESHOOTING_GUIDES


def get_troubleshooting_guide(guide_id):
    """Get a specific troubleshooting guide by ID."""
    return TROUBLESHOOTING_GUIDES.get(guide_id)
