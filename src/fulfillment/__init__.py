"""
Fulfillment Automation Module

Handles post-deal automation workflows:
- Auto2: Onboarding Call → Structured Client Brief
- Auto3: Client Brief → Copy & Messaging Package
- Auto4: Designer Agent → Page Spec → Website Draft
- Auto5: Copy & Page → Ads & Tracking Bootstrap
"""

from src.fulfillment.brief_extractor import (
    BriefExtractor,
    ExtractionResult,
    generate_followup_questions,
)
from src.fulfillment.auto2_orchestrator import (
    run_auto2,
    Auto2Result,
    emit_brief_extracted,
)
from src.fulfillment.auto3_copy_generator import (
    run_auto3,
    Auto3Result,
    CopyGenerator,
    CopyPackage,
    emit_copy_package_ready,
)
from src.fulfillment.auto4_page_spec import (
    run_auto4,
    Auto4Result,
    PageSpecGenerator,
    PageSpec,
    emit_page_spec_ready,
)
from src.fulfillment.auto4_code_generator import (
    run_auto4_code,
    run_auto4_full,
    Auto4CodeResult,
    LandingPageCodeGenerator,
    GeneratedPage,
    emit_page_generated,
)
from src.fulfillment.auto5_ads_bootstrap import (
    run_auto5,
    Auto5Result,
    CampaignGenerator,
    CampaignStructure,
    emit_foundation_ready,
)
from src.fulfillment.schemas import CLIENT_BRIEF_SCHEMA, REQUIRED_BRIEF_FIELDS

__all__ = [
    # Auto2 Orchestrator
    "run_auto2",
    "Auto2Result",
    "emit_brief_extracted",
    # Auto3 Copy Generator
    "run_auto3",
    "Auto3Result",
    "CopyGenerator",
    "CopyPackage",
    "emit_copy_package_ready",
    # Auto4 Page Spec
    "run_auto4",
    "Auto4Result",
    "PageSpecGenerator",
    "PageSpec",
    "emit_page_spec_ready",
    # Auto4 Code Generator
    "run_auto4_code",
    "run_auto4_full",
    "Auto4CodeResult",
    "LandingPageCodeGenerator",
    "GeneratedPage",
    "emit_page_generated",
    # Auto5 Ads Bootstrap
    "run_auto5",
    "Auto5Result",
    "CampaignGenerator",
    "CampaignStructure",
    "emit_foundation_ready",
    # Brief Extraction
    "BriefExtractor",
    "ExtractionResult",
    "generate_followup_questions",
    # Schemas
    "CLIENT_BRIEF_SCHEMA",
    "REQUIRED_BRIEF_FIELDS",
]
