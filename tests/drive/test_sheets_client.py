"""
Tests for Google Sheets client factory.

Tests the graceful fallback behavior when credentials aren't configured.
This enables WF-07 to work in local development without requiring
Doppler secrets for every test run.

Run:
    pytest tests/drive/test_sheets_client.py -v
"""

import os
from unittest.mock import patch

import pytest


class TestSheetsClientFactory:
    """Tests for create_sheets_client factory function."""

    def test_returns_mock_when_sheets_use_mock_true(self):
        """Should return MockGoogleSheetsClient when SHEETS_USE_MOCK=true."""
        from src.drive.sheets_client import create_sheets_client, MockGoogleSheetsClient

        with patch.dict(os.environ, {"SHEETS_USE_MOCK": "true"}, clear=False):
            client = create_sheets_client()
            assert isinstance(client, MockGoogleSheetsClient)

    def test_returns_mock_when_credentials_not_configured(self):
        """Should gracefully fall back to mock when credentials aren't configured.

        This is defensive programming (P#1): don't crash when optional
        credentials are missing - fall back gracefully with warning.
        """
        from src.drive.sheets_client import create_sheets_client, MockGoogleSheetsClient

        # Clear all credential env vars
        env_overrides = {
            "SHEETS_USE_MOCK": "",
            "GOOGLE_SERVICE_CREDENTIALS_FILE": "",
            "GOOGLE_SERVICE_ACCOUNT_JSON": "",
        }

        with patch.dict(os.environ, env_overrides, clear=False):
            # Remove the keys entirely if they exist
            for key in env_overrides:
                os.environ.pop(key, None)

            client = create_sheets_client()
            assert isinstance(client, MockGoogleSheetsClient)

    def test_mock_client_create_tracker_returns_valid_response(self):
        """MockGoogleSheetsClient.create_tracker should return valid structure."""
        from src.drive.sheets_client import MockGoogleSheetsClient

        client = MockGoogleSheetsClient()
        result = client.create_tracker("Test Client")

        assert "spreadsheet_id" in result
        assert "spreadsheet_url" in result
        assert result["spreadsheet_id"].startswith("mock_")
        assert "docs.google.com/spreadsheets" in result["spreadsheet_url"]

    def test_mock_client_append_tracker_row_returns_valid_response(self):
        """MockGoogleSheetsClient.append_tracker_row should return valid structure."""
        from src.drive.sheets_client import MockGoogleSheetsClient

        client = MockGoogleSheetsClient()
        result = client.append_tracker_row(
            spreadsheet_id="mock_123",
            step="Step 1: Client Brief",
            status="Complete",
            details="Extracted from webhook",
            data_link="http://localhost:8000/output/step/1/test",
        )

        assert "updated_rows" in result
        assert result["updated_rows"] == 1


class TestDriveClientFactory:
    """Tests for create_drive_client factory function."""

    def test_returns_mock_when_credentials_not_configured(self):
        """Should gracefully fall back to mock when credentials aren't configured."""
        from src.drive.drive_client import create_drive_client, MockGoogleDriveClient

        env_overrides = {
            "DRIVE_USE_MOCK": "",
            "GOOGLE_SERVICE_CREDENTIALS_FILE": "",
            "GOOGLE_SERVICE_ACCOUNT_JSON": "",
            "GOOGLE_DRIVE_PARENT_FOLDER_ID": "",
        }

        with patch.dict(os.environ, env_overrides, clear=False):
            for key in env_overrides:
                os.environ.pop(key, None)

            client = create_drive_client()
            assert isinstance(client, MockGoogleDriveClient)
