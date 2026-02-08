"""
Cold Email Campaign Runner

Orchestrator that wires together:
    validate inputs → generate copy (LLM) → save output JSON
    → create campaign (ESP) → upload leads (batched) → optionally launch

This is the main entry point called by the API router.
"""

import json
import logging
from pathlib import Path

from src.cold_email.copy_generator import ColdEmailCopyGenerator
from src.cold_email.providers import get_provider
from src.cold_email.schemas import (
    CampaignBrief,
    CampaignRunResult,
    CreateCampaignRequest,
    EmailSequencePackage,
    LeadInput,
)
from src.config import PROJECT_ROOT

logger = logging.getLogger(__name__)

OUTPUT_DIR = PROJECT_ROOT / "output" / "cold_email"


def _save_sequences(campaign_name: str, package: EmailSequencePackage) -> Path:
    """Save generated sequences to output/cold_email/."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in campaign_name)
    safe_name = safe_name.replace(" ", "_").lower()
    path = OUTPUT_DIR / f"{safe_name}_sequences.json"

    with open(path, "w") as f:
        json.dump(package.model_dump(), f, indent=2)

    logger.info("Saved sequences to %s", path)
    return path


def run_campaign(request: CreateCampaignRequest) -> CampaignRunResult:
    """
    Full campaign orchestration: generate copy → create → upload leads → launch.

    Args:
        request: Campaign creation request with brief, leads, and options

    Returns:
        CampaignRunResult with full status
    """
    logger.info(
        "Starting campaign run: %s (%d leads, provider=%s)",
        request.campaign_name, len(request.leads), request.provider,
    )

    # 1. Validate provider is configured
    provider = get_provider(request.provider)
    if not provider.is_configured():
        return CampaignRunResult(
            success=False,
            provider=request.provider,
            message=f"{request.provider} is not configured. Set API key in Doppler.",
        )

    # 2. Generate email copy via LLM
    logger.info("Step 1/4: Generating email copy...")
    generator = ColdEmailCopyGenerator()
    sequence = generator.generate_sequence(request.brief)

    # 3. Save sequences locally
    output_path = _save_sequences(request.campaign_name, sequence)

    # 4. Create campaign on ESP
    logger.info("Step 2/4: Creating campaign on %s...", request.provider)
    create_result = provider.create_campaign(
        name=request.campaign_name,
        sequences=sequence.steps,
        email_account_ids=request.email_account_ids,
    )
    if not create_result.success:
        return CampaignRunResult(
            success=False,
            provider=request.provider,
            message=f"Campaign creation failed: {create_result.message}",
            sequence=sequence,
            output_path=str(output_path),
        )

    campaign_id = create_result.campaign_id

    # 5. Upload leads
    logger.info("Step 3/4: Uploading %d leads...", len(request.leads))
    upload_result = provider.add_leads_to_campaign(campaign_id, request.leads)

    # 6. Optionally launch
    status = "draft"
    if request.auto_launch:
        logger.info("Step 4/4: Launching campaign...")
        launch_result = provider.launch_campaign(campaign_id)
        if launch_result.success:
            status = "active"
        else:
            logger.warning("Launch failed: %s", launch_result.message)
    else:
        logger.info("Step 4/4: Skipping launch (auto_launch=false)")

    logger.info(
        "Campaign run complete: %s (id=%s, status=%s, leads=%d/%d)",
        request.campaign_name, campaign_id, status,
        upload_result.uploaded, upload_result.total_leads,
    )

    return CampaignRunResult(
        success=True,
        campaign_id=campaign_id,
        provider=request.provider,
        status=status,
        message=f"Campaign created with {len(sequence.steps)} steps, {upload_result.uploaded} leads",
        provider_url=create_result.provider_url,
        sequence=sequence,
        leads_uploaded=upload_result.uploaded,
        leads_failed=upload_result.failed,
        output_path=str(output_path),
    )


def generate_copy_only(brief: CampaignBrief) -> EmailSequencePackage:
    """Generate email sequences without creating an ESP campaign."""
    logger.info("Generating copy only for %s", brief.business_name)
    generator = ColdEmailCopyGenerator()
    return generator.generate_sequence(brief)
