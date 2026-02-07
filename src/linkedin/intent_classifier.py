"""
Intent Classification Engine

Per spec Section 10.7 (Intent Boundaries):
Only 4 allowed intents - unknown/ambiguous MUST escalate to human.

Allowed intents:
- interested_open: Ready to engage, propose next step
- interested_busy: Interested but needs time, soft follow-up
- clarification: Asking for more info, provide explanation
- not_interested: Polite close, no follow-up

Unknown/ambiguous intent → MUST stop automation and escalate.
"""

import os
import logging
from typing import Optional
import requests
from pydantic import BaseModel, Field

from .schemas import MessageIntent
from .llm_utils import strip_llm_json

logger = logging.getLogger(__name__)


class IntentClassification(BaseModel):
    """Result of intent classification."""
    intent: MessageIntent = Field(..., description="Classified intent")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Classification confidence")
    reasoning: str = Field(..., description="Why this intent was chosen")
    should_escalate: bool = Field(default=False, description="Whether to escalate to human")


INTENT_CLASSIFICATION_PROMPT = """You are an intent classifier for LinkedIn message responses.

Classify the following LinkedIn message into ONE of these intents:

1. **interested_open**: Lead is interested and ready to engage
   - Signals: "Yes, let's talk", "I'm interested", "Tell me more", "When can we meet?"

2. **interested_busy**: Lead is interested but busy/needs time
   - Signals: "Interesting but busy now", "Circle back in a month", "Not right now but later"

3. **clarification**: Lead is asking for more information
   - Signals: "What does this involve?", "How does it work?", "Can you explain?"

4. **not_interested**: Lead is not interested
   - Signals: "No thanks", "Not interested", "Please remove me", "Not a fit"

5. **unknown**: Intent is unclear or ambiguous
   - Use this if the message doesn't clearly fit the above categories
   - Examples: Vague responses, off-topic messages, unclear questions

CRITICAL: If you classify as "unknown", the automation will STOP and escalate to human review.

Message to classify:
{message}

Previous conversation context:
{context}

Respond with JSON only:
{{
  "intent": "interested_open" | "interested_busy" | "clarification" | "not_interested" | "unknown",
  "confidence": 0.0-1.0,
  "reasoning": "Brief explanation of why you chose this intent"
}}"""


class IntentClassifier:
    """
    Classifies LinkedIn message intent using Claude API.

    Per spec Section 10.7: Only 4 allowed intents, unknown → escalate.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize intent classifier.

        Args:
            api_key: OpenRouter API key (uses env var if not provided)
        """
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not set")

        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4")

    def classify(
        self,
        message_content: str,
        conversation_context: str = ""
    ) -> IntentClassification:
        """
        Classify message intent.

        Args:
            message_content: The message to classify
            conversation_context: Previous conversation for context

        Returns:
            IntentClassification with intent and confidence

        Raises:
            requests.HTTPError: If API call fails
        """
        prompt = INTENT_CLASSIFICATION_PROMPT.format(
            message=message_content,
            context=conversation_context or "No previous context"
        )

        try:
            response = requests.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.3,  # Lower temp for more consistent classification
                    "response_format": {"type": "json_object"}
                },
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            # Parse JSON response
            import json
            result = json.loads(strip_llm_json(content))

            intent_str = result["intent"]
            confidence = float(result["confidence"])
            reasoning = result["reasoning"]

            # Map string to enum
            intent = MessageIntent(intent_str)

            # Determine if should escalate
            should_escalate = intent == MessageIntent.UNKNOWN or confidence < 0.6

            classification = IntentClassification(
                intent=intent,
                confidence=confidence,
                reasoning=reasoning,
                should_escalate=should_escalate
            )

            logger.info(
                f"Classified intent: {intent.value} (confidence={confidence:.2f})",
                extra={
                    "intent": intent.value,
                    "confidence": confidence,
                    "should_escalate": should_escalate,
                    "reasoning": reasoning
                }
            )

            if should_escalate:
                logger.warning(
                    f"Intent classification triggered escalation: {reasoning}",
                    extra={"intent": intent.value, "confidence": confidence}
                )

            return classification

        except requests.HTTPError as e:
            logger.error(f"Intent classification API error: {e}")
            # Default to UNKNOWN on error (safe default - escalates to human)
            return IntentClassification(
                intent=MessageIntent.UNKNOWN,
                confidence=0.0,
                reasoning=f"API error: {str(e)}",
                should_escalate=True
            )
