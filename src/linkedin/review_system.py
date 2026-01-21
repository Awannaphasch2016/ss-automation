"""
Human-in-the-Loop Review System

Per spec Section 10.6 (Human Review):
- MEDIUM risk: Optional review
- HIGH risk: MANDATORY review, NEVER auto-send
- Review via Slack with approve/reject buttons
- 24-hour timeout → escalate if no response

Per spec requirements:
- All drafts require approval before send
- Low risk can be auto-approved if configured
- Draft editing supported
- Audit all review decisions
"""

import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import requests
from pydantic import BaseModel, Field

from .schemas import Draft, RiskLevel
from .audit_logger import AuditLogger

logger = logging.getLogger(__name__)


class ReviewDecision(str, Enum):
    """Review decision types."""
    APPROVED = "approved"
    REJECTED = "rejected"
    EDITED = "edited"
    TIMEOUT = "timeout"


class ReviewStatus(str, Enum):
    """Review status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


class DraftReview(BaseModel):
    """Draft review record."""
    draft_id: str
    status: ReviewStatus
    reviewer: Optional[str] = None
    decision: Optional[ReviewDecision] = None
    reviewed_at: Optional[datetime] = None
    timeout_at: datetime
    edited_content: Optional[str] = None
    rejection_reason: Optional[str] = None


class ReviewSystemConfig(BaseModel):
    """Review system configuration."""
    require_human_review: bool = True
    auto_approve_low_risk: bool = False
    review_channel: str = "slack"  # "slack" or "web"
    slack_webhook_url: Optional[str] = None
    slack_channel_id: Optional[str] = None
    review_timeout_hours: int = 24


class SlackReviewNotifier:
    """
    Sends draft review requests to Slack.

    Uses Slack Block Kit for interactive approve/reject buttons.
    """

    def __init__(self, webhook_url: str, channel_id: Optional[str] = None):
        """
        Initialize Slack notifier.

        Args:
            webhook_url: Slack webhook URL
            channel_id: Optional channel ID to post to
        """
        self.webhook_url = webhook_url
        self.channel_id = channel_id

    def send_review_request(
        self,
        draft: Draft,
        thread_id: str,
        lead_name: Optional[str],
        conversation_context: str
    ) -> bool:
        """
        Send draft review request to Slack.

        Args:
            draft: Draft to review
            thread_id: Thread ID
            lead_name: Lead's name
            conversation_context: Conversation context

        Returns:
            True if sent successfully
        """
        # Build Slack message with Block Kit
        blocks = self._build_review_blocks(draft, thread_id, lead_name, conversation_context)

        payload = {
            "blocks": blocks,
            "text": f"Draft review needed: {draft.risk_level.value} risk"
        }

        if self.channel_id:
            payload["channel"] = self.channel_id

        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=10
            )
            response.raise_for_status()

            logger.info(f"Sent draft review request to Slack: {draft.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to send Slack review request: {e}")
            return False

    def _build_review_blocks(
        self,
        draft: Draft,
        thread_id: str,
        lead_name: Optional[str],
        conversation_context: str
    ) -> List[Dict[str, Any]]:
        """
        Build Slack Block Kit blocks for review request.

        Args:
            draft: Draft to review
            thread_id: Thread ID
            lead_name: Lead's name
            conversation_context: Conversation context

        Returns:
            List of Slack blocks
        """
        risk_emoji = {
            RiskLevel.LOW: ":white_check_mark:",
            RiskLevel.MEDIUM: ":warning:",
            RiskLevel.HIGH: ":rotating_light:"
        }

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{risk_emoji.get(draft.risk_level, '')} Draft Review Required"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Lead:*\n{lead_name or 'Unknown'}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Risk Level:*\n{draft.risk_level.value.upper()}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Intent:*\n{draft.intent_responded_to.value}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Variant:*\n#{draft.variant_number}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Recent Conversation:*\n```{conversation_context[:500]}```"
                }
            },
            {
                "type": "divider"
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Proposed Reply:*\n{draft.content}"
                }
            },
            {
                "type": "divider"
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Approve"
                        },
                        "style": "primary",
                        "value": f"approve_{draft.id}",
                        "action_id": f"approve_{draft.id}"
                    },
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Edit"
                        },
                        "value": f"edit_{draft.id}",
                        "action_id": f"edit_{draft.id}"
                    },
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Reject"
                        },
                        "style": "danger",
                        "value": f"reject_{draft.id}",
                        "action_id": f"reject_{draft.id}"
                    }
                ]
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Draft ID: `{draft.id}` | Thread: `{thread_id}` | Delay: {draft.delay_seconds}s"
                    }
                ]
            }
        ]

        return blocks


class ReviewSystem:
    """
    Human-in-the-loop review system.

    Workflow:
    1. Draft generated → Check risk level
    2. LOW risk + auto_approve_low_risk=True → Auto-approve
    3. Otherwise → Send to Slack for review
    4. Human approves/rejects/edits
    5. Approved → Schedule send
    6. Rejected → Stop automation, notify
    7. Timeout (24h) → Escalate
    """

    def __init__(
        self,
        config: ReviewSystemConfig,
        audit_logger: Optional[AuditLogger] = None,
        unipile_client: Optional[Any] = None
    ):
        """
        Initialize review system.

        Args:
            config: Review system configuration
            audit_logger: Optional audit logger
            unipile_client: Optional UnipileClient for sending messages
        """
        self.config = config
        self.audit_logger = audit_logger
        self.unipile_client = unipile_client

        # Initialize Slack notifier if configured
        self.slack_notifier = None
        if config.review_channel == "slack" and config.slack_webhook_url:
            self.slack_notifier = SlackReviewNotifier(
                webhook_url=config.slack_webhook_url,
                channel_id=config.slack_channel_id
            )

        # In-memory review tracking (should be in database for production)
        self._reviews: Dict[str, DraftReview] = {}

        # In-memory draft storage (for mock testing)
        self._drafts: Dict[str, Any] = {}

    def submit_for_review(
        self,
        draft: Draft,
        thread_id: str,
        lead_name: Optional[str] = None,
        conversation_context: str = ""
    ) -> DraftReview:
        """
        Submit draft for human review.

        Args:
            draft: Draft to review
            thread_id: Thread ID
            lead_name: Lead's name
            conversation_context: Conversation context

        Returns:
            DraftReview record
        """
        # Check if should auto-approve
        if self._should_auto_approve(draft):
            logger.info(f"Auto-approving low-risk draft: {draft.id}")
            return self._auto_approve(draft)

        # Create review record
        review = DraftReview(
            draft_id=draft.id,
            status=ReviewStatus.PENDING,
            timeout_at=datetime.utcnow() + timedelta(hours=self.config.review_timeout_hours)
        )

        # Store review and draft
        self._reviews[draft.id] = review
        self._drafts[draft.id] = draft

        # Send to review channel
        if self.config.review_channel == "slack" and self.slack_notifier:
            success = self.slack_notifier.send_review_request(
                draft, thread_id, lead_name, conversation_context
            )
            if not success:
                logger.error(f"Failed to send review request for draft {draft.id}")

        logger.info(
            f"Draft submitted for review: {draft.id} (risk={draft.risk_level.value})",
            extra={
                "draft_id": draft.id,
                "risk_level": draft.risk_level.value,
                "timeout_at": review.timeout_at.isoformat()
            }
        )

        return review

    def approve_draft(
        self,
        draft_id: str,
        reviewer: str,
        edited_content: Optional[str] = None
    ) -> DraftReview:
        """
        Approve draft (with optional edits).

        Args:
            draft_id: Draft ID
            reviewer: Reviewer name/email
            edited_content: Optional edited content

        Returns:
            Updated DraftReview
        """
        review = self._reviews.get(draft_id)
        if not review:
            raise ValueError(f"No review found for draft {draft_id}")

        review.status = ReviewStatus.APPROVED
        review.reviewer = reviewer
        review.decision = ReviewDecision.EDITED if edited_content else ReviewDecision.APPROVED
        review.reviewed_at = datetime.utcnow()
        review.edited_content = edited_content

        # Audit log
        if self.audit_logger:
            self.audit_logger.log_manual_override(
                account_id="unknown",  # Should be passed in
                thread_id="unknown",  # Should be passed in
                override_type="draft_approved",
                performed_by=reviewer,
                reason="Human review approval",
                metadata={
                    "draft_id": draft_id,
                    "edited": edited_content is not None
                }
            )

        logger.info(f"Draft approved: {draft_id} by {reviewer}")

        # Send message after approval
        self._send_approved_draft(draft_id, edited_content)

        return review

    def reject_draft(
        self,
        draft_id: str,
        reviewer: str,
        reason: str
    ) -> DraftReview:
        """
        Reject draft.

        Args:
            draft_id: Draft ID
            reviewer: Reviewer name/email
            reason: Rejection reason

        Returns:
            Updated DraftReview
        """
        review = self._reviews.get(draft_id)
        if not review:
            raise ValueError(f"No review found for draft {draft_id}")

        review.status = ReviewStatus.REJECTED
        review.reviewer = reviewer
        review.decision = ReviewDecision.REJECTED
        review.reviewed_at = datetime.utcnow()
        review.rejection_reason = reason

        # Audit log
        if self.audit_logger:
            self.audit_logger.log_manual_override(
                account_id="unknown",  # Should be passed in
                thread_id="unknown",  # Should be passed in
                override_type="draft_rejected",
                performed_by=reviewer,
                reason=reason,
                metadata={"draft_id": draft_id}
            )

        logger.info(f"Draft rejected: {draft_id} by {reviewer} - {reason}")
        return review

    def check_review_status(self, draft_id: str) -> Optional[DraftReview]:
        """
        Check review status for draft.

        Args:
            draft_id: Draft ID

        Returns:
            DraftReview if exists, None otherwise
        """
        review = self._reviews.get(draft_id)

        # Check for timeout
        if review and review.status == ReviewStatus.PENDING:
            if datetime.utcnow() > review.timeout_at:
                review.status = ReviewStatus.TIMEOUT
                review.decision = ReviewDecision.TIMEOUT
                logger.warning(f"Draft review timed out: {draft_id}")

        return review

    def _should_auto_approve(self, draft: Draft) -> bool:
        """
        Check if draft should be auto-approved.

        Args:
            draft: Draft to check

        Returns:
            True if should auto-approve
        """
        # Never auto-approve if human review required
        if self.config.require_human_review:
            # Only auto-approve low risk if explicitly configured
            return (
                self.config.auto_approve_low_risk and
                draft.risk_level == RiskLevel.LOW
            )
        return True

    def _auto_approve(self, draft: Draft) -> DraftReview:
        """
        Auto-approve draft.

        Args:
            draft: Draft to approve

        Returns:
            Approved DraftReview
        """
        review = DraftReview(
            draft_id=draft.id,
            status=ReviewStatus.APPROVED,
            reviewer="system",
            decision=ReviewDecision.APPROVED,
            reviewed_at=datetime.utcnow(),
            timeout_at=datetime.utcnow()  # Already approved
        )

        self._reviews[draft.id] = review
        return review

    def _send_approved_draft(self, draft_id: str, edited_content: Optional[str] = None):
        """
        Send approved draft to LinkedIn.

        Args:
            draft_id: Draft ID to send
            edited_content: Optional edited content (overrides draft content)
        """
        # Get draft
        draft = self._drafts.get(draft_id)
        if not draft:
            logger.error(f"Draft not found for sending: {draft_id}")
            return

        # Use edited content if provided, otherwise use original
        message_content = edited_content if edited_content else draft.content

        # Send via Unipile if available
        if self.unipile_client:
            try:
                logger.info(f"Sending approved draft to LinkedIn: {draft_id}")
                logger.info(f"  Thread: {draft.thread_id}")
                logger.info(f"  Content: {message_content[:100]}...")

                # Send message
                self.unipile_client.send_message(
                    chat_id=draft.thread_id,
                    text=message_content
                )

                # Update draft status
                draft.status = "sent"  # DraftStatus.SENT
                draft.sent_at = datetime.utcnow()

                logger.info(f"✅ Message sent successfully: {draft_id}")

                # Audit log
                if self.audit_logger:
                    self.audit_logger.log_message_sent(
                        account_id="unknown",
                        thread_id=draft.thread_id,
                        message_id=draft.message_id,
                        content=message_content,
                        draft_id=draft_id,
                        metadata={"edited": edited_content is not None}
                    )

            except Exception as e:
                logger.error(f"Failed to send message: {e}")
                # Draft remains in APPROVED status (can retry later)
        else:
            logger.warning(f"No UnipileClient configured - message NOT sent: {draft_id}")
            logger.info(f"MOCK MODE: Would have sent to thread {draft.thread_id}")
            logger.info(f"MOCK MODE: Message content: {message_content}")

    def get_pending_reviews(self) -> List[DraftReview]:
        """
        Get all pending reviews.

        Returns:
            List of pending DraftReview records
        """
        return [
            review for review in self._reviews.values()
            if review.status == ReviewStatus.PENDING
        ]
