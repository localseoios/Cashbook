"""Regression test for account balance currency symbol/code agreement
(issue #438).

Account balances were formatted with the company's *current* currency
symbol (self.currency_symbol, resolved once in __init__), while the
adjacent column in the same row still showed the *account's stored*
currency code. Accounts are created with the company's currency at
creation time, but an admin can later change the company's currency -
after that, an existing account's row could read e.g. "USD  €1,234.56":
the code says USD but the symbol shows euros.

Uses a lightweight fake tree instead of a real tkinter Treeview: a real
one has been observed to destabilize ttkbootstrap widget creation in
other UI test files run in the same process (see #422's test file for
the same finding).
"""

import pytest

from model.account import Account
from model.currency import Currency
from view.account_management_frame import AccountManagementFrame


class _FakeTree:
    def __init__(self):
        self._rows = {}
        self._order = []
        self._next_id = 0
        self.tags_configured = {}

    def get_children(self):
        return list(self._order)

    def delete(self, item_id):
        self._order.remove(item_id)
        del self._rows[item_id]

    def tag_configure(self, tag, **kwargs):
        self.tags_configured[tag] = kwargs

    def insert(self, parent, index, values, tags=None):
        item_id = f"I{self._next_id}"
        self._next_id += 1
        self._rows[item_id] = values
        self._order.append(item_id)
        return item_id

    def item(self, item_id, key=None):
        if key == "values":
            return self._rows[item_id]
        return self._rows[item_id]


def _make_frame(company_db):
    Currency(company_db)  # seeds default currencies (USD, EUR, ...)

    frame = AccountManagementFrame.__new__(AccountManagementFrame)
    frame.db_path = company_db
    frame.account_model = Account(company_db)
    frame.currency_symbol = "$"  # company's CURRENT default (e.g. changed to USD)
    frame.account_tree = _FakeTree()

    class _StatusVar:
        def set(self, value):
            self.value = value

    frame.status_var = _StatusVar()
    return frame


@pytest.mark.unit
class TestAccountBalanceCurrencyAgreement:
    def test_balance_uses_accounts_own_currency_symbol(self, company_db):
        frame = _make_frame(company_db)
        # Account was created while the company's currency was EUR.
        account_id = frame.account_model.create_account(
            name="Savings", account_type="Asset", currency="EUR",
            opening_balance=100.0, classification="Asset",
        )

        frame.load_accounts()

        row = next(
            values for values in frame.account_tree._rows.values()
            if values[0] == account_id
        )
        currency_code = row[5]
        balance_text = row[6]

        assert currency_code == "EUR"
        # The company's current default symbol is "$" (set above), but
        # this account is EUR - its balance must show the EUR symbol,
        # not the company-wide default, or code and symbol disagree.
        assert balance_text.startswith("€")
        assert not balance_text.startswith("$")
