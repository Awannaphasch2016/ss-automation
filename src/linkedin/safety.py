"""
Safety Module for LinkedIn Automation

Provides rate limiting, response delays, and message filtering
to maintain account safety and avoid LinkedIn restrictions.

Key safety measures:
1. Rate limiting: Max 50 responses/day
2. Random delays: 30-120 seconds before responding
3. Message filtering: Skip spam, self-messages, duplicates
4. Human-in-the-loop: Optional approval workflow
"""

import asyncio
import hashlib
import json
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Set

from src.config import (
    LINKEDIN_MAX_DAILY_RESPONSES,
    LINKEDIN_MIN_DELAY_SECONDS,
    LINKEDIN_MAX_DELAY_SECONDS,
    PROJECT_ROOT,
)

logger = logging.getLogger(__name__)


@dataclass
class RateLimitState:
    """Persistent state for rate limiting."""
    date: str  # YYYY-MM-DD
    count: int = 0
    message_ids: Set[str] = field(default_factory=set)


class RateLimiter:
    """
    Enforce daily message response limits.

    State is persisted to disk to survive restarts.

    Usage:
        limiter = RateLimiter(max_daily=50)

        if limiter.can_respond():
            limiter.record_response(message_id)
            # ... send response
        else:
            logger.warning("Daily limit reached")
    """

    STATE_FILE = PROJECT_ROOT / ".linkedin_rate_limit_state.json"

    def __init__(self, max_daily: int = None):
        self.max_daily = max_daily or LINKEDIN_MAX_DAILY_RESPONSES
        self._state: Optional[RateLimitState] = None
        self._load_state()

    def _load_state(self) -> None:
        """Load state from disk or create new."""
        today = datetime.now().strftime("%Y-%m-%d")

        if self.STATE_FILE.exists():
            try:
                with open(self.STATE_FILE) as f:
                    data = json.load(f)

                # Reset if new day
                if data.get("date") != today:
                    self._state = RateLimitState(date=today)
                else:
                    self._state = RateLimitState(
                        date=data["date"],
                        count=data.get("count", 0),
                        message_ids=set(data.get("message_ids", [])),
                    )
            except Exception as e:
                logger.warning(f"Failed to load rate limit state: {e}")
                self._state = RateLimitState(date=today)
        else:
            self._state = RateLimitState(date=today)

    def _save_state(self) -> None:
        """Persist state to disk."""
        try:
            with open(self.STATE_FILE, "w") as f:
                json.dump({
                    "date": self._state.date,
                    "count": self._state.count,
                    "message_ids": list(self._state.message_ids),
                }, f)
        except Exception as e:
            logger.error(f"Failed to save rate limit state: {e}")

    def _check_date_reset(self) -> None:
        """Reset counter if new day."""
        today = datetime.now().strftime("%Y-%m-%d")
        if self._state.date != today:
            logger.info(f"New day detected, resetting rate limit counter")
            self._state = RateLimitState(date=today)
            self._save_state()

    def can_respond(self) -> bool:
        """Check if we can send another response today."""
        self._check_date_reset()
        return self._state.count < self.max_daily

    def is_duplicate(self, message_id: str) -> bool:
        """Check if we've already responded to this message."""
        self._check_date_reset()
        return message_id in self._state.message_ids

    def record_response(self, message_id: str) -> None:
        """Record that we sent a response."""
        self._check_date_reset()
        self._state.count += 1
        self._state.message_ids.add(message_id)
        self._save_state()
        logger.info(
            f"Recorded response. Daily count: {self._state.count}/{self.max_daily}"
        )

    def get_remaining(self) -> int:
        """Get remaining responses for today."""
        self._check_date_reset()
        return max(0, self.max_daily - self._state.count)

    def get_stats(self) -> dict:
        """Get current rate limit stats."""
        self._check_date_reset()
        return {
            "date": self._state.date,
            "count": self._state.count,
            "max_daily": self.max_daily,
            "remaining": self.get_remaining(),
            "messages_processed": len(self._state.message_ids),
        }


class ResponseDelayer:
    """
    Add human-like random delays before sending responses.

    Delays are randomized between min and max to appear natural.

    Usage:
        delayer = ResponseDelayer(min_seconds=30, max_seconds=120)

        # Synchronous
        delayer.wait()

        # Asynchronous
        await delayer.wait_async()
    """

    def __init__(
        self,
        min_seconds: int = None,
        max_seconds: int = None,
    ):
        self.min_seconds = min_seconds or LINKEDIN_MIN_DELAY_SECONDS
        self.max_seconds = max_seconds or LINKEDIN_MAX_DELAY_SECONDS

    def get_delay(self) -> float:
        """Get a random delay duration."""
        # Use triangular distribution for more natural variance
        # Mode is closer to minimum (people respond faster sometimes)
        mode = self.min_seconds + (self.max_seconds - self.min_seconds) * 0.3
        delay = random.triangular(self.min_seconds, self.max_seconds, mode)
        return round(delay, 1)

    def wait(self) -> float:
        """
        Wait for a random delay (synchronous).

        Returns:
            The actual delay in seconds
        """
        delay = self.get_delay()
        logger.info(f"Waiting {delay:.1f}s before responding...")
        time.sleep(delay)
        return delay

    async def wait_async(self) -> float:
        """
        Wait for a random delay (asynchronous).

        Returns:
            The actual delay in seconds
        """
        delay = self.get_delay()
        logger.info(f"Waiting {delay:.1f}s before responding...")
        await asyncio.sleep(delay)
        return delay


