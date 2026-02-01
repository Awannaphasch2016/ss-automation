"""
Fulfillment Automation Module

Handles post-deal automation workflows mapped to n8n WF-0N:
- WF-02: Onboarding Call → Structured Client Brief
- WF-03: Client Brief → Copy & Messaging Package
- WF-04: Copy → Page Specification
- WF-05: Everything → Campaign Structure
- WF-06: Page Spec → Landing Page Code
"""

from src.fulfillment.brief_extractor import (
    BriefExtractor,
    ExtractionResult,
    generate_followup_questions,
)
from src.fulfillment.wf02_extract_brief import (
    run_auto2,
    Auto2Result,
    emit_brief_extracted,
)
from src.fulfillment.wf03_generate_copy import (
    run_auto3,
    Auto3Result,
    CopyGenerator,
    CopyPackage,
    emit_copy_package_ready,
)
from src.fulfillment.wf04_create_page_spec import (
    run_auto4,
    Auto4Result,
    PageSpecGenerator,
    PageSpec,
    emit_page_spec_ready,
)
from src.fulfillment.wf06_generate_landing import (
    run_auto4_code,
    run_auto4_full,
    Auto4CodeResult,
    LandingPageCodeGenerator,
    GeneratedPage,
    emit_page_generated,
)
from src.fulfillment.wf05_bootstrap_campaign import (
    run_auto5,
    Auto5Result,
    CampaignGenerator,
    CampaignStructure,
    emit_foundation_ready,
)
from src.fulfillment.schemas import CLIENT_BRIEF_SCHEMA, REQUIRED_BRIEF_FIELDS

__all__ = [
    # WF-02: Extract Brief
    "run_auto2",
    "Auto2Result",
    "emit_brief_extracted",
    # WF-03: Generate Copy
    "run_auto3",
    "Auto3Result",
    "CopyGenerator",
    "CopyPackage",
    "emit_copy_package_ready",
    # WF-04: Create Page Spec
    "run_auto4",
    "Auto4Result",
    "PageSpecGenerator",
    "PageSpec",
    "emit_page_spec_ready",
    # WF-06: Generate Landing Page
    "run_auto4_code",
    "run_auto4_full",
    "Auto4CodeResult",
    "LandingPageCodeGenerator",
    "GeneratedPage",
    "emit_page_generated",
    # WF-05: Bootstrap Campaign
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
