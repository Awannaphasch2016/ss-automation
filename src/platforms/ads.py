"""
Ad Platform Abstraction Layer

Common interface for managing ad campaigns across multiple platforms:
- Meta (Facebook/Instagram)
- Google Ads
- TikTok Ads
- LinkedIn Ads

Task: Multi-Platform abstraction (task-20260118-020, task-20260118-021, task-20260118-022)
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Protocol

logger = logging.getLogger(__name__)


# =============================================================================
# Common Interface
# =============================================================================

class AdPlatformType(Enum):
    """Supported ad platforms."""
    META = "meta"
    GOOGLE = "google"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"


@dataclass
class CampaignDeployment:
    """Result of campaign deployment."""
    platform: AdPlatformType
    campaign_id: str
    campaign_name: str
    status: str  # draft, active, paused, error
    preview_url: Optional[str] = None
    error: Optional[str] = None


@dataclass
class CampaignMetrics:
    """Ad campaign metrics."""
    platform: AdPlatformType
    campaign_id: str
    date: str
    spend: float
    impressions: int
    clicks: int
    conversions: int
    ctr: float = 0.0
    cpa: float = 0.0


class AdPlatform(Protocol):
    """Protocol for ad platform adapters."""

    def create_campaign(
        self,
        campaign_structure: dict,
        status: str = "PAUSED",
    ) -> CampaignDeployment:
        """
        Create campaign from structured JSON.

        Args:
            campaign_structure: Campaign structure JSON (from auto5)
            status: Initial status (PAUSED, ACTIVE)

        Returns:
            CampaignDeployment object
        """
        ...

    def update_campaign(
        self,
        campaign_id: str,
        updates: dict,
    ) -> CampaignDeployment:
        """Update existing campaign."""
        ...

    def get_campaign_status(self, campaign_id: str) -> dict:
        """Get campaign status."""
        ...

    def fetch_metrics(
        self,
        campaign_id: str,
        date_start: str,
        date_end: str,
    ) -> CampaignMetrics:
        """Fetch campaign metrics for date range."""
        ...

    def health_check(self) -> dict:
        """Check if adapter is configured and ready."""
        ...


# =============================================================================
# Meta Ads Adapter
# =============================================================================

class MetaAdsAdapter:
    """Adapter for Meta (Facebook/Instagram) Marketing API."""

    def __init__(self, access_token: str = None, account_id: str = None):
        self.access_token = access_token
        self.account_id = account_id
        self.api_version = "v18.0"
        self.base_url = f"https://graph.facebook.com/{self.api_version}"

    def health_check(self) -> dict:
        return {
            "platform": "meta",
            "configured": bool(self.access_token and self.account_id),
            "account_id": self.account_id[:10] + "..." if self.account_id else None,
            "api_version": self.api_version,
        }

    def create_campaign(
        self,
        campaign_structure: dict,
        status: str = "PAUSED",
    ) -> CampaignDeployment:
        """Create Meta campaign."""
        if not self.access_token or not self.account_id:
            logger.warning("Meta not configured - returning stub")
            return CampaignDeployment(
                platform=AdPlatformType.META,
                campaign_id="stub_campaign",
                campaign_name=campaign_structure.get("name", "Stub Campaign"),
                status="draft",
                error="META_NOT_CONFIGURED",
            )

        # TODO: Implement Meta Marketing API integration
        # 1. Parse campaign_structure
        # 2. Create campaign via API
        # 3. Create ad sets
        # 4. Create ads
        # 5. Return campaign ID

        logger.warning("Meta campaign creation not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.META,
            campaign_id="stub_123",
            campaign_name=campaign_structure.get("name", "Stub Campaign"),
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def update_campaign(self, campaign_id: str, updates: dict) -> CampaignDeployment:
        logger.warning("Meta campaign update not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.META,
            campaign_id=campaign_id,
            campaign_name="Updated Campaign",
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def get_campaign_status(self, campaign_id: str) -> dict:
        return {
            "campaign_id": campaign_id,
            "status": "PAUSED",
            "platform": "meta",
        }

    def fetch_metrics(
        self,
        campaign_id: str,
        date_start: str,
        date_end: str,
    ) -> CampaignMetrics:
        """Fetch Meta campaign metrics."""
        # This is implemented in wf09_daily_reporting.py
        # Return stub here
        return CampaignMetrics(
            platform=AdPlatformType.META,
            campaign_id=campaign_id,
            date=date_start,
            spend=0.0,
            impressions=0,
            clicks=0,
            conversions=0,
        )


# =============================================================================
# Google Ads Adapter
# =============================================================================

class GoogleAdsAdapter:
    """Adapter for Google Ads API."""

    def __init__(
        self,
        customer_id: str = None,
        developer_token: str = None,
        client_id: str = None,
        client_secret: str = None,
        refresh_token: str = None,
    ):
        self.customer_id = customer_id
        self.developer_token = developer_token
        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token

    def health_check(self) -> dict:
        return {
            "platform": "google",
            "configured": bool(
                self.customer_id
                and self.developer_token
                and self.client_id
                and self.client_secret
                and self.refresh_token
            ),
            "customer_id": self.customer_id,
        }

    def create_campaign(
        self,
        campaign_structure: dict,
        status: str = "PAUSED",
    ) -> CampaignDeployment:
        """Create Google Ads campaign."""
        if not self.customer_id:
            logger.warning("Google Ads not configured - returning stub")
            return CampaignDeployment(
                platform=AdPlatformType.GOOGLE,
                campaign_id="stub_campaign",
                campaign_name=campaign_structure.get("name", "Stub Campaign"),
                status="draft",
                error="GOOGLE_NOT_CONFIGURED",
            )

        # TODO: Implement Google Ads API integration
        # 1. Parse campaign_structure
        # 2. Create campaign via Google Ads API
        # 3. Create ad groups
        # 4. Create ads and keywords
        # 5. Return campaign ID

        logger.warning("Google Ads campaign creation not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.GOOGLE,
            campaign_id="stub_456",
            campaign_name=campaign_structure.get("name", "Stub Campaign"),
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def update_campaign(self, campaign_id: str, updates: dict) -> CampaignDeployment:
        logger.warning("Google campaign update not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.GOOGLE,
            campaign_id=campaign_id,
            campaign_name="Updated Campaign",
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def get_campaign_status(self, campaign_id: str) -> dict:
        return {
            "campaign_id": campaign_id,
            "status": "PAUSED",
            "platform": "google",
        }

    def fetch_metrics(
        self,
        campaign_id: str,
        date_start: str,
        date_end: str,
    ) -> CampaignMetrics:
        """Fetch Google Ads metrics."""
        return CampaignMetrics(
            platform=AdPlatformType.GOOGLE,
            campaign_id=campaign_id,
            date=date_start,
            spend=0.0,
            impressions=0,
            clicks=0,
            conversions=0,
        )


# =============================================================================
# TikTok Ads Adapter (NEW - task-20260118-021)
# =============================================================================

class TikTokAdsAdapter:
    """Adapter for TikTok Ads API."""

    def __init__(self, access_token: str = None, advertiser_id: str = None):
        self.access_token = access_token
        self.advertiser_id = advertiser_id
        self.base_url = "https://business-api.tiktok.com/open_api/v1.3"

    def health_check(self) -> dict:
        return {
            "platform": "tiktok",
            "configured": bool(self.access_token and self.advertiser_id),
            "advertiser_id": self.advertiser_id,
            "note": "TikTok Ads API integration - stub implementation",
        }

    def create_campaign(
        self,
        campaign_structure: dict,
        status: str = "PAUSED",
    ) -> CampaignDeployment:
        """Create TikTok campaign."""
        if not self.access_token or not self.advertiser_id:
            logger.warning("TikTok not configured - returning stub")
            return CampaignDeployment(
                platform=AdPlatformType.TIKTOK,
                campaign_id="stub_campaign",
                campaign_name=campaign_structure.get("name", "Stub Campaign"),
                status="draft",
                error="TIKTOK_NOT_CONFIGURED",
            )

        # TODO: Implement TikTok Ads API integration
        # TikTok API structure:
        # 1. Create campaign (POST /campaign/create/)
        # 2. Create ad group (POST /adgroup/create/)
        # 3. Upload video creative (POST /creative/video/upload/)
        # 4. Create ad (POST /ad/create/)
        # 5. Return campaign ID

        logger.warning("TikTok campaign creation not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.TIKTOK,
            campaign_id="stub_789",
            campaign_name=campaign_structure.get("name", "Stub Campaign"),
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def update_campaign(self, campaign_id: str, updates: dict) -> CampaignDeployment:
        logger.warning("TikTok campaign update not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.TIKTOK,
            campaign_id=campaign_id,
            campaign_name="Updated Campaign",
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def get_campaign_status(self, campaign_id: str) -> dict:
        return {
            "campaign_id": campaign_id,
            "status": "PAUSED",
            "platform": "tiktok",
        }

    def fetch_metrics(
        self,
        campaign_id: str,
        date_start: str,
        date_end: str,
    ) -> CampaignMetrics:
        """Fetch TikTok campaign metrics."""
        # This would use TikTok Ads Reporting API
        # GET /report/integrated/get/
        return CampaignMetrics(
            platform=AdPlatformType.TIKTOK,
            campaign_id=campaign_id,
            date=date_start,
            spend=0.0,
            impressions=0,
            clicks=0,
            conversions=0,
        )


# =============================================================================
# LinkedIn Ads Adapter (NEW - task-20260118-022)
# =============================================================================

class LinkedInAdsAdapter:
    """Adapter for LinkedIn Marketing API."""

    def __init__(self, access_token: str = None, account_id: str = None):
        self.access_token = access_token
        self.account_id = account_id
        self.base_url = "https://api.linkedin.com/v2"

    def health_check(self) -> dict:
        return {
            "platform": "linkedin",
            "configured": bool(self.access_token and self.account_id),
            "account_id": self.account_id,
            "note": "LinkedIn Marketing API integration - stub implementation",
        }

    def create_campaign(
        self,
        campaign_structure: dict,
        status: str = "PAUSED",
    ) -> CampaignDeployment:
        """Create LinkedIn campaign."""
        if not self.access_token or not self.account_id:
            logger.warning("LinkedIn not configured - returning stub")
            return CampaignDeployment(
                platform=AdPlatformType.LINKEDIN,
                campaign_id="stub_campaign",
                campaign_name=campaign_structure.get("name", "Stub Campaign"),
                status="draft",
                error="LINKEDIN_NOT_CONFIGURED",
            )

        # TODO: Implement LinkedIn Marketing API integration
        # LinkedIn API structure:
        # 1. Create campaign group (POST /adCampaignGroupsV2)
        # 2. Create campaign (POST /adCampaignsV2)
        # 3. Upload creative (POST /adCreativesV2)
        # 4. Link creative to campaign
        # 5. Return campaign ID

        logger.warning("LinkedIn campaign creation not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.LINKEDIN,
            campaign_id="stub_101",
            campaign_name=campaign_structure.get("name", "Stub Campaign"),
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def update_campaign(self, campaign_id: str, updates: dict) -> CampaignDeployment:
        logger.warning("LinkedIn campaign update not implemented")
        return CampaignDeployment(
            platform=AdPlatformType.LINKEDIN,
            campaign_id=campaign_id,
            campaign_name="Updated Campaign",
            status="draft",
            error="NOT_IMPLEMENTED",
        )

    def get_campaign_status(self, campaign_id: str) -> dict:
        return {
            "campaign_id": campaign_id,
            "status": "PAUSED",
            "platform": "linkedin",
        }

    def fetch_metrics(
        self,
        campaign_id: str,
        date_start: str,
        date_end: str,
    ) -> CampaignMetrics:
        """Fetch LinkedIn campaign metrics."""
        # This would use LinkedIn Analytics API
        # GET /adAnalytics
        return CampaignMetrics(
            platform=AdPlatformType.LINKEDIN,
            campaign_id=campaign_id,
            date=date_start,
            spend=0.0,
            impressions=0,
            clicks=0,
            conversions=0,
        )


# =============================================================================
# Factory Function
# =============================================================================

def get_ads_adapter(
    platform: AdPlatformType,
    config: dict = None,
) -> AdPlatform:
    """
    Get the appropriate ads platform adapter.

    Args:
        platform: Platform type
        config: Platform-specific configuration

    Returns:
        Platform adapter instance
    """
    config = config or {}

    adapters = {
        AdPlatformType.META: lambda: MetaAdsAdapter(
            access_token=config.get("access_token"),
            account_id=config.get("account_id"),
        ),
        AdPlatformType.GOOGLE: lambda: GoogleAdsAdapter(
            customer_id=config.get("customer_id"),
            developer_token=config.get("developer_token"),
            client_id=config.get("client_id"),
            client_secret=config.get("client_secret"),
            refresh_token=config.get("refresh_token"),
        ),
        AdPlatformType.TIKTOK: lambda: TikTokAdsAdapter(
            access_token=config.get("access_token"),
            advertiser_id=config.get("advertiser_id"),
        ),
        AdPlatformType.LINKEDIN: lambda: LinkedInAdsAdapter(
            access_token=config.get("access_token"),
            account_id=config.get("account_id"),
        ),
    }

    adapter_factory = adapters.get(platform)
    if not adapter_factory:
        raise ValueError(f"Unknown platform: {platform}")

    return adapter_factory()


def health_check_all_platforms() -> dict:
    """Check health of all ad platform adapters."""
    platforms = {}
    for platform_type in AdPlatformType:
        adapter = get_ads_adapter(platform_type)
        platforms[platform_type.value] = adapter.health_check()

    return {"ad_platforms": platforms}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    import json
    print(json.dumps(health_check_all_platforms(), indent=2))
