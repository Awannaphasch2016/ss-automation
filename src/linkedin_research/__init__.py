"""
LinkedIn Research Bot - Automated Market Research via Conversations

This module provides:
- Research Planner: Converts topics into interview question flows
- Contact Selector: Identifies and ranks contacts for research
- Conversation Manager: Manages multi-turn interview conversations
- Insight Synthesizer: Aggregates and analyzes responses

Per spec at .claude/specs/linkedin-research-bot/

Usage:
    from src.linkedin_research import ResearchPlanner, ContactSelector
    from src.linkedin_research import ConversationManager, InsightSynthesizer

    # Create a research campaign
    planner = ResearchPlanner()
    result = planner.generate_question_flow("pain points for agency owners")

    # See linkedin_research.py CLI for full workflow
"""

from .schemas import (
    CampaignStatus,
    InterviewStatus,
    ExclusionReason,
    ResearchCampaign,
    QuestionFlow,
    QuestionItem,
    BranchingRule,
    TargetCriteria,
    InterviewSession,
    ConversationTurn,
    ResearchInsight,
    ThemeInsight,
    ContactExclusion,
)

from .models import (
    ResearchCampaignORM,
    InterviewSessionORM,
    ResearchInsightORM,
    ContactExclusionORM,
    DailyOutreachTrackingORM,
)

from .research_planner import ResearchPlanner
from .contact_selector import ContactSelector, Contact, RankedContact
from .conversation_manager import ConversationManager, ResponseType
from .insight_synthesizer import InsightSynthesizer

__all__ = [
    # Enums
    "CampaignStatus",
    "InterviewStatus",
    "ExclusionReason",
    "ResponseType",
    # Pydantic schemas
    "ResearchCampaign",
    "QuestionFlow",
    "QuestionItem",
    "BranchingRule",
    "TargetCriteria",
    "InterviewSession",
    "ConversationTurn",
    "ResearchInsight",
    "ThemeInsight",
    "ContactExclusion",
    # ORM models
    "ResearchCampaignORM",
    "InterviewSessionORM",
    "ResearchInsightORM",
    "ContactExclusionORM",
    "DailyOutreachTrackingORM",
    # Components
    "ResearchPlanner",
    "ContactSelector",
    "Contact",
    "RankedContact",
    "ConversationManager",
    "InsightSynthesizer",
]
