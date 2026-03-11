# Trial Balance Report

## Overview

Cash Trial Balance showing debits and credits that must balance. Income appears as credits, expenses as debits.

**Files:**
- `model/reports/trial_balance_report.py` — TrialBalanceReport class
- `model/reports/base_report.py:237` — IncomeExpenseReport (parent)
- `view/reports_main_frame.py` — `_format_trial_balance()` (UI display)

## Data Sources

1. **Income/Expense**: `v_transaction_gst` view via `query_income_by_category()` / `query_expense_by_category()`
2. **Balance Sheet items**: Raw `transactions` table (non-income/expense categories)
3. **Bank Movement**: Raw `transactions` table

## How Data Is Calculated

### Income (Credits)

Same query as Profit & Loss — `net_income` by category from `v_transaction_gst`.

### Expenses (Debits)

Same query as Profit & Loss — `net_expense` by category from `v_transaction_gst`.

### Balance Sheet Items

```sql
SELECT
    c.name AS category_name,
    SUM(CASE WHEN t.amount > 0 THEN t.amount ELSE 0 END) AS debit,
    SUM(CASE WHEN t.amount < 0 THEN ABS(t.amount) ELSE 0 END) AS credit
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
WHERE c.type NOT IN ('income', 'expense')
  AND t.date >= ? AND t.date <= ?
GROUP BY c.name
```

Categories with type = 'Current Asset', 'Non-Current Asset', 'Current Liability', 'Equity', etc.

### Bank Movement

```sql
SELECT SUM(CASE
    WHEN t.type = 'income' THEN t.amount
    WHEN t.type = 'expense' THEN -t.amount
    ELSE 0
END) AS movement
FROM transactions t
WHERE t.date >= ? AND t.date <= ?
```

### Grand Totals

```python
total_debits = expense_total + balance_sheet_debits + gst_on_expenses + bank_movement
total_credits = income_total + gst_on_sales
is_balanced = abs(total_debits - total_credits) < 0.01
```

## Report Output Structure

```
Cash Trial Balance
────────────────────────────────────────
    Category             Debits    Credits

Income
    Sales Revenue                  10,000.00
    Income Total                   10,000.00

Expense
    Rent & Rates         4,000.00
    Expense Total        4,000.00

GST
    GST on Sales                    1,304.35
    GST on Purchases       521.74

Bank Movement            5,478.26

Grand Total              9,521.74   11,304.35
```

## Known Issues

1. **Bank Movement queries raw `transactions`** — includes `(SPLIT)` parent rows at net amount, doesn't respect per-line types (Bug #5)
2. **Balance Sheet items query raw `transactions`** — split parent transactions with non-income/expense categories are counted at full amount (Bug #5)
3. **All amounts in transactions table are positive** — the balance sheet query checks `t.amount > 0` / `t.amount < 0` but amounts are always positive, so the credit case never matches
