"""Regression test for a live production crash: PerformanceLogger.db_logger
was removed during the issue #486 dead-code cleanup on the mistaken belief
that it was only used by the also-removed log_db_query() method. In fact
utils/performance_indexes.py, utils/chart_performance_optimizer.py, and
utils/duplicate_detector.py all call `logger.db_logger.debug/info(...)`
directly (bypassing log_db_query entirely), so every database index
creation and every optimized bulk-duplicate-check during import started
raising AttributeError: 'PerformanceLogger' object has no attribute
'db_logger' - silently failing all 9 performance indexes on every import
and every chart render, confirmed via real user logs.

None of these three modules had any existing test coverage that actually
invoked them, which is why 410/410 "passing" tests didn't catch this.
"""
import sqlite3

from utils.performance_logger import logger as perf_logger
from utils.performance_indexes import add_performance_indexes
from utils.chart_performance_optimizer import ChartPerformanceOptimizer
from utils.duplicate_detector import DuplicateDetector


def test_performance_logger_has_db_logger():
    assert hasattr(perf_logger, 'db_logger')
    # Must be a real, usable logger, not None or a placeholder
    perf_logger.db_logger.debug("regression check")


def test_add_performance_indexes_succeeds(company_db):
    """Reproduces the exact failing call site from utils/performance_indexes.py."""
    result = add_performance_indexes(company_db)
    assert result['success'] is True, f"Indexes failed: {result['failed']}"
    assert result['failed'] == []

    conn = sqlite3.connect(company_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
    index_names = {row[0] for row in cursor.fetchall()}
    conn.close()
    assert 'idx_transactions_category' in index_names


def test_chart_optimizer_ensure_indexes_succeeds(company_db):
    """Reproduces the exact failing call site from
    utils/chart_performance_optimizer.py's ensure_chart_indexes."""
    optimizer = ChartPerformanceOptimizer(company_db)
    result = optimizer.ensure_chart_indexes()
    assert result['success'] is True
    assert result['failed'] == 0


def test_duplicate_detector_bulk_check_succeeds(company_db):
    """Reproduces the exact failing call site from
    utils/duplicate_detector.py's check_bulk_import_duplicates_optimized."""
    detector = DuplicateDetector(company_db)
    transactions = [
        {'date': '2025-01-01', 'amount': 100.0, 'description': 'Test 1'},
        {'date': '2025-01-02', 'amount': 200.0, 'description': 'Test 2'},
    ]
    clean, report = detector.check_bulk_import_duplicates_optimized(
        transactions, account_id=1
    )
    assert len(clean) == 2
    assert report['clean_count'] + len(report['exact_duplicates']) \
        + len(report['session_duplicates']) == 2
