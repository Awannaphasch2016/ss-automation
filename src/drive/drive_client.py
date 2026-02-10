"""
Google Drive API Client

Creates folder structures in Google Drive using OAuth authentication.
Reference: https://developers.google.com/drive/api/v3/reference

Authentication: OAuth 2.0 with user consent (files owned by user account)
Rate limits: 1000 queries/100 seconds per user, 10 queries/second per user

Setup:
    1. Run: python scripts/google_oauth_setup.py
    2. Login with your Google account
    3. Token saved to Doppler as GOOGLE_OAUTH_TOKEN
"""

import json
import logging
import os
from datetime import datetime
from typing import Optional

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from src.drive.schemas import FolderStructure, FolderTemplate, get_folder_template

logger = logging.getLogger(__name__)

# Google Drive API scopes
SCOPES = ["https://www.googleapis.com/auth/drive"]


class GoogleDriveClient:
    """
    Google Drive API Client for folder management.

    Uses OAuth credentials so files are owned by your Google account.

    Usage:
        # Factory function handles OAuth token loading
        client = create_drive_client()

        # Create client folder structure
        result = client.create_client_folder(
            client_name="Acme Corp",
            service_type="WEB_B2B",
        )

        print(f"Created: {result.root_folder_name}")
        print(f"URL: {result.url}")
    """

    MIME_TYPE_FOLDER = "application/vnd.google-apps.folder"

    def __init__(self, credentials: Credentials, parent_folder_id: str):
        """
        Initialize Google Drive client with OAuth credentials.

        Args:
            credentials: OAuth Credentials object
            parent_folder_id: ID of parent folder where client folders will be created
                Get from: Open folder in Drive > URL contains /folders/<ID>
        """
        if not credentials:
            raise ValueError(
                "Google OAuth credentials required. "
                "Run: python scripts/google_oauth_setup.py"
            )

        if not parent_folder_id:
            raise ValueError(
                "Parent folder ID is required. "
                "Set GOOGLE_DRIVE_PARENT_FOLDER_ID in Doppler"
            )

        self.parent_folder_id = parent_folder_id
        self._credentials = credentials

        # Build Drive API service
        self._service = build("drive", "v3", credentials=credentials)

    def health_check(self) -> bool:
        """Verify API connectivity by checking access to parent folder."""
        try:
            result = self._service.files().get(
                fileId=self.parent_folder_id,
                fields="id,name",
            ).execute()
            logger.info(f"Drive health check passed: {result.get('name')}")
            return True
        except HttpError as e:
            logger.error(f"Drive health check failed: {e}")
            return False

    def create_folder(
        self,
        name: str,
        parent_id: Optional[str] = None,
    ) -> dict:
        """
        Create a folder in Google Drive.

        Args:
            name: Folder name
            parent_id: Parent folder ID (uses configured parent if not specified)

        Returns:
            Created folder metadata (id, name, webViewLink)
        """
        parent = parent_id or self.parent_folder_id

        file_metadata = {
            "name": name,
            "mimeType": self.MIME_TYPE_FOLDER,
            "parents": [parent],
        }

        folder = self._service.files().create(
            body=file_metadata,
            fields="id,name,webViewLink",
        ).execute()

        logger.info(f"Created folder: {name} ({folder.get('id')})")
        return folder

    def _create_folders_recursive(
        self,
        templates: list[FolderTemplate],
        parent_id: str,
        created: dict[str, str],
    ) -> None:
        """Recursively create folder structure."""
        for template in templates:
            folder = self.create_folder(template.name, parent_id)
            folder_id = folder.get("id")
            created[template.name] = folder_id

            if template.subfolders:
                self._create_folders_recursive(
                    template.subfolders,
                    folder_id,
                    created,
                )

    def create_client_folder(
        self,
        client_name: str,
        service_type: str,
    ) -> FolderStructure:
        """
        Create a complete client folder structure.

        Creates:
        1. Root folder named after client
        2. Subfolders based on service type template

        Args:
            client_name: Client/company name
            service_type: ServiceType enum value

        Returns:
            FolderStructure with root folder info and subfolder IDs
        """
        logger.info(f"Creating Drive folder structure for {client_name} ({service_type})")

        # Create root client folder
        root_folder_name = f"{client_name}"
        root_folder = self.create_folder(root_folder_name)
        root_folder_id = root_folder.get("id")
        root_url = root_folder.get("webViewLink", f"https://drive.google.com/drive/folders/{root_folder_id}")

        # Get folder template for service type
        template = get_folder_template(service_type)

        # Create subfolder structure
        created_subfolders: dict[str, str] = {}
        self._create_folders_recursive(template, root_folder_id, created_subfolders)

        logger.info(f"Created {len(created_subfolders)} subfolders for {client_name}")

        return FolderStructure(
            root_folder_id=root_folder_id,
            root_folder_name=root_folder_name,
            url=root_url,
            subfolders=created_subfolders,
        )

    def folder_exists(self, folder_id: str) -> bool:
        """Check if a folder exists and is accessible."""
        try:
            self._service.files().get(
                fileId=folder_id,
                fields="id",
            ).execute()
            return True
        except HttpError:
            return False

    def list_folders(self, parent_id: Optional[str] = None) -> list[dict]:
        """List folders in a parent folder."""
        parent = parent_id or self.parent_folder_id

        query = f"'{parent}' in parents and mimeType='{self.MIME_TYPE_FOLDER}' and trashed=false"

        results = self._service.files().list(
            q=query,
            fields="files(id,name,webViewLink)",
            orderBy="name",
        ).execute()

        return results.get("files", [])


