"""
LinkedIn Research Bot - Core Data Models (Pydantic)

Per spec at .claude/specs/linkedin-research-bot/:
- ResearchCampaign: Research campaign with question flow
- InterviewSession: Individual interview conversation
- ResearchInsight: Extracted insights and themes
- QuestionFlow: Ordered questions with branching logic
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator


# ===============================================================================
# Enums
# ===============================================================================


class CampaignStatus(str, Enum):
    """Research campaign lifecycle status."""
    DRAFT = "draft"  # Question flow being created/reviewed
    ACTIVE = "active"  # Outreach in progress
    PAUSED = "paused"  # Temporarily stopped
    COMPLETED = "completed"  # All interviews done or max reached
    CANCELLED = "cancelled"  # Manually stopped


class InterviewStatus(str, Enum):
    """Individual interview session status."""
    PENDING = "pending"  # Initial message not yet sent
    OUTREACH_SENT = "outreach_sent"  # First message sent, waiting reply
    IN_PROGRESS = "in_progress"  # Active conversation
    COMPLETED = "completed"  # Interview finished successfully
    ABANDONED = "abandoned"  # No response after follow-ups
    OPTED_OUT = "opted_out"  # Contact requested to stop


class ExclusionReason(str, Enum):
    """Reason for excluding a contact from research."""
    EXISTING_CLIENT = "existing_client"
    RECENTLY_CONTACTED = "recently_contacted"  # < 30 days
    OPTED_OUT = "opted_out"  # Requested no contact
    ALREADY_INTERVIEWED = "already_interviewed"  # Same campaign
    MANUAL = "manual"  # Manually excluded


# ===============================================================================
# Question Flow Models
# ===============================================================================


class BranchingRule(BaseModel):
    """
    Branching logic for follow-up questions.

    If the answer to a question matches certain keywords/patterns,
    the next question can branch to a different path.
    """
    trigger_keywords: List[str] = Field(
        default_factory=list,
        description="Keywords that trigger this branch"
    )
    trigger_sentiment: Optional[str] = Field(
        None,
        description="Sentiment that triggers this branch (positive, negative, neutral)"
    )
    next_question_index: int = Field(
        ...,
        description="Index of the question to branch to"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "trigger_keywords": ["budget", "cost", "expensive"],
                "trigger_sentiment": "negative",
                "next_question_index": 3
            }
        }


class QuestionItem(BaseModel):
    """
    Single question in the interview flow.
    """
    index: int = Field(..., description="Question order (0-based)")
    question_text: str = Field(..., description="The question to ask")
    purpose: str = Field(..., description="What insight this question seeks")

    # Optional follow-up context
    follow_up_prompt: Optional[str] = Field(
        None,
        description="Context for LLM when generating personalized follow-up"
    )

    # Branching logic
    branches: List[BranchingRule] = Field(
        default_factory=list,
        description="Optional branching rules based on answers"
    )

    # Metadata
    is_optional: bool = Field(
        default=False,
        description="Whether this question can be skipped"
    )
    max_follow_ups: int = Field(
        default=1,
        description="Max clarifying follow-ups for this question"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "index": 0,
                "question_text": "What's the biggest challenge you face in your day-to-day work?",
                "purpose": "Identify primary pain points",
                "follow_up_prompt": "If they mention a specific challenge, ask for a concrete example"
            }
        }


class QuestionFlow(BaseModel):
    """
    Complete interview question flow.

    Per spec: 5-7 questions max, logical flow from general to specific.
    """
    questions: List[QuestionItem] = Field(
        ...,
        min_length=3,
        max_length=7,
        description="Ordered list of interview questions"
    )

    # Opening/closing context
    opening_context: str = Field(
        ...,
        description="Context for generating personalized opening message"
    )
    closing_context: str = Field(
        ...,
        description="Context for generating thank-you/closing message"
    )

    # Research focus
    research_topic: str = Field(..., description="Main research topic")
    target_insights: List[str] = Field(
        default_factory=list,
        description="What insights we're trying to gather"
    )

    @validator('questions')
    def validate_question_order(cls, v):
        """Ensure questions are properly ordered."""
        indices = [q.index for q in v]
        if sorted(indices) != list(range(len(v))):
            raise ValueError("Question indices must be sequential starting from 0")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "research_topic": "Pain points for agency owners",
                "target_insights": ["Time management issues", "Client acquisition challenges"],
                "opening_context": "We're researching challenges faced by agency owners to improve our tools",
                "closing_context": "Thank them for their time and insights",
                "questions": [
                    {
                        "index": 0,
                        "question_text": "What's your biggest challenge running your agency?",
                        "purpose": "Identify primary pain point"
                    }
                ]
            }
        }


# ===============================================================================
# Campaign & Session Models
# ===============================================================================


class TargetCriteria(BaseModel):
    """
    Criteria for selecting research targets.
    """
    job_titles: List[str] = Field(
        default_factory=list,
        description="Target job titles (e.g., 'CEO', 'Marketing Director')"
    )
    industries: List[str] = Field(
        default_factory=list,
        description="Target industries"
    )
    company_sizes: List[str] = Field(
        default_factory=list,
        description="Target company sizes (e.g., '1-10', '11-50')"
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Profile keywords to match"
    )
    exclude_keywords: List[str] = Field(
        default_factory=list,
        description="Keywords to exclude"
    )

    # Connection requirements
    connection_degree: int = Field(
        default=1,
        ge=1,
        le=3,
        description="Max connection degree (1 = direct connection only)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "job_titles": ["Agency Owner", "Founder", "CEO"],
                "industries": ["Marketing", "Advertising"],
                "company_sizes": ["1-10", "11-50"],
                "connection_degree": 1
            }
        }


class ResearchCampaign(BaseModel):
    """
    Research campaign configuration.

    Per spec Section: Data Storage > research_campaigns
    """
    id: str = Field(..., description="Unique campaign ID")
    client_id: str = Field(..., description="Client running this research")

    # Research definition
    topic: str = Field(..., description="Research topic (natural language)")
    question_flow: QuestionFlow = Field(..., description="Interview question flow")
    target_criteria: TargetCriteria = Field(
        default_factory=TargetCriteria,
        description="Criteria for selecting targets"
    )

    # Campaign settings
    target_interviews: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Target number of completed interviews"
    )
    max_outreach: int = Field(
        default=30,
        ge=1,
        le=100,
        description="Max contacts to reach out to"
    )

    # Rate limiting (per spec constraints)
    daily_outreach_limit: int = Field(
        default=10,
        ge=1,
        le=20,
        description="Max new outreach per day"
    )
    min_response_wait_hours: int = Field(
        default=24,
        ge=12,
        le=72,
        description="Min hours to wait before follow-up"
    )

    # Status tracking
    status: CampaignStatus = Field(
        default=CampaignStatus.DRAFT,
        description="Campaign lifecycle status"
    )

    # Progress metrics
    contacts_queued: int = Field(default=0, description="Contacts queued for outreach")
    outreach_sent: int = Field(default=0, description="Initial messages sent")
    responses_received: int = Field(default=0, description="Responses received")
    interviews_completed: int = Field(default=0, description="Full interviews completed")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(None, description="When campaign was activated")
    completed_at: Optional[datetime] = Field(None, description="When campaign finished")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "campaign_abc123",
                "client_id": "client_acme",
                "topic": "Pain points for agency owners",
                "target_interviews": 10,
                "max_outreach": 30,
                "status": "draft"
            }
        }


class ConversationTurn(BaseModel):
    """Single turn in interview conversation."""
    role: str = Field(..., description="'interviewer' or 'interviewee'")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    question_index: Optional[int] = Field(
        None,
        description="Which question this relates to (for interviewer messages)"
    )


class InterviewSession(BaseModel):
    """
    Individual interview session with a contact.

    Per spec Section: Data Storage > interview_sessions
    """
    id: str = Field(..., description="Unique session ID")
    campaign_id: str = Field(..., description="Parent campaign")
    contact_id: str = Field(..., description="Unipile contact/profile ID")
    thread_id: Optional[str] = Field(None, description="LinkedIn thread ID once created")

    # Contact info (snapshot at session creation)
    contact_name: str = Field(..., description="Contact's name")
    contact_linkedin_url: str = Field(..., description="Contact's LinkedIn URL")
    contact_job_title: Optional[str] = Field(None, description="Job title")
    contact_company: Optional[str] = Field(None, description="Company")
    relevance_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Relevance to research topic"
    )

    # Conversation state
    status: InterviewStatus = Field(
        default=InterviewStatus.PENDING,
        description="Session status"
    )
    current_question_index: int = Field(
        default=-1,
        description="Current question (-1 = not started, 0+ = question index)"
    )
    conversation_history: List[ConversationTurn] = Field(
        default_factory=list,
        description="Full conversation transcript"
    )

    # Extracted insights (populated during/after conversation)
    extracted_insights: Dict[str, Any] = Field(
        default_factory=dict,
        description="Insights extracted from responses"
    )
    key_quotes: List[str] = Field(
        default_factory=list,
        description="Notable verbatim quotes"
    )

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    outreach_sent_at: Optional[datetime] = Field(None)
    last_message_at: Optional[datetime] = Field(None)
    completed_at: Optional[datetime] = Field(None)

    # Follow-up tracking
    follow_up_count: int = Field(default=0, description="Follow-ups sent")
    next_follow_up_at: Optional[datetime] = Field(None, description="When to send next follow-up")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "session_xyz789",
                "campaign_id": "campaign_abc123",
                "contact_id": "contact_123",
                "contact_name": "John Doe",
                "contact_linkedin_url": "https://linkedin.com/in/johndoe",
                "status": "in_progress",
                "current_question_index": 2
            }
        }


# ===============================================================================
# Insight Models
# ===============================================================================


class ThemeInsight(BaseModel):
    """A common theme identified across interviews."""
    theme: str = Field(..., description="Theme name/label")
    description: str = Field(..., description="Description of the theme")
    frequency: int = Field(..., description="How many interviews mentioned this")
    supporting_quotes: List[str] = Field(
        default_factory=list,
        description="Verbatim quotes supporting this theme"
    )
    related_questions: List[int] = Field(
        default_factory=list,
        description="Question indices that surfaced this theme"
    )


class ResearchInsight(BaseModel):
    """
    Aggregated insights from a research campaign.

    Per spec Section: Data Storage > research_insights
    """
    id: str = Field(..., description="Unique insight record ID")
    campaign_id: str = Field(..., description="Parent campaign")

    # Summary statistics
    interviews_analyzed: int = Field(..., description="Number of interviews included")

    # Extracted themes
    themes: List[ThemeInsight] = Field(
        default_factory=list,
        description="Common themes identified"
    )
    pain_points: List[ThemeInsight] = Field(
        default_factory=list,
        description="Pain points identified"
    )
    opportunities: List[ThemeInsight] = Field(
        default_factory=list,
        description="Opportunities identified"
    )

    # Notable quotes
    top_quotes: List[str] = Field(
        default_factory=list,
        description="Most insightful verbatim quotes"
    )

    # Recommendations
    target_segments: List[str] = Field(
        default_factory=list,
        description="Recommended target segments"
    )
    recommendations: List[str] = Field(
        default_factory=list,
        description="Actionable recommendations"
    )

    # Summary
    executive_summary: str = Field(
        default="",
        description="Executive summary of findings"
    )

    # Metadata
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "insight_abc123",
                "campaign_id": "campaign_abc123",
                "interviews_analyzed": 8,
                "themes": [
                    {
                        "theme": "Time management",
                        "description": "Agency owners struggle with time allocation",
                        "frequency": 6,
                        "supporting_quotes": ["I spend 60% of my time on admin work"]
                    }
                ],
                "executive_summary": "Agency owners face significant time management challenges..."
            }
        }


# ===============================================================================
# Contact Exclusion
# ===============================================================================


class ContactExclusion(BaseModel):
    """
    Record of excluded contacts.

    Per spec constraints: Exclude existing clients, recently contacted, opted-out.
    """
    id: str = Field(..., description="Unique exclusion record ID")
    contact_linkedin_url: str = Field(..., description="LinkedIn URL of excluded contact")

    reason: ExclusionReason = Field(..., description="Why contact is excluded")
    campaign_id: Optional[str] = Field(
        None,
        description="Campaign that triggered exclusion (if applicable)"
    )

    # Expiration (for temporary exclusions like "recently contacted")
    expires_at: Optional[datetime] = Field(
        None,
        description="When this exclusion expires (null = permanent)"
    )

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    notes: Optional[str] = Field(None, description="Additional context")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "excl_123",
                "contact_linkedin_url": "https://linkedin.com/in/janedoe",
                "reason": "opted_out",
                "expires_at": None,
                "notes": "Requested no further contact on 2026-01-15"
            }
        }
