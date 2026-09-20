"""Regression test for account summary error handling (issue #419).

update_summary() caught any exception from get_balance_summary() and
reset Income/Expenses/Balance to a hardcoded $0 instead of showing an
error indicator. A transient DB error made the user believe the account
balance was genuinely zero, when it was actually just a display failure.
"""

from unittest import mock

import pytest

from model.transaction import TransactionManager
from view.company_frame import CompanyFrame


class _StubLabel:
    def __init__(self):
        self.text = None
        self.foreground = None

    def config(self, **kwargs):
        if "text" in kwargs:
            self.text = kwargs["text"]
        if "foreground" in kwargs:
            self.foreground = kwargs["foreground"]


class _FakeCompanyFrame:
    def __init__(self, db_path):
        self.transaction_manager = TransactionManager(db_path)
        self.company_db_path = db_path
        self.currency_symbol = "$"
        self.income_label = _StubLabel()
        self.expenses_label = _StubLabel()
        self.balance_label = _StubLabel()

    format_currency = CompanyFrame.format_currency


@pytest.mark.unit
class TestAccountSummaryErrorState:
    def test_error_shows_indicator_not_fabricated_zero(self, company_db):
        fake_self = _FakeCompanyFrame(company_db)

        with mock.patch.object(
            fake_self.transaction_manager, "get_balance_summary",
            side_effect=RuntimeError("transient DB error"),
        ):
            CompanyFrame.update_summary(fake_self)

        assert fake_self.income_label.text == "—"
        assert fake_self.expenses_label.text == "—"
        assert fake_self.balance_label.text == "Error"
        # Must not be the same color used for a genuine non-negative
        # balance, or an error still looks like a normal $0 balance.
        assert fake_self.balance_label.foreground not in ("green", "black")

    def test_success_still_shows_real_currency_values(self, company_db):
        fake_self = _FakeCompanyFrame(company_db)

        with mock.patch.object(
            fake_self.transaction_manager, "get_balance_summary",
            return_value={"income": 500.0, "expenses": 200.0, "balance": 300.0},
        ):
            CompanyFrame.update_summary(fake_self)

        assert "500" in fake_self.income_label.text
        assert "200" in fake_self.expenses_label.text
        assert "300" in fake_self.balance_label.text
