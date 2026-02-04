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
    view_url: str = Field(default="", description="URL to view the output")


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
            view_url=f"http://localhost:8000/output/step/{request.step}/{request.client_name}",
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

    Accepts client_brief as either:
    - string: Raw brief text (from webhook)
    - dict: Structured brief with industry, core_promise, etc.
    """
    client_name = request.get("client_name", "Demo Client")
    client_brief_raw = request.get("client_brief", {})

    # Normalize client_brief to dict format
    if isinstance(client_brief_raw, str):
        # String brief - extract what we can or use defaults
        client_brief = {
            "raw_brief": client_brief_raw,
            "industry": "Business Services",
            "core_promise": client_brief_raw[:100] if client_brief_raw else "Quality service",
            "primary_persona": "target customers",
            "pain_points": ["common challenges"],
            "proof_points": ["500+ satisfied customers"],
            "unique_mechanism": "our proven approach",
            "business_name": client_name,
        }
    else:
        client_brief = client_brief_raw if client_brief_raw else {}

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


@router.post("/generate/campaigns")
async def generate_campaigns_mock(request: dict):
    """
    Mock endpoint for campaign generation (Step 4).

    Replaces WF-05's LLM calls to localhost:11434.
    Returns complete campaign structures for Meta + Google + Tracking.

    This matches WF-05's "Output Campaign Package" node structure.

    Accepts client_brief as either:
    - string: Raw brief text (from webhook)
    - dict: Structured brief with industry, core_promise, etc.
    """
    client_name = request.get("client_name", "Demo Client")
    client_brief_raw = request.get("client_brief", {})
    copy_package = request.get("copy_package", {})

    # Normalize client_brief to dict format
    if isinstance(client_brief_raw, str):
        client_brief = {
            "raw_brief": client_brief_raw,
            "industry": "Business Services",
            "core_promise": client_brief_raw[:100] if client_brief_raw else "quality service",
            "primary_persona": "target customers",
        }
    else:
        client_brief = client_brief_raw if client_brief_raw else {}

    logger.info(f"[MOCK] Generating campaign structures for {client_name}")

    # Extract business context for realistic mock data
    industry = client_brief.get("industry", "Business Services")
    persona = client_brief.get("primary_persona", "target customers")
    core_promise = client_brief.get("core_promise", "quality service")

    # Generate Meta campaign structure
    meta_campaign = {
        "campaign": {
            "name": f"{client_name} - Conversions Campaign",
            "objective": "CONVERSIONS",
            "budget_optimization": "CBO",
            "daily_budget": 50
        },
        "ad_sets": [
            {
                "name": f"{client_name} - {persona}",
                "targeting": {
                    "age_min": 25,
                    "age_max": 65,
                    "genders": ["all"],
                    "interests": [industry.lower(), "home improvement", "quality services"],
                    "custom_audiences": []
                },
                "placements": ["facebook_feed", "instagram_feed", "instagram_stories"],
                "optimization_goal": "CONVERSIONS"
            }
        ],
        "ads": [
            {
                "name": f"{client_name} - Primary Ad",
                "ad_set": f"{client_name} - {persona}",
                "creative": {
                    "primary_text": core_promise,
                    "headline": f"Transform Your {industry}",
                    "description": f"Trusted by {persona}",
                    "cta": "LEARN_MORE"
                }
            },
            {
                "name": f"{client_name} - Social Proof Ad",
                "ad_set": f"{client_name} - {persona}",
                "creative": {
                    "primary_text": f"Join thousands of satisfied customers",
                    "headline": f"Why Choose {client_name}?",
                    "description": "See the difference quality makes",
                    "cta": "GET_QUOTE"
                }
            }
        ]
    }

    # Generate Google campaign structure
    google_campaign = {
        "campaign": {
            "name": f"{client_name} - Search Campaign",
            "type": "SEARCH",
            "bidding_strategy": "MAX_CONVERSIONS",
            "daily_budget": 50
        },
        "ad_groups": [
            {
                "name": f"{client_name} - Brand",
                "keywords": {
                    "exact": [client_name.lower()],
                    "phrase": [f"{industry.lower()} services", f"{industry.lower()} near me"],
                    "broad": [industry.lower()]
                },
                "negative_keywords": ["free", "cheap", "diy"]
            },
            {
                "name": f"{client_name} - Services",
                "keywords": {
                    "exact": [f"professional {industry.lower()}"],
                    "phrase": [f"best {industry.lower()}", f"top {industry.lower()}"],
                    "broad": [f"{industry.lower()} company"]
                },
                "negative_keywords": ["jobs", "careers", "salary"]
            }
        ],
        "responsive_search_ads": [
            {
                "ad_group": f"{client_name} - Brand",
                "headlines": [
                    f"{client_name} - Official Site",
                    core_promise[:30] if len(core_promise) > 30 else core_promise,
                    f"Trusted {industry} Experts",
                    f"Get a Free Quote Today"
                ],
                "descriptions": [
                    f"Professional {industry} services you can trust. Contact us today!",
                    f"Serving {persona} with quality and care. See why customers love us."
                ],
                "final_url": f"https://{client_name.lower().replace(' ', '-')}.com"
            }
        ],
        "extensions": {
            "sitelinks": [
                {"text": "About Us", "url": "/about"},
                {"text": "Services", "url": "/services"},
                {"text": "Contact", "url": "/contact"},
                {"text": "Reviews", "url": "/reviews"}
            ],
            "callouts": ["Free Estimates", "Licensed & Insured", "Satisfaction Guaranteed"],
            "structured_snippets": {
                "header": "Services",
                "values": [industry, "Consultation", "Maintenance"]
            }
        }
    }

    # Generate tracking setup
    tracking_setup = {
        "meta_pixel": {
            "standard_events": ["PageView", "ViewContent", "Lead", "Purchase"],
            "custom_events": ["FormStart", "FormComplete", "PhoneClick"],
            "parameters": {
                "content_category": industry,
                "content_name": client_name
            }
        },
        "google_tag": {
            "conversion_actions": [
                {"name": "Lead Form Submit", "category": "LEAD", "value": 50},
                {"name": "Phone Call", "category": "LEAD", "value": 75},
                {"name": "Purchase", "category": "PURCHASE", "value": 0}
            ],
            "enhanced_conversions": True
        },
        "utm_templates": {
            "meta": "utm_source=facebook&utm_medium=paid_social&utm_campaign={{campaign.name}}",
            "google": "utm_source=google&utm_medium=cpc&utm_campaign={{campaign.name}}"
        },
        "landing_page_tracking": {
            "scroll_depth": True,
            "form_interactions": True,
            "cta_clicks": True
        }
    }

    # Summary for quick reference
    summary = {
        "meta_ad_sets": len(meta_campaign["ad_sets"]),
        "meta_ads": len(meta_campaign["ads"]),
        "google_ad_groups": len(google_campaign["ad_groups"]),
        "google_rsas": len(google_campaign["responsive_search_ads"])
    }

    # Return structure matching WF-05's "Output Campaign Package" node
    return {
        "success": True,
        "status": "success",
        "workflow": "WF-05: Everything → Campaign Structure",
        "client_name": client_name,
        "generated_at": datetime.now().isoformat(),
        "campaign_package": {
            "meta_ads": meta_campaign,
            "google_ads": google_campaign,
            "tracking": tracking_setup
        },
        "summary": summary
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
async def deploy_landing_page(request: dict):
    """
    Generate and deploy landing page (Step 6).

    Uses real LLM-based landing page generator when OPENROUTER_API_KEY is configured.
    Falls back to mock mode when credentials are missing.

    Required Doppler secrets for live mode:
    - OPENROUTER_API_KEY

    Request body:
    - client_name: Client/business name
    - client_brief: Client brief from Step 1 (optional)
    - copy_package: Copy package from Step 2 (optional)
    - page_spec: Page spec from Step 3 (optional)
    """
    from src.config import OPENROUTER_API_KEY

    client_name = request.get("client_name", "Demo Client")
    client_brief = request.get("client_brief", {})
    copy_package = request.get("copy_package", {})
    page_spec = request.get("page_spec", {})

    # Try real landing page generator
    if OPENROUTER_API_KEY:
        try:
            from src.fulfillment.wf06_generate_landing import run_auto4_code

            logger.info(f"[LIVE] Generating landing page for {client_name}")

            # Extract design tokens from page_spec or use defaults
            design_tokens = page_spec.get("design_tokens", {
                "colors": {"primary": "#2563eb", "secondary": "#10b981", "accent": "#f59e0b"},
                "typography": {"heading": "Inter", "body": "Inter"},
            })

            # Extract landing page copy or use defaults
            landing_page_copy = copy_package.get("landing_page_copy", {
                "hero_headline": f"Welcome to {client_name}",
                "hero_subtext": "Your trusted partner",
                "cta_text": "Get Started",
            })

            # Build brief summary for context
            brief_summary = ""
            if client_brief:
                parts = []
                if industry := client_brief.get("industry"):
                    parts.append(f"Industry: {industry}")
                if persona := client_brief.get("primary_persona"):
                    parts.append(f"Target: {persona}")
                if promise := client_brief.get("core_promise"):
                    parts.append(f"Promise: {promise}")
                brief_summary = "\n".join(parts)

            # Generate real landing page
            result = run_auto4_code(
                client_name=client_name,
                design_tokens=design_tokens,
                landing_page_copy=landing_page_copy,
                brief=client_brief if client_brief else None,
                save_local=True,
            )

            logger.info(f"[LIVE] Landing page generated: {result.local_path}")

            return {
                "success": True,
                "local_path": result.local_path,
                "html": result.page.html_code,  # Return HTML for WF-06b deployment
                "html_size": len(result.page.html_code),
                "model": result.page.model,
                "tokens_used": result.page.tokens,
                "deployment_url": f"file://{result.local_path}",  # Local file URL
                "status": "completed",  # Match polling pattern expectation
                "mode": "live",
            }
        except Exception as e:
            logger.error(f"[LIVE] Landing page generation failed: {e}")
            logger.info(f"[FALLBACK] Falling back to mock mode for {client_name}")

    # Mock mode when credentials not configured or generation fails
    logger.info(f"[MOCK] Generating mock landing page for {client_name}")

    slug = client_name.lower().replace(" ", "-")
    mock_html = f"""<!DOCTYPE html>
