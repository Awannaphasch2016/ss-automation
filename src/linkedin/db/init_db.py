"""
Database Initialization

Initialize SQLite/PostgreSQL database with schema.
"""

import os
import logging
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from ..models import Base

logger = logging.getLogger(__name__)


def get_database_url() -> str:
    """
    Get database URL from environment or default to SQLite.

    Returns:
        Database connection string
    """
    # Try environment variable first
    db_url = os.environ.get("DATABASE_URL")

    if db_url:
        logger.info(f"Using DATABASE_URL from environment")
        return db_url

    # Default to SQLite in project root
    project_root = Path(__file__).parent.parent.parent.parent
    db_path = project_root / "linkedin_automation.db"

    sqlite_url = f"sqlite:///{db_path}"
    logger.info(f"Using default SQLite database: {db_path}")

    return sqlite_url


def init_database(database_url: str = None, echo: bool = False) -> Session:
    """
    Initialize database schema and return session.

    Args:
        database_url: Database connection string (uses env var if not provided)
        echo: Whether to echo SQL statements

    Returns:
        SQLAlchemy session
    """
    if not database_url:
        database_url = get_database_url()

    logger.info(f"Initializing database: {database_url}")

    # Create engine
    engine = create_engine(database_url, echo=echo)

    # Create all tables
    Base.metadata.create_all(engine)

    logger.info("Database schema created successfully")
    logger.info(f"Tables created: {', '.join(Base.metadata.tables.keys())}")

    # Create session factory
    SessionFactory = sessionmaker(bind=engine)

    # Return session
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
    if not database_url:
        database_url = get_database_url()

    engine = create_engine(database_url)
    SessionFactory = sessionmaker(bind=engine)

    return SessionFactory()


def drop_all_tables(database_url: str = None) -> None:
    """
    Drop all tables (DESTRUCTIVE - use with caution).

    Args:
        database_url: Database connection string (uses env var if not provided)
    """
    if not database_url:
        database_url = get_database_url()

    logger.warning(f"Dropping all tables in database: {database_url}")

    engine = create_engine(database_url)
    Base.metadata.drop_all(engine)

    logger.warning("All tables dropped")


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

    # Initialize database
    session = init_database(
        database_url=args.database_url,
        echo=args.echo
    )

    print("Database initialized successfully")
    print(f"Tables: {', '.join(Base.metadata.tables.keys())}")

    session.close()
