"""
Multi-Tenant Client Credentials Models

ClientORM: SQLAlchemy model for the `clients` table in Supabase.
ClientCredentials: Plain dataclass representing decrypted, ready-to-use credentials.

Encrypted columns use pgcrypto (pgp_sym_encrypt/decrypt) at the SQL layer.
The ORM model stores ciphertext; ClientStore handles encryption/decryption.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, String, Text, func

from src.linkedin.models import Base


class ClientORM(Base):
    """
    Per-client platform credentials stored in Supabase PostgreSQL.

    Secret columns are encrypted with pgcrypto at the SQL layer
    (not at the ORM layer). See ClientStore for encrypt/decrypt logic.
    """

    __tablename__ = "clients"

    id = Column(String, primary_key=True)  # e.g. "greenleaf"
    display_name = Column(String, nullable=False)  # e.g. "Greenleaf Landscaping"
    is_active = Column(Boolean, default=True, nullable=False)

    # Meta platform credentials (encrypted with pgcrypto)
    meta_app_id = Column(Text)
    meta_app_secret = Column(Text)
    meta_access_token = Column(Text)
    meta_ad_account_id = Column(Text)
    meta_pixel_id = Column(Text)
    meta_business_id = Column(Text)
    meta_page_id = Column(Text)

    # Google credentials (encrypted with pgcrypto)
    google_oauth_token = Column(Text)  # JSON blob containing client_id, client_secret, refresh_token
    google_drive_parent_folder_id = Column(Text)
    google_ads_developer_token = Column(Text)
    google_ads_customer_id = Column(Text)

    # Vercel credentials (encrypted with pgcrypto)
    vercel_team_id = Column(Text)
    vercel_token = Column(Text)

    # OpenRouter credentials (encrypted with pgcrypto)
    openrouter_api_key = Column(Text)

    # Behavior config (not encrypted)
    default_service_type = Column(String, default="LEADGEN_FUNNEL")

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


@dataclass
class ClientCredentials:
    """
    Decrypted, ready-to-use client credentials.

    This is a plain Python dataclass with no SQLAlchemy or DB awareness.
    Built by ClientStore.get_credentials() after pgp_sym_decrypt.
    Consumed by client_factory.build_*() functions.
    """

    client_id: str
    display_name: str

    # Meta
    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_access_token: str = ""
    meta_ad_account_id: str = ""
    meta_pixel_id: str = ""
    meta_business_id: str = ""
    meta_page_id: str = ""

    # Google
    google_oauth_token: str = ""  # JSON string
    google_drive_parent_folder_id: str = ""
    google_ads_developer_token: str = ""
    google_ads_customer_id: str = ""

    # Vercel
    vercel_team_id: str = ""
    vercel_token: str = ""

    # OpenRouter
    openrouter_api_key: str = ""

    # Behavior
    default_service_type: str = "LEADGEN_FUNNEL"
