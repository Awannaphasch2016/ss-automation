"""Tests for Composition Root (client_factory.py)."""

import json
from unittest.mock import MagicMock, patch

import pytest

from src.multi_tenant.models import ClientCredentials


@pytest.fixture
def full_creds():
    """ClientCredentials with all fields populated."""
    return ClientCredentials(
        client_id="greenleaf",
        display_name="Greenleaf Landscaping",
        meta_app_id="app123",
        meta_app_secret="secret456",
        meta_access_token="token789",
        meta_ad_account_id="act_111222",
        meta_pixel_id="px333",
        meta_business_id="biz444",
        meta_page_id="page555",
        google_oauth_token=json.dumps({
            "token": "access_token_value",
            "refresh_token": "refresh_value",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_id": "google_client_id",
            "client_secret": "google_client_secret",
            "scopes": ["https://www.googleapis.com/auth/drive"],
        }),
        google_drive_parent_folder_id="folder666",
        google_ads_developer_token="dev777",
        google_ads_customer_id="123-456-7890",
        vercel_team_id="team888",
        vercel_token="vtoken999",
        openrouter_api_key="orkey000",
    )


@pytest.fixture
def empty_creds():
    """ClientCredentials with only required fields."""
    return ClientCredentials(client_id="empty", display_name="Empty Client")


class TestBuildDriveClient:
    def test_returns_drive_client(self, full_creds):
        """build_drive_client returns GoogleDriveClient with correct parent_folder_id."""
        with patch("googleapiclient.discovery.build") as mock_build:
            mock_build.return_value = MagicMock()
            from src.multi_tenant.client_factory import build_drive_client
            client = build_drive_client(full_creds)

            assert client.parent_folder_id == "folder666"

    def test_defaults_to_root_without_folder_id(self, full_creds):
        """build_drive_client defaults to 'root' when folder ID is empty."""
        full_creds.google_drive_parent_folder_id = ""
        with patch("googleapiclient.discovery.build") as mock_build:
            mock_build.return_value = MagicMock()
            from src.multi_tenant.client_factory import build_drive_client
            client = build_drive_client(full_creds)

            assert client.parent_folder_id == "root"

    def test_raises_without_oauth_token(self, full_creds):
        """build_drive_client raises ValueError if oauth token is empty."""
        full_creds.google_oauth_token = ""
        from src.multi_tenant.client_factory import build_drive_client

        with pytest.raises(ValueError, match="google_oauth_token is empty"):
            build_drive_client(full_creds)


class TestBuildSheetsClient:
    def test_returns_sheets_client(self, full_creds):
        """build_sheets_client returns GoogleSheetsClient."""
        with patch("googleapiclient.discovery.build") as mock_build:
            mock_build.return_value = MagicMock()
            from src.multi_tenant.client_factory import build_sheets_client
            client = build_sheets_client(full_creds)

            assert client is not None

    def test_raises_without_oauth_token(self, empty_creds):
        """build_sheets_client raises ValueError without OAuth token."""
        from src.multi_tenant.client_factory import build_sheets_client

        with pytest.raises(ValueError, match="google_oauth_token is empty"):
            build_sheets_client(empty_creds)


class TestBuildMetaAdsClient:
    def test_returns_configured_client(self, full_creds):
        """build_meta_ads_client returns client with config when creds present."""
        from src.multi_tenant.client_factory import build_meta_ads_client
        client = build_meta_ads_client(full_creds)

        assert client.is_configured()
        assert client.config.app_id == "app123"
        assert client.config.ad_account_id == "111222"  # act_ prefix stripped

    def test_strips_act_prefix(self, full_creds):
        """build_meta_ads_client normalizes ad_account_id by stripping act_ prefix."""
        from src.multi_tenant.client_factory import build_meta_ads_client
        client = build_meta_ads_client(full_creds)

        assert client.config.ad_account_id == "111222"

    def test_returns_unconfigured_when_missing_creds(self, empty_creds):
        """build_meta_ads_client returns unconfigured client when creds missing."""
        from src.multi_tenant.client_factory import build_meta_ads_client
        client = build_meta_ads_client(empty_creds)

        assert not client.is_configured()

    def test_passes_page_and_business_id(self, full_creds):
        """build_meta_ads_client passes page_id and business_id."""
        from src.multi_tenant.client_factory import build_meta_ads_client
        client = build_meta_ads_client(full_creds)

        assert client.config.page_id == "page555"
        assert client.config.business_id == "biz444"


class TestBuildGoogleAdsClient:
    def test_returns_configured_client(self, full_creds):
        """build_google_ads_client returns client with parsed OAuth token."""
        from src.multi_tenant.client_factory import build_google_ads_client
        client = build_google_ads_client(full_creds)

        assert client.is_configured()
        assert client.config.developer_token == "dev777"
        assert client.config.customer_id == "1234567890"  # dashes removed
        assert client.config.client_id == "google_client_id"
        assert client.config.client_secret == "google_client_secret"
        assert client.config.refresh_token == "refresh_value"

    def test_returns_unconfigured_when_missing_creds(self, empty_creds):
        """build_google_ads_client returns unconfigured when creds missing."""
        from src.multi_tenant.client_factory import build_google_ads_client
        client = build_google_ads_client(empty_creds)

        assert not client.is_configured()

    def test_raises_on_invalid_json(self, full_creds):
        """build_google_ads_client raises ValueError on invalid OAuth JSON."""
        full_creds.google_oauth_token = "not-json"
        from src.multi_tenant.client_factory import build_google_ads_client

        with pytest.raises(ValueError, match="not valid JSON"):
            build_google_ads_client(full_creds)

    def test_raises_on_missing_oauth_fields(self, full_creds):
        """build_google_ads_client raises ValueError if OAuth token lacks required fields."""
        full_creds.google_oauth_token = json.dumps({"token": "abc"})  # missing client_id etc
        from src.multi_tenant.client_factory import build_google_ads_client

        with pytest.raises(ValueError, match="missing client_id"):
            build_google_ads_client(full_creds)


class TestBuildVercelClient:
    def test_returns_vercel_client(self, full_creds):
        """build_vercel_client returns VercelClient with token and team_id."""
        from src.multi_tenant.client_factory import build_vercel_client
        client = build_vercel_client(full_creds)

        assert client.token == "vtoken999"
        assert client.team_id == "team888"

    def test_handles_empty_creds(self, empty_creds):
        """build_vercel_client returns client with falsy token when creds empty."""
        # Patch module-level VERCEL_TOKEN so fallback doesn't pick up Doppler value
        with patch("src.platforms.vercel_client.VERCEL_TOKEN", None):
            from src.multi_tenant.client_factory import build_vercel_client
            client = build_vercel_client(empty_creds)

            assert not client.is_configured()
