"""Regression tests for GSTReturnReport.

Ensures the GST report generates without SQL errors, particularly after
the fix that qualified column references with the `v.` alias to prevent
ambiguous column errors in JOIN queries.
"""

import csv

import pytest

from model.gst_report import GSTReturnReport
from model.reports.base_report import BaseReport
from utils.db_utils import get_db_connection, ensure_gst_view


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _seed_metadata(cursor):
    """Insert minimal company metadata."""
    rows = [
        ('company_name', 'Test Company'),
        ('company_trd_no', 'GST-123456'),
        ('company_address', '1 Test Street'),
        ('gst_basis', 'Payments'),
    ]
    cursor.executemany(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)", rows
    )


def _seed_account(cursor, account_id=1, name="Cheque Account"):
    """Insert a single bank account."""
    cursor.execute(
        "INSERT OR REPLACE INTO accounts "
        "(id, name, type, currency, opening_balance, current_balance, "
        "created_date) "
        "VALUES (?, ?, 'bank', 'NZD', 0.0, 0.0, '2025-01-01')",
        (account_id, name),
    )
    return account_id


def _seed_category(cursor, category_id=1, name="Sales",
                   gst_percentage=15.0, cat_type="income"):
    """Insert a category with a GST rate."""
    cursor.execute(
        "INSERT OR REPLACE INTO categories (id, name, type, gst_percentage) "
        "VALUES (?, ?, ?, ?)",
        (category_id, name, cat_type, gst_percentage),
    )
    return category_id


