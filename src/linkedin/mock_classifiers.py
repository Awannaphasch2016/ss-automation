"""
Mock LLM Classifiers for Testing Without API Credits

These mock implementations return realistic test data without calling OpenRouter API.
Use for testing the complete flow when API credits are unavailable.

Usage:
    # Instead of:
    from src.linkedin.intent_classifier import IntentClassifier

    # Use:
    from src.linkedin.mock_classifiers import MockIntentClassifier as IntentClassifier
"""

import logging
from typing import List
import random

from .schemas import (
    MessageIntent,
    RiskLevel,
    LeadStatus,
    Draft
)
from .intent_classifier import IntentClassification
from .draft_generator import DraftVariant
from .lead_classifier import LeadClassification
from .safety import calculate_delay

logger = logging.getLogger(__name__)


class MockIntentClassifier:
    """
    Mock Intent Classifier - returns deterministic results based on keywords.

    No API calls, no costs, instant response.
    """

    def __init__(self, api_key: str = None):
        """Initialize mock classifier (no API key needed)."""
        logger.info("MockIntentClassifier initialized (no API calls)")

    def classify(
        self,
        message_content: str,
        conversation_context: str = ""
    ) -> IntentClassification:
        """
        Mock classify - uses keyword matching instead of LLM.

        Returns realistic IntentClassification based on message keywords.
        """
        message_lower = message_content.lower()

        # Keyword-based classification (order matters - check negatives first)
        if any(phrase in message_lower for phrase in ["not interested", "no thanks", "remove me", "unsubscribe"]):
            intent = MessageIntent.NOT_INTERESTED
            confidence = 0.92
            reasoning = "Message clearly expresses lack of interest"

        elif any(word in message_lower for word in ["busy", "later", "next month", "not now", "reach out"]):
            intent = MessageIntent.INTERESTED_BUSY
            confidence = 0.78
            reasoning = "Message shows interest but indicates timing constraints"

        elif any(word in message_lower for word in ["pricing", "how much", "cost", "what does", "can you explain", "?"]):
            intent = MessageIntent.CLARIFICATION
            confidence = 0.82
            reasoning = "Message is asking for more information or clarification"

        elif any(word in message_lower for word in ["schedule", "call", "meet", "let's talk", "interested", "yes"]):
            intent = MessageIntent.INTERESTED_OPEN
            confidence = 0.85
            reasoning = "Message expresses clear interest and readiness to engage"

        else:
            intent = MessageIntent.UNKNOWN
            confidence = 0.45
            reasoning = "Message intent is unclear or ambiguous"

        logger.info(
            f"MockIntentClassifier: {intent.value} (confidence={confidence:.2f})",
            extra={"intent": intent.value, "confidence": confidence, "mock": True}
        )

        return IntentClassification(
            intent=intent,
            confidence=confidence,
            reasoning=reasoning,
            should_escalate=(intent == MessageIntent.UNKNOWN or confidence < 0.6)
        )


