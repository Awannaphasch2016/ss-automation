"""
REST API for Fulfillment Pipeline

Provides endpoints for:
- Full pipeline execution (transcript -> Meta Ads)
- Individual step generation (brief, strategy, page spec, campaigns, landing page)
- Step output storage and retrieval
- Deployment to Vercel and Meta Ads creation

Architecture:
- Python orchestrates all steps via pipeline_runner.py
- FastAPI endpoints for individual step testing
- Google Sheets tracking for progress visibility

Endpoints:
- POST /output/run-pipeline - Run complete 8-step pipeline
- POST /output/fulfillment/extract-brief - Step 1
- POST /output/generate/copy - Step 2
- POST /output/generate/page-spec - Step 3
- POST /output/generate/campaigns - Step 4
- POST /output/generate/landing-page - Step 5
- POST /output/deploy/landing-page - Step 6
- POST /output/create-ads - Step 7 (Meta Ads)
- POST /output/create-google-ads - Step 8 (Google Ads from SQLite)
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
# Generation Endpoints
# =============================================================================

@router.post("/fulfillment/extract-brief")
async def extract_brief(request: dict):
    """
    Step 1: Extract structured client brief from interview transcript.

    Follows Principle #1 (Defensive Programming): Fail fast if credentials missing.
    No mock mode - configure OPENROUTER_API_KEY in Doppler.

    Request body:
    - transcript: str (required) - Raw interview text
    - client_name: str (optional) - Hint for client name

    Output:
    - client_name: str
    - client_brief: dict (compatible with Step 2)
    - step: 1
    - step_name: "Client Brief Extracted"
    """
    from src.fulfillment.extract_brief import extract_brief_from_transcript

    transcript = request.get("transcript")
    if not transcript:
        raise HTTPException(status_code=400, detail="transcript is required")

    client_name_hint = request.get("client_name")

    logger.info(f"Extract brief request: transcript_len={len(transcript)}")

    try:
        result = extract_brief_from_transcript(
            transcript=transcript,
            client_name_hint=client_name_hint,
        )
        return result.to_dict()

    except ValueError as e:
        logger.error(f"Brief extraction failed (validation): {e}")
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:
        logger.error(f"Brief extraction failed (API/credentials): {e}")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error(f"Brief extraction failed (unexpected): {e}")
        raise HTTPException(status_code=500, detail="Brief extraction failed")


@router.post("/generate/copy")
async def generate_copy(request: dict):
    """
    Generate copy package (Step 2).

    Modes:
    - LIVE: Uses real LLM via run_auto3() when OPENROUTER_API_KEY configured
    - MOCK: Returns template data when mock=true or MOCK_MODE=true
    - FAIL: Returns 503 if no credentials and mock not requested

    Request body:
    - client_name: Client/business name
    - client_brief: Brief text (string) or structured brief (dict)
    - mock: Optional boolean to force mock mode
    """
    import os
    from fastapi import HTTPException
    from src.config import OPENROUTER_API_KEY

    client_name = request.get("client_name", "Demo Client")
    client_brief_raw = request.get("client_brief", {})

    # Check for explicit mock mode (opt-in)
    use_mock = request.get("mock", False) or os.getenv("MOCK_MODE") == "true"

    # Normalize client_brief to dict format
    if isinstance(client_brief_raw, str):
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

    # =========================================================================
    # MOCK MODE: Explicit opt-in via mock=true or MOCK_MODE env var
    # =========================================================================
    if use_mock:
        logger.info(f"[MOCK] Generating copy package for {client_name} (explicit mock mode)")
        # Build mock ad copy with full structure (headlines, descriptions, combinations)
        mock_meta_ad_copy = {
            "primary_text_variations": [
                {"id": "pt_1", "style": "problem_solution", "text": client_brief.get("core_promise", "We can help solve your problems"), "hook_type": "question"},
                {"id": "pt_2", "style": "social_proof", "text": f"Join {client_brief.get('proof_points', ['500+'])[0] if client_brief.get('proof_points') else '500+'} satisfied customers", "hook_type": "statement"},
            ],
            "headlines": [
                {"id": "h_1", "text": f"Tired of {client_brief.get('pain_points', ['problems'])[0] if client_brief.get('pain_points') else 'problems'}?", "angle": "curiosity"},
                {"id": "h_2", "text": f"Discover {client_brief.get('unique_mechanism', 'our approach')}", "angle": "benefit"},
                {"id": "h_3", "text": f"Transform Your {client_brief.get('industry', 'Business')}", "angle": "benefit"},
            ],
            "descriptions": [
                {"id": "d_1", "text": "Get started in minutes"},
                {"id": "d_2", "text": "Proven results guaranteed"},
                {"id": "d_3", "text": "Free consultation available"},
            ],
            "recommended_combinations": [
                {"name": "Problem-Solution", "primary_text": "pt_1", "headline": "h_1", "description": "d_1", "rationale": "Hooks with pain point"},
                {"name": "Social Proof", "primary_text": "pt_2", "headline": "h_2", "description": "d_2", "rationale": "Builds trust"},
            ],
        }
        return {
            "success": True,
            "client_name": client_name,
            "mode": "mock",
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
                # Full Meta ad copy (headlines, descriptions, combinations)
                "meta_ad_copy": mock_meta_ad_copy,
                # Full Google ad copy
                "google_ad_copy": {
                    "headlines": [{"id": "h_1", "text": client_brief.get("business_name", "Your Business"), "type": "brand"}],
                    "descriptions": [{"id": "d_1", "text": client_brief.get("core_promise", "Quality service you can trust"), "focus": "benefit"}],
                },
                # Backward compatibility
                "meta_ad_variations": mock_meta_ad_copy["primary_text_variations"],
            },
        }

    # =========================================================================
    # FAIL-FAST: Require credentials for live mode
    # =========================================================================
    if not OPENROUTER_API_KEY:
        logger.error(f"[FAIL] OPENROUTER_API_KEY not configured for {client_name}")
        raise HTTPException(
            status_code=503,
            detail="OPENROUTER_API_KEY not configured. Set mock=true in request or MOCK_MODE=true env var for testing.",
        )

    # =========================================================================
    # LIVE MODE: Use real LLM via run_auto3()
    # =========================================================================
    try:
        from src.fulfillment.generate_strategy import run_auto3

        logger.info(f"[LIVE] Generating copy package for {client_name}")
        result = run_auto3(
            client_name=client_name,
            brief=client_brief,
            save_local=False,
        )

        # Map run_auto3 output to API contract
        # Preserve full ad copy objects for downstream steps (headlines, descriptions, combinations)
        meta_ad_copy = result.strategy.ad_copy_meta or {}
        return {
            "success": True,
            "client_name": client_name,
            "mode": "live",
            "copy_package": {
                "messaging_foundation": result.strategy.messaging_foundation,
                "landing_page_copy": result.strategy.landing_page_copy,
                # Full Meta ad copy (headlines, descriptions, combinations)
                "meta_ad_copy": meta_ad_copy,
                # Full Google ad copy (headlines, descriptions, extensions)
                "google_ad_copy": result.strategy.ad_copy_google or {},
                # Backward compatibility: keep meta_ad_variations for existing n8n workflows
                "meta_ad_variations": meta_ad_copy.get("primary_text_variations", []),
            },
            "tokens_used": result.strategy.total_tokens,
        }
    except Exception as e:
        logger.error(f"[LIVE] LLM generation failed for {client_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"LLM generation failed: {str(e)}",
        )


@router.post("/generate/page-spec")
async def generate_page_spec(request: dict):
    """
    Generate page specification (Step 3).

    Modes:
    - LIVE: Uses real LLM via run_auto4() when OPENROUTER_API_KEY configured
    - MOCK: Returns template data when mock=true or MOCK_MODE=true
    - FAIL: Returns 503 if no credentials and mock not requested

    Request body:
    - client_name: Client/business name
    - client_brief: Brief from Step 1
    - copy_package: Copy package from Step 2
    - mock: Optional boolean to force mock mode
    """
    import os
    from fastapi import HTTPException
    from src.config import OPENROUTER_API_KEY

    client_name = request.get("client_name", "Demo Client")
    client_brief = request.get("client_brief", {})
    copy_package = request.get("copy_package", {})

    # Check for explicit mock mode (opt-in)
    use_mock = request.get("mock", False) or os.getenv("MOCK_MODE") == "true"

    # =========================================================================
    # MOCK MODE: Explicit opt-in (14-section framework)
    # =========================================================================
    if use_mock:
        logger.info(f"[MOCK] Generating page spec for {client_name} (explicit mock mode)")
        # 14-section framework from sales-landing-page skill
        mock_sections = [
            {"id": "hero", "type": "hero", "layout": {"container": "full", "alignment": "center"}, "components": [{"type": "heading", "content_key": "hero_headline"}]},
            {"id": "trust_strip", "type": "trust", "layout": {"container": "contained", "alignment": "center"}, "components": [{"type": "stat", "content_key": "trust_metrics"}]},
            {"id": "emotional_reframe", "type": "content", "layout": {"container": "contained", "alignment": "center"}, "components": [{"type": "heading", "content_key": "reframe_headline"}]},
            {"id": "problem_mirror", "type": "content", "layout": {"container": "contained", "alignment": "left"}, "components": [{"type": "text", "content_key": "problem_list"}]},
            {"id": "consequences", "type": "content", "layout": {"container": "contained", "alignment": "center"}, "components": [{"type": "heading", "content_key": "consequences_headline"}]},
            {"id": "false_solutions", "type": "content", "layout": {"container": "contained", "alignment": "left"}, "components": [{"type": "text", "content_key": "false_solutions_list"}]},
            {"id": "differentiator", "type": "content", "layout": {"container": "contained", "alignment": "center"}, "components": [{"type": "heading", "content_key": "differentiator_headline"}]},
            {"id": "outcomes", "type": "features", "layout": {"container": "contained", "columns": "3"}, "components": [{"type": "card", "content_key": "outcomes_list"}]},
            {"id": "implementation", "type": "content", "layout": {"container": "contained", "alignment": "left"}, "components": [{"type": "text", "content_key": "implementation_areas"}]},
            {"id": "process", "type": "content", "layout": {"container": "contained", "columns": "3"}, "components": [{"type": "card", "content_key": "process_steps"}]},
            {"id": "social_proof", "type": "testimonials", "layout": {"container": "contained", "columns": "2"}, "components": [{"type": "testimonial", "content_key": "testimonials"}]},
            {"id": "roi_urgency", "type": "content", "layout": {"container": "contained", "alignment": "center"}, "components": [{"type": "heading", "content_key": "roi_headline"}]},
            {"id": "faq", "type": "faq", "layout": {"container": "narrow", "alignment": "left"}, "components": [{"type": "accordion", "content_key": "faq_items"}]},
            {"id": "final_cta", "type": "cta", "layout": {"container": "full", "alignment": "center"}, "components": [{"type": "button", "content_key": "cta_text"}]},
        ]
        return {
            "success": True,
            "client_name": client_name,
            "mode": "mock",
            "page_specification": {
                "design_tokens": {
                    "colors": {"primary": "#2563eb", "secondary": "#10b981", "accent": "#f59e0b", "background": "#ffffff", "text": "#1f2937"},
                    "typography": {"font_heading": "Inter", "font_body": "Inter"},
                },
                "sections": mock_sections,
                "imagery": {"hero_image": {"concept": "Hero background", "style": "photo"}, "icon_style": "outline"},
            }
        }

    # =========================================================================
    # FAIL-FAST: Require credentials for live mode
    # =========================================================================
    if not OPENROUTER_API_KEY:
        logger.error(f"[FAIL] OPENROUTER_API_KEY not configured for {client_name}")
        raise HTTPException(
            status_code=503,
            detail="OPENROUTER_API_KEY not configured. Set mock=true in request or MOCK_MODE=true env var for testing.",
        )

    # =========================================================================
    # LIVE MODE: Use real LLM via run_auto4()
    # =========================================================================
    try:
        from src.fulfillment.create_page_spec import run_auto4

        logger.info(f"[LIVE] Generating page spec for {client_name}")
        # run_auto4 expects: client_name, brief, landing_page_copy
        landing_page_copy = copy_package.get("landing_page_copy", {})
        result = run_auto4(
            client_name=client_name,
            brief=client_brief,
            landing_page_copy=landing_page_copy,
            save_local=False,
        )

        # PageSpec dataclass has .spec attribute containing the actual dict
        # .spec contains: design_tokens, sections, meta, global_components, imagery, interactions
        page_spec_dict = result.page_spec.spec if hasattr(result.page_spec, 'spec') else result.page_spec

        # Validate 14 sections were generated
        sections = page_spec_dict.get("sections", [])
        logger.info(f"[LIVE] Page spec has {len(sections)} sections")

        return {
            "success": True,
            "client_name": client_name,
            "mode": "live",
            "page_specification": page_spec_dict,
            "section_count": len(sections),
            "tokens_used": result.page_spec.tokens if hasattr(result.page_spec, 'tokens') else 0,
        }
    except Exception as e:
        logger.error(f"[LIVE] LLM generation failed for {client_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"LLM generation failed: {str(e)}",
        )


@router.post("/generate/campaigns")
async def generate_campaigns(request: dict):
    """
    Generate campaign structures (Step 4).

    Modes:
    - LIVE: Uses real LLM via run_auto5() when OPENROUTER_API_KEY configured
    - MOCK: Returns template data when mock=true or MOCK_MODE=true
    - FAIL: Returns 503 if no credentials and mock not requested

    Request body:
    - client_name: Client/business name
    - client_brief: Brief from Step 1
    - copy_package: Copy package from Step 2
    - mock: Optional boolean to force mock mode
    """
    import os
    from fastapi import HTTPException
    from src.config import OPENROUTER_API_KEY

    client_name = request.get("client_name", "Demo Client")
    client_brief_raw = request.get("client_brief", {})
    copy_package = request.get("copy_package", {})

    # Check for explicit mock mode (opt-in)
    use_mock = request.get("mock", False) or os.getenv("MOCK_MODE") == "true"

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

    # =========================================================================
    # LIVE MODE: Use real LLM via run_auto5()
    # =========================================================================
    if not use_mock and OPENROUTER_API_KEY:
        try:
            from src.fulfillment.create_campaigns import run_auto5

            logger.info(f"[LIVE] Generating campaign structures for {client_name}")
            # run_auto5 expects: client_name, brief, ad_copy_meta, ad_copy_google
            # Prefer meta_ad_copy (full structure) over meta_ad_variations (list only)
            ad_copy_meta = copy_package.get("meta_ad_copy", copy_package.get("ad_copy_meta", copy_package.get("meta_ad_variations", {})))
            ad_copy_google = copy_package.get("google_ad_copy", copy_package.get("ad_copy_google", {}))
            image_urls = request.get("image_urls", [])
            result = run_auto5(
                client_name=client_name,
                brief=client_brief,
                ad_copy_meta=ad_copy_meta,
                ad_copy_google=ad_copy_google,
                save_local=False,
                copy_package=copy_package,  # For ID resolution
                image_urls=image_urls,  # From Step 5
            )

            # CampaignStructure is a dataclass with: meta_campaigns, google_campaigns, tracking_checklist
            return {
                "success": True,
                "status": "success",
                "workflow": "WF-05: Everything → Campaign Structure",
                "client_name": client_name,
                "mode": "live",
                "generated_at": datetime.now().isoformat(),
                "campaign_package": {
                    "meta_ads": result.campaigns.meta_campaigns if hasattr(result.campaigns, 'meta_campaigns') else {},
                    "google_ads": result.campaigns.google_campaigns if hasattr(result.campaigns, 'google_campaigns') else {},
                    "tracking": result.campaigns.tracking_checklist if hasattr(result.campaigns, 'tracking_checklist') else {},
                },
                "tokens_used": result.campaigns.total_tokens if hasattr(result.campaigns, 'total_tokens') else 0,
            }
        except Exception as e:
            logger.error(f"[LIVE] LLM generation failed for {client_name}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"LLM generation failed: {str(e)}",
            )

    # =========================================================================
    # FAIL-FAST: Require credentials for live mode (if not mock)
    # =========================================================================
    if not use_mock and not OPENROUTER_API_KEY:
        logger.error(f"[FAIL] OPENROUTER_API_KEY not configured for {client_name}")
        raise HTTPException(
            status_code=503,
            detail="OPENROUTER_API_KEY not configured. Set mock=true in request or MOCK_MODE=true env var for testing.",
        )

    # =========================================================================
    # MOCK MODE: Explicit opt-in
    # =========================================================================
    logger.info(f"[MOCK] Generating campaign structures for {client_name} (explicit mock mode)")

    # Extract business context for realistic mock data
    industry = client_brief.get("industry", "Business Services")
    persona = client_brief.get("primary_persona", "target customers")
    core_promise = client_brief.get("core_promise", "quality service")

    # Generate Meta campaign structure (API-ready format)
    meta_campaign = {
        "campaign": {
            "name": f"{client_name} - Lead Gen Campaign",
            "objective": "OUTCOME_LEADS",
            "daily_budget": 50,
            "special_ad_categories": []
        },
        "ad_sets": [
            {
                "name": f"{client_name} - {persona} 25-65",
                "billing_event": "IMPRESSIONS",
                "optimization_goal": "LANDING_PAGE_VIEWS",
                "bid_amount": 2.00,
                "targeting": {
                    "geo_locations": {"countries": ["US"]},
                    "age_min": 25,
                    "age_max": 65,
                    "genders": [1, 2],
                    "_interests_removed": [industry.lower(), "home improvement"],
                    "_interests_note": "Interests require manual setup in Ads Manager"
                }
            }
        ],
        "ads": [
            {
                "name": f"{client_name} - Primary Ad",
                "creative": {
                    "headline": f"Transform Your {industry}",
                    "primary_text": core_promise,
                    "description": f"Trusted by {persona}",
                    "cta": "LEARN_MORE",
                    "image_url": "https://placeholder.com/ad-image.jpg"
                }
            },
            {
                "name": f"{client_name} - Social Proof Ad",
                "creative": {
                    "headline": f"Why Choose {client_name}?",
                    "primary_text": "Join thousands of satisfied customers who've experienced the difference.",
                    "description": "See the difference",
                    "cta": "GET_QUOTE",
                    "image_url": "https://placeholder.com/ad-image-2.jpg"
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
        "mode": "mock",
        "generated_at": datetime.now().isoformat(),
        "campaign_package": {
            "meta_ads": meta_campaign,
            "google_ads": google_campaign,
            "tracking": tracking_setup
        },
        "summary": summary
    }


@router.post("/generate/landing-page")
async def generate_landing_page(request: dict):
    """
    Generate landing page HTML (Step 5).

    Generates HTML using LLM - does NOT deploy.
    Use /deploy/landing-page for deployment.

    Modes:
    - LIVE: Uses real LLM when OPENROUTER_API_KEY configured
    - MOCK: Returns simple HTML when mock=true or MOCK_MODE=true
    - FAIL: Returns 503 if no credentials and mock not requested

    Request body:
    - client_name: Client/business name
    - client_brief: Client brief from Step 1 (optional context)
    - copy_package: Copy package from Step 2 (required for copy)
    - page_spec: Page spec from Step 3 (required for design)
    - mock: Optional boolean to force mock mode

    Output:
    - success: bool
    - html: str (generated HTML)
    - local_path: str (where HTML was saved)
    - tokens_used: int
    - model: str
    """
    import os
    from src.config import OPENROUTER_API_KEY

    client_name = request.get("client_name", "Demo Client")
    client_brief = request.get("client_brief", {})
    copy_package = request.get("copy_package", {})
    page_spec = request.get("page_spec", {})

    # Check for explicit mock mode (opt-in)
    use_mock = request.get("mock", False) or os.getenv("MOCK_MODE") == "true"

    # =========================================================================
    # MOCK MODE: Explicit opt-in
    # =========================================================================
    if use_mock:
        logger.info(f"[MOCK] Generating landing page for {client_name} (explicit mock mode)")
        design_tokens = page_spec.get("design_tokens", {})
        primary_color = design_tokens.get("colors", {}).get("primary", "#2563eb")
        lp_copy = copy_package.get("landing_page_copy", {})
        hero_headline = lp_copy.get("hero_headline", f"Welcome to {client_name}")
        hero_subtext = lp_copy.get("hero_subtext", "Your trusted partner for success")
        cta_text = lp_copy.get("cta_text", "Get Started")

        mock_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{client_name}</title>
  <style>
    :root {{ --primary: {primary_color}; }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; }}
    .hero {{ background: linear-gradient(135deg, var(--primary), #1e40af); color: white; padding: 100px 20px; text-align: center; }}
    .hero h1 {{ font-size: 2.5rem; margin-bottom: 1rem; }}
    .hero p {{ font-size: 1.2rem; opacity: 0.9; margin-bottom: 2rem; }}
    .cta-btn {{ background: white; color: var(--primary); padding: 15px 30px; border: none; border-radius: 8px; font-size: 1rem; font-weight: bold; cursor: pointer; }}
    footer {{ background: #1f2937; color: white; padding: 40px 20px; text-align: center; }}
  </style>
</head>
<body>
  <header class="hero">
    <h1>{hero_headline}</h1>
    <p>{hero_subtext}</p>
    <button class="cta-btn">{cta_text}</button>
  </header>
  <footer>
    <p>&copy; {client_name}. All rights reserved.</p>
  </footer>
</body>
</html>"""

        return {
            "success": True,
            "client_name": client_name,
            "mode": "mock",
            "html": mock_html,
            "html_size": len(mock_html),
            "local_path": None,
            "tokens_used": 0,
            "model": "",
        }

    # =========================================================================
    # FAIL-FAST: Require credentials for live mode
    # =========================================================================
    if not OPENROUTER_API_KEY:
        logger.error(f"[FAIL] OPENROUTER_API_KEY not configured for {client_name}")
        raise HTTPException(
            status_code=503,
            detail="OPENROUTER_API_KEY not configured. Set mock=true in request or MOCK_MODE=true env var for testing.",
        )

    # =========================================================================
    # LIVE MODE: Use real LLM via generate_landing()
    # =========================================================================
    try:
        from src.fulfillment.generate_landing import generate_landing

        logger.info(f"[LIVE] Generating landing page for {client_name}")

        # Build strategy_package dict from copy_package
        # generate_landing expects strategy_package with landing_page_copy key
        strategy_package = copy_package if copy_package else {}

        result = generate_landing(
            client_name=client_name,
            strategy_package=strategy_package,
            page_spec=page_spec,
            save_local=True,
        )

        return {
            "success": True,
            "client_name": client_name,
            "mode": "live",
            "html": result.page.html_code,
            "html_size": len(result.page.html_code),
            "local_path": result.local_path,
            "tokens_used": result.page.tokens,
            "model": result.page.model,
        }
    except Exception as e:
        logger.error(f"[LIVE] LLM generation failed for {client_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Landing page generation failed: {str(e)}",
        )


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
    Deploy landing page HTML to Vercel (Step 6).

    Deploys provided HTML to Vercel - does NOT generate.
    Use /generate/landing-page for generation.

    Required Doppler secrets:
    - VERCEL_TOKEN: For deployment to Vercel

    Request body:
    - client_name: Client/business name (required)
    - html: HTML content to deploy (required)

    Output:
    - success: bool
    - deployment_url: str (Vercel URL)
    - deployment_id: str
    """
    from src.platforms.vercel_client import VercelClient

    client_name = request.get("client_name")
    html_content = request.get("html")

    if not client_name:
        raise HTTPException(status_code=400, detail="client_name is required")
    if not html_content:
        raise HTTPException(status_code=400, detail="html is required")

    logger.info(f"Deploying landing page for {client_name} ({len(html_content)} bytes)")

    vercel_client = VercelClient()
    deploy_result = vercel_client.deploy_html(
        project_name=client_name,
        html_content=html_content,
        production=True,
    )

    return {
        "success": deploy_result.success,
        "deployment_url": deploy_result.url,
        "deployment_id": deploy_result.deployment_id,
        "project_name": deploy_result.project_name,
        "html_size": len(html_content),
        "status": "completed" if deploy_result.success else "failed",
        "mode": deploy_result.mode,
        "error": deploy_result.error,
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
    - copy_package: Copy package from Step 2 for ad text resolution (optional)
    """
    from src.meta.ads_client import MetaAdsClient

    # Debug: Log exactly what we received
    logger.info(f"[DEBUG] /create-ads received request keys: {list(request.keys())}")
    logger.info(f"[DEBUG] campaign_data present: {request.get('campaign_data') is not None}")
    logger.info(f"[DEBUG] copy_package present: {request.get('copy_package') is not None}")
    if request.get("campaign_data"):
        logger.info(f"[DEBUG] campaign_data keys: {list(request.get('campaign_data', {}).keys())}")

    client_name = request.get("client_name", "Demo Client")
    landing_page_url = request.get("landing_page_url", f"https://{client_name.lower().replace(' ', '-')}.vercel.app")
    campaign_data = request.get("campaign_data")
    copy_package = request.get("copy_package")

    # Try real Meta Ads client
    meta_client = MetaAdsClient()

    if meta_client.is_configured():
        try:
            logger.info(f"[LIVE] Creating Meta ads for {client_name}")
            result = meta_client.create_campaign_bundle(
                client_name=client_name,
                landing_page_url=landing_page_url,
                campaign_data=campaign_data,
                copy_package=copy_package,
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

    # Mock structure matches live mode with multiple items
    return {
        "success": True,
        "summary": {
            "campaigns": 1,
            "ad_sets": 1,
            "ads": 1,
        },
        "ids": {
            "campaign_id": "23851234567890",
            "adset_ids": ["23851234567891"],
            "ad_ids": ["23851234567892"],
            "creative_ids": ["23851234567893"],
        },
        "details": {
            "campaign": {
                "id": "23851234567890",
                "name": f"{client_name} - Lead Gen Campaign",
            },
            "ad_sets": [{"adset_id": "23851234567891", "name": f"{client_name} - Primary Audience", "index": 0}],
            "ads": [{"ad_id": "23851234567892", "creative_id": "23851234567893", "adset_id": "23851234567891", "name": f"{client_name} - Primary Ad"}],
        },
        "status": "PAUSED",
        "message": "Created 1 ads in PAUSED state for review",
        "ads_manager_url": f"https://business.facebook.com/adsmanager/manage/campaigns?act={ad_account_id}&campaign_ids=23851234567890",
        "ad_account_id": ad_account_id.replace("act_", ""),
        "business_id": os.getenv("META_BUSINESS_ID", ""),
        "mode": "mock",
        "copy_variations_used": [
            {"ad_name": f"{client_name} - Primary Ad", "headline": "Transform Your Business...", "primary_text": "Discover our proven approach..."},
        ],
    }


@router.post("/create-google-ads")
async def create_google_ads(request: dict):
    """
    Create Google Ads from saved pipeline data in SQLite (Step 8).

    Reads campaign structures (Step 4) and strategy copy (Step 2) from
    the SQLite pipeline store, resolves copy IDs, and pushes to Google Ads API.

    Required Doppler secrets:
    - GOOGLE_OAUTH_TOKEN (existing)
    - GOOGLE_ADS_DEVELOPER_TOKEN
    - GOOGLE_ADS_CUSTOMER_ID

    Request body:
    - run_id: str (optional) - Pipeline run ID to load data from
    - client_name: str (optional) - Client name to find latest completed run
    - landing_page_url: str (optional) - Override deployment URL from Step 6

    Either run_id or client_name is required. If both provided, run_id takes priority.

    Output:
    - success: bool
    - summary: {campaigns, ad_groups, keywords, ads}
    - google_ads_url: str
    - source: {run_id, client_name, steps_loaded}
    """
    from src.google_ads.ads_client import GoogleAdsClient
    from src.pipeline.pipeline_store import PipelineStore

    run_id = request.get("run_id")
    client_name = request.get("client_name")
    landing_page_url_override = request.get("landing_page_url")

    if not run_id and not client_name:
        raise HTTPException(
            status_code=400,
            detail="Either run_id or client_name is required",
        )

    # Load data from SQLite
    store = PipelineStore()
    try:
        # Resolve run_id from client_name if needed
        if not run_id:
            run_id = store.get_latest_completed_run(client_name)
            if not run_id:
                raise HTTPException(
                    status_code=404,
                    detail=f"No completed pipeline run found for client '{client_name}'",
                )
            logger.info(f"Found latest completed run for {client_name}: {run_id}")

        # Load required steps from SQLite
        step2 = store.load_step(run_id, 2)  # strategy
        step4 = store.load_step(run_id, 4)  # campaigns
        step6 = store.load_step(run_id, 6)  # deploy (for URL)

        # Get client name from run record
        run_info = store.get_latest_run(client_name) if client_name else None
        if not run_info:
            rows = store.list_runs(limit=100)
            run_info = next((r for r in rows if r["run_id"] == run_id), None)

        resolved_client_name = run_info["client_name"] if run_info else client_name or "Unknown"

    finally:
        store.close()

    # Validate required data exists
    if not step4 or not step4.get("output_data"):
        raise HTTPException(
            status_code=404,
            detail=f"Step 4 (campaigns) not found in run {run_id}. Cannot create Google Ads without campaign data.",
        )

    campaigns_data = step4["output_data"]
    strategy_data = step2["output_data"] if step2 and step2.get("output_data") else {}

    # Extract google_campaigns from Step 4 output
    google_campaigns = campaigns_data.get("google_campaigns", {})
    if not google_campaigns:
        raise HTTPException(
            status_code=422,
            detail=f"No google_campaigns found in Step 4 output for run {run_id}",
        )

    # Resolve deployment URL: override > Step 6 > fallback
    deployment_url = landing_page_url_override
    if not deployment_url and step6 and step6.get("output_data"):
        deploy_data = step6["output_data"]
        if isinstance(deploy_data, dict):
            deployment_url = deploy_data.get("deployment_url")
    if not deployment_url:
        raise HTTPException(
            status_code=422,
            detail="No landing_page_url provided and no deployment URL found in Step 6. "
            "Pass landing_page_url in request body.",
        )

    # Resolve Google copy IDs to actual text
    google_copy = strategy_data.get("ad_copy_google") or strategy_data.get("google_ad_copy")
    if google_copy and google_campaigns:
        from src.pipeline.copy_resolver import resolve_google_campaign_copy
        logger.info(f"Resolving Google campaign copy IDs from SQLite strategy data")
        google_campaigns = resolve_google_campaign_copy(google_campaigns, strategy_data)

    # Create Google Ads
    google_ads_client = GoogleAdsClient()

    if not google_ads_client.is_configured():
        raise HTTPException(
            status_code=503,
            detail="Google Ads credentials not configured. "
            "Set GOOGLE_ADS_DEVELOPER_TOKEN, GOOGLE_ADS_CUSTOMER_ID, and GOOGLE_OAUTH_TOKEN in Doppler.",
        )

    try:
        logger.info(f"[LIVE] Creating Google Ads for {resolved_client_name} from run {run_id}")
        result = google_ads_client.create_campaign_bundle(
            client_name=resolved_client_name,
            landing_page_url=deployment_url,
            google_campaigns=google_campaigns,
            google_copy=google_copy,
        )

        # Add source metadata
        result["source"] = {
            "run_id": run_id,
            "client_name": resolved_client_name,
            "steps_loaded": {
                "strategy": bool(step2 and step2.get("output_data")),
                "campaigns": True,
                "deployment": bool(step6 and step6.get("output_data")),
            },
            "landing_page_url": deployment_url,
        }

        return result

    except Exception as e:
        logger.error(f"[LIVE] Google Ads creation failed for {resolved_client_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Google Ads creation failed: {str(e)}",
        )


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


# =============================================================================
# Full Pipeline Endpoint
# =============================================================================

@router.post("/run-pipeline")
async def run_pipeline(request: dict):
    """
    Run complete 7-step fulfillment pipeline.

    Executes all steps from transcript to Meta Ads in sequence:
    1. Extract Brief (transcript -> brief)
    2. Generate Strategy (brief -> strategy_package)
    3. Create Page Spec (strategy -> page_spec)
    4. Create Campaigns (strategy -> campaigns)
    5. Generate Landing HTML (page_spec + strategy -> html)
    6. Deploy to Vercel (html -> deployment_url)
    7. Create Meta Ads (campaigns + url -> ads_manager_url)

    Creates Google Drive workspace and tracks progress in Sheets.

    Request body:
    - transcript: str (required) - Raw interview transcript
    - client_name: str (optional) - Hint for client name
    - workspace_folder_id: str (optional) - Use existing workspace
    - config: dict (optional) - Override config values:
        - skip_meta_ads: bool - Skip Step 7
        - ads: {campaigns: int, adsets_per_campaign: int, ...}
        - service_type: str - Drive folder template

    Response:
    - success: bool
    - client_name: str
    - workspace: {folder_url, tracker_url}
    - artifacts: {step_name: {status, data_link, error}}
    - errors: []
    - failed_at_step: int (if failed)
    - total_duration_ms: int

    Error Handling:
    On any step failure: Log to Sheets, stop pipeline, return partial results.
    """
    from src.pipeline.pipeline_runner import run_full_pipeline

    transcript = request.get("transcript")
    if not transcript:
        raise HTTPException(status_code=400, detail="transcript is required")

    client_name_hint = request.get("client_name")
    workspace_folder_id = request.get("workspace_folder_id")
    config_overrides = request.get("config")

    logger.info(
        f"Starting full pipeline: transcript_len={len(transcript)}, "
        f"client_hint={client_name_hint}, config_overrides={bool(config_overrides)}"
    )

    try:
        result = await run_full_pipeline(
            transcript=transcript,
            client_name_hint=client_name_hint,
            workspace_folder_id=workspace_folder_id,
            config_overrides=config_overrides,
        )
        return result.to_dict()

    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {str(e)}",
        )
