"""
WF-09: Daily Reporting

Automated daily metrics collection from ad platforms and alert generation.

Trigger: Scheduled (daily at 9am)
Event emitted: DAILY_METRICS_COLLECTED

Tech: Meta/Google/TikTok/LinkedIn Ads APIs
Data: Google Sheets (Daily Metrics tab)
"""

import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional, Protocol

from src.config import (
    PROJECT_ROOT,
    META_ACCESS_TOKEN,
    META_AD_ACCOUNT_ID,
    META_API_CONFIGURED,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes and Enums (Task 1: Design daily metrics schema)
# =============================================================================

class AdPlatform(Enum):
    """Supported ad platforms."""
    META = "meta"
    GOOGLE = "google"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"


@dataclass
class DailyMetrics:
    """Daily metrics for a single campaign/ad set/ad."""
    date: str  # YYYY-MM-DD
    platform: AdPlatform
    account_id: str
    account_name: str

    # Hierarchy
    campaign_id: str
    campaign_name: str
    ad_set_id: Optional[str] = None
    ad_set_name: Optional[str] = None
    ad_id: Optional[str] = None
    ad_name: Optional[str] = None

    # Core metrics
    spend: float = 0.0
    impressions: int = 0
    clicks: int = 0
    ctr: float = 0.0  # Click-through rate

    # Conversion metrics
    conversions: int = 0
    conversion_value: float = 0.0
    cpa: float = 0.0  # Cost per acquisition
    roas: float = 0.0  # Return on ad spend

    # Engagement metrics (platform-specific)
    reach: int = 0
    frequency: float = 0.0
    video_views: int = 0
    link_clicks: int = 0

    # Status
    status: str = "ACTIVE"

    def calculate_derived_metrics(self):
        """Calculate CTR, CPA, ROAS from raw metrics."""
        if self.impressions > 0:
            self.ctr = (self.clicks / self.impressions) * 100

        if self.conversions > 0 and self.spend > 0:
            self.cpa = self.spend / self.conversions

        if self.spend > 0 and self.conversion_value > 0:
            self.roas = self.conversion_value / self.spend


@dataclass
class DailyAggregates:
    """Aggregated daily metrics across campaigns/platforms."""
    date: str
    client_name: str

    # Per-platform totals
    platform_totals: dict = field(default_factory=dict)

    # Overall totals
    total_spend: float = 0.0
    total_impressions: int = 0
    total_clicks: int = 0
    total_conversions: int = 0
    overall_ctr: float = 0.0
    overall_cpa: float = 0.0

    # Day-over-day changes
    spend_change_pct: Optional[float] = None
    conversions_change_pct: Optional[float] = None


@dataclass
class AlertRule:
    """Rule for triggering alerts."""
    id: str
    name: str
    metric: str  # spend, cpa, ctr, conversions
    condition: str  # gt, lt, eq, change_gt, change_lt
    threshold: float
    severity: str  # critical, warning, info


@dataclass
class Alert:
    """A triggered alert."""
    rule: AlertRule
    triggered_at: str
    client_name: str
    platform: Optional[AdPlatform]
    campaign_name: Optional[str]
    current_value: float
    threshold_value: float
    message: str


# Default alert rules
DEFAULT_ALERT_RULES = [
    AlertRule(
        id="spend_over_budget",
        name="Spend Over Budget",
        metric="spend",
        condition="gt",
        threshold=1000,  # Will be overridden per client
        severity="critical",
    ),
    AlertRule(
        id="cpa_high",
        name="CPA Above Target",
        metric="cpa",
        condition="gt",
        threshold=50,  # Will be overridden per client
        severity="warning",
    ),
    AlertRule(
        id="zero_spend",
        name="Zero Spend on Active Campaign",
        metric="spend",
        condition="eq",
        threshold=0,
        severity="critical",
    ),
    AlertRule(
        id="ctr_low",
        name="CTR Below Threshold",
        metric="ctr",
        condition="lt",
        threshold=0.5,
        severity="warning",
    ),
]


# =============================================================================
# Platform Adapters (Task 2: Implement multi-platform metrics fetcher)
# =============================================================================

class MetricsFetcher(Protocol):
    """Protocol for platform-specific metrics fetchers."""

    def fetch_daily_metrics(
        self,
        account_id: str,
        date: date,
    ) -> list[DailyMetrics]:
        """Fetch daily metrics for the given date."""
        ...

    def health_check(self) -> dict:
        """Check if fetcher is configured and ready."""
        ...


class MetaMetricsFetcher:
    """Fetch metrics from Meta (Facebook/Instagram) Ads API."""

    def __init__(self, access_token: str = None, account_id: str = None):
        self.access_token = access_token or META_ACCESS_TOKEN
        self.account_id = account_id or META_AD_ACCOUNT_ID
        self.api_version = "v18.0"
        self.base_url = f"https://graph.facebook.com/{self.api_version}"

    def health_check(self) -> dict:
        return {
            "platform": "meta",
            "configured": bool(self.access_token and self.account_id),
            "account_id": self.account_id[:10] + "..." if self.account_id else None,
        }

    def fetch_daily_metrics(
        self,
        account_id: str = None,
        target_date: date = None,
    ) -> list[DailyMetrics]:
        """
        Fetch daily metrics from Meta Ads API.

        Args:
            account_id: Override account ID
            target_date: Date to fetch (default: yesterday)

        Returns:
            List of DailyMetrics objects
        """
        if not META_API_CONFIGURED:
            logger.warning("Meta API not configured - returning mock data")
            return self._get_mock_metrics(target_date or date.today() - timedelta(days=1))

        account_id = account_id or self.account_id
        target_date = target_date or (date.today() - timedelta(days=1))
        date_str = target_date.strftime("%Y-%m-%d")

        try:
            import requests

            # Fetch campaign insights
            url = f"{self.base_url}/act_{account_id}/insights"
            params = {
                "access_token": self.access_token,
                "level": "campaign",
                "time_range": json.dumps({
                    "since": date_str,
                    "until": date_str,
                }),
                "fields": ",".join([
                    "campaign_id", "campaign_name",
                    "spend", "impressions", "clicks", "ctr",
                    "reach", "frequency",
                    "actions", "action_values",
                ]),
            }

            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            metrics = []
            for row in data.get("data", []):
                metric = DailyMetrics(
                    date=date_str,
                    platform=AdPlatform.META,
                    account_id=account_id,
                    account_name="Meta Ads",
                    campaign_id=row.get("campaign_id", ""),
                    campaign_name=row.get("campaign_name", ""),
                    spend=float(row.get("spend", 0)),
                    impressions=int(row.get("impressions", 0)),
                    clicks=int(row.get("clicks", 0)),
                    ctr=float(row.get("ctr", 0)),
                    reach=int(row.get("reach", 0)),
                    frequency=float(row.get("frequency", 0)),
                )

                # Parse conversions from actions
                for action in row.get("actions", []):
                    if action.get("action_type") in ["purchase", "lead", "complete_registration"]:
                        metric.conversions += int(action.get("value", 0))

                for action_value in row.get("action_values", []):
                    if action_value.get("action_type") == "purchase":
                        metric.conversion_value += float(action_value.get("value", 0))

                metric.calculate_derived_metrics()
                metrics.append(metric)

            logger.info(f"Fetched {len(metrics)} campaign metrics from Meta for {date_str}")
            return metrics

        except Exception as e:
            logger.error(f"Error fetching Meta metrics: {e}")
            return []

    def _get_mock_metrics(self, target_date: date) -> list[DailyMetrics]:
        """Return mock metrics for testing."""
        date_str = target_date.strftime("%Y-%m-%d")
        return [
            DailyMetrics(
                date=date_str,
                platform=AdPlatform.META,
                account_id="mock_account",
                account_name="Mock Meta Account",
                campaign_id="camp_001",
                campaign_name="Recruiting - TOF - Broad",
                spend=150.00,
                impressions=25000,
                clicks=450,
                conversions=12,
                conversion_value=1200.00,
            ),
            DailyMetrics(
                date=date_str,
                platform=AdPlatform.META,
                account_id="mock_account",
                account_name="Mock Meta Account",
                campaign_id="camp_002",
                campaign_name="Recruiting - Retargeting",
                spend=75.00,
                impressions=8000,
                clicks=280,
                conversions=8,
                conversion_value=800.00,
            ),
        ]


class GoogleMetricsFetcher:
    """Fetch metrics from Google Ads API (stub)."""

    def health_check(self) -> dict:
        return {
            "platform": "google",
            "configured": False,
            "note": "Google Ads API not yet implemented",
        }

    def fetch_daily_metrics(
        self,
        account_id: str = None,
        target_date: date = None,
    ) -> list[DailyMetrics]:
        """Stub - returns mock data."""
        target_date = target_date or (date.today() - timedelta(days=1))
        date_str = target_date.strftime("%Y-%m-%d")

        logger.warning("Google Ads API not configured - returning mock data")
        return [
            DailyMetrics(
                date=date_str,
                platform=AdPlatform.GOOGLE,
                account_id="mock_google",
                account_name="Mock Google Account",
                campaign_id="gcamp_001",
                campaign_name="Recruiting - Search - Brand",
                spend=200.00,
                impressions=5000,
                clicks=350,
                conversions=15,
                conversion_value=1500.00,
            ),
        ]


class TikTokMetricsFetcher:
    """Fetch metrics from TikTok Ads API (stub)."""

    def health_check(self) -> dict:
        return {
            "platform": "tiktok",
            "configured": False,
            "note": "TikTok Ads API not yet implemented",
        }

    def fetch_daily_metrics(
        self,
        account_id: str = None,
        target_date: date = None,
    ) -> list[DailyMetrics]:
        """Stub - returns mock data."""
        target_date = target_date or (date.today() - timedelta(days=1))
        date_str = target_date.strftime("%Y-%m-%d")

        logger.warning("TikTok Ads API not configured - returning mock data")
        return [
            DailyMetrics(
                date=date_str,
                platform=AdPlatform.TIKTOK,
                account_id="mock_tiktok",
                account_name="Mock TikTok Account",
                campaign_id="ttcamp_001",
                campaign_name="Recruiting - Video - Awareness",
                spend=100.00,
                impressions=50000,
                clicks=800,
                video_views=35000,
                conversions=5,
                conversion_value=500.00,
            ),
        ]


class LinkedInMetricsFetcher:
    """Fetch metrics from LinkedIn Marketing API (stub)."""

    def health_check(self) -> dict:
        return {
            "platform": "linkedin",
            "configured": False,
            "note": "LinkedIn Marketing API not yet implemented",
        }

    def fetch_daily_metrics(
        self,
        account_id: str = None,
        target_date: date = None,
    ) -> list[DailyMetrics]:
        """Stub - returns mock data."""
        target_date = target_date or (date.today() - timedelta(days=1))
        date_str = target_date.strftime("%Y-%m-%d")

        logger.warning("LinkedIn Marketing API not configured - returning mock data")
        return [
            DailyMetrics(
                date=date_str,
                platform=AdPlatform.LINKEDIN,
                account_id="mock_linkedin",
                account_name="Mock LinkedIn Account",
                campaign_id="licamp_001",
                campaign_name="Recruiting - Sponsored Content",
                spend=250.00,
                impressions=15000,
                clicks=180,
                conversions=3,
                conversion_value=450.00,
            ),
        ]


def get_fetcher(platform: AdPlatform) -> MetricsFetcher:
    """Get the appropriate fetcher for a platform."""
    fetchers = {
        AdPlatform.META: MetaMetricsFetcher(),
        AdPlatform.GOOGLE: GoogleMetricsFetcher(),
        AdPlatform.TIKTOK: TikTokMetricsFetcher(),
        AdPlatform.LINKEDIN: LinkedInMetricsFetcher(),
    }
    return fetchers.get(platform)


def fetch_all_platforms(
    platforms: list[AdPlatform] = None,
    target_date: date = None,
) -> list[DailyMetrics]:
    """
    Fetch metrics from all specified platforms.

    Args:
        platforms: List of platforms (default: all)
        target_date: Date to fetch (default: yesterday)

    Returns:
        Combined list of DailyMetrics from all platforms
    """
    if platforms is None:
        platforms = list(AdPlatform)

    target_date = target_date or (date.today() - timedelta(days=1))
    all_metrics = []

    for platform in platforms:
        fetcher = get_fetcher(platform)
        try:
            metrics = fetcher.fetch_daily_metrics(target_date=target_date)
            all_metrics.extend(metrics)
            logger.info(f"Fetched {len(metrics)} metrics from {platform.value}")
        except Exception as e:
            logger.error(f"Error fetching from {platform.value}: {e}")

    # Calculate derived metrics
    for metric in all_metrics:
        metric.calculate_derived_metrics()

    return all_metrics


# =============================================================================
# Aggregation and Storage
# =============================================================================

def aggregate_daily_metrics(
    metrics: list[DailyMetrics],
    client_name: str,
) -> DailyAggregates:
    """
    Aggregate metrics across platforms and campaigns.

    Args:
        metrics: List of DailyMetrics
        client_name: Client identifier

    Returns:
        DailyAggregates object
    """
    if not metrics:
        return DailyAggregates(
            date=date.today().strftime("%Y-%m-%d"),
            client_name=client_name,
        )

    target_date = metrics[0].date

    # Aggregate by platform
    platform_totals = {}
    for platform in AdPlatform:
        platform_metrics = [m for m in metrics if m.platform == platform]
        if platform_metrics:
            platform_totals[platform.value] = {
                "spend": sum(m.spend for m in platform_metrics),
                "impressions": sum(m.impressions for m in platform_metrics),
                "clicks": sum(m.clicks for m in platform_metrics),
                "conversions": sum(m.conversions for m in platform_metrics),
                "campaigns": len(platform_metrics),
            }

    # Calculate overall totals
    total_spend = sum(m.spend for m in metrics)
    total_impressions = sum(m.impressions for m in metrics)
    total_clicks = sum(m.clicks for m in metrics)
    total_conversions = sum(m.conversions for m in metrics)

    overall_ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
    overall_cpa = (total_spend / total_conversions) if total_conversions > 0 else 0

    return DailyAggregates(
        date=target_date,
        client_name=client_name,
        platform_totals=platform_totals,
        total_spend=total_spend,
        total_impressions=total_impressions,
        total_clicks=total_clicks,
        total_conversions=total_conversions,
        overall_ctr=overall_ctr,
        overall_cpa=overall_cpa,
    )


def save_metrics_to_json(
    metrics: list[DailyMetrics],
    aggregates: DailyAggregates,
    output_dir: Path,
) -> str:
    """Save metrics to JSON file for later Google Sheets upload."""
    output_dir.mkdir(parents=True, exist_ok=True)

    date_str = aggregates.date.replace("-", "")
    filepath = output_dir / f"daily_metrics_{date_str}.json"

    data = {
        "date": aggregates.date,
        "client_name": aggregates.client_name,
        "aggregates": {
            "total_spend": aggregates.total_spend,
            "total_impressions": aggregates.total_impressions,
            "total_clicks": aggregates.total_clicks,
            "total_conversions": aggregates.total_conversions,
            "overall_ctr": aggregates.overall_ctr,
            "overall_cpa": aggregates.overall_cpa,
            "platform_totals": aggregates.platform_totals,
        },
        "campaigns": [
            {
                "date": m.date,
                "platform": m.platform.value,
                "campaign_id": m.campaign_id,
                "campaign_name": m.campaign_name,
                "spend": m.spend,
                "impressions": m.impressions,
                "clicks": m.clicks,
                "ctr": m.ctr,
                "conversions": m.conversions,
                "cpa": m.cpa,
                "roas": m.roas,
            }
            for m in metrics
        ],
    }

    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)

    logger.info(f"Saved daily metrics to {filepath}")
    return str(filepath)


