# Audit Trail Report (Transaction Report)

## Overview

Chronological transaction listing with running bank balance. Shows every transaction with its GST breakdown.

**Files:**
- `model/reports/audit_trail_report.py` — AuditTrailReport class
- `view/reports_main_frame.py` — `_format_audit_trail()` (UI display)

## Data Sources

1. **Transactions**: Raw `transactions` table with LEFT JOIN to `v_transaction_gst`
2. **Opening Balance**: `accounts.opening_balance` + sum of pre-period transactions

## How Data Is Calculated

### Opening Balance

```sql
SELECT a.opening_balance +
       COALESCE(SUM(CASE
           WHEN t.type = 'income' THEN t.amount
           WHEN t.type = 'expense' THEN -t.amount
           ELSE 0
       END), 0) AS opening_balance
FROM accounts a
LEFT JOIN transactions t ON t.account_id = a.id AND t.date < [period_start]
WHERE a.id = [account_id]
```

For "All Accounts": sums all account opening balances + all pre-period transactions.

### Transaction Query

```sql
SELECT
    t.id, t.date,
    COALESCE(t.bank_reference, '') as ref,
    c.name as category_name,
    t.description as notes,
    t.type,
    t.amount as gross_amount,
    CASE WHEN t.type = 'income' THEN t.amount ELSE 0 END as income,
    CASE WHEN t.type = 'expense' THEN t.amount ELSE 0 END as expense,
    COALESCE(c.gst_percentage, 15) as gst_rate,        -- BUG: defaults to 15%
    COALESCE(v.gst_amount, 0) as gst_amount,
    COALESCE(v.net_amount, t.amount) as net_amount
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
LEFT JOIN v_transaction_gst v ON v.transaction_id = t.id
WHERE t.date >= ? AND t.date <= ?
ORDER BY t.date, t.id
```

### Running Bank Balance

```python
balance = opening_balance
for transaction in transactions:
    balance += transaction['income']    # Add income
    balance -= transaction['expense']   # Subtract expense
    transaction['bank_balance'] = balance
```

### Totals

```python
total_income = sum(t['income'] for all transactions)
total_expense = sum(t['expense'] for all transactions)
income_gst = sum(t['gst_amount'] for income transactions)
expense_gst = sum(t['gst_amount'] for expense transactions)
ending_balance = last transaction's bank_balance
```

## Report Output Structure

```
Transaction Report
────────────────────────────────────────────────────────────────
Date    Ref    Category        Notes           Income    Expense    GST     Balance
────────────────────────────────────────────────────────────────
                               Opening Balance                              5,000.00
01/01   CHQ    Rent & Rates    Office rent                500.00   65.22    4,500.00
02/01   DEP    Sales Revenue   Invoice 001     1,150.00            150.00   5,650.00
────────────────────────────────────────────────────────────────
Totals                                         1,150.00   500.00   84.78   5,650.00
```

## Known Issues

1. **Default GST rate is 15%** — `COALESCE(c.gst_percentage, 15)` on line 135. Uncategorized transactions wrongly get 15% GST rate displayed. Should be `COALESCE(c.gst_percentage, 0)` (Bug #8)
2. **LEFT JOIN fan-out on split transactions** — Split transactions have multiple rows in `v_transaction_gst` sharing the same `transaction_id`, causing duplicate rows when joined (Bug #3)
3. **Includes `(SPLIT)` parent transactions** — The raw `transactions` query doesn't filter out `(SPLIT)` parents, so they appear at full amount alongside the split lines from the view join
