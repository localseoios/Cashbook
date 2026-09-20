"""Regression test for get_report_company_info error logging (issue #456).

get_report_company_info() caught a bare Exception and silently returned
{'company_name': '', 'trd_no': ''} with no logging, hiding real DB read
failures (corrupt DB, missing metadata table) as blank fields in every
exported/previewed PDF header.
"""

from unittest import mock

import pytest

from view.reports_main_frame import ReportsMainFrame


@pytest.mark.unit
class TestReportCompanyInfoLogsFailures:
    def test_db_failure_is_logged_not_silently_swallowed(self):
        frame = ReportsMainFrame.__new__(ReportsMainFrame)
        frame.db_path = "/nonexistent/path/does_not_exist.db"

        with mock.patch("view.reports_main_frame.logger.log_error") as mock_log_error:
            result = frame.get_report_company_info()

        assert result == {'company_name': '', 'trd_no': ''}
        mock_log_error.assert_called_once()
        args, kwargs = mock_log_error.call_args
        assert isinstance(args[0], Exception)
        assert kwargs.get("context") == "get_report_company_info"
