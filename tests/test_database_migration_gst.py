"""Regression test for issue #494: migrate_company_database never called
migrate_gst_system, so gst_report_cache/gst_rate_history and their
invalidation triggers were never created for any company database created
or migrated through the normal app flow, silently degrading the
per-transaction GST cache (model/gst_manager.py) to a permanent no-op.
"""
import sqlite3

from utils.database_migration import DatabaseMigration

GST_TABLES = {'gst_report_cache', 'gst_rate_history'}
GST_TRIGGERS = {
    'trg_invalidate_gst_cache_transaction_update',
    'trg_invalidate_gst_cache_transaction_delete',
    'trg_invalidate_gst_cache_category_update',
}


def _table_names(cursor):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    return {row[0] for row in cursor.fetchall()}


def _trigger_names(cursor):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='trigger'")
    return {row[0] for row in cursor.fetchall()}


def test_new_company_creation_wires_gst_migration(company_db):
    """The company_db fixture goes through Database.init_company_db, which
    calls migrate_company_database on every newly created company - proving
    the fix reaches the real "create a new company" flow, not just a
    hand-invoked migration call.
    """
    conn = sqlite3.connect(company_db)
    cursor = conn.cursor()
    tables = _table_names(cursor)
    triggers = _trigger_names(cursor)
    conn.close()

    assert GST_TABLES <= tables
    assert GST_TRIGGERS <= triggers


def test_migrate_company_database_is_idempotent_for_gst_tables(company_db):
    assert DatabaseMigration.migrate_company_database(company_db) is True
    # Running it again must not raise (CREATE TABLE/TRIGGER IF NOT EXISTS)
    assert DatabaseMigration.migrate_company_database(company_db) is True

    conn = sqlite3.connect(company_db)
    cursor = conn.cursor()
    tables = _table_names(cursor)
    triggers = _trigger_names(cursor)
    conn.close()

    assert GST_TABLES <= tables
    assert GST_TRIGGERS <= triggers
