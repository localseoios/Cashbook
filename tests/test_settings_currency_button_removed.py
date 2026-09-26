"""Regression test: the "Manage Currencies" button in System Settings ->
Application was wired to `self.open_currency_management`, a method that
does not exist on AdminFrame. `command=self.open_currency_management` is
resolved the instant this button is constructed (not on click), so simply
building this settings section raised an AttributeError - which aborted
the whole `_create_application_section` build partway through, silently
hiding every control below it (Date Format, delete-confirmation checkbox,
auto-save checkbox), confirmed via a real Windows build's error log:

    ERROR:view.admin.settings_mixin:Error creating settings section
    (_create_application_section): 'AdminFrame' object has no attribute
    'open_currency_management'

The button (and its backing CurrencyManagementFrame screen) is removed
rather than wired up, since that screen writes through a `Currency` model
whose `currencies` table schema (includes `is_base_currency`) conflicts
with the one `CurrencyManager` already maintains in settings.db (no such
column) - wiring it up as-is would trade a silent AttributeError for a
real SQL error on the same data.
"""
import inspect

from view.admin.settings_mixin import SettingsMixin


def test_application_section_does_not_reference_missing_method():
    source = inspect.getsource(SettingsMixin._create_application_section)
    # The explanatory comment left in place legitimately mentions the old
    # method/button names in prose; what must be gone is the live button
    # binding that raised AttributeError the instant this section was built.
    assert "self.open_currency_management" not in source
    assert 'ttk.Button(currency_frame, text="Manage Currencies"' not in source


def test_admin_frame_never_declared_the_missing_method():
    from view.admin_frame import AdminFrame
    assert not hasattr(AdminFrame, "open_currency_management")
