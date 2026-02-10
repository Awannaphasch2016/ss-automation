"""
Client Credential Store

Reads per-client credentials from Supabase PostgreSQL with pgcrypto decryption.
TTL cache avoids hitting the database on every request.

Usage:
    store = ClientStore(engine=engine, encryption_key="...")
    creds = store.get_credentials("greenleaf")
    # -> ClientCredentials(client_id="greenleaf", meta_app_id="...", ...)
"""

import logging
from typing import Optional

from cachetools import TTLCache
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.multi_tenant.models import ClientCredentials

logger = logging.getLogger(__name__)

# Columns that are encrypted with pgp_sym_encrypt in the database
ENCRYPTED_COLUMNS = [
    "meta_app_id",
    "meta_app_secret",
    "meta_access_token",
    "meta_ad_account_id",
    "meta_pixel_id",
    "meta_business_id",
    "meta_page_id",
    "google_oauth_token",
    "google_drive_parent_folder_id",
    "google_ads_developer_token",
    "google_ads_customer_id",
    "vercel_team_id",
    "vercel_token",
    "openrouter_api_key",
]

# Columns stored in plaintext
PLAIN_COLUMNS = [
    "id",
    "display_name",
    "is_active",
    "default_service_type",
]


def _build_select_sql() -> str:
    """Build SELECT statement with pgp_sym_decrypt for encrypted columns."""
    parts = []
    for col in PLAIN_COLUMNS:
        parts.append(col)
    for col in ENCRYPTED_COLUMNS:
        parts.append(
            f"pgp_sym_decrypt({col}::bytea, :encryption_key) AS {col}"
        )
    columns = ", ".join(parts)
    return f"SELECT {columns} FROM clients WHERE id = :client_id AND is_active = true"


class ClientStore:
    """
    Encrypted credential store backed by Supabase PostgreSQL + pgcrypto.

    - Reads credentials with pgp_sym_decrypt
    - Caches results for 5 minutes (TTLCache)
    - Raises ValueError for unknown/inactive clients
    """

    def __init__(self, engine: Engine, encryption_key: str):
        if not encryption_key:
            raise ValueError("CLIENT_SECRETS_ENCRYPTION_KEY is required")
        self._engine = engine
        self._encryption_key = encryption_key
        self._cache: TTLCache = TTLCache(maxsize=100, ttl=300)
        self._select_sql = _build_select_sql()

    def get_credentials(self, client_id: str) -> ClientCredentials:
        """
        Fetch and decrypt client credentials. Cached for 5 minutes.

        Args:
            client_id: Client identifier (e.g. "greenleaf")

        Returns:
            ClientCredentials with all decrypted fields

        Raises:
            ValueError: If client_id not found or inactive
        """
        if client_id in self._cache:
            logger.debug(f"Cache hit for client '{client_id}'")
            return self._cache[client_id]

        logger.info(f"Fetching credentials for client '{client_id}' from database")

        with self._engine.connect() as conn:
            result = conn.execute(
                text(self._select_sql),
                {"client_id": client_id, "encryption_key": self._encryption_key},
            )
            row = result.mappings().first()

        if row is None:
            raise ValueError(
                f"Client '{client_id}' not found or inactive. "
                "Check the clients table in Supabase."
            )

        creds = ClientCredentials(
            client_id=row["id"],
            display_name=row["display_name"],
            meta_app_id=row.get("meta_app_id") or "",
            meta_app_secret=row.get("meta_app_secret") or "",
            meta_access_token=row.get("meta_access_token") or "",
            meta_ad_account_id=row.get("meta_ad_account_id") or "",
            meta_pixel_id=row.get("meta_pixel_id") or "",
            meta_business_id=row.get("meta_business_id") or "",
            meta_page_id=row.get("meta_page_id") or "",
            google_oauth_token=row.get("google_oauth_token") or "",
            google_drive_parent_folder_id=row.get("google_drive_parent_folder_id") or "",
            google_ads_developer_token=row.get("google_ads_developer_token") or "",
            google_ads_customer_id=row.get("google_ads_customer_id") or "",
            vercel_team_id=row.get("vercel_team_id") or "",
            vercel_token=row.get("vercel_token") or "",
            openrouter_api_key=row.get("openrouter_api_key") or "",
            default_service_type=row.get("default_service_type") or "LEADGEN_FUNNEL",
        )

        self._cache[client_id] = creds
        return creds

    def invalidate_cache(self, client_id: Optional[str] = None) -> None:
        """
        Clear cached credentials.

        Args:
            client_id: Clear one client, or None to clear all.
        """
        if client_id:
            self._cache.pop(client_id, None)
            logger.info(f"Invalidated cache for client '{client_id}'")
        else:
            self._cache.clear()
            logger.info("Invalidated all client credential caches")