# =============================================================================
# Alert System (Task 3: Create daily alert system)
# =============================================================================

def evaluate_alerts(
    metrics: list[DailyMetrics],
    aggregates: DailyAggregates,
    rules: list[AlertRule] = None,
    client_config: dict = None,
) -> list[Alert]:
    """
    Evaluate alert rules against metrics.

    Args:
        metrics: List of DailyMetrics
        aggregates: DailyAggregates
        rules: Alert rules (default: DEFAULT_ALERT_RULES)
        client_config: Client-specific thresholds

    Returns:
        List of triggered alerts
    """
    rules = rules or DEFAULT_ALERT_RULES
    client_config = client_config or {}
    alerts = []

    # Apply client-specific thresholds
    budget_threshold = client_config.get("daily_budget", 500)
    target_cpa = client_config.get("target_cpa", 50)

    for rule in rules:
        # Override thresholds from client config
        threshold = rule.threshold
        if rule.id == "spend_over_budget":
            threshold = budget_threshold
        elif rule.id == "cpa_high":
            threshold = target_cpa

        # Evaluate at aggregate level
        if rule.metric == "spend" and rule.condition == "gt":
            if aggregates.total_spend > threshold:
                alerts.append(Alert(
                    rule=rule,
                    triggered_at=datetime.now().isoformat(),
                    client_name=aggregates.client_name,
                    platform=None,
                    campaign_name=None,
                    current_value=aggregates.total_spend,
                    threshold_value=threshold,
                    message=f"Total spend ${aggregates.total_spend:.2f} exceeds budget ${threshold:.2f}",
                ))

        elif rule.metric == "cpa" and rule.condition == "gt":
            if aggregates.overall_cpa > threshold:
                alerts.append(Alert(
                    rule=rule,
                    triggered_at=datetime.now().isoformat(),
                    client_name=aggregates.client_name,
                    platform=None,
                    campaign_name=None,
                    current_value=aggregates.overall_cpa,
                    threshold_value=threshold,
                    message=f"Overall CPA ${aggregates.overall_cpa:.2f} exceeds target ${threshold:.2f}",
                ))

        # Evaluate at campaign level
        for metric in metrics:
            if rule.id == "zero_spend" and metric.spend == 0 and metric.status == "ACTIVE":
                alerts.append(Alert(
                    rule=rule,
                    triggered_at=datetime.now().isoformat(),
                    client_name=aggregates.client_name,
                    platform=metric.platform,
                    campaign_name=metric.campaign_name,
                    current_value=0,
                    threshold_value=0,
                    message=f"Zero spend on active campaign: {metric.campaign_name}",
                ))

            if rule.id == "ctr_low" and metric.ctr < rule.threshold and metric.impressions > 1000:
                alerts.append(Alert(
                    rule=rule,
                    triggered_at=datetime.now().isoformat(),
                    client_name=aggregates.client_name,
                    platform=metric.platform,
                    campaign_name=metric.campaign_name,
                    current_value=metric.ctr,
                    threshold_value=rule.threshold,
                    message=f"Low CTR ({metric.ctr:.2f}%) on {metric.campaign_name}",
                ))

    logger.info(f"Evaluated {len(rules)} rules, triggered {len(alerts)} alerts")
    return alerts