# =============================================================================
# Factory function
# =============================================================================


def _load_oauth_credentials() -> Credentials:
    """
    Load OAuth credentials from Doppler.

    Reads GOOGLE_OAUTH_TOKEN from environment (set by Doppler).
    Token is refreshed automatically by google-auth library.

    Returns:
        Credentials object for Google APIs

    Raises:
        ValueError: If GOOGLE_OAUTH_TOKEN not set or invalid
    """
    token_json = os.environ.get("GOOGLE_OAUTH_TOKEN", "")

    if not token_json:
        raise ValueError(
            "GOOGLE_OAUTH_TOKEN not configured in Doppler. "
            "Run: python scripts/google_oauth_setup.py"
        )

    try:
        token_data = json.loads(token_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"GOOGLE_OAUTH_TOKEN is not valid JSON: {e}")

    # Build credentials from token data
    credentials = Credentials(
        token=token_data.get("token"),
        refresh_token=token_data.get("refresh_token"),
        token_uri=token_data.get("token_uri"),
        client_id=token_data.get("client_id"),
        client_secret=token_data.get("client_secret"),
        scopes=token_data.get("scopes"),
    )

    # Check if token is expired and needs refresh
    if credentials.expired and credentials.refresh_token:
        from google.auth.transport.requests import Request
        logger.info("OAuth token expired, refreshing...")
        credentials.refresh(Request())

    return credentials


def create_drive_client(
    parent_folder_id: str = None,
) -> GoogleDriveClient:
    """
    Create Google Drive client using OAuth credentials.

    OAuth token is loaded from Doppler (GOOGLE_OAUTH_TOKEN).
    Files created will be owned by your Google account.

    Args:
        parent_folder_id: Parent folder for client folders.
                          Defaults to GOOGLE_DRIVE_PARENT_FOLDER_ID env var.
                          Raises ValueError if not set.

    Returns:
        Configured GoogleDriveClient instance

    Raises:
        ValueError: If OAuth token not configured

    Setup:
        1. Run: python scripts/google_oauth_setup.py
        2. Login with your Google account
        3. Token is saved to Doppler automatically
    """
    # Load OAuth credentials (fail fast if not configured)
    credentials = _load_oauth_credentials()

    # Get parent folder ID: explicit arg > env var (fail fast if missing)
    if parent_folder_id is None:
        parent_folder_id = os.environ.get("GOOGLE_DRIVE_PARENT_FOLDER_ID", "")
        if not parent_folder_id:
            raise ValueError(
                "parent_folder_id not provided and GOOGLE_DRIVE_PARENT_FOLDER_ID not set. "
                "Configure in config/fulfillment.yaml under accounts.google.drive_parent_folder_id"
            )

    return GoogleDriveClient(
        credentials=credentials,
        parent_folder_id=parent_folder_id,
    )
