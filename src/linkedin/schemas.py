"""
LinkedIn Inbox Automation - Core Data Models

Per LinkedIn_Fulfillment_Automation_Spec.md.docx Module A requirements:
- Thread: LinkedIn conversation thread
- Message: Individual messages in thread
- Draft: AI-generated reply drafts with confidence scores
- ClientConfig: Per-client configuration (tone, CTAs, forbidden statements)
- Lead: Lead data with deduplication (Module B)

Safety requirements integrated:
- Risk scoring (LOW/MEDIUM/HIGH)
- Audit trail timestamps
- Intent classification results
- Rate limiting tracking
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator


# ═══════════════════════════════════════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════════════════════════════════════


class MessageIntent(str, Enum):
    """
    Per spec Section 10.7 (Intent Boundaries):
    Only 4 allowed intents - unknown/ambiguous MUST escalate to human.
    """
    INTERESTED_OPEN = "interested_open"  # Ready to engage, propose next step
    INTERESTED_BUSY = "interested_busy"  # Interested but needs time, soft follow-up
    CLARIFICATION = "clarification"  # Asking for more info, provide explanation
    NOT_INTERESTED = "not_interested"  # Polite close, no follow-up
    UNKNOWN = "unknown"  # Ambiguous intent - MUST escalate


class RiskLevel(str, Enum):
    """
    Per spec Section 10.8 (Risk Scoring):
    HIGH risk drafts MUST NEVER auto-send.
    """
    LOW = "low"  # Safe to auto-send (if enabled)
    MEDIUM = "medium"  # Requires human review
    HIGH = "high"  # NEVER auto-send, manual only


class LeadStatus(str, Enum):
    """
    Per spec Module B: Lead classification taxonomy.
    """
    HOT = "hot"  # Ready to book, high priority
    WARM = "warm"  # Interested, needs nurturing
    COLD = "cold"  # Not interested currently
    INFO_SEEKER = "info_seeker"  # Just researching
    COMPETITOR = "competitor"  # Competitor or recruiter


class DraftStatus(str, Enum):
    """
    Draft lifecycle status for tracking approval workflow.
    """
    PENDING = "pending"  # Draft created, awaiting review
    APPROVED = "approved"  # Draft approved by human, ready to send
    SENT = "sent"  # Draft sent to LinkedIn
    REJECTED = "rejected"  # Draft rejected by human


class MessageRole(str, Enum):
    """Message author role."""
    LEAD = "lead"  # Message from LinkedIn lead
    AGENT = "agent"  # Message from our automation (sent)
    HUMAN = "human"  # Message from human operator


# ═══════════════════════════════════════════════════════════════════════════
# Module A: Thread & Message Models
# ═══════════════════════════════════════════════════════════════════════════


class Message(BaseModel):
    """
    Individual message in a LinkedIn conversation.

    Per spec: Store all messages for conversation history and intent analysis.
    """
    id: str = Field(..., description="Unique message ID from Unipile")
    thread_id: str = Field(..., description="Parent thread ID")
    unipile_account_id: str = Field(..., description="Unipile account this message belongs to")

    # Message content
    role: MessageRole = Field(..., description="Who sent this message")
    content: str = Field(..., description="Message text content")
    timestamp: datetime = Field(..., description="When message was sent/received")

    # Intent classification (for inbound messages)
    intent: Optional[MessageIntent] = Field(None, description="Classified intent (if inbound)")
    intent_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Intent classification confidence")

    # Metadata
    unipile_raw: Dict[str, Any] = Field(default_factory=dict, description="Raw Unipile message data")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "msg_abc123",
                "thread_id": "thread_xyz789",
                "unipile_account_id": "acc_unipile_001",
                "role": "lead",
                "content": "Hi, I'm interested in learning more about your services.",
                "timestamp": "2026-01-19T10:30:00Z",
                "intent": "interested_open",
                "intent_confidence": 0.92
            }
        }


class Thread(BaseModel):
    """
    LinkedIn conversation thread.

    Per spec: Track conversation state, consecutive message count, rate limiting.
    """
    id: str = Field(..., description="Unique thread ID from Unipile")
    unipile_account_id: str = Field(..., description="Unipile account this thread belongs to")
    client_id: str = Field(..., description="Client this thread belongs to")

    # Lead information
    lead_linkedin_url: str = Field(..., description="Lead's LinkedIn profile URL")
    lead_name: Optional[str] = Field(None, description="Lead's name")
    lead_company: Optional[str] = Field(None, description="Lead's company")

    # Conversation state
    last_message_timestamp: datetime = Field(..., description="Timestamp of most recent message")
    last_message_role: MessageRole = Field(..., description="Who sent the last message")
    consecutive_agent_messages: int = Field(default=0, description="Count of consecutive agent messages without reply")

    # Current intent/status
    current_intent: Optional[MessageIntent] = Field(None, description="Most recent intent classification")
    lead_status: Optional[LeadStatus] = Field(None, description="Lead classification (Module B)")

    # Safety tracking
    messages_sent_today: int = Field(default=0, description="Count of messages sent today (for rate limiting)")
    last_send_timestamp: Optional[datetime] = Field(None, description="When we last sent a message")
    automation_paused: bool = Field(default=False, description="Whether automation is paused for this thread")
    pause_reason: Optional[str] = Field(None, description="Why automation was paused")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "thread_xyz789",
                "unipile_account_id": "acc_unipile_001",
                "client_id": "client_acme",
                "lead_linkedin_url": "https://linkedin.com/in/john-doe",
                "lead_name": "John Doe",
                "lead_company": "Acme Corp",
                "last_message_timestamp": "2026-01-19T10:30:00Z",
                "last_message_role": "lead",
                "consecutive_agent_messages": 0,
                "current_intent": "interested_open"
            }
        }


# ═══════════════════════════════════════════════════════════════════════════
# Module A: Draft Model
# ═══════════════════════════════════════════════════════════════════════════


class Draft(BaseModel):
    """
    AI-generated reply draft.

    Per spec Section 10.5 (Template Variation):
    - Each category: 3-5 semantic variants minimum
    - Small wording differences mandatory
    - No verbatim template reuse

    Per spec Section 10.8 (Risk Scoring):
    - All drafts must have risk level
    - HIGH risk NEVER auto-send
    """
    id: str = Field(..., description="Unique draft ID")
    thread_id: str = Field(..., description="Thread this draft is for")
    message_id: str = Field(..., description="Inbound message this is replying to")

    # Draft content
    content: str = Field(..., description="Draft message text")
    variant_number: int = Field(..., ge=1, le=5, description="Variant number (1-5)")

    # AI metadata
    intent_responded_to: MessageIntent = Field(..., description="Intent this draft addresses")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Draft quality confidence")
    risk_level: RiskLevel = Field(..., description="Risk assessment (LOW/MEDIUM/HIGH)")

    # Safety metadata
    delay_seconds: int = Field(..., description="Calculated delay before send (2-30 min)")
    template_variant_id: str = Field(..., description="Template variant used (for audit trail)")

    # Review workflow
    status: DraftStatus = Field(default=DraftStatus.PENDING, description="Draft lifecycle status")
    reviewed: bool = Field(default=False, description="Whether human reviewed")
    approved: bool = Field(default=False, description="Whether approved for send")
    reviewer_id: Optional[str] = Field(None, description="Who reviewed (human ID)")
    review_timestamp: Optional[datetime] = Field(None, description="When reviewed")
    review_notes: Optional[str] = Field(None, description="Review comments")
    sent_at: Optional[datetime] = Field(None, description="When message was sent to LinkedIn")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "draft_abc123",
                "thread_id": "thread_xyz789",
                "message_id": "msg_abc123",
                "content": "Hi John, thanks for reaching out! I'd be happy to share more about how we help companies like Acme Corp...",
                "variant_number": 1,
                "intent_responded_to": "interested_open",
                "confidence_score": 0.88,
                "risk_level": "low",
                "delay_seconds": 420,
                "template_variant_id": "interested_open_v1"
            }
        }


# ═══════════════════════════════════════════════════════════════════════════
# Module A: Client Configuration
# ═══════════════════════════════════════════════════════════════════════════


class ClientConfig(BaseModel):
    """
    Per-client configuration for LinkedIn automation.

    Per spec Section 6 (Configuration Per Client):
    - Tone & style rules
    - Allowed CTAs
    - Forbidden statements
    - Rate limit thresholds
    """
    client_id: str = Field(..., description="Unique client identifier")
    client_name: str = Field(..., description="Client display name")

    # Unipile account mapping
    unipile_account_ids: List[str] = Field(default_factory=list, description="Unipile accounts for this client")

    # Messaging configuration
    tone: str = Field(default="professional", description="Tone of voice (e.g., professional, casual, friendly)")
    style_rules: List[str] = Field(default_factory=list, description="Style guidelines")
    allowed_ctas: List[str] = Field(default_factory=list, description="Allowed call-to-actions")
    forbidden_statements: List[str] = Field(default_factory=list, description="Statements to avoid")

    # Safety configuration (per spec Section 10.2)
    account_age: str = Field(default="new", description="new (10-20/day) or established (30-50/day)")
    max_daily_conversations: int = Field(default=20, description="Max AI-assisted conversations per day")
    max_hourly_messages: int = Field(default=15, description="Max messages per hour")

    # Delay configuration (per spec Section 10.1)
    min_delay_seconds: int = Field(default=120, description="Minimum delay (2 min)")
    max_delay_seconds: int = Field(default=1800, description="Maximum delay (30 min)")

    # CRM routing (Module B)
    crm_routing_rules: Dict[str, Any] = Field(default_factory=dict, description="Lead routing configuration")

    # Feature flags
    auto_send_enabled: bool = Field(default=False, description="Whether auto-send is enabled (default: draft-only)")
    human_review_required: bool = Field(default=True, description="Require human review for all drafts")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @validator('max_daily_conversations')
    def validate_daily_limit(cls, v, values):
        """Enforce spec Section 10.2 daily limits."""
        account_age = values.get('account_age', 'new')
        if account_age == 'new' and v > 20:
            raise ValueError("New accounts: max 20 conversations/day per spec")
        if account_age == 'established' and v > 50:
            raise ValueError("Established accounts: max 50 conversations/day per spec")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "client_id": "client_acme",
                "client_name": "Acme Corp",
                "unipile_account_ids": ["acc_unipile_001"],
                "tone": "professional and helpful",
                "style_rules": ["Always address by first name", "Keep responses concise"],
                "allowed_ctas": ["Book a call", "Download our guide", "Visit our website"],
                "forbidden_statements": ["Guaranteed results", "Risk-free"],
                "account_age": "new",
                "max_daily_conversations": 15,
                "max_hourly_messages": 10
            }
        }


# ═══════════════════════════════════════════════════════════════════════════
# Module B: Lead Model
# ═══════════════════════════════════════════════════════════════════════════


class Lead(BaseModel):
    """
    Lead data for CRM sync.

    Per spec Module B:
    - Deduplication via LinkedIn URL + company
    - Classification (Hot/Warm/Cold/Info-seeker/Competitor)
    - Enrichment data
    """
    id: str = Field(..., description="Unique lead ID (generated)")

    # Deduplication keys (per spec)
    linkedin_url: str = Field(..., description="LinkedIn profile URL (deduplication key)")
    company: Optional[str] = Field(None, description="Company name (deduplication key)")

    # Basic info
    name: Optional[str] = Field(None, description="Lead name")
    job_title: Optional[str] = Field(None, description="Job title")

    # Classification
    status: LeadStatus = Field(..., description="Lead classification")
    classification_confidence: float = Field(..., ge=0.0, le=1.0, description="Classification confidence")

    # Enrichment data (Module B task-20260119-013)
    company_size: Optional[str] = Field(None, description="Company size (enriched)")
    industry: Optional[str] = Field(None, description="Industry (enriched)")
    email: Optional[str] = Field(None, description="Email (enriched)")
    social_profiles: Dict[str, str] = Field(default_factory=dict, description="Social media links")

    # Conversation data
    thread_id: str = Field(..., description="LinkedIn thread ID")
    pain_points: List[str] = Field(default_factory=list, description="Mentioned pain points")
    interest_level: Optional[str] = Field(None, description="Interest level assessment")

    # CRM sync
    crm_id: Optional[str] = Field(None, description="CRM record ID (HubSpot contact ID)")
    crm_last_synced: Optional[datetime] = Field(None, description="Last CRM sync timestamp")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "lead_xyz123",
                "linkedin_url": "https://linkedin.com/in/john-doe",
                "company": "Acme Corp",
                "name": "John Doe",
                "job_title": "VP of Marketing",
                "status": "hot",
                "classification_confidence": 0.91,
                "thread_id": "thread_xyz789",
                "pain_points": ["Need more qualified leads", "Struggling with ad costs"]
            }
        }


# ═══════════════════════════════════════════════════════════════════════════
# Audit Trail
# ═══════════════════════════════════════════════════════════════════════════


class AuditLog(BaseModel):
    """
    Per spec Section 10.10 (Logging & Audit Trail):
    Every outbound message must log:
    - Account, Timestamp, Delay used, Template variant, Message content, Lead/thread reference
    """
    id: str = Field(..., description="Unique audit log ID")

    # Who/What/When
    unipile_account_id: str = Field(..., description="Unipile account")
    client_id: str = Field(..., description="Client")
    thread_id: str = Field(..., description="Thread")
    lead_linkedin_url: str = Field(..., description="Lead LinkedIn URL")

    # Message details
    message_id: str = Field(..., description="Message ID sent")
    draft_id: str = Field(..., description="Draft ID used")
    message_content: str = Field(..., description="Actual message sent")

    # Safety metadata
    delay_seconds: int = Field(..., description="Delay used before send")
    template_variant_id: str = Field(..., description="Template variant used")
    risk_level: RiskLevel = Field(..., description="Risk level of draft")

    # Review metadata
    auto_sent: bool = Field(default=False, description="Whether auto-sent or manually approved")
    reviewer_id: Optional[str] = Field(None, description="Who approved (if manual)")

    # Timestamp
    sent_at: datetime = Field(default_factory=datetime.utcnow, description="When message was sent")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "audit_abc123",
                "unipile_account_id": "acc_unipile_001",
                "client_id": "client_acme",
                "thread_id": "thread_xyz789",
                "lead_linkedin_url": "https://linkedin.com/in/john-doe",
                "message_id": "msg_sent_001",
                "draft_id": "draft_abc123",
                "message_content": "Hi John, thanks for reaching out!...",
                "delay_seconds": 420,
                "template_variant_id": "interested_open_v1",
                "risk_level": "low",
                "auto_sent": False,
                "reviewer_id": "user_alice"
            }
        }
