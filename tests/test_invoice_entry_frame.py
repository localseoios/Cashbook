"""Regression test for InvoiceEntryFrame action buttons (issue #404).

create_widgets() (which decides whether to show "Mark as Sent"/"Cancel
Invoice" based on status_var) ran before load_invoice_data() for existing
invoices, so those buttons were built from the __init__ default
STATUS_DRAFT instead of the invoice's real status. Opening a PAID invoice
incorrectly showed both action buttons.
"""

from unittest import mock

import pytest

from model.client import Client
from model.invoice import Invoice
from view.invoice_entry_frame import InvoiceEntryFrame


def _create_client(db_path):
    client = Client(db_path)
    return client.add_client({"name": "Test Client"})


def _create_invoice(db_path, client_id, status):
    invoice = Invoice(db_path)
    return invoice.add_invoice(
        {
            "client_id": client_id,
            "issue_date": "2026-01-01",
            "due_date": "2026-01-31",
            "status": status,
        },
        [{"description": "Consulting", "quantity": 1, "unit_price": 100.0, "tax_rate": 0.0}],
    )


def _action_button_texts(frame):
    return [w.cget("text") for w in frame.action_buttons_frame.winfo_children()]


@pytest.mark.ui
class TestInvoiceEntryActionButtons:
    def test_paid_invoice_shows_no_status_change_buttons(self, tk_root, company_db):
        client_id = _create_client(company_db)
        invoice_id = _create_invoice(company_db, client_id, Invoice.STATUS_PAID)

        frame = InvoiceEntryFrame(tk_root, "Test Co", company_db, lambda: None, invoice_id=invoice_id)

        assert frame.status_var.get() == Invoice.STATUS_PAID
        assert _action_button_texts(frame) == []

    def test_draft_invoice_shows_both_buttons(self, tk_root, company_db):
        client_id = _create_client(company_db)
        invoice_id = _create_invoice(company_db, client_id, Invoice.STATUS_DRAFT)

        frame = InvoiceEntryFrame(tk_root, "Test Co", company_db, lambda: None, invoice_id=invoice_id)

        texts = _action_button_texts(frame)
        assert "Mark as Sent" in texts
        assert "Cancel Invoice" in texts

    def test_sent_invoice_shows_only_cancel_button(self, tk_root, company_db):
        client_id = _create_client(company_db)
        invoice_id = _create_invoice(company_db, client_id, Invoice.STATUS_SENT)

        frame = InvoiceEntryFrame(tk_root, "Test Co", company_db, lambda: None, invoice_id=invoice_id)

        texts = _action_button_texts(frame)
        assert "Mark as Sent" not in texts
        assert "Cancel Invoice" in texts

    def test_new_invoice_shows_no_action_buttons(self, tk_root, company_db):
        frame = InvoiceEntryFrame(tk_root, "Test Co", company_db, lambda: None, invoice_id=None)

        assert _action_button_texts(frame) == []


@pytest.mark.ui
class TestInvoiceStatusUpdateDoesNotDoubleItems:
    def test_update_status_does_not_double_count_totals(self, tk_root, company_db):
        """Regression for #405: update_status() destroys the widget tree
        and reloads invoice data, but invoice_items (a plain Python list,
        not a tkinter widget) was never cleared first - load_invoice_data()
        appended fresh items on top of the stale ones, doubling the total."""
        client_id = _create_client(company_db)
        invoice_id = _create_invoice(company_db, client_id, Invoice.STATUS_DRAFT)

        frame = InvoiceEntryFrame(tk_root, "Test Co", company_db, lambda: None, invoice_id=invoice_id)
        assert len(frame.invoice_items) == 1
        assert frame.subtotal_var.get() == "100.00"

        with mock.patch("view.invoice_entry_frame.messagebox.showinfo"):
            frame.update_status(Invoice.STATUS_SENT)

        assert len(frame.invoice_items) == 1
        assert frame.subtotal_var.get() == "100.00"
