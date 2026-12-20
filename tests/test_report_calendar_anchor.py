"""A report date calendar should open beside the field that launched it."""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

from view.reports_main_frame import ReportsMainFrame


def test_custom_period_calendar_uses_the_clicked_button_as_anchor():
    frame = ReportsMainFrame.__new__(ReportsMainFrame)
    frame.date_from_var = SimpleNamespace(get=lambda: '01/09/2025', set=Mock())
    frame.date_to_var = SimpleNamespace(get=lambda: '30/09/2025', set=Mock())
    frame.from_picker_btn = object()
    frame.to_picker_btn = object()
    frame._on_custom_date_changed = Mock()

    with patch('ttkbootstrap.dialogs.DatePickerDialog') as dialog_cls:
        with patch('model.application_settings.SettingsManager') as settings_cls:
            settings_cls.return_value.get.return_value = 'DD/MM/YYYY'
            settings_cls.return_value.format_date.return_value = '15/09/2025'
            dialog_cls.return_value.date_selected = datetime(2025, 9, 15)
            ReportsMainFrame._show_date_picker(frame, 'from')
            assert dialog_cls.call_args.kwargs['parent'] is frame.from_picker_btn
            assert frame.date_from_var.set.call_args.args == ('15/09/2025',)
            ReportsMainFrame._show_date_picker(frame, 'to')
            assert dialog_cls.call_args.kwargs['parent'] is frame.to_picker_btn
