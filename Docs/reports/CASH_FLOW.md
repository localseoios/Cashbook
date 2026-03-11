# Cash Flow Statement

## Overview

Shows cash inflows and outflows organized by Operating, Investing, and Financing activities. Calculates opening → net cash flow → closing balance.

**Files:**
- `model/reports/cash_flow_report.py` — CashFlowReport class
- `view/reports_main_frame.py` — `_format_cash_flow()` (UI display)

## Data Sources

1. **Transactions**: Raw `transactions` table (NOT `v_transaction_gst`)
2. **Opening Balance**: `accounts.opening_balance` + pre-period transactions

## How Data Is Calculated

### Transaction Query

```sql
SELECT
    t.id, t.date, t.description, t.amount, t.type,
    c.name as category_name,
    COALESCE(c.type, t.type) as category_type
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
WHERE t.date >= ? AND t.date <= ?
ORDER BY t.date, t.id
```

### Activity Classification

Each transaction is classified by keyword matching against category name and description:

**Investing Activities** — keywords:
`asset, equipment, vehicle, property, investment, machinery, furniture, computer, plant, building, land, depreciation, capital purchase`

**Financing Activities** — keywords:
`loan, capital, drawings, dividend, share, mortgage, interest payment, debt, borrowing, owner, equity, term loan, ird, tax payment`

**Operating Activities** — everything else (default)

### Classification Logic

```python
for transaction in all_transactions:
    if any(investing_keyword in category_name or description):
        → investing (inflow if income, outflow if expense)
    elif any(financing_keyword in category_name or description):
        → financing (inflow if income, outflow if expense)
    else:
        → operating (income or expense)
```

### Totals Calculation

```python
# Operating
operating_net = sum(operating_income) - sum(operating_expense)

# Investing
investing_net = sum(investing_inflows) - sum(investing_outflows)

# Financing
financing_net = sum(financing_inflows) - sum(financing_outflows)

# Overall
total_net_cash_flow = operating_net + investing_net + financing_net
closing_balance = opening_balance + total_net_cash_flow
```

## Report Output Structure

```
Cash Flow Statement
────────────────────────────────────────────────
Opening Cash Balance                     5,000.00

OPERATING ACTIVITIES
  Cash Received:
    Sales Revenue              10,000.00
  Total Cash In                10,000.00
  Cash Paid:
    Rent & Rates                4,000.00
    Utilities                   2,000.00
  Total Cash Out                6,000.00
  Net Operating Cash Flow       4,000.00

INVESTING ACTIVITIES
  Cash Out:
    Equipment                   1,500.00
  Net Investing Cash Flow      -1,500.00

FINANCING ACTIVITIES
  Net Financing Cash Flow           0.00

Net Cash Flow                   2,500.00
Closing Cash Balance            7,500.00
```

## Key Points

- Uses **gross amounts** (GST-inclusive) from the `transactions` table — no GST decomposition
- All amounts are positive; type determines direction
- Keyword-based classification is approximate — depends on category naming conventions
- Categories with type 'Current Asset', 'Non-Current Asset' automatically matched by investing keywords
- Categories with type 'Equity', 'Liability' often matched by financing keywords

## Known Issues

1. **Queries raw `transactions` table** — `(SPLIT)` parent transactions appear at full amount with original category. Split line categories and individual amounts are ignored (Bug #4)
2. **Keyword matching is fragile** — A category named "Capital Gains" would match "capital" and be classified as financing instead of operating
3. **No GST decomposition** — All amounts are gross; the report doesn't separate GST from the cash flows
