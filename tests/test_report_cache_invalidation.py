"""Regression test for report cache invalidation on date-range-less
reports (issue #416).

_get_data_hash() returned None whenever date_from/date_to weren't both
set (e.g. ChartOfAccountsReport instantiated without a date range).
cache_manager.load()'s `if current_data_hash and cache_data.get('data_hash')
!= current_data_hash` check treats None as falsy, so the whole hash
comparison was skipped - cache invalidation was silently disabled
entirely for these reports, which could then serve stale results for up
to the cache TTL after categories/transactions actually changed.
"""

import pytest

from model.category import Category
from model.reports.chart_of_accounts_report import ChartOfAccountsReport


@pytest.mark.unit
class TestDateRangelessReportCacheHash:
    def test_dated_report_hash_changes_when_opening_balance_or_date_changes(self, company_db):
        from model.account import Account
        from model.reports.cash_flow_report import CashFlowReport

        account = Account(company_db)
        aid = account.create_account('Cash', 'Cash', 'NZD', 100,
                                     opening_balance_date='2025-01-01')
        report = CashFlowReport(company_db, '2025-01-01', '2025-12-31')
        first = report._get_data_hash()
        account.update_account(aid, opening_balance_date='2025-02-01')
        second = report._get_data_hash()
        account.update_account(aid, opening_balance=200)
        assert first != second
        assert second != report._get_data_hash()

    def test_hash_is_not_none_without_a_date_range(self, company_db):
        report = ChartOfAccountsReport(company_db)
        assert report._get_data_hash() is not None

    def test_hash_changes_when_a_category_is_added(self, company_db):
        report = ChartOfAccountsReport(company_db)
        hash_before = report._get_data_hash()

        cat = Category(company_db)
        cat.create_category("New Category", "Expense")

        hash_after = report._get_data_hash()
        assert hash_after != hash_before

    def test_generate_reflects_a_newly_added_category_not_stale_cache(self, company_db):
        """End-to-end: without this fix, the second generate() call could
        silently return the cached result from before the category was
        added, since the hash mismatch was never checked."""
        report1 = ChartOfAccountsReport(company_db)
        results1 = report1.generate()
        initial_count = results1["total_categories"]

        cat = Category(company_db)
        cat.create_category("Freshly Added Category", "Expense")

        report2 = ChartOfAccountsReport(company_db)
        results2 = report2.generate()

        assert results2["total_categories"] == initial_count + 1
