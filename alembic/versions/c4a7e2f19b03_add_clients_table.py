"""add_clients_table

Revision ID: c4a7e2f19b03
Revises: 353c16e9a815
Create Date: 2026-02-10 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4a7e2f19b03"
down_revision: Union[str, None] = "353c16e9a815"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pgcrypto extension for encryption
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.create_table(
        "clients",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        # Meta platform credentials (stored as pgcrypto ciphertext)
        sa.Column("meta_app_id", sa.Text(), nullable=True),
        sa.Column("meta_app_secret", sa.Text(), nullable=True),
        sa.Column("meta_access_token", sa.Text(), nullable=True),
        sa.Column("meta_ad_account_id", sa.Text(), nullable=True),
        sa.Column("meta_pixel_id", sa.Text(), nullable=True),
        sa.Column("meta_business_id", sa.Text(), nullable=True),
        sa.Column("meta_page_id", sa.Text(), nullable=True),
        # Google credentials (stored as pgcrypto ciphertext)
        sa.Column("google_oauth_token", sa.Text(), nullable=True),
        sa.Column("google_drive_parent_folder_id", sa.Text(), nullable=True),
        sa.Column("google_ads_developer_token", sa.Text(), nullable=True),
        sa.Column("google_ads_customer_id", sa.Text(), nullable=True),
        # Vercel credentials (stored as pgcrypto ciphertext)
        sa.Column("vercel_team_id", sa.Text(), nullable=True),
        sa.Column("vercel_token", sa.Text(), nullable=True),
        # OpenRouter credentials (stored as pgcrypto ciphertext)
        sa.Column("openrouter_api_key", sa.Text(), nullable=True),
        # Behavior config (not encrypted)
        sa.Column("default_service_type", sa.String(), nullable=True, server_default="LEADGEN_FUNNEL"),
        # Timestamps
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index("ix_clients_is_active", "clients", ["is_active"])


def downgrade() -> None:
    op.drop_index("ix_clients_is_active", table_name="clients")
    op.drop_table("clients")
