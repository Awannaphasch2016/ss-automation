"""
Tests for Secrets API endpoint.

Tests the Doppler integration layer that allows n8n to fetch secrets
from the Python logic layer (Two-Layer Architecture N13 + N17).
"""

import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.secrets import ALLOWED_SECRETS

TEST_API_KEY = "test-api-key-for-secrets-tests"


@pytest.fixture(autouse=True)
def _set_api_key():
    """Set TUNNEL_API_KEY for all tests in this module."""
    with patch.dict(os.environ, {"TUNNEL_API_KEY": TEST_API_KEY}):
        yield


@pytest.fixture
def client():
    """Create test client with auth headers."""
    return TestClient(app, headers={"X-API-Key": TEST_API_KEY})


class TestSecretsHealth:
    """Tests for /secrets/health endpoint."""

    def test_health_returns_status(self, client):
        """Health endpoint returns expected structure."""
        response = client.get("/secrets/health")
        assert response.status_code == 200

        data = response.json()
        assert "status" in data
        assert "doppler_configured" in data
        assert "available_secrets" in data
        assert data["status"] == "healthy"

    @patch.dict(os.environ, {"DOPPLER_PROJECT": "ss-automation"})
    def test_health_detects_doppler(self, client):
        """Health endpoint detects when running under Doppler."""
        response = client.get("/secrets/health")
        data = response.json()
        assert data["doppler_configured"] is True


class TestListSecrets:
    """Tests for GET /secrets/ endpoint."""

    def test_list_returns_allowed_secrets(self, client):
        """List endpoint returns allowed secret names."""
        response = client.get("/secrets/")
        assert response.status_code == 200

        data = response.json()
        assert "allowed_secrets" in data
        assert isinstance(data["allowed_secrets"], list)
        assert "N8N_API_KEY" in data["allowed_secrets"]

    def test_list_does_not_return_values(self, client):
        """List endpoint does not expose actual secret values."""
        response = client.get("/secrets/")
        data = response.json()

        # Should only have names, not values
        assert "value" not in str(data)
        assert "note" in data


class TestGetSecret:
    """Tests for GET /secrets/{name} endpoint."""

    @patch.dict(os.environ, {"N8N_API_KEY": "test-api-key-12345"})
    def test_get_whitelisted_secret(self, client):
        """Can fetch a whitelisted secret."""
        response = client.get("/secrets/N8N_API_KEY")
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "N8N_API_KEY"
        assert data["value"] == "test-api-key-12345"

    def test_get_non_whitelisted_secret_returns_403(self, client):
        """Attempting to fetch non-whitelisted secret returns 403."""
        response = client.get("/secrets/AWS_SECRET_KEY")
        assert response.status_code == 403

        data = response.json()
        assert "not in the allowed list" in data["detail"]

    def test_get_missing_secret_returns_404(self, client):
        """Fetching whitelisted but unset secret returns 404."""
        # N8N_API_KEY is whitelisted but not set in test environment
        # Preserve TUNNEL_API_KEY for auth middleware
        with patch.dict(os.environ, {"TUNNEL_API_KEY": TEST_API_KEY}, clear=True):
            # Need to import fresh to clear any cached values
            response = client.get("/secrets/N8N_API_KEY")

            # If the env var happens to be set in the test env, skip
            if response.status_code == 200:
                pytest.skip("N8N_API_KEY is set in test environment")

            assert response.status_code == 404
            data = response.json()
            assert "not configured" in data["detail"]

    @patch.dict(os.environ, {"VERCEL_TOKEN": "my-vercel-token"})
    def test_get_vercel_token(self, client):
        """Can fetch Vercel token (in whitelist)."""
        response = client.get("/secrets/VERCEL_TOKEN")
        assert response.status_code == 200
        assert response.json()["value"] == "my-vercel-token"


class TestSecurityBoundary:
    """Tests for security invariants."""

    def test_whitelist_is_frozen(self):
        """Whitelist cannot be modified at runtime."""
        assert isinstance(ALLOWED_SECRETS, frozenset)

    def test_common_dangerous_secrets_not_in_whitelist(self):
        """Common dangerous secrets should never be whitelisted."""
        dangerous = [
            "AWS_SECRET_ACCESS_KEY",
            "DOPPLER_TOKEN",
            "PRIVATE_KEY",
            "PASSWORD",
            "DATABASE_URL",
        ]
        for secret in dangerous:
            assert secret not in ALLOWED_SECRETS, f"{secret} should not be whitelisted"

    def test_whitelist_has_expected_secrets(self):
        """Whitelist contains expected secrets for n8n integration."""
        expected = ["N8N_API_KEY", "N8N_API_URL", "VERCEL_TOKEN"]
        for secret in expected:
            assert secret in ALLOWED_SECRETS, f"{secret} should be whitelisted"
