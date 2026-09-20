"""Regression test for AccountDashboardFrame extending DashboardBase
(issue #437).

AccountDashboardFrame extended ResponsiveFrame directly and hand-rolled
its own header/status-bar/close-button UI instead of using DashboardBase
like its sibling dashboards (InvoiceDashboardFrame, BillsDashboardFrame),
so the three dashboards had drifted into two different implementations.
Refactored to extend DashboardBase and reuse create_header/
create_status_bar, matching the siblings' pattern, plus implementing the
dashboard_key/load_data contract DashboardBase expects.

AccountDashboardFrame is a tkinter widget impractical to construct in
full (real Account/TransactionManager DB models, currency lookups, a
real Treeview), so this is exercised via __new__ bypass, matching this
test suite's established pattern.
"""

import pytest

from view.account_dashboard_frame import AccountDashboardFrame
from view.dashboard_base import DashboardBase


@pytest.mark.unit
class TestAccountDashboardFrameExtendsDashboardBase:
    def test_is_a_dashboard_base_subclass(self):
        assert issubclass(AccountDashboardFrame, DashboardBase)

    def test_dashboard_key_matches_the_key_company_frame_computes(self):
        """view/company_frame.py's open_account_dashboard() computes
        f"account_dashboard_{self.company_name}" itself to check/replace
        an existing screen - dashboard_key must match that exactly or the
        DashboardBase.open_screen/return_to_dashboard contract breaks."""
        frame = AccountDashboardFrame.__new__(AccountDashboardFrame)
        frame.company_name = "Bob's Cafe"

        assert frame.dashboard_key == "account_dashboard_Bob's Cafe"

    def test_load_data_delegates_to_load_accounts(self):
        frame = AccountDashboardFrame.__new__(AccountDashboardFrame)
        calls = []
        frame.load_accounts = lambda: calls.append(1)

        frame.load_data()

        assert calls == [1]

    def test_create_header_and_create_status_bar_are_inherited(self):
        """Sanity check the base class methods this refactor relies on
        are actually available on the subclass (not shadowed/removed)."""
        assert AccountDashboardFrame.create_header is DashboardBase.create_header
        assert AccountDashboardFrame.create_status_bar is DashboardBase.create_status_bar
