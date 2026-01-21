"""
Platform abstraction layer for multi-platform support.

Provides common interfaces for:
- Landing page platforms (Webflow, Vercel, Framer, WordPress)
- Ad platforms (Meta, Google, TikTok, LinkedIn)
"""

from src.platforms.landing_pages import (
    LandingPagePlatform,
    WebflowAdapter,
    VercelAdapter,
    FramerAdapter,
    WordPressAdapter,
    get_landing_page_adapter,
)

from src.platforms.ads import (
    AdPlatform,
    MetaAdsAdapter,
    GoogleAdsAdapter,
    TikTokAdsAdapter,
    LinkedInAdsAdapter,
    get_ads_adapter,
)

__all__ = [
    # Landing page platforms
    "LandingPagePlatform",
    "WebflowAdapter",
    "VercelAdapter",
    "FramerAdapter",
    "WordPressAdapter",
    "get_landing_page_adapter",
    # Ad platforms
    "AdPlatform",
    "MetaAdsAdapter",
    "GoogleAdsAdapter",
    "TikTokAdsAdapter",
    "LinkedInAdsAdapter",
    "get_ads_adapter",
]
