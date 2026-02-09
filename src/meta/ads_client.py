"""
Meta Ads API Client for Step 7

Fulfillment Pipeline Architecture:
- Called by pipeline_runner.py for end-to-end execution
- FastAPI endpoint /create-ads for individual step testing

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
        raise ValueError("Meta Ads credentials not configured")
"""

import logging
import os
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

# Default fallback image for Meta Ads when LLM-generated URLs are invalid
# Using a Wikipedia Commons image that is publicly accessible and not blocked by robots.txt
# IMPORTANT: URL must NOT contain special characters like parentheses as Meta API has issues with them
DEFAULT_AD_IMAGE_URL = "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Camponotus_flavomarginatus_ant.jpg/1200px-Camponotus_flavomarginatus_ant.jpg"

# Meta API age targeting limits
META_AGE_MIN = 13
META_AGE_MAX = 65

# Known invalid image URL patterns that should trigger fallback
INVALID_IMAGE_PATTERNS = [
    "placeholder.com",
    "example.com",
    "via.placeholder",
    "placehold.it",
    "dummyimage.com",
    "picsum.photos",  # Redirects and may be blocked
]


def validate_image_url(url: str) -> str:
    """
    Validate and potentially fix an image URL for Meta Ads.

    Returns the original URL if valid, or DEFAULT_AD_IMAGE_URL if invalid.
    """
    if not url:
        logger.info("No image URL provided, using default")
        return DEFAULT_AD_IMAGE_URL

    url_lower = url.lower()

    # Check for known invalid patterns
    for pattern in INVALID_IMAGE_PATTERNS:
        if pattern in url_lower:
            logger.warning(f"Invalid image URL pattern '{pattern}' detected, using default")
            return DEFAULT_AD_IMAGE_URL

    # Check for malformed URLs that LLMs generate (no proper domain)
    # e.g., "https://placeholder-commercial-landscaping.jpg"
    # This URL has no proper domain - the "domain" is just a filename
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if parsed.scheme in ('http', 'https'):
            domain = parsed.netloc.lower()
            path = parsed.path.lower()

            # If no domain
            if not domain:
                logger.warning(f"Malformed URL (no domain): {url}, using default")
                return DEFAULT_AD_IMAGE_URL

            # Check if domain looks like a filename (ends with image extension)
            # e.g., "placeholder-commercial-landscaping.jpg" as domain
            image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.bmp']
            for ext in image_extensions:
                if domain.endswith(ext):
                    logger.warning(f"Malformed URL (domain is a filename): {url}, using default")
                    return DEFAULT_AD_IMAGE_URL

            # Check if domain has "placeholder" in it
            if 'placeholder' in domain:
                logger.warning(f"Malformed URL (placeholder in domain): {url}, using default")
                return DEFAULT_AD_IMAGE_URL

            # If domain is just an extension
            if domain.startswith('.'):
                logger.warning(f"Malformed URL (invalid domain): {url}, using default")
                return DEFAULT_AD_IMAGE_URL
    except Exception as e:
        logger.warning(f"URL parsing failed for {url}: {e}, using default")

    return url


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
        else:
            # Clamp age values to Meta API limits
            if "age_min" in targeting:
                targeting["age_min"] = max(META_AGE_MIN, min(META_AGE_MAX, targeting["age_min"]))
            if "age_max" in targeting:
                targeting["age_max"] = max(META_AGE_MIN, min(META_AGE_MAX, targeting["age_max"]))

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
        campaign_data: dict,
        copy_package: Optional[dict] = None,
    ) -> dict:
        """
        Create a complete campaign bundle: Campaign → Ad Sets → Creatives → Ads.

        This is the main entry point for WF-07 Step 7.
        Step 4 provides ALL required fields - this method just executes.
        Creates ALL ad sets and ads from the copy package for proper A/B testing.

        Args:
            client_name: Client/business name
            landing_page_url: Landing page URL for ads
            campaign_data: Campaign structure from Step 4 (REQUIRED)
            copy_package: Copy package from Step 2 for ID resolution (optional)

        Returns:
            dict with all created IDs and Ads Manager URL
        """
        self._init_api()

        page_id = self.config.page_id
        if not page_id:
            raise ValueError("META_PAGE_ID required for creating ads")

        # Extract meta_ads structure (required)
        if not campaign_data:
            raise ValueError("campaign_data is required. Step 4 must provide complete campaign structure.")

        # If copy_package provided, resolve ID references to actual text
        if copy_package:
            from src.pipeline.copy_resolver import resolve_campaign_copy
            logger.info("Resolving copy IDs to actual text using copy_package from Step 2")
            campaign_data = resolve_campaign_copy(campaign_data, copy_package)

        meta_ads = campaign_data.get("meta_ads") or campaign_data.get("campaign_package", {}).get("meta_ads")
        if not meta_ads:
            raise ValueError("campaign_data.meta_ads is required. Check Step 4 output structure.")

        campaign_config = meta_ads.get("campaign", {})
        ad_sets_config = meta_ads.get("ad_sets", [])

        if not campaign_config.get("name"):
            raise ValueError("campaign.name is required from Step 4")
        if not ad_sets_config:
            raise ValueError("ad_sets is required from Step 4")

        # 1. Create Campaign with CBO (Campaign Budget Optimization)
        daily_budget_dollars = campaign_config.get("daily_budget", 50)
        campaign = self.create_campaign(
            name=campaign_config["name"],
            objective=campaign_config.get("objective", "OUTCOME_TRAFFIC"),
            daily_budget=int(daily_budget_dollars * 100),  # Convert $ to cents
            special_ad_categories=campaign_config.get("special_ad_categories", []),
        )
        campaign_id = campaign["campaign_id"]

        # 2. Create ALL Ad Sets from Step 4, with their ads (parent-child structure)
        created_adsets = []
        created_ads = []
        copy_variations_used = []

        for idx, adset_config in enumerate(ad_sets_config):
            if not adset_config.get("name"):
                logger.warning(f"Skipping ad_sets[{idx}]: missing name")
                continue

            # Build targeting from Step 4 config
            # Note: LLM generates city/region names but Meta API needs numeric keys
            # For now, we only use countries (which accept 2-letter codes)
            targeting_config = adset_config.get("targeting", {})
            geo_locations = targeting_config.get("geo_locations", {})

            # Sanitize geo_locations: only keep countries (cities/regions need numeric keys)
            sanitized_geo = {"countries": geo_locations.get("countries", ["US"])}

            age_min = max(META_AGE_MIN, min(META_AGE_MAX, targeting_config.get("age_min", 25)))
            age_max = max(META_AGE_MIN, min(META_AGE_MAX, targeting_config.get("age_max", 65)))

            targeting = {
                "geo_locations": sanitized_geo,
                "age_min": age_min,
                "age_max": age_max,
            }

            # Use billing_event, optimization_goal, bid_amount from Step 4
            adset = self.create_ad_set(
                campaign_id=campaign_id,
                name=adset_config["name"],
                daily_budget=None,  # Budget managed at campaign level (CBO)
                billing_event=adset_config.get("billing_event", "IMPRESSIONS"),
                optimization_goal=adset_config.get("optimization_goal", "LINK_CLICKS"),
                bid_amount=int(adset_config.get("bid_amount", 2.00) * 100),  # Convert $ to cents
                targeting=targeting,
            )

            adset_id = adset["adset_id"]
            created_adsets.append({
                "adset_id": adset_id,
                "name": adset_config["name"],
                "index": idx,
            })

            # 3. Create ads for this ad set (parent-child structure)
            ads_in_adset = adset_config.get("ads", [])
            for ad_idx, ad_config in enumerate(ads_in_adset):
                creative_config = ad_config.get("creative", {})

                # Step 4 should have resolved IDs to actual text
                headline = creative_config.get("headline")
                primary_text = creative_config.get("primary_text")

                # Check for unresolved ID references
                if creative_config.get("headline_id") and not headline:
                    logger.warning(
                        f"Skipping ad_sets[{idx}].ads[{ad_idx}]: headline_id='{creative_config.get('headline_id')}' "
                        "but no resolved headline text"
                    )
                    continue
                if creative_config.get("primary_text_id") and not primary_text:
                    logger.warning(
                        f"Skipping ad_sets[{idx}].ads[{ad_idx}]: primary_text_id='{creative_config.get('primary_text_id')}' "
                        "but no resolved primary_text"
                    )
                    continue

                # Require headline and primary_text
                if not headline or not primary_text:
                    logger.warning(f"Skipping ad_sets[{idx}].ads[{ad_idx}]: missing headline or primary_text")
                    continue

                # Validate image URL - use fallback if LLM generated a placeholder URL
                raw_image_url = creative_config.get("image_url")
                validated_image_url = validate_image_url(raw_image_url)
                if validated_image_url != raw_image_url:
                    logger.info(f"Replaced invalid image URL for ad_sets[{idx}].ads[{ad_idx}]")

                # Create creative for this ad
                creative_name = ad_config.get("name", f"{client_name} - Ad Set {idx + 1} Ad {ad_idx + 1}")
                creative = self.create_ad_creative(
                    name=f"{creative_name} Creative",
                    page_id=page_id,
                    headline=headline,
                    primary_text=primary_text,
                    link_url=landing_page_url,
                    image_url=validated_image_url,
                    call_to_action=creative_config.get("cta", "LEARN_MORE"),
                )
                creative_id = creative["creative_id"]

                # Create the ad in this ad set
                ad_name = ad_config.get("name", f"{client_name} - Ad Set {idx + 1} Ad {ad_idx + 1}")
                ad = self.create_ad(
                    adset_id=adset_id,
                    creative_id=creative_id,
                    name=ad_name,
                )

                created_ads.append({
                    "ad_id": ad["ad_id"],
                    "creative_id": creative_id,
                    "adset_id": adset_id,
                    "name": ad_name,
                })

                copy_variations_used.append({
                    "ad_name": ad_name,
                    "headline": headline[:50] + "..." if len(headline) > 50 else headline,
                    "primary_text": primary_text[:50] + "..." if len(primary_text) > 50 else primary_text,
                })

        if not created_ads:
            raise ValueError("No ads could be created. Check ads configuration and copy resolution.")

        # Build Ads Manager URL
        ads_manager_url = (
            f"https://business.facebook.com/adsmanager/manage/campaigns"
            f"?act={self.config.ad_account_id}&campaign_ids={campaign_id}"
        )

        logger.info(
            f"Created complete campaign bundle for {client_name}: "
            f"1 campaign, {len(created_adsets)} ad sets, {len(created_ads)} ads"
        )

        return {
            "success": True,
            "summary": {
                "campaigns": 1,
                "ad_sets": len(created_adsets),
                "ads": len(created_ads),
            },
            "ids": {
                "campaign_id": campaign_id,
                "adset_ids": [a["adset_id"] for a in created_adsets],
                "ad_ids": [a["ad_id"] for a in created_ads],
                "creative_ids": [a["creative_id"] for a in created_ads],
            },
            "details": {
                "campaign": {
                    "id": campaign_id,
                    "name": campaign_config["name"],
                },
                "ad_sets": created_adsets,
                "ads": created_ads,
            },
            "status": "PAUSED",
            "message": f"Created {len(created_ads)} ads in PAUSED state for review",
            "ads_manager_url": ads_manager_url,
            "ad_account_id": self.config.ad_account_id,
            "business_id": os.getenv("META_BUSINESS_ID", ""),
            "mode": "live",
            "copy_variations_used": copy_variations_used,
        }