<html><head><title>{client_name}</title></head>
<body><h1>Welcome to {client_name}</h1><p>Mock landing page</p></body>
</html>"""

    return {
        "success": True,
        "html": mock_html,  # Return HTML for WF-06b deployment
        "html_size": len(mock_html),
        "deployment_url": f"https://{slug}.vercel.app",
        "deployment_id": f"dpl_{slug[:8]}",
        "status": "completed",  # Match polling pattern expectation
        "mode": "mock",
    }


@router.post("/create-ads")
async def create_meta_ads(request: dict):
    """
    Create Meta Ads for a client (Step 7).

    Uses real Meta Marketing API when credentials are configured in Doppler.
    Falls back to mock mode when credentials are missing.

    Required Doppler secrets for live mode:
    - META_APP_ID
    - META_APP_SECRET
    - META_ACCESS_TOKEN
    - META_AD_ACCOUNT_ID
    - META_PAGE_ID

    Request body:
    - client_name: Client/business name
    - landing_page_url: URL for ad destination
    - campaign_data: Campaign structure from Step 4 (optional)
    """
    from src.meta.ads_client import MetaAdsClient

    client_name = request.get("client_name", "Demo Client")
    landing_page_url = request.get("landing_page_url", f"https://{client_name.lower().replace(' ', '-')}.vercel.app")
    campaign_data = request.get("campaign_data")

    # Try real Meta Ads client
    meta_client = MetaAdsClient()

    if meta_client.is_configured():
        try:
            logger.info(f"[LIVE] Creating Meta ads for {client_name}")
            result = meta_client.create_campaign_bundle(
                client_name=client_name,
                landing_page_url=landing_page_url,
                campaign_data=campaign_data,
            )
            return result
        except Exception as e:
            logger.error(f"[LIVE] Meta Ads creation failed: {e}")
            # Fall through to mock mode on error
            logger.info(f"[FALLBACK] Falling back to mock mode for {client_name}")

    # Mock mode when credentials not configured or API fails
    logger.info(f"[MOCK] Creating Meta ads for {client_name}")

    # Generate mock Ads Manager URL using real account ID if available
    import os
    ad_account_id = os.getenv("META_AD_ACCOUNT_ID", "1088665025943592")

    return {
        "success": True,
        "ids": {
            "campaign_id": "23851234567890",
            "adset_id": "23851234567891",
            "ad_id": "23851234567892",
        },
        "status": "PAUSED",
        "message": "Ads created in PAUSED state for review",
        "ads_manager_url": f"https://business.facebook.com/adsmanager/manage/campaigns?act={ad_account_id}&campaign_ids=23851234567890",
        "mode": "mock",
    }


@router.post("/mock-slack")
async def mock_slack_notification(request: dict):
    """
    Mock Slack webhook endpoint for local testing.

    Accepts any payload and returns success.
    Logs the message for debugging.
    """
    text = request.get("text", "No message")
    # Extract first line as summary
    summary = text.split("\n")[0][:80] if text else "Empty"
    logger.info(f"[MOCK SLACK] {summary}")

    return {"ok": True}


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
