"""Regression test for the invoice PDF background thread's missing
winfo_exists() guard (issue #423).

_generate_pdf_worker() (a nested function inside generate_pdf(), run on a
background thread) called self.after(0, ...) / self._on_pdf_generated
with no winfo_exists() guard. Closing the invoice dashboard while a PDF
is generating could throw (or silently misbehave) when the thread
callback fired against a destroyed widget.

threading.Thread is mocked to run its target synchronously so the test
doesn't need to coordinate real thread timing.
"""

from unittest import mock

import pytest

from view.invoice_dashboard_frame import InvoiceDashboardFrame


def _make_frame(invoice_id="1"):
    frame = InvoiceDashboardFrame.__new__(InvoiceDashboardFrame)

    treeview = mock.Mock()
    treeview.selection.return_value = ("item1",)
    treeview.item.return_value = [invoice_id]
    frame.invoice_tree_unpaid = treeview

    frame.invoice_model = mock.Mock()
    frame.invoice_model.get_invoice.return_value = {"invoice_number": "INV-001"}
    frame.template_model = mock.Mock()
    frame.template_model.get_default_template.return_value = {"id": 1}

    return frame


class _SyncThread:
    """Stand-in for threading.Thread that runs its target immediately,
    synchronously, instead of on a real background thread."""
    def __init__(self, target, daemon=None):
        self._target = target

    def start(self):
        self._target()


@pytest.mark.unit
class TestInvoicePdfWorkerWinfoGuard:
    def test_after_not_scheduled_when_widget_destroyed(self):
        frame = _make_frame()
        frame.winfo_exists = mock.Mock(return_value=False)
        frame.after = mock.Mock()

        with mock.patch("view.invoice_dashboard_frame.filedialog.asksaveasfilename",
                        return_value="/tmp/invoice.pdf"), \
             mock.patch("threading.Thread", _SyncThread), \
             mock.patch("view.invoice_dashboard_frame.InvoicePDFGenerator") as mock_gen_cls:
            mock_gen_cls.return_value.generate_pdf.return_value = "/tmp/invoice.pdf"

            frame.generate_pdf("unpaid")

        frame.after.assert_not_called()

    def test_after_scheduled_when_widget_still_exists(self):
        frame = _make_frame()
        frame.winfo_exists = mock.Mock(return_value=True)
        frame.after = mock.Mock()

        with mock.patch("view.invoice_dashboard_frame.filedialog.asksaveasfilename",
                        return_value="/tmp/invoice.pdf"), \
             mock.patch("threading.Thread", _SyncThread), \
             mock.patch("view.invoice_dashboard_frame.InvoicePDFGenerator") as mock_gen_cls:
            mock_gen_cls.return_value.generate_pdf.return_value = "/tmp/invoice.pdf"

            frame.generate_pdf("unpaid")

        frame.after.assert_called_once()

    def test_on_pdf_generated_returns_early_if_widget_destroyed(self):
        frame = _make_frame()
        frame.winfo_exists = mock.Mock(return_value=False)

        with mock.patch("view.invoice_dashboard_frame.messagebox.askyesno") as mock_ask:
            frame._on_pdf_generated("/tmp/invoice.pdf")

        mock_ask.assert_not_called()
