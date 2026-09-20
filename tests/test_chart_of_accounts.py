"""Regression test for ChartOfAccounts.add_account currency (issue #407).

add_account() hardcoded currency='USD' when inserting into the accounts
table, ignoring the company's actual configured currency
(metadata.currency_code). An account created via ChartOfAccounts in a
non-USD company got currency='USD' stored on the row regardless of the
company's real currency.
"""

import sqlite3

import pytest

from model.chart_of_accounts import ChartOfAccounts


def _set_company_currency(db_path, currency_code):
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES ('currency_code', ?)",
        (currency_code,),
    )
    conn.commit()
    conn.close()


def _get_account_currency(db_path, account_name):
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT currency FROM accounts WHERE name = ?", (account_name,)
    ).fetchone()
    conn.close()
    return row[0] if row else None


@pytest.mark.unit
class TestAddAccountCurrency:
    def test_uses_companys_configured_currency(self, company_db):
        _set_company_currency(company_db, "NZD")

        coa = ChartOfAccounts(company_db)
        coa.add_account("6000", "Office Rent", "Expense", "expense")

        assert _get_account_currency(company_db, "Office Rent") == "NZD"

    def test_does_not_hardcode_usd_for_eur_company(self, company_db):
        _set_company_currency(company_db, "EUR")

        coa = ChartOfAccounts(company_db)
        coa.add_account("6001", "Consulting Income", "Revenue", "income")

        assert _get_account_currency(company_db, "Consulting Income") == "EUR"
