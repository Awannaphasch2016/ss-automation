"""
Webhook Handler for LinkedIn Messages

FastAPI endpoint that receives Unipile webhooks for incoming LinkedIn messages,
processes them through LLM, and sends automated responses.

Run with: uvicorn src.linkedin.webhook_handler:app --host 0.0.0.0 --port 8000
For dev: Use ngrok to expose local server: ngrok http 8000
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from pydantic import BaseModel

from src.config import LINKEDIN_CONFIGURED
from src.linkedin.unipile_client import UnipileClient, LinkedInMessage
from src.linkedin.llm_responder import LLMResponder
from src.linkedin.safety import (
    RateLimiter,
    ResponseDelayer,
    MessageFilter,
    ApprovalQueue,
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
    approval_queue: Optional[ApprovalQueue] = None

    # Feature flags
    require_approval: bool = False  # Set True for human-in-the-loop


state = AppState()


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
            # Initialize components
            state.unipile = UnipileClient()
            state.responder = LLMResponder()
            state.rate_limiter = RateLimiter()
            state.delayer = ResponseDelayer()
            state.message_filter = MessageFilter()
            state.approval_queue = ApprovalQueue()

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
            logger.error(f"Failed to initialize: {e}")

    yield

    # Cleanup
    logger.info("Shutting down LinkedIn Auto-Responder...")


# =============================================================================
# FastAPI App
# =============================================================================

app = FastAPI(
    title="LinkedIn Auto-Responder",
    description="LLM-based automated responses to LinkedIn messages via Unipile",
    version="1.0.0",
    lifespan=lifespan,
)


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
    rate_limit: dict


class ApprovalAction(BaseModel):
    """Approval action for pending responses."""
    message_id: str
    action: str  # "approve" or "reject"
    reason: Optional[str] = None


# =============================================================================
# Background Task: Process and Respond
# =============================================================================

async def process_and_respond(message: LinkedInMessage):
    """
    Process incoming message and send automated response.

    This runs as a background task after webhook returns 200.
    """
    try:
        # Check rate limit
        if not state.rate_limiter.can_respond():
            logger.warning(
                f"Rate limit reached. Skipping response to {message.message_id}"
            )
            return

        # Check for duplicate
        if state.rate_limiter.is_duplicate(message.message_id):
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

        # Get conversation history for context
        history = state.unipile.get_chat_history(
            chat_id=message.chat_id,
            account_user_id=message.account_user_id,
            limit=5,
        )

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
            # Could add to approval queue for manual handling
            return

        # If approval required, queue for review
        if state.require_approval:
            state.approval_queue.add_pending(
                message_id=message.message_id,
                chat_id=message.chat_id,
                original_message=message.text,
                generated_response=generated.text,
                sender_name=message.sender_name,
            )
            logger.info(f"Response queued for approval: {message.message_id}")
            return

        # Add human-like delay before responding
        await state.delayer.wait_async()

        # Send response
        state.unipile.send_message(
            chat_id=message.chat_id,
            text=generated.text,
        )

        # Record for rate limiting
        state.rate_limiter.record_response(message.message_id)

        logger.info(
            f"Successfully responded to {message.sender_name} "
            f"(message {message.message_id})"
        )

    except Exception as e:
        logger.error(f"Failed to process message {message.message_id}: {e}")


# =============================================================================
# Endpoints
# =============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="ok" if LINKEDIN_CONFIGURED else "not_configured",
        unipile_connected=state.unipile.health_check() if state.unipile else False,
        llm_connected=state.responder.health_check() if state.responder else False,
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
    """Get pending responses awaiting approval."""
    if not state.approval_queue:
        return {"pending": []}
    return {"pending": state.approval_queue.get_pending()}


@app.post("/approve")
async def handle_approval(action: ApprovalAction):
    """Approve or reject a pending response."""
    if not state.approval_queue:
        raise HTTPException(status_code=503, detail="Approval queue not initialized")

    if action.action == "approve":
        data = state.approval_queue.approve(action.message_id)
        if data:
            # Send the approved response
            try:
                await state.delayer.wait_async()
                state.unipile.send_message(
                    chat_id=data["chat_id"],
                    text=data["generated_response"],
                )
                state.rate_limiter.record_response(action.message_id)
                return {"status": "sent"}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        return {"status": "not_found"}

    elif action.action == "reject":
        state.approval_queue.reject(action.message_id, action.reason or "")
        return {"status": "rejected"}

    raise HTTPException(status_code=400, detail="Invalid action")


@app.get("/stats")
async def get_stats():
    """Get current statistics."""
    return {
        "rate_limit": state.rate_limiter.get_stats() if state.rate_limiter else {},
        "pending_approvals": len(state.approval_queue.get_pending()) if state.approval_queue else 0,
        "require_approval": state.require_approval,
    }


# =============================================================================
# Run directly
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
