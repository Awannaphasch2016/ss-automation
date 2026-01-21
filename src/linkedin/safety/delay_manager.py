"""
Response Timing & Delay System

Per spec Section 10.1 (Response Timing & Delays):
CRITICAL REQUIREMENTS:
- NO instant replies
- Every outbound message MUST be delayed
- Minimum delay: 2–3 minutes
- Maximum delay: 20–30 minutes
- Delay MUST be randomized (jitter), not fixed
- Longer messages → longer delays than short acknowledgements
"""

import random
import logging
from datetime import datetime, timedelta
from typing import Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class DelayCalculation(BaseModel):
    """Result of delay calculation."""
    delay_seconds: int = Field(..., description="Calculated delay in seconds")
    min_delay: int = Field(..., description="Minimum delay used")
    max_delay: int = Field(..., description="Maximum delay used")
    message_length: int = Field(..., description="Message length that influenced delay")
    jitter_applied: bool = Field(default=True, description="Whether jitter was applied")


def calculate_delay(
    message_content: str,
    min_delay_seconds: int = 120,  # 2 minutes
    max_delay_seconds: int = 1800,  # 30 minutes
) -> DelayCalculation:
    """
    Calculate delay for message send with jitter.

    Per spec Section 10.1:
    - Longer messages → longer delays
    - Short acknowledgements → shorter delays
    - MUST be randomized (jitter)

    Args:
        message_content: Message text
        min_delay_seconds: Minimum delay (default: 2 min)
        max_delay_seconds: Maximum delay (default: 30 min)

    Returns:
        DelayCalculation with calculated delay

    Example:
        >>> calc = calculate_delay("Thanks!")
        >>> assert 120 <= calc.delay_seconds <= 300  # Short message: 2-5 min

        >>> calc = calculate_delay("Hi John, thanks for reaching out! I'd love to discuss...")
        >>> assert 300 <= calc.delay_seconds <= 1800  # Long message: 5-30 min
    """
    message_length = len(message_content)

    # Calculate base delay based on message length
    if message_length < 50:
        # Short acknowledgement: 2-5 minutes
        base_min = min_delay_seconds
        base_max = min(300, max_delay_seconds)
    elif message_length < 150:
        # Medium message: 5-15 minutes
        base_min = max(300, min_delay_seconds)
        base_max = min(900, max_delay_seconds)
    else:
        # Long message: 15-30 minutes
        base_min = max(900, min_delay_seconds)
        base_max = max_delay_seconds

    # Add jitter (randomization)
    delay_seconds = random.randint(base_min, base_max)

    logger.debug(
        f"Calculated delay for message (len={message_length}): {delay_seconds}s",
        extra={
            "message_length": message_length,
            "delay_seconds": delay_seconds,
            "min_delay": base_min,
            "max_delay": base_max
        }
    )

    return DelayCalculation(
        delay_seconds=delay_seconds,
        min_delay=base_min,
        max_delay=base_max,
        message_length=message_length,
        jitter_applied=True
    )


class DelayManager:
    """
    Manages delayed message sending.

    Per spec Section 10.1: Queue system for delayed sends.

    Usage:
        manager = DelayManager()
        send_time = manager.schedule_send(message_content, thread_id)
        # Later: manager.is_ready_to_send(thread_id)
    """

    def __init__(self):
        """Initialize delay manager."""
        self._scheduled_sends: dict[str, datetime] = {}

    def schedule_send(
        self,
        thread_id: str,
        message_content: str,
        min_delay_seconds: int = 120,
        max_delay_seconds: int = 1800,
    ) -> datetime:
        """
        Schedule a message send with calculated delay.

        Args:
            thread_id: Thread ID
            message_content: Message text
            min_delay_seconds: Minimum delay
            max_delay_seconds: Maximum delay

        Returns:
            Scheduled send time (UTC)
        """
        delay_calc = calculate_delay(
            message_content,
            min_delay_seconds=min_delay_seconds,
            max_delay_seconds=max_delay_seconds
        )

        send_time = datetime.utcnow() + timedelta(seconds=delay_calc.delay_seconds)
        self._scheduled_sends[thread_id] = send_time

        logger.info(
            f"Scheduled send for thread {thread_id} at {send_time.isoformat()}Z",
            extra={
                "thread_id": thread_id,
                "send_time": send_time.isoformat(),
                "delay_seconds": delay_calc.delay_seconds,
                "message_length": delay_calc.message_length
            }
        )

        return send_time

    def is_ready_to_send(self, thread_id: str) -> bool:
        """
        Check if scheduled send time has passed.

        Args:
            thread_id: Thread ID

        Returns:
            True if ready to send, False otherwise
        """
        if thread_id not in self._scheduled_sends:
            logger.warning(f"No scheduled send for thread {thread_id}")
            return False

        send_time = self._scheduled_sends[thread_id]
        ready = datetime.utcnow() >= send_time

        if ready:
            logger.info(
                f"Thread {thread_id} ready to send",
                extra={"thread_id": thread_id, "send_time": send_time.isoformat()}
            )
            # Remove from schedule
            del self._scheduled_sends[thread_id]

        return ready

    def get_scheduled_time(self, thread_id: str) -> Optional[datetime]:
        """
        Get scheduled send time for a thread.

        Args:
            thread_id: Thread ID

        Returns:
            Scheduled send time (UTC) or None
        """
        return self._scheduled_sends.get(thread_id)

    def cancel_send(self, thread_id: str) -> bool:
        """
        Cancel a scheduled send.

        Args:
            thread_id: Thread ID

        Returns:
            True if cancelled, False if not found
        """
        if thread_id in self._scheduled_sends:
            del self._scheduled_sends[thread_id]
            logger.info(f"Cancelled scheduled send for thread {thread_id}")
            return True

        return False
