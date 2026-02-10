"""
Fulfillment Pipeline

Clean dependency graph:
    extract_brief (transcript → brief)
           │
           ▼
    generate_strategy (brief → strategy_package)
           │
     ┌─────┴─────┐
     ▼           ▼
create_page_spec  create_campaigns  ← Can run in parallel
     │
     ▼
generate_landing

Downstream steps use strategy_package only. They do NOT need the raw brief.
"""

from src.fulfillment.extract_brief import (
    extract_brief_from_transcript,
    BriefExtractionResult,
)
from src.fulfillment.generate_strategy import (
    generate_strategy,
    StrategyGenerator,
    StrategyPackage,
    StrategyResult,
)
from src.fulfillment.create_page_spec import (
    create_page_spec,
    PageSpecGenerator,
    PageSpec,
    PageSpecResult,
)
from src.fulfillment.generate_landing import (
    generate_landing,
    LandingPageGenerator,
    GeneratedPage,
    LandingResult,
)
from src.fulfillment.create_campaigns import (
    create_campaigns,
    CampaignGenerator,
    CampaignStructure,
    CampaignResult,
)

__all__ = [
    # Step 1: Extract Brief
    "extract_brief_from_transcript",
    "BriefExtractionResult",
    # Step 2: Generate Strategy (single brief consumer)
    "generate_strategy",
    "StrategyGenerator",
    "StrategyPackage",
    "StrategyResult",
    # Step 3a: Create Page Spec (uses strategy)
    "create_page_spec",
    "PageSpecGenerator",
    "PageSpec",
    "PageSpecResult",
    # Step 3b: Create Campaigns (uses strategy, parallel with 3a)
    "create_campaigns",
    "CampaignGenerator",
    "CampaignStructure",
    "CampaignResult",
    # Step 4: Generate Landing (uses page_spec + strategy)
    "generate_landing",
    "LandingPageGenerator",
    "GeneratedPage",
    "LandingResult",
]
