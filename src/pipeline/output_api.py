"""
REST API for Pipeline Output Storage (WF-07 Integration)

Two-Layer Architecture (N13):
- n8n orchestrates: triggers, routing, notifications
- Python handles logic: output storage, retrieval

Endpoints:
- POST /output/store - Store step output
- GET /output/step/{step}/{client_name} - Retrieve step output
"""

import logging
import uuid
from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Create router for mounting in main app
router = APIRouter(prefix="/output", tags=["output"])

# In-memory storage for step outputs
# In production, this would be backed by a database or file system
_output_store: dict[str, dict] = {}


# =============================================================================
# Request/Response Models
# =============================================================================

class OutputStoreRequest(BaseModel):
    """Request to store a step output."""
    step: int = Field(..., description="Step number (1-7)")
    step_name: str = Field(..., description="Step name (e.g., 'Client Brief')")
    client_name: str = Field(..., description="Client/company name")
    data: dict = Field(default_factory=dict, description="Step output data")


class OutputStoreResponse(BaseModel):
    """Response from storing step output."""
    success: bool
    output_id: str
    step: int
    step_name: str
    timestamp: str


class OutputRetrieveResponse(BaseModel):
    """Response from retrieving step output."""
    step: int
    step_name: str
    client_name: str
    data: dict
    timestamp: str


# =============================================================================
# Helper Functions
# =============================================================================

def _make_key(step: int, client_name: str) -> str:
    """Generate storage key from step and client name."""
    # Normalize client name for consistent key generation
    normalized = client_name.lower().strip().replace(" ", "_")
    return f"step{step}_{normalized}"


# =============================================================================
# Endpoints
# =============================================================================

@router.post("/store", response_model=OutputStoreResponse)
async def store_output(request: OutputStoreRequest):
    """
    Store step output from WF-07.

    Each step stores its output for:
    1. Downstream steps to use as input
    2. Final assembly into complete package
    3. Audit trail of pipeline execution

    Key is: step{N}_{normalized_client_name}
    """
    try:
        key = _make_key(request.step, request.client_name)
        output_id = f"{key}_{uuid.uuid4().hex[:8]}"
        timestamp = datetime.now().isoformat()

        # Store the output
        _output_store[key] = {
            "output_id": output_id,
            "step": request.step,
            "step_name": request.step_name,
            "client_name": request.client_name,
            "data": request.data,
            "timestamp": timestamp,
        }

        logger.info(f"Stored output for {request.client_name} step {request.step}: {request.step_name}")

        return OutputStoreResponse(
            success=True,
            output_id=output_id,
            step=request.step,
            step_name=request.step_name,
            timestamp=timestamp,
        )

    except Exception as e:
        logger.error(f"Failed to store output: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/step/{step}/{client_name}", response_model=OutputRetrieveResponse)
async def retrieve_output(step: int, client_name: str):
    """
    Retrieve step output by step number and client name.

    Used by:
    1. Downstream steps needing previous step output
    2. Final assembly gathering all step outputs
    3. Debugging and audit
    """
    key = _make_key(step, client_name)

    if key not in _output_store:
        raise HTTPException(
            status_code=404,
            detail=f"Output not found for step {step} and client '{client_name}'"
        )

    stored = _output_store[key]

    return OutputRetrieveResponse(
        step=stored["step"],
        step_name=stored["step_name"],
        client_name=stored["client_name"],
        data=stored["data"],
        timestamp=stored["timestamp"],
    )


# =============================================================================
# Mock Generation Endpoints (for local testing)
# In production, these call actual LLM services
# =============================================================================

@router.post("/generate/copy")
async def generate_copy_mock(request: dict):
    """
    Mock endpoint for copy package generation (Step 2).

    In production, this would call WF-03 or an LLM service.
    For local testing, returns stub data.
    """
    client_name = request.get("client_name", "Demo Client")
    client_brief = request.get("client_brief", {})

    logger.info(f"[MOCK] Generating copy package for {client_name}")

    return {
        "success": True,
        "client_name": client_name,
        "copy_package": {
            "messaging_foundation": {
                "headline": f"Transform Your {client_brief.get('industry', 'Business')} Today",
                "subheadline": client_brief.get("core_promise", "Experience the difference"),
                "value_propositions": client_brief.get("proof_points", ["Quality", "Trust", "Results"]),
            },
            "landing_page_copy": {
                "hero_headline": f"{client_brief.get('business_name', 'We')} - {client_brief.get('core_promise', 'Your Success Partner')}",
                "hero_subtext": f"For {client_brief.get('primary_persona', 'ambitious professionals')}",
                "cta_text": "Get Started Today",
            },
            "meta_ad_variations": [
                {"headline": f"Tired of {client_brief.get('pain_points', ['problems'])[0] if client_brief.get('pain_points') else 'problems'}?", "primary_text": client_brief.get("core_promise", "We can help")},
                {"headline": f"Discover {client_brief.get('unique_mechanism', 'our approach')}", "primary_text": f"Join {client_brief.get('proof_points', ['500+'])[0] if client_brief.get('proof_points') else '500+'} satisfied customers"},
            ],
        }
    }