def format_alerts_for_notification(alerts: list[Alert]) -> str:
    """Format alerts for Slack/Email notification."""
    if not alerts:
        return "No alerts triggered."

    lines = ["🚨 Daily Alerts Summary", "=" * 40, ""]

    # Group by severity
    critical = [a for a in alerts if a.rule.severity == "critical"]
    warnings = [a for a in alerts if a.rule.severity == "warning"]

    if critical:
        lines.append("⛔ CRITICAL:")
        for alert in critical:
            lines.append(f"  • {alert.message}")
        lines.append("")

    if warnings:
        lines.append("⚠️ WARNINGS:")
        for alert in warnings:
            lines.append(f"  • {alert.message}")
        lines.append("")

    lines.append(f"Total: {len(critical)} critical, {len(warnings)} warnings")

    return "\n".join(lines)


def save_alerts(alerts: list[Alert], output_dir: Path) -> str:
    """Save alerts to JSON file."""
    output_dir.mkdir(parents=True, exist_ok=True)

    date_str = date.today().strftime("%Y%m%d")
    filepath = output_dir / f"alerts_{date_str}.json"

    data = [
        {
            "rule_id": a.rule.id,
            "rule_name": a.rule.name,
            "severity": a.rule.severity,
            "triggered_at": a.triggered_at,
            "client_name": a.client_name,
            "platform": a.platform.value if a.platform else None,
            "campaign_name": a.campaign_name,
            "current_value": a.current_value,
            "threshold_value": a.threshold_value,
            "message": a.message,
        }
        for a in alerts
    ]

    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)

    return str(filepath)


