"""
Google Ads API Client for Step 8

Fulfillment Pipeline Architecture:
- Called by pipeline_runner.py for end-to-end execution
- Creates Google Search campaigns with RSA ads, keywords, and extensions

Auth Strategy:
- Reuses GOOGLE_OAUTH_TOKEN from Doppler (shared with Drive/Sheets)
- Extracts client_id, client_secret, refresh_token from the JSON token
- Only 2 additional Doppler secrets: GOOGLE_ADS_DEVELOPER_TOKEN, GOOGLE_ADS_CUSTOMER_ID

Required Doppler Secrets:
- GOOGLE_OAUTH_TOKEN (existing - contains client_id, client_secret, refresh_token)
- GOOGLE_ADS_DEVELOPER_TOKEN
- GOOGLE_ADS_CUSTOMER_ID

Usage:
    client = GoogleAdsClient()
    if client.is_configured():
        result = client.create_campaign_bundle(
            client_name="Greenleaf Landscaping",
            landing_page_url="https://ss-greenleaf.vercel.app",
            google_campaigns=resolved_campaigns,
            google_copy=strategy_package.get("ad_copy_google"),
        )
    else:
        raise ValueError("Google Ads credentials not configured")
"""

import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

# Google Ads RSA limits
RSA_MIN_HEADLINES = 3
RSA_MAX_HEADLINES = 15
RSA_MIN_DESCRIPTIONS = 2
RSA_MAX_DESCRIPTIONS = 4
HEADLINE_MAX_CHARS = 30
DESCRIPTION_MAX_CHARS = 90


@dataclass
class GoogleAdsConfig:
    """Google Ads API configuration from Doppler."""

    developer_token: str
    customer_id: str  # 10-digit, no dashes
    client_id: str
    client_secret: str
    refresh_token: str
    login_customer_id: Optional[str] = None  # MCC account ID if using manager account

    @classmethod
    def from_env(cls) -> Optional["GoogleAdsConfig"]:
        """
        Load config from environment (Doppler-injected).

        Parses GOOGLE_OAUTH_TOKEN JSON to extract client_id, client_secret,
        and refresh_token. Reads developer_token and customer_id separately.

        Returns:
            GoogleAdsConfig or None if any required field is missing.
        """
        developer_token = os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN")
        customer_id = os.getenv("GOOGLE_ADS_CUSTOMER_ID")
        oauth_token_raw = os.getenv("GOOGLE_OAUTH_TOKEN")

        if not all([developer_token, customer_id, oauth_token_raw]):
            return None

        # Parse OAuth token JSON
        try:
            oauth_token = json.loads(oauth_token_raw)
        except (json.JSONDecodeError, TypeError):
            logger.error("GOOGLE_OAUTH_TOKEN is not valid JSON")
            return None

        client_id = oauth_token.get("client_id")
        client_secret = oauth_token.get("client_secret")
        refresh_token = oauth_token.get("refresh_token")

        if not all([client_id, client_secret, refresh_token]):
            logger.error("GOOGLE_OAUTH_TOKEN missing client_id, client_secret, or refresh_token")
            return None

        # Normalize customer_id - remove dashes if present
        customer_id = customer_id.replace("-", "")

        return cls(
            developer_token=developer_token,
            customer_id=customer_id,
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=refresh_token,
            login_customer_id=os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID"),
        )


