"""Tests for FastAPI dependency get_client_credentials."""

from unittest.mock import MagicMock, AsyncMock

import pytest

from src.multi_tenant.deps import get_client_credentials
from src.multi_tenant.models import ClientCredentials


@pytest.fixture
def mock_request():
    """Create a mock FastAPI Request."""
    request = AsyncMock()
    request.app = MagicMock()
    return request


@pytest.fixture
def mock_store():
    """Create a mock ClientStore."""
    store = MagicMock()
    store.get_credentials.return_value = ClientCredentials(
        client_id="greenleaf",
        display_name="Greenleaf Landscaping",
        meta_app_id="app123",
    )
    return store


@pytest.mark.asyncio
async def test_extracts_client_id_from_body(mock_request, mock_store):
    """get_client_credentials extracts client_id from POST body."""
    mock_request.json.return_value = {"client_id": "greenleaf", "other": "data"}
    mock_request.app.state.client_store = mock_store

    creds = await get_client_credentials(mock_request)

    assert creds.client_id == "greenleaf"
    mock_store.get_credentials.assert_called_once_with("greenleaf")


@pytest.mark.asyncio
async def test_missing_client_id_returns_400(mock_request, mock_store):
    """Missing client_id in body returns 400."""
    mock_request.json.return_value = {"other": "data"}
    mock_request.app.state.client_store = mock_store

    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_client_credentials(mock_request)

    assert exc_info.value.status_code == 400
    assert "client_id is required" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_unknown_client_returns_404(mock_request, mock_store):
    """Unknown client_id returns 404."""
    mock_request.json.return_value = {"client_id": "nonexistent"}
    mock_store.get_credentials.side_effect = ValueError("Client 'nonexistent' not found")
    mock_request.app.state.client_store = mock_store

    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_client_credentials(mock_request)

    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_no_client_store_returns_500(mock_request):
    """Missing ClientStore (not initialized) returns 500."""
    mock_request.json.return_value = {"client_id": "greenleaf"}
    mock_request.app.state.client_store = None

    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_client_credentials(mock_request)

    assert exc_info.value.status_code == 500
    assert "ClientStore not initialized" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_invalid_json_body_returns_400(mock_request, mock_store):
    """Invalid JSON body returns 400."""
    mock_request.json.side_effect = Exception("Invalid JSON")
    mock_request.app.state.client_store = mock_store

    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_client_credentials(mock_request)

    assert exc_info.value.status_code == 400
