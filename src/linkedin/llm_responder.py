"""
LLM-Based Response Generator

Uses OpenRouter API to generate contextual responses to LinkedIn messages.
Supports multiple models including Claude, GPT-4, etc.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    LINKEDIN_SYSTEM_PROMPT,
)
from src.linkedin.unipile_client import ChatHistory

logger = logging.getLogger(__name__)


@dataclass
class GeneratedResponse:
    """Result of LLM response generation."""
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    stop_reason: str


class LLMResponder:
    """
    Generate contextual responses to LinkedIn messages using OpenRouter.

    OpenRouter provides access to multiple LLMs (Claude, GPT-4, etc.) via a single API.
    Reference: https://openrouter.ai/docs

    Usage:
        responder = LLMResponder()

        # Generate response with conversation context
        response = responder.generate_response(
            incoming_message="Hi, I saw your profile and wanted to connect.",
            sender_name="John Doe",
            chat_history=history,  # Optional: previous messages
        )

        print(response.text)
    """

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 500  # Keep responses concise

    def __init__(
        self,
        api_key: str = None,
        system_prompt: str = None,
        model: str = None,
    ):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.system_prompt = system_prompt or LINKEDIN_SYSTEM_PROMPT
        self.model = model or OPENROUTER_MODEL

        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required. "
                "Set it in environment or pass to constructor."
            )

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ss-automation",  # Optional for OpenRouter
            "X-Title": "LinkedIn Auto-Responder",  # Optional for OpenRouter
        }

    def generate_response(
        self,
        incoming_message: str,
        sender_name: str = "the contact",
        chat_history: Optional[ChatHistory] = None,
        additional_context: Optional[str] = None,
    ) -> GeneratedResponse:
        """
        Generate a response to an incoming LinkedIn message.

        Args:
            incoming_message: The message to respond to
            sender_name: Name of the person who sent the message
            chat_history: Previous messages in the conversation
            additional_context: Extra context to include in prompt

        Returns:
            GeneratedResponse with the generated text and metadata
        """
        # Build message list for OpenRouter (OpenAI-compatible format)
        messages = []

        # Add system prompt
        system = self._build_system_prompt(
            sender_name=sender_name,
            additional_context=additional_context,
        )
        messages.append({"role": "system", "content": system})

        # Add conversation history if available
        if chat_history and chat_history.messages:
            messages.extend(chat_history.messages)

        # Add the current message (if not already in history)
        if not chat_history or not chat_history.messages or chat_history.messages[-1].get("content") != incoming_message:
            messages.append({
                "role": "user",
                "content": incoming_message,
            })

        logger.info(
            f"Generating response for message from {sender_name}: "
            f"{incoming_message[:50]}..."
        )

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.model,
                    "max_tokens": self.MAX_TOKENS,
                    "messages": messages,
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            # Extract response
            choice = data.get("choices", [{}])[0]
            generated_text = choice.get("message", {}).get("content", "")
            usage = data.get("usage", {})

            result = GeneratedResponse(
                text=generated_text,
                model=data.get("model", self.model),
                input_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("completion_tokens", 0),
                stop_reason=choice.get("finish_reason", "unknown"),
            )

            logger.info(
                f"Generated response ({result.output_tokens} tokens): "
                f"{result.text[:50]}..."
            )

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"LLM API request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"LLM response generation failed: {e}")
            raise

    def _build_system_prompt(
        self,
        sender_name: str,
        additional_context: Optional[str] = None,
    ) -> str:
        """Build the system prompt with context."""
        parts = [self.system_prompt]

        parts.append(f"\nYou are responding to a message from {sender_name} on LinkedIn.")

        if additional_context:
            parts.append(f"\nAdditional context: {additional_context}")

        parts.append("\nIMPORTANT guidelines:")
        parts.append("- Be conversational and natural, not robotic")
        parts.append("- Match the tone of the conversation")
        parts.append("- Keep responses concise (1-3 short paragraphs)")
        parts.append("- Don't use excessive exclamation marks or emojis")
        parts.append("- Don't mention that you're an AI unless directly asked")
        parts.append("- If asked about scheduling or specific requests, be helpful but suggest continuing the conversation")

        return "\n".join(parts)

    def validate_response(self, response: str) -> tuple[bool, str]:
        """
        Validate generated response before sending.

        Args:
            response: The generated response text

        Returns:
            Tuple of (is_valid, reason)
        """
        # Check for empty response
        if not response or not response.strip():
            return False, "Response is empty"

        # Check for very short response
        if len(response.strip()) < 10:
            return False, "Response is too short"

        # Check for very long response
        if len(response) > 2000:
            return False, "Response is too long (>2000 chars)"

        # Check for potential issues
        lower_response = response.lower()

        # Flag if response mentions being an AI (might want to review)
        if "i am an ai" in lower_response or "i'm an ai" in lower_response:
            return False, "Response reveals AI nature"

        # Flag overly salesy language
        salesy_phrases = [
            "limited time offer",
            "act now",
            "don't miss out",
            "exclusive deal",
            "buy now",
        ]
        for phrase in salesy_phrases:
            if phrase in lower_response:
                return False, f"Response contains salesy language: '{phrase}'"

        return True, "Valid"

    def health_check(self) -> bool:
        """
        Verify LLM API connectivity.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.model,
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "Hi"}],
                },
                timeout=30,
            )
            response.raise_for_status()
            logger.info(f"LLM health check passed (model: {self.model})")
            return True
        except Exception as e:
            logger.error(f"LLM health check failed: {e}")
            return False
