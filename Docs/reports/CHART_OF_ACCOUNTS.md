# Chart of Accounts Report

## Overview

Comprehensive category listing with auto-assigned account codes (1000-5999 range), GST rates, transaction counts, and amounts.

**Files:**
- `model/reports/chart_of_accounts_report.py` — ChartOfAccountsReport class
- `view/reports_main_frame.py` — `_format_chart_of_accounts()` (UI display)

## Data Source

Queries `categories` table with LEFT JOIN to `transactions` for statistics.

## How Data Is Calculated

### Category Query

```sql
SELECT
    c.id, c.name, c.type,
    COALESCE(c.gst_percentage, 0.0) as gst_percentage,
    COUNT(t.id) as transaction_count,
    COALESCE(SUM(t.amount), 0) as total_amount,
    CASE WHEN COUNT(t.id) > 0 THEN 'Active' ELSE 'Inactive' END as status
FROM categories c
LEFT JOIN transactions t ON c.id = t.category_id
    [AND t.date >= ? AND t.date <= ?]
    [AND t.account_id = ?]
GROUP BY c.id, c.name, c.type, c.gst_percentage
ORDER BY c.type, c.name
```

### Account Code Assignment

Auto-generated based on category type:

| Category Type | Code Range | Example |
|---------------|------------|---------|
| Asset | 1000-1999 | 1001 Cash, 1002 Equipment |
| Liability | 2000-2999 | 2001 Accounts Payable |
| Equity | 3000-3999 | 3001 Owner's Capital |
| Income/Revenue | 4000-4999 | 4001 Sales Revenue |
| Expense | 5000-5999 | 5001 Rent, 5002 Utilities |

Codes are sequential within each range (first income category = 4001, second = 4002, etc.).

### Grouping

Categories grouped into three sections:

```python
grouped = {
    'income': [],         # category.type == 'income' (mapped from 'Revenue')
    'expense': [],        # category.type == 'expense' (mapped from 'Expense')
    'balance_sheet': []   # Everything else (Asset, Liability, Equity)
}
```

**Important:** The category type in the database uses accounting terms ('Revenue', 'Expense', 'Current Asset', etc.), but the grouping logic checks for lowercase 'income' and 'expense'. The actual DB values are 'Revenue' and 'Expense', so the matching may not work correctly if the type string doesn't match exactly.

### Section Statistics

```python
section_stats = {
    'category_count': total categories in section,
    'active_count': categories with transactions > 0,
    'inactive_count': categories with no transactions,
    'transaction_count': total transactions across all categories,
    'total_amount': sum of all transaction amounts
}
```

## Report Output Structure

```
Chart of Accounts
────────────────────────────────────────────────
Code    Category              Type       GST%   Txns    Amount      Status

Income
4001    Sales Revenue         Revenue    15%    45      50,000.00   Active
4002    Service Income        Revenue    15%    12       8,000.00   Active
4003    Interest Income       Revenue     0%     3         150.00   Active

Expense
5001    Rent & Rates          Expense    15%    12      24,000.00   Active
5002    Utilities             Expense    15%    24       6,000.00   Active
5003    Stationery            Expense    15%     0           0.00   Inactive

Balance Sheet
1001    Cash                  Current Asset  0%  0          0.00   Inactive
2001    GST Payable           Current Liab   0%  0          0.00   Inactive
3001    Owner's Capital       Equity     0%     1      10,000.00   Active
```

## Known Issues

1. **Queries raw `transactions` only** — Split transaction line categories are not counted. Only the parent transaction's original category is included in statistics (Bug #6)
2. **Type matching inconsistency** — DB stores 'Revenue'/'Expense' but grouping checks 'income'/'expense'. Categories may be misclassified in the grouping
3. **Amount is gross** — `total_amount` sums `t.amount` which is GST-inclusive, but no GST breakdown is shown
