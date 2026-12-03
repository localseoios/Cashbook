"""Import refresh must keep enough room for the GST rate and amount."""

from unittest.mock import Mock

from view.company_frame import CompanyFrame


def test_import_refresh_preserves_gst_columns_and_sort():
    frame = CompanyFrame.__new__(CompanyFrame)
    frame.tree = Mock()
    frame.sort_column = Mock()

    frame.reconfigure_tree_columns()

    frame.tree.column.assert_any_call(
        "gst_rate", width=75, anchor="e", stretch=False, minwidth=70
    )
    frame.tree.column.assert_any_call(
        "gst", width=125, anchor="e", stretch=False, minwidth=110
    )
    rate_heading = next(call for call in frame.tree.heading.call_args_list
                        if call.args[0] == "gst_rate")
    rate_heading.kwargs["command"]()
    frame.sort_column.assert_called_with("gst_rate")
    gst_heading = next(call for call in frame.tree.heading.call_args_list
                       if call.args[0] == "gst")
    gst_heading.kwargs["command"]()
    frame.sort_column.assert_called_with("gst")