@router.post("/generate/page-spec")
async def generate_page_spec_mock(request: dict):
    """
    Mock endpoint for page spec generation (Step 3).

    In production, this would call WF-04 or an LLM service.
    """
    client_name = request.get("client_name", "Demo Client")

    logger.info(f"[MOCK] Generating page spec for {client_name}")

    return {
        "success": True,
        "client_name": client_name,
        "page_spec": {
            "design_tokens": {
                "colors": {"primary": "#2563eb", "secondary": "#10b981", "accent": "#f59e0b"},
                "typography": {"heading": "Inter", "body": "Inter"},
            },
            "sections": ["hero", "features", "testimonials", "pricing", "cta", "footer"],
            "imagery": ["hero_background", "feature_icons", "testimonial_photos"],
        }
    }


@router.post("/generate/landing-page")
async def generate_landing_page_mock(request: dict):
    """
    Mock endpoint for landing page generation (Step 5).

    Returns a job_id for polling pattern compatibility.
    """
    client_name = request.get("client_name", "Demo Client")

    logger.info(f"[MOCK] Generating landing page for {client_name}")

    # Return job_id for async pattern compatibility
    import uuid
    job_id = f"job_{uuid.uuid4().hex[:12]}"

    # Store job result immediately (mock completes instantly)
    _output_store[f"job_{job_id}"] = {
        "status": "completed",
        "result": {
            "html": f"<html><head><title>{client_name}</title></head><body><h1>Welcome to {client_name}</h1></body></html>",
            "platforms_generated": ["html", "vercel"],
        }
    }

    return {
        "success": True,
        "job_id": job_id,
        "status": "processing",
    }


@router.get("/job-status")
async def get_job_status(job_id: str):
    """
    Check job status for async operations.
    """
    job_key = f"job_{job_id}"

    if job_key in _output_store:
        job = _output_store[job_key]
        return {
            "job_id": job_id,
            "status": job.get("status", "completed"),
            **job.get("result", {})
        }

    return {
        "job_id": job_id,
        "status": "not_found",
    }


@router.post("/deploy/landing-page")
async def deploy_landing_page_mock(request: dict):
    """
    Mock endpoint for Vercel deployment (Step 6).
    """
    client_name = request.get("client_name", "Demo Client")

    logger.info(f"[MOCK] Deploying landing page for {client_name}")

    # Generate mock deployment URL
    slug = client_name.lower().replace(" ", "-")

    return {
        "success": True,
        "deployment_url": f"https://{slug}.vercel.app",
        "deployment_id": f"dpl_{slug[:8]}",
        "status": "ready",
    }


@router.post("/create-ads")
async def create_meta_ads_mock(request: dict):
    """
    Mock endpoint for Meta Ads creation (Step 7).
    """
    client_name = request.get("client_name", "Demo Client")

    logger.info(f"[MOCK] Creating Meta ads for {client_name}")

    return {
        "success": True,
        "ids": {
            "campaign_id": "23851234567890",
            "adset_id": "23851234567891",
            "ad_id": "23851234567892",
        },
        "status": "PAUSED",
        "message": "Ads created in PAUSED state for review",
    }


@router.get("/client/{client_name}")
async def list_client_outputs(client_name: str):
    """
    List all stored outputs for a client.

    Useful for:
    1. Seeing pipeline progress
    2. Debugging which steps have completed
    3. Final assembly verification
    """
    normalized = client_name.lower().strip().replace(" ", "_")

    outputs = []
    for key, stored in _output_store.items():
        if normalized in key:
            outputs.append({
                "step": stored["step"],
                "step_name": stored["step_name"],
                "timestamp": stored["timestamp"],
            })

    outputs.sort(key=lambda x: x["step"])

    return {
        "client_name": client_name,
        "outputs": outputs,
        "count": len(outputs),
    }
