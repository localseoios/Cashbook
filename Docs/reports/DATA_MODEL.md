# Data Model — How Transactions Flow Into Reports

## Transaction Storage

### Regular Transaction

```
transactions table:
  id: 1
  date: '2026-01-15'
  amount: 1150.00          ← Always positive (absolute value)
  type: 'income'           ← Determines direction: income/expense/transfer
  category_id: 5           ← Links to categories table
  account_id: 1
  description: 'Invoice 001'
```

### Split Transaction

When a transaction is split:

1. **Parent transaction** gets `description` appended with `(SPLIT)` and `amount` updated to net of split lines
2. **split_transactions** row links to the parent
3. **split_transaction_lines** rows hold individual line items

```
transactions:
  id: 2, amount: 1000.00, description: 'Groceries (SPLIT)', type: 'expense'

split_transactions:
  id: 100, parent_transaction_id: 2, total_amount: 1000.00, type: 'expense'

split_transaction_lines:
  id: 1, split_transaction_id: 100, amount: 700.00, category_id: 10, type: 'expense'
  id: 2, split_transaction_id: 100, amount: 300.00, category_id: 11, type: 'expense'
```

## The v_transaction_gst View

This is the **single source of truth** for GST-aware reporting. It combines regular transactions and split lines into one queryable view.

### How It Works

```
Regular transactions                     Split transaction lines
(WHERE description NOT LIKE '%(SPLIT)%')  (joined to split_transactions for date/account)
        │                                         │
        └────── UNION ALL ────────────────────────┘
                    │
            v_transaction_gst view
            ├── transaction_id
            ├── account_id
            ├── date
            ├── description
            ├── gross_amount (original amount)
            ├── type (income/expense)
            ├── category_id
            ├── category_name
            ├── gst_percentage
            ├── gst_amount (calculated: gross × rate/(100+rate))
            └── net_amount (calculated: gross − gst_amount)
```

### Example: $1,150 Income Split

```
Parent transaction: id=2, amount=1150, type='income', desc='Payment (SPLIT)'

Split lines:
  Line 1: amount=500, category='Sales' (GST 15%), type='income'
  Line 2: amount=650, category='Export Sales' (GST 0%), type='income'

v_transaction_gst produces:
  Row 1: gross=500, gst=65.22, net=434.78, type='income', category='Sales'
  Row 2: gross=650, gst=0,     net=650.00, type='income', category='Export Sales'

The parent row (amount=1150) is EXCLUDED because description contains '(SPLIT)'.
```

## Category Types

| DB Value | Report Classification | Description |
|----------|-----------------------|-------------|
| `Revenue` | Income | Sales, services, interest |
| `Expense` | Expense | Rent, utilities, wages |
| `Current Asset` | Balance Sheet | Cash, receivables |
| `Non-Current Asset` | Balance Sheet | Equipment, buildings |
| `Current Liability` | Balance Sheet | Payables, short-term loans |
| `Current/Non-Current Liability` | Balance Sheet | Mixed-term obligations |
| `Equity` | Balance Sheet | Owner's capital, retained earnings |

## GST Calculation

All amounts are stored **GST-inclusive**. GST is extracted during reporting:

```
Formula: GST = Amount × (Rate / (100 + Rate))
         Net = Amount − GST

For 15% NZ GST:
  GST = Amount × (15/115) = Amount × 3/23
  Net = Amount × (100/115) = Amount × 20/23
```

This calculation happens in:
1. `v_transaction_gst` view (SQL, for all view-based reports)
2. `GSTCalculator.calculate_gst_inclusive()` (Python, for individual calculations)
3. Both use the category's `gst_percentage` field

## Which Reports Use Which Data Source

| Report | Data Source | Split-Aware? |
|--------|-------------|--------------|
| GST Return | `v_transaction_gst` | Yes (via view) |
| Profit & Loss | `v_transaction_gst` | Yes (via view) |
| Detailed Report | `v_transaction_gst` | Yes (via view) |
| Trial Balance (income/expense) | `v_transaction_gst` | Yes (via view) |
| Trial Balance (balance sheet) | Raw `transactions` | NO |
| Trial Balance (bank movement) | Raw `transactions` | NO |
| Audit Trail | Raw `transactions` + LEFT JOIN view | PARTIALLY (duplicates) |
| Cash Flow | Raw `transactions` | NO |
| Chart of Accounts | Raw `transactions` | NO |

Reports marked "NO" do not correctly handle split transactions — they see the `(SPLIT)` parent row instead of individual split lines.
