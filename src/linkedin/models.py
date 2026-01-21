"""
LinkedIn Inbox Automation - Database Models (SQLAlchemy ORM)

Per STORAGE_DECISION.md:
- SQLite for MVP (file-based)
- PostgreSQL for production (cloud-managed)
- Same ORM models work for both

Per spec Section 10.10 (Audit Trail):
- Every outbound message must be logged
"""

import os
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    create_engine,
    Column,
    String,
    Integer,
    DateTime,
    Boolean,
    Float,
    Text,
    JSON,
    Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import enum

from .schemas import MessageIntent, RiskLevel, LeadStatus, MessageRole

Base = declarative_base()


# ═══════════════════════════════════════════════════════════════════════════
# ORM Models
# ═══════════════════════════════════════════════════════════════════════════


class ThreadORM(Base):
    """
    LinkedIn conversation thread (ORM model).

    Maps to Thread Pydantic schema.
    """
    __tablename__ = "threads"

    id = Column(String, primary_key=True)
    unipile_account_id = Column(String, nullable=False, index=True)
    client_id = Column(String, nullable=False, index=True)

    # Lead information
    lead_linkedin_url = Column(String, nullable=False, index=True)
    lead_name = Column(String, nullable=True)
    lead_company = Column(String, nullable=True)

    # Conversation state
    last_message_timestamp = Column(DateTime, nullable=False)
    last_message_role = Column(SQLEnum(MessageRole), nullable=False)
    consecutive_agent_messages = Column(Integer, default=0)

    # Current intent/status
    current_intent = Column(SQLEnum(MessageIntent), nullable=True)
    lead_status = Column(SQLEnum(LeadStatus), nullable=True)

    # Safety tracking (per spec Section 10.2, 10.3)
    messages_sent_today = Column(Integer, default=0)
    last_send_timestamp = Column(DateTime, nullable=True)
    automation_paused = Column(Boolean, default=False)
    pause_reason = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MessageORM(Base):
    """
    Individual message in LinkedIn conversation (ORM model).

    Maps to Message Pydantic schema.
    """
    __tablename__ = "messages"

    id = Column(String, primary_key=True)
    thread_id = Column(String, nullable=False, index=True)
    unipile_account_id = Column(String, nullable=False, index=True)

    # Message content
    role = Column(SQLEnum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)

    # Intent classification (for inbound messages)
    intent = Column(SQLEnum(MessageIntent), nullable=True)
    intent_confidence = Column(Float, nullable=True)

    # Metadata
    unipile_raw = Column(JSON, nullable=True)  # Raw Unipile message data
    created_at = Column(DateTime, default=datetime.utcnow)


class DraftORM(Base):
    """
    AI-generated reply draft (ORM model).

    Maps to Draft Pydantic schema.
    Per spec Section 10.5: Template variation tracking.
    """
    __tablename__ = "drafts"

    id = Column(String, primary_key=True)
    thread_id = Column(String, nullable=False, index=True)
    message_id = Column(String, nullable=False)

    # Draft content
    content = Column(Text, nullable=False)
    variant_number = Column(Integer, nullable=False)

    # AI metadata
    intent_responded_to = Column(SQLEnum(MessageIntent), nullable=False)
    confidence_score = Column(Float, nullable=False)
    risk_level = Column(SQLEnum(RiskLevel), nullable=False)

    # Safety metadata (per spec Section 10.1, 10.5)
    delay_seconds = Column(Integer, nullable=False)
    template_variant_id = Column(String, nullable=False)

    # Review workflow
    reviewed = Column(Boolean, default=False, index=True)
    approved = Column(Boolean, default=False, index=True)
    reviewer_id = Column(String, nullable=True)
    review_timestamp = Column(DateTime, nullable=True)
    review_notes = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)