class MessageFilter:
    """
    Filter messages to determine which should receive automated responses.

    Filters out:
    - Messages from self
    - Duplicate messages (already processed)
    - Spam patterns
    - Blacklisted senders
    - Messages that are too short

    Usage:
        filter = MessageFilter(blacklist=["spammer@example.com"])

        if filter.should_respond(message):
            # ... generate and send response
    """

    # Common spam patterns
    SPAM_PATTERNS = [
        "click here",
        "limited time",
        "act now",
        "free trial",
        "no obligation",
        "double your",
        "make money fast",
        "work from home opportunity",
        "crypto investment",
        "guaranteed returns",
    ]

    def __init__(
        self,
        blacklist: list[str] = None,
        min_message_length: int = 5,
    ):
        self.blacklist = set(blacklist or [])
        self.min_message_length = min_message_length

    def should_respond(
        self,
        message_text: str,
        sender_id: str,
        account_user_id: str,
        sender_name: str = "",
    ) -> tuple[bool, str]:
        """
        Determine if we should respond to this message.

        Args:
            message_text: The message content
            sender_id: ID of the sender
            account_user_id: ID of the connected account (to detect self-messages)
            sender_name: Name of the sender (for blacklist check)

        Returns:
            Tuple of (should_respond, reason)
        """
        # Filter: Self-messages
        if sender_id == account_user_id:
            return False, "Message is from self"

        # Filter: Empty or very short messages
        if not message_text or len(message_text.strip()) < self.min_message_length:
            return False, f"Message too short (<{self.min_message_length} chars)"

        # Filter: Blacklisted sender
        if sender_id in self.blacklist or sender_name.lower() in self.blacklist:
            return False, "Sender is blacklisted"

        # Filter: Spam patterns
        lower_text = message_text.lower()
        for pattern in self.SPAM_PATTERNS:
            if pattern in lower_text:
                return False, f"Message contains spam pattern: '{pattern}'"

        return True, "Message passed all filters"

    def add_to_blacklist(self, sender_id: str) -> None:
        """Add a sender to the blacklist."""
        self.blacklist.add(sender_id)
        logger.info(f"Added {sender_id} to blacklist")

    def remove_from_blacklist(self, sender_id: str) -> None:
        """Remove a sender from the blacklist."""
        self.blacklist.discard(sender_id)
        logger.info(f"Removed {sender_id} from blacklist")


class ApprovalQueue:
    """
    Optional human-in-the-loop approval for automated responses.

    Queues responses for review before sending.

    Usage:
        queue = ApprovalQueue()

        # Add pending response
        queue.add_pending(message_id, original_message, generated_response)

        # In approval UI/CLI:
        pending = queue.get_pending()
        if user_approves:
            queue.approve(message_id)
        else:
            queue.reject(message_id, reason="Too informal")
    """

    QUEUE_FILE = PROJECT_ROOT / ".linkedin_approval_queue.json"

    def __init__(self):
        self._queue: dict = {}
        self._load_queue()

    def _load_queue(self) -> None:
        """Load queue from disk."""
        if self.QUEUE_FILE.exists():
            try:
                with open(self.QUEUE_FILE) as f:
                    self._queue = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load approval queue: {e}")
                self._queue = {}

    def _save_queue(self) -> None:
        """Save queue to disk."""
        try:
            with open(self.QUEUE_FILE, "w") as f:
                json.dump(self._queue, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save approval queue: {e}")

    def add_pending(
        self,
        message_id: str,
        chat_id: str,
        original_message: str,
        generated_response: str,
        sender_name: str = "Unknown",
    ) -> None:
        """Add a response to the approval queue."""
        self._queue[message_id] = {
            "chat_id": chat_id,
            "original_message": original_message,
            "generated_response": generated_response,
            "sender_name": sender_name,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
        }
        self._save_queue()
        logger.info(f"Added message {message_id} to approval queue")

    def get_pending(self) -> list[dict]:
        """Get all pending responses."""
        pending = [
            {"message_id": mid, **data}
            for mid, data in self._queue.items()
            if data.get("status") == "pending"
        ]
        return sorted(pending, key=lambda x: x.get("created_at", ""))

    def approve(self, message_id: str) -> Optional[dict]:
        """Approve a pending response for sending."""
        if message_id in self._queue:
            self._queue[message_id]["status"] = "approved"
            self._queue[message_id]["approved_at"] = datetime.now().isoformat()
            self._save_queue()
            logger.info(f"Approved message {message_id}")
            return self._queue[message_id]
        return None

    def reject(self, message_id: str, reason: str = "") -> None:
        """Reject a pending response."""
        if message_id in self._queue:
            self._queue[message_id]["status"] = "rejected"
            self._queue[message_id]["rejected_at"] = datetime.now().isoformat()
            self._queue[message_id]["reject_reason"] = reason
            self._save_queue()
            logger.info(f"Rejected message {message_id}: {reason}")

    def clear_old(self, days: int = 7) -> int:
        """Clear entries older than N days."""
        cutoff = datetime.now() - timedelta(days=days)
        to_remove = []

        for mid, data in self._queue.items():
            created = datetime.fromisoformat(data.get("created_at", ""))
            if created < cutoff:
                to_remove.append(mid)

        for mid in to_remove:
            del self._queue[mid]

        if to_remove:
            self._save_queue()
            logger.info(f"Cleared {len(to_remove)} old queue entries")

        return len(to_remove)
