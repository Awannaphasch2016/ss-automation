"""
LinkedIn Posting Automation - Database Models

ScheduledPostORM shares the same Base as src.linkedin.models
so all tables live in the same database (Supabase/SQLite).
"""

import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, Enum as SQLEnum

from src.linkedin.models import Base
from .schemas import PostTone, ScheduledPostStatus


class ScheduledPostORM(Base):
    """
    Scheduled LinkedIn post.

    Lifecycle: PENDING -> PUBLISHING -> PUBLISHED | FAILED
    Cancel: PENDING -> CANCELLED
    Retry: PUBLISHING -> PENDING (if retry_count < 3)
    """
    __tablename__ = "scheduled_posts"

    id = Column(String, primary_key=True, default=lambda: f"post_{uuid.uuid4().hex[:12]}")
    account_id = Column(String, nullable=False, index=True)

    # Generated content
    content_text = Column(Text, nullable=False)
    hashtags = Column(JSON, default=list)

    # Input context (serialized ContextItem list)
    context_items = Column(JSON, nullable=False)
    tone = Column(SQLEnum(PostTone), default=PostTone.PROFESSIONAL)
    custom_instructions = Column(Text, nullable=True)

    # Scheduling
    scheduled_at = Column(DateTime, nullable=False, index=True)
    status = Column(
        SQLEnum(ScheduledPostStatus),
        nullable=False,
        default=ScheduledPostStatus.PENDING,
        index=True,
    )

    # Publish result
    unipile_post_id = Column(String, nullable=True)
    published_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
