"""Regression tests for Create New Company dialog polish fixes:

- #501: an empty company name should show inline feedback (error label +
  red entry border) and NOT pop up a blocking messagebox; typing again
  should clear that inline error.
- #502: the CurrencyManager exception fallback must render NZD with its
  real symbol "NZ$", not the bare "$" (which is USD's symbol).
"""
from unittest import mock

import pytest

from view.admin.dialogs import CompanyWizardDialog


def _make_dialog(name=""):
    dlg = CompanyWizardDialog.__new__(CompanyWizardDialog)
    dlg.company_name_var = mock.Mock(get=mock.Mock(return_value=name))
    dlg.phone_var = mock.Mock(get=mock.Mock(return_value=""))
    dlg.email_var = mock.Mock(get=mock.Mock(return_value=""))
    dlg.trd_no_var = mock.Mock(get=mock.Mock(return_value=""))
    dlg.description_var = mock.Mock(get=mock.Mock(return_value=""))
    dlg.category_var = mock.Mock(get=mock.Mock(return_value=""))
    dlg.currency_var = mock.Mock(get=mock.Mock(return_value="NZD - New Zealand Dollar (NZ$)"))
    dlg.name_error_var = mock.Mock()
    dlg.company_name_entry = mock.Mock()
    dlg.dialog = mock.Mock()
    return dlg


@pytest.mark.unit
class TestInlineNameValidation:
    @mock.patch("view.admin.dialogs.messagebox")
    def test_empty_name_shows_inline_error_not_popup(self, mock_msgbox):
        dlg = _make_dialog(name="")

        CompanyWizardDialog.create_company(dlg)

        dlg.name_error_var.set.assert_called_once()
        assert dlg.name_error_var.set.call_args[0][0]
        dlg.company_name_entry.configure.assert_called_once_with(bootstyle="danger")
        mock_msgbox.showerror.assert_not_called()

    def test_clear_name_error_resets_label_and_entry_style(self):
        dlg = _make_dialog()
        dlg.name_error_var.get.return_value = "Company name is required"

        CompanyWizardDialog._clear_name_error(dlg)

        dlg.name_error_var.set.assert_called_once_with("")
        dlg.company_name_entry.configure.assert_called_once_with(bootstyle="default")

    def test_clear_name_error_is_a_noop_when_no_error_shown(self):
        dlg = _make_dialog()
        dlg.name_error_var.get.return_value = ""

        CompanyWizardDialog._clear_name_error(dlg)

        dlg.name_error_var.set.assert_not_called()
        dlg.company_name_entry.configure.assert_not_called()


@pytest.mark.unit
class TestCurrencyFallbackSymbol:
    @mock.patch("model.currency_manager.CurrencyManager", side_effect=Exception("boom"))
    @mock.patch("view.admin.dialogs.SettingsManager")
    def test_exception_fallback_uses_nz_dollar_symbol_not_bare_dollar(
            self, mock_settings_cls, mock_currency_manager):
        mock_settings_cls.return_value.get_default_currency.return_value = "NZD"

        dlg = CompanyWizardDialog.__new__(CompanyWizardDialog)
        dlg.currency_combo = mock.MagicMock()
        dlg.currency_var = mock.Mock()

        CompanyWizardDialog.load_currencies(dlg)

        fallback_values = dlg.currency_combo.__setitem__.call_args[0][1]
        nzd_entry = next(v for v in fallback_values if v.startswith("NZD"))
        assert nzd_entry == "NZD - New Zealand Dollar (NZ$)"
        dlg.currency_var.set.assert_called_once_with("NZD - New Zealand Dollar (NZ$)")
