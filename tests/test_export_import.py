"""
Round-trip tests for the company export/import system.

Tests cover:
  1. Export creates a valid ZIP with expected files
  2. Export metadata contains correct table counts and SHA256 hash
  3. validate_export_file() passes on a valid export
  4. validate_export_file() fails on corrupted data
  5. Round-trip: export then import preserves record counts
"""

import hashlib
import json
import os
import sqlite3
import tempfile
import zipfile

import pytest

# ---------------------------------------------------------------------------
# Helpers — build a minimal company database that the exporter can read
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    balance REAL DEFAULT 0,
    created_date TEXT
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    parent_id INTEGER
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    description TEXT,
    amount REAL NOT NULL,
    type TEXT NOT NULL,
    account_id INTEGER,
    category_id INTEGER
);

CREATE TABLE IF NOT EXISTS metadata (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

SEED_SQL = """
INSERT INTO accounts (name, type, balance, created_date)
VALUES ('Cash', 'asset', 1000.00, '2026-01-01'),
       ('Bank', 'asset', 5000.00, '2026-01-01');

INSERT INTO categories (name, type)
VALUES ('Salary', 'income'),
       ('Rent', 'expense'),
       ('Utilities', 'expense');

INSERT INTO transactions (date, description, amount, type, account_id, category_id)
VALUES ('2026-01-15', 'Monthly salary', 3000.00, 'income', 1, 1),
       ('2026-01-20', 'Office rent', 1200.00, 'expense', 2, 2),
       ('2026-01-25', 'Electricity bill', 150.00, 'expense', 2, 3),
       ('2026-02-15', 'Monthly salary', 3000.00, 'income', 1, 1);

INSERT INTO metadata (key, value)
VALUES ('company_name', 'Test Company'),
       ('financial_year_start', '2026-01-01');
"""

EXPECTED_COUNTS = {
    "accounts": 2,
    "categories": 3,
    "transactions": 4,
    "metadata": 2,
}


def _create_test_db(db_path: str) -> None:
    """Create a minimal company database with seed data."""
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)
    conn.executescript(SEED_SQL)
    conn.commit()
    conn.close()


def _make_exporter(db_path: str):
    """Instantiate CompanyExportImport with project root on sys.path."""
    import sys

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    from utils.company_export_import import CompanyExportImport

    return CompanyExportImport(db_path)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def tmp_env(tmp_path):
    """Provide a temp directory with a seeded company DB and an export path."""
    db_path = str(tmp_path / "test_company.db")
    export_path = str(tmp_path / "test_export.cbk")
    _create_test_db(db_path)
    return db_path, export_path, tmp_path


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestExportCreatesValidZip:
    """Scenario 1 — Export creates a valid ZIP with the expected files."""

    def test_zip_contains_required_files(self, tmp_env):
        db_path, export_path, _ = tmp_env
        exporter = _make_exporter(db_path)

        result = exporter.export_company(export_path)

        assert result["success"] is True
        assert os.path.exists(export_path)

        with zipfile.ZipFile(export_path, "r") as zf:
            names = zf.namelist()
            assert "company_data.json" in names
            assert "export_metadata.json" in names
            assert "README.txt" in names


@pytest.mark.integration
class TestExportMetadata:
    """Scenario 2 — Metadata contains correct table counts and integrity hash."""

    def test_table_counts_match(self, tmp_env):
        db_path, export_path, _ = tmp_env
        exporter = _make_exporter(db_path)
        result = exporter.export_company(export_path)
        metadata = result["metadata"]

        for table, expected in EXPECTED_COUNTS.items():
            info = metadata["table_info"][table]
            assert info["exported"] is True, f"{table} was not exported"
            assert info["record_count"] == expected, (
                f"{table}: expected {expected} records, got {info['record_count']}"
            )

        assert metadata["total_records"] == sum(EXPECTED_COUNTS.values())
        assert metadata["total_tables"] == len(EXPECTED_COUNTS)

    def test_integrity_hash_is_valid_sha256(self, tmp_env):
        db_path, export_path, _ = tmp_env
        exporter = _make_exporter(db_path)
        result = exporter.export_company(export_path)

        h = result["metadata"]["data_integrity_hash"]
        assert len(h) == 64
        # Must be valid hex
        int(h, 16)

    def test_integrity_hash_matches_data(self, tmp_env):
        db_path, export_path, _ = tmp_env
        exporter = _make_exporter(db_path)
        exporter.export_company(export_path)

        with zipfile.ZipFile(export_path, "r") as zf:
            with zf.open("company_data.json") as f:
                company_data = json.load(f)
            with zf.open("export_metadata.json") as f:
                metadata = json.load(f)

        recalculated = hashlib.sha256(
            json.dumps(company_data, sort_keys=True, default=str).encode()
        ).hexdigest()

        assert recalculated == metadata["data_integrity_hash"]


