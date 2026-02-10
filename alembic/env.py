"""
Alembic environment configuration for LinkedIn Automation DB.

Resolves DB URL from:
  1. CLI override: alembic -x dburl=sqlite:///... upgrade head
  2. alembic.ini sqlalchemy.url (if non-empty)
  3. App config: src.linkedin.models.get_database_url()
"""

import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# ---------------------------------------------------------------------------
# Ensure project root is importable
# ---------------------------------------------------------------------------
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# ---------------------------------------------------------------------------
# Import models so Base.metadata knows about ALL tables
# ---------------------------------------------------------------------------
from src.linkedin.models import Base, get_database_url  # noqa: E402

# Import research models to register them with the shared Base
import src.linkedin_research.models  # noqa: E402, F401

# Import posting models to register them with the shared Base
import src.linkedin.posting.models  # noqa: E402, F401

# Import multi-tenant models to register them with the shared Base
import src.multi_tenant.models  # noqa: E402, F401

# ---------------------------------------------------------------------------
# Alembic Config
# ---------------------------------------------------------------------------
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _resolve_url() -> str:
    """Resolve database URL with priority: CLI -x > alembic.ini > app config."""
    # 1. CLI override: alembic -x dburl=...
    cli_url = context.get_x_argument(as_dictionary=True).get("dburl")
    if cli_url:
        return cli_url

    # 2. alembic.ini sqlalchemy.url (if non-empty)
    ini_url = config.get_main_option("sqlalchemy.url")
    if ini_url:
        return ini_url

    # 3. App config
    return get_database_url()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (emit SQL without connecting)."""
    url = _resolve_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,  # Required for SQLite ALTER TABLE
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode (connect to database)."""
    url = _resolve_url()

    # Override the ini URL so engine_from_config picks it up
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = url

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,  # Required for SQLite ALTER TABLE
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
