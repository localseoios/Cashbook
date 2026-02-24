"""Tests for model/application_settings.py — SettingsManager singleton and settings."""
import os
import tempfile
import pytest

from model.application_settings import SettingsManager, ApplicationSettings


@pytest.fixture
def app_settings():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield ApplicationSettings(path)
    os.unlink(path)


class TestApplicationSettings:
    def test_get_default_value(self, app_settings):
        val = app_settings.get_setting("nonexistent_key", default_value="fallback")
        assert val == "fallback"

    def test_set_and_get_string(self, app_settings):
        app_settings.set_setting("test_key", "hello", setting_type="string")
        val = app_settings.get_setting("test_key")
        assert val == "hello"

    def test_overwrite_setting(self, app_settings):
        app_settings.set_setting("key", "v1")
        app_settings.set_setting("key", "v2")
        assert app_settings.get_setting("key") == "v2"


class TestSettingsManagerSingleton:
    def test_singleton_identity(self):
        s1 = SettingsManager()
        s2 = SettingsManager()
        assert s1 is s2

    def test_get_theme(self):
        sm = SettingsManager()
        theme = sm.get_theme()
        assert isinstance(theme, str)
        assert len(theme) > 0

    def test_get_date_format(self):
        sm = SettingsManager()
        fmt = sm.get_date_format()
        assert isinstance(fmt, str)
        assert "%" in fmt

    def test_get_currency_symbol(self):
        sm = SettingsManager()
        symbol = sm.get_currency_symbol()
        assert isinstance(symbol, str)

    def test_format_currency(self):
        sm = SettingsManager()
        formatted = sm.format_currency(1234.56)
        assert isinstance(formatted, str)
        assert "1234" in formatted or "1,234" in formatted

    def test_should_confirm_delete(self):
        sm = SettingsManager()
        # SettingsManager may return string 'true'/'false' or bool
        result = sm.should_confirm_delete()
        assert result in (True, False, "true", "false")

    def test_get_font_family(self):
        sm = SettingsManager()
        font = sm.get_font_family()
        assert isinstance(font, str)

    def test_get_font_size(self):
        sm = SettingsManager()
        size = sm.get_font_size()
        # May return int or string — just check it's valid
        assert int(size) >= 6

    def test_get_backup_settings(self):
        sm = SettingsManager()
        backup = sm.get_backup_settings()
        assert isinstance(backup, dict)
