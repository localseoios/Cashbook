"""Regression tests: the "Dashboard" button (Data Management toolbar
group) opened a per-account financial dashboard (view/account_dashboard_
frame.py's AccountDashboardFrame). Traced every reference repo-wide
before removing it - it had exactly one production call site (this
toolbar button + its Ctrl+1 keybinding) - and removed the button, its
keybinding, open_account_dashboard()/filter_by_account() (both dead
once the button is gone), the dashboard icon load, the help-context
mapping entry, and the AccountDashboardFrame module + its dedicated
test entirely.

Also covers the toolbar layout adjustment: groups used to all get an
equal grid weight regardless of how many buttons they held, so Data
Management (now 2 buttons instead of 3) would be stretched to the same
width as busier groups, leaving dead space. Groups now get a weight
proportional to their actual button count.
"""
import inspect

import pytest

from view.company_frame import CompanyFrame


@pytest.mark.unit
class TestDashboardFeatureFullyRemoved:
    def test_open_account_dashboard_method_removed(self):
        assert not hasattr(CompanyFrame, "open_account_dashboard")

    def test_filter_by_account_method_removed(self):
        assert not hasattr(CompanyFrame, "filter_by_account")

    def test_account_dashboard_frame_module_deleted(self):
        with pytest.raises(ImportError):
            import view.account_dashboard_frame  # noqa: F401

    def test_toolbar_creation_no_longer_builds_a_dashboard_button(self):
        source = inspect.getsource(CompanyFrame._create_toolbar)
        assert '"Dashboard"' not in source
        assert "dashboard_icon" not in source

    def test_dashboard_icon_not_loaded(self):
        source = inspect.getsource(CompanyFrame.load_toolbar_icons)
        assert "dashboard_icon" not in source

    def test_ctrl_1_shortcut_removed(self):
        source = inspect.getsource(CompanyFrame.setup_keyboard_shortcuts)
        assert "Control-Key-1" not in source

    def test_help_context_mapping_entry_removed(self):
        source = inspect.getsource(CompanyFrame.get_help_context_for_button)
        assert '"Dashboard": "dashboard"' not in source


class _FakeGroup:
    """Stand-in for a ttk.Labelframe toolbar group - _toolbar_group_weight()
    only ever calls .winfo_children(), so a real Tk widget isn't needed
    for this and avoids adding to this suite's cumulative real-widget
    construction (a long-running full suite has a pre-existing,
    order-dependent ttkbootstrap Style-singleton fragility unrelated to
    this change; not touching real Tk here avoids feeding it further)."""

    def __init__(self, child_count):
        self._children = list(range(child_count))

    def winfo_children(self):
        return self._children


@pytest.mark.unit
class TestToolbarGroupWeightProportionalToButtonCount:
    def test_weight_matches_number_of_children(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        group = _FakeGroup(3)

        assert frame._toolbar_group_weight(group) == 3

    def test_empty_group_gets_minimum_weight_of_one(self):
        frame = CompanyFrame.__new__(CompanyFrame)
        group = _FakeGroup(0)

        assert frame._toolbar_group_weight(group) == 1

    def test_busier_group_gets_more_weight_than_sparser_one(self):
        """Direct regression for the reported symptom: after removing one
        of Data Management's 3 buttons, it must not claim the same share
        of the toolbar as a busier group like Operations."""
        frame = CompanyFrame.__new__(CompanyFrame)
        data_management = _FakeGroup(2)
        operations = _FakeGroup(6)

        assert frame._toolbar_group_weight(operations) > frame._toolbar_group_weight(data_management)
