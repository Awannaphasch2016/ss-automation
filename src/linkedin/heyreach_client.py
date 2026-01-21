"""
HeyReach API Client

Handles all communication with HeyReach API for LinkedIn messaging.
Reference: https://help.heyreach.io/en/collections/10421873-integrations-api

HeyReach is an alternative to Unipile for LinkedIn automation.
It provides campaign management, lead handling, and conversation access.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import HEYREACH_API_KEY, HEYREACH_API_URL

logger = logging.getLogger(__name__)


@dataclass
class HeyReachMessage:
    """Represents an incoming LinkedIn message from HeyReach."""
    message_id: str
    conversation_id: str
    sender_id: str
    sender_name: str
    text: str
    linkedin_account_id: str  # The connected LinkedIn sender account
    campaign_id: Optional[str] = None
    timestamp: Optional[str] = None

    @property
    def is_from_self(self) -> bool:
        """Check if message was sent by the connected account (not incoming)."""
        return self.sender_id == self.linkedin_account_id


@dataclass
class ConversationHistory:
    """Conversation history for LLM context."""
    messages: list[dict]  # List of {role: 'user'|'assistant', content: str}


class HeyReachClient:
    """
    Client for HeyReach LinkedIn Messaging API.

    Usage:
        client = HeyReachClient()

        # Verify API connectivity
        if client.health_check():
            # Get conversations with new messages
            conversations = client.get_conversations(has_unread=True)

            for conv in conversations:
                # Get conversation history for context
                history = client.get_conversation_history(conv['id'])

                # Send a response
                client.send_message(conv['id'], "Thanks for reaching out!")
    """

    def __init__(self, api_key: str = None, api_url: str = None):
        self.api_key = api_key or HEYREACH_API_KEY
        self.api_url = api_url or HEYREACH_API_URL

        if not self.api_key:
            raise ValueError(
                "HEYREACH_API_KEY is required. "
                "Get it from: HeyReach Dashboard > Integrations > n8n > Generate API Key"
            )

    @property
    def _headers(self) -> dict:
        return {
            "X-API-Key": self.api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def get_linkedin_accounts(self) -> list[dict]:
        """
        Get all connected LinkedIn sender accounts.

        Returns:
            List of LinkedIn account objects with id, name, status
        """
        # HeyReach API uses POST for GetAll endpoints
        response = requests.post(
            f"{self.api_url}/li_account/GetAll",
            headers=self._headers,
            json={},  # Empty body for listing all
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_campaigns(self, status: str = None) -> list[dict]:
        """
        Get all campaigns.

        Args:
            status: Filter by status (ACTIVE, PAUSED, etc.)

        Returns:
            List of campaign objects
        """
        # HeyReach API uses POST for GetAll endpoints
        body = {}
        if status:
            body["status"] = status

        response = requests.post(
            f"{self.api_url}/campaign/GetAll",
            headers=self._headers,
            json=body,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_conversations(
        self,
        linkedin_account_id: str = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """
        Get conversations from HeyReach inbox.

        Args:
            linkedin_account_id: Filter by specific LinkedIn sender account
            limit: Max conversations to return
            offset: Pagination offset

        Returns:
            List of conversation objects
        """
        # HeyReach API uses POST for Get endpoints
        body = {
            "limit": limit,
            "offset": offset,
        }
        if linkedin_account_id:
            body["linkedInAccountId"] = linkedin_account_id

        response = requests.post(
            f"{self.api_url}/inbox/GetConversations",
            headers=self._headers,
            json=body,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_conversation_messages(
        self,
        conversation_id: str,
        limit: int = 20,
    ) -> list[dict]:
        """
        Get messages from a specific conversation.

        Args:
            conversation_id: The conversation ID
            limit: Max messages to return

        Returns:
            List of message objects (newest first typically)
        """
        # HeyReach API uses POST for Get endpoints
        body = {
            "conversationId": conversation_id,
            "limit": limit,
        }

        response = requests.post(
            f"{self.api_url}/inbox/GetMessages",
            headers=self._headers,
            json=body,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def get_conversation_history(
        self,
        conversation_id: str,
        linkedin_account_id: str,
        limit: int = 10,
    ) -> ConversationHistory:
        """
        Get conversation history formatted for LLM context.

        Args:
            conversation_id: The conversation ID
            linkedin_account_id: The connected account's ID (to determine role)
            limit: Max messages to include

        Returns:
            ConversationHistory with messages formatted as user/assistant roles
        """
        raw_messages = self.get_conversation_messages(conversation_id, limit=limit)

        # Convert to LLM format (oldest first for context)
        messages = []
        for msg in reversed(raw_messages):
            sender_id = msg.get("senderId", "")
            text = msg.get("text", "") or msg.get("content", "")

            if not text:
                continue

            # Determine role based on sender
            if sender_id == linkedin_account_id:
                role = "assistant"  # Message from our connected account
            else:
                role = "user"  # Message from the other person

            messages.append({"role": role, "content": text})

        return ConversationHistory(messages=messages)

    def send_message(
        self,
        conversation_id: str,
        text: str,
        linkedin_account_id: str = None,
    ) -> dict:
        """
        Send a message in a conversation.

        Args:
            conversation_id: The conversation ID
            text: Message content to send
            linkedin_account_id: LinkedIn sender account ID (optional)

        Returns:
            Response from API with message details
        """
        logger.info(f"Sending message to conversation {conversation_id}: {text[:50]}...")

        payload = {
            "conversationId": conversation_id,
            "text": text,
        }
        if linkedin_account_id:
            payload["linkedInAccountId"] = linkedin_account_id

        response = requests.post(
            f"{self.api_url}/inbox/SendMessage",
            headers=self._headers,
            json=payload,
            timeout=30,
        )
        response.raise_for_status()

        result = response.json()
        logger.info(f"Message sent successfully to conversation {conversation_id}")
        return result

    def parse_webhook_message(self, payload: dict) -> Optional[HeyReachMessage]:
        """
        Parse incoming webhook payload into HeyReachMessage.

        HeyReach webhook payload structure (varies by event type):
        - event: "message_received", "reply_received", etc.
        - data: Contains message details

        Args:
            payload: Raw webhook payload from HeyReach

        Returns:
            HeyReachMessage if valid message event, None otherwise
        """
        try:
            event_type = payload.get("event", "")
            data = payload.get("data", {})

            # Handle different event types
            if event_type not in ("message_received", "reply_received", "new_message"):
                logger.debug(f"Ignoring event type: {event_type}")
                return None

            # Extract message data
            message = data.get("message", data)
            conversation = data.get("conversation", {})
            sender = data.get("sender", data.get("lead", {}))
            account = data.get("linkedInAccount", data.get("sender_account", {}))

            return HeyReachMessage(
                message_id=message.get("id", message.get("messageId", "")),
                conversation_id=conversation.get("id", message.get("conversationId", "")),
                sender_id=sender.get("id", sender.get("profileId", "")),
                sender_name=sender.get("name", sender.get("fullName", "Unknown")),
                text=message.get("text", message.get("content", "")),
                linkedin_account_id=account.get("id", account.get("linkedInAccountId", "")),
                campaign_id=data.get("campaignId"),
                timestamp=message.get("timestamp", message.get("createdAt")),
            )
        except Exception as e:
            logger.error(f"Failed to parse HeyReach webhook payload: {e}")
            return None

    def health_check(self) -> bool:
        """
        Verify API connectivity by fetching LinkedIn accounts.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            accounts = self.get_linkedin_accounts()
            logger.info(f"HeyReach health check passed. {len(accounts)} LinkedIn account(s) connected.")
            return True
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                logger.error("HeyReach health check failed: Invalid API key")
            else:
                logger.error(f"HeyReach health check failed: HTTP {e.response.status_code}")
            return False
        except Exception as e:
            logger.error(f"HeyReach health check failed: {e}")
            return False

    def get_unread_conversations(self, linkedin_account_id: str = None) -> list[dict]:
        """
        Get conversations with unread messages (convenience method).

        This fetches recent conversations and filters for those with
        messages from leads (not from our account).

        Args:
            linkedin_account_id: Filter by specific sender account

        Returns:
            List of conversations that may need responses
        """
        conversations = self.get_conversations(
            linkedin_account_id=linkedin_account_id,
            limit=50,
        )

        # Filter for conversations with recent inbound messages
        # (HeyReach API may not have a direct "unread" filter)
        unread = []
        for conv in conversations:
            # Check if last message is from lead (not from us)
            last_message = conv.get("lastMessage", {})
            if last_message.get("direction") == "inbound":
                unread.append(conv)

        return unread
