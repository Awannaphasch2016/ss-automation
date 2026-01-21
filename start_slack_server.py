#!/usr/bin/env python3
"""
Slack Button Integration Server

Starts FastAPI server with Slack interaction handler.
Use with ngrok to expose endpoint publicly for Slack callbacks.

Run with:
    doppler run --project ss-automation --config dev -- python3 start_slack_server.py

Or without Doppler (mock mode):
    python3 start_slack_server.py
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from src.config import SLACK_WEBHOOK_URL, SLACK_CHANNEL_ID, SLACK_REVIEW_CONFIGURED
from src.linkedin.review_system import ReviewSystem, ReviewSystemConfig
from src.linkedin.slack_handler import setup_slack_routes
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

print("=" * 80)
print("SLACK BUTTON INTEGRATION SERVER")
print("=" * 80)
print()

# ============================================================================
# Step 1: Verify Configuration
# ============================================================================

print("### Step 1: Verify Configuration ###\n")

print(f"SLACK_WEBHOOK_URL: {'✅ Configured' if SLACK_WEBHOOK_URL else '❌ Not set'}")
print(f"SLACK_CHANNEL_ID: {SLACK_CHANNEL_ID or '(using webhook default)'}")
print(f"SLACK_REVIEW_CONFIGURED: {SLACK_REVIEW_CONFIGURED}")
print()

if not SLACK_REVIEW_CONFIGURED:
    print("⚠️  WARNING: SLACK_WEBHOOK_URL not configured")
    print("Running in mock mode - notifications won't be sent to Slack")
    print()
    print("To enable real Slack:")
    print("  doppler run --project ss-automation --config dev -- python3 start_slack_server.py")
    print()

# ============================================================================
# Step 2: Choose UnipileClient Mode
# ============================================================================

print("### Step 2: UnipileClient Configuration ###\n")

# Check if UNIPILE_API_KEY is set
UNIPILE_API_KEY = os.getenv("UNIPILE_API_KEY", "")
UNIPILE_CONFIGURED = bool(UNIPILE_API_KEY)

print(f"UNIPILE_API_KEY: {'✅ Configured' if UNIPILE_CONFIGURED else '❌ Not set'}")
print()

if UNIPILE_CONFIGURED:
    print("⚠️  WARNING: Real LinkedIn messaging enabled!")
    print("When you click 'Approve', message will be sent to REAL LinkedIn chat!")
    print()

    use_real = input("Use REAL UnipileClient? (will send to LinkedIn) [y/N]: ").strip().lower()

    if use_real == 'y':
        print("✅ Using REAL UnipileClient - messages will be sent to LinkedIn")
        from src.linkedin.unipile_client import UnipileClient
        unipile_client = UnipileClient()
    else:
        print("✅ Using MOCK UnipileClient - messages won't be sent (safe mode)")
        # Use mock
        class MockUnipileClient:
            def __init__(self):
                self.sent_messages = []
                self.last_chat_id = "thread_last_chat_mock"

            def send_message(self, chat_id: str, text: str):
                self.sent_messages.append({"chat_id": chat_id, "text": text})
                print(f"\n📤 MOCK: Would send to LinkedIn chat: {chat_id}")
                print(f"   Content: {text[:80]}...\n")

        unipile_client = MockUnipileClient()
else:
    print("ℹ️  Using MOCK UnipileClient (UNIPILE_API_KEY not set)")
    print("Messages won't be sent to real LinkedIn - safe for testing")

    class MockUnipileClient:
        def __init__(self):
            self.sent_messages = []
            self.last_chat_id = "thread_last_chat_mock"

        def send_message(self, chat_id: str, text: str):
            self.sent_messages.append({"chat_id": chat_id, "text": text})
            print(f"\n📤 MOCK: Would send to LinkedIn chat: {chat_id}")
            print(f"   Content: {text[:80]}...\n")

    unipile_client = MockUnipileClient()

print()

# ============================================================================
# Step 3: Initialize FastAPI + ReviewSystem
# ============================================================================

print("### Step 3: Initialize Server Components ###\n")

# Create FastAPI app
app = FastAPI(
    title="Slack Button Integration Server",
    description="Handles Slack button clicks for LinkedIn draft approvals",
    version="1.0.0"
)

# Create ReviewSystem configuration
config = ReviewSystemConfig(
    require_human_review=True,
    auto_approve_low_risk=False,
    review_channel="slack",
    slack_webhook_url=SLACK_WEBHOOK_URL if SLACK_REVIEW_CONFIGURED else None,
    slack_channel_id=SLACK_CHANNEL_ID,
    review_timeout_hours=24
)

# Initialize ReviewSystem
review_system = ReviewSystem(
    config=config,
    unipile_client=unipile_client
)

# Set up Slack routes
setup_slack_routes(
    fastapi_app=app,
    review_system=review_system,
    unipile_client=unipile_client
)

print("✅ FastAPI app created")
print("✅ ReviewSystem initialized")
print("✅ Slack routes configured")
print("   - POST /slack/interactions (for button clicks)")
print("   - GET /health (health check)")
print()

# ============================================================================
# Step 4: Add Test Endpoint
# ============================================================================

from datetime import datetime
from src.linkedin.schemas import MessageIntent, RiskLevel
from src.linkedin.mock_classifiers import MockDraftGenerator
from pydantic import BaseModel

class TestNotificationRequest(BaseModel):
    """Request to send test notification."""
    lead_name: str = "Test Lead"
    message_content: str = "Hi! I'd love to learn more about your services."
    thread_id: str = None  # Will use last_chat_id if not provided

@app.post("/test/send-notification")
async def send_test_notification(request: TestNotificationRequest):
    """
    Send a test draft review notification to Slack.

    This creates a mock draft and submits it for review,
    which sends notification to Slack with Approve/Reject buttons.
    """
    try:
        # Use last chat ID if not provided
        thread_id = request.thread_id or getattr(unipile_client, 'last_chat_id', 'thread_test_001')

        # Generate mock draft
        draft_gen = MockDraftGenerator()
        drafts = draft_gen.generate_drafts(
            thread_id=thread_id,
            message_id=f"msg_test_{datetime.utcnow().timestamp()}",
            message_content=request.message_content,
            intent=MessageIntent.INTERESTED_OPEN,
            conversation_context="",
            num_variants=3
        )

        draft = drafts[0]

        # Submit for review (sends to Slack)
        review = review_system.submit_for_review(
            draft=draft,
            thread_id=thread_id,
            lead_name=request.lead_name,
            conversation_context=f"{request.lead_name}: {request.message_content}"
        )

        return {
            "status": "success",
            "message": "Test notification sent to Slack",
            "draft_id": draft.id,
            "thread_id": thread_id,
            "review_status": review.status.value,
            "draft_preview": draft.content[:100],
            "instructions": [
                "1. Check your Slack channel for the draft review message",
                "2. Click the 'Approve' button",
                "3. Message will be sent to LinkedIn chat: " + thread_id
            ]
        }

    except Exception as e:
        logger.error(f"Failed to send test notification: {e}", exc_info=True)
        return {
            "status": "error",
            "message": str(e)
        }

print("✅ Test endpoint added: POST /test/send-notification")
print()

# ============================================================================
# Step 5: Server Ready
# ============================================================================

print("=" * 80)
print("SERVER READY")
print("=" * 80)
print()

print("Server will start on: http://0.0.0.0:8000")
print()

print("Next Steps:")
print()
print("1. In another terminal, start ngrok:")
print("   ngrok http 8000")
print()
print("2. Copy the ngrok HTTPS URL (e.g., https://abc123.ngrok.io)")
print()
print("3. Configure Slack App:")
print("   - Go to: https://api.slack.com/apps")
print("   - Select your app")
print("   - Go to 'Interactivity & Shortcuts'")
print("   - Enable 'Interactivity'")
print("   - Set Request URL: https://your-ngrok-url.com/slack/interactions")
print("   - Save Changes")
print()
print("4. Send test notification:")
print("   curl -X POST http://localhost:8000/test/send-notification \\")
print("     -H 'Content-Type: application/json' \\")
print("     -d '{\"lead_name\": \"Test Lead\", \"message_content\": \"Test message\"}'")
print()
print("5. Check Slack and click 'Approve' button!")
print()
print("=" * 80)
print()

# Start server
if __name__ == "__main__":
    import uvicorn

    print("Starting server...")
    print()

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
