"""
Unipile API Client

Handles all communication with Unipile API for LinkedIn messaging.
Reference: https://developer.unipile.com/docs/send-messages
"""

import logging
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import UNIPILE_API_KEY, UNIPILE_DSN

logger = logging.getLogger(__name__)


@dataclass
class LinkedInMessage:
    """Represents an incoming LinkedIn message."""
    message_id: str
    chat_id: str
    sender_id: str
    sender_name: str
    text: str
    account_user_id: str  # The connected LinkedIn account's user ID
    timestamp: Optional[str] = None

    @property
    def is_from_self(self) -> bool:
        """Check if message was sent by the connected account (not incoming)."""
        return self.sender_id == self.account_user_id


@dataclass
class ChatHistory:
    """Conversation history for context."""
    messages: list[dict]  # List of {role: 'user'|'assistant', content: str}


class UnipileClient:
    """
    Client for Unipile LinkedIn Messaging API.

    Usage:
        client = UnipileClient()

        # Get chat history for context
        history = client.get_chat_history(chat_id, limit=5)

        # Send a response
        client.send_message(chat_id, "Hello, thanks for reaching out!")
    """

    def __init__(self, api_key: str = None, dsn: str = None):
        self.api_key = api_key or UNIPILE_API_KEY
        self.dsn = dsn or UNIPILE_DSN
        self.base_url = f"https://{self.dsn}/api/v1"

        if not self.api_key:
            raise ValueError(
                "UNIPILE_API_KEY is required. "
                "Set it in environment or pass to constructor."
            )

    @property
    def _headers(self) -> dict:
        return {
            "X-API-KEY": self.api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def get_accounts(self) -> list[dict]:
        """
        Get all connected LinkedIn accounts.

        Returns:
            List of account objects with id, provider, user info
        """
        response = requests.get(
            f"{self.base_url}/accounts",
            headers=self._headers,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_chat_details(self, chat_id: str) -> dict:
        """
        Get detailed information about a chat.

        Args:
            chat_id: The chat/conversation ID

        Returns:
            Chat object with read_only, content_type, disabledFeatures, etc.
        """
        response = requests.get(
            f"{self.base_url}/chats/{chat_id}",
            headers=self._headers,
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def can_reply_to_chat(self, chat_id: str) -> tuple[bool, str]:
        """
        Check if replies are allowed for a chat.

        LinkedIn restricts replies on sponsored/InMail messages.

        Args:
            chat_id: The chat/conversation ID

        Returns:
            Tuple of (can_reply, reason)
        """
        details = self.get_chat_details(chat_id)

        if details.get("read_only", 0) == 1:
            return False, "Chat is read-only"

        disabled = details.get("disabledFeatures", [])
        if "reply" in disabled:
            return False, "Replies are disabled for this chat"

        content_type = details.get("content_type", "regular")
        if content_type == "sponsored":
            return False, "Cannot reply to sponsored messages"

        return True, "OK"

    def get_chats(self, account_id: str = None, limit: int = 20) -> list[dict]:
        """
        Get recent chats/conversations.

        Args:
            account_id: Filter by specific account
            limit: Max number of chats to return

        Returns:
            List of chat objects
        """
        params = {"limit": limit}
        if account_id:
            params["account_id"] = account_id

        response = requests.get(
            f"{self.base_url}/chats",
            headers=self._headers,
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_chat_messages(
        self,
        chat_id: str,
        limit: int = 10,
        before: str = None,
    ) -> list[dict]:
        """
        Get messages from a specific chat.

        Args:
            chat_id: The chat/conversation ID
            limit: Max messages to return
            before: Cursor for pagination (message ID)

        Returns:
            List of message objects (newest first)
        """
        params = {"limit": limit}
        if before:
            params["before"] = before

        response = requests.get(
            f"{self.base_url}/chats/{chat_id}/messages",
            headers=self._headers,
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_chat_history(
        self,
        chat_id: str,
        account_user_id: str,
        limit: int = 5,
    ) -> ChatHistory:
        """
        Get chat history formatted for LLM context.

        Args:
            chat_id: The chat/conversation ID
            account_user_id: The connected account's user ID (to determine role)
            limit: Max messages to include

        Returns:
            ChatHistory with messages formatted as user/assistant roles
        """
        raw_messages = self.get_chat_messages(chat_id, limit=limit)

        # Convert to LLM format (oldest first for context)
        messages = []
        for msg in reversed(raw_messages):
            sender_id = msg.get("sender", {}).get("attendee_provider_id", "")
            text = msg.get("text", "")

            if not text:
                continue

            # Determine role based on sender
            if sender_id == account_user_id:
                role = "assistant"  # Message from our connected account
            else:
                role = "user"  # Message from the other person

            messages.append({"role": role, "content": text})

        return ChatHistory(messages=messages)

    def send_message(self, chat_id: str, text: str, account_id: str = None) -> dict:
        """
        Send a message to a chat.

        Args:
            chat_id: The chat/conversation ID
            text: Message content to send
            account_id: Optional account ID (auto-fetched if not provided)

        Returns:
            Response from API with message details
        """
        logger.info(f"Sending message to chat {chat_id}: {text[:50]}...")

        # Get account_id if not provided
        if not account_id:
            accounts = self.get_accounts()
            if accounts:
                account_id = accounts[0].get("id")

        # Use form-data format as required by Unipile API
        data = {"text": text}
        if account_id:
            data["account_id"] = account_id

        response = requests.post(
            f"{self.base_url}/chats/{chat_id}/messages",
            headers={
                "X-API-KEY": self.api_key,
                "Accept": "application/json",
            },
            data=data,  # form-data, not json
            timeout=30,
        )
        response.raise_for_status()

        result = response.json()
        logger.info(f"Message sent successfully to chat {chat_id}")
        return result

    def create_post(self, account_id: str, text: str) -> dict:
        """
        Create a LinkedIn feed post via Unipile Posts API.

        Args:
            account_id: Unipile account ID to post from
            text: Post content text

        Returns:
            Response dict with post_id from Unipile

        Raises:
            ValueError: If account_id or text is empty
            requests.HTTPError: If API call fails
        """
        if not account_id:
            raise ValueError("account_id is required")
        if not text:
            raise ValueError("text is required")

        logger.info(f"Creating LinkedIn post for account {account_id}: {text[:50]}...")

        response = requests.post(
            f"{self.base_url}/posts",
            headers={
                "X-API-KEY": self.api_key,
                "Accept": "application/json",
            },
            data={
                "account_id": account_id,
                "text": text,
            },
            timeout=30,
        )
        response.raise_for_status()

        result = response.json()
        logger.info(f"Post created successfully for account {account_id}")
        return result

    def parse_webhook_message(self, payload: dict) -> Optional[LinkedInMessage]:
        """
        Parse incoming webhook payload into LinkedInMessage.

        Args:
            payload: Raw webhook payload from Unipile

        Returns:
            LinkedInMessage if valid message event, None otherwise
        """
        try:
            # Unipile webhook structure (actual):
            # - message: string (the text)
            # - message_id: string
            # - chat_id: string
            # - sender: {attendee_name, attendee_provider_id, ...}
            # - account_info: {user_id, ...}
            # - timestamp: string

            sender = payload.get("sender", {})
            account_info = payload.get("account_info", {})

            # Message text is directly a string, not a nested object
            message_text = payload.get("message", "")
            if not isinstance(message_text, str):
                # Fallback if message is somehow a dict (old format)
                message_text = message_text.get("text", "") if isinstance(message_text, dict) else ""

            return LinkedInMessage(
                message_id=payload.get("message_id", ""),
                chat_id=payload.get("chat_id", ""),
                sender_id=sender.get("attendee_provider_id", ""),
                sender_name=sender.get("attendee_name", "Unknown"),
                text=message_text,
                account_user_id=account_info.get("user_id", ""),
                timestamp=payload.get("timestamp"),
            )
        except Exception as e:
            logger.error(f"Failed to parse webhook payload: {e}")
            return None

    def health_check(self) -> bool:
        """
        Verify API connectivity.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            accounts = self.get_accounts()
            logger.info(f"Unipile health check passed. {len(accounts)} account(s) connected.")
            return True
        except Exception as e:
            logger.error(f"Unipile health check failed: {e}")
            return False
