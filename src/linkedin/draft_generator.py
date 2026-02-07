"""
AI Draft Generator

Per spec Section 10.5 (Template & Text Variation):
- Each response category: 3-5 semantic variants minimum
- Small wording differences mandatory
- No verbatim template reuse

Per spec Section 10.8 (Risk Scoring):
- All drafts must have risk level (LOW/MEDIUM/HIGH)
- HIGH risk NEVER auto-send
"""

import os
import logging
import uuid
from typing import List
import requests
from pydantic import BaseModel

from .schemas import Draft, MessageIntent, RiskLevel
from .safety import calculate_delay
from .llm_utils import strip_llm_json

logger = logging.getLogger(__name__)


DRAFT_GENERATION_PROMPT = """You are an AI assistant that generates LinkedIn message replies.

Generate {num_variants} DIFFERENT reply variations for this LinkedIn message.

Intent: {intent}
Message: {message}
Context: {context}
Client tone: {tone}
Allowed CTAs: {ctas}
Forbidden: {forbidden}

Requirements:
1. Each variant must be SEMANTICALLY DIFFERENT (not just word swaps)
2. Vary sentence structure, opening, and approach
3. Keep responses professional and {tone}
4. Include ONE CTA from allowed list if appropriate
5. Avoid forbidden statements
6. Keep responses concise (2-3 paragraphs max)

For each variant, also assess:
- Risk level: LOW (safe, professional) / MEDIUM (needs review) / HIGH (risky, controversial)

Respond with JSON array:
[
  {{
    "text": "Reply text here...",
    "risk_level": "low",
    "risk_reasoning": "Why this risk level"
  }},
  ...
]"""


class DraftVariant(BaseModel):
    """Single draft variant from LLM."""
    text: str
    risk_level: str
    risk_reasoning: str


class DraftGenerator:
    """
    Generates AI reply drafts with multiple variants.

    Per spec Section 10.5: 3-5 variants with variation.
    Per spec Section 10.8: Risk scoring for all drafts.
    """

    def __init__(self, api_key: str = None):
        """Initialize draft generator."""
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not set")

        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4")

    def generate_drafts(
        self,
        thread_id: str,
        message_id: str,
        message_content: str,
        intent: MessageIntent,
        conversation_context: str = "",
        client_tone: str = "professional",
        allowed_ctas: List[str] = None,
        forbidden_statements: List[str] = None,
        num_variants: int = 3,
        min_delay: int = 120,
        max_delay: int = 1800
    ) -> List[Draft]:
        """
        Generate draft replies with variants.

        Args:
            thread_id: Thread ID
            message_id: Message ID being replied to
            message_content: Inbound message content
            intent: Classified intent
            conversation_context: Previous conversation
            client_tone: Tone guideline
            allowed_ctas: List of allowed CTAs
            forbidden_statements: Forbidden phrases
            num_variants: Number of variants (3-5)
            min_delay: Min delay seconds
            max_delay: Max delay seconds

        Returns:
            List of Draft objects
        """
        if num_variants < 3 or num_variants > 5:
            logger.warning(f"num_variants={num_variants} outside 3-5 range, clamping")
            num_variants = max(3, min(5, num_variants))

        prompt = DRAFT_GENERATION_PROMPT.format(
            num_variants=num_variants,
            intent=intent.value,
            message=message_content,
            context=conversation_context or "No previous context",
            tone=client_tone,
            ctas=", ".join(allowed_ctas or ["Book a call", "Visit our website"]),
            forbidden=", ".join(forbidden_statements or ["Guaranteed results"])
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
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "response_format": {"type": "json_object"}
                },
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            import json
            variants_data = json.loads(strip_llm_json(content))

            # Handle both array and object with "variants" key
            if isinstance(variants_data, dict) and "variants" in variants_data:
                variants_data = variants_data["variants"]

            drafts = []
            for i, variant_data in enumerate(variants_data[:num_variants], 1):
                variant = DraftVariant(**variant_data)

                # Map risk level string to enum
                risk_map = {
                    "low": RiskLevel.LOW,
                    "medium": RiskLevel.MEDIUM,
                    "high": RiskLevel.HIGH
                }
                risk_level = risk_map.get(variant.risk_level.lower(), RiskLevel.MEDIUM)

                # Calculate delay for this draft
                delay_calc = calculate_delay(
                    variant.text,
                    min_delay_seconds=min_delay,
                    max_delay_seconds=max_delay
                )

                draft = Draft(
                    id=f"draft_{uuid.uuid4().hex[:12]}",
                    thread_id=thread_id,
                    message_id=message_id,
                    content=variant.text,
                    variant_number=i,
                    intent_responded_to=intent,
                    confidence_score=0.8,  # Base confidence (could be from LLM)
                    risk_level=risk_level,
                    delay_seconds=delay_calc.delay_seconds,
                    template_variant_id=f"{intent.value}_v{i}"
                )

                drafts.append(draft)

            logger.info(
                f"Generated {len(drafts)} draft variants for thread {thread_id}",
                extra={
                    "thread_id": thread_id,
                    "intent": intent.value,
                    "num_drafts": len(drafts),
                    "risk_levels": [d.risk_level.value for d in drafts]
                }
            )

            return drafts

        except Exception as e:
            logger.error(f"Draft generation failed: {e}")
            raise
