"""Regression test for bill reminder catch-up (issue #414).

check_due_bills() matched bills with due_date = reminder_date (an exact
single day) instead of a range. Since this is only triggered manually via
the "Check for Due Bills" button (no scheduler in the codebase), if the
user didn't click it on that exact day, the bill's reminder window passed
silently with no reminder ever generated - no catch-up for missed days.
"""

from datetime import datetime, timedelta

import pytest

from model.bill import Bill
from model.bill_reminder import BillReminder


def _due_in(days):
    return (datetime.now().date() + timedelta(days=days)).strftime("%Y-%m-%d")


@pytest.mark.unit
class TestBillReminderCatchUp:
    def test_reminder_generated_for_bill_due_today_with_multi_day_window(self, company_db):
        """days_before=3 means the reminder window is today..+3 days. A
        bill due TODAY (not exactly 3 days out) must still be caught,
        simulating a user who missed clicking Check for Due Bills on the
        exact day it first entered the window."""
        bill = Bill(company_db, payee="Power Company", amount=150.0,
                    due_date=_due_in(0), status="unpaid")
        bill.save()

        reminder = BillReminder(company_db)
        reminder.update_settings({"days_before": 3, "enabled": 1})

        due_bills = reminder.check_due_bills()

        assert len(due_bills) == 1
        assert due_bills[0]["payee"] == "Power Company"

    def test_reminder_generated_for_bill_due_at_end_of_window(self, company_db):
        bill = Bill(company_db, payee="Internet", amount=80.0,
                    due_date=_due_in(3), status="unpaid")
        bill.save()

        reminder = BillReminder(company_db)
        reminder.update_settings({"days_before": 3, "enabled": 1})

        due_bills = reminder.check_due_bills()

        assert len(due_bills) == 1

    def test_bill_outside_window_not_reminded(self, company_db):
        bill = Bill(company_db, payee="Annual Insurance", amount=1200.0,
                    due_date=_due_in(30), status="unpaid")
        bill.save()

        reminder = BillReminder(company_db)
        reminder.update_settings({"days_before": 3, "enabled": 1})

        due_bills = reminder.check_due_bills()

        assert due_bills == []

    def test_paid_bill_not_reminded(self, company_db):
        bill = Bill(company_db, payee="Rent", amount=2000.0,
                    due_date=_due_in(1), status="paid")
        bill.save()

        reminder = BillReminder(company_db)
        reminder.update_settings({"days_before": 3, "enabled": 1})

        due_bills = reminder.check_due_bills()

        assert due_bills == []
