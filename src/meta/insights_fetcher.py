"""
Meta Ads Insights Fetcher (Read-Only)

Read-only peer to MetaAdsClient. Fetches performance data from Meta Marketing API.

Reuses MetaAdsConfig from ads_client.py for authentication.

Required Doppler Secrets:
- META_APP_ID
- META_APP_SECRET
- META_ACCESS_TOKEN
- META_AD_ACCOUNT_ID

Usage:
    fetcher = MetaInsightsFetcher()
    if fetcher.is_configured():
        daily = fetcher.fetch_account_insights("last_7d")
        campaigns = fetcher.fetch_campaign_insights("last_7d")
"""

import logging
from typing import Optional

from src.meta.ads_client import MetaAdsConfig

logger = logging.getLogger(__name__)

VALID_DATE_PRESETS = {"last_7d", "last_14d", "last_30d", "this_month"}

INSIGHT_FIELDS = [
    "impressions",
    "clicks",
    "spend",
    "ctr",
    "cpc",
    "cpm",
    "reach",
    "frequency",
    "actions",
    "cost_per_action_type",
]


class MetaInsightsFetcher:
    """
    Read-only client for Meta Marketing API insights.

    Fetches account-level and campaign-level performance metrics.
    Uses the same lazy-init pattern as MetaAdsClient.
    """

    def __init__(self, config: Optional[MetaAdsConfig] = None):
        self.config = config or MetaAdsConfig.from_env()
        self._api_initialized = False

    def is_configured(self) -> bool:
        return self.config is not None

    def _init_api(self) -> None:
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
        logger.info("Meta Insights API initialized")

    def _build_date_params(
        self,
        date_preset: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
    ) -> dict:
        """Build date filtering params for the insights API.

        Either date_preset OR (since + until) must be provided.
        """
        if since and until:
            return {"time_range": {"since": since, "until": until}}

        if date_preset:
            if date_preset not in VALID_DATE_PRESETS:
                raise ValueError(
                    f"Invalid date_preset '{date_preset}'. Must be one of: {VALID_DATE_PRESETS}"
                )
            return {"date_preset": date_preset}

        raise ValueError("Either date_preset or (since + until) must be provided")

    def fetch_account_insights(
        self,
        date_preset: Optional[str] = "last_30d",
        time_increment: int = 1,
        since: Optional[str] = None,
        until: Optional[str] = None,
    ) -> list[dict]:
        """
        Fetch account-level insights with daily breakdown.

        Args:
            date_preset: One of last_7d, last_14d, last_30d, this_month
            time_increment: Day granularity (1 = daily)
            since: Start date (YYYY-MM-DD). Overrides date_preset when used with until.
            until: End date (YYYY-MM-DD). Overrides date_preset when used with since.

        Returns:
            List of daily insight dicts with metrics fields
        """
        self._init_api()

        from facebook_business.adobjects.adaccount import AdAccount

        account = AdAccount(f"act_{self.config.ad_account_id}")

        params = {
            **self._build_date_params(date_preset, since, until),
            "time_increment": time_increment,
        }

        insights = account.get_insights(fields=INSIGHT_FIELDS, params=params)

        results = []
        for row in insights:
            results.append(dict(row))

        label = f"{since} to {until}" if since else date_preset
        logger.info(
            f"Fetched {len(results)} daily account insight rows for {label}"
        )
        return results

    def fetch_campaign_insights(
        self,
        date_preset: Optional[str] = "last_30d",
        since: Optional[str] = None,
        until: Optional[str] = None,
    ) -> list[dict]:
        """
        Fetch campaign-level aggregated insights.

        Args:
            date_preset: One of last_7d, last_14d, last_30d, this_month
            since: Start date (YYYY-MM-DD). Overrides date_preset when used with until.
            until: End date (YYYY-MM-DD). Overrides date_preset when used with since.

        Returns:
            List of campaign insight dicts with metrics + campaign_id/campaign_name
        """
        self._init_api()

        from facebook_business.adobjects.adaccount import AdAccount

        account = AdAccount(f"act_{self.config.ad_account_id}")

        params = {
            **self._build_date_params(date_preset, since, until),
            "level": "campaign",
        }

        campaign_fields = [
            "campaign_id",
            "campaign_name",
            *INSIGHT_FIELDS,
        ]

        insights = account.get_insights(fields=campaign_fields, params=params)

        results = []
        for row in insights:
            results.append(dict(row))

        label = f"{since} to {until}" if since else date_preset
        logger.info(
            f"Fetched {len(results)} campaign insight rows for {label}"
        )
        return results
