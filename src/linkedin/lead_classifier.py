"""
Lead Classification Engine

Per spec Module B: Classify leads from conversation data.

Classifications:
- Hot: Ready to book, high priority
- Warm: Interested, needs nurturing
- Cold: Not interested currently
- Info-seeker: Just researching
- Competitor: Competitor or recruiter
"""

import os
import logging
from typing import List, Optional
import requests
from pydantic import BaseModel, Field

from .schemas import LeadStatus
from .llm_utils import strip_llm_json

logger = logging.getLogger(__name__)


class LeadClassification(BaseModel):
    """Result of lead classification."""
    status: LeadStatus = Field(..., description="Lead classification")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Classification confidence")
    pain_points: List[str] = Field(default_factory=list, description="Identified pain points")
    interest_level: str = Field(..., description="Interest level assessment")
    next_action: str = Field(..., description="Recommended next action")
    reasoning: str = Field(..., description="Classification reasoning")


LEAD_CLASSIFICATION_PROMPT = """You are a lead qualification specialist.

Classify this LinkedIn conversation into ONE lead category:

1. **hot**: Ready to book a call, high intent, wants to move forward
   - Signals: "Let's schedule a call", "When can we talk?", "I want to sign up"

2. **warm**: Interested but needs more nurturing, timeline unclear
   - Signals: "Sounds interesting", "Tell me more", "Maybe in a few months"

3. **cold**: Not interested right now, may revisit later
   - Signals: "Not right now", "Too busy", "Not a priority"

4. **info_seeker**: Just gathering information, not ready to buy
   - Signals: "Just researching", "Learning about options", "Comparing solutions"

5. **competitor**: Likely a competitor, recruiter, or not a real lead
   - Signals: "We offer similar services", "Are you hiring?", suspicious questions

Conversation:
{conversation}

Lead info:
- Name: {name}
- Company: {company}
- Job title: {job_title}

Extract:
- Pain points mentioned
- Interest level (high/medium/low)
- Recommended next action

Respond with JSON:
{{
  "status": "hot" | "warm" | "cold" | "info_seeker" | "competitor",
  "confidence": 0.0-1.0,
  "pain_points": ["pain point 1", "pain point 2"],
  "interest_level": "high/medium/low",
  "next_action": "What to do next",
  "reasoning": "Why you chose this classification"
}}"""


class LeadClassifier:
    """
    Classifies leads based on conversation data.

    Per spec Module B: Hot/Warm/Cold/Info-seeker/Competitor.
    """

    def __init__(self, api_key: Optional[str] = None):
        """Initialize lead classifier."""
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not set")

        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4")

    def classify(
        self,
        conversation: str,
        lead_name: Optional[str] = None,
        company: Optional[str] = None,
        job_title: Optional[str] = None
    ) -> LeadClassification:
        """
        Classify lead from conversation.

        Args:
            conversation: Full conversation history
            lead_name: Lead's name
            company: Lead's company
            job_title: Lead's job title

        Returns:
            LeadClassification
        """
        prompt = LEAD_CLASSIFICATION_PROMPT.format(
            conversation=conversation,
            name=lead_name or "Unknown",
            company=company or "Unknown",
            job_title=job_title or "Unknown"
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
                    "temperature": 0.3,
                    "response_format": {"type": "json_object"}
                },
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            import json
            result = json.loads(strip_llm_json(content))

            # Map string to enum
            status = LeadStatus(result["status"])

            classification = LeadClassification(
                status=status,
                confidence=float(result["confidence"]),
                pain_points=result.get("pain_points", []),
                interest_level=result["interest_level"],
                next_action=result["next_action"],
                reasoning=result["reasoning"]
            )

            logger.info(
                f"Classified lead: {status.value} (confidence={classification.confidence:.2f})",
                extra={
                    "status": status.value,
                    "confidence": classification.confidence,
                    "pain_points": classification.pain_points,
                    "interest_level": classification.interest_level
                }
            )

            return classification

        except Exception as e:
            logger.error(f"Lead classification failed: {e}")
            raise
