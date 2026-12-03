"""A failed balance lookup must not look like a genuine zero in the footer."""

from unittest import mock

import pytest

from model.transaction import TransactionManager
from view.company_frame import CompanyFrame


class _StubFooter:
    def __init__(self):
        self.balance = None
        self.error = False

    def set_company_balance(self, balance=None, error=False):
        self.balance = balance
        self.error = error


class _FakeCompanyFrame:
    def __init__(self, db_path):
        self.transaction_manager = TransactionManager(db_path)
        self.company_db_path = db_path
        self.currency_symbol = "$"
        self.ledger_footer = _StubFooter()

    format_currency = CompanyFrame.format_currency


@pytest.mark.unit
class TestAccountSummaryErrorState:
    def test_error_shows_indicator_not_fabricated_zero(self, company_db):
        fake_self = _FakeCompanyFrame(company_db)

        with mock.patch('view.company_frame.company_ending_balance',
                        side_effect=RuntimeError('transient DB error')):
            CompanyFrame.update_summary(fake_self)

        assert fake_self.ledger_footer.error is True
        assert fake_self.ledger_footer.balance is None

    def test_success_still_shows_real_currency_values(self, company_db):
        fake_self = _FakeCompanyFrame(company_db)

        with mock.patch('view.company_frame.company_ending_balance', return_value=350):
            CompanyFrame.update_summary(fake_self)

        assert fake_self.ledger_footer.balance == 350
        assert fake_self.ledger_footer.error is False
