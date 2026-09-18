"""Regression test for client dashboard filename resolution (issue #424).

update_last_accessed/show_quick_stats recomputed the company's db
filename as name.lower().replace(' ', '_') + '.db' instead of using the
registry's stored db_filename - the same root-cause class as the
critical company-delete issue (#401). For any company name with
characters the creation-time sanitizer stripped/altered, this guess
won't match the real file and both features silently no-op / show
"not found".
"""

import pytest

from model.company_registry import CompanyRegistry
from view.client_frame import ClientFrame


def _make_frame(users_db):
    frame = ClientFrame.__new__(ClientFrame)
    frame.users_db = users_db
    return frame


@pytest.mark.unit
class TestClientDashboardFilenameResolution:
    def test_resolves_real_filename_not_a_guess(self, users_db, tmp_path):
        registry = CompanyRegistry(users_db)
        real_db_path = str(tmp_path / "bobs_cafe_grill.db")
        registry.register_company("Bob's Cafe & Grill", real_db_path)

        frame = _make_frame(users_db)
        resolved = frame._resolve_company_db_file("Bob's Cafe & Grill")

        assert resolved == real_db_path
        # The broken guess would never have matched this real filename.
        guessed = "bob's cafe & grill".lower().replace(' ', '_') + '.db'
        assert resolved != guessed

    def test_unknown_company_returns_none_not_a_guess(self, users_db):
        frame = _make_frame(users_db)
        assert frame._resolve_company_db_file("Does Not Exist") is None
