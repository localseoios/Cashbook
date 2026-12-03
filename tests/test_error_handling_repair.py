"""Regression tests for ErrorHandler.repair_database: it must never report
success while having destroyed the schema, and must never touch the
original file destructively."""

import glob
import os
import sqlite3
import tempfile
from unittest.mock import patch

import pytest

from utils.error_handling import ErrorHandler


@pytest.fixture
def handler():
    return ErrorHandler()


def test_repair_healthy_db_is_a_safe_noop(handler):
    db_path = tempfile.mktemp(suffix=".db")
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO accounts (name) VALUES ('Checking')")
    conn.commit()
    conn.close()

    try:
        assert handler.repair_database(db_path) is True

        conn = sqlite3.connect(db_path)
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        rows = conn.execute("SELECT name FROM accounts").fetchall()
        conn.close()

        assert ("accounts",) in tables
        assert ("Checking",) in rows
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)
        for f in glob.glob(db_path + ".backup_*"):
            os.remove(f)


def test_repair_unrecoverable_corruption_fails_honestly(handler):
    db_path = tempfile.mktemp(suffix=".db")
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT)")
    for i in range(50):
        conn.execute("INSERT INTO accounts (name) VALUES (?)", (f"Account{i}",))
    conn.commit()
    conn.close()

    # Simulate real page-level corruption (scramble bytes past the header).
    with open(db_path, "r+b") as f:
        f.seek(4096)
        data = f.read(2048)
        f.seek(4096)
        f.write(bytes((b + 77) % 256 for b in data))

    try:
        # The expected failure should not appear as a live application error
        # when pytest runs with live logging enabled.
        with patch('utils.error_handling.logger.error') as expected_error:
            result = handler.repair_database(db_path)
        expected_error.assert_called()

        # Whatever happened, a reported success must never coincide with a
        # destroyed/empty schema (the original bug: DELETE FROM
        # sqlite_master + VACUUM, then `return True`).
        try:
            conn = sqlite3.connect(db_path)
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            conn.close()
            if result is True:
                assert len(tables) > 0
        except sqlite3.DatabaseError:
            assert result is False

        assert glob.glob(db_path + ".backup_*"), "no backup was created before the repair attempt"
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)
        for f in glob.glob(db_path + ".backup_*") + glob.glob(db_path + ".recovered_*"):
            os.remove(f)
