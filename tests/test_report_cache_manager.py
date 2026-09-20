"""Regression test for report cache self-cleaning (issue #418).

clear_expired() had zero callers anywhere in the codebase - nothing ever
purged expired cache JSON files, so reports/cache/ grew unbounded over
the app's lifetime instead of self-cleaning as the TTL design implies.
"""

import json
import os
from datetime import datetime, timedelta

import pytest

from model.reports.cache_manager import ReportCacheManager


def _write_cache_file(cache_dir, filename, expires_at):
    path = os.path.join(cache_dir, filename)
    with open(path, 'w') as f:
        json.dump({
            'report_name': 'Test Report',
            'version': 1,
            'parameters': {},
            'results': {},
            'data_hash': None,
            'created_at': datetime.now().isoformat(),
            'expires_at': expires_at.isoformat(),
        }, f)
    return path


@pytest.mark.unit
class TestReportCacheSelfCleans:
    def test_expired_entries_purged_on_construction(self, tmp_path):
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)
        expired_path = _write_cache_file(
            cache_dir, "expired.json", datetime.now() - timedelta(hours=1)
        )

        assert os.path.exists(expired_path)
        ReportCacheManager(cache_dir)

        assert not os.path.exists(expired_path)

    def test_valid_entries_kept_on_construction(self, tmp_path):
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)
        valid_path = _write_cache_file(
            cache_dir, "valid.json", datetime.now() + timedelta(hours=1)
        )

        ReportCacheManager(cache_dir)

        assert os.path.exists(valid_path)

    def test_second_manager_for_same_dir_finds_no_leftover_expired_entries(self, tmp_path):
        """Simulates the real-world hook: a new ReportCacheManager gets
        constructed each time a report/company session starts - it must
        not accumulate expired files across repeated constructions."""
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)
        _write_cache_file(cache_dir, "expired1.json", datetime.now() - timedelta(hours=2))

        ReportCacheManager(cache_dir)
        _write_cache_file(cache_dir, "expired2.json", datetime.now() - timedelta(hours=1))
        ReportCacheManager(cache_dir)

        remaining = [f for f in os.listdir(cache_dir) if f.endswith('.json')]
        assert remaining == []
