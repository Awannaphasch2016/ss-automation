"""
Google Drive API Client

Creates folder structures in Google Drive using Service Account authentication.
Reference: https://developers.google.com/drive/api/v3/reference

Authentication: Service Account with domain-wide delegation or folder sharing
Rate limits: 1000 queries/100 seconds per user, 10 queries/second per user
"""

import json
import logging
from typing import Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from src.drive.schemas import FolderStructure, FolderTemplate, get_folder_template

logger = logging.getLogger(__name__)

# Google Drive API scopes
SCOPES = ["https://www.googleapis.com/auth/drive"]


class MockGoogleDriveClient:
    """
    Mock Google Drive client for local testing when Drive API is not configured.

    Returns fake folder IDs and URLs. Use for development/testing only.
    Enables WF-07 to work without requiring Doppler secrets (P#1: Defensive Programming).
    """

    def __init__(self):
        import uuid
        self.parent_folder_id = f"mock_{uuid.uuid4().hex[:12]}"
        logger.warning("Using MockGoogleDriveClient - Drive API calls will be simulated")

    def _generate_mock_id(self) -> str:
        import uuid
        return f"mock_{uuid.uuid4().hex[:12]}"

    def health_check(self) -> bool:
        return True

    def create_folder(self, name: str, parent_id: str = None) -> dict:
        mock_id = self._generate_mock_id()
        logger.info(f"[MOCK] Created folder: {name} ({mock_id})")
        return {
            "id": mock_id,
            "name": name,
            "webViewLink": f"https://drive.google.com/drive/folders/{mock_id}",
        }

    def list_folders(self, parent_id: str = None) -> list[dict]:
        logger.info("[MOCK] Listing folders (empty)")
        return []

    def create_client_folder(self, client_name: str, service_type: str) -> "FolderStructure":
        """Create mock client folder structure."""
        from src.drive.schemas import FolderStructure

        mock_id = self._generate_mock_id()
        logger.info(f"[MOCK] Created client folder: {client_name} ({mock_id})")

        return FolderStructure(
            root_folder_id=mock_id,
            root_folder_name=client_name,
            url=f"https://drive.google.com/drive/folders/{mock_id}",
            subfolders={},
        )


class GoogleDriveClient:
    """
    Google Drive API Client for folder management.

    Usage:
        client = GoogleDriveClient(
            credentials_file="/path/to/service-account.json",
            parent_folder_id="..."
        )

        # Create client folder structure
        result = client.create_client_folder(
            client_name="Acme Corp",
            service_type="WEB_B2B",
        )

        print(f"Created: {result.root_folder_name}")
        print(f"URL: {result.url}")
    """

    MIME_TYPE_FOLDER = "application/vnd.google-apps.folder"

    def __init__(self, credentials_file: str, parent_folder_id: str):
        """
        Initialize Google Drive client.

        Args:
            credentials_file: Path to service account JSON file
            parent_folder_id: ID of parent folder where client folders will be created
                Get from: Open folder in Drive > URL contains /folders/<ID>
        """
        if not credentials_file:
            raise ValueError(
                "Google Drive credentials file path is required. "
                "Set GOOGLE_SERVICE_CREDENTIALS_FILE in Doppler"
            )

        if not parent_folder_id:
            raise ValueError(
                "Parent folder ID is required. "
                "Set GOOGLE_DRIVE_PARENT_FOLDER_ID in Doppler"
            )

        self.parent_folder_id = parent_folder_id

        # Build credentials from file
        credentials = service_account.Credentials.from_service_account_file(
            credentials_file,
            scopes=SCOPES,
        )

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

def _get_credentials() -> tuple[str, bool]:
    """
    Get Google service account credentials from environment.

    Supports two modes:
    1. File path (GOOGLE_SERVICE_CREDENTIALS_FILE): Path to JSON file
    2. JSON string (GOOGLE_SERVICE_ACCOUNT_JSON): Inline JSON from Doppler

    Returns:
        Tuple of (credentials_source, is_json_string)
        - If file path: (path, False)
        - If JSON string: (json_string, True)

    Raises:
        ValueError: If no credentials configured
    """
    import os
    from pathlib import Path

    # Priority 1: Check for file path
    file_path = os.environ.get("GOOGLE_SERVICE_CREDENTIALS_FILE", "")
    if file_path:
        path = Path(file_path)
        if path.exists():
            return str(path), False
        # File specified but doesn't exist - continue to check JSON string

    # Priority 2: Check for JSON string (Doppler style)
    json_string = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    if json_string:
        return json_string, True

    # Neither configured
    raise ValueError(
        "Google service account credentials not configured. "
        "Set GOOGLE_SERVICE_CREDENTIALS_FILE (path) or "
        "GOOGLE_SERVICE_ACCOUNT_JSON (JSON string) in environment."
    )


