"""Regression tests for ReportDatabaseManager (issue #399).

Before this fix, ReportDatabaseManager.__new__ always returned the same
cls._instance no matter what db_path was requested, and __init__ mutated
that single shared instance's _db_path in place. Every report across every
company shared one manager object, so a background report thread for
Company 1 could have its target database silently repointed to Company 2
mid-query if the user switched companies (or opened another report) before
it finished.
"""

import pytest

from model.reports.db_manager import get_db_manager, ReportDatabaseManager, _managers


@pytest.fixture(autouse=True)
def _clear_manager_cache():
    """Each test starts with a clean manager cache so tests don't leak
    instances into each other via the module-level dict."""
    _managers.clear()
    yield
    _managers.clear()


@pytest.mark.unit
class TestReportDatabaseManagerIsolation:
    def test_different_db_paths_get_different_instances(self):
        mgr_a = get_db_manager("/tmp/company_a.db")
        mgr_b = get_db_manager("/tmp/company_b.db")

        assert mgr_a is not mgr_b
        assert mgr_a._db_path == "/tmp/company_a.db"
        assert mgr_b._db_path == "/tmp/company_b.db"

    def test_same_db_path_reuses_the_same_instance(self):
        mgr_1 = get_db_manager("/tmp/company_a.db")
        mgr_2 = get_db_manager("/tmp/company_a.db")

        assert mgr_1 is mgr_2

    def test_switching_companies_does_not_mutate_earlier_managers_db_path(self):
        """The exact failure scenario from #399: get a manager for Company
        1, then request one for Company 2 - Company 1's manager must keep
        pointing at Company 1's file."""
        mgr_company1 = get_db_manager("/tmp/company1.db")
        get_db_manager("/tmp/company2.db")

        assert mgr_company1._db_path == "/tmp/company1.db"

    def test_manager_constructed_directly_is_independent_per_instance(self):
        """ReportDatabaseManager is no longer a class-wide singleton -
        constructing it directly must not affect other instances."""
        mgr_1 = ReportDatabaseManager("/tmp/one.db")
        mgr_2 = ReportDatabaseManager("/tmp/two.db")

        assert mgr_1 is not mgr_2
        assert mgr_1._db_path == "/tmp/one.db"
        assert mgr_2._db_path == "/tmp/two.db"
