"""
Tests for Google credentials building (consolidated in client_factory).

The _load_oauth_credentials() functions from sheets_client.py and
drive_client.py have been consolidated into
client_factory._build_google_credentials().

These tests verify the consolidated function works correctly.

Run:
    pytest tests/drive/test_sheets_client.py -v
"""

import json

import pytest


class TestBuildGoogleCredentials:
    """Tests for consolidated _build_google_credentials in client_factory."""

    def test_raises_when_token_empty(self):
        """Should raise ValueError when oauth_token_json is empty."""
        from src.multi_tenant.client_factory import _build_google_credentials

        with pytest.raises(ValueError, match="google_oauth_token is empty"):
            _build_google_credentials("")

    def test_raises_on_invalid_json(self):
        """Should raise ValueError when oauth_token_json is invalid JSON."""
        from src.multi_tenant.client_factory import _build_google_credentials

        with pytest.raises(ValueError, match="not valid JSON"):
            _build_google_credentials("not-json")

    def test_returns_credentials(self):
        """Should return Credentials object from valid oauth_token_json."""
        from src.multi_tenant.client_factory import _build_google_credentials

        fake_token = json.dumps({
            "token": "fake_access_token",
            "refresh_token": "fake_refresh_token",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_id": "fake_client_id",
            "client_secret": "fake_client_secret",
        })

        creds = _build_google_credentials(fake_token)
        assert creds.token == "fake_access_token"
        assert creds.refresh_token == "fake_refresh_token"

    def test_returns_credentials_with_scopes(self):
        """Should handle token with scopes."""
        from src.multi_tenant.client_factory import _build_google_credentials

        fake_token = json.dumps({
            "token": "fake_access_token",
            "refresh_token": "fake_refresh_token",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_id": "fake_client_id",
            "client_secret": "fake_client_secret",
            "scopes": ["https://www.googleapis.com/auth/drive"],
        })

        creds = _build_google_credentials(fake_token)
        assert creds.token == "fake_access_token"
