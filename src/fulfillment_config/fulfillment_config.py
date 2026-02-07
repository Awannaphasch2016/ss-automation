"""
Fulfillment Pipeline Configuration

Layered configuration with priority:
1. Request body (overrides) - per-run customization
2. Config file (config/fulfillment.yaml) - behavior tuning
3. Doppler environment variables - infrastructure defaults

Usage:
    from src.config.fulfillment_config import load_config

    # Load with defaults
    config = load_config()

    # Load with request-time overrides
    config = load_config(overrides={"skip_meta_ads": True, "ads": {"campaigns": 2}})
"""

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)

# Default config file path
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "fulfillment.yaml"


@dataclass
class AdsConfig:
    """Ad campaign structure configuration."""

    campaigns: int = 1
    adsets_per_campaign: int = 3
    ads_per_adset: int = 2
    daily_budget_usd: int = 75
    default_objective: str = "OUTCOME_LEADS"


@dataclass
class MetaAdsAccountConfig:
    """Meta Ads account configuration."""

    account_id: Optional[str] = None
    pixel_id: Optional[str] = None
    business_id: Optional[str] = None
    page_id: Optional[str] = None


@dataclass
class GoogleAccountConfig:
    """Google account configuration."""

    drive_parent_folder_id: Optional[str] = None


@dataclass
class GoogleAdsAccountConfig:
    """Google Ads account configuration."""

    customer_id: Optional[str] = None


@dataclass
class VercelAccountConfig:
    """Vercel account configuration."""

    team_id: Optional[str] = None
    default_domain: str = "vercel.app"


@dataclass
class AccountsConfig:
    """All account configurations with resolved values."""

    meta_ads_account_id: str
    meta_pixel_id: Optional[str]
    meta_business_id: Optional[str]
    meta_page_id: Optional[str]
    google_drive_folder_id: str
    google_ads_customer_id: Optional[str] = None
    vercel_team_id: Optional[str] = None
    vercel_domain: str = "vercel.app"


@dataclass
class LandingPageConfig:
    """Landing page configuration."""

    project_prefix: str = "ss-"
    favicon_url: Optional[str] = None


@dataclass
class LLMConfig:
    """LLM provider configuration."""

    provider: str = "openrouter"
    model: str = "anthropic/claude-sonnet-4"
    temperature: float = 0.7
    max_retries: int = 3


@dataclass
class SlackNotificationsConfig:
    """Slack notifications configuration."""

    enabled: bool = True
    notify_on_start: bool = True
    notify_on_complete: bool = True
    notify_on_fail: bool = True


@dataclass
class NotificationsConfig:
    """Notifications configuration."""

    slack: SlackNotificationsConfig


@dataclass
class FulfillmentConfig:
    """Complete fulfillment pipeline configuration."""

    ads: AdsConfig
    accounts: AccountsConfig
    landing_page: LandingPageConfig
    llm: LLMConfig
    notifications: NotificationsConfig
    service_type: str = "LEADGEN_FUNNEL"
    skip_meta_ads: bool = False
    skip_google_ads: bool = False


def _deep_merge(base: dict, override: dict) -> dict:
    """
    Deep merge two dictionaries.

    Override values take precedence. Nested dicts are merged recursively.
    None values in override are ignored (don't override with None).
    """
    result = base.copy()

    for key, value in override.items():
        if value is None:
            continue
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value

    return result


def _load_yaml_config(config_path: Path) -> dict:
    """Load configuration from YAML file."""
    if not config_path.exists():
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return {}

    try:
        with open(config_path) as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        return {}


# Mapping of flat override keys to their nested YAML paths
# Allows users to pass {"skip_meta_ads": True} instead of {"pipeline": {"skip_meta_ads": True}}
_FLAT_KEY_MAPPING = {
    "skip_meta_ads": ("pipeline", "skip_meta_ads"),
    "skip_google_ads": ("pipeline", "skip_google_ads"),
    "service_type": ("pipeline", "service_type"),
}


def _normalize_overrides(overrides: dict) -> dict:
    """
    Normalize flat override keys to their nested YAML structure.

    Transforms:
        {"skip_meta_ads": True, "ads": {"campaigns": 2}}
    Into:
        {"pipeline": {"skip_meta_ads": True}, "ads": {"campaigns": 2}}

    This allows callers to use flat keys for convenience while maintaining
    compatibility with the nested YAML structure.
    """
    if not overrides:
        return overrides

    result = {}

    for key, value in overrides.items():
        if key in _FLAT_KEY_MAPPING:
            # Map flat key to nested structure
            path = _FLAT_KEY_MAPPING[key]
            nested = result
            for part in path[:-1]:
                nested = nested.setdefault(part, {})
            nested[path[-1]] = value
        else:
            # Keep as-is (already nested or belongs at top level)
            result[key] = value

    return result


def _resolve_account_value(
    config_value: Optional[str],
    env_var: str,
    default: str = "",
) -> str:
    """
    Resolve account value with priority: config_value > env_var > default.

    Args:
        config_value: Value from config file (None means "use env var")
        env_var: Environment variable name to check
        default: Default value if neither config nor env var set

    Returns:
        Resolved value
    """
    if config_value is not None:
        return config_value
    return os.environ.get(env_var, default)