# =============================================================================
# Orchestrator
# =============================================================================

def emit_daily_metrics_event(
    client_name: str,
    aggregates: DailyAggregates,
    alerts: list[Alert],
    metrics_path: str,
) -> dict:
    """Emit DAILY_METRICS_COLLECTED event."""
    event = {
        "event_type": "DAILY_METRICS_COLLECTED",
        "timestamp": datetime.now().isoformat(),
        "client_name": client_name,
        "payload": {
            "date": aggregates.date,
            "total_spend": aggregates.total_spend,
            "total_conversions": aggregates.total_conversions,
            "platforms_reported": list(aggregates.platform_totals.keys()),
            "alerts_triggered": len(alerts),
            "critical_alerts": sum(1 for a in alerts if a.rule.severity == "critical"),
            "metrics_path": metrics_path,
        },
    }

    logger.info(f"EVENT: DAILY_METRICS_COLLECTED for {client_name}")
    return event


def run_wf09(
    client_name: str,
    platforms: list[AdPlatform] = None,
    target_date: date = None,
    client_config: dict = None,
    output_dir: Path = None,
    send_notifications: bool = False,
) -> tuple[DailyAggregates, list[Alert], dict]:
    """
    Run the complete WF-09 Daily Reporting workflow.

    Args:
        client_name: Client identifier
        platforms: Platforms to fetch (default: all)
        target_date: Date to fetch (default: yesterday)
        client_config: Client-specific configuration (budgets, targets)
        output_dir: Directory for output (default: output/reporting/{client})
        send_notifications: Whether to send Slack/Email notifications

    Returns:
        Tuple of (DailyAggregates, alerts, event)
    """
    logger.info("=" * 60)
    logger.info(f"WF-09: Daily Reporting for {client_name}")
    logger.info("=" * 60)

    # Set defaults
    platforms = platforms or list(AdPlatform)
    target_date = target_date or (date.today() - timedelta(days=1))

    if output_dir is None:
        output_dir = PROJECT_ROOT / "output" / "reporting" / client_name.lower().replace(" ", "_")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Fetch metrics from all platforms
    logger.info(f"Step 1: Fetching metrics for {target_date}...")
    metrics = fetch_all_platforms(platforms, target_date)
    logger.info(f"  Fetched {len(metrics)} campaign metrics")

    # Step 2: Aggregate metrics
    logger.info("Step 2: Aggregating metrics...")
    aggregates = aggregate_daily_metrics(metrics, client_name)
    logger.info(f"  Total spend: ${aggregates.total_spend:.2f}")
    logger.info(f"  Total conversions: {aggregates.total_conversions}")

    # Step 3: Save metrics
    logger.info("Step 3: Saving metrics...")
    metrics_path = save_metrics_to_json(metrics, aggregates, output_dir)

    # Step 4: Evaluate alerts
    logger.info("Step 4: Evaluating alerts...")
    alerts = evaluate_alerts(metrics, aggregates, client_config=client_config)
    if alerts:
        alerts_path = save_alerts(alerts, output_dir)
        logger.warning(f"  Triggered {len(alerts)} alerts")

        if send_notifications:
            notification = format_alerts_for_notification(alerts)
            logger.info(f"Notification:\n{notification}")
            # TODO: Send via Slack/Email
    else:
        logger.info("  No alerts triggered")

    # Step 5: Emit event
    event = emit_daily_metrics_event(client_name, aggregates, alerts, metrics_path)

    logger.info("=" * 60)
    logger.info(f"WF-09 Complete")
    logger.info(f"  Metrics saved: {metrics_path}")
    logger.info(f"  Alerts: {len(alerts)}")
    logger.info("=" * 60)

    return aggregates, alerts, event


# =============================================================================
# Health Check
# =============================================================================

def health_check() -> dict:
    """Check if WF-09 dependencies are configured."""
    fetchers_status = {}
    for platform in AdPlatform:
        fetcher = get_fetcher(platform)
        fetchers_status[platform.value] = fetcher.health_check()

    return {
        "wf09_daily_reporting": {
            "platforms": fetchers_status,
            "meta_configured": META_API_CONFIGURED,
            "ready": True,  # Can run with mock data
        }
    }


if __name__ == "__main__":
    # Quick test
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(health_check(), indent=2))

    # Test run
    # aggregates, alerts, event = run_wf09("Test Client")
    # print(f"Total spend: ${aggregates.total_spend:.2f}")
