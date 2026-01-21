"""
Slack Interactive Components Handler

Handles Slack button clicks (Approve/Reject/Edit) from review notifications.

Per Slack API:
- Slack sends POST to configured Request URL
- Payload contains action_id, user info, response_url
- Must respond within 3 seconds
- Can update original message or send new message

Setup required:
1. Go to https://api.slack.com/apps
2. Select your Slack app
3. Go to "Interactivity & Shortcuts"
4. Enable "Interactivity"
5. Set Request URL: https://your-api.com/slack/interactions
6. Save changes

Run with:
    uvicorn src.linkedin.slack_handler:app --host 0.0.0.0 --port 8000

Or integrate into existing FastAPI app:
    from src.linkedin.slack_handler import setup_slack_routes
    setup_slack_routes(app, review_system, unipile_client)
"""

import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel

from .review_system import ReviewSystem
from .schemas import DraftStatus

logger = logging.getLogger(__name__)

# Initialize FastAPI app (can be integrated with main API)
app = FastAPI(
    title="Slack Interactive Components Handler",
    description="Handles Slack button clicks for draft approvals",
    version="1.0.0"
)

# Global references (will be set by setup function)
_review_system: Optional[ReviewSystem] = None
_unipile_client: Optional[Any] = None


def setup_slack_routes(
    fastapi_app: FastAPI,
    review_system: ReviewSystem,
    unipile_client: Optional[Any] = None
):
    """
    Set up Slack routes on an existing FastAPI app.

    Args:
        fastapi_app: Existing FastAPI application
        review_system: ReviewSystem instance
        unipile_client: Optional UnipileClient instance
    """
    global _review_system, _unipile_client

    _review_system = review_system
    _unipile_client = unipile_client

    # Add Slack interaction handler to existing app
    fastapi_app.post("/slack/interactions")(handle_slack_interaction)

    logger.info("Slack routes configured on FastAPI app")


class SlackInteractionPayload(BaseModel):
    """Parsed Slack interaction payload."""
    type: str  # "block_actions"
    user: Dict[str, Any]
    actions: list[Dict[str, Any]]
    response_url: str
    container: Dict[str, Any]


@app.post("/slack/interactions")
async def handle_slack_interaction(request: Request):
    """
    Handle Slack interactive component callbacks.

    Slack sends POST with form-encoded payload when user clicks button.

    Expected payload structure:
    {
      "type": "block_actions",
      "user": {"id": "U123", "username": "john", "name": "John Doe"},
      "actions": [
        {
          "action_id": "approve_draft_abc123",
          "value": "approve_draft_abc123",
          "type": "button",
          "text": {"type": "plain_text", "text": "Approve"}
        }
      ],
      "response_url": "https://hooks.slack.com/actions/...",
      "container": {...},
      "message": {...}
    }

    Returns:
        Slack message update or new message
    """
    try:
        # Parse form-encoded payload
        form_data = await request.form()
        payload_str = form_data.get("payload")

        if not payload_str:
            logger.error("No payload in Slack interaction request")
            raise HTTPException(status_code=400, detail="Missing payload")

        # Parse JSON payload
        payload = json.loads(payload_str)
        logger.info(f"Received Slack interaction: {payload.get('type')}")

        # Extract action details
        action = payload.get("actions", [{}])[0]
        action_id = action.get("action_id", "")
        user = payload.get("user", {})
        response_url = payload.get("response_url")

        logger.info(f"Action: {action_id}")
        logger.info(f"User: {user.get('name', 'Unknown')}")

        # Route to appropriate handler
        if action_id.startswith("approve_"):
            return await handle_approve(action_id, user, response_url, payload)

        elif action_id.startswith("reject_"):
            return await handle_reject(action_id, user, response_url, payload)

        elif action_id.startswith("edit_"):
            return await handle_edit(action_id, user, response_url, payload)

        else:
            logger.warning(f"Unknown action_id: {action_id}")
            return {
                "text": f"❌ Unknown action: {action_id}",
                "replace_original": False
            }

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Slack payload: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    except Exception as e:
        logger.error(f"Error handling Slack interaction: {e}", exc_info=True)
        return {
            "text": f"❌ Error processing action: {str(e)}",
            "replace_original": False
        }