@pytest.mark.integration
class TestValidateExportFile:
    """Scenarios 3 & 4 — validate_export_file on valid and corrupted files."""

    def test_valid_export_passes_validation(self, tmp_env):
        db_path, export_path, _ = tmp_env
        exporter = _make_exporter(db_path)
        exporter.export_company(export_path)

        result = exporter.validate_export_file(export_path)

        assert result["valid"] is True
        assert "metadata" in result

    def test_corrupted_data_fails_validation(self, tmp_env):
        db_path, export_path, tmp_path = tmp_env
        exporter = _make_exporter(db_path)
        exporter.export_company(export_path)

        # Tamper with the data inside the ZIP
        corrupted_path = str(tmp_path / "corrupted_export.cbk")
        with zipfile.ZipFile(export_path, "r") as zf_in:
            with zf_in.open("export_metadata.json") as f:
                metadata = json.load(f)

        # Write a new ZIP with altered data but original metadata
        tampered_data = {"accounts": [{"id": 999, "name": "FAKE"}]}
        with zipfile.ZipFile(corrupted_path, "w", zipfile.ZIP_DEFLATED) as zf_out:
            zf_out.writestr(
                "company_data.json",
                json.dumps(tampered_data, indent=2),
            )
            zf_out.writestr(
                "export_metadata.json",
                json.dumps(metadata, indent=2),
            )

        result = exporter.validate_export_file(corrupted_path)

        assert result["valid"] is False
        assert "integrity" in result["error"].lower()

    def test_missing_file_fails_validation(self, tmp_env):
        db_path, _, tmp_path = tmp_env
        exporter = _make_exporter(db_path)

        incomplete_path = str(tmp_path / "incomplete.cbk")
        with zipfile.ZipFile(incomplete_path, "w") as zf:
            zf.writestr("export_metadata.json", "{}")

        result = exporter.validate_export_file(incomplete_path)

        assert result["valid"] is False
        assert "missing" in result["error"].lower() or "company_data" in result["error"].lower()

    def test_nonexistent_file_fails_validation(self, tmp_env):
        db_path, _, tmp_path = tmp_env
        exporter = _make_exporter(db_path)

        result = exporter.validate_export_file(str(tmp_path / "does_not_exist.cbk"))

        assert result["valid"] is False


@pytest.mark.integration
class TestRoundTrip:
    """Scenario 5 — Export then import preserves record counts.

    NOTE: The full import_company() path calls
    ``Database().init_company_db()`` which depends on application
    infrastructure.  We mock that single method so the rest of the
    import logic (data insertion, integrity check) runs for real.
    """

    def test_export_import_preserves_records(self, tmp_env):
        db_path, export_path, tmp_path = tmp_env
        exporter = _make_exporter(db_path)
        export_result = exporter.export_company(export_path)
        assert export_result["success"] is True

        # Prepare a fresh target database with the same schema
        import_db_path = str(tmp_path / "imported_company.db")
        _create_empty_schema(import_db_path)

        from unittest.mock import patch

        with patch.object(
            type(exporter),
            "_create_company_database",
            return_value=import_db_path,
        ):
            import_result = exporter.import_company(export_path, "Imported Co")

        assert import_result["success"] is True, import_result.get("message")
        assert import_result["import_results"]["total_imported"] == sum(
            EXPECTED_COUNTS.values()
        )

        # Verify actual row counts in the imported database
        conn = sqlite3.connect(import_db_path)
        cursor = conn.cursor()
        for table, expected in EXPECTED_COUNTS.items():
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            actual = cursor.fetchone()[0]
            assert actual == expected, (
                f"{table}: expected {expected} rows after import, got {actual}"
            )
        conn.close()


# ---------------------------------------------------------------------------
# Helper for round-trip test — empty DB with matching schema
# ---------------------------------------------------------------------------

def _create_empty_schema(db_path: str) -> None:
    """Create an empty database with the company schema (no seed data)."""
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Zip Slip protection on import
# ---------------------------------------------------------------------------

class TestSafeExtractall:
    """import_company() extracts an externally-supplied (untrusted) ZIP —
    it must reject path-traversal members instead of writing outside the
    extraction directory."""

    def test_rejects_path_traversal_member(self, tmp_path):
        from utils.company_export_import import _safe_extractall

        evil_zip_path = tmp_path / "evil.zip"
        with zipfile.ZipFile(evil_zip_path, "w") as zf:
            zf.writestr("../../../../tmp/evil_planted_file.txt", "pwned")

        dest_dir = tmp_path / "extract_here"
        dest_dir.mkdir()

        with zipfile.ZipFile(evil_zip_path, "r") as zf:
            with pytest.raises(ValueError, match="Unsafe path"):
                _safe_extractall(zf, str(dest_dir))

        # Nothing should have been planted outside dest_dir
        assert not os.path.exists("/tmp/evil_planted_file.txt")

    def test_extracts_normal_archive_unchanged(self, tmp_path):
        from utils.company_export_import import _safe_extractall

        good_zip_path = tmp_path / "good.zip"
        with zipfile.ZipFile(good_zip_path, "w") as zf:
            zf.writestr("export_metadata.json", '{"ok": true}')
            zf.writestr("subdir/company_data.json", '{"data": []}')

        dest_dir = tmp_path / "extract_here"
        dest_dir.mkdir()

        with zipfile.ZipFile(good_zip_path, "r") as zf:
            _safe_extractall(zf, str(dest_dir))

        assert (dest_dir / "export_metadata.json").exists()
        assert (dest_dir / "subdir" / "company_data.json").exists()
