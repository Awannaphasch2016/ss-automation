"""
Configuration module for ss-automation.

Exports:
- load_config: Load fulfillment pipeline configuration
- FulfillmentConfig: Configuration dataclass
- get_config_summary: Get safe summary for logging
"""

from src.fulfillment_config.fulfillment_config import (
    FulfillmentConfig,
    AdsConfig,
    AccountsConfig,
    LandingPageConfig,
    LLMConfig,
    load_config,
    get_config_summary,
)

__all__ = [
    "FulfillmentConfig",
    "AdsConfig",
    "AccountsConfig",
    "LandingPageConfig",
    "LLMConfig",
    "load_config",
    "get_config_summary",
]