def load_config(
    config_path: str = None,
    overrides: dict = None,
) -> FulfillmentConfig:
    """
    Load fulfillment configuration with layered priority.

    Priority (highest wins):
    1. overrides (request body)
    2. config file values
    3. Doppler env vars (for null/missing account values)

    Args:
        config_path: Path to config file (default: config/fulfillment.yaml)
        overrides: Request-time overrides (e.g., from API request body)

    Returns:
        FulfillmentConfig with all values resolved

    Example:
        # Basic usage
        config = load_config()

        # With request overrides
        config = load_config(overrides={
            "skip_meta_ads": True,
            "ads": {"campaigns": 2, "daily_budget_usd": 100}
        })
    """
    # Step 1: Load base config from file
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    file_config = _load_yaml_config(path)

    # Step 2: Normalize and merge with overrides
    if overrides:
        normalized = _normalize_overrides(overrides)
        file_config = _deep_merge(file_config, normalized)

    # Step 3: Extract sections with defaults
    pipeline = file_config.get("pipeline", {})
    ads_raw = file_config.get("ads", {})
    accounts_raw = file_config.get("accounts", {})
    landing_page_raw = file_config.get("landing_page", {})
    llm_raw = file_config.get("llm", {})
    notifications_raw = file_config.get("notifications", {})

    # Step 4: Build typed config objects
    ads = AdsConfig(
        campaigns=ads_raw.get("campaigns", 1),
        adsets_per_campaign=ads_raw.get("adsets_per_campaign", 3),
        ads_per_adset=ads_raw.get("ads_per_adset", 2),
        daily_budget_usd=ads_raw.get("daily_budget_usd", 75),
        default_objective=ads_raw.get("default_objective", "OUTCOME_LEADS"),
    )

    # Resolve account values: config file > env var
    meta_accounts = accounts_raw.get("meta_ads", {})
    google_accounts = accounts_raw.get("google", {})
    google_ads_accounts = accounts_raw.get("google_ads", {})
    vercel_accounts = accounts_raw.get("vercel", {})

    accounts = AccountsConfig(
        meta_ads_account_id=_resolve_account_value(
            meta_accounts.get("account_id"),
            "META_AD_ACCOUNT_ID",
        ),
        meta_pixel_id=_resolve_account_value(
            meta_accounts.get("pixel_id"),
            "META_PIXEL_ID",
        ) or None,
        meta_business_id=_resolve_account_value(
            meta_accounts.get("business_id"),
            "META_BUSINESS_ID",
        ) or None,
        meta_page_id=_resolve_account_value(
            meta_accounts.get("page_id"),
            "META_PAGE_ID",
        ) or None,
        google_drive_folder_id=_resolve_account_value(
            google_accounts.get("drive_parent_folder_id"),
            "GOOGLE_DRIVE_PARENT_FOLDER_ID",
        ),
        google_ads_customer_id=_resolve_account_value(
            google_ads_accounts.get("customer_id"),
            "GOOGLE_ADS_CUSTOMER_ID",
        ) or None,
        vercel_team_id=_resolve_account_value(
            vercel_accounts.get("team_id"),
            "VERCEL_TEAM_ID",
        ) or None,
        vercel_domain=vercel_accounts.get("default_domain", "vercel.app"),
    )

    landing_page = LandingPageConfig(
        project_prefix=landing_page_raw.get("project_prefix", "ss-"),
        favicon_url=landing_page_raw.get("favicon_url"),
    )

    # LLM config: also check env var for model
    default_model = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4")
    llm = LLMConfig(
        provider=llm_raw.get("provider", "openrouter"),
        model=llm_raw.get("model") or default_model,
        temperature=llm_raw.get("temperature", 0.7),
        max_retries=llm_raw.get("max_retries", 3),
    )

    # Notifications config
    slack_notifications_raw = notifications_raw.get("slack", {})
    notifications = NotificationsConfig(
        slack=SlackNotificationsConfig(
            enabled=slack_notifications_raw.get("enabled", True),
            notify_on_start=slack_notifications_raw.get("notify_on_start", True),
            notify_on_complete=slack_notifications_raw.get("notify_on_complete", True),
            notify_on_fail=slack_notifications_raw.get("notify_on_fail", True),
        ),
    )

    return FulfillmentConfig(
        ads=ads,
        accounts=accounts,
        landing_page=landing_page,
        llm=llm,
        notifications=notifications,
        service_type=pipeline.get("service_type", "LEADGEN_FUNNEL"),
        skip_meta_ads=pipeline.get("skip_meta_ads", False),
        skip_google_ads=pipeline.get("skip_google_ads", False),
    )


def get_config_summary(config: FulfillmentConfig) -> dict:
    """
    Get a summary of configuration for debugging.

    Returns:
        Dict with config summary (safe for logging, no secrets)
    """
    return {
        "service_type": config.service_type,
        "skip_meta_ads": config.skip_meta_ads,
        "skip_google_ads": config.skip_google_ads,
        "ads": {
            "campaigns": config.ads.campaigns,
            "adsets_per_campaign": config.ads.adsets_per_campaign,
            "ads_per_adset": config.ads.ads_per_adset,
            "daily_budget_usd": config.ads.daily_budget_usd,
            "objective": config.ads.default_objective,
        },
        "accounts": {
            "meta_ads_configured": bool(config.accounts.meta_ads_account_id),
            "google_ads_configured": bool(config.accounts.google_ads_customer_id),
            "google_drive_configured": bool(config.accounts.google_drive_folder_id),
            "vercel_configured": bool(config.accounts.vercel_team_id),
        },
        "landing_page": {
            "project_prefix": config.landing_page.project_prefix,
        },
        "llm": {
            "provider": config.llm.provider,
            "model": config.llm.model,
            "temperature": config.llm.temperature,
        },
        "notifications": {
            "slack_enabled": config.notifications.slack.enabled,
        },
    }
