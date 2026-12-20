"""Regression tests for CSV/Excel export (issue #398).

Before this fix, BaseReport guessed a report's row shape generically from
its results dict keys. Cash Flow and Detailed Transaction Report have no
top-level list at all, so the guesser fell through to dumping the whole
nested results dict as a single garbled row. Trial Balance and Chart of
Accounts happen to have 'income'+'expense' list keys, so they hit the P&L
combine branch - which silently dropped the 'balance_sheet' section and,
for Trial Balance, every summary total.
"""

import csv

import pytest

from model.reports.cash_flow_report import CashFlowReport
from model.reports.detailed_transaction_report import DetailedTransactionReport
from model.reports.trial_balance_report import TrialBalanceReport
from model.reports.chart_of_accounts_report import ChartOfAccountsReport
from utils.db_utils import get_db_connection, ensure_gst_view


def _seed_metadata(cursor):
    cursor.executemany(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
        [('company_name', 'Test Company'), ('company_trd_no', 'GST-123456')],
    )


def _seed_account(cursor, account_id=1, name="Cheque Account"):
    cursor.execute(
        "INSERT OR REPLACE INTO accounts "
        "(id, name, type, currency, opening_balance, current_balance, "
        "created_date) "
        "VALUES (?, ?, 'bank', 'NZD', 0.0, 0.0, '2025-01-01')",
        (account_id, name),
    )
    return account_id


def _seed_category(cursor, category_id, name, cat_type, gst_percentage=0.0):
    cursor.execute(
        "INSERT OR REPLACE INTO categories (id, name, type, gst_percentage) "
        "VALUES (?, ?, ?, ?)",
        (category_id, name, cat_type, gst_percentage),
    )
    return category_id


def _seed_transaction(cursor, *, account_id, category_id, amount, date,
                      description, trans_type):
    cursor.execute(
        "INSERT INTO transactions "
        "(account_id, category_id, amount, date, description, type) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (account_id, category_id, amount, date, description, trans_type),
    )


def _seed_standard_period(company_db):
    with get_db_connection(company_db, row_factory=True) as (conn, cursor):
        _seed_metadata(cursor)
        acct = _seed_account(cursor)
        sales = _seed_category(cursor, 1, "Sales", "Revenue")
        office = _seed_category(cursor, 2, "Office Expenses", "Expense")
        loan = _seed_category(cursor, 3, "Bank Loan", "Current Liability")
        equipment = _seed_category(cursor, 4, "Equipment", "Current Asset")

        _seed_transaction(cursor, account_id=acct, category_id=sales,
                          amount=1000.0, date="2025-09-05",
                          description="Client payment", trans_type="income")
        _seed_transaction(cursor, account_id=acct, category_id=office,
                          amount=200.0, date="2025-09-10",
                          description="Stationery", trans_type="expense")
        _seed_transaction(cursor, account_id=acct, category_id=loan,
                          amount=5000.0, date="2025-09-12",
                          description="Loan proceeds", trans_type="income")
        _seed_transaction(cursor, account_id=acct, category_id=equipment,
                          amount=3000.0, date="2025-09-15",
                          description="Laptop purchase", trans_type="expense")

        ensure_gst_view(conn, db_path=company_db)
        conn.commit()


def _read_csv_rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


