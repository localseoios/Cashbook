"""Regression test for multi-currency exchange rate validation (issue #412).

add_transaction() validated description/account/amount but never
validated exchange_rate_var (no check for <= 0). With auto-calculate off,
a user could save a transaction with a zero/negative exchange rate,
storing an incorrect base_amount with no error shown.

Note: MultiCurrencyTransactionFrame is not referenced anywhere else in
the codebase (confirmed via repo-wide grep) - this fix and its test guard
correctness in case that changes, without requiring the full ttkbootstrap
widget tree __init__ builds.
"""

from unittest import mock

import tkinter as tk

import pytest

from view.multi_currency_transaction_frame import MultiCurrencyTransactionFrame


def _make_bare_frame(description="Test", account="Cash (USD)", amount=100.0,
                     exchange_rate=1.0):
    frame = MultiCurrencyTransactionFrame.__new__(MultiCurrencyTransactionFrame)
    frame.description_var = tk.StringVar(value=description)
    frame.account_var = tk.StringVar(value=account)
    frame.amount_var = tk.DoubleVar(value=amount)
    frame.exchange_rate_var = tk.DoubleVar(value=exchange_rate)
    frame.accounts_data = [{"id": 1, "name": "Cash"}]
    frame.transaction_manager = mock.Mock()
    frame.transaction_manager.add_transaction.return_value = 1
    return frame


@pytest.mark.ui
class TestExchangeRateValidation:
    def test_zero_exchange_rate_rejected(self, tk_root):
        frame = _make_bare_frame(exchange_rate=0.0)
        with mock.patch("view.multi_currency_transaction_frame.messagebox.showerror") as show_error:
            frame.add_transaction()

        show_error.assert_called_once()
        assert "exchange rate" in show_error.call_args[0][1].lower()
        frame.transaction_manager.add_transaction.assert_not_called()

    def test_negative_exchange_rate_rejected(self, tk_root):
        frame = _make_bare_frame(exchange_rate=-2.5)
        with mock.patch("view.multi_currency_transaction_frame.messagebox.showerror") as show_error:
            frame.add_transaction()

        show_error.assert_called_once()
        frame.transaction_manager.add_transaction.assert_not_called()

    def test_valid_exchange_rate_proceeds(self, tk_root):
        frame = _make_bare_frame(exchange_rate=1.5)
        frame.transaction_date_var = tk.StringVar(value="2026-01-01")
        frame.category_var = tk.StringVar(value="")
        frame.transaction_type_var = tk.StringVar(value="expense")
        frame.currency_var = tk.StringVar(value="EUR")
        frame.base_amount_var = tk.DoubleVar(value=150.0)
        frame.status_var = tk.StringVar()
        frame.clear_form = mock.Mock()

        with mock.patch("view.multi_currency_transaction_frame.messagebox.showerror") as show_error, \
             mock.patch("view.multi_currency_transaction_frame.messagebox.showinfo"):
            frame.add_transaction()

        show_error.assert_not_called()
        frame.transaction_manager.add_transaction.assert_called_once()
