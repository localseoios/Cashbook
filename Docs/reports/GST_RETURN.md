# GST Return Report

## Overview

NZ IR372 format GST Return. Calculates Boxes 5-15 for a given period and generates a detailed transaction listing.

**Files:**
- `model/gst_report.py` — GSTReturnReport class (generates data)
- `model/gst_manager.py` — GSTManager.calculate_period_gst() (box calculations)
- `model/gst_calculator.py` — GSTCalculator (core math)
- `view/reports_main_frame.py:903` — `_format_gst_return()` (UI display)

## Data Source

All data comes from the `v_transaction_gst` view (defined in `utils/db_utils.py`).

### The View

```sql
-- Regular transactions (excluding split parents)
SELECT t.id, t.amount as gross_amount, t.type, c.gst_percentage,
       ROUND(t.amount * gst% / (100 + gst%), 2) as gst_amount,
       ROUND(t.amount * 100 / (100 + gst%), 2) as net_amount
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
WHERE t.description NOT LIKE '%(SPLIT)%'

UNION ALL

-- Split transaction lines (per-line GST)
SELECT st.parent_transaction_id, stl.amount, st.type, c.gst_percentage,
       ROUND(stl.amount * gst% / (100 + gst%), 2) as gst_amount,
       ROUND(stl.amount * 100 / (100 + gst%), 2) as net_amount
FROM split_transaction_lines stl
JOIN split_transactions st ON stl.split_transaction_id = st.id
LEFT JOIN categories c ON stl.category_id = c.id
```

## Box Calculations (NZ IR372)

### Sales and Income Section

| Box | Name | Calculation | Source |
|-----|------|-------------|--------|
| **5** | Total sales and income (incl GST) | `SUM(gross_amount) WHERE type = 'income'` | All income transactions |
| **6** | Zero rated supplies in Box 5 | `SUM(gross_amount) WHERE type = 'income' AND gst_percentage = 0` | Income with 0% GST |
| **7** | Box 5 minus Box 6 | `box_5 - box_6` | Derived |
| **8** | GST on sales | `SUM(gst_amount) WHERE type = 'income'` | Extracted GST from income |
| **9** | Adjustments | `0.00` (hardcoded) | Not yet user-configurable |
| **10** | Total GST collected | `box_8 + box_9` | Derived |

### Purchases and Expenses Section

| Box | Name | Calculation | Source |
|-----|------|-------------|--------|
| **11** | Total purchases/expenses (incl GST) | `SUM(gross_amount) WHERE type = 'expense'` | All expense transactions |
| **12** | GST on purchases | `SUM(gst_amount) WHERE type = 'expense'` | Extracted GST from expenses |
| **13** | Credit adjustments | `0.00` (hardcoded) | Not yet user-configurable |
| **14** | Total GST credit | `box_12 + box_13` | Derived |

### Result

| Box | Name | Calculation |
|-----|------|-------------|
| **15** | GST to pay (or refund) | `box_10 - box_14` |

- If Box 15 > 0: "To Pay" — you owe GST to IRD
- If Box 15 < 0: "Refund" — IRD owes you
- If Box 15 = 0: "Nil"

## GST Formula

For GST-inclusive amounts (NZ standard):

```
GST = Amount × (Rate / (100 + Rate))
Net = Amount - GST

For 15% GST:
  GST = Amount × (15 / 115) = Amount × 3/23
  Net = Amount × (100 / 115) = Amount × 20/23

Example: $1,150.00 gross
  GST = $1,150 × 3/23 = $150.00
  Net = $1,150 - $150 = $1,000.00
```

## Detailed Report (Page 2)

The detailed listing shows each transaction with:

| Column | Source | Description |
|--------|--------|-------------|
| Date | `v.date` | Transaction date |
| Details | `v.description` | Transaction description (truncated to 40 chars) |
| GST Rate | `v.gst_percentage` | Category's GST rate (e.g., "15%", "0%") |
| Income GST (Box 8) | `v.gst_amount WHERE type = 'income'` | GST extracted from income |
| Expense GST (Box 12) | `v.gst_amount WHERE type = 'expense'` | GST extracted from expenses |
| Zero Rated Inc (Box 6) | `v.gross_amount WHERE type = 'income' AND gst% = 0` | Full amount of zero-rated income |

## Category Breakdown

The report also generates a `by_category` breakdown (see `gst_manager.py:140-158`):

```python
by_category[category_name] = {
    'income_gst': sum of GST on income for this category,
    'expense_gst': sum of GST on expenses for this category,
    'income_gross': sum of gross income for this category,
    'expense_gross': sum of gross expenses for this category,
    'count': number of transactions
}
```

**NOTE:** This data is generated but NOT currently displayed in the UI (see AUDIT_FINDINGS.md Bug #7).

## Known Issues

1. **Split lines use parent type** — Bug #1 in AUDIT_FINDINGS.md
2. **Category breakdown not shown in UI** — Bug #7
3. **Zero-rated misclassification** — Categories with NULL/0 gst_percentage cause income to appear zero-rated (Bug #9)
