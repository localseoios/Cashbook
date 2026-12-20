"""The account opening date follows the selected application date format."""

from datetime import date
from types import SimpleNamespace

from view.components.date_picker import DatePicker


def test_date_picker_formats_and_parses_the_selected_regional_format(monkeypatch):
    import model.application_settings as settings

    monkeypatch.setattr(settings, 'SettingsManager',
                        lambda: SimpleNamespace(get_date_format=lambda: '%m/%d/%Y'))
    text = DatePicker.format_date(None, date(2026, 12, 3))
    assert text == '12/03/2026'
    assert DatePicker.parse_date(None, text) == date(2026, 12, 3)