class MockDraftGenerator:
    """
    Mock Draft Generator - returns pre-written variants.

    No API calls, no costs, instant response.
    """

    def __init__(self, api_key: str = None):
        """Initialize mock generator (no API key needed)."""
        logger.info("MockDraftGenerator initialized (no API calls)")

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
        Mock generate_drafts - returns pre-written variants based on intent.

        Returns realistic drafts with risk levels and delays.
        """
        logger.info(
            f"MockDraftGenerator: Generating {num_variants} drafts for intent={intent.value}",
            extra={"intent": intent.value, "num_variants": num_variants, "mock": True}
        )

        # Template responses based on intent
        templates = {
            MessageIntent.INTERESTED_OPEN: [
                "Hi! Thanks for reaching out. I'd be happy to discuss how we can help. When works best for you this week for a quick call?",
                "Great to hear from you! Let me share some relevant case studies. Are you available for a call on Tuesday or Wednesday?",
                "Thanks for your interest! I'd love to learn more about your specific needs. Could we schedule 15 minutes to chat?"
            ],
            MessageIntent.INTERESTED_BUSY: [
                "No problem at all! I'll reach out next month. In the meantime, here's some info you might find helpful.",
                "Totally understand - timing is everything. I've set a reminder to follow up in a few weeks. Sound good?",
                "Thanks for letting me know. I'll circle back when the timing is better. Feel free to reach out if anything changes!"
            ],
            MessageIntent.CLARIFICATION: [
                f"Great question! {message_content.split('?')[0] if '?' in message_content else 'Let me explain'}. Would you like to schedule a call to discuss in detail?",
                "Happy to clarify! Here's what you need to know... Does that help, or would you like to jump on a quick call?",
                "Thanks for asking! The short answer is... Let me know if you'd like more detail."
            ],
            MessageIntent.NOT_INTERESTED: [
                "No worries at all! Thanks for letting me know. Feel free to reach out if anything changes in the future.",
                "I appreciate you letting me know. All the best with your current initiatives!",
                "Understood! Thanks for your time, and wishing you success with your projects."
            ],
            MessageIntent.UNKNOWN: [
                "Thanks for your message! I want to make sure I understand correctly - could you clarify what you're looking for?",
                "I appreciate you reaching out! Just to make sure I can help properly, could you share a bit more detail?",
                "Thanks! I want to give you the most helpful response - could you elaborate a bit?"
            ]
        }

        # Get templates for this intent
        draft_texts = templates.get(intent, templates[MessageIntent.UNKNOWN])[:num_variants]

        # Generate drafts with varying risk levels
        drafts = []
        for i, text in enumerate(draft_texts):
            # Vary risk levels
            risk_level = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.LOW][i % 3]

            # Calculate delay (simulates human response time)
            delay_calc = calculate_delay(text)

            draft = Draft(
                id=f"draft_mock_{thread_id}_{i}",
                thread_id=thread_id,
                message_id=message_id,
                content=text,
                variant_number=i + 1,
                intent_responded_to=intent,
                confidence_score=0.80 + (i * 0.05),  # Vary confidence slightly
                risk_level=risk_level,
                delay_seconds=delay_calc.delay_seconds,
                template_variant_id=f"mock_template_{intent.value}_v{i+1}"
            )
            drafts.append(draft)

        logger.info(f"MockDraftGenerator: Generated {len(drafts)} drafts")
        return drafts


class MockLeadClassifier:
    """
    Mock Lead Classifier - returns classification based on keywords.

    No API calls, no costs, instant response.
    """

    def __init__(self, api_key: str = None):
        """Initialize mock classifier (no API key needed)."""
        logger.info("MockLeadClassifier initialized (no API calls)")

    def classify(
        self,
        conversation: str,
        lead_name: str = None,
        company: str = None,
        job_title: str = None
    ) -> LeadClassification:
        """
        Mock classify - uses keyword matching instead of LLM.

        Returns realistic LeadClassification based on conversation keywords.
        """
        conv_lower = conversation.lower()

        # Keyword-based classification
        if any(word in conv_lower for word in ["pricing", "timeline", "when can we start", "budget", "contract"]):
            status = LeadStatus.HOT
            interest_level = "high"
            pain_points = ["Ready to move forward", "Has budget allocated", "Timeline established"]
            next_action = "Schedule contract review call"
            confidence = 0.87
            reasoning = "Lead is discussing pricing and timeline - strong buying signals"

        elif any(word in conv_lower for word in ["interested", "case studies", "more info", "tell me more"]):
            status = LeadStatus.WARM
            interest_level = "medium"
            pain_points = ["Researching solutions", "Comparing options", "Building business case"]
            next_action = "Share case studies and schedule discovery call"
            confidence = 0.75
            reasoning = "Lead is engaged and researching but not ready to commit yet"

        elif any(word in conv_lower for word in ["maybe later", "not sure", "thinking about", "just browsing"]):
            status = LeadStatus.COLD
            interest_level = "low"
            pain_points = ["No immediate need", "Exploring options", "No urgency"]
            next_action = "Add to nurture campaign, follow up in 3 months"
            confidence = 0.68
            reasoning = "Lead shows minimal engagement, long sales cycle expected"

        elif any(word in conv_lower for word in ["how does it work", "what is", "can you explain", "information"]):
            status = LeadStatus.INFO_SEEKER
            interest_level = "low"
            pain_points = ["Learning about solution category", "Early research phase"]
            next_action = "Provide educational content, qualify further"
            confidence = 0.72
            reasoning = "Lead is in information gathering phase, not evaluating solutions yet"

        else:
            status = LeadStatus.WARM  # Default to warm
            interest_level = "medium"
            pain_points = ["Needs further qualification"]
            next_action = "Continue conversation to assess fit"
            confidence = 0.60
            reasoning = "Insufficient data for confident classification"

        logger.info(
            f"MockLeadClassifier: {status.value} (interest={interest_level}, confidence={confidence:.2f})",
            extra={"status": status.value, "interest_level": interest_level, "mock": True}
        )

        return LeadClassification(
            status=status,
            confidence=confidence,
            pain_points=pain_points,
            interest_level=interest_level,
            next_action=next_action,
            reasoning=reasoning
        )
