"""Regression test for stuck progress dialogs on export/import failure
(issue #420).

export_company() and import_company() only called progress.close() on
the success path. If the export/import call raised, execution jumped to
the except block and the modal progress dialog was left open, auto-
closing only after its 120s timeout - obscuring the real error message
for that long.
"""

from unittest import mock

import pytest

from view.company_frame import CompanyFrame
from view.client_frame import ClientFrame


class _FakeTransactionManager:
    db_path = "/tmp/fake_company.db"


@pytest.mark.unit
class TestExportImportProgressDialogAlwaysCloses:
    def test_export_closes_progress_dialog_when_export_raises(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame.company_name = "Test Co"
        frame.transaction_manager = _FakeTransactionManager()

        mock_progress = mock.Mock()

        with mock.patch("tkinter.filedialog.asksaveasfilename",
                        return_value="/tmp/export.cbx"), \
             mock.patch("view.company_frame.ProcessingDialog", return_value=mock_progress), \
             mock.patch("utils.company_export_import.CompanyExportImport") as mock_exporter_cls, \
             mock.patch("view.company_frame.messagebox.showerror"):
            mock_exporter_cls.return_value.export_company.side_effect = RuntimeError("disk full")

            frame.export_company()

        mock_progress.close.assert_called_once()

    def test_export_closes_progress_dialog_on_success_too(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        frame.company_name = "Test Co"
        frame.transaction_manager = _FakeTransactionManager()

        mock_progress = mock.Mock()

        with mock.patch("tkinter.filedialog.asksaveasfilename",
                        return_value="/tmp/export.cbx"), \
             mock.patch("view.company_frame.ProcessingDialog", return_value=mock_progress), \
             mock.patch("utils.company_export_import.CompanyExportImport") as mock_exporter_cls, \
             mock.patch("view.company_frame.messagebox.showinfo"):
            mock_exporter_cls.return_value.export_company.return_value = {
                "success": True,
                "metadata": {"total_records": 10, "total_tables": 2},
            }

            frame.export_company()

        mock_progress.close.assert_called_once()

    def test_import_closes_progress_dialog_when_import_raises(self):
        frame = ClientFrame.__new__(ClientFrame)

        mock_progress = mock.Mock()

        with mock.patch("tkinter.filedialog.askopenfilename",
                        return_value="/tmp/import.cbx"), \
             mock.patch("tkinter.simpledialog.askstring",
                        return_value="Imported Co"), \
             mock.patch("view.client_frame.ProcessingDialog", return_value=mock_progress), \
             mock.patch("utils.company_export_import.CompanyExportImport") as mock_importer_cls, \
             mock.patch("view.client_frame.messagebox.showerror"), \
             mock.patch("view.client_frame.messagebox.askyesno", return_value=True):
            mock_importer_cls.return_value.validate_export_file.return_value = {
                "valid": True,
                "metadata": {
                    "company_name": "Imported Co",
                    "export_date": "2026-01-01",
                    "total_records": 10,
                    "total_tables": 2,
                },
            }
            mock_importer_cls.return_value.import_company.side_effect = RuntimeError("corrupt file")

            frame.import_company()

        mock_progress.close.assert_called_once()
