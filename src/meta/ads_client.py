"""
Meta Ads API Client for WF-07 Step 7

Two-Layer Architecture (N13):
- n8n orchestrates: triggers, routing, notifications
- Python handles logic: Meta API calls, campaign creation

Required Doppler Secrets:
- META_APP_ID
- META_APP_SECRET
- META_ACCESS_TOKEN
- META_AD_ACCOUNT_ID
- META_PAGE_ID (optional, for page-linked ads)

Usage:
    client = MetaAdsClient()
    if client.is_configured():
        result = client.create_campaign_bundle(campaign_data)
    else:
        # Fall back to mock mode
"""

import logging
import os
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class MetaAdsConfig:
    """Meta Ads API configuration from Doppler."""
    app_id: str
    app_secret: str
    access_token: str
    ad_account_id: str  # Numeric ID only, no 'act_' prefix
    page_id: Optional[str] = None

    @classmethod
    def from_env(cls) -> Optional["MetaAdsConfig"]:
        """Load config from environment (Doppler-injected)."""
        app_id = os.getenv("META_APP_ID")
        app_secret = os.getenv("META_APP_SECRET")
        access_token = os.getenv("META_ACCESS_TOKEN")
        ad_account_id = os.getenv("META_AD_ACCOUNT_ID")

        # All required fields must be present
        if not all([app_id, app_secret, access_token, ad_account_id]):
            return None

        # Normalize ad_account_id - remove 'act_' prefix if present
        # (Doppler may store as 'act_123' or '123')
        if ad_account_id.startswith("act_"):
            ad_account_id = ad_account_id[4:]

        return cls(
            app_id=app_id,
            app_secret=app_secret,
            access_token=access_token,
            ad_account_id=ad_account_id,
            page_id=os.getenv("META_PAGE_ID"),
        )


