"""Regression tests for the report cache manager singleton (issue #447).

get_cache_manager() was a bare singleton that ignored cache_dir on
subsequent calls - once created for one company's cache folder, every
other company's BaseReport (which passes a different per-company
cache_dir) silently reused the first company's on-disk cache directory
instead of its own. Same architectural mistake as the already-fixed
ReportDatabaseManager singleton (#399), in a sibling class.
"""

import pytest

from model.reports.cache_manager import get_cache_manager, ReportCacheManager, _cache_managers


@pytest.fixture(autouse=True)
def _clear_manager_cache():
    """Each test starts with a clean manager cache so tests don't leak
    instances into each other via the module-level dict."""
    _cache_managers.clear()
    yield
    _cache_managers.clear()


@pytest.mark.unit
class TestReportCacheManagerIsolation:
    def test_different_cache_dirs_get_different_instances(self, tmp_path):
        dir_a = str(tmp_path / "company_a" / "cache")
        dir_b = str(tmp_path / "company_b" / "cache")

        mgr_a = get_cache_manager(dir_a)
        mgr_b = get_cache_manager(dir_b)

        assert mgr_a is not mgr_b
        assert mgr_a.cache_dir == dir_a
        assert mgr_b.cache_dir == dir_b

    def test_same_cache_dir_reuses_the_same_instance(self, tmp_path):
        cache_dir = str(tmp_path / "company_a" / "cache")

        mgr_1 = get_cache_manager(cache_dir)
        mgr_2 = get_cache_manager(cache_dir)

        assert mgr_1 is mgr_2

    def test_switching_companies_does_not_repoint_earlier_managers_cache_dir(self, tmp_path):
        """The exact failure scenario from #447: get a cache manager for
        Company 1, then request one for Company 2 - Company 1's manager
        must keep pointing at Company 1's cache folder."""
        dir_1 = str(tmp_path / "company1" / "cache")
        dir_2 = str(tmp_path / "company2" / "cache")

        mgr_company1 = get_cache_manager(dir_1)
        get_cache_manager(dir_2)

        assert mgr_company1.cache_dir == dir_1

    def test_no_cache_dir_returns_none_not_a_stale_instance(self, tmp_path):
        get_cache_manager(str(tmp_path / "company_a" / "cache"))
        assert get_cache_manager(None) is None
