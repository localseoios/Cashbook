"""Regression tests for the backup/restore system.

Tests the core backup logic (ZIP creation, metadata, validation) without
requiring a tkinter GUI.
"""

import hashlib
import json
import os
import tempfile
import zipfile

import pytest


def _hash_file(path):
    """SHA256 hex digest for a file (mirrors backup_mixin._hash_file)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _create_fake_db(directory, name, content=b"fake-sqlite-data"):
    """Create a small fake .db file and return its path."""
    path = os.path.join(directory, name)
    with open(path, "wb") as f:
        f.write(content)
    return path


def _build_backup_zip(db_files, zip_path, extra_metadata=None):
    """Programmatically create a backup ZIP matching the production format.

    Parameters
    ----------
    db_files : list[str]
        Absolute paths to .db files to include.
    zip_path : str
        Destination path for the ZIP archive.
    extra_metadata : dict | None
        Extra keys to merge into the metadata JSON.

    Returns
    -------
    str
        The path to the created ZIP file.
    """
    file_sizes = {}
    integrity_parts = []
    for db_file in sorted(db_files):
        file_sizes[os.path.basename(db_file)] = os.path.getsize(db_file)
        integrity_parts.append(_hash_file(db_file))

    integrity_hash = hashlib.sha256(
        "".join(integrity_parts).encode()
    ).hexdigest()

    metadata = {
        "version": "4.0.0",
        "created_at": "2026-03-29T12:00:00",
        "created_by": "admin",
        "backup_type": "Full",
        "files": [os.path.basename(f) for f in db_files],
        "file_sizes": file_sizes,
        "integrity_hash": integrity_hash,
    }
    if extra_metadata:
        metadata.update(extra_metadata)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for db_file in db_files:
            zf.write(db_file, os.path.basename(db_file))
        zf.writestr("backup_metadata.json", json.dumps(metadata, indent=2))

    return zip_path


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------

@pytest.mark.unit
class TestBackupCreation:
    """Test that a backup ZIP can be created programmatically."""

    def test_zip_is_created(self, tmp_path):
        db = _create_fake_db(tmp_path, "users.db")
        zip_path = str(tmp_path / "backup.zip")

        _build_backup_zip([db], zip_path)

        assert os.path.exists(zip_path)
        assert zipfile.is_zipfile(zip_path)

    def test_zip_contains_db_and_metadata(self, tmp_path):
        db1 = _create_fake_db(tmp_path, "users.db")
        db2 = _create_fake_db(tmp_path, "settings.db", content=b"settings-data")
        zip_path = str(tmp_path / "backup.zip")

        _build_backup_zip([db1, db2], zip_path)

        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()

        assert "users.db" in names
        assert "settings.db" in names
        assert "backup_metadata.json" in names

    def test_zip_db_content_matches_source(self, tmp_path):
        content = b"important-database-content-12345"
        db = _create_fake_db(tmp_path, "mycompany.db", content=content)
        zip_path = str(tmp_path / "backup.zip")

        _build_backup_zip([db], zip_path)

        with zipfile.ZipFile(zip_path, "r") as zf:
            assert zf.read("mycompany.db") == content


@pytest.mark.unit
class TestBackupMetadata:
    """Test that backup metadata JSON has all required fields."""

    REQUIRED_FIELDS = [
        "version",
        "created_at",
        "created_by",
        "backup_type",
        "files",
        "file_sizes",
        "integrity_hash",
    ]

    def _read_metadata(self, zip_path):
        with zipfile.ZipFile(zip_path, "r") as zf:
            return json.loads(zf.read("backup_metadata.json"))

    def test_all_required_fields_present(self, tmp_path):
        db = _create_fake_db(tmp_path, "users.db")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db], zip_path)

        meta = self._read_metadata(zip_path)
        for field in self.REQUIRED_FIELDS:
            assert field in meta, f"Missing required field: {field}"

    def test_files_list_matches_db_files(self, tmp_path):
        db1 = _create_fake_db(tmp_path, "users.db")
        db2 = _create_fake_db(tmp_path, "acme.db", content=b"acme-data")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db1, db2], zip_path)

        meta = self._read_metadata(zip_path)
        assert sorted(meta["files"]) == ["acme.db", "users.db"]

    def test_file_sizes_are_accurate(self, tmp_path):
        content = b"x" * 1024
        db = _create_fake_db(tmp_path, "sized.db", content=content)
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db], zip_path)

        meta = self._read_metadata(zip_path)
        assert meta["file_sizes"]["sized.db"] == 1024

    def test_backup_type_defaults_to_full(self, tmp_path):
        db = _create_fake_db(tmp_path, "users.db")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db], zip_path)

        meta = self._read_metadata(zip_path)
        assert meta["backup_type"] == "Full"

    def test_integrity_hash_is_sha256_hex(self, tmp_path):
        db = _create_fake_db(tmp_path, "users.db")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db], zip_path)

        meta = self._read_metadata(zip_path)
        h = meta["integrity_hash"]
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)


@pytest.mark.unit
class TestBackupValidation:
    """Test ZIP validation logic mirroring _validate_backup_zip."""

    def _validate_backup_zip(self, backup_file):
        """Standalone reimplementation of BackupMixin._validate_backup_zip."""
        if not zipfile.is_zipfile(backup_file):
            raise ValueError("Not a valid ZIP file")

        with zipfile.ZipFile(backup_file, "r") as zf:
            names = zf.namelist()

            if "backup_metadata.json" not in names:
                db_names = [n for n in names if n.endswith(".db")]
                return {"files": db_names, "version": "Unknown",
                        "created_at": "Unknown", "legacy": True}

            meta = json.loads(zf.read("backup_metadata.json"))

            integrity_parts = []
            for fname in sorted(meta.get("files", [])):
                if fname in names:
                    h = hashlib.sha256(zf.read(fname)).hexdigest()
                    integrity_parts.append(h)

            expected_hash = meta.get("integrity_hash", "")
            actual_hash = hashlib.sha256(
                "".join(integrity_parts).encode()
            ).hexdigest()

            if expected_hash and actual_hash != expected_hash:
                raise ValueError(
                    "Integrity check failed — backup may be corrupted. "
                    f"Expected {expected_hash[:12]}..., got {actual_hash[:12]}..."
                )

            return meta

    def test_valid_backup_passes(self, tmp_path):
        db = _create_fake_db(tmp_path, "users.db")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db], zip_path)

        result = self._validate_backup_zip(zip_path)
        assert "files" in result
        assert "users.db" in result["files"]

    def test_not_a_zip_raises(self, tmp_path):
        bad_file = tmp_path / "not_a_zip.zip"
        bad_file.write_text("this is not a zip file")

        with pytest.raises(ValueError, match="Not a valid ZIP file"):
            self._validate_backup_zip(str(bad_file))

    def test_legacy_backup_without_metadata(self, tmp_path):
        """A ZIP with .db files but no metadata should return legacy info."""
        zip_path = str(tmp_path / "legacy.zip")
        db = _create_fake_db(tmp_path, "old.db")

        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.write(db, "old.db")

        result = self._validate_backup_zip(zip_path)
        assert result.get("legacy") is True
        assert "old.db" in result["files"]
        assert result["version"] == "Unknown"

    def test_tampered_file_fails_integrity(self, tmp_path):
        """Modifying a .db inside the ZIP should fail integrity check."""
        db = _create_fake_db(tmp_path, "users.db", content=b"original")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db], zip_path)

        # Rebuild the ZIP with different content but keep original metadata
        with zipfile.ZipFile(zip_path, "r") as zf:
            original_meta = zf.read("backup_metadata.json")

        tampered_path = str(tmp_path / "tampered.zip")
        with zipfile.ZipFile(tampered_path, "w") as zf:
            zf.writestr("users.db", "tampered-content")
            zf.writestr("backup_metadata.json", original_meta)

        with pytest.raises(ValueError, match="Integrity check failed"):
            self._validate_backup_zip(tampered_path)

    def test_empty_zip_returns_legacy(self, tmp_path):
        """A valid ZIP with no metadata and no .db files."""
        zip_path = str(tmp_path / "empty.zip")
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("readme.txt", "nothing here")

        result = self._validate_backup_zip(zip_path)
        assert result.get("legacy") is True
        assert result["files"] == []

    def test_multiple_files_integrity(self, tmp_path):
        """Integrity check works with multiple database files."""
        db1 = _create_fake_db(tmp_path, "users.db", content=b"users-data")
        db2 = _create_fake_db(tmp_path, "settings.db", content=b"settings-data")
        db3 = _create_fake_db(tmp_path, "company.db", content=b"company-data")
        zip_path = str(tmp_path / "backup.zip")
        _build_backup_zip([db1, db2, db3], zip_path)

        result = self._validate_backup_zip(zip_path)
        assert sorted(result["files"]) == ["company.db", "settings.db", "users.db"]
