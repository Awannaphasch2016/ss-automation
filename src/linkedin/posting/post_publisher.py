"""
LinkedIn Post Publisher

Publishes scheduled posts via Unipile and manages status transitions.
Uses AuditLogger for event tracking.
"""

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from src.linkedin.audit_logger import AuditLogger
from src.linkedin.unipile_client import UnipileClient
from .models import ScheduledPostORM
from .schemas import ScheduledPostStatus

logger = logging.getLogger(__name__)

MAX_RETRIES = 3


def publish_post(
    session: Session,
    post: ScheduledPostORM,
    unipile_client: UnipileClient,
) -> bool:
    """
    Publish a single scheduled post via Unipile.

    Status transitions:
        PENDING -> PUBLISHING (before API call)
        PUBLISHING -> PUBLISHED (on success)
        PUBLISHING -> PENDING (on failure, retry_count < MAX_RETRIES)
        PUBLISHING -> FAILED (on failure, retry_count >= MAX_RETRIES)

    Args:
        session: Database session (caller manages lifecycle)
        post: The ScheduledPostORM to publish
        unipile_client: Unipile API client

    Returns:
        True if published successfully, False otherwise
    """
    # Transition: PENDING -> PUBLISHING
    post.status = ScheduledPostStatus.PUBLISHING
    post.updated_at = datetime.utcnow()
    session.commit()

    try:
        result = unipile_client.create_post(
            account_id=post.account_id,
            text=post.content_text,
        )

        # Transition: PUBLISHING -> PUBLISHED
        post.status = ScheduledPostStatus.PUBLISHED
        post.unipile_post_id = result.get("post_id") or result.get("id")
        post.published_at = datetime.utcnow()
        post.updated_at = datetime.utcnow()
        session.commit()

        # Audit log (best-effort)
        try:
            audit = AuditLogger(db_session=session)
            audit._create_audit_log(
                action_type="post_published",
                account_id=post.account_id,
                thread_id=None,
                details={
                    "post_id": post.id,
                    "unipile_post_id": post.unipile_post_id,
                    "content_length": len(post.content_text),
                },
            )
        except Exception as e:
            logger.warning(f"Failed to create audit log for post {post.id}: {e}")

        logger.info(
            f"Post {post.id} published successfully "
            f"(unipile_post_id={post.unipile_post_id})"
        )
        return True

    except Exception as e:
        post.retry_count += 1
        post.error_message = str(e)
        post.updated_at = datetime.utcnow()

        if post.retry_count >= MAX_RETRIES:
            # Transition: PUBLISHING -> FAILED
            post.status = ScheduledPostStatus.FAILED
            logger.error(
                f"Post {post.id} failed permanently after {post.retry_count} retries: {e}"
            )
        else:
            # Transition: PUBLISHING -> PENDING (retry later)
            post.status = ScheduledPostStatus.PENDING
            logger.warning(
                f"Post {post.id} failed (attempt {post.retry_count}/{MAX_RETRIES}): {e}"
            )

        session.commit()
        return False
