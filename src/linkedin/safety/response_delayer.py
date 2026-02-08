"""
Response Delayer - Async delay for webhook handler.

Wraps the delay calculation from delay_manager with an async sleep
for use in background tasks.
"""

import asyncio
import logging

from .delay_manager import calculate_delay

logger = logging.getLogger(__name__)


class ResponseDelayer:
    """
    Adds human-like delay before sending responses.

    Per spec Section 10.1: NO instant replies. Every outbound message
    MUST be delayed with randomized jitter.
    """

    def __init__(self, min_seconds: int = 120, max_seconds: int = 1800):
        self.min_seconds = min_seconds
        self.max_seconds = max_seconds

    async def wait_async(self, message_length: int = 100) -> int:
        """
        Wait a randomized delay before responding.

        Args:
            message_length: Length of message to calibrate delay.

        Returns:
            Actual delay in seconds.
        """
        calc = calculate_delay(
            "x" * message_length,
            min_delay_seconds=self.min_seconds,
            max_delay_seconds=self.max_seconds,
        )
        delay = calc.delay_seconds
        logger.info(f"Delaying response by {delay}s")
        await asyncio.sleep(delay)
        return delay