class MetaAdsClient:
    """
    Client for Meta Marketing API.

    Creates campaigns, ad sets, and ads in PAUSED state for review.
    Falls back to mock mode when credentials are not configured.
    """

    def __init__(self, config: Optional[MetaAdsConfig] = None):
        """Initialize client with config or load from environment."""
        self.config = config or MetaAdsConfig.from_env()
        self._api_initialized = False

    def is_configured(self) -> bool:
        """Check if Meta API credentials are available."""
        return self.config is not None

    def _init_api(self) -> None:
        """Initialize Facebook Ads API (lazy initialization)."""
        if self._api_initialized:
            return

        if not self.config:
            raise ValueError("Meta Ads credentials not configured")

        from facebook_business.api import FacebookAdsApi

        FacebookAdsApi.init(
            app_id=self.config.app_id,
            app_secret=self.config.app_secret,
            access_token=self.config.access_token,
        )
        self._api_initialized = True
        logger.info("Meta Ads API initialized")

    def create_campaign(
        self,
        name: str,
        objective: str = "OUTCOME_TRAFFIC",
        status: str = "PAUSED",
        special_ad_categories: Optional[list] = None,
        daily_budget: Optional[int] = None,
    ) -> dict:
        """
        Create a Meta Ads campaign.

        Args:
            name: Campaign name
            objective: Campaign objective (OUTCOME_TRAFFIC, OUTCOME_LEADS, etc.)
            status: Campaign status (PAUSED recommended for review)
            special_ad_categories: Special categories if applicable
            daily_budget: Daily budget in cents for CBO (Campaign Budget Optimization)

        Returns:
            dict with campaign_id and details
        """
        self._init_api()

        from facebook_business.adobjects.adaccount import AdAccount
        from facebook_business.adobjects.campaign import Campaign

        account = AdAccount(f"act_{self.config.ad_account_id}")

        params = {
            Campaign.Field.name: name,
            Campaign.Field.objective: objective,
            Campaign.Field.status: status,
            Campaign.Field.special_ad_categories: special_ad_categories or [],
        }

        # Use Campaign Budget Optimization (CBO) with daily budget
        if daily_budget:
            params[Campaign.Field.daily_budget] = daily_budget

        campaign = account.create_campaign(params=params)
        campaign_id = campaign.get_id()

        logger.info(f"Created campaign: {campaign_id} - {name}")

        return {
            "campaign_id": campaign_id,
            "name": name,
            "objective": objective,
            "status": status,
        }

    def create_ad_set(
        self,
        campaign_id: str,
        name: str,
        page_id: Optional[str] = None,
        daily_budget: Optional[int] = None,  # in cents, None = use CBO
        billing_event: str = "IMPRESSIONS",
        optimization_goal: str = "LINK_CLICKS",
        bid_amount: int = 200,  # $2.00 bid cap in cents (CPM)
        targeting: Optional[dict] = None,
        status: str = "PAUSED",
    ) -> dict:
        """
        Create an ad set within a campaign.

        Args:
            campaign_id: Parent campaign ID
            name: Ad set name
            page_id: Facebook Page ID (optional)
            daily_budget: Budget in cents (5000 = $50), None for CBO
            billing_event: How to bill (IMPRESSIONS is most common)
            optimization_goal: What to optimize for (LINK_CLICKS for traffic)
            bid_amount: Bid cap in cents (200 = $2.00 CPM)
            targeting: Targeting specification
            status: Ad set status

        Returns:
            dict with adset_id and details
        """
        self._init_api()

        from facebook_business.adobjects.adaccount import AdAccount
        from facebook_business.adobjects.adset import AdSet

        account = AdAccount(f"act_{self.config.ad_account_id}")

        # Default targeting if not provided
        if targeting is None:
            targeting = {
                "geo_locations": {"countries": ["US"]},
                "age_min": 25,
                "age_max": 65,
            }

        params = {
            AdSet.Field.name: name,
            AdSet.Field.campaign_id: campaign_id,
            AdSet.Field.billing_event: billing_event,
            AdSet.Field.optimization_goal: optimization_goal,
            AdSet.Field.targeting: targeting,
            AdSet.Field.status: status,
            AdSet.Field.bid_amount: bid_amount,
        }

        # Only set daily_budget if not using CBO (Campaign Budget Optimization)
        if daily_budget is not None:
            params[AdSet.Field.daily_budget] = daily_budget

        adset = account.create_ad_set(params=params)
        adset_id = adset.get_id()

        logger.info(f"Created ad set: {adset_id} - {name}")

        return {
            "adset_id": adset_id,
            "campaign_id": campaign_id,
            "name": name,
            "status": status,
        }

    def create_ad_creative(
        self,
        name: str,
        page_id: str,
        headline: str,
        primary_text: str,
        link_url: str,
        image_url: Optional[str] = None,
        call_to_action: str = "LEARN_MORE",
    ) -> dict:
        """
        Create an ad creative.

        Args:
            name: Creative name
            page_id: Facebook Page ID
            headline: Ad headline
            primary_text: Primary text (body)
            link_url: Destination URL
            image_url: Image URL (optional, uses default if not provided)
            call_to_action: CTA button type

        Returns:
            dict with creative_id and details
        """
        self._init_api()

        from facebook_business.adobjects.adaccount import AdAccount
        from facebook_business.adobjects.adcreative import AdCreative

        account = AdAccount(f"act_{self.config.ad_account_id}")

        # Build link_data for the creative
        link_data = {
            "link": link_url,
            "message": primary_text,
            "name": headline,
            "call_to_action": {"type": call_to_action},
        }

        # Add image if provided
        if image_url:
            link_data["picture"] = image_url

        params = {
            AdCreative.Field.name: name,
            AdCreative.Field.object_story_spec: {
                "page_id": page_id,
                "link_data": link_data,
            },
        }

        creative = account.create_ad_creative(params=params)
        creative_id = creative.get_id()

        logger.info(f"Created ad creative: {creative_id} - {name}")

        return {
            "creative_id": creative_id,
            "name": name,
            "headline": headline,
        }

    def create_ad(
        self,
        adset_id: str,
        creative_id: str,
        name: str,
        status: str = "PAUSED",
    ) -> dict:
        """
        Create an ad linking an ad set to a creative.

        Args:
            adset_id: Parent ad set ID
            creative_id: Creative to use
            name: Ad name
            status: Ad status

        Returns:
            dict with ad_id and details
        """
        self._init_api()

        from facebook_business.adobjects.adaccount import AdAccount
        from facebook_business.adobjects.ad import Ad

        account = AdAccount(f"act_{self.config.ad_account_id}")

        params = {
            Ad.Field.name: name,
            Ad.Field.adset_id: adset_id,
            Ad.Field.creative: {"creative_id": creative_id},
            Ad.Field.status: status,
        }

        ad = account.create_ad(params=params)
        ad_id = ad.get_id()

        logger.info(f"Created ad: {ad_id} - {name}")

        return {
            "ad_id": ad_id,
            "adset_id": adset_id,
            "creative_id": creative_id,
            "name": name,
            "status": status,
        }

    def create_campaign_bundle(
        self,
        client_name: str,
        landing_page_url: str,
        campaign_data: Optional[dict] = None,
    ) -> dict:
        """
        Create a complete campaign bundle: Campaign → Ad Set → Creative → Ad.

        This is the main entry point for WF-07 Step 7.

        Args:
            client_name: Client/business name
            landing_page_url: Landing page URL for ads
            campaign_data: Optional campaign structure from Step 4

        Returns:
            dict with all created IDs and Ads Manager URL
        """
        self._init_api()

        page_id = self.config.page_id
        if not page_id:
            raise ValueError("META_PAGE_ID required for creating ads")

        # Extract data from campaign_data or use defaults
        meta_config = campaign_data.get("meta_ads", {}) if campaign_data else {}
        campaign_config = meta_config.get("campaign", {})
        ad_sets_config = meta_config.get("ad_sets", [{}])
        ads_config = meta_config.get("ads", [{}])

        # 1. Create Campaign with CBO (Campaign Budget Optimization)
        campaign_name = campaign_config.get("name", f"{client_name} - Traffic Campaign")
        daily_budget_dollars = campaign_config.get("daily_budget", 50)
        campaign = self.create_campaign(
            name=campaign_name,
            objective=campaign_config.get("objective", "OUTCOME_TRAFFIC"),
            daily_budget=daily_budget_dollars * 100,  # Convert $ to cents
        )
        campaign_id = campaign["campaign_id"]

        # 2. Create Ad Set
        adset_config = ad_sets_config[0] if ad_sets_config else {}
        adset_name = adset_config.get("name", f"{client_name} - Primary Audience")

        # Build targeting from config
        targeting_config = adset_config.get("targeting", {})
        targeting = {
            "geo_locations": {"countries": ["US"]},
            "age_min": targeting_config.get("age_min", 25),
            "age_max": targeting_config.get("age_max", 65),
        }

        # Note: With CBO, budget is at campaign level, not ad set level
        adset = self.create_ad_set(
            campaign_id=campaign_id,
            name=adset_name,
            daily_budget=None,  # Budget managed at campaign level (CBO)
            targeting=targeting,
        )
        adset_id = adset["adset_id"]

        # 3. Create Ad Creative
        ad_config = ads_config[0] if ads_config else {}
        creative_config = ad_config.get("creative", {})

        creative = self.create_ad_creative(
            name=f"{client_name} - Primary Creative",
            page_id=page_id,
            headline=creative_config.get("headline", f"Discover {client_name}"),
            primary_text=creative_config.get("primary_text", f"Learn more about {client_name}"),
            link_url=landing_page_url,
            call_to_action=creative_config.get("cta", "LEARN_MORE"),
        )
        creative_id = creative["creative_id"]

        # 4. Create Ad
        ad_name = ad_config.get("name", f"{client_name} - Primary Ad")
        ad = self.create_ad(
            adset_id=adset_id,
            creative_id=creative_id,
            name=ad_name,
        )
        ad_id = ad["ad_id"]

        # Build Ads Manager URL
        ads_manager_url = (
            f"https://business.facebook.com/adsmanager/manage/campaigns"
            f"?act={self.config.ad_account_id}&campaign_ids={campaign_id}"
        )

        logger.info(f"Created complete campaign bundle for {client_name}")

        return {
            "success": True,
            "ids": {
                "campaign_id": campaign_id,
                "adset_id": adset_id,
                "creative_id": creative_id,
                "ad_id": ad_id,
            },
            "status": "PAUSED",
            "message": "Ads created in PAUSED state for review",
            "ads_manager_url": ads_manager_url,
            "mode": "live",
        }
