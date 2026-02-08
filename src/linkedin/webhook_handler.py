"""
Webhook Handler for LinkedIn Messages

FastAPI endpoint that receives Unipile webhooks for incoming LinkedIn messages,
processes them through LLM, and sends automated responses.

All messages, drafts, and audit events are persisted to Supabase (PostgreSQL).

Run with: doppler run -- uvicorn src.linkedin.webhook_handler:app --host 0.0.0.0 --port 8100
For dev: Use ngrok to expose local server: ngrok http 8100
"""

import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.config import LINKEDIN_CONFIGURED
from src.middleware.api_key_auth import ApiKeyAuthMiddleware
from src.linkedin.unipile_client import UnipileClient, LinkedInMessage
from src.linkedin.llm_responder import LLMResponder
from src.linkedin.models import (
    setup_database,
    MessageORM,
    ThreadORM,
    DraftORM,
)
from src.linkedin.schemas import MessageRole, MessageIntent, RiskLevel
from src.linkedin.audit_logger import AuditLogger
from src.linkedin.safety import (
    RateLimiter,
    ResponseDelayer,
    MessageFilter,
)

logger = logging.getLogger(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


# =============================================================================
# Application State (initialized on startup)
# =============================================================================

class AppState:
    """Application state container."""
    unipile: Optional[UnipileClient] = None
    responder: Optional[LLMResponder] = None
    rate_limiter: Optional[RateLimiter] = None
    delayer: Optional[ResponseDelayer] = None
    message_filter: Optional[MessageFilter] = None

    # Database
    session_factory = None  # SQLAlchemy sessionmaker
    audit_logger: Optional[AuditLogger] = None

    # Feature flags
    require_approval: bool = True  # Human-in-the-loop: queue drafts for review


state = AppState()


def get_db() -> Session:
    """Get a database session. Caller must close it."""
    if not state.session_factory:
        raise RuntimeError("Database not initialized")
    return state.session_factory()


# =============================================================================
# Lifespan (startup/shutdown)
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize components on startup, cleanup on shutdown."""
    logger.info("Starting LinkedIn Auto-Responder...")

    if not LINKEDIN_CONFIGURED:
        logger.warning(
            "LinkedIn automation not fully configured. "
            "Set UNIPILE_API_KEY and ANTHROPIC_API_KEY."
        )
    else:
        try:
            # Initialize database
            engine, SessionLocal = setup_database()
            state.session_factory = SessionLocal
            state.audit_logger = AuditLogger(db_session=SessionLocal())
            logger.info("Database connection OK")

            # Initialize components
            state.unipile = UnipileClient()
            state.responder = LLMResponder()
            state.rate_limiter = RateLimiter()
            state.delayer = ResponseDelayer()
            state.message_filter = MessageFilter()

            # Health checks
            if state.unipile.health_check():
                logger.info("Unipile connection OK")
            else:
                logger.error("Unipile connection FAILED")

            if state.responder.health_check():
                logger.info("LLM connection OK")
            else:
                logger.error("LLM connection FAILED")

            logger.info("LinkedIn Auto-Responder ready")
            logger.info(f"Rate limit: {state.rate_limiter.get_stats()}")

        except Exception as e:
            logger.error(f"Failed to initialize: {e}", exc_info=True)

    yield

    # Cleanup
    logger.info("Shutting down LinkedIn Auto-Responder...")


# =============================================================================
# FastAPI App
# =============================================================================

app = FastAPI(
    title="LinkedIn Auto-Responder",
    description="LLM-based automated responses to LinkedIn messages via Unipile",
    version="2.0.0",
    lifespan=lifespan,
)

# API key auth for tunnel-exposed endpoints
app.add_middleware(ApiKeyAuthMiddleware)


# =============================================================================
# Request/Response Models
# =============================================================================

class WebhookPayload(BaseModel):
    """Unipile webhook payload structure."""
    event: str = "message_received"
    message: dict = {}
    chat: dict = {}
    sender: dict = {}
    account_info: dict = {}


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    unipile_connected: bool
    llm_connected: bool
    db_connected: bool
    rate_limit: dict


class ApprovalAction(BaseModel):
    """Approval action for pending responses."""
    message_id: str
    action: str  # "approve" or "reject"
    reason: Optional[str] = None


# =============================================================================
# DB Helpers
# =============================================================================

def _upsert_thread(db: Session, message: LinkedInMessage) -> ThreadORM:
    """Create or update a thread record for this conversation."""
    thread = db.query(ThreadORM).filter_by(id=message.chat_id).first()
    now = datetime.utcnow()

    if not thread:
        thread = ThreadORM(
            id=message.chat_id,
            unipile_account_id=message.account_user_id,
            client_id="default",
            lead_linkedin_url=message.sender_id,
            lead_name=message.sender_name,
            last_message_timestamp=now,
            last_message_role=MessageRole.LEAD,
        )
        db.add(thread)
    else:
        thread.last_message_timestamp = now
        thread.last_message_role = MessageRole.LEAD
        thread.updated_at = now

    return thread


def _store_inbound_message(db: Session, message: LinkedInMessage) -> MessageORM:
    """Store an inbound LinkedIn message. Skip if already exists (dedup)."""
    existing = db.query(MessageORM).filter_by(id=message.message_id).first()
    if existing:
        return existing

    msg = MessageORM(
        id=message.message_id,
        thread_id=message.chat_id,
        unipile_account_id=message.account_user_id,
        role=MessageRole.LEAD,
        content=message.text,
        timestamp=datetime.utcnow(),
        unipile_raw={
            "sender_name": message.sender_name,
            "sender_id": message.sender_id,
        },
    )
    db.add(msg)
    return msg


def _store_draft(db: Session, message: LinkedInMessage, response_text: str) -> DraftORM:
    """Store a generated draft for approval."""
    draft = DraftORM(
        id=f"draft_{uuid.uuid4().hex[:12]}",
        thread_id=message.chat_id,
        message_id=message.message_id,
        content=response_text,
        variant_number=1,
        intent_responded_to=MessageIntent.UNKNOWN,
        confidence_score=0.8,
        risk_level=RiskLevel.MEDIUM,
        delay_seconds=0,
        template_variant_id="webhook_v1",
        reviewed=False,
        approved=False,
    )
    db.add(draft)
    return draft


# =============================================================================
# Background Task: Process and Respond
# =============================================================================

async def process_and_respond(message: LinkedInMessage):
    """
    Process incoming message and send automated response.

    This runs as a background task after webhook returns 200.
    Persists message and draft to database.
    """
    db = None
    try:
        # Check rate limit
        if not state.rate_limiter.can_respond():
            logger.warning(
                f"Rate limit reached. Skipping response to {message.message_id}"
            )
            if state.audit_logger:
                state.audit_logger.log_safety_trigger(
                    account_id=message.account_user_id,
                    thread_id=message.chat_id,
                    safety_type="rate_limit",
                    reason="Daily/hourly rate limit reached",
                )
            return

        # Check for duplicate via DB
        db = get_db()
        existing_msg = db.query(MessageORM).filter_by(id=message.message_id).first()
        if existing_msg:
            logger.info(f"Duplicate message {message.message_id}, skipping")
            return

        # Filter check
        should_respond, reason = state.message_filter.should_respond(
            message_text=message.text,
            sender_id=message.sender_id,
            account_user_id=message.account_user_id,
            sender_name=message.sender_name,
        )

        if not should_respond:
            logger.info(f"Filtered message {message.message_id}: {reason}")
            return

        # Persist inbound message + thread
        _upsert_thread(db, message)
        _store_inbound_message(db, message)
        db.commit()
        logger.info(f"Stored message {message.message_id} in DB")

        # Get conversation history for context (non-critical, graceful fallback)
        history = []
        try:
            history = state.unipile.get_chat_history(
                chat_id=message.chat_id,
                account_user_id=message.account_user_id,
                limit=5,
            )
        except Exception as e:
            logger.warning(f"Could not fetch chat history: {e}")

        # Generate LLM response
        generated = state.responder.generate_response(
            incoming_message=message.text,
            sender_name=message.sender_name,
            chat_history=history,
        )

        # Validate response
        is_valid, validation_reason = state.responder.validate_response(
            generated.text
        )

        if not is_valid:
            logger.warning(
                f"Generated response failed validation: {validation_reason}"
            )
            return

        # If approval required, store draft in DB
        if state.require_approval:
            draft = _store_draft(db, message, generated.text)
            db.commit()

            if state.audit_logger:
                state.audit_logger.log_draft_generation(
                    account_id=message.account_user_id,
                    thread_id=message.chat_id,
                    intent="unknown",
                    num_variants=1,
                    risk_levels=["medium"],
                )

            logger.info(
                f"Draft {draft.id} queued for approval "
                f"(message {message.message_id} from {message.sender_name})"
            )
            return

        # Auto-send path (when approval not required)
        await state.delayer.wait_async()

        state.unipile.send_message(
            chat_id=message.chat_id,
            text=generated.text,
        )

        state.rate_limiter.record_response(message.message_id)

        logger.info(
            f"Successfully responded to {message.sender_name} "
            f"(message {message.message_id})"
        )

    except Exception as e:
        logger.error(f"Failed to process message {message.message_id}: {e}", exc_info=True)
        if db:
            db.rollback()
    finally:
        if db:
            db.close()


# =============================================================================
# Endpoints
# =============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    db_ok = False
    if state.session_factory:
        try:
            db = state.session_factory()
            db.execute(text("SELECT 1"))
            db.close()
            db_ok = True
        except Exception:
            pass

    return HealthResponse(
        status="ok" if LINKEDIN_CONFIGURED else "not_configured",
        unipile_connected=state.unipile.health_check() if state.unipile else False,
        llm_connected=state.responder.health_check() if state.responder else False,
        db_connected=db_ok,
        rate_limit=state.rate_limiter.get_stats() if state.rate_limiter else {},
    )


@app.post("/webhook/unipile")
async def handle_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
):
    """
    Handle incoming Unipile webhook for new messages.

    Must return 200 within 30 seconds (Unipile requirement).
    Actual processing happens in background task.
    """
    # Return early if not configured
    if not LINKEDIN_CONFIGURED or not state.unipile:
        return {"status": "not_configured"}

    try:
        # Parse payload
        payload = await request.json()
        logger.info(f"Received webhook event type: {type(payload)}")
        logger.info(f"Received webhook payload: {payload}")

        # Parse into message object
        message = state.unipile.parse_webhook_message(payload)

        if not message:
            logger.warning("Failed to parse webhook payload")
            return {"status": "parse_error"}

        # Skip self-messages immediately
        if message.is_from_self:
            logger.debug("Skipping self-message")
            return {"status": "skipped", "reason": "self_message"}

        logger.info(
            f"New message from {message.sender_name}: {message.text[:50]}..."
        )

        # Process in background (don't block webhook response)
        background_tasks.add_task(process_and_respond, message)

        return {"status": "processing"}

    except Exception as e:
        logger.error(f"Webhook error: {e}")
        # Still return 200 to prevent retries
        return {"status": "error", "message": str(e)}


@app.get("/pending")
async def get_pending_approvals():
    """Get pending drafts awaiting human approval (from database)."""
    if not state.session_factory:
        return {"pending": []}

    db = get_db()
    try:
        drafts = (
            db.query(DraftORM)
            .filter_by(reviewed=False)
            .order_by(DraftORM.created_at.desc())
            .all()
        )

        results = []
        for draft in drafts:
            msg = db.query(MessageORM).filter_by(id=draft.message_id).first()
            thread = db.query(ThreadORM).filter_by(id=draft.thread_id).first()
            results.append({
                "draft_id": draft.id,
                "message_id": draft.message_id,
                "chat_id": draft.thread_id,
                "original_message": msg.content if msg else "",
                "generated_response": draft.content,
                "sender_name": thread.lead_name if thread else "",
                "queued_at": draft.created_at.isoformat() if draft.created_at else "",
            })

        return {"pending": results}
    finally:
        db.close()


@app.post("/approve")
async def handle_approval(action: ApprovalAction):
    """Approve or reject a pending draft (persisted to database)."""
    if not state.session_factory:
        raise HTTPException(status_code=503, detail="Database not initialized")

    db = get_db()
    try:
        # Find unreviewed draft for this message
        draft = (
            db.query(DraftORM)
            .filter_by(message_id=action.message_id, reviewed=False)
            .first()
        )

        if not draft:
            return {"status": "not_found"}

        now = datetime.utcnow()

        if action.action == "approve":
            draft.reviewed = True
            draft.approved = True
            draft.reviewer_id = "api_user"
            draft.review_timestamp = now
            db.commit()

            # Send the approved response via Unipile
            try:
                await state.delayer.wait_async()
                state.unipile.send_message(
                    chat_id=draft.thread_id,
                    text=draft.content,
                )
                state.rate_limiter.record_response(action.message_id)

                if state.audit_logger:
                    state.audit_logger.log_message_sent(
                        account_id="default",
                        thread_id=draft.thread_id,
                        message_id=action.message_id,
                        draft_id=draft.id,
                        intent="unknown",
                        delay_seconds=0,
                        risk_level="medium",
                    )

                return {"status": "sent", "draft_id": draft.id}
            except Exception as e:
                logger.error(f"Failed to send approved message: {e}")
                return {"status": "error", "message": str(e)}

        elif action.action == "reject":
            draft.reviewed = True
            draft.approved = False
            draft.review_notes = action.reason or ""
            draft.reviewer_id = "api_user"
            draft.review_timestamp = now
            db.commit()

            if state.audit_logger:
                state.audit_logger.log_manual_override(
                    account_id="default",
                    thread_id=draft.thread_id,
                    override_type="draft_rejected",
                    performed_by="api_user",
                    reason=action.reason or "no reason given",
                )

            return {"status": "rejected", "draft_id": draft.id}

        raise HTTPException(status_code=400, detail="Invalid action. Use 'approve' or 'reject'.")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Approval error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.get("/stats")
async def get_stats():
    """Get current statistics (combines in-memory rate limits + DB counts)."""
    pending_count = 0
    total_messages = 0
    total_drafts = 0

    if state.session_factory:
        db = get_db()
        try:
            pending_count = db.query(DraftORM).filter_by(reviewed=False).count()
            total_messages = db.query(MessageORM).count()
            total_drafts = db.query(DraftORM).count()
        finally:
            db.close()

    return {
        "rate_limit": state.rate_limiter.get_stats() if state.rate_limiter else {},
        "pending_approvals": pending_count,
        "total_messages": total_messages,
        "total_drafts": total_drafts,
        "require_approval": state.require_approval,
    }


# =============================================================================
# Run directly
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
