"""Regression test for reminder settings hardcoded currency symbol
(issue #439).

create_reminder_row() formatted the reminder amount with a literal "$",
unlike the ~18 other view files fixed for issue #392. A company
configured with a non-USD currency still saw "Amount: $123.45" on the
Reminders screen even though every other screen shows the company's
real symbol.
"""

from unittest import mock

import pytest

from view.reminder_settings_frame import ReminderSettingsFrame


def _make_frame(currency_symbol):
    frame = ReminderSettingsFrame.__new__(ReminderSettingsFrame)
    frame.currency_symbol = currency_symbol
    frame.reminders_container = mock.Mock()
    return frame


@pytest.mark.unit
class TestReminderAmountUsesRealCurrencySymbol:
    def test_amount_uses_company_currency_symbol_not_hardcoded_dollar(self):
        frame = _make_frame("€")  # EUR

        with mock.patch("view.reminder_settings_frame.ttk.Frame"), \
             mock.patch("view.reminder_settings_frame.ttk.Button"), \
             mock.patch("view.reminder_settings_frame.ttk.Separator"), \
             mock.patch("view.reminder_settings_frame.ttk.Label") as mock_label:
            frame.create_reminder_row({"payee": "Power Co", "amount": 123.45})

        amount_call = next(
            call for call in mock_label.call_args_list
            if "123.45" in call.kwargs.get("text", "")
        )
        assert amount_call.kwargs["text"] == "€123.45"
        assert "$" not in amount_call.kwargs["text"]
