# Detailed Transaction Report

## Overview

Multi-page transaction listing grouped by type (income/expense) and category, with running balances and grand totals.

**Files:**
- `model/reports/detailed_transaction_report.py` — DetailedTransactionReport class
- `model/reports/base_report.py:237` — IncomeExpenseReport (parent)
- `view/reports_main_frame.py` — `_format_detailed_report()` (UI display)

## Data Source

Uses `v_transaction_gst` view directly.

## How Data Is Calculated

### Transaction Query

```sql
SELECT
    v.date, v.description, v.type, v.category_name,
    v.gst_percentage, v.gross_amount, v.gst_amount, v.net_amount
FROM v_transaction_gst v
WHERE v.date >= ? AND v.date <= ?
  [AND v.account_id = ?]
ORDER BY v.type, v.category_name, v.date
```

### Grouping

Transactions are grouped into a nested structure:

```python
grouped = {
    'income': {
        'Sales Revenue': [trans1, trans2, ...],
        'Service Income': [trans3, ...],
    },
    'expense': {
        'Rent & Rates': [trans4, ...],
        'Utilities': [trans5, trans6, ...],
    },
    'balance_sheet': {
        ...  # Non-income/expense types
    }
}
```

### Running Balances

Calculated sequentially within each type section:

```python
for type_section in grouped:
    balance = 0
    for category in grouped[type_section]:
        for transaction in category_transactions:
            if type == 'income':
                balance += net_amount
            elif type == 'expense':
                balance -= net_amount
            transaction['balance'] = balance
```

### Grand Totals

```python
total_income = sum(net_amount for all income transactions)
total_expense = sum(net_amount for all expense transactions)
total_gst = sum(income gst) - sum(expense gst)
net_movement = total_income - total_expense
```

## Report Output Structure

```
Detailed Report
────────────────────────────────────────────────
Income

  Sales Revenue
  Date       Description      Gross    GST     Net      Balance
  01/01/26   Invoice 001      1,150    150.00  1,000    1,000.00
  05/01/26   Invoice 002        575     75.00    500    1,500.00
  Category Total                       225.00  1,500

  Service Income
  Date       Description      Gross    GST     Net      Balance
  10/01/26   Consulting         230     30.00    200    1,700.00
  Category Total                        30.00    200

  Income Total                         255.00  1,700

Expense

  Rent & Rates
  Date       Description      Gross    GST     Net      Balance
  01/01/26   Office rent        460     60.00    400      400.00
  Category Total                        60.00    400

  Expense Total                         60.00    400

Grand Total: Income 1,700.00  Expense 400.00  Net 1,300.00
```

## Key Points

- All amounts shown as both gross and net (with GST separated)
- Running balance is per-section, not across the whole report
- Groups by `category_name` from the view (which comes from the `categories` table)
- Transactions with no category show as "Uncategorized"
- Non-income/expense types go to "balance_sheet" group

## Known Issues

- Split transaction lines may use wrong type (see AUDIT_FINDINGS.md Bug #1)
- The running balance resets per type section — may be confusing for users expecting a cumulative balance
