"""
Getting Started Guide - Quick start content for new users
Provides step-by-step guide for first-time setup and basic workflows.
"""
import logging
from collections import OrderedDict

logger = logging.getLogger(__name__)


# Getting started guide content
GETTING_STARTED_GUIDE = OrderedDict({
    "welcome": {
        "title": "Welcome to Cashbook",
        "content": (
            "Cashbook is a desktop accounting application that helps you track "
            "income, expenses, and financial transactions for your business or "
            "personal finances. Whether you are a small business owner, freelancer, "
            "or someone who wants better control over their money, Cashbook makes "
            "it straightforward to stay on top of your books.\n\n"
            "With Cashbook you can:\n\n"
            "  - Record daily transactions such as sales, purchases, and payments\n"
            "  - Organize transactions by account and category\n"
            "  - Import bank statements so you do not have to type everything manually\n"
            "  - Generate reports to see where your money is going\n"
            "  - Manage multiple companies or projects from one application\n\n"
            "This guide walks you through the essential first steps. By the end, "
            "you will have a company set up, accounts ready, and your first "
            "transaction recorded."
        ),
        "order": 1,
    },
    "create_company": {
        "title": "Creating Your First Company",
        "content": (
            "A company in Cashbook is a separate set of books. You might create one "
            "for your business, one for personal finances, or one for a side project. "
            "Each company has its own accounts, categories, and transactions.\n\n"
            "Follow these steps to create your first company:\n\n"
            "1. Open Cashbook and log in with your username and password. If this is "
            "your first time, use the default administrator credentials provided "
            "during installation.\n\n"
            "2. After logging in you will see the Admin Panel. This is where you "
            "manage companies and application-wide settings.\n\n"
            "3. Click the \"Add Company\" button in the toolbar or navigate to the "
            "company management section.\n\n"
            "4. Enter a company name. Choose something descriptive, for example "
            "\"My Shop\" or \"Personal Finances\". You can always rename it later.\n\n"
            "5. Set the financial year. The financial year defines the 12-month "
            "period your reports will cover. Many businesses use April to March or "
            "January to December. Pick the start date that matches your needs.\n\n"
            "6. Click Save. Cashbook will create a new database for this company "
            "and it will appear in your company list.\n\n"
            "You can switch between companies at any time from the main menu."
        ),
        "order": 2,
    },
    "setup_accounts": {
        "title": "Setting Up Accounts",
        "content": (
            "Accounts are the building blocks of your bookkeeping. Every transaction "
            "involves at least one account. Think of accounts as labeled buckets "
            "where money flows in and out.\n\n"
            "Cashbook uses five standard account types:\n\n"
            "  - Asset: Things you own or money owed to you. Examples include your "
            "bank account, cash on hand, or inventory.\n"
            "  - Liability: Money you owe to others. Examples include loans, credit "
            "cards, or unpaid bills.\n"
            "  - Equity: The owner's stake in the business. This is the difference "
            "between what you own and what you owe.\n"
            "  - Income: Money coming in. Examples include sales revenue, freelance "
            "fees, or interest earned.\n"
            "  - Expense: Money going out. Examples include rent, utilities, office "
            "supplies, or travel costs.\n\n"
            "To create an account:\n\n"
            "1. Open your company from the company list.\n"
            "2. Navigate to the Accounts section.\n"
            "3. Click \"Add Account\".\n"
            "4. Choose the account type from the dropdown.\n"
            "5. Give the account a clear name, such as \"Business Bank Account\" "
            "or \"Office Rent\".\n"
            "6. Click Save.\n\n"
            "Recommended starter accounts:\n\n"
            "  - Cash (Asset)\n"
            "  - Bank Account (Asset)\n"
            "  - Accounts Receivable (Asset)\n"
            "  - Accounts Payable (Liability)\n"
            "  - Owner Equity (Equity)\n"
            "  - Sales Revenue (Income)\n"
            "  - General Expenses (Expense)\n\n"
            "You can add more accounts at any time as your needs grow."
        ),
        "order": 3,
    },
    "add_categories": {
        "title": "Organizing with Categories",
        "content": (
            "Categories let you tag transactions so you can see patterns in your "
            "spending and earning. While accounts tell you where money sits, "
            "categories tell you what the money was for.\n\n"
            "For example, two payments might both come from your Bank Account, but "
            "one is for \"Office Supplies\" and the other for \"Travel\". Categories "
            "make that distinction clear in your reports.\n\n"
            "To create a category:\n\n"
            "1. Open your company.\n"
            "2. Navigate to the Categories section.\n"
            "3. Click \"Add Category\".\n"
            "4. Enter a category name.\n"
            "5. Click Save.\n\n"
            "Recommended categories for personal use:\n\n"
            "  - Groceries\n"
            "  - Rent / Mortgage\n"
            "  - Utilities\n"
            "  - Transportation\n"
            "  - Entertainment\n"
            "  - Healthcare\n"
            "  - Savings\n\n"
            "Recommended categories for business use:\n\n"
            "  - Sales\n"
            "  - Cost of Goods Sold\n"
            "  - Salaries and Wages\n"
            "  - Office Supplies\n"
            "  - Marketing and Advertising\n"
            "  - Professional Services\n"
            "  - Travel and Meals\n"
            "  - Insurance\n\n"
            "Keep your category list focused. It is better to start with a few "
            "broad categories and split them later than to create dozens you "
            "never use."
        ),
        "order": 4,
    },
    "first_transaction": {
        "title": "Entering Your First Transaction",
        "content": (
            "Transactions are the daily records of money moving in or out. Recording "
            "them is the core activity in Cashbook.\n\n"
            "Follow these steps to add your first transaction:\n\n"
            "1. Open your company and go to the Transactions view.\n\n"
            "2. Click the \"Add\" button in the toolbar. A new transaction form "
            "will appear.\n\n"
            "3. Select the transaction type. Common types include Receipt (money "
            "coming in) and Payment (money going out).\n\n"
            "4. Choose the account this transaction belongs to. For example, select "
            "\"Bank Account\" if you received a deposit or made a payment from "
            "your bank.\n\n"
            "5. Pick a category that describes the purpose, such as \"Sales\" for "
            "income or \"Office Supplies\" for an expense.\n\n"
            "6. Enter the amount. Use numbers only; the currency symbol is added "
            "automatically.\n\n"
            "7. Add a short description. Something like \"Payment from client ABC\" "
            "or \"Monthly internet bill\" helps you remember details later.\n\n"
            "8. Confirm the date. Cashbook defaults to today, but you can change it "
            "if you are recording a past transaction.\n\n"
            "9. Click Save. The transaction now appears in your transaction list "
            "and will be reflected in your account balances and reports.\n\n"
            "Tip: Get into the habit of recording transactions daily. The longer "
            "you wait, the harder it is to remember the details."
        ),
        "order": 5,
    },
    "import_data": {
        "title": "Importing Bank Statements",
        "content": (
            "Typing every transaction by hand can be tedious. If your bank lets you "
            "download statements as CSV files, you can import them directly into "
            "Cashbook and save a lot of time.\n\n"
            "Step 1 -- Download your statement:\n\n"
            "  Log in to your online banking portal. Look for an option to export "
            "or download transactions. Choose CSV format if available. Save the "
            "file somewhere easy to find, such as your Desktop.\n\n"
            "Step 2 -- Start the import:\n\n"
            "1. In Cashbook, open your company.\n"
            "2. Navigate to the Import section.\n"
            "3. Click \"Import\" and select the CSV file you downloaded.\n\n"
            "Step 3 -- Map the columns:\n\n"
            "  Cashbook will show you a preview of the file contents. You need to "
            "tell it which column is the date, which is the amount, and which is "
            "the description. Use the dropdown menus above each column to assign "
            "the correct field. Cashbook will remember your mapping for next time.\n\n"
            "Step 4 -- Review and save:\n\n"
            "  Look through the imported transactions. Check that dates, amounts, "
            "and descriptions look correct. Assign categories to the transactions "
            "if they are not already set. When everything looks good, click Save "
            "to add them to your books.\n\n"
            "If some rows look wrong, you can deselect them before saving and "
            "handle those manually."
        ),
        "order": 6,
    },
    "first_report": {
        "title": "Generating Your First Report",
        "content": (
            "Reports turn your raw transactions into useful summaries. They help "
            "you answer questions like \"How much did I spend last month?\" or "
            "\"What is my most profitable income source?\"\n\n"
            "To generate a report:\n\n"
            "1. Open your company.\n"
            "2. Click on the Reports section in the navigation menu.\n"
            "3. Choose the type of report you want:\n"
            "   - Income and Expense Summary: Shows totals for all income and "
            "expense categories over a period.\n"
            "   - Account Balances: Shows the current balance of every account.\n"
            "   - Transaction Listing: A detailed list of all transactions "
            "matching your filters.\n\n"
            "4. Set the date range. For your first report, try selecting the "
            "current month to keep things simple.\n\n"
            "5. Click \"Generate\" or \"View Report\". The results will appear on "
            "screen. You can review them there or export to a file for sharing "
            "or printing.\n\n"
            "Reports are most useful after you have been recording transactions "
            "consistently for at least a few weeks. The more data you have, the "
            "more meaningful the patterns become."
        ),
        "order": 7,
    },
    "next_steps": {
        "title": "Next Steps",
        "content": (
            "Now that you have the basics down, here are some features to explore "
            "as you get more comfortable with Cashbook:\n\n"
            "Reconciliation: Compare your Cashbook records against your bank "
            "statements to make sure nothing is missing or duplicated. This is an "
            "important habit for keeping accurate books.\n\n"
            "Invoicing: Create and send invoices directly from Cashbook. Track "
            "which invoices have been paid and which are still outstanding.\n\n"
            "Budgets: Set spending limits for categories and track how actual "
            "spending compares to your plan.\n\n"
            "Multi-Currency: If you deal with more than one currency, Cashbook can "
            "handle exchange rates and conversions automatically.\n\n"
            "Email Integration: Configure email settings to send invoices and "
            "reports directly from the application.\n\n"
            "Cloud Sharing: Share your company data with an accountant or business "
            "partner so they can access the same books.\n\n"
            "Each of these features has its own help section with detailed "
            "instructions. You can access them from the Help menu at any time.\n\n"
            "If you run into any issues, check the Troubleshooting section in Help "
            "or reach out to support. Happy bookkeeping!"
        ),
        "order": 8,
    },
})


def get_getting_started_sections():
    """Get ordered list of getting started section IDs."""
    return list(GETTING_STARTED_GUIDE.keys())


def get_getting_started_content(section_id=None):
    """
    Get getting started guide content.

    Args:
        section_id: Optional specific section to retrieve.
                    If None, returns all sections.
    """
    if section_id:
        return GETTING_STARTED_GUIDE.get(section_id)
    return GETTING_STARTED_GUIDE
