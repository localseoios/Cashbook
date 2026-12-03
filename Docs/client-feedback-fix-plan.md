# Client feedback and accounting defect fix plan

Scope: client feedback items 2–6 and the additional defects confirmed in the current checkout. Company editing is already available. Category header sorting is already implemented and needs release verification.

## 1. Protect transaction data first

- **Rules Management, Apply to Uncategorized:** select only rows whose category is actually unset or the designated Uncategorized category. Recheck eligibility at update time so a previously coded row cannot be overwritten. Reuse the same definition in the ledger's batch rule command.
- **Rules, category compatibility:** make the batch application and inline matching-notes update use the existing type-aware rule/category validation. Keep existing manually assigned categories unless the user deliberately invokes the command to recategorise all.
- **Split an existing transaction:** retain its bank amount, date, type, and account. Require the signed split lines to equal the original amount before saving. Revalidate when editing a split and recalculate affected account balances as needed. Check existing split parents before adding a database uniqueness constraint and handle its error in the dialog.
- **Split dates and GST:** use the parent transaction's date and account for report allocation when splitting an existing bank entry. Confirm GST lines sum correctly and appear once per parent.

Acceptance checks: manually coded rows survive “Apply to Uncategorized”; expense categories do not land on income rows; a reconciled $100 expense remains a $100 bank expense after a $60/$40 split; an incompatible or duplicate split fails without changing stored rows; GST reports show the split once in the bank transaction's period and account.

## 2. Finish the client coding workflow

- **GST at coding time:** calculate and show the currency GST amount for the selected category alongside the existing rate. Refresh both on inline category changes and transaction edits. Sum per-line GST for splits using the existing calculation convention.
- **Position after coding:** update visible rows in place after matching-note categorisation where possible. On a full refresh, restore filters, sort, selected transaction IDs, focus and scroll anchor. Handle the case where a coded row leaves the Uncategorized filter by anchoring to the next visible row. Apply the same restoration to edit and split saves.
- **Rule category search:** replace the read-only category selector in both Rules Management and Create Rule from Reference with the existing category autocomplete. Save only a resolved category ID.
- **Category sorting:** verify ascending and descending behavior in the packaged build. If filtered results exceed the 5,000-row display limit, sort the full filtered set before paging or provide a query-backed page so the header reflects all matching transactions.

Acceptance checks: changing a category immediately updates the GST amount; repeated coding does not jump to the top or discard an active filter; typing a partial category name works in both rule forms; category ordering includes transactions beyond the first displayed page.

## 3. Regression and release checks

- Add focused tests for the data-loss and accounting cases in section 1, including retry/duplicate-split behavior and rollback on invalid allocations.
- Run the existing transaction, rule, split and GST tests, followed by the full suite.
- Exercise the actual desktop build with a company containing coded and uncategorised transactions, a reconciled bank entry, mixed GST categories, and more than one screen of transactions.
- Document the available Edit Transaction and Split Transaction actions in the client-facing help or release response. Verify the packaged build includes the already implemented category sort and scroll widget correction.

Order: complete section 1 before release, then section 2, then the packaged application checks. Make each change in the existing model/view module that owns the behavior and avoid new frameworks or duplicate calculation paths.