async def handle_approve(
    action_id: str,
    user: Dict[str, Any],
    response_url: str,
    payload: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Handle "Approve" button click.

    Args:
        action_id: Button action_id (e.g., "approve_draft_abc123")
        user: Slack user who clicked
        response_url: URL to send response message
        payload: Full Slack payload

    Returns:
        Slack message response
    """
    # Extract draft_id from action_id
    # Format: "approve_draft_mock_thread_001_0" → "draft_mock_thread_001_0"
    draft_id = action_id.replace("approve_", "")

    logger.info(f"Approving draft: {draft_id}")
    logger.info(f"Reviewer: {user.get('name', 'Unknown')}")

    # Check if review system is configured
    if not _review_system:
        logger.error("ReviewSystem not configured")
        return {
            "text": "❌ System error: ReviewSystem not configured",
            "replace_original": False
        }

    try:
        # Approve draft (this triggers message sending!)
        reviewer_name = user.get("name", user.get("username", "slack-user"))
        reviewer_email = f"{reviewer_name}@slack"

        review = _review_system.approve_draft(
            draft_id=draft_id,
            reviewer=reviewer_email,
            edited_content=None  # No edits for basic approval
        )

        logger.info(f"✅ Draft approved: {draft_id}")
        logger.info(f"   Reviewer: {reviewer_email}")
        logger.info(f"   Decision: {review.decision.value}")

        # Get draft to show what was sent
        draft = _review_system._drafts.get(draft_id)
        draft_preview = draft.content[:100] + "..." if draft else "[Draft not found]"

        # Return success message (replaces original)
        return {
            "text": f"✅ Draft Approved and Sent to LinkedIn!",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "✅ Draft Approved"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Reviewer:*\n{reviewer_name}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Status:*\nSent to LinkedIn"
                        }
                    ]
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Message sent:*\n{draft_preview}"
                    }
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"Draft ID: `{draft_id}` | Approved at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
                        }
                    ]
                }
            ],
            "replace_original": True  # Replace original message with this
        }

    except ValueError as e:
        logger.error(f"Draft not found or invalid: {e}")
        return {
            "text": f"❌ Error: {str(e)}",
            "replace_original": False
        }

    except Exception as e:
        logger.error(f"Failed to approve draft: {e}", exc_info=True)
        return {
            "text": f"❌ Failed to send message: {str(e)}",
            "replace_original": False
        }


async def handle_reject(
    action_id: str,
    user: Dict[str, Any],
    response_url: str,
    payload: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Handle "Reject" button click.

    Args:
        action_id: Button action_id (e.g., "reject_draft_abc123")
        user: Slack user who clicked
        response_url: URL to send response message
        payload: Full Slack payload

    Returns:
        Slack message response
    """
    # Extract draft_id from action_id
    draft_id = action_id.replace("reject_", "")

    logger.info(f"Rejecting draft: {draft_id}")

    if not _review_system:
        return {
            "text": "❌ System error: ReviewSystem not configured",
            "replace_original": False
        }

    try:
        reviewer_name = user.get("name", user.get("username", "slack-user"))
        reviewer_email = f"{reviewer_name}@slack"

        # Reject draft
        review = _review_system.reject_draft(
            draft_id=draft_id,
            reviewer=reviewer_email,
            reason="Rejected via Slack"
        )

        logger.info(f"❌ Draft rejected: {draft_id}")

        return {
            "text": f"❌ Draft Rejected",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "❌ Draft Rejected"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Reviewer:*\n{reviewer_name}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Status:*\nRejected"
                        }
                    ]
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"Draft ID: `{draft_id}` | Rejected at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
                        }
                    ]
                }
            ],
            "replace_original": True
        }

    except Exception as e:
        logger.error(f"Failed to reject draft: {e}", exc_info=True)
        return {
            "text": f"❌ Error rejecting draft: {str(e)}",
            "replace_original": False
        }


async def handle_edit(
    action_id: str,
    user: Dict[str, Any],
    response_url: str,
    payload: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Handle "Edit" button click.

    For MVP, we'll show a message directing user to edit manually.
    Full implementation would open a modal dialog.

    Args:
        action_id: Button action_id (e.g., "edit_draft_abc123")
        user: Slack user who clicked
        response_url: URL to send response message
        payload: Full Slack payload

    Returns:
        Slack message response
    """
    draft_id = action_id.replace("edit_", "")

    logger.info(f"Edit requested for draft: {draft_id}")

    # For MVP: Show instructions for manual editing
    # TODO: Implement modal dialog for editing in future
    return {
        "text": "✏️ Edit Feature - Coming Soon",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "✏️ *Edit Feature*\n\nTo edit this draft:\n1. Click \"Reject\" to decline current draft\n2. Request new draft variants\n3. Approve the preferred version"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Draft ID: `{draft_id}`"
                    }
                ]
            }
        ],
        "replace_original": False
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check for Slack handler."""
    return {
        "status": "ok",
        "service": "slack-handler",
        "review_system_configured": _review_system is not None,
        "unipile_configured": _unipile_client is not None
    }


if __name__ == "__main__":
    import uvicorn

    logger.warning("Running slack_handler as standalone - ReviewSystem not configured!")
    logger.warning("Use setup_slack_routes() to integrate with main API instead.")

    uvicorn.run(app, host="0.0.0.0", port=8000)