def _create_credentials_from_json_string(json_string: str):
    """Create credentials object from JSON string."""
    credentials = service_account.Credentials.from_service_account_info(
        json.loads(json_string),
        scopes=SCOPES,
    )
    return credentials


def create_drive_client(
    credentials_file: str = None,
    credentials_json: str = None,
    parent_folder_id: str = None,
    use_mock: bool = None,
) -> GoogleDriveClient:
    """
    Create Google Drive client from config or explicit parameters.

    Args:
        credentials_file: Optional explicit path to service account JSON
        credentials_json: Optional JSON string for service account
        parent_folder_id: Optional explicit folder ID (uses config if not provided)
        use_mock: Force mock client (True), real client (False), or auto-detect (None)

    Returns:
        Configured GoogleDriveClient instance (or MockGoogleDriveClient if mock mode)

    Note:
        Gracefully falls back to MockGoogleDriveClient when credentials
        aren't configured. This enables WF-07 to work in local development
        without requiring Doppler secrets for every test run (P#1: Defensive Programming).
    """
    import os

    # Check for explicit mock mode
    if use_mock is None:
        use_mock = os.environ.get("DRIVE_USE_MOCK", "").lower() in ("true", "1", "yes")

    if use_mock:
        logger.info("Using mock Drive client (DRIVE_USE_MOCK=true)")
        return MockGoogleDriveClient()

    # Get parent folder ID from environment
    if parent_folder_id is None:
        parent_folder_id = os.environ.get("GOOGLE_DRIVE_PARENT_FOLDER_ID", "")

    # If explicit credentials provided, use them
    if credentials_file:
        if not parent_folder_id:
            logger.warning("GOOGLE_DRIVE_PARENT_FOLDER_ID not set, using mock client")
            return MockGoogleDriveClient()
        return GoogleDriveClient(
            credentials_file=credentials_file,
            parent_folder_id=parent_folder_id,
        )

    if credentials_json:
        if not parent_folder_id:
            logger.warning("GOOGLE_DRIVE_PARENT_FOLDER_ID not set, using mock client")
            return MockGoogleDriveClient()
        return GoogleDriveClientFromJson(
            credentials_json=credentials_json,
            parent_folder_id=parent_folder_id,
        )

    # Auto-detect from environment with graceful fallback
    try:
        creds_source, is_json = _get_credentials()

        if not parent_folder_id:
            logger.warning(
                "Google credentials found but GOOGLE_DRIVE_PARENT_FOLDER_ID not set. "
                "Using mock client. Set folder ID in Doppler for real Drive access."
            )
            return MockGoogleDriveClient()

        if is_json:
            return GoogleDriveClientFromJson(
                credentials_json=creds_source,
                parent_folder_id=parent_folder_id,
            )
        else:
            return GoogleDriveClient(
                credentials_file=creds_source,
                parent_folder_id=parent_folder_id,
            )
    except ValueError as e:
        # Graceful fallback: use mock when credentials not configured
        logger.warning(
            f"Google credentials not configured, using mock client. "
            f"For real Drive: run with 'doppler run --'. Error: {e}"
        )
        return MockGoogleDriveClient()


class GoogleDriveClientFromJson(GoogleDriveClient):
    """
    Google Drive client initialized from JSON string instead of file.

    Used when credentials are stored in Doppler as JSON string.
    """

    def __init__(self, credentials_json: str, parent_folder_id: str):
        """
        Initialize from JSON string.

        Args:
            credentials_json: Service account JSON as string
            parent_folder_id: ID of parent folder
        """
        if not credentials_json:
            raise ValueError(
                "Google Drive credentials JSON is required. "
                "Set GOOGLE_SERVICE_ACCOUNT_JSON in Doppler"
            )

        if not parent_folder_id:
            raise ValueError(
                "Parent folder ID is required. "
                "Set GOOGLE_DRIVE_PARENT_FOLDER_ID in Doppler"
            )

        self.parent_folder_id = parent_folder_id

        # Build credentials from JSON string
        credentials = service_account.Credentials.from_service_account_info(
            json.loads(credentials_json),
            scopes=SCOPES,
        )

        # Build Drive API service
        self._service = build("drive", "v3", credentials=credentials)
