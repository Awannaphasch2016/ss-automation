"""
Cold Email Automation - FastAPI Router

Endpoints for generating email copy, managing campaigns, and uploading leads.
Mounted at /api/cold-email in the main app.
"""

import logging

from fastapi import APIRouter, HTTPException

from src.cold_email.campaign_runner import generate_copy_only, run_campaign
from src.cold_email.providers import get_provider
from src.cold_email.schemas import (
    CreateCampaignRequest,
    GenerateCopyRequest,
    UploadLeadsRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/cold-email", tags=["cold-email"])


@router.post("/create-campaign")
async def create_campaign(request: CreateCampaignRequest):
    """
    Full flow: generate email copy via LLM → create ESP campaign → upload leads.

    Creates campaign in DRAFT state unless auto_launch=true.
    """
    try:
        result = run_campaign(request)
    except Exception as exc:
        logger.exception("Campaign creation failed")
        raise HTTPException(status_code=500, detail=str(exc))

    if not result.success:
        raise HTTPException(status_code=400, detail=result.message)

    return {
        "campaign_id": result.campaign_id,
        "provider": result.provider,
        "status": result.status,
        "message": result.message,
        "provider_url": result.provider_url,
        "leads_uploaded": result.leads_uploaded,
        "leads_failed": result.leads_failed,
        "sequence_steps": len(result.sequence.steps) if result.sequence else 0,
        "output_path": result.output_path,
    }


@router.post("/generate-copy")
async def generate_copy(request: GenerateCopyRequest):
    """Generate email sequences only (no ESP interaction)."""
    try:
        package = generate_copy_only(request.brief)
    except Exception as exc:
        logger.exception("Copy generation failed")
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "steps": [step.model_dump() for step in package.steps],
        "strategy_rationale": package.strategy_rationale,
        "model": package.model,
        "total_tokens": package.total_tokens,
    }


@router.post("/upload-leads")
async def upload_leads(request: UploadLeadsRequest):
    """Add leads to an existing campaign."""
    try:
        provider = get_provider(request.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not provider.is_configured():
        raise HTTPException(
            status_code=503,
            detail=f"{request.provider} is not configured. Set API key in Doppler.",
        )

    try:
        result = provider.add_leads_to_campaign(request.campaign_id, request.leads)
    except Exception as exc:
        logger.exception("Lead upload failed")
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "campaign_id": result.campaign_id,
        "total_leads": result.total_leads,
        "uploaded": result.uploaded,
        "failed": result.failed,
        "errors": result.errors,
    }


@router.post("/launch/{campaign_id}")
async def launch_campaign(campaign_id: str, provider: str = "instantly"):
    """Launch a draft campaign."""
    try:
        client = get_provider(provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not client.is_configured():
        raise HTTPException(
            status_code=503,
            detail=f"{provider} is not configured.",
        )

    try:
        result = client.launch_campaign(campaign_id)
    except Exception as exc:
        logger.exception("Campaign launch failed")
        raise HTTPException(status_code=500, detail=str(exc))

    if not result.success:
        raise HTTPException(status_code=400, detail=result.message)

    return {
        "campaign_id": result.campaign_id,
        "status": result.status,
        "message": result.message,
    }


@router.post("/pause/{campaign_id}")
async def pause_campaign(campaign_id: str, provider: str = "instantly"):
    """Pause an active campaign."""
    try:
        client = get_provider(provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not client.is_configured():
        raise HTTPException(
            status_code=503,
            detail=f"{provider} is not configured.",
        )

    try:
        result = client.pause_campaign(campaign_id)
    except Exception as exc:
        logger.exception("Campaign pause failed")
        raise HTTPException(status_code=500, detail=str(exc))

    if not result.success:
        raise HTTPException(status_code=400, detail=result.message)

    return {
        "campaign_id": result.campaign_id,
        "status": result.status,
        "message": result.message,
    }


@router.get("/status/{campaign_id}")
async def campaign_status(campaign_id: str, provider: str = "instantly"):
    """Get campaign status and analytics."""
    try:
        client = get_provider(provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not client.is_configured():
        raise HTTPException(
            status_code=503,
            detail=f"{provider} is not configured.",
        )

    try:
        result = client.get_campaign_status(campaign_id)
    except Exception as exc:
        logger.exception("Status check failed")
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "campaign_id": result.campaign_id,
        "status": result.status,
        "leads_count": result.leads_count,
        "emails_sent": result.emails_sent,
        "opens": result.opens,
        "replies": result.replies,
        "bounces": result.bounces,
    }


@router.get("/accounts")
async def list_email_accounts(provider: str = "instantly"):
    """List connected email sending accounts."""
    try:
        client = get_provider(provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not client.is_configured():
        raise HTTPException(
            status_code=503,
            detail=f"{provider} is not configured.",
        )

    try:
        accounts = client.list_email_accounts()
    except Exception as exc:
        logger.exception("Failed to list email accounts")
        raise HTTPException(status_code=500, detail=str(exc))

    return {"accounts": accounts, "count": len(accounts)}
