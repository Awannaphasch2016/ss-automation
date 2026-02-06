"""
Tests for Meta Ads API Client

Tests both mock mode (no credentials) and live mode (with credentials).
"""

import os
import pytest
from unittest.mock import MagicMock, patch

from src.meta.ads_client import MetaAdsClient, MetaAdsConfig


class TestMetaAdsConfig:
    """Tests for MetaAdsConfig."""

    def test_from_env_returns_none_when_missing(self):
        """Config returns None when required env vars are missing."""
        with patch.dict(os.environ, {}, clear=True):
            config = MetaAdsConfig.from_env()
            assert config is None

    def test_from_env_returns_none_when_partial(self):
        """Config returns None when only some env vars are set."""
        with patch.dict(os.environ, {"META_APP_ID": "123"}, clear=True):
            config = MetaAdsConfig.from_env()
            assert config is None

    def test_from_env_returns_config_when_complete(self):
        """Config returns valid object when all required vars are set."""
        env = {
            "META_APP_ID": "app123",
            "META_APP_SECRET": "secret456",
            "META_ACCESS_TOKEN": "token789",
            "META_AD_ACCOUNT_ID": "act123456",
        }
        with patch.dict(os.environ, env, clear=True):
            config = MetaAdsConfig.from_env()
            assert config is not None
            assert config.app_id == "app123"
            assert config.app_secret == "secret456"
            assert config.access_token == "token789"
            assert config.ad_account_id == "act123456"
            assert config.page_id is None  # Optional

    def test_from_env_includes_optional_page_id(self):
        """Config includes page_id when set."""
        env = {
            "META_APP_ID": "app123",
            "META_APP_SECRET": "secret456",
            "META_ACCESS_TOKEN": "token789",
            "META_AD_ACCOUNT_ID": "act123456",
            "META_PAGE_ID": "page789",
        }
        with patch.dict(os.environ, env, clear=True):
            config = MetaAdsConfig.from_env()
            assert config.page_id == "page789"


class TestMetaAdsClientMockMode:
    """Tests for MetaAdsClient in mock mode (no credentials)."""

    def test_is_configured_returns_false_without_credentials(self):
        """Client reports not configured when no credentials."""
        with patch.dict(os.environ, {}, clear=True):
            client = MetaAdsClient()
            assert client.is_configured() is False

    def test_is_configured_returns_true_with_credentials(self):
        """Client reports configured when credentials present."""
        env = {
            "META_APP_ID": "app123",
            "META_APP_SECRET": "secret456",
            "META_ACCESS_TOKEN": "token789",
            "META_AD_ACCOUNT_ID": "act123456",
        }
        with patch.dict(os.environ, env, clear=True):
            client = MetaAdsClient()
            assert client.is_configured() is True

    def test_init_api_raises_without_credentials(self):
        """_init_api raises ValueError when not configured."""
        with patch.dict(os.environ, {}, clear=True):
            client = MetaAdsClient()
            with pytest.raises(ValueError, match="credentials not configured"):
                client._init_api()


