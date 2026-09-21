"""Regression test: SimpleSplitManagementFrame built its header/table
directly on the bare `self` frame with no outer padding, unlike every
other full-screen view (e.g. CompanyFrame wraps its content in a
padding=20 inner frame). main_app.show_screen() packs every screen with
no padx/pady of its own, so a screen's own padding is the only thing
that keeps its content off the window edges - this one had none, making
it look visually different (buttons flush to the edge) from every other
screen in the app.
"""
from unittest import mock

import pytest

from view.simple_split_management_frame import SimpleSplitManagementFrame


@pytest.mark.ui
@mock.patch.object(SimpleSplitManagementFrame, "load_split_transactions")
@mock.patch.object(SimpleSplitManagementFrame, "load_accounts")
@mock.patch.object(SimpleSplitManagementFrame, "create_widgets")
def test_frame_has_outer_padding_matching_other_screens(
        mock_create_widgets, mock_load_accounts, mock_load_splits, tk_root):
    # create_widgets/load_accounts/load_split_transactions are mocked out
    # so this only exercises __init__'s own super().__init__(parent,
    # padding=20) call - no need to build the real treeview/styles for a
    # check that's purely about the outer padding option.
    frame = SimpleSplitManagementFrame(tk_root, "unused.db")
    try:
        assert str(frame.cget("padding")) not in ("", "0")
    finally:
        frame.destroy()
