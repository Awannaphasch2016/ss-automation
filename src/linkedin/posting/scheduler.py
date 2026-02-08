"""
LinkedIn Post Scheduler

APScheduler background job that checks for due posts every 30 seconds
and publishes them via Unipile.

Thread safety:
- SQLite: check_same_thread=False + StaticPool (set in models.py)
- PostgreSQL: QueuePool is thread-safe by default
"""

import logging
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from src.linkedin.models import setup_database
from src.linkedin.unipile_client import UnipileClient
from .models import ScheduledPostORM
from .post_publisher import publish_post
from .schemas import ScheduledPostStatus

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _check_and_publish():
    """
    Job function: query for due posts and publish them.

    Runs in APScheduler's thread pool. Creates its own DB session
    per invocation (same pattern as webhook_handler.py).
    """
    try:
        engine, SessionLocal = setup_database()
    except Exception as e:
        logger.error(f"Scheduler: failed to connect to database: {e}")
        return

    session = SessionLocal()
    try:
        now = datetime.utcnow()
        due_posts = (
            session.query(ScheduledPostORM)
            .filter(
                ScheduledPostORM.status == ScheduledPostStatus.PENDING,
                ScheduledPostORM.scheduled_at <= now,
            )
            .order_by(ScheduledPostORM.scheduled_at)
            .all()
        )

        if not due_posts:
            return

        logger.info(f"Scheduler: found {len(due_posts)} due post(s)")

        try:
            unipile = UnipileClient()
        except Exception as e:
            logger.error(f"Scheduler: failed to initialize Unipile client: {e}")
            return

        for post in due_posts:
            publish_post(session=session, post=post, unipile_client=unipile)

    except Exception as e:
        logger.error(f"Scheduler: unexpected error: {e}", exc_info=True)
        session.rollback()
    finally:
        session.close()


def start_scheduler() -> None:
    """Start the background scheduler. Safe to call multiple times."""
    global _scheduler
    if _scheduler is not None:
        logger.warning("Scheduler already running")
        return

    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _check_and_publish,
        "interval",
        seconds=30,
        id="linkedin_post_publisher",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("LinkedIn post scheduler started (interval=30s)")


def stop_scheduler() -> None:
    """Stop the background scheduler gracefully."""
    global _scheduler
    if _scheduler is None:
        return

    _scheduler.shutdown(wait=False)
    _scheduler = None
    logger.info("LinkedIn post scheduler stopped")
