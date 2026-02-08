"""
Rate Limiting System

Per spec Section 10.2 (Daily & Hourly Limits):
CRITICAL REQUIREMENTS:

New / low-activity accounts:
- Max 10–20 AI-assisted conversations per day

Established accounts:
- Max 30–50 AI-assisted conversations per day

Hourly limits:
- Max 15–20 messages/hour

When limits reached:
- Queue messages OR pause automation for the account
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class RateLimitStatus(str, Enum):
    """Rate limit status."""
    OK = "ok"  # Under limit, can send
    APPROACHING = "approaching"  # Near limit (80%+), warn
    DAILY_LIMIT_REACHED = "daily_limit_reached"  # Daily limit hit
    HOURLY_LIMIT_REACHED = "hourly_limit_reached"  # Hourly limit hit


class RateLimitResult(BaseModel):
    """Result of rate limit check."""
    status: RateLimitStatus = Field(..., description="Limit status")
    can_send: bool = Field(..., description="Whether message can be sent now")
    daily_count: int = Field(..., description="Messages sent today")
    daily_limit: int = Field(..., description="Daily limit threshold")
    hourly_count: int = Field(..., description="Messages sent in last hour")
    hourly_limit: int = Field(..., description="Hourly limit threshold")
    reset_time: Optional[datetime] = Field(None, description="When limit resets")
    reason: Optional[str] = Field(None, description="Why sending is blocked")


class RateLimiter:
    """
    Rate limiter for LinkedIn message sends.

    Per spec Section 10.2:
    - Track sends per account (daily and hourly)
    - Enforce limits based on account age
    - Queue or pause on limit reached

    Usage:
        limiter = RateLimiter()
        result = limiter.check_limit(account_id, daily_limit=20, hourly_limit=15)
        if result.can_send:
            # Send message
            limiter.record_send(account_id)
    """

    def __init__(self, daily_limit: int = 20, hourly_limit: int = 15):
        """Initialize rate limiter."""
        # Track sends per account: {account_id: [timestamp1, timestamp2, ...]}
        self._send_history: dict[str, list[datetime]] = {}
        # Track processed message IDs (dedup)
        self._processed_ids: set[str] = set()
        # Default limits for simple interface
        self._daily_limit = daily_limit
        self._hourly_limit = hourly_limit

    def check_limit(
        self,
        account_id: str,
        daily_limit: int,
        hourly_limit: int = 15,
    ) -> RateLimitResult:
        """
        Check if account can send a message.

        Args:
            account_id: Unipile account ID
            daily_limit: Max messages per day
            hourly_limit: Max messages per hour (default: 15)

        Returns:
            RateLimitResult with status and decision
        """
        now = datetime.utcnow()

        # Get send history for account
        history = self._send_history.get(account_id, [])

        # Clean old history (> 24 hours)
        cutoff_daily = now - timedelta(days=1)
        history = [ts for ts in history if ts > cutoff_daily]
        self._send_history[account_id] = history

        # Count sends in last 24 hours (daily)
        daily_count = len(history)

        # Count sends in last hour (hourly)
        cutoff_hourly = now - timedelta(hours=1)
        hourly_count = len([ts for ts in history if ts > cutoff_hourly])

        # Check hourly limit first (more restrictive)
        if hourly_count >= hourly_limit:
            logger.warning(
                f"Hourly rate limit reached for account {account_id}",
                extra={
                    "account_id": account_id,
                    "hourly_count": hourly_count,
                    "hourly_limit": hourly_limit
                }
            )

            # Reset time: 1 hour from oldest message in last hour
            oldest_in_hour = min([ts for ts in history if ts > cutoff_hourly])
            reset_time = oldest_in_hour + timedelta(hours=1)

            return RateLimitResult(
                status=RateLimitStatus.HOURLY_LIMIT_REACHED,
                can_send=False,
                daily_count=daily_count,
                daily_limit=daily_limit,
                hourly_count=hourly_count,
                hourly_limit=hourly_limit,
                reset_time=reset_time,
                reason=f"Hourly limit reached ({hourly_count}/{hourly_limit})"
            )

        # Check daily limit
        if daily_count >= daily_limit:
            logger.warning(
                f"Daily rate limit reached for account {account_id}",
                extra={
                    "account_id": account_id,
                    "daily_count": daily_count,
                    "daily_limit": daily_limit
                }
            )

            # Reset time: 24 hours from oldest message
            reset_time = min(history) + timedelta(days=1)

            return RateLimitResult(
                status=RateLimitStatus.DAILY_LIMIT_REACHED,
                can_send=False,
                daily_count=daily_count,
                daily_limit=daily_limit,
                hourly_count=hourly_count,
                hourly_limit=hourly_limit,
                reset_time=reset_time,
                reason=f"Daily limit reached ({daily_count}/{daily_limit})"
            )

        # Check if approaching limits (80%+)
        if daily_count >= daily_limit * 0.8 or hourly_count >= hourly_limit * 0.8:
            logger.info(
                f"Approaching rate limit for account {account_id}",
                extra={
                    "account_id": account_id,
                    "daily_count": daily_count,
                    "daily_limit": daily_limit,
                    "hourly_count": hourly_count,
                    "hourly_limit": hourly_limit
                }
            )

            return RateLimitResult(
                status=RateLimitStatus.APPROACHING,
                can_send=True,
                daily_count=daily_count,
                daily_limit=daily_limit,
                hourly_count=hourly_count,
                hourly_limit=hourly_limit,
                reset_time=None,
                reason=None
            )

        # Under limit, OK to send
        return RateLimitResult(
            status=RateLimitStatus.OK,
            can_send=True,
            daily_count=daily_count,
            daily_limit=daily_limit,
            hourly_count=hourly_count,
            hourly_limit=hourly_limit,
            reset_time=None,
            reason=None
        )

    def record_send(self, account_id: str) -> None:
        """
        Record a message send.

        Args:
            account_id: Unipile account ID
        """
        now = datetime.utcnow()

        if account_id not in self._send_history:
            self._send_history[account_id] = []

        self._send_history[account_id].append(now)

        logger.info(
            f"Recorded send for account {account_id}",
            extra={"account_id": account_id, "timestamp": now.isoformat()}
        )

    def reset_limits(self, account_id: str) -> None:
        """
        Reset limits for an account (for testing or manual override).

        Args:
            account_id: Unipile account ID
        """
        if account_id in self._send_history:
            del self._send_history[account_id]
            logger.info(f"Reset rate limits for account {account_id}")

    def get_status(self, account_id: str, daily_limit: int, hourly_limit: int = 15) -> RateLimitResult:
        """
        Get current rate limit status without recording a send.

        Args:
            account_id: Unipile account ID
            daily_limit: Daily limit
            hourly_limit: Hourly limit

        Returns:
            RateLimitResult
        """
        return self.check_limit(account_id, daily_limit, hourly_limit)

    # Simple interface used by webhook_handler
    def can_respond(self, account_id: str = "default") -> bool:
        """Check if a response can be sent (simple interface)."""
        result = self.check_limit(account_id, self._daily_limit, self._hourly_limit)
        return result.can_send

    def is_duplicate(self, message_id: str) -> bool:
        """Check if a message has already been processed."""
        return message_id in self._processed_ids

    def record_response(self, message_id: str, account_id: str = "default") -> None:
        """Record a sent response for rate limiting and dedup."""
        self._processed_ids.add(message_id)
        self.record_send(account_id)

    def get_stats(self) -> dict:
        """Get rate limiter statistics."""
        now = datetime.utcnow()
        total_today = 0
        for history in self._send_history.values():
            cutoff = now - timedelta(days=1)
            total_today += len([ts for ts in history if ts > cutoff])
        return {
            "total_responses_today": total_today,
            "processed_messages": len(self._processed_ids),
            "daily_limit": self._daily_limit,
            "hourly_limit": self._hourly_limit,
        }
