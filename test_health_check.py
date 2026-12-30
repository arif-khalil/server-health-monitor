"""Unit tests for the server health monitor."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
from urllib import error

import health_check


class TestHealthCheck(unittest.TestCase):
    """Tests for URL validation, endpoint checking, and report formatting."""

    def test_is_valid_url_accepts_http_and_https(self) -> None:
        self.assertTrue(health_check.is_valid_url("https://example.com"))
        self.assertTrue(health_check.is_valid_url("http://localhost:8080/health"))

    def test_is_valid_url_rejects_invalid_inputs(self) -> None:
        self.assertFalse(health_check.is_valid_url("ftp://example.com"))
        self.assertFalse(health_check.is_valid_url("example.com"))
        self.assertFalse(health_check.is_valid_url("https://"))

    @patch("health_check.request.urlopen")
    def test_check_endpoint_healthy_response(self, mock_urlopen: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = health_check.check_endpoint("https://example.com")

        self.assertTrue(result.healthy)
        self.assertEqual(result.status_code, 200)
        self.assertIsNone(result.error)

    @patch("health_check.request.urlopen")
    def test_check_endpoint_http_error(self, mock_urlopen: MagicMock) -> None:
        mock_urlopen.side_effect = error.HTTPError(
            url="https://example.com/status",
            code=503,
            msg="Service Unavailable",
            hdrs=None,
            fp=None,
        )

        result = health_check.check_endpoint("https://example.com/status")

        self.assertFalse(result.healthy)
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.error, "Service Unavailable")

    @patch("health_check.request.urlopen")
    def test_check_endpoint_network_error(self, mock_urlopen: MagicMock) -> None:
        mock_urlopen.side_effect = error.URLError("Name or service not known")

        result = health_check.check_endpoint("https://unreachable.invalid")

        self.assertFalse(result.healthy)
        self.assertIsNone(result.status_code)
        self.assertEqual(result.error, "Name or service not known")

    @patch("health_check.request.urlopen")
    def test_check_endpoint_invalid_url_skips_network_call(
        self, mock_urlopen: MagicMock
    ) -> None:
        result = health_check.check_endpoint("not-a-valid-url")

        self.assertFalse(result.healthy)
        self.assertEqual(result.error, "Invalid URL format")
        mock_urlopen.assert_not_called()

    def test_format_report_outputs_expected_summary(self) -> None:
        results = [
            health_check.HealthResult(
                url="https://example.com",
                status_code=200,
                healthy=True,
            ),
            health_check.HealthResult(
                url="https://down.example.com",
                status_code=500,
                healthy=False,
                error="Internal Server Error",
            ),
        ]

        report = health_check.format_report(results)

        self.assertIn("[UP]   https://example.com (HTTP 200)", report)
        self.assertIn(
            "[DOWN] https://down.example.com (HTTP 500 - Internal Server Error)",
            report,
        )
        self.assertIn("Summary: 1/2 endpoints healthy", report)


if __name__ == "__main__":
    unittest.main()