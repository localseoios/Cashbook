# Profit & Loss Report

## Overview

Income statement showing revenue vs expenses by category, with percentage breakdowns and cash profit/loss calculation.

**Files:**
- `model/reports/profit_loss_report.py` — ProfitLossReport class
- `model/reports/base_report.py:237` — IncomeExpenseReport (parent class with shared queries)
- `view/reports_main_frame.py` — `_format_profit_loss()` (UI display)

## Data Source

Uses `v_transaction_gst` view via `IncomeExpenseReport.query_income_by_category()` and `query_expense_by_category()`.

## How Data Is Calculated

### Step 1: Query Income by Category

```sql
SELECT
    c.name AS category_name,
    COALESCE(c.gst_percentage, 0.0) AS gst_percentage,
    SUM(v.net_amount) AS net_income,        -- Amount after GST removed
    SUM(v.gst_amount) AS gst_amount,        -- GST component
    SUM(v.gross_amount) AS gross_income,    -- Original amount incl GST
    COUNT(*) AS transaction_count
FROM v_transaction_gst v
LEFT JOIN categories c ON v.category_id = c.id
WHERE v.type = 'income'
  AND v.date >= ? AND v.date <= ?
  [AND v.account_id = ?]
GROUP BY c.name, c.gst_percentage
ORDER BY c.name
```

### Step 2: Query Expenses by Category

Same query structure but `WHERE v.type = 'expense'` and `SUM(v.net_amount) AS net_expense`.

### Step 3: Calculate Totals

```python
income_total = sum(row['net_income'] for row in income_data)
income_gst_total = sum(row['gst_amount'] for row in income_data)
expense_total = sum(row['net_expense'] for row in expense_data)
expense_gst_total = sum(row['gst_amount'] for row in expense_data)
```

### Step 4: Category Percentages

```python
for row in income_data:
    row['percentage'] = (row['net_income'] / income_total) * 100

for row in expense_data:
    row['percentage'] = (row['net_expense'] / expense_total) * 100
```

### Step 5: Final Calculations

```python
grand_total_gst = income_gst_total + expense_gst_total
cash_profit_loss = income_total - expense_total
```

## Report Output Structure

```
Category          %      Nett Income   Nett Expense   GST Amount
─────────────────────────────────────────────────────────────────
Income
  Sales Revenue   66.67%   10,000.00                    1,304.35
  Services        33.33%    5,000.00                      652.17
  Income Total              15,000.00                    1,956.52

Expense
  Rent & Rates    50.00%                  4,000.00       -521.74
  Utilities       25.00%                  2,000.00       -260.87
  Supplies        25.00%                  2,000.00       -260.87
  Expense Total                           8,000.00     -1,043.48

Grand Total:               15,000.00      8,000.00      2,999.99
CASH PROFIT / (LOSS):       7,000.00
```

## Key Points

- All amounts shown are **net** (GST excluded)
- GST column shows positive for income, negative for expenses
- Percentages are within-section (each category's share of its total)
- Cash Profit/Loss = Net Income Total − Net Expense Total
- Groups by both category name AND gst_percentage (same category with different GST rates appears as separate rows)

## Known Issues

- Split transaction lines may use wrong type (see AUDIT_FINDINGS.md Bug #1)
- Net amounts depend on category `gst_percentage` being correctly set