class TestMetaAdsClientLiveMode:
    """Tests for MetaAdsClient with mocked Facebook SDK."""

    @pytest.fixture
    def configured_client(self):
        """Create a client with mock credentials."""
        config = MetaAdsConfig(
            app_id="app123",
            app_secret="secret456",
            access_token="token789",
            ad_account_id="123456789",
            page_id="page987654",
        )
        return MetaAdsClient(config=config)

    @patch("facebook_business.api.FacebookAdsApi")
    def test_init_api_initializes_sdk(self, mock_api, configured_client):
        """_init_api initializes Facebook SDK with credentials."""
        configured_client._init_api()

        mock_api.init.assert_called_once_with(
            app_id="app123",
            app_secret="secret456",
            access_token="token789",
        )

    @patch("facebook_business.api.FacebookAdsApi")
    def test_init_api_only_runs_once(self, mock_api, configured_client):
        """_init_api only initializes SDK once."""
        configured_client._init_api()
        configured_client._init_api()
        configured_client._init_api()

        assert mock_api.init.call_count == 1

    @patch("facebook_business.api.FacebookAdsApi")
    @patch("facebook_business.adobjects.adaccount.AdAccount")
    def test_create_campaign(self, mock_account_class, mock_api, configured_client):
        """create_campaign creates a campaign via SDK."""
        # Setup mock
        mock_account = MagicMock()
        mock_account_class.return_value = mock_account
        mock_campaign = MagicMock()
        mock_campaign.get_id.return_value = "campaign123"
        mock_account.create_campaign.return_value = mock_campaign

        result = configured_client.create_campaign(
            name="Test Campaign",
            objective="OUTCOME_LEADS",
        )

        assert result["campaign_id"] == "campaign123"
        assert result["name"] == "Test Campaign"
        assert result["status"] == "PAUSED"
        mock_account.create_campaign.assert_called_once()

    @patch("facebook_business.api.FacebookAdsApi")
    @patch("facebook_business.adobjects.adaccount.AdAccount")
    def test_create_campaign_bundle(self, mock_account_class, mock_api, configured_client):
        """create_campaign_bundle creates full campaign structure."""
        # Setup mocks for all SDK calls
        mock_account = MagicMock()
        mock_account_class.return_value = mock_account

        mock_campaign = MagicMock()
        mock_campaign.get_id.return_value = "campaign123"
        mock_account.create_campaign.return_value = mock_campaign

        mock_adset = MagicMock()
        mock_adset.get_id.return_value = "adset456"
        mock_account.create_ad_set.return_value = mock_adset

        mock_creative = MagicMock()
        mock_creative.get_id.return_value = "creative789"
        mock_account.create_ad_creative.return_value = mock_creative

        mock_ad = MagicMock()
        mock_ad.get_id.return_value = "ad012"
        mock_account.create_ad.return_value = mock_ad

        # Provide required campaign_data with resolved copy (not IDs)
        campaign_data = {
            "meta_ads": {
                "campaign": {
                    "name": "Test Client - Lead Gen",
                    "objective": "OUTCOME_LEADS",
                    "daily_budget": 50,
                },
                "ad_sets": [{
                    "name": "Test Client - Primary Audience",
                    "billing_event": "IMPRESSIONS",
                    "optimization_goal": "LINK_CLICKS",
                    "bid_amount": 2.00,
                    "targeting": {"geo_locations": {"countries": ["US"]}, "age_min": 25, "age_max": 65},
                }],
                "ads": [{
                    "name": "Test Client - Primary Ad",
                    "creative": {
                        "headline": "Transform Your Business",
                        "primary_text": "Discover our proven approach.",
                        "cta": "LEARN_MORE",
                    },
                }],
            }
        }
        result = configured_client.create_campaign_bundle(
            client_name="Test Client",
            landing_page_url="https://test.vercel.app",
            campaign_data=campaign_data,
        )

        assert result["success"] is True
        # New structure with arrays
        assert result["summary"]["campaigns"] == 1
        assert result["summary"]["ad_sets"] == 1
        assert result["summary"]["ads"] == 1
        assert result["ids"]["campaign_id"] == "campaign123"
        assert result["ids"]["adset_ids"] == ["adset456"]
        assert result["ids"]["ad_ids"] == ["ad012"]
        assert result["ids"]["creative_ids"] == ["creative789"]
        assert result["status"] == "PAUSED"
        assert result["mode"] == "live"
        assert "ads_manager_url" in result

    @patch("facebook_business.api.FacebookAdsApi")
    @patch("facebook_business.adobjects.adaccount.AdAccount")
    def test_create_campaign_bundle_multiple_ads(self, mock_account_class, mock_api, configured_client):
        """create_campaign_bundle creates multiple ad sets and ads."""
        # Setup mocks for all SDK calls
        mock_account = MagicMock()
        mock_account_class.return_value = mock_account

        mock_campaign = MagicMock()
        mock_campaign.get_id.return_value = "campaign123"
        mock_account.create_campaign.return_value = mock_campaign

        # Multiple ad sets
        adset_ids = iter(["adset001", "adset002"])
        mock_adset = MagicMock()
        mock_adset.get_id.side_effect = lambda: next(adset_ids)
        mock_account.create_ad_set.return_value = mock_adset

        # Multiple creatives
        creative_ids = iter(["creative001", "creative002", "creative003"])
        mock_creative = MagicMock()
        mock_creative.get_id.side_effect = lambda: next(creative_ids)
        mock_account.create_ad_creative.return_value = mock_creative

        # Multiple ads
        ad_ids = iter(["ad001", "ad002", "ad003"])
        mock_ad = MagicMock()
        mock_ad.get_id.side_effect = lambda: next(ad_ids)
        mock_account.create_ad.return_value = mock_ad

        # Campaign data with multiple ad sets and ads
        campaign_data = {
            "meta_ads": {
                "campaign": {
                    "name": "Test Client - Multi Variant",
                    "objective": "OUTCOME_LEADS",
                    "daily_budget": 100,
                },
                "ad_sets": [
                    {
                        "name": "Test - Audience A (25-40)",
                        "billing_event": "IMPRESSIONS",
                        "optimization_goal": "LINK_CLICKS",
                        "bid_amount": 2.00,
                        "targeting": {"geo_locations": {"countries": ["US"]}, "age_min": 25, "age_max": 40},
                    },
                    {
                        "name": "Test - Audience B (40-65)",
                        "billing_event": "IMPRESSIONS",
                        "optimization_goal": "LINK_CLICKS",
                        "bid_amount": 2.50,
                        "targeting": {"geo_locations": {"countries": ["US"]}, "age_min": 40, "age_max": 65},
                    },
                ],
                "ads": [
                    {
                        "name": "Test - Ad Variant 1",
                        "creative": {
                            "headline": "Transform Your Business",
                            "primary_text": "Discover our proven approach.",
                            "cta": "LEARN_MORE",
                        },
                    },
                    {
                        "name": "Test - Ad Variant 2",
                        "creative": {
                            "headline": "Grow Your Revenue",
                            "primary_text": "Join thousands of happy customers.",
                            "cta": "GET_QUOTE",
                        },
                    },
                    {
                        "name": "Test - Ad Variant 3",
                        "creative": {
                            "headline": "Expert Solutions",
                            "primary_text": "Trusted by industry leaders.",
                            "cta": "SIGN_UP",
                        },
                    },
                ],
            }
        }
        result = configured_client.create_campaign_bundle(
            client_name="Test Client",
            landing_page_url="https://test.vercel.app",
            campaign_data=campaign_data,
        )

        assert result["success"] is True
        assert result["summary"]["campaigns"] == 1
        assert result["summary"]["ad_sets"] == 2
        assert result["summary"]["ads"] == 3
        assert result["ids"]["campaign_id"] == "campaign123"
        assert len(result["ids"]["adset_ids"]) == 2
        assert len(result["ids"]["ad_ids"]) == 3
        assert len(result["ids"]["creative_ids"]) == 3
        assert len(result["copy_variations_used"]) == 3

    @patch("facebook_business.api.FacebookAdsApi")
    def test_create_campaign_bundle_requires_page_id(self, mock_api):
        """create_campaign_bundle raises without page_id."""
        config = MetaAdsConfig(
            app_id="app123",
            app_secret="secret456",
            access_token="token789",
            ad_account_id="123456789",
            page_id=None,  # Missing page_id
        )
        client = MetaAdsClient(config=config)

        # Provide required campaign_data
        campaign_data = {
            "meta_ads": {
                "campaign": {"name": "Test - Campaign", "objective": "OUTCOME_TRAFFIC", "daily_budget": 50},
                "ad_sets": [{"name": "Test - Audience", "billing_event": "IMPRESSIONS", "optimization_goal": "LINK_CLICKS", "bid_amount": 2.00}],
                "ads": [{"name": "Test - Ad", "creative": {"headline": "Test", "primary_text": "Test text", "cta": "LEARN_MORE"}}],
            }
        }
        with pytest.raises(ValueError, match="META_PAGE_ID required"):
            client.create_campaign_bundle(
                client_name="Test",
                landing_page_url="https://test.com",
                campaign_data=campaign_data,
            )
