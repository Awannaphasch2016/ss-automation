"""
Message Filter - Decides whether to respond to an incoming message.

Filters out self-messages, blocked senders, and non-actionable content.
"""

import logging
from typing import Tuple

logger = logging.getLogger(__name__)


class GuardStatus:
    ALLOWED = "allowed"
    BLOCKED = "blocked"


class GuardResult:
    def __init__(self, status: str, reason: str = ""):
        self.status = status
        self.reason = reason


class MessageFilter:
    """
    Filters incoming messages to decide if automation should respond.

    Checks:
    - Skip messages from self (the connected account)
    - Skip empty or very short messages
    - Skip blocked senders
    """

    def __init__(self):
        self._blocked_senders: set[str] = set()

    def block_sender(self, sender_id: str) -> None:
        """Add a sender to the block list."""
        self._blocked_senders.add(sender_id)

    def should_respond(
        self,
        message_text: str,
        sender_id: str,
        account_user_id: str,
        sender_name: str = "",
    ) -> Tuple[bool, str]:
        """
        Decide whether to respond to a message.

        Args:
            message_text: The message content.
            sender_id: ID of the message sender.
            account_user_id: ID of the connected LinkedIn account.
            sender_name: Display name of sender (for logging).

        Returns:
            Tuple of (should_respond, reason).
        """
        # Skip self-messages
        if sender_id == account_user_id:
            return False, "self_message"

        # Skip empty messages
        if not message_text or not message_text.strip():
            return False, "empty_message"

        # Skip very short messages (likely reactions or "ok")
        if len(message_text.strip()) < 3:
            return False, "message_too_short"

        # Skip blocked senders
        if sender_id in self._blocked_senders:
            logger.info(f"Blocked sender: {sender_name} ({sender_id})")
            return False, "blocked_sender"

        return True, "ok"
