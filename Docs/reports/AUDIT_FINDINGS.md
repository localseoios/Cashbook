# Report System Audit Findings

## Date: March 11, 2026

This document records all bugs, data accuracy issues, and inconsistencies found during a thorough audit of the Cashbook reporting system. These issues affect the correctness of GST Return, Profit & Loss, Trial Balance, Audit Trail, Cash Flow, and Detailed Transaction reports.

---

## CRITICAL BUG #1: Split Transaction Lines Use Wrong Type in GST View

**File:** `utils/db_utils.py` line 78
**Severity:** CRITICAL — causes income/expense misclassification
**Affects:** ALL reports that use `v_transaction_gst` (GST Return, P&L, Trial Balance, Detailed Report)

### Problem

The `v_transaction_gst` view's UNION ALL for split lines uses `st.type` (the **parent** split transaction's type) instead of `stl.type` (the individual **line's** type):

```sql
-- Current (WRONG):
SELECT
    st.parent_transaction_id as transaction_id,
    st.account_id,
    st.date,
    stl.description as description,
    stl.amount as gross_amount,
    st.type,                          -- ← BUG: parent type, not line type
    stl.category_id,
    ...
```

### Impact

If a split transaction (parent type = 'expense') has a line that is actually income (line type = 'income'), that line appears as an **expense** in all reports. This explains the client's complaint: "expenses show in income side" — because split lines with different types than their parent are misclassified.

### Fix Required

Change `st.type` to `COALESCE(stl.type, st.type)` so each line uses its own type, falling back to the parent type for older data that lacks the `type` column.

---

## CRITICAL BUG #2: GST View Schema Missing `type` Column on Split Lines

**File:** `utils/db_utils.py` lines 28-37
**Severity:** CRITICAL — prevents fix of Bug #1

### Problem

The `_GST_VIEW_SPLIT_TABLES` CREATE TABLE statement for `split_transaction_lines` does not include the `type` column:

```sql
CREATE TABLE IF NOT EXISTS split_transaction_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    split_transaction_id INTEGER NOT NULL,
    category_id INTEGER,
    account_id INTEGER,
    amount REAL NOT NULL,
    description TEXT,
    percentage REAL,
    line_order INTEGER DEFAULT 0
    -- MISSING: type TEXT NOT NULL DEFAULT 'expense'
);
```

When `ensure_gst_view()` runs on a fresh database or one where the table is being created for the first time, the `type` column won't exist in `split_transaction_lines`, making the view unable to reference `stl.type`.

### Fix Required

Add `type TEXT NOT NULL DEFAULT 'expense'` to the schema definition.

---

## CRITICAL BUG #3: Audit Trail Double-Counts Split Transactions

**File:** `model/reports/audit_trail_report.py` lines 123-151
**Severity:** HIGH — inflates totals, wrong running balance

### Problem

The Audit Trail queries the raw `transactions` table and LEFT JOINs to `v_transaction_gst`:

```sql
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
LEFT JOIN v_transaction_gst v ON v.transaction_id = t.id
```

For a split transaction:
- The `transactions` row has `description LIKE '%(SPLIT)%'` and the **full original amount**
- The `v_transaction_gst` view **excludes** `(SPLIT)` transactions but includes split lines (which share the same `transaction_id`)
- The LEFT JOIN matches **multiple** view rows per transaction, creating **duplicate rows**
- Income/expense columns use `t.amount` (the full amount), not split line amounts

### Impact

Split transactions appear with inflated amounts or duplicate rows. Running bank balance is wrong.

### Fix Required

Either:
1. Filter out `(SPLIT)` transactions and use `v_transaction_gst` directly, OR
2. Use a subquery/DISTINCT to avoid join fan-out

---

## CRITICAL BUG #4: Cash Flow Ignores Split Transaction Lines

**File:** `model/reports/cash_flow_report.py` lines 157-180
**Severity:** HIGH — split line categories lost, amounts wrong

### Problem

Cash Flow queries the raw `transactions` table:

```sql
SELECT t.id, t.date, t.description, t.amount, t.type,
       c.name as category_name, ...
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
```

For split transactions:
- The `(SPLIT)` parent row appears with the **original** category and **full** amount
- Individual split lines (which may have different categories) are **ignored**
- A $1,000 expense split into $700 Food + $300 Supplies shows as $1,000 under whatever category the parent had

### Impact

Cash Flow report misclassifies split transaction amounts — all money appears under the parent's category instead of being distributed to split line categories. Activity classification (Operating/Investing/Financing) is wrong for split lines.

### Fix Required

Query `v_transaction_gst` instead of raw `transactions` table.

---

## CRITICAL BUG #5: Trial Balance `_calculate_bank_movement` Ignores Splits

**File:** `model/reports/trial_balance_report.py` lines 128-148
**Severity:** HIGH — bank movement total incorrect

### Problem

```sql
SELECT SUM(CASE
    WHEN t.type = 'income' THEN t.amount
    WHEN t.type = 'expense' THEN -t.amount
    ELSE 0
END) AS movement
FROM transactions t
```

This queries the raw `transactions` table. For split transactions, the `(SPLIT)` row still exists with the full amount. Since the parent description has `(SPLIT)`, the parent amount is the **net of all split lines** (not the original amount after recent fixes). But the individual split line types are not considered — a split with mixed income/expense lines is treated as a single type.

### Fix Required

Use `v_transaction_gst` for accurate per-line type handling.

---

## MODERATE BUG #6: Chart of Accounts Counts Split Parent, Not Lines

**File:** `model/reports/chart_of_accounts_report.py` lines 111-128
**Severity:** MODERATE — transaction counts and totals are approximate

### Problem

Joins `categories` to `transactions` directly. Split parent transactions link to their **original** category, not the split line categories. Transaction counts per category are understated for split-line categories and overstated for the parent's original category.

---

## MODERATE BUG #7: GST Return Missing Category Breakdown in UI

**File:** `view/reports_main_frame.py` lines 903-1192
**Severity:** MODERATE — client requested category visibility

### Problem

The GST Return report **generates** `by_category` data (see `gst_report.py` line 162-180), but the `_format_gst_return()` method in `reports_main_frame.py` **never displays it**. The detailed report section only shows individual transactions — there is no category summary section.

The client said: "he also need categories to be shown in gst return."

### Fix Required

Add a "GST by Category" section to the GST Return display that shows the `by_category` breakdown.

---

## MODERATE BUG #8: Audit Trail Default GST Rate is 15%

**File:** `model/reports/audit_trail_report.py` line 135
**Severity:** MODERATE — zero-rated categories show 15% GST

### Problem

```sql
COALESCE(c.gst_percentage, 15) as gst_rate
```

If a category has no `gst_percentage` set (NULL), it defaults to 15%. It should default to 0% because uncategorized transactions should not have GST assumed.

### Fix Required

Change `COALESCE(c.gst_percentage, 15)` to `COALESCE(c.gst_percentage, 0)`.

---

## LOW BUG #9: Income Zero-Rated Classification

**Severity:** LOW — may explain "income values gone to zero rated"

### Problem

In the GST Return, any income transaction whose category has `gst_percentage = 0` is classified as "Zero Rated" (Box 6). If a category was **meant** to have 15% GST but the `gst_percentage` field was never set (left NULL or 0), all income under that category appears as zero-rated.

Combined with Bug #8 (Audit Trail defaults NULL to 15%), the same data shows differently across reports — income appears taxed in Audit Trail but zero-rated in GST Return.

### Fix Required

Ensure all categories have correct `gst_percentage` values. Add validation when creating/editing categories.

---

---

## SECOND AUDIT — Additional Findings (March 11, 2026)

The following issues were found during a deeper re-audit covering UI rendering, SQL queries, split transaction data flow, opening balances, and transfer handling.

---

## CRITICAL BUG #10: All-Accounts Opening Balance Inflated by Cartesian Product

**File:** `model/reports/audit_trail_report.py` lines 95-106, `model/reports/cash_flow_report.py` lines 134-145
**Severity:** CRITICAL — opening balance multiplied by transaction count
**GitHub:** #220

### Problem

The "All Accounts" opening balance query joins `accounts` to `transactions` without GROUP BY. With 2 accounts (opening_balance=100 each) and 10 pre-period transactions, `SUM(a.opening_balance)` = 100×10 + 100×10 = **2000 instead of 200**.

---

## HIGH BUG #11: Transfers Double-Counted in P&L and GST Reports

**File:** `utils/db_utils.py`, `model/gst_manager.py`, `model/reports/cash_flow_report.py`
**Severity:** HIGH — incorrect P&L and GST figures in single-account mode
**GitHub:** #221

### Problem

Transfers stored as paired income/expense transactions are included in all reports. In single-account mode, only one side appears, creating false profit/loss. In GST Return, non-taxable transfers are taxed if their category has GST.

---

## HIGH BUG #12: PDF Audit Trail Missing Expense GST in Grand Totals

**File:** `view/reports_main_frame.py` `_build_pdf_audit_trail()` ~line 2837
**Severity:** HIGH — incomplete financial data in PDF export
**GitHub:** #222

### Problem

The PDF grand totals row only includes `income_gst`. The `expense_gst` and `expense_net` values are completely missing from the PDF export.

---

## HIGH BUG #13: Report Cache Key Ignores account_id

**File:** `model/reports/db_manager.py` ~line 179
**Severity:** HIGH — wrong data served from cache
**GitHub:** #223

### Problem

Cache hash only considers date range + transaction count/sum, not account_id. A cached "All Accounts" report may be served when "Account 1" is requested.

---

## MODERATE BUG #14: SQL vs Python GST Rounding Inconsistency

**Severity:** MODERATE — 1-2 cent discrepancies possible
**GitHub:** #224

SQL `ROUND()` uses banker's rounding; Python `Decimal(ROUND_HALF_UP)` uses commercial rounding. Reports using the view may differ from individual GST calculations.

---

## MODERATE BUG #15: account_id=0 Treated as None in All Report Filters

**Severity:** MODERATE — affects all reports
**GitHub:** #225

All reports use `if self.account_id:` (falsy check). `account_id=0` is treated as None, skipping the filter.

---

## MODERATE BUG #16: Split Detection Relies on Fragile (SPLIT) String

**Severity:** MODERATE — false positives, silent failures
**GitHub:** #226

User-typed "(SPLIT)" in description causes false detection. Inconsistent patterns: "(SPLIT)" suffix vs "Split:" prefix. Case-sensitive matching.

---

## MODERATE BUG #17: NULL Category Type Excluded from Trial Balance

**File:** `model/reports/trial_balance_report.py` line 115
**Severity:** MODERATE
**GitHub:** #229

`WHERE c.type NOT IN ('income', 'expense')` — NULL category type evaluates to NULL (not TRUE), silently excluding uncategorized non-income/expense transactions.

---

## LOW BUG #18: Trial Balance Doesn't Display is_balanced Status

**GitHub:** #227

The report calculates `is_balanced` but the UI never displays it. Users have no visual confirmation.

---

## LOW BUG #19: Detailed Report Recalculates Gross Instead of Summing DB Values

**GitHub:** #228

Category subtotal gross = `net + gst` (recalculated) instead of summing `gross_amount` from DB. Potential rounding divergence.

---

## Complete Summary Table

| # | Bug | Severity | Reports Affected | GitHub |
|---|-----|----------|------------------|--------|
| 1 | Split lines use parent type | CRITICAL | All v_transaction_gst reports | #211 |
| 2 | Schema missing `type` column | CRITICAL | All | #212 |
| 3 | Audit Trail duplicate joins | HIGH | Audit Trail | #213 |
| 4 | Cash Flow ignores split lines | HIGH | Cash Flow | #214 |
| 5 | Bank movement ignores splits | HIGH | Trial Balance | #215 |
| 6 | Chart of Accounts wrong counts | MODERATE | Chart of Accounts | #216 |
| 7 | GST Return no category section | MODERATE | GST Return UI | #217 |
| 8 | Default GST rate 15% | MODERATE | Audit Trail | #218 |
| 9 | Zero-rated misclassification | LOW | GST Return | #219 |
| 10 | Opening balance Cartesian product | CRITICAL | Audit Trail, Cash Flow | #220 |
| 11 | Transfers double-counted | HIGH | P&L, GST, Cash Flow | #221 |
| 12 | PDF Audit Trail missing expense GST | HIGH | Audit Trail PDF | #222 |
| 13 | Cache key ignores account_id | HIGH | All (cache layer) | #223 |
| 14 | SQL vs Python rounding | MODERATE | All | #224 |
| 15 | account_id falsy check | MODERATE | All | #225 |
| 16 | Fragile (SPLIT) string detection | MODERATE | All split-related | #226 |
| 17 | NULL category in Trial Balance | MODERATE | Trial Balance | #229 |
| 18 | Trial Balance no balanced indicator | LOW | Trial Balance UI | #227 |
| 19 | Detailed Report gross recalculation | LOW | Detailed Report | #228 |
