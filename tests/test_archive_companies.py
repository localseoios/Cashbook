"""Regression tests for the "Archive old companies" feature (issue #402).

archive_companies() filtered candidate files with
`if file.endswith('.db') and 'company_' in file`, but real company db
files are named "<slug>.db" with no 'company_' substring anywhere in the
actual naming convention (main.py / view/admin/dialogs.py both produce
e.g. "acme_corp.db"), so the feature matched zero files, ever, no matter
how old a company was.
"""

import os
import time

import pytest

from model.company_registry import CompanyRegistry
from view.admin.company_mixin import CompanyManagementMixin
from datetime import datetime, timedelta


def _make_old_file(path, days_old):
    open(path, "w").close()
    old_time = time.time() - (days_old * 86400)
    os.utime(path, (old_time, old_time))


@pytest.mark.unit
class TestFindArchiveCandidates:
    def test_finds_registered_company_older_than_cutoff(self, users_db, tmp_path):
        registry = CompanyRegistry(users_db)
        old_path = str(tmp_path / "acme_corp.db")
        _make_old_file(old_path, days_old=400)
        registry.register_company("Acme Corp", old_path)

        cutoff = datetime.now() - timedelta(days=365)
        candidates = CompanyManagementMixin._find_archive_candidates(registry, cutoff)

        assert len(candidates) == 1
        assert candidates[0]['name'] == "Acme Corp"

    def test_ignores_recently_modified_company(self, users_db, tmp_path):
        registry = CompanyRegistry(users_db)
        recent_path = str(tmp_path / "new_co.db")
        _make_old_file(recent_path, days_old=10)
        registry.register_company("New Co", recent_path)

        cutoff = datetime.now() - timedelta(days=365)
        candidates = CompanyManagementMixin._find_archive_candidates(registry, cutoff)

        assert candidates == []

    def test_ignores_registry_entry_with_missing_file(self, users_db, tmp_path):
        registry = CompanyRegistry(users_db)
        registry.register_company("Ghost Co", str(tmp_path / "does_not_exist.db"))

        cutoff = datetime.now() - timedelta(days=365)
        candidates = CompanyManagementMixin._find_archive_candidates(registry, cutoff)

        assert candidates == []

    def test_does_not_require_company_prefix_in_filename(self, users_db, tmp_path):
        """The exact bug: real filenames never contain 'company_'."""
        registry = CompanyRegistry(users_db)
        old_path = str(tmp_path / "smith_and_co_ltd.db")
        _make_old_file(old_path, days_old=500)
        registry.register_company("Smith and Co Ltd", old_path)
        assert "company_" not in os.path.basename(old_path)

        cutoff = datetime.now() - timedelta(days=365)
        candidates = CompanyManagementMixin._find_archive_candidates(registry, cutoff)

        assert len(candidates) == 1


@pytest.mark.unit
class TestArchiveUpdatesRegistry:
    def test_update_company_can_change_db_filename(self, users_db, tmp_path):
        """After moving a company's file to the archive folder, the
        registry must be updated to point at the new location rather than
        left pointing at a path that no longer exists."""
        registry = CompanyRegistry(users_db)
        original_path = str(tmp_path / "old_co.db")
        registry.register_company("Old Co", original_path)
        company = registry.get_company_by_name("Old Co")

        new_path = str(tmp_path / "archived" / "old_co.db")
        registry.update_company(company['id'], db_filename=new_path)

        updated = registry.get_company_by_name("Old Co")
        assert updated['db_filename'] == new_path
