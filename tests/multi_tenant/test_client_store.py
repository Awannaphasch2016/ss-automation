"""Tests for ClientStore credential fetching and caching."""

from unittest.mock import MagicMock, patch

import pytest

from src.multi_tenant.client_store import ClientStore, ENCRYPTED_COLUMNS, PLAIN_COLUMNS


@pytest.fixture
def mock_engine():
    """Create a mock SQLAlchemy engine."""
    return MagicMock()


@pytest.fixture
def store(mock_engine):
    """Create ClientStore with mock engine."""
    return ClientStore(engine=mock_engine, encryption_key="test-key-123")


def test_store_requires_encryption_key(mock_engine):
    """ClientStore raises ValueError if encryption_key is empty."""
    with pytest.raises(ValueError, match="CLIENT_SECRETS_ENCRYPTION_KEY is required"):
        ClientStore(engine=mock_engine, encryption_key="")


def test_get_credentials_returns_dataclass(store, mock_engine):
    """get_credentials returns ClientCredentials with decrypted values."""
    # Mock DB response
    mock_row = {
        "id": "greenleaf",
        "display_name": "Greenleaf Landscaping",
        "is_active": True,
        "default_service_type": "LEADGEN_FUNNEL",
        "meta_app_id": "app123",
        "meta_app_secret": "secret456",
        "meta_access_token": "token789",
        "meta_ad_account_id": "act_111",
        "meta_pixel_id": "",
        "meta_business_id": "biz222",
        "meta_page_id": "page333",
        "google_oauth_token": '{"token": "abc"}',
        "google_drive_parent_folder_id": "folder444",
        "google_ads_developer_token": "dev555",
        "google_ads_customer_id": "1234567890",
        "vercel_team_id": "team666",
        "vercel_token": "vtoken777",
        "openrouter_api_key": "orkey888",
    }

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = mock_row
    mock_conn.execute.return_value = mock_result
    mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
    mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

    creds = store.get_credentials("greenleaf")

    assert creds.client_id == "greenleaf"
    assert creds.display_name == "Greenleaf Landscaping"
    assert creds.meta_app_id == "app123"
    assert creds.meta_app_secret == "secret456"
    assert creds.google_oauth_token == '{"token": "abc"}'
    assert creds.vercel_token == "vtoken777"


def test_get_credentials_not_found(store, mock_engine):
    """get_credentials raises ValueError for unknown client."""
    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = None
    mock_conn.execute.return_value = mock_result
    mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
    mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

    with pytest.raises(ValueError, match="Client 'nonexistent' not found"):
        store.get_credentials("nonexistent")


def test_get_credentials_cache_hit(store, mock_engine):
    """Second call returns cached result (no DB hit)."""
    mock_row = {
        "id": "cached",
        "display_name": "Cached Client",
        "is_active": True,
        "default_service_type": "LEADGEN_FUNNEL",
        **{col: "" for col in ENCRYPTED_COLUMNS},
    }

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = mock_row
    mock_conn.execute.return_value = mock_result
    mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
    mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

    # First call: hits DB
    creds1 = store.get_credentials("cached")
    assert mock_engine.connect.call_count == 1

    # Second call: cache hit, no new DB call
    creds2 = store.get_credentials("cached")
    assert mock_engine.connect.call_count == 1
    assert creds1 is creds2


def test_invalidate_cache_single(store, mock_engine):
    """invalidate_cache(client_id) clears one entry."""
    mock_row = {
        "id": "test",
        "display_name": "Test",
        "is_active": True,
        "default_service_type": "LEADGEN_FUNNEL",
        **{col: "" for col in ENCRYPTED_COLUMNS},
    }

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = mock_row
    mock_conn.execute.return_value = mock_result
    mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
    mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

    store.get_credentials("test")
    assert mock_engine.connect.call_count == 1

    store.invalidate_cache("test")

    # Next call should hit DB again
    store.get_credentials("test")
    assert mock_engine.connect.call_count == 2


def test_invalidate_cache_all(store, mock_engine):
    """invalidate_cache(None) clears all entries."""
    mock_row = {
        "id": "a",
        "display_name": "A",
        "is_active": True,
        "default_service_type": "LEADGEN_FUNNEL",
        **{col: "" for col in ENCRYPTED_COLUMNS},
    }

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = mock_row
    mock_conn.execute.return_value = mock_result
    mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
    mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

    store.get_credentials("a")
    store.invalidate_cache()

    store.get_credentials("a")
    assert mock_engine.connect.call_count == 2


def test_null_columns_default_to_empty_string(store, mock_engine):
    """NULL values from DB become empty strings in ClientCredentials."""
    mock_row = {
        "id": "sparse",
        "display_name": "Sparse Client",
        "is_active": True,
        "default_service_type": None,
        **{col: None for col in ENCRYPTED_COLUMNS},
    }

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = mock_row
    mock_conn.execute.return_value = mock_result
    mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
    mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

    creds = store.get_credentials("sparse")
    assert creds.meta_app_id == ""
    assert creds.google_oauth_token == ""
    assert creds.default_service_type == "LEADGEN_FUNNEL"