class GoogleAdsClient:
    """
    Client for Google Ads API.

    Creates Search campaigns with RSAs, keywords, and extensions in PAUSED state.
    Uses the google-ads Python SDK for all API interactions.
    """

    def __init__(self, config: Optional[GoogleAdsConfig] = None):
        """Initialize client with config or load from environment."""
        self.config = config or GoogleAdsConfig.from_env()
        self._client = None

    def is_configured(self) -> bool:
        """Check if Google Ads credentials are available."""
        return self.config is not None

    def _init_client(self):
        """Initialize Google Ads API client (lazy initialization)."""
        if self._client is not None:
            return

        if not self.config:
            raise ValueError("Google Ads credentials not configured")

        from google.ads.googleads.client import GoogleAdsClient as GAdsClient

        config_dict = {
            "developer_token": self.config.developer_token,
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "refresh_token": self.config.refresh_token,
            "use_proto_plus": True,
        }
        if self.config.login_customer_id:
            config_dict["login_customer_id"] = self.config.login_customer_id

        self._client = GAdsClient.load_from_dict(config_dict)
        logger.info("Google Ads API client initialized")

    def _create_campaign_budget(
        self,
        name: str,
        daily_budget_dollars: int,
    ) -> str:
        """
        Create a campaign budget resource.

        Args:
            name: Budget name
            daily_budget_dollars: Daily budget in whole dollars

        Returns:
            Campaign budget resource name
        """
        self._init_client()

        campaign_budget_service = self._client.get_service("CampaignBudgetService")
        campaign_budget_operation = self._client.get_type("CampaignBudgetOperation")

        budget = campaign_budget_operation.create
        budget.name = name
        budget.amount_micros = daily_budget_dollars * 1_000_000
        budget.delivery_method = self._client.enums.BudgetDeliveryMethodEnum.STANDARD

        response = campaign_budget_service.mutate_campaign_budgets(
            customer_id=self.config.customer_id,
            operations=[campaign_budget_operation],
        )

        budget_resource = response.results[0].resource_name
        logger.info(f"Created campaign budget: {budget_resource} (${daily_budget_dollars}/day)")
        return budget_resource

    def _create_campaign(
        self,
        name: str,
        budget_resource: str,
        bidding_strategy: str = "maximize_conversions",
        bidding_target: Optional[str] = None,
    ) -> str:
        """
        Create a Search campaign in PAUSED state.

        Args:
            name: Campaign name
            budget_resource: Campaign budget resource name
            bidding_strategy: One of "target_cpa", "maximize_conversions", "maximize_clicks"
            bidding_target: Target value (e.g., "$45") for target_cpa

        Returns:
            Campaign resource name
        """
        self._init_client()

        campaign_service = self._client.get_service("CampaignService")
        campaign_operation = self._client.get_type("CampaignOperation")

        campaign = campaign_operation.create
        campaign.name = name
        campaign.campaign_budget = budget_resource
        campaign.status = self._client.enums.CampaignStatusEnum.PAUSED
        campaign.advertising_channel_type = self._client.enums.AdvertisingChannelTypeEnum.SEARCH

        # Set bidding strategy
        if bidding_strategy == "target_cpa" and bidding_target:
            target_micros = _parse_dollar_amount(bidding_target)
            campaign.target_cpa.target_cpa_micros = target_micros
        elif bidding_strategy == "maximize_clicks":
            campaign.maximize_clicks.cpc_bid_ceiling_micros = 0  # No ceiling
        else:
            # Default: maximize_conversions
            campaign.maximize_conversions.target_cpa_micros = 0  # No target

        # Network settings
        campaign.network_settings.target_google_search = True
        campaign.network_settings.target_search_network = True

        response = campaign_service.mutate_campaigns(
            customer_id=self.config.customer_id,
            operations=[campaign_operation],
        )

        campaign_resource = response.results[0].resource_name
        logger.info(f"Created campaign: {campaign_resource} - {name} (PAUSED)")
        return campaign_resource

    def _create_ad_group(
        self,
        name: str,
        campaign_resource: str,
    ) -> str:
        """
        Create an ad group within a campaign.

        Args:
            name: Ad group name
            campaign_resource: Parent campaign resource name

        Returns:
            Ad group resource name
        """
        self._init_client()

        ad_group_service = self._client.get_service("AdGroupService")
        ad_group_operation = self._client.get_type("AdGroupOperation")

        ad_group = ad_group_operation.create
        ad_group.name = name
        ad_group.campaign = campaign_resource
        ad_group.status = self._client.enums.AdGroupStatusEnum.PAUSED
        ad_group.type_ = self._client.enums.AdGroupTypeEnum.SEARCH_STANDARD

        response = ad_group_service.mutate_ad_groups(
            customer_id=self.config.customer_id,
            operations=[ad_group_operation],
        )

        ad_group_resource = response.results[0].resource_name
        logger.info(f"Created ad group: {ad_group_resource} - {name}")
        return ad_group_resource

    def _create_keywords(
        self,
        ad_group_resource: str,
        keywords: list[dict],
    ) -> list[str]:
        """
        Create keywords in batch for an ad group.

        Args:
            ad_group_resource: Parent ad group resource name
            keywords: List of {"keyword": str, "match_type": str} dicts

        Returns:
            List of keyword criterion resource names
        """
        self._init_client()

        if not keywords:
            return []

        match_type_map = {
            "exact": self._client.enums.KeywordMatchTypeEnum.EXACT,
            "phrase": self._client.enums.KeywordMatchTypeEnum.PHRASE,
            "broad": self._client.enums.KeywordMatchTypeEnum.BROAD,
        }

        ad_group_criterion_service = self._client.get_service("AdGroupCriterionService")
        operations = []

        for kw in keywords:
            operation = self._client.get_type("AdGroupCriterionOperation")
            criterion = operation.create
            criterion.ad_group = ad_group_resource
            criterion.status = self._client.enums.AdGroupCriterionStatusEnum.ENABLED
            criterion.keyword.text = kw["keyword"]
            criterion.keyword.match_type = match_type_map.get(
                kw.get("match_type", "phrase").lower(),
                self._client.enums.KeywordMatchTypeEnum.PHRASE,
            )
            operations.append(operation)

        response = ad_group_criterion_service.mutate_ad_group_criteria(
            customer_id=self.config.customer_id,
            operations=operations,
        )

        resources = [r.resource_name for r in response.results]
        logger.info(f"Created {len(resources)} keywords for {ad_group_resource}")
        return resources

    def _create_responsive_search_ad(
        self,
        ad_group_resource: str,
        headlines: list[str],
        descriptions: list[str],
        final_url: str,
    ) -> str:
        """
        Create a Responsive Search Ad (RSA).

        Args:
            ad_group_resource: Parent ad group resource name
            headlines: List of headline texts (3-15, max 30 chars each)
            descriptions: List of description texts (2-4, max 90 chars each)
            final_url: Landing page URL

        Returns:
            Ad resource name
        """
        self._init_client()

        # Enforce RSA limits
        headlines = headlines[:RSA_MAX_HEADLINES]
        if len(headlines) < RSA_MIN_HEADLINES:
            raise ValueError(f"RSA requires at least {RSA_MIN_HEADLINES} headlines, got {len(headlines)}")

        descriptions = descriptions[:RSA_MAX_DESCRIPTIONS]
        if len(descriptions) < RSA_MIN_DESCRIPTIONS:
            raise ValueError(f"RSA requires at least {RSA_MIN_DESCRIPTIONS} descriptions, got {len(descriptions)}")

        ad_group_ad_service = self._client.get_service("AdGroupAdService")
        ad_group_ad_operation = self._client.get_type("AdGroupAdOperation")

        ad_group_ad = ad_group_ad_operation.create
        ad_group_ad.ad_group = ad_group_resource
        ad_group_ad.status = self._client.enums.AdGroupAdStatusEnum.PAUSED

        ad = ad_group_ad.ad
        ad.final_urls.append(final_url)

        # Add headlines
        for text in headlines:
            text = text[:HEADLINE_MAX_CHARS]  # Truncate if needed
            headline_asset = self._client.get_type("AdTextAsset")
            headline_asset.text = text
            ad.responsive_search_ad.headlines.append(headline_asset)

        # Add descriptions
        for text in descriptions:
            text = text[:DESCRIPTION_MAX_CHARS]  # Truncate if needed
            description_asset = self._client.get_type("AdTextAsset")
            description_asset.text = text
            ad.responsive_search_ad.descriptions.append(description_asset)

        response = ad_group_ad_service.mutate_ad_group_ads(
            customer_id=self.config.customer_id,
            operations=[ad_group_ad_operation],
        )

        ad_resource = response.results[0].resource_name
        logger.info(f"Created RSA: {ad_resource} ({len(headlines)} headlines, {len(descriptions)} descriptions)")
        return ad_resource

    def _create_sitelink_assets(
        self,
        sitelinks: list[dict],
        final_url: str,
    ) -> list[str]:
        """
        Create sitelink assets.

        Args:
            sitelinks: List of {"title": str, "description": str} dicts
            final_url: Default URL for sitelinks

        Returns:
            List of asset resource names
        """
        self._init_client()

        if not sitelinks:
            return []

        asset_service = self._client.get_service("AssetService")
        operations = []

        for sl in sitelinks:
            operation = self._client.get_type("AssetOperation")
            asset = operation.create
            asset.name = sl.get("title", "Sitelink")
            asset.sitelink_asset.link_text = sl["title"][:25]  # Sitelink title max 25 chars
            if sl.get("description"):
                asset.sitelink_asset.description1 = sl["description"][:35]  # Max 35 chars
            asset.sitelink_asset.final_urls.append(final_url)
            operations.append(operation)

        response = asset_service.mutate_assets(
            customer_id=self.config.customer_id,
            operations=operations,
        )

        resources = [r.resource_name for r in response.results]
        logger.info(f"Created {len(resources)} sitelink assets")
        return resources

    def _create_callout_assets(
        self,
        callouts: list[str],
    ) -> list[str]:
        """
        Create callout assets.

        Args:
            callouts: List of callout text strings

        Returns:
            List of asset resource names
        """
        self._init_client()

        if not callouts:
            return []

        asset_service = self._client.get_service("AssetService")
        operations = []

        for text in callouts:
            operation = self._client.get_type("AssetOperation")
            asset = operation.create
            asset.name = text[:25]
            asset.callout_asset.callout_text = text[:25]  # Callout max 25 chars
            operations.append(operation)

        response = asset_service.mutate_assets(
            customer_id=self.config.customer_id,
            operations=operations,
        )

        resources = [r.resource_name for r in response.results]
        logger.info(f"Created {len(resources)} callout assets")
        return resources

    def _create_structured_snippet_assets(
        self,
        header: str,
        values: list[str],
    ) -> list[str]:
        """
        Create structured snippet assets.

        Args:
            header: Snippet header (e.g., "Services")
            values: List of snippet values

        Returns:
            List of asset resource names
        """
        self._init_client()

        if not header or not values:
            return []

        asset_service = self._client.get_service("AssetService")
        operation = self._client.get_type("AssetOperation")

        asset = operation.create
        asset.name = f"Structured Snippet: {header}"
        asset.structured_snippet_asset.header = header
        for val in values:
            asset.structured_snippet_asset.values.append(val[:25])  # Max 25 chars per value

        response = asset_service.mutate_assets(
            customer_id=self.config.customer_id,
            operations=[operation],
        )

        resources = [r.resource_name for r in response.results]
        logger.info(f"Created structured snippet asset: {header} ({len(values)} values)")
        return resources

    def _link_assets_to_campaign(
        self,
        campaign_resource: str,
        asset_resources: list[str],
        asset_type: str,
    ) -> list[str]:
        """
        Link assets to a campaign via CampaignAsset.

        Args:
            campaign_resource: Campaign resource name
            asset_resources: List of asset resource names
            asset_type: One of "SITELINK", "CALLOUT", "STRUCTURED_SNIPPET"

        Returns:
            List of CampaignAsset resource names
        """
        self._init_client()

        if not asset_resources:
            return []

        field_type_map = {
            "SITELINK": self._client.enums.AssetFieldTypeEnum.SITELINK,
            "CALLOUT": self._client.enums.AssetFieldTypeEnum.CALLOUT,
            "STRUCTURED_SNIPPET": self._client.enums.AssetFieldTypeEnum.STRUCTURED_SNIPPET,
        }

        field_type = field_type_map.get(asset_type)
        if not field_type:
            logger.warning(f"Unknown asset type: {asset_type}")
            return []

        campaign_asset_service = self._client.get_service("CampaignAssetService")
        operations = []

        for asset_resource in asset_resources:
            operation = self._client.get_type("CampaignAssetOperation")
            campaign_asset = operation.create
            campaign_asset.campaign = campaign_resource
            campaign_asset.asset = asset_resource
            campaign_asset.field_type = field_type
            operations.append(operation)

        response = campaign_asset_service.mutate_campaign_assets(
            customer_id=self.config.customer_id,
            operations=operations,
        )

        resources = [r.resource_name for r in response.results]
        logger.info(f"Linked {len(resources)} {asset_type} assets to campaign")
        return resources

    def create_campaign_bundle(
        self,
        client_name: str,
        landing_page_url: str,
        google_campaigns: dict,
        google_copy: Optional[dict] = None,
    ) -> dict:
        """
        Create a complete Google Ads campaign bundle.

        Orchestrates: Budget -> Campaign -> Ad Groups -> Keywords -> RSAs -> Extensions.
        All entities created in PAUSED state for review.

        This is the main entry point for pipeline Step 8.

        Args:
            client_name: Client/business name
            landing_page_url: Landing page URL for ads
            google_campaigns: Resolved campaign structure from Step 4 + copy resolution
            google_copy: Google ad copy from strategy (for extensions)

        Returns:
            dict with all created IDs and Google Ads URL

        Raises:
            ValueError: If required data is missing
            google.ads.googleads.errors.GoogleAdsException: On API errors
        """
        self._init_client()

        if not google_campaigns:
            raise ValueError("google_campaigns is required")

        campaigns_list = google_campaigns.get("campaigns", [])
        if not campaigns_list:
            raise ValueError("google_campaigns.campaigns is empty")

        all_campaign_resources = []
        all_ad_group_resources = []
        all_keyword_resources = []
        all_ad_resources = []
        total_keywords = 0

        try:
            for c_idx, campaign_config in enumerate(campaigns_list):
                campaign_name = campaign_config.get("name", f"{client_name} - Search {c_idx + 1}")
                daily_budget = campaign_config.get("budget", 50)
                bidding = campaign_config.get("bidding", {})

                # 1. Create budget
                budget_resource = self._create_campaign_budget(
                    name=f"{campaign_name} Budget",
                    daily_budget_dollars=daily_budget,
                )

                # 2. Create campaign
                campaign_resource = self._create_campaign(
                    name=campaign_name,
                    budget_resource=budget_resource,
                    bidding_strategy=bidding.get("strategy", "maximize_conversions"),
                    bidding_target=bidding.get("target"),
                )
                all_campaign_resources.append(campaign_resource)

                # 3. Create ad groups with keywords and RSAs
                ad_groups = campaign_config.get("ad_groups", [])
                for ag_idx, ag_config in enumerate(ad_groups):
                    ag_name = ag_config.get("name", f"Ad Group {ag_idx + 1}")

                    # Create ad group
                    ad_group_resource = self._create_ad_group(
                        name=ag_name,
                        campaign_resource=campaign_resource,
                    )
                    all_ad_group_resources.append(ad_group_resource)

                    # Create keywords
                    keywords = ag_config.get("keywords", [])
                    if keywords:
                        kw_resources = self._create_keywords(
                            ad_group_resource=ad_group_resource,
                            keywords=keywords,
                        )
                        all_keyword_resources.extend(kw_resources)
                        total_keywords += len(kw_resources)

                    # Create RSA ads
                    ads = ag_config.get("ads", [])
                    for ad_config in ads:
                        headlines = ad_config.get("headlines", [])
                        descriptions = ad_config.get("descriptions", [])

                        # Skip if headlines/descriptions are still IDs (not resolved)
                        if headlines and isinstance(headlines[0], str) and headlines[0].startswith(("h_", "H_")):
                            logger.warning(f"Skipping ad in {ag_name}: headlines still contain unresolved IDs")
                            continue

                        if not headlines or not descriptions:
                            logger.warning(f"Skipping ad in {ag_name}: missing headlines or descriptions")
                            continue

                        # Use deployment URL or fallback
                        final_url = ad_config.get("final_url", "TBD")
                        if final_url == "TBD" or not final_url:
                            final_url = landing_page_url

                        ad_resource = self._create_responsive_search_ad(
                            ad_group_resource=ad_group_resource,
                            headlines=headlines,
                            descriptions=descriptions,
                            final_url=final_url,
                        )
                        all_ad_resources.append(ad_resource)

                # 4. Create and link extensions from copy package
                if google_copy:
                    extensions = google_copy.get("ad_extensions", {})
                    self._create_and_link_extensions(
                        campaign_resource=campaign_resource,
                        extensions=extensions,
                        final_url=landing_page_url,
                    )

        except Exception as e:
            # On failure, attempt to set campaigns to REMOVED
            logger.error(f"Google Ads creation failed: {e}")
            self._attempt_rollback(all_campaign_resources)
            raise

        if not all_ad_resources:
            raise ValueError("No RSA ads could be created. Check campaign data and copy resolution.")

        # Build Google Ads UI URL
        campaign_id = _extract_id(all_campaign_resources[0]) if all_campaign_resources else ""
        google_ads_url = (
            f"https://ads.google.com/aw/campaigns"
            f"?ocid={self.config.customer_id}"
        )

        logger.info(
            f"Created Google Ads bundle for {client_name}: "
            f"{len(all_campaign_resources)} campaigns, "
            f"{len(all_ad_group_resources)} ad groups, "
            f"{total_keywords} keywords, "
            f"{len(all_ad_resources)} RSAs"
        )

        return {
            "success": True,
            "summary": {
                "campaigns": len(all_campaign_resources),
                "ad_groups": len(all_ad_group_resources),
                "keywords": total_keywords,
                "ads": len(all_ad_resources),
            },
            "ids": {
                "campaign_resources": all_campaign_resources,
                "ad_group_resources": all_ad_group_resources,
                "ad_resources": all_ad_resources,
            },
            "google_ads_url": google_ads_url,
            "status": "PAUSED",
            "message": f"Created {len(all_ad_resources)} RSAs in PAUSED state for review",
        }

    def _create_and_link_extensions(
        self,
        campaign_resource: str,
        extensions: dict,
        final_url: str,
    ) -> None:
        """Create extension assets and link them to the campaign."""
        # Sitelinks
        sitelinks = extensions.get("sitelinks", [])
        if sitelinks:
            try:
                sl_resources = self._create_sitelink_assets(sitelinks, final_url)
                self._link_assets_to_campaign(campaign_resource, sl_resources, "SITELINK")
            except Exception as e:
                logger.warning(f"Failed to create sitelinks: {e}")

        # Callouts
        callouts = extensions.get("callouts", [])
        if callouts:
            try:
                co_resources = self._create_callout_assets(callouts)
                self._link_assets_to_campaign(campaign_resource, co_resources, "CALLOUT")
            except Exception as e:
                logger.warning(f"Failed to create callouts: {e}")

        # Structured snippets
        snippets = extensions.get("structured_snippets", {})
        if snippets.get("header") and snippets.get("values"):
            try:
                ss_resources = self._create_structured_snippet_assets(
                    header=snippets["header"],
                    values=snippets["values"],
                )
                self._link_assets_to_campaign(campaign_resource, ss_resources, "STRUCTURED_SNIPPET")
            except Exception as e:
                logger.warning(f"Failed to create structured snippets: {e}")

    def _attempt_rollback(self, campaign_resources: list[str]) -> None:
        """Attempt to set created campaigns to REMOVED status on failure."""
        if not campaign_resources:
            return

        try:
            campaign_service = self._client.get_service("CampaignService")
            operations = []

            for resource in campaign_resources:
                operation = self._client.get_type("CampaignOperation")
                campaign = operation.update
                campaign.resource_name = resource
                campaign.status = self._client.enums.CampaignStatusEnum.REMOVED
                operation.update_mask.paths.append("status")
                operations.append(operation)

            campaign_service.mutate_campaigns(
                customer_id=self.config.customer_id,
                operations=operations,
            )
            logger.info(f"Rolled back {len(campaign_resources)} campaigns to REMOVED")
        except Exception as rollback_err:
            logger.error(
                f"Rollback failed for {len(campaign_resources)} campaigns: {rollback_err}. "
                "Manual cleanup may be needed in Google Ads UI."
            )


def _parse_dollar_amount(amount_str: str) -> int:
    """
    Parse a dollar amount string to micros.

    "$45" -> 45_000_000
    "45" -> 45_000_000
    "$45.50" -> 45_500_000
    """
    if not amount_str:
        return 0
    cleaned = re.sub(r"[^\d.]", "", str(amount_str))
    if not cleaned:
        return 0
    return int(float(cleaned) * 1_000_000)


def _extract_id(resource_name: str) -> str:
    """Extract the numeric ID from a Google Ads resource name."""
    parts = resource_name.split("/")
    return parts[-1] if parts else ""
