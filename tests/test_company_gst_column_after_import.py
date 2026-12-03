"""Import refresh must keep enough room for the GST rate and amount."""

from unittest.mock import Mock

from view.company_frame import CompanyFrame


def test_import_refresh_preserves_gst_column_width_and_sort():
    frame = CompanyFrame.__new__(CompanyFrame)
    frame.tree = Mock()
    frame.sort_column = Mock()

    frame.reconfigure_tree_columns()

    frame.tree.column.assert_any_call(
        "gst", width=145, anchor="center", stretch=False, minwidth=120
    )
    gst_heading = next(call for call in frame.tree.heading.call_args_list
                       if call.args[0] == "gst")
    gst_heading.kwargs["command"]()
    frame.sort_column.assert_called_once_with("gst")
