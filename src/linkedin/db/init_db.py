"""
Database Initialization

Initialize SQLite/PostgreSQL database with schema.
Supports both direct create_all() and Alembic-managed migrations.
"""

import os
import logging
import subprocess
import sys
from pathlib import Path
from sqlalchemy.orm import sessionmaker, Session

from ..models import Base, get_database_url, create_db_engine

logger = logging.getLogger(__name__)

# Project root (where alembic.ini lives)
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent


def init_database(database_url: str = None, echo: bool = False) -> Session:
    """
    Initialize database schema using create_all() and return session.

    Args:
        database_url: Database connection string (uses env var if not provided)
        echo: Whether to echo SQL statements

    Returns:
        SQLAlchemy session
    """
    url = database_url or get_database_url()
    logger.info(f"Initializing database: {url}")

    engine = create_db_engine(database_url=url, echo=echo)
    Base.metadata.create_all(engine)

    logger.info("Database schema created successfully")
    logger.info(f"Tables created: {', '.join(Base.metadata.tables.keys())}")

    SessionFactory = sessionmaker(bind=engine)
    session = SessionFactory()
    logger.info("Database session created")

    return session


def get_session(database_url: str = None) -> Session:
    """
    Get database session (does not create schema).

    Args:
        database_url: Database connection string (uses env var if not provided)

    Returns:
        SQLAlchemy session
    """
    url = database_url or get_database_url()
    engine = create_db_engine(database_url=url)
    SessionFactory = sessionmaker(bind=engine)
    return SessionFactory()


def drop_all_tables(database_url: str = None) -> None:
    """
    Drop all tables (DESTRUCTIVE - use with caution).

    Args:
        database_url: Database connection string (uses env var if not provided)
    """
    url = database_url or get_database_url()
    logger.warning(f"Dropping all tables in database: {url}")

    engine = create_db_engine(database_url=url)
    Base.metadata.drop_all(engine)

    logger.warning("All tables dropped")


def init_with_alembic(database_url: str = None) -> None:
    """
    Initialize database using Alembic migrations (upgrade to head).

    Args:
        database_url: Database connection string (uses env var if not provided)
    """
    url = database_url or get_database_url()
    logger.info(f"Running Alembic upgrade head: {url}")

    cmd = [sys.executable, "-m", "alembic", "-x", f"dburl={url}", "upgrade", "head"]
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)

    if result.returncode != 0:
        logger.error(f"Alembic upgrade failed:\n{result.stderr}")
        raise RuntimeError(f"Alembic upgrade failed: {result.stderr}")

    logger.info(f"Alembic upgrade completed:\n{result.stdout}")


def stamp_current(database_url: str = None, revision: str = "head") -> None:
    """
    Stamp existing database with Alembic revision (no SQL executed).

    Use this to adopt Alembic on a database that already has the schema.

    Args:
        database_url: Database connection string (uses env var if not provided)
        revision: Alembic revision to stamp (default: "head")
    """
    url = database_url or get_database_url()
    logger.info(f"Stamping database with revision '{revision}': {url}")

    cmd = [sys.executable, "-m", "alembic", "-x", f"dburl={url}", "stamp", revision]
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)

    if result.returncode != 0:
        logger.error(f"Alembic stamp failed:\n{result.stderr}")
        raise RuntimeError(f"Alembic stamp failed: {result.stderr}")

    logger.info(f"Alembic stamp completed:\n{result.stdout}")


if __name__ == "__main__":
    # Command-line usage
    import argparse

    parser = argparse.ArgumentParser(description="Initialize LinkedIn automation database")
    parser.add_argument(
        "--database-url",
        help="Database connection string (default: SQLite in project root)"
    )
    parser.add_argument(
        "--echo",
        action="store_true",
        help="Echo SQL statements"
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop all tables before creating (DESTRUCTIVE)"
    )
    parser.add_argument(
        "--alembic",
        action="store_true",
        help="Use Alembic migrations instead of create_all()"
    )
    parser.add_argument(
        "--stamp",
        metavar="REVISION",
        nargs="?",
        const="head",
        help="Stamp existing database with Alembic revision (default: head)"
    )

    args = parser.parse_args()

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Drop tables if requested
    if args.drop:
        confirm = input("This will DROP ALL TABLES. Type 'yes' to confirm: ")
        if confirm.lower() == "yes":
            drop_all_tables(args.database_url)
        else:
            print("Aborted")
            exit(1)

    # Stamp if requested
    if args.stamp:
        stamp_current(database_url=args.database_url, revision=args.stamp)
        print(f"Database stamped with revision: {args.stamp}")
        exit(0)

    # Initialize database
    if args.alembic:
        init_with_alembic(database_url=args.database_url)
        print("Database initialized via Alembic migrations")
    else:
        session = init_database(
            database_url=args.database_url,
            echo=args.echo
        )
        print("Database initialized successfully")
        print(f"Tables: {', '.join(Base.metadata.tables.keys())}")
        session.close()
