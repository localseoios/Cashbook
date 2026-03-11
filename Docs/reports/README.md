# Cashbook Reports System Documentation

This folder contains detailed documentation for each report in the Cashbook application, explaining how data is sourced, calculated, and displayed.

## Reports Overview

| Report | File | Description |
|--------|------|-------------|
| [GST Return](GST_RETURN.md) | `model/gst_report.py` | NZ IR372 format GST return with Boxes 5-15 |
| [Profit & Loss](PROFIT_LOSS.md) | `model/reports/profit_loss_report.py` | Income vs expense by category |
| [Trial Balance](TRIAL_BALANCE.md) | `model/reports/trial_balance_report.py` | Debits vs credits balance |
| [Audit Trail](AUDIT_TRAIL.md) | `model/reports/audit_trail_report.py` | Chronological transactions with running balance |
| [Cash Flow](CASH_FLOW.md) | `model/reports/cash_flow_report.py` | Operating/Investing/Financing activities |
| [Detailed Report](DETAILED_REPORT.md) | `model/reports/detailed_transaction_report.py` | Transactions grouped by type and category |
| [Chart of Accounts](CHART_OF_ACCOUNTS.md) | `model/reports/chart_of_accounts_report.py` | All categories with codes and statistics |

## Core Architecture

| Component | File | Purpose |
|-----------|------|---------|
| GST View | `utils/db_utils.py` | `v_transaction_gst` SQL view — single source of truth for GST calculations |
| Base Report | `model/reports/base_report.py` | Abstract classes: BaseReport, StandardReport, IncomeExpenseReport |
| GST Calculator | `model/gst_calculator.py` | NZ GST-inclusive math with Decimal precision |
| GST Manager | `model/gst_manager.py` | Period summaries, NZ boxes, caching |
| DB Manager | `model/reports/db_manager.py` | Connection pooling, query execution |
| Cache Manager | `model/reports/cache_manager.py` | Hash-based cache invalidation |
| Formatters | `model/reports/formatters.py` | Currency, date, percentage formatting |
| Report UI | `view/reports_main_frame.py` | Report selection, rendering, PDF/CSV/Excel export |

## Data Flow

```
transactions table ─┐
                     ├─→ v_transaction_gst view ──→ Report queries ──→ Calculations ──→ UI display
split_transaction    │     (per-line GST calc)        (by category)     (totals, %)      (text/PDF)
  _lines table ──────┘
```

## Audit Findings

See [AUDIT_FINDINGS.md](AUDIT_FINDINGS.md) for critical bugs found during the audit, particularly around split transaction handling in reports.
