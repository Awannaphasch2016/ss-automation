"""
LinkedIn Posting API Router

FastAPI endpoints for creating, listing, getting, and cancelling scheduled posts.
DB session pattern matches webhook_handler.py: setup_database() -> SessionLocal per request.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.linkedin.models import setup_database
from .content_generator import PostContentGenerator
from .models import ScheduledPostORM
from .schemas import (
    CreatePostRequest,
    ScheduledPostDetail,
    ScheduledPostResponse,
    ScheduledPostStatus,
    ContextItem,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/posting", tags=["posting"])

# Initialize DB connection (lazy, on first request)
_db_initialized = False
_SessionLocal = None


def _get_session():
    """Get a DB session. Initializes on first call."""
    global _db_initialized, _SessionLocal
    if not _db_initialized:
        _, _SessionLocal = setup_database()
        _db_initialized = True
    return _SessionLocal()


@router.post("/create", response_model=ScheduledPostResponse)
async def create_post(request: CreatePostRequest):
    """
    Generate LinkedIn post content from context items and schedule it.

    1. Validates request (Pydantic handles scheduled_at future check)
    2. Generates content via LLM
    3. Creates ScheduledPostORM with status=PENDING
    4. Returns ScheduledPostResponse
    """
    session = _get_session()
    try:
        # Generate content
        generator = PostContentGenerator()
        content = generator.generate(
            context_items=request.context_items,
            tone=request.tone,
            max_length=request.max_length,
            hashtag_count=request.hashtag_count,
            include_cta=request.include_cta,
            custom_instructions=request.custom_instructions,
        )

        # Create scheduled post
        post = ScheduledPostORM(
            account_id=request.account_id,
            content_text=content.text,
            hashtags=content.hashtags,
            context_items=[item.model_dump() for item in request.context_items],
            tone=request.tone,
            custom_instructions=request.custom_instructions,
            scheduled_at=request.scheduled_at,
            status=ScheduledPostStatus.PENDING,
        )

        session.add(post)
        session.commit()
        session.refresh(post)

        logger.info(f"Scheduled post {post.id} for {post.scheduled_at}")

        return ScheduledPostResponse(
            id=post.id,
            account_id=post.account_id,
            status=post.status,
            content_text=post.content_text,
            scheduled_at=post.scheduled_at,
            created_at=post.created_at,
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to create scheduled post: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/queue")
async def list_posts(
    status: Optional[ScheduledPostStatus] = Query(None, description="Filter by status"),
    account_id: Optional[str] = Query(None, description="Filter by account ID"),
    limit: int = Query(50, ge=1, le=200, description="Max results"),
):
    """List scheduled posts with optional filters."""
    session = _get_session()
    try:
        query = session.query(ScheduledPostORM)

        if status:
            query = query.filter(ScheduledPostORM.status == status)
        if account_id:
            query = query.filter(ScheduledPostORM.account_id == account_id)

        posts = (
            query
            .order_by(ScheduledPostORM.scheduled_at.desc())
            .limit(limit)
            .all()
        )

        return {
            "count": len(posts),
            "posts": [
                ScheduledPostResponse(
                    id=p.id,
                    account_id=p.account_id,
                    status=p.status,
                    content_text=p.content_text,
                    scheduled_at=p.scheduled_at,
                    created_at=p.created_at,
                )
                for p in posts
            ],
        }
    finally:
        session.close()


@router.get("/{post_id}", response_model=ScheduledPostDetail)
async def get_post(post_id: str):
    """Get full detail of a scheduled post."""
    session = _get_session()
    try:
        post = session.query(ScheduledPostORM).filter_by(id=post_id).first()
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        # Deserialize context_items from JSON
        context_items = [ContextItem(**item) for item in (post.context_items or [])]

        return ScheduledPostDetail(
            id=post.id,
            account_id=post.account_id,
            status=post.status,
            content_text=post.content_text,
            hashtags=post.hashtags or [],
            context_items=context_items,
            tone=post.tone,
            custom_instructions=post.custom_instructions,
            scheduled_at=post.scheduled_at,
            published_at=post.published_at,
            unipile_post_id=post.unipile_post_id,
            error_message=post.error_message,
            retry_count=post.retry_count,
            created_at=post.created_at,
            updated_at=post.updated_at,
        )
    finally:
        session.close()


@router.post("/{post_id}/cancel")
async def cancel_post(post_id: str):
    """Cancel a PENDING scheduled post."""
    session = _get_session()
    try:
        post = session.query(ScheduledPostORM).filter_by(id=post_id).first()
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        if post.status != ScheduledPostStatus.PENDING:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot cancel post with status '{post.status.value}'. Only PENDING posts can be cancelled.",
            )

        post.status = ScheduledPostStatus.CANCELLED
        session.commit()

        logger.info(f"Post {post_id} cancelled")
        return {"status": "cancelled", "post_id": post_id}

    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to cancel post {post_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
