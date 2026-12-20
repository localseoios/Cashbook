"""Bank account editing uses the full view instead of a narrow side panel."""

from view.account_management_frame import AccountManagementFrame


class FakeFrame:
    def __init__(self):
        self.visible = False
        self.pack_options = None

    def pack(self, **options):
        self.visible = True
        self.pack_options = options

    def pack_forget(self):
        self.visible = False


def test_account_form_replaces_list_then_restores_it():
    frame = AccountManagementFrame.__new__(AccountManagementFrame)
    frame.list_frame = FakeFrame()
    frame.details_frame = FakeFrame()
    frame.list_frame.pack(fill='both', expand=True)
    frame.details_panel_visible = False

    frame.show_details_panel()
    assert not frame.list_frame.visible
    assert frame.details_frame.visible
    assert frame.details_frame.pack_options == {'fill': 'both', 'expand': True}

    frame.hide_details_panel()
    assert frame.list_frame.visible
    assert not frame.details_frame.visible
