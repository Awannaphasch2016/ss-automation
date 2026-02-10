"""Tests for ClientCredentials dataclass."""

from src.multi_tenant.models import ClientCredentials


def test_client_credentials_defaults():
    """ClientCredentials fields default to empty strings."""
    creds = ClientCredentials(client_id="test", display_name="Test Client")

    assert creds.client_id == "test"
    assert creds.display_name == "Test Client"
    assert creds.meta_app_id == ""
    assert creds.meta_app_secret == ""
    assert creds.meta_access_token == ""
    assert creds.meta_ad_account_id == ""
    assert creds.meta_pixel_id == ""
    assert creds.meta_business_id == ""
    assert creds.meta_page_id == ""
    assert creds.google_oauth_token == ""
    assert creds.google_drive_parent_folder_id == ""
    assert creds.google_ads_developer_token == ""
    assert creds.google_ads_customer_id == ""
    assert creds.vercel_team_id == ""
    assert creds.vercel_token == ""
    assert creds.openrouter_api_key == ""
    assert creds.default_service_type == "LEADGEN_FUNNEL"


def test_client_credentials_with_values():
    """ClientCredentials can be constructed with all values."""
    creds = ClientCredentials(
        client_id="greenleaf",
        display_name="Greenleaf Landscaping",
        meta_app_id="123",
        meta_app_secret="secret",
        meta_access_token="token",
        meta_ad_account_id="456",
        meta_page_id="789",
        meta_business_id="biz",
        google_oauth_token='{"token": "abc"}',
        google_drive_parent_folder_id="folder123",
        vercel_token="vtoken",
        openrouter_api_key="orkey",
    )

    assert creds.client_id == "greenleaf"
    assert creds.meta_app_id == "123"
    assert creds.meta_app_secret == "secret"
    assert creds.google_oauth_token == '{"token": "abc"}'
    assert creds.google_drive_parent_folder_id == "folder123"
    assert creds.vercel_token == "vtoken"


def test_client_credentials_from_dict():
    """ClientCredentials can be constructed from a dict via **kwargs."""
    data = {
        "client_id": "test",
        "display_name": "Test",
        "meta_app_id": "app123",
    }
    creds = ClientCredentials(**data)
    assert creds.client_id == "test"
    assert creds.meta_app_id == "app123"
    assert creds.meta_app_secret == ""  # default
