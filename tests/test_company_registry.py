"""Tests for model/company_registry.py — Company registration and management."""
import pytest

from model.company_registry import CompanyRegistry


@pytest.fixture
def registry(users_db):
    """CompanyRegistry operates on the users database."""
    return CompanyRegistry(users_db)


class TestRegisterCompany:
    def test_register_basic(self, registry):
        cid = registry.register_company(
            name="Test Corp",
            db_filename="test_corp.db",
        )
        assert isinstance(cid, int)
        assert cid > 0

    def test_register_with_details(self, registry):
        cid = registry.register_company(
            name="Acme Ltd",
            db_filename="acme.db",
            phone="09-555-1234",
            email="info@acme.co.nz",
            trd_no="123-456-789",
            description="Test company",
            currency_code="NZD",
        )
        company = registry.get_company_by_id(cid)
        assert company is not None
        assert company["name"] == "Acme Ltd"
        assert company["email"] == "info@acme.co.nz"
        assert company["trd_no"] == "123-456-789"


class TestRetrieveCompany:
    def test_get_by_id(self, registry):
        cid = registry.register_company("Corp A", "corp_a.db")
        company = registry.get_company_by_id(cid)
        assert company["name"] == "Corp A"

    def test_get_by_name(self, registry):
        registry.register_company("Unique Name Ltd", "unique.db")
        company = registry.get_company_by_name("Unique Name Ltd")
        assert company is not None
        assert company["db_filename"] == "unique.db"

    def test_get_all_companies(self, registry):
        registry.register_company("A Co", "a.db")
        registry.register_company("B Co", "b.db")
        registry.register_company("C Co", "c.db")

        companies = registry.get_all_companies()
        assert len(companies) >= 3

    def test_get_nonexistent(self, registry):
        assert registry.get_company_by_id(9999) is None


class TestUpdateCompany:
    def test_renamed_company_uses_original_database_file(self, registry, users_db, tmp_path):
        from model.database import Database

        company_file = tmp_path / "old_name.db"
        company_file.touch()
        company_id = registry.register_company("Old Name", str(company_file))
        registry.update_company(company_id, name="New Name")

        assert Database(users_db).get_company_db_path("New Name") == str(company_file)
        assert registry.get_company_by_name("New Name")["id"] == company_id

    def test_edit_dialog_renames_company_without_changing_ird_or_file(
        self, registry, users_db, tmp_path
    ):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from model.database import Database
        from utils.db_utils import get_db_connection
        from view.admin.dialogs import CompanyEditDialog

        company_file = tmp_path / "original.db"
        with get_db_connection(str(company_file)) as (conn, cursor):
            cursor.execute("CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT)")
            cursor.execute("INSERT INTO metadata VALUES ('company_name', 'Old Name')")
            cursor.execute("INSERT INTO metadata VALUES ('company_trd_no', '123456789')")
            conn.commit()
        company_id = registry.register_company("Old Name", str(company_file), trd_no="123456789")
        dialog = CompanyEditDialog.__new__(CompanyEditDialog)
        dialog.db = Database(users_db)
        dialog.parent = SimpleNamespace()
        dialog.dialog = SimpleNamespace(destroy=Mock())
        dialog.company_name = "Old Name"
        for field, value in {
            "name_var": "New Name", "phone_var": "", "email_var": "",
            "trd_no_var": "123456789", "description_var": "",
            "category_var": "", "currency_var": "NZD - New Zealand Dollar",
        }.items():
            setattr(dialog, field, SimpleNamespace(get=lambda value=value: value))

        with patch("model.currency_manager.CurrencyService"), patch("view.admin.dialogs.messagebox"):
            dialog.save_changes()

        assert dialog.result is True
        assert registry.get_company_by_name("New Name")["id"] == company_id
        assert registry.get_company_by_name("New Name")["trd_no"] == "123456789"
        assert dialog.db.get_company_db_path("New Name") == str(company_file)
        with get_db_connection(str(company_file)) as (conn, cursor):
            cursor.execute("SELECT value FROM metadata WHERE key = 'company_name'")
            assert cursor.fetchone()[0] == "New Name"

    def test_update_name(self, registry):
        cid = registry.register_company("Old Corp", "old.db")
        result = registry.update_company(cid, name="New Corp")
        assert result is True

        company = registry.get_company_by_id(cid)
        assert company["name"] == "New Corp"

    def test_update_contact_info(self, registry):
        cid = registry.register_company("Corp", "corp.db")
        registry.update_company(cid, phone="09-111-2222", email="new@corp.com")

        company = registry.get_company_by_id(cid)
        assert company["phone"] == "09-111-2222"
        assert company["email"] == "new@corp.com"


class TestDeleteCompany:
    def test_delete_company(self, registry):
        cid = registry.register_company("Doomed Corp", "doomed.db")
        result = registry.delete_company(cid)
        assert result is not None
        assert registry.get_company_by_id(cid) is None
