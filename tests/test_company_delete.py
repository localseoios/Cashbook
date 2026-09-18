"""Regression tests for company deletion (issue #401).

delete_company_by_name, delete_selected_company, and
cleanup_orphaned_registry_entries all guessed the company's db filename as
name.lower().replace(' ', '_') + '.db' instead of using the registry's own
db_filename column. main.py's login flow additionally strips non-alphanumeric
characters that the guess in company_mixin.py/dialogs.py does not, so a
company name with an apostrophe or ampersand produces two different
filenames depending on which code path derives it - the registry entry
could get deleted while the real .db file (with all transactions) silently
survives, orphaned on disk, or vice versa. delete_selected_company also
never removed the registry entry at all.

_delete_company_completely() is a pure model-layer method (no tkinter),
so it's tested directly via a minimal fake `self` exposing just `db.users_db`.
"""

import os

import pytest

from model.company_registry import CompanyRegistry
from view.admin.company_mixin import CompanyManagementMixin


class _FakeDb:
    def __init__(self, users_db_path):
        self.users_db = users_db_path


class _FakeSelf:
    """Minimal stand-in for AdminFrame - _delete_company_completely only
    touches self.db.users_db, nothing tkinter-related."""
    def __init__(self, users_db_path):
        self.db = _FakeDb(users_db_path)


@pytest.mark.unit
class TestDeleteCompanyCompletely:
    def test_deletes_file_using_registry_filename_not_a_guess(self, users_db, tmp_path):
        registry = CompanyRegistry(users_db)
        # A name whose naive guess (name.lower().replace(' ', '_') + '.db')
        # would NOT match the real, registered filename - simulating
        # sanitizer drift between the code paths that derive filenames.
        real_db_path = str(tmp_path / "bobs_cafe_grill.db")
        open(real_db_path, "w").close()
        registry.register_company("Bob's Cafe & Grill", real_db_path)

        fake_self = _FakeSelf(users_db)
        success, message = CompanyManagementMixin._delete_company_completely(
            fake_self, "Bob's Cafe & Grill"
        )

        assert success
        assert not os.path.exists(real_db_path)
        assert registry.get_company_by_name("Bob's Cafe & Grill") is None

    def test_removes_registry_entry_even_when_file_already_missing(self, users_db, tmp_path):
        """Must not silently leave a stale registry row when the file is
        already gone - but must also not claim data was deleted."""
        registry = CompanyRegistry(users_db)
        missing_path = str(tmp_path / "already_gone.db")
        registry.register_company("Ghost Company", missing_path)

        fake_self = _FakeSelf(users_db)
        success, message = CompanyManagementMixin._delete_company_completely(
            fake_self, "Ghost Company"
        )

        assert success
        assert "no data was deleted" in message.lower()
        assert registry.get_company_by_name("Ghost Company") is None

    def test_unknown_company_reports_failure(self, users_db):
        fake_self = _FakeSelf(users_db)
        success, message = CompanyManagementMixin._delete_company_completely(
            fake_self, "Does Not Exist"
        )

        assert not success
        assert "not found" in message.lower()

    def test_does_not_delete_other_companies_file(self, users_db, tmp_path):
        """Two companies whose naive name-guess would collide/overlap must
        still resolve to their own distinct, registered files."""
        registry = CompanyRegistry(users_db)
        path_a = str(tmp_path / "company_a.db")
        path_b = str(tmp_path / "company_b.db")
        open(path_a, "w").close()
        open(path_b, "w").close()
        registry.register_company("Company A", path_a)
        registry.register_company("Company B", path_b)

        fake_self = _FakeSelf(users_db)
        CompanyManagementMixin._delete_company_completely(fake_self, "Company A")

        assert not os.path.exists(path_a)
        assert os.path.exists(path_b)
        assert registry.get_company_by_name("Company B") is not None
