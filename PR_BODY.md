## Summary

```text
Rules Management → select only uncoded transactions → apply type-compatible rules
Split transaction → validate against existing bank entry → preserve bank amount and date
Ledger → keep coding position → show calculated GST beside the rate
Rule forms → type to filter category choices
```

Fixes the confirmed accounting defects and client coding issues in separate commits. Category header sorting was already present in the base branch.

## Evidence

- **Before:** “Apply to Uncategorized” could overwrite manually coded transactions. Batch rules could assign an expense category to income. Splitting a $100 bank entry could change it to $40, and a duplicate split could double its GST gross.
- **After:** the model and reporting checks pass with the fixes in place. `LC_ALL=C venv/bin/python -m pytest -q -o addopts='' tests/test_rules_engine.py tests/test_split_transaction.py tests/test_gst_manager.py tests/test_gst_report.py tests/test_transaction_manager.py tests/test_sort_transactions_alphabetical.py` produced **71 passed** in the working checkout.

The packaged desktop UI still needs manual verification. Category sorting across more than the first 5,000 displayed transactions remains a separate paging issue.

## Merge Danger

**Door:** two-way

**Blast Radius:** accounting

Existing splits and bank transactions need regression checks in a representative company database. The split validation intentionally rejects a change to the original amount or date when editing allocations on an existing transaction.
