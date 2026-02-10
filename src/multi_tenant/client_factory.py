"""
Composition Root: ClientCredentials -> Domain Clients

This is the ONLY module that translates per-client credentials into
platform-specific client instances. No env var reads. No DB access.

Usage:
    from src.multi_tenant.client_factory import build_drive_client
    client = build_drive_client(creds)
"""

import json
import logging

from google.oauth2.credentials import Credentials

from src.multi_tenant.models import ClientCredentials

logger = logging.getLogger(__name__)


def _build_google_credentials(oauth_token_json: str) -> Credentials:
    """
    Parse GOOGLE_OAUTH_TOKEN JSON -> google.oauth2.credentials.Credentials.

    Consolidates the duplicate _load_oauth_credentials() from
    drive_client.py and sheets_client.py into a single location.

    Args:
        oauth_token_json: JSON string with token, refresh_token, token_uri,
                          client_id, client_secret, scopes

    Returns:
        google.oauth2.credentials.Credentials

    Raises:
        ValueError: If JSON is empty or invalid
    """
    if not oauth_token_json:
        raise ValueError(
            "google_oauth_token is empty. "
            "Populate it in the clients table via seed script."
        )

    try:
        token_data = json.loads(oauth_token_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"google_oauth_token is not valid JSON: {e}")

    credentials = Credentials(
        token=token_data.get("token"),
        refresh_token=token_data.get("refresh_token"),
        token_uri=token_data.get("token_uri"),
        client_id=token_data.get("client_id"),
        client_secret=token_data.get("client_secret"),
        scopes=token_data.get("scopes"),
    )

    if credentials.expired and credentials.refresh_token:
        from google.auth.transport.requests import Request

        logger.info("OAuth token expired, refreshing...")
        credentials.refresh(Request())

    return credentials


def build_drive_client(creds: ClientCredentials):
    """
    Build GoogleDriveClient from per-client credentials.

    Args:
        creds: Decrypted client credentials

    Returns:
        GoogleDriveClient instance

    Raises:
        ValueError: If google_oauth_token or drive_parent_folder_id is missing
    """
    from src.drive.drive_client import GoogleDriveClient

    if not creds.google_drive_parent_folder_id:
        raise ValueError(
            f"Client '{creds.client_id}' has no google_drive_parent_folder_id configured."
        )

    google_creds = _build_google_credentials(creds.google_oauth_token)
    return GoogleDriveClient(
        credentials=google_creds,
        parent_folder_id=creds.google_drive_parent_folder_id,
    )


def build_sheets_client(creds: ClientCredentials):
    """
    Build GoogleSheetsClient from per-client credentials.

    Args:
        creds: Decrypted client credentials

    Returns:
        GoogleSheetsClient instance

    Raises:
        ValueError: If google_oauth_token is missing
    """
    from src.drive.sheets_client import GoogleSheetsClient

    google_creds = _build_google_credentials(creds.google_oauth_token)
    return GoogleSheetsClient(credentials=google_creds)


def build_meta_ads_client(creds: ClientCredentials):
    """
    Build MetaAdsClient from per-client credentials.

    Args:
        creds: Decrypted client credentials

    Returns:
        MetaAdsClient instance (may have config=None if credentials missing)
    """
    from src.meta.ads_client import MetaAdsClient, MetaAdsConfig

    if not all([creds.meta_app_id, creds.meta_app_secret,
                creds.meta_access_token, creds.meta_ad_account_id]):
        return MetaAdsClient(config=None)

    ad_account_id = creds.meta_ad_account_id
    if ad_account_id.startswith("act_"):
        ad_account_id = ad_account_id[4:]

    config = MetaAdsConfig(
        app_id=creds.meta_app_id,
        app_secret=creds.meta_app_secret,
        access_token=creds.meta_access_token,
        ad_account_id=ad_account_id,
        page_id=creds.meta_page_id or None,
        business_id=creds.meta_business_id or None,
    )
    return MetaAdsClient(config=config)


def build_google_ads_client(creds: ClientCredentials):
    """
    Build GoogleAdsClient from per-client credentials.

    Args:
        creds: Decrypted client credentials

    Returns:
        GoogleAdsClient instance (may have config=None if credentials missing)

    Raises:
        ValueError: If google_oauth_token is present but missing required fields
    """
    from src.google_ads.ads_client import GoogleAdsClient, GoogleAdsConfig

    if not all([creds.google_ads_developer_token, creds.google_ads_customer_id,
                creds.google_oauth_token]):
        return GoogleAdsClient(config=None)

    try:
        token_data = json.loads(creds.google_oauth_token)
    except (json.JSONDecodeError, TypeError) as e:
        raise ValueError(f"google_oauth_token is not valid JSON: {e}")

    client_id = token_data.get("client_id")
    client_secret = token_data.get("client_secret")
    refresh_token = token_data.get("refresh_token")

    if not all([client_id, client_secret, refresh_token]):
        raise ValueError(
            "google_oauth_token missing client_id, client_secret, or refresh_token"
        )

    customer_id = creds.google_ads_customer_id.replace("-", "")

    config = GoogleAdsConfig(
        developer_token=creds.google_ads_developer_token,
        customer_id=customer_id,
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token,
    )
    return GoogleAdsClient(config=config)


def build_vercel_client(creds: ClientCredentials):
    """
    Build VercelClient from per-client credentials.

    Args:
        creds: Decrypted client credentials

    Returns:
        VercelClient instance
    """
    from src.platforms.vercel_client import VercelClient

    return VercelClient(
        token=creds.vercel_token or None,
        team_id=creds.vercel_team_id or None,
    )
