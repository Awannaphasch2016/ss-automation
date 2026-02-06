"""
Fulfillment Automation Module

Core pipeline for WF-07 End-to-End Demo:
- WF-01: Transcript → Structured Client Brief
- WF-03: Client Brief → Copy & Messaging Package
- WF-04: Copy → Page Specification (14 sections)
- WF-05: Everything → Campaign Structure
- WF-06: Page Spec → Landing Page Code
"""

from src.fulfillment.wf01_extract_brief import (
    extract_brief_from_transcript,
    BriefExtractionResult,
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

__all__ = [
    # WF-01: Extract Brief
    "extract_brief_from_transcript",
    "BriefExtractionResult",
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
]
