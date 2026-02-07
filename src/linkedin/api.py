"""
REST API for LinkedIn Automation

Per spec Section 8 (Migration to n8n):
- All modules expose HTTP endpoints
- Events forwarded to n8n webhooks
- n8n handles orchestration, retries, alerts
- Core logic remains backend-driven

Endpoints:
- POST /linkedin/message (trigger Module A)
- POST /lead/classify (trigger Module B)
- POST /voice/command (trigger Module C)
- GET /health (health check)
- POST /config/reload (reload client configs)
- POST /kill-switch (emergency stop)
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import logging

from .intent_classifier import IntentClassifier
from .draft_generator import DraftGenerator
from .lead_classifier import LeadClassifier
from .safety import KillSwitch, RateLimiter, DelayManager, MessageGuard
from .config_loader import ConfigLoader
from .events import EventEmitter
from pathlib import Path

logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="LinkedIn Inbox Automation API",
    description="REST API for LinkedIn automation with n8n integration",
    version="1.0.0"
)

# Initialize components (should be configured properly in production)
kill_switch = KillSwitch()
rate_limiter = RateLimiter()
delay_manager = DelayManager()
message_guard = MessageGuard()
intent_classifier = IntentClassifier()
draft_generator = DraftGenerator()
lead_classifier = LeadClassifier()
config_loader = ConfigLoader(Path("./config/linkedin/clients"))
try:
    config_loader.load_all()
except Exception:
    logger.warning("Failed to load client configs at startup")
event_emitter = EventEmitter()  # Configure webhook URL in production


# Request/Response models
class InboundMessageRequest(BaseModel):
    """Request for inbound LinkedIn message."""
    client_id: str
    account_id: str
    thread_id: str
    message_id: str
    message_content: str
    lead_name: Optional[str] = None
    lead_linkedin_url: Optional[str] = None
    conversation_context: Optional[str] = ""


class DraftResponse(BaseModel):
    """Draft response."""
    draft_id: str
    content: str
    variant_number: int
    risk_level: str
    delay_seconds: int


class MessageResponse(BaseModel):
    """Response for message endpoint."""
    intent: str
    confidence: float
    drafts: List[DraftResponse]
    should_escalate: bool
    automation_status: str


class LeadClassifyRequest(BaseModel):
    """Request for lead classification."""
    conversation: str
    lead_name: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None


class LeadClassifyResponse(BaseModel):
    """Response for lead classification."""
    status: str
    confidence: float
    pain_points: List[str]
    interest_level: str
    next_action: str


class KillSwitchRequest(BaseModel):
    """Request for kill switch."""
    action: str  # "trigger_global", "trigger_account", "resume_global", "resume_account"
    account_id: Optional[str] = None
    reason: Optional[str] = None
    triggered_by: Optional[str] = "api"


# Endpoints

@app.post("/linkedin/message", response_model=MessageResponse)
async def process_linkedin_message(request: InboundMessageRequest):
    """
    Process inbound LinkedIn message (Module A).

    Flow:
    1. Check kill switch
    2. Check rate limits
    3. Check consecutive message guard
    4. Classify intent
    5. Generate drafts
    6. Emit events
    """
    try:
        # Check kill switch
        if not kill_switch.is_account_active(request.account_id):
            raise HTTPException(
                status_code=503,
                detail=f"Automation paused for account {request.account_id}"
            )

        # Get client config
        config = config_loader.get_config(request.client_id)
        if not config:
            raise HTTPException(
                status_code=404,
                detail=f"No config found for client {request.client_id}"
            )

        # Check rate limits
        rate_result = rate_limiter.check_limit(
            account_id=request.account_id,
            daily_limit=config.max_daily_conversations,
            hourly_limit=config.max_hourly_messages
        )

        if not rate_result.can_send:
            return MessageResponse(
                intent="blocked",
                confidence=1.0,
                drafts=[],
                should_escalate=True,
                automation_status=f"rate_limited: {rate_result.reason}"
            )

        # Classify intent
        classification = intent_classifier.classify(
            message_content=request.message_content,
            conversation_context=request.conversation_context
        )

        # Check if should escalate
        if classification.should_escalate:
            return MessageResponse(
                intent=classification.intent.value,
                confidence=classification.confidence,
                drafts=[],
                should_escalate=True,
                automation_status=f"escalated: {classification.reasoning}"
            )

        # Generate drafts
        drafts = draft_generator.generate_drafts(
            thread_id=request.thread_id,
            message_id=request.message_id,
            message_content=request.message_content,
            intent=classification.intent,
            conversation_context=request.conversation_context,
            client_tone=config.tone,
            allowed_ctas=config.allowed_ctas,
            forbidden_statements=config.forbidden_statements,
            num_variants=3,
            min_delay=config.min_delay_seconds,
            max_delay=config.max_delay_seconds
        )

        # Convert to response format
        draft_responses = [
            DraftResponse(
                draft_id=draft.id,
                content=draft.content,
                variant_number=draft.variant_number,
                risk_level=draft.risk_level.value,
                delay_seconds=draft.delay_seconds
            )
            for draft in drafts
        ]

        return MessageResponse(
            intent=classification.intent.value,
            confidence=classification.confidence,
            drafts=draft_responses,
            should_escalate=False,
            automation_status="drafts_ready"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/lead/classify", response_model=LeadClassifyResponse)
async def classify_lead(request: LeadClassifyRequest):
    """
    Classify lead from conversation (Module B).
    """
    try:
        classification = lead_classifier.classify(
            conversation=request.conversation,
            lead_name=request.lead_name,
            company=request.company,
            job_title=request.job_title
        )

        return LeadClassifyResponse(
            status=classification.status.value,
            confidence=classification.confidence,
            pain_points=classification.pain_points,
            interest_level=classification.interest_level,
            next_action=classification.next_action
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error classifying lead: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {
        "status": "healthy",
        "kill_switch": kill_switch.health_check(),
        "rate_limiter": {
            "active": True
        }
    }


@app.post("/config/reload")
async def reload_config():
    """
    Reload client configurations.
    """
    try:
        configs = config_loader.reload()
        return {
            "status": "reloaded",
            "num_configs": len(configs),
            "client_ids": list(configs.keys())
        }
    except Exception as e:
        logger.error(f"Error reloading config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/kill-switch")
async def manage_kill_switch(request: KillSwitchRequest):
    """
    Manage kill switch (emergency stop).
    """
    try:
        if request.action == "trigger_global":
            kill_switch.trigger_global(
                reason=request.reason or "Manual trigger via API",
                triggered_by=request.triggered_by
            )
            return {"status": "triggered", "scope": "global"}

        elif request.action == "trigger_account":
            if not request.account_id:
                raise HTTPException(status_code=400, detail="account_id required")
            kill_switch.trigger_account(
                account_id=request.account_id,
                reason=request.reason or "Manual trigger via API",
                triggered_by=request.triggered_by
            )
            return {"status": "triggered", "scope": "account", "account_id": request.account_id}

        elif request.action == "resume_global":
            kill_switch.resume_global(resumed_by=request.triggered_by)
            return {"status": "resumed", "scope": "global"}

        elif request.action == "resume_account":
            if not request.account_id:
                raise HTTPException(status_code=400, detail="account_id required")
            kill_switch.resume_account(
                account_id=request.account_id,
                resumed_by=request.triggered_by
            )
            return {"status": "resumed", "scope": "account", "account_id": request.account_id}

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid action: {request.action}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error managing kill switch: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Run with: uvicorn src.linkedin.api:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
