"""
Consecutive Message Guard

Per spec Section 10.3 (Consecutive Sends Protection):
CRITICAL REQUIREMENT:
- System MUST NOT send more than 2–3 consecutive messages without lead reply

If lead does not respond:
- Stop automation
- Optionally escalate to human review
"""

import logging
from enum import Enum
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class GuardStatus(str, Enum):
    """Message guard status."""
    OK = "ok"  # Under limit, can send
    WARNING = "warning"  # At limit-1, warn
    BLOCKED = "blocked"  # At limit, MUST NOT send


class GuardResult(BaseModel):
    """Result of consecutive message check."""
    status: GuardStatus = Field(..., description="Guard status")
    can_send: bool = Field(..., description="Whether message can be sent")
    consecutive_count: int = Field(..., description="Current consecutive message count")
    max_consecutive: int = Field(..., description="Maximum consecutive allowed")
    reason: str | None = Field(None, description="Why sending is blocked")


class MessageGuard:
    """
    Guards against sending too many consecutive messages.

    Per spec Section 10.3:
    - Max 2-3 consecutive messages without reply
    - Stop automation if limit reached
    - Escalate to human review

    Usage:
        guard = MessageGuard()
        result = guard.check(thread_id, consecutive_count=2, max_consecutive=3)
        if result.can_send:
            # Send message
            pass
        else:
            # Stop automation, escalate to human
            pass
    """

    def check(
        self,
        thread_id: str,
        consecutive_count: int,
        max_consecutive: int = 3,
    ) -> GuardResult:
        """
        Check if another message can be sent.

        Args:
            thread_id: Thread ID
            consecutive_count: Current consecutive agent messages
            max_consecutive: Maximum allowed (default: 3)

        Returns:
            GuardResult with decision
        """
        # Check if at or over limit
        if consecutive_count >= max_consecutive:
            logger.warning(
                f"Consecutive message limit reached for thread {thread_id}",
                extra={
                    "thread_id": thread_id,
                    "consecutive_count": consecutive_count,
                    "max_consecutive": max_consecutive
                }
            )

            return GuardResult(
                status=GuardStatus.BLOCKED,
                can_send=False,
                consecutive_count=consecutive_count,
                max_consecutive=max_consecutive,
                reason=f"Already sent {consecutive_count} consecutive messages (max: {max_consecutive})"
            )

        # Check if approaching limit (at limit-1)
        if consecutive_count == max_consecutive - 1:
            logger.info(
                f"Approaching consecutive message limit for thread {thread_id}",
                extra={
                    "thread_id": thread_id,
                    "consecutive_count": consecutive_count,
                    "max_consecutive": max_consecutive
                }
            )

            return GuardResult(
                status=GuardStatus.WARNING,
                can_send=True,
                consecutive_count=consecutive_count,
                max_consecutive=max_consecutive,
                reason=None
            )

        # Under limit, OK to send
        return GuardResult(
            status=GuardStatus.OK,
            can_send=True,
            consecutive_count=consecutive_count,
            max_consecutive=max_consecutive,
            reason=None
        )

    def should_escalate(self, consecutive_count: int, max_consecutive: int = 3) -> bool:
        """
        Check if automation should be paused and escalated to human.

        Args:
            consecutive_count: Current consecutive count
            max_consecutive: Maximum allowed

        Returns:
            True if should escalate, False otherwise
        """
        # Escalate if at or over limit
        should_escalate = consecutive_count >= max_consecutive

        if should_escalate:
            logger.warning(
                f"Escalating thread to human review (consecutive_count={consecutive_count})"
            )

        return should_escalate