def _seed_transaction(cursor, *, account_id, category_id, amount, date,
                      description="Test transaction", trans_type="income"):
    """Insert a single transaction."""
    cursor.execute(
        "INSERT INTO transactions "
        "(account_id, category_id, amount, date, description, type) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (account_id, category_id, amount, date, description, trans_type),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestGSTReturnReport:
    """Regression suite for GSTReturnReport.generate()."""

    def test_return_excludes_equity_and_zero_gst_purchases_but_keeps_fixed_assets(self, company_db):
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            categories = [
                (11, 'Sales', 15, 'Revenue', 'income', 115, 'Sale'),
                (12, 'Export', 0, 'Revenue', 'income', 40, 'Zero rated sale'),
                (13, "Owner's Capital", 15, 'Equity', 'income', 230, 'Capital'),
                (14, 'Drawings', 15, 'Equity', 'income', 115, 'Drawings'),
                (15, 'Rent', 15, 'Expense', 'expense', 57.5, 'Rent expense'),
                (16, 'Fees', 0, 'Expense', 'expense', 90, 'No GST fees'),
                (17, 'Fixed Assets', 15, 'Non-Current Asset', 'expense', 230, 'Equipment'),
                (17, 'Fixed Assets', 15, 'Non-Current Asset', 'income', 115, 'Asset sale'),
                (18, 'Loans and Debts', 15, 'Current Liability', 'expense', 230, 'Loan payment'),
            ]
            seeded = set()
            for cat_id, name, rate, cat_type, txn_type, amount, description in categories:
                if cat_id not in seeded:
                    _seed_category(cursor, cat_id, name, rate, cat_type)
                    seeded.add(cat_id)
                _seed_transaction(cursor, account_id=acct, category_id=cat_id,
                                  amount=amount, date='2025-09-10',
                                  description=description, trans_type=txn_type)
            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        results = GSTReturnReport(company_db, '2025-09-01', '2025-09-30').generate()
        assert 'error' not in results
        boxes = results['summary']['boxes']
        assert boxes['box_5'] == 270  # Sales + zero rated + asset sale.
        assert boxes['box_11'] == 287.5  # GST-bearing rent + fixed asset.
        assert boxes['box_6'] == 40
        assert boxes['box_8'] == 30
        assert boxes['box_12'] == 37.5
        descriptions = {row['description'] for row in results['details']}
        assert descriptions == {'Sale', 'Zero rated sale', 'Rent expense',
                                'Equipment', 'Asset sale'}
        assert {row['category_name'] for row in results['by_category']} == {
            'Sales', 'Export', 'Rent', 'Fixed Assets'}

    def test_generate_with_transactions(self, company_db):
        """Report generates without SQL errors when GST transactions exist."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            cat_sales = _seed_category(cursor, 1, "Sales", 15.0)
            cat_expenses = _seed_category(cursor, 2, "Office Supplies", 15.0,
                                         cat_type="expense")

            _seed_transaction(cursor, account_id=acct, category_id=cat_sales,
                              amount=1150.00, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=cat_expenses,
                              amount=230.00, date="2025-09-10",
                              description="Stationery", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = GSTReturnReport(
            db_path=company_db,
            date_from="2025-09-01",
            date_to="2025-09-30",
        )
        results = report.generate()

        assert "error" not in results, f"Report returned an error: {results.get('error')}"
        assert results["details"], "Expected at least one detail row"
        assert results["summary"] is not None

        # Verify income transaction GST: 1150 * 15/115 = 150
        income_rows = [d for d in results["detailed_report"]
                       if d["income_gst"] > 0]
        assert len(income_rows) == 1
        assert abs(income_rows[0]["income_gst"] - 150.0) < 0.01

    def test_generate_empty_state(self, company_db):
        """Report generates cleanly when there are no transactions."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = GSTReturnReport(
            db_path=company_db,
            date_from="2025-09-01",
            date_to="2025-09-30",
        )
        results = report.generate()

        assert "error" not in results, f"Report returned an error: {results.get('error')}"
        assert results["details"] == []
        assert results["detailed_report"] == []

    def test_date_range_filtering(self, company_db):
        """Only transactions within the date range appear in the report."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            cat = _seed_category(cursor, 1, "Sales", 15.0)

            # Inside range
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=500.00, date="2025-09-15",
                              description="In range")
            # Before range
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=300.00, date="2025-08-15",
                              description="Before range")
            # After range
            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=700.00, date="2025-10-15",
                              description="After range")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = GSTReturnReport(
            db_path=company_db,
            date_from="2025-09-01",
            date_to="2025-09-30",
        )
        results = report.generate()

        assert "error" not in results, f"Report returned an error: {results.get('error')}"
        assert len(results["details"]) == 1
        assert results["details"][0]["description"] == "In range"

    def test_transfers_excluded_from_details_and_category_breakdown(self, company_db):
        """Regression for #446: the detailed listing and category
        breakdown must exclude 'Transfer (to/from %' rows just like the
        box totals (GSTManager.calculate_period_gst) already do, or the
        box summary and the detail/breakdown sections of the same report
        disagree whenever transfers exist in the period."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            cat = _seed_category(cursor, 1, "Sales", 15.0)

            _seed_transaction(cursor, account_id=acct, category_id=cat,
                              amount=1150.00, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=None,
                              amount=500.00, date="2025-09-06",
                              description="Transfer (to Savings)", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = GSTReturnReport(
            db_path=company_db,
            date_from="2025-09-01",
            date_to="2025-09-30",
        )
        results = report.generate()

        detail_descriptions = [d["description"] for d in results["details"]]
        assert "Transfer (to Savings)" not in detail_descriptions

        breakdown_types = {row["type"] for row in results["by_category"]}
        assert "expense" not in breakdown_types

    def test_join_no_ambiguous_column_error(self, company_db):
        """Regression: the JOIN between v_transaction_gst and categories
        must not raise an ambiguous column error.  The fix qualifies all
        column references with the ``v.`` alias."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            cat_gst = _seed_category(cursor, 1, "Consulting", 15.0)
            cat_zero = _seed_category(cursor, 2, "Exports", 0.0)

            _seed_transaction(cursor, account_id=acct, category_id=cat_gst,
                              amount=460.00, date="2025-09-20",
                              description="Consulting fee", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=cat_zero,
                              amount=200.00, date="2025-09-21",
                              description="Export sale", trans_type="income")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = GSTReturnReport(
            db_path=company_db,
            date_from="2025-09-01",
            date_to="2025-09-30",
        )
        # This would previously raise OperationalError: ambiguous column name
        results = report.generate()

        assert "error" not in results, f"Report returned an error: {results.get('error')}"
        assert len(results["details"]) == 2

        # Zero-rated row should have zero GST and appear in zero_rated total
        zero_rows = [d for d in results["detailed_report"]
                     if d["zero_rated"] > 0]
        assert len(zero_rows) == 1
        assert abs(zero_rows[0]["zero_rated"] - 200.0) < 0.01


@pytest.mark.unit
class TestGSTReturnReportBaseReportMigration:
    """Issue #530: model/report_framework.py's Report class existed as a
    second, parallel report framework (duplicate caching/export logic)
    for the sole benefit of GSTReturnReport - every other report type
    already extends model/reports/base_report.py's BaseReport. Migrated
    GSTReturnReport onto BaseReport and deleted report_framework.py."""

    def test_gst_return_report_extends_base_report(self):
        assert issubclass(GSTReturnReport, BaseReport)

    def test_export_to_csv_still_works_for_list_results(self, tmp_path):
        """export_to_csv is now inherited from BaseReport (previously
        Report) and is called polymorphically by the reports screen's
        export dispatch, so the migration must not break it. Uses a
        synthetic list-shaped results value to prove the inherited
        method still works correctly for that input shape."""
        report = GSTReturnReport.__new__(GSTReturnReport)
        report.results = [{"category": "Sales", "amount": 1150.0}]

        out = tmp_path / "gst.csv"
        assert report.export_to_csv(str(out))
        with open(out, newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        assert rows == [{"category": "Sales", "amount": "1150.0"}]

    def test_surviving_methods_are_now_provided_by_base_report(self):
        """The methods GSTReturnReport depends on must still be there,
        now sourced from BaseReport instead of the deleted Report class."""
        for name in ('set_parameter', 'generate', 'save_to_cache',
                     'load_from_cache', 'export_to_csv', 'export_to_excel'):
            assert hasattr(GSTReturnReport, name), f"{name} should still be available"

    def test_report_framework_module_is_gone(self):
        with pytest.raises(ImportError):
            import model.report_framework  # noqa: F401


@pytest.mark.unit
class TestGSTReturnReportExportRows:
    """Issue #492: GSTReturnReport.generate() always sets self.results to a
    dict, but Report.export_to_csv/export_to_excel only ever handled list
    results, so CSV/Excel export always silently failed for the GST Return
    report - the default, first-loaded report on the Reports screen."""

    def _report_with_dict_results(self, detailed_report):
        report = GSTReturnReport.__new__(GSTReturnReport)
        report.results = {
            'summary': {'boxes': {}},
            'details': [],
            'detailed_report': detailed_report,
        }
        return report

    def test_get_export_rows_returns_detailed_report_rows(self):
        rows = [
            {'date': '2025-09-05', 'details': 'Client payment',
             'gst_rate': '15%', 'income_gst': 150.0, 'expense_gst': 0.0,
             'zero_rated': 0.0},
        ]
        report = self._report_with_dict_results(rows)
        assert report.get_export_rows() == rows

    def test_get_export_rows_empty_when_no_detail_rows(self):
        report = self._report_with_dict_results([])
        assert report.get_export_rows() == []

    def test_export_to_csv_succeeds_for_dict_results(self, tmp_path):
        rows = [
            {'date': '2025-09-05', 'details': 'Client payment',
             'income_gst': 150.0},
        ]
        report = self._report_with_dict_results(rows)

        out = tmp_path / "gst_return.csv"
        assert report.export_to_csv(str(out))
        with open(out, newline='', encoding='utf-8') as f:
            written = list(csv.DictReader(f))
        assert written == [
            {'date': '2025-09-05', 'details': 'Client payment',
             'income_gst': '150.0'},
        ]

    def test_export_to_excel_succeeds_for_dict_results(self, tmp_path):
        pytest.importorskip("openpyxl")
        from openpyxl import load_workbook
        rows = [
            {'date': '2025-09-05', 'details': 'Client payment',
             'income_gst': 150.0},
        ]
        report = self._report_with_dict_results(rows)

        out = tmp_path / "gst_return.xlsx"
        assert report.export_to_excel(str(out))
        sheet = load_workbook(out).active
        assert sheet['B4'].value == 'Details'
        assert sheet['B5'].value == 'Client payment'
        assert sheet['C5'].value == 150.0

    def test_export_fails_gracefully_when_no_detail_rows(self, tmp_path):
        report = self._report_with_dict_results([])
        out = tmp_path / "gst_return.csv"
        assert report.export_to_csv(str(out)) is False
        assert not out.exists()
