"""
LinkedIn Research Bot - Database Models (SQLAlchemy ORM)

Per spec at .claude/specs/linkedin-research-bot/:
- ResearchCampaignORM: Campaign with question flow
- InterviewSessionORM: Individual interview tracking
- ResearchInsightORM: Aggregated insights
- ContactExclusionORM: Exclusion list

Uses same database infrastructure as main LinkedIn bot (src/linkedin/models.py).
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Boolean,
    Float,
    Text,
    JSON,
    Enum as SQLEnum,
    ForeignKey,
    Index,
)

# Import Base from existing models to share the same database
from src.linkedin.models import Base

from .schemas import CampaignStatus, InterviewStatus, ExclusionReason


# ===============================================================================
# Research Campaign ORM
# ===============================================================================


class ResearchCampaignORM(Base):
    """
    Research campaign (ORM model).

    Per spec Section: Data Storage > research_campaigns
    """
    __tablename__ = "research_campaigns"

    id = Column(String, primary_key=True)
    client_id = Column(String, nullable=False, index=True)

    # Research definition
    topic = Column(Text, nullable=False)
    question_flow = Column(JSON, nullable=False)  # QuestionFlow as JSON
    target_criteria = Column(JSON, nullable=True)  # TargetCriteria as JSON

    # Campaign settings
    target_interviews = Column(Integer, default=10)
    max_outreach = Column(Integer, default=30)
    daily_outreach_limit = Column(Integer, default=10)
    min_response_wait_hours = Column(Integer, default=24)

    # Status
    status = Column(SQLEnum(CampaignStatus), default=CampaignStatus.DRAFT, index=True)

    # Progress metrics
    contacts_queued = Column(Integer, default=0)
    outreach_sent = Column(Integer, default=0)
    responses_received = Column(Integer, default=0)
    interviews_completed = Column(Integer, default=0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Composite index for listing active campaigns by client
    __table_args__ = (
        Index('ix_research_campaigns_client_status', 'client_id', 'status'),
    )


# ===============================================================================
# Interview Session ORM
# ===============================================================================


class InterviewSessionORM(Base):
    """
    Individual interview session (ORM model).

    Per spec Section: Data Storage > interview_sessions
    """
    __tablename__ = "interview_sessions"

    id = Column(String, primary_key=True)
    campaign_id = Column(String, ForeignKey('research_campaigns.id'), nullable=False, index=True)
    contact_id = Column(String, nullable=False, index=True)
    thread_id = Column(String, nullable=True, index=True)

    # Contact info (snapshot)
    contact_name = Column(String, nullable=False)
    contact_linkedin_url = Column(String, nullable=False, index=True)
    contact_job_title = Column(String, nullable=True)
    contact_company = Column(String, nullable=True)
    relevance_score = Column(Float, default=0.0)

    # Conversation state
    status = Column(SQLEnum(InterviewStatus), default=InterviewStatus.PENDING, index=True)
    current_question_index = Column(Integer, default=-1)
    conversation_history = Column(JSON, default=list)  # List[ConversationTurn] as JSON

    # Extracted insights
    extracted_insights = Column(JSON, default=dict)
    key_quotes = Column(JSON, default=list)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    outreach_sent_at = Column(DateTime, nullable=True)
    last_message_at = Column(DateTime, nullable=True, index=True)
    completed_at = Column(DateTime, nullable=True)

    # Follow-up tracking
    follow_up_count = Column(Integer, default=0)
    next_follow_up_at = Column(DateTime, nullable=True, index=True)

    # Composite indexes for common queries
    __table_args__ = (
        Index('ix_interview_sessions_campaign_status', 'campaign_id', 'status'),
        Index('ix_interview_sessions_followup', 'status', 'next_follow_up_at'),
    )


# ===============================================================================
# Research Insight ORM
# ===============================================================================


class ResearchInsightORM(Base):
    """
    Aggregated research insights (ORM model).

    Per spec Section: Data Storage > research_insights
    """
    __tablename__ = "research_insights"

    id = Column(String, primary_key=True)
    campaign_id = Column(String, ForeignKey('research_campaigns.id'), nullable=False, index=True)

    # Summary statistics
    interviews_analyzed = Column(Integer, default=0)

    # Extracted themes (stored as JSON)
    themes = Column(JSON, default=list)  # List[ThemeInsight]
    pain_points = Column(JSON, default=list)
    opportunities = Column(JSON, default=list)

    # Notable quotes
    top_quotes = Column(JSON, default=list)

    # Recommendations
    target_segments = Column(JSON, default=list)
    recommendations = Column(JSON, default=list)

    # Summary
    executive_summary = Column(Text, default="")

    # Metadata
    generated_at = Column(DateTime, default=datetime.utcnow, index=True)


# ===============================================================================
# Contact Exclusion ORM
# ===============================================================================


class ContactExclusionORM(Base):
    """
    Contact exclusion list (ORM model).

    Per spec constraints: Exclude existing clients, recently contacted, opted-out.
    """
    __tablename__ = "contact_exclusions"

    id = Column(String, primary_key=True)
    contact_linkedin_url = Column(String, nullable=False, index=True)

    reason = Column(SQLEnum(ExclusionReason), nullable=False)
    campaign_id = Column(String, nullable=True)  # Campaign that caused exclusion (if any)

    # Expiration for temporary exclusions
    expires_at = Column(DateTime, nullable=True, index=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)

    # Index for checking if contact is excluded
    __table_args__ = (
        Index('ix_contact_exclusions_url_expires', 'contact_linkedin_url', 'expires_at'),
    )


# ===============================================================================
# Daily Outreach Tracking
# ===============================================================================


class DailyOutreachTrackingORM(Base):
    """
    Track daily outreach counts for rate limiting.

    Per spec constraints: No more than X messages/day.
    """
    __tablename__ = "daily_outreach_tracking"

    id = Column(String, primary_key=True)
    client_id = Column(String, nullable=False)
    campaign_id = Column(String, nullable=True)  # Optional - can track per campaign

    # Date tracking (YYYY-MM-DD format for easy grouping)
    date = Column(String, nullable=False)  # e.g., "2026-01-21"

    # Counts
    outreach_count = Column(Integer, default=0)

    # Composite unique constraint
    __table_args__ = (
        Index('ix_daily_outreach_client_date', 'client_id', 'date', unique=True),
    )
