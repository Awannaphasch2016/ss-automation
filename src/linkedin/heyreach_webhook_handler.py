"""
Webhook Handler for HeyReach LinkedIn Messages

FastAPI endpoint that receives HeyReach webhooks for incoming LinkedIn messages,
processes them through LLM, and sends automated responses.

Run with: uvicorn src.linkedin.heyreach_webhook_handler:app --host 0.0.0.0 --port 8001
For dev: Use ngrok to expose local server: ngrok http 8001

Configure HeyReach webhook URL in: Dashboard > Integrations > Webhooks
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from pydantic import BaseModel

from src.config import HEYREACH_CONFIGURED
from src.linkedin.heyreach_client import HeyReachClient, HeyReachMessage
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
    """Application state container for HeyReach."""
    heyreach: Optional[HeyReachClient] = None
    responder: Optional[LLMResponder] = None
    rate_limiter: Optional[RateLimiter] = None
    delayer: Optional[ResponseDelayer] = None
    message_filter: Optional[MessageFilter] = None
    approval_queue: Optional[ApprovalQueue] = None

    # Feature flags
    require_approval: bool = False  # Set True for human-in-the-loop

    # Cache: LinkedIn account ID (for determining message direction)
    linkedin_account_id: Optional[str] = None


state = AppState()


# =============================================================================
# Lifespan (startup/shutdown)
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize components on startup, cleanup on shutdown."""
    logger.info("Starting HeyReach LinkedIn Auto-Responder...")

    if not HEYREACH_CONFIGURED:
        logger.warning(
            "HeyReach automation not fully configured. "
            "Set HEYREACH_API_KEY and OPENROUTER_API_KEY in environment."
        )
    else:
        try:
            # Initialize components
            state.heyreach = HeyReachClient()
            state.responder = LLMResponder()
            state.rate_limiter = RateLimiter()
            state.delayer = ResponseDelayer()
            state.message_filter = MessageFilter()
            state.approval_queue = ApprovalQueue()

            # Health checks
            if state.heyreach.health_check():
                logger.info("HeyReach connection OK")

                # Cache LinkedIn account ID for message direction detection
                accounts = state.heyreach.get_linkedin_accounts()
                if accounts:
                    state.linkedin_account_id = accounts[0].get("id")
                    logger.info(f"Using LinkedIn account: {state.linkedin_account_id}")
            else:
                logger.error("HeyReach connection FAILED")

            if state.responder.health_check():
                logger.info("LLM connection OK")
            else:
                logger.error("LLM connection FAILED")

            logger.info("HeyReach LinkedIn Auto-Responder ready")
            logger.info(f"Rate limit: {state.rate_limiter.get_stats()}")

        except Exception as e:
            logger.error(f"Failed to initialize: {e}")

    yield

    # Cleanup
    logger.info("Shutting down HeyReach LinkedIn Auto-Responder...")


# =============================================================================
# FastAPI App
# =============================================================================

app = FastAPI(
    title="HeyReach LinkedIn Auto-Responder",
    description="LLM-based automated responses to LinkedIn messages via HeyReach",
    version="1.0.0",
    lifespan=lifespan,
)


# =============================================================================
# Request/Response Models
# =============================================================================

class HeyReachWebhookPayload(BaseModel):
    """HeyReach webhook payload structure."""
    event: str = "message_received"
    data: dict = {}


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    heyreach_connected: bool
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

async def process_and_respond(message: HeyReachMessage):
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
            account_user_id=message.linkedin_account_id,
            sender_name=message.sender_name,
        )

        if not should_respond:
            logger.info(f"Filtered message {message.message_id}: {reason}")
            return

        # Get conversation history for context
        history = state.heyreach.get_conversation_history(
            conversation_id=message.conversation_id,
            linkedin_account_id=message.linkedin_account_id,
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
            return

        # If approval required, queue for review
        if state.require_approval:
            state.approval_queue.add_pending(
                message_id=message.message_id,
                chat_id=message.conversation_id,
                original_message=message.text,
                generated_response=generated.text,
                sender_name=message.sender_name,
            )
            logger.info(f"Response queued for approval: {message.message_id}")
            return

        # Add human-like delay before responding
        await state.delayer.wait_async()

        # Send response via HeyReach
        state.heyreach.send_message(
            conversation_id=message.conversation_id,
            text=generated.text,
            linkedin_account_id=message.linkedin_account_id,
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
        status="ok" if HEYREACH_CONFIGURED else "not_configured",
        heyreach_connected=state.heyreach.health_check() if state.heyreach else False,
        llm_connected=state.responder.health_check() if state.responder else False,
        rate_limit=state.rate_limiter.get_stats() if state.rate_limiter else {},
    )


@app.post("/webhook/heyreach")
async def handle_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
):
    """
    Handle incoming HeyReach webhook for new messages.

    Must return 200 quickly to acknowledge receipt.
    Actual processing happens in background task.
    """
    # Return early if not configured
    if not HEYREACH_CONFIGURED or not state.heyreach:
        return {"status": "not_configured"}

    try:
        # Parse payload
        payload = await request.json()
        event_type = payload.get("event", "unknown")
        logger.info(f"Received HeyReach webhook: {event_type}")

        # Parse into message object
        message = state.heyreach.parse_webhook_message(payload)

        if not message:
            logger.warning(f"Could not parse webhook payload for event: {event_type}")
            return {"status": "parse_error", "event": event_type}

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
    if not state.approval_queue or not state.heyreach:
        raise HTTPException(status_code=503, detail="Service not initialized")

    if action.action == "approve":
        data = state.approval_queue.approve(action.message_id)
        if data:
            try:
                await state.delayer.wait_async()
                state.heyreach.send_message(
                    conversation_id=data["chat_id"],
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
        "linkedin_account_id": state.linkedin_account_id,
    }


@app.get("/conversations")
async def get_conversations(limit: int = 20):
    """List recent conversations (for debugging/monitoring)."""
    if not state.heyreach:
        raise HTTPException(status_code=503, detail="HeyReach not initialized")

    try:
        conversations = state.heyreach.get_conversations(limit=limit)
        return {"conversations": conversations}
    except Exception as e:
        return {"error": str(e)}


# =============================================================================
# Run directly
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
