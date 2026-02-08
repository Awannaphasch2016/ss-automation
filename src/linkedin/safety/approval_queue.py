"""
Approval Queue - Human-in-the-loop review for generated responses.

Queues generated responses for human review before sending.
"""

import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class ApprovalQueue:
    """
    In-memory queue for responses awaiting human approval.

    Usage:
        queue = ApprovalQueue()
        queue.add_pending(message_id, chat_id, original, response, sender)
        pending = queue.get_pending()
        queue.approve(message_id)  # or queue.reject(message_id, reason)
    """

    def __init__(self):
        self._pending: dict[str, dict] = {}
        self._approved: dict[str, dict] = {}
        self._rejected: dict[str, dict] = {}

    def add_pending(
        self,
        message_id: str,
        chat_id: str,
        original_message: str,
        generated_response: str,
        sender_name: str = "",
    ) -> None:
        """Add a response to the approval queue."""
        self._pending[message_id] = {
            "message_id": message_id,
            "chat_id": chat_id,
            "original_message": original_message,
            "generated_response": generated_response,
            "sender_name": sender_name,
            "queued_at": datetime.utcnow().isoformat(),
        }
        logger.info(
            f"Queued response for approval: {message_id} "
            f"(from {sender_name})"
        )

    def get_pending(self) -> list[dict]:
        """Get all pending responses."""
        return list(self._pending.values())

    def approve(self, message_id: str) -> Optional[dict]:
        """
        Approve a pending response.

        Returns:
            The approved response data, or None if not found.
        """
        data = self._pending.pop(message_id, None)
        if data:
            data["approved_at"] = datetime.utcnow().isoformat()
            self._approved[message_id] = data
            logger.info(f"Approved response: {message_id}")
        return data

    def reject(self, message_id: str, reason: str = "") -> Optional[dict]:
        """
        Reject a pending response.

        Returns:
            The rejected response data, or None if not found.
        """
        data = self._pending.pop(message_id, None)
        if data:
            data["rejected_at"] = datetime.utcnow().isoformat()
            data["reject_reason"] = reason
            self._rejected[message_id] = data
            logger.info(f"Rejected response: {message_id} ({reason})")
        return data

    def get_stats(self) -> dict:
        """Get queue statistics."""
        return {
            "pending": len(self._pending),
            "approved": len(self._approved),
            "rejected": len(self._rejected),
        }