@pytest.mark.unit
class TestReportExports:
    def test_excel_keeps_report_headings_numeric_cells_and_gst_boxes(self, company_db, tmp_path):
        from openpyxl import load_workbook
        from model.gst_report import GSTReturnReport

        with get_db_connection(company_db) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 101, 'Sales', 'Revenue', 15.0)
            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=115, date='2025-09-05', description='Sale',
                              trans_type='income')
            conn.commit()
        report = GSTReturnReport(company_db, '2025-09-01', '2025-09-30')
        assert 'error' not in report.generate()
        target = tmp_path / 'gst.xlsx'
        assert report.export_to_excel(str(target))

        workbook = load_workbook(target)
        assert workbook.sheetnames == ['GST Return', 'Transactions']
        summary = workbook['GST Return']
        assert summary['A1'].value == 'GST Return'
        assert summary['B5'].value == 115
        assert summary['B5'].number_format != 'General'
        detail = workbook['Transactions']
        assert detail['A1'].value == 'GST Return'
        assert detail['A4'].font.bold
        assert detail.freeze_panes == 'A5'
        assert detail.auto_filter.ref

    def test_cash_flow_csv_export_is_a_real_row_table(self, company_db, tmp_path):
        _seed_standard_period(company_db)
        report = CashFlowReport(company_db, "2025-09-01", "2025-09-30")
        report.generate()

        out = tmp_path / "cashflow.csv"
        assert report.export_to_csv(str(out))

        rows = _read_csv_rows(out)
        assert len(rows) > 1
        assert set(rows[0].keys()) == {'section', 'category', 'amount'}
        assert any(r['section'] == 'Closing Balance' for r in rows)

    def test_detailed_report_csv_export_is_transaction_table(self, company_db, tmp_path):
        _seed_standard_period(company_db)
        report = DetailedTransactionReport(company_db, "2025-09-01", "2025-09-30")
        report.generate()

        out = tmp_path / "detailed.csv"
        assert report.export_to_csv(str(out))

        rows = _read_csv_rows(out)
        # Only the 2 P&L transactions (Sales income, Office Expenses) -
        # the 2 balance-sheet transactions (Bank Loan, Equipment) are
        # excluded so this report reconciles with P&L/Trial Balance (#445).
        assert len(rows) == 2
        assert {r['category'] for r in rows} == {'Sales', 'Office Expenses'}
        assert set(rows[0].keys()) == {
            'type', 'category', 'date', 'description',
            'gross_amount', 'gst_amount', 'net_amount',
        }

    def test_trial_balance_csv_export_includes_balance_sheet_and_totals(
        self, company_db, tmp_path
    ):
        _seed_standard_period(company_db)
        report = TrialBalanceReport(company_db, "2025-09-01", "2025-09-30")
        report.generate()

        out = tmp_path / "trial_balance.csv"
        assert report.export_to_csv(str(out))

        rows = _read_csv_rows(out)
        sections = {r['section'] for r in rows}
        assert 'Balance Sheet' in sections
        assert 'Summary' in sections
        assert any(r['category'] == 'Balanced' for r in rows)

    def test_trial_balance_csv_bank_movement_column_matches_debit_total(
        self, company_db, tmp_path
    ):
        """Issue #448 (export side): get_export_rows() used to split Bank
        Movement across debit/credit by max(-x,0)/max(x,0), putting a
        POSITIVE movement in the credit column - but generate() adds the
        raw signed bank_movement straight into total_debits, never
        total_credits. That mismatch meant the visible debit/credit rows
        never summed to the Total row whenever bank_movement was non-zero.
        Here expense (1000) exceeds income (200), so bank_movement is
        negative (-800); it must appear in the debit column so the debit
        rows sum to total_debits."""
        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            _seed_metadata(cursor)
            acct = _seed_account(cursor)
            sales = _seed_category(cursor, 1, "Sales", "Revenue")
            office = _seed_category(cursor, 2, "Office Expenses", "Expense")

            _seed_transaction(cursor, account_id=acct, category_id=sales,
                              amount=200.0, date="2025-09-05",
                              description="Client payment", trans_type="income")
            _seed_transaction(cursor, account_id=acct, category_id=office,
                              amount=1000.0, date="2025-09-10",
                              description="Stationery", trans_type="expense")

            ensure_gst_view(conn, db_path=company_db)
            conn.commit()

        report = TrialBalanceReport(company_db, "2025-09-01", "2025-09-30")
        results = report.generate()
        assert results["bank_movement"] == -800.0

        rows = report.get_export_rows()
        bank_row = next(r for r in rows if r['category'] == 'Bank Movement')
        assert bank_row['debit'] == -800.0
        assert bank_row['credit'] == 0

        total_row = next(r for r in rows if r['category'] == 'Total')
        summary_debit = sum(
            r['debit'] for r in rows
            if r['section'] == 'Summary' and r['category'] not in ('Total', 'Balanced')
        )
        line_item_debit = sum(
            (r['debit'] or 0) for r in rows if r['section'] in ('Expense', 'Balance Sheet')
        )
        assert line_item_debit + summary_debit == total_row['debit']

    def test_chart_of_accounts_csv_export_includes_balance_sheet_categories(
        self, company_db, tmp_path
    ):
        _seed_standard_period(company_db)
        report = ChartOfAccountsReport(company_db, date_from="2025-09-01",
                                       date_to="2025-09-30")
        report.generate()

        out = tmp_path / "coa.csv"
        assert report.export_to_csv(str(out))

        rows = _read_csv_rows(out)
        names = {r['name'] for r in rows}
        assert "Bank Loan" in names
        assert "Equipment" in names
        assert "Sales" in names