class LeadORM(Base):
    """
    Lead data for CRM sync (ORM model).

    Maps to Lead Pydantic schema.
    Per spec Module B: Deduplication via linkedin_url + company.
    """
    __tablename__ = "leads"

    id = Column(String, primary_key=True)

    # Deduplication keys (per spec)
    linkedin_url = Column(String, nullable=False, unique=True, index=True)
    company = Column(String, nullable=True, index=True)

    # Basic info
    name = Column(String, nullable=True)
    job_title = Column(String, nullable=True)

    # Classification
    status = Column(SQLEnum(LeadStatus), nullable=False)
    classification_confidence = Column(Float, nullable=False)

    # Enrichment data (Module B task-20260119-013)
    company_size = Column(String, nullable=True)
    industry = Column(String, nullable=True)
    email = Column(String, nullable=True)
    social_profiles = Column(JSON, nullable=True)  # Dict[str, str]

    # Conversation data
    thread_id = Column(String, nullable=False, index=True)
    pain_points = Column(JSON, nullable=True)  # List[str]
    interest_level = Column(String, nullable=True)

    # CRM sync
    crm_id = Column(String, nullable=True, index=True)
    crm_last_synced = Column(DateTime, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLogORM(Base):
    """
    Audit trail for outbound messages (ORM model).

    Per spec Section 10.10 (Logging & Audit Trail):
    Every outbound message must log:
    - Account, Timestamp, Delay used, Template variant, Message content, Lead/thread reference
    """
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True)

    # Who/What/When
    unipile_account_id = Column(String, nullable=False, index=True)
    client_id = Column(String, nullable=False, index=True)
    thread_id = Column(String, nullable=False, index=True)
    lead_linkedin_url = Column(String, nullable=False)

    # Message details
    message_id = Column(String, nullable=False)
    draft_id = Column(String, nullable=False)
    message_content = Column(Text, nullable=False)

    # Safety metadata (per spec Section 10.10)
    delay_seconds = Column(Integer, nullable=False)
    template_variant_id = Column(String, nullable=False)
    risk_level = Column(SQLEnum(RiskLevel), nullable=False)

    # Review metadata
    auto_sent = Column(Boolean, default=False)
    reviewer_id = Column(String, nullable=True)

    # Timestamp (indexed for compliance queries)
    sent_at = Column(DateTime, default=datetime.utcnow, index=True)


# ═══════════════════════════════════════════════════════════════════════════
# Database Initialization
# ═══════════════════════════════════════════════════════════════════════════


def get_database_url() -> str:
    """
    Get database URL from environment or default to SQLite.

    Per STORAGE_DECISION.md:
    - Development: :memory: (ephemeral)
    - MVP: ./data/linkedin_automation.db (file)
    - Production: postgres://... (from env var)

    Returns:
        Database URL
    """
    # Check for explicit DATABASE_URL (production)
    database_url = os.environ.get("LINKEDIN_DATABASE_URL")

    if database_url:
        return database_url

    # Default to SQLite for MVP
    # Use file-based for persistence
    db_dir = os.environ.get("LINKEDIN_DB_DIR", "./data")
    os.makedirs(db_dir, exist_ok=True)

    db_path = os.path.join(db_dir, "linkedin_automation.db")
    return f"sqlite:///{db_path}"


def create_db_engine(database_url: Optional[str] = None, echo: bool = False):
    """
    Create SQLAlchemy engine.

    Args:
        database_url: Database URL (optional, uses env var if not provided)
        echo: Whether to echo SQL statements

    Returns:
        SQLAlchemy engine
    """
    url = database_url or get_database_url()

    # SQLite-specific settings
    if url.startswith("sqlite"):
        from sqlalchemy.pool import StaticPool
        engine = create_engine(
            url,
            echo=echo,
            connect_args={"check_same_thread": False},  # Allow multi-threaded access
            poolclass=StaticPool
        )
    else:
        # PostgreSQL settings
        from sqlalchemy.pool import QueuePool
        engine = create_engine(
            url,
            echo=echo,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20
        )

    return engine


def init_database(engine) -> None:
    """
    Initialize database schema (create all tables).

    Args:
        engine: SQLAlchemy engine
    """
    Base.metadata.create_all(engine)


def get_session(engine) -> Session:
    """
    Create a database session.

    Args:
        engine: SQLAlchemy engine

    Returns:
        SQLAlchemy session
    """
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


# ═══════════════════════════════════════════════════════════════════════════
# Convenience Functions
# ═══════════════════════════════════════════════════════════════════════════


def setup_database(database_url: Optional[str] = None, echo: bool = False):
    """
    Setup database (create engine, initialize schema).

    Args:
        database_url: Database URL (optional)
        echo: Whether to echo SQL statements

    Returns:
        Tuple of (engine, session_factory)
    """
    engine = create_db_engine(database_url=database_url, echo=echo)
    init_database(engine)

    SessionLocal = sessionmaker(bind=engine)

    return engine, SessionLocal
