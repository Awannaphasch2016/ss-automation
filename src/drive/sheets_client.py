"""
Google Sheets API Client

Creates and populates deliverables spreadsheets in Google Drive.
Reference: https://developers.google.com/sheets/api/reference/rest

Authentication: Service Account with domain-wide delegation or folder sharing
Rate limits: 100 requests/100 seconds per user
"""

import logging
from typing import Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# Google Sheets API scopes
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class MockGoogleSheetsClient:
    """
    Mock Google Sheets client for local testing when Sheets API is not enabled.

    Returns fake spreadsheet IDs and URLs. Use for development/testing only.
    """

    def __init__(self):
        import uuid
        self._mock_id_counter = 0
        logger.warning("Using MockGoogleSheetsClient - Sheets API calls will be simulated")

    def _generate_mock_id(self) -> str:
        import uuid
        return f"mock_{uuid.uuid4().hex[:12]}"

    def health_check(self) -> bool:
        return True

    def create_spreadsheet(self, title: str, parent_folder_id: Optional[str] = None) -> dict:
        mock_id = self._generate_mock_id()
        logger.info(f"[MOCK] Created spreadsheet: {title} ({mock_id})")
        return {
            "spreadsheet_id": mock_id,
            "spreadsheet_url": f"https://docs.google.com/spreadsheets/d/{mock_id}/edit",
        }

    def add_rows(self, spreadsheet_id: str, values: list[list], sheet_name: str = "Sheet1", start_row: int = 1) -> int:
        logger.info(f"[MOCK] Added {len(values)} rows to {spreadsheet_id}")
        return len(values)

    def append_rows(self, spreadsheet_id: str, values: list[list], sheet_name: str = "Sheet1") -> int:
        logger.info(f"[MOCK] Appended {len(values)} rows to {spreadsheet_id}")
        return len(values)

    def create_tracker(self, client_name: str, parent_folder_id: Optional[str] = None) -> dict:
        result = self.create_spreadsheet(f"{client_name} - Progress Tracker", parent_folder_id)
        logger.info(f"[MOCK] Created tracker for {client_name}")
        return result

    def append_tracker_row(self, spreadsheet_id: str, step: str, status: str = "In Progress",
                          details: str = "", data_link: str = "-", timestamp: Optional[str] = None) -> dict:
        logger.info(f"[MOCK] Appended tracker row: {step} -> {status}")
        return {"updated_rows": 1}

    def create_deliverables_sheet(self, client_name: str, parent_folder_id: str, deliverables: list[dict]) -> dict:
        result = self.create_spreadsheet(f"{client_name} - Deliverables", parent_folder_id)
        logger.info(f"[MOCK] Created deliverables sheet with {len(deliverables)} items")
        return result

    def init_tracker_headers(self, spreadsheet_id: str) -> dict:
        """Initialize tracker headers (no-op in mock mode)."""
        logger.info(f"[MOCK] Initialized headers for tracker {spreadsheet_id}")
        return {"success": True}


class GoogleSheetsClient:
    """
    Google Sheets API Client for spreadsheet management.

    Usage:
        client = GoogleSheetsClient(credentials_file="/path/to/service-account.json")

        result = client.create_deliverables_sheet(
            client_name="Acme Corp",
            parent_folder_id="...",
            deliverables=[
                {"name": "Landing Page", "type": "Website", "url": "https://...", "status": "Completed"}
            ]
        )

        print(f"Spreadsheet: {result['spreadsheet_url']}")
    """

    def __init__(self, credentials_file: str):
        """
        Initialize Google Sheets client.

        Args:
            credentials_file: Path to service account JSON file
        """
        if not credentials_file:
            raise ValueError(
                "Google Sheets credentials file path is required. "
                "Set GOOGLE_SERVICE_CREDENTIALS_FILE in Doppler"
            )

        # Build credentials from file
        credentials = service_account.Credentials.from_service_account_file(
            credentials_file,
            scopes=SCOPES,
        )

        # Build Sheets API service
        self._sheets_service = build("sheets", "v4", credentials=credentials)

        # Build Drive API service (for moving files)
        self._drive_service = build("drive", "v3", credentials=credentials)

    def health_check(self) -> bool:
        """Verify API connectivity by checking Sheets API access."""
        try:
            # Simple API call to verify connectivity
            self._sheets_service.spreadsheets().get(
                spreadsheetId="1"  # Will fail but proves API is accessible
            ).execute()
        except HttpError as e:
            if e.resp.status == 404:
                # 404 is expected - means API is working
                return True
            logger.error(f"Sheets health check failed: {e}")
            return False
        except Exception as e:
            logger.error(f"Sheets health check failed: {e}")
            return False
        return True

    def create_spreadsheet(
        self,
        title: str,
        parent_folder_id: Optional[str] = None,
    ) -> dict:
        """
        Create a new spreadsheet.

        Args:
            title: Spreadsheet title
            parent_folder_id: Optional folder ID to move spreadsheet into

        Returns:
            Dict with spreadsheet_id and spreadsheet_url
        """
        # Create spreadsheet
        spreadsheet = self._sheets_service.spreadsheets().create(
            body={"properties": {"title": title}}
        ).execute()

        spreadsheet_id = spreadsheet["spreadsheetId"]
        spreadsheet_url = spreadsheet["spreadsheetUrl"]

        logger.info(f"Created spreadsheet: {title} ({spreadsheet_id})")

        # Move to parent folder if specified
        if parent_folder_id:
            self._move_to_folder(spreadsheet_id, parent_folder_id)

        return {
            "spreadsheet_id": spreadsheet_id,
            "spreadsheet_url": spreadsheet_url,
        }

    def _move_to_folder(self, file_id: str, folder_id: str) -> None:
        """Move a file to a specific folder."""
        # Get current parents
        file = self._drive_service.files().get(
            fileId=file_id,
            fields="parents"
        ).execute()
        previous_parents = ",".join(file.get("parents", []))

        # Move to new folder
        self._drive_service.files().update(
            fileId=file_id,
            addParents=folder_id,
            removeParents=previous_parents,
            fields="id,parents"
        ).execute()

        logger.info(f"Moved file {file_id} to folder {folder_id}")

    def add_rows(
        self,
        spreadsheet_id: str,
        values: list[list],
        sheet_name: str = "Sheet1",
        start_row: int = 1,
    ) -> int:
        """
        Add rows to a spreadsheet.

        Args:
            spreadsheet_id: Target spreadsheet ID
            values: 2D array of values
            sheet_name: Target sheet name
            start_row: Starting row (1-indexed)

        Returns:
            Number of rows added
        """
        range_name = f"{sheet_name}!A{start_row}"

        result = self._sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            body={"values": values}
        ).execute()

        updated_rows = result.get("updatedRows", 0)
        logger.info(f"Added {updated_rows} rows to {spreadsheet_id}")

        return updated_rows

    def append_rows(
        self,
        spreadsheet_id: str,
        values: list[list],
        sheet_name: str = "Sheet1",
    ) -> int:
        """
        Append rows to end of existing data in a spreadsheet.

        Args:
            spreadsheet_id: Target spreadsheet ID
            values: 2D array of values to append
            sheet_name: Target sheet name

        Returns:
            Number of rows appended
        """
        range_name = f"{sheet_name}!A:Z"  # Full range for append

        result = self._sheets_service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": values}
        ).execute()

        updates = result.get("updates", {})
        updated_rows = updates.get("updatedRows", 0)
        logger.info(f"Appended {updated_rows} rows to {spreadsheet_id}")

        return updated_rows

    def create_tracker(
        self,
        client_name: str,
        parent_folder_id: Optional[str] = None,
    ) -> dict:
        """
        Create a progress tracker spreadsheet for WF-07.

        Args:
            client_name: Client name for sheet title
            parent_folder_id: Optional folder to place spreadsheet in

        Returns:
            Dict with spreadsheet_id and spreadsheet_url
        """
        from datetime import datetime

        # Create spreadsheet
        title = f"{client_name} - Progress Tracker ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
        result = self.create_spreadsheet(title, parent_folder_id)

        # Rename default sheet to "Progress"
        spreadsheet_id = result["spreadsheet_id"]
        self._sheets_service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={
                "requests": [{
                    "updateSheetProperties": {
                        "properties": {
                            "sheetId": 0,
                            "title": "Progress"
                        },
                        "fields": "title"
                    }
                }]
            }
        ).execute()

        # Add headers
        headers = ["Step", "Status", "Timestamp", "Details", "Data_Link"]
        self.add_rows(spreadsheet_id, [headers], sheet_name="Progress", start_row=1)

        logger.info(f"Created tracker: {title} ({spreadsheet_id})")

        return result

    def append_tracker_row(
        self,
        spreadsheet_id: str,
        step: str,
        status: str = "In Progress",
        details: str = "",
        data_link: str = "-",
        timestamp: Optional[str] = None,
    ) -> dict:
        """
        Append a progress row to a tracker spreadsheet.

        Args:
            spreadsheet_id: Tracker spreadsheet ID
            step: Step name (e.g., "Step 1: Client Brief")
            status: Status (e.g., "Complete", "In Progress")
            details: Additional details
            data_link: Link to output data
            timestamp: Optional timestamp (auto-generated if not provided)

        Returns:
            Dict with updated_rows count
        """
        from datetime import datetime

        if timestamp is None:
            timestamp = datetime.now().isoformat()

        row = [step, status, timestamp, details, data_link]
        updated = self.append_rows(spreadsheet_id, [row], sheet_name="Progress")

        return {"updated_rows": updated}

    def init_tracker_headers(self, spreadsheet_id: str) -> dict:
        """
        Initialize headers for a tracker spreadsheet.

        Sets headers in row 1: Step, Status, Timestamp, Details, Data_Link

        Args:
            spreadsheet_id: Tracker spreadsheet ID

        Returns:
            Dict with success status
        """
        headers = ["Step", "Status", "Timestamp", "Details", "Data_Link"]
        self.add_rows(spreadsheet_id, [headers], sheet_name="Progress", start_row=1)
        logger.info(f"Initialized headers for tracker {spreadsheet_id}")
        return {"success": True}

    def create_deliverables_sheet(
        self,
        client_name: str,
        parent_folder_id: str,
        deliverables: list[dict],
    ) -> dict:
        """
        Create a deliverables spreadsheet with header and data.

        Args:
            client_name: Client name for sheet title
            parent_folder_id: Folder to place spreadsheet in
            deliverables: List of dicts with name, type, url, status keys

        Returns:
            Dict with spreadsheet_id and spreadsheet_url
        """
        from datetime import datetime

        # Create spreadsheet
        title = f"{client_name} - Deliverables ({datetime.now().strftime('%Y-%m-%d')})"
        result = self.create_spreadsheet(title, parent_folder_id)

        # Prepare data
        header = ["Name", "Type", "URL", "Status", "Date"]
        rows = [header]

        for d in deliverables:
            rows.append([
                d.get("name", ""),
                d.get("type", ""),
                d.get("url", ""),
                d.get("status", "Completed"),
                datetime.now().strftime("%Y-%m-%d"),
            ])

        # Add data
        self.add_rows(result["spreadsheet_id"], rows)

        return result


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
    """
    import os
    from pathlib import Path

    # Priority 1: Check for file path
    file_path = os.environ.get("GOOGLE_SERVICE_CREDENTIALS_FILE", "")
    if file_path:
        path = Path(file_path)
        if path.exists():
            return str(path), False

    # Priority 2: Check for JSON string (Doppler style)
    json_string = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    if json_string:
        return json_string, True

    raise ValueError(
        "Google service account credentials not configured. "
        "Set GOOGLE_SERVICE_CREDENTIALS_FILE (path) or "
        "GOOGLE_SERVICE_ACCOUNT_JSON (JSON string) in environment."
    )


class GoogleSheetsClientFromJson(GoogleSheetsClient):
    """Google Sheets client initialized from JSON string."""

    def __init__(self, credentials_json: str):
        """Initialize from JSON string."""
        import json

        if not credentials_json:
            raise ValueError("Google Sheets credentials JSON is required.")

        # Build credentials from JSON string
        credentials = service_account.Credentials.from_service_account_info(
            json.loads(credentials_json),
            scopes=SCOPES,
        )

        # Build Sheets API service
        self._sheets_service = build("sheets", "v4", credentials=credentials)
        # Build Drive API service (for moving files)
        self._drive_service = build("drive", "v3", credentials=credentials)


def create_sheets_client(
    credentials_file: str = None,
    credentials_json: str = None,
    use_mock: bool = None,
) -> GoogleSheetsClient:
    """
    Create Google Sheets client from config or explicit parameters.

    Args:
        credentials_file: Optional explicit path to service account JSON
        credentials_json: Optional JSON string for service account
        use_mock: Force mock client (True), real client (False), or auto-detect (None)

    Returns:
        Configured GoogleSheetsClient instance (or MockGoogleSheetsClient if mock mode)

    Note:
        Gracefully falls back to MockGoogleSheetsClient when credentials
        aren't configured. This enables WF-07 to work in local development
        without requiring Doppler secrets for every test run (P#1: Defensive Programming).
    """
    import os

    # Check for explicit mock mode
    if use_mock is None:
        use_mock = os.environ.get("SHEETS_USE_MOCK", "").lower() in ("true", "1", "yes")

    if use_mock:
        logger.info("Using mock Sheets client (SHEETS_USE_MOCK=true)")
        return MockGoogleSheetsClient()

    # If explicit credentials provided, use them
    if credentials_file:
        return GoogleSheetsClient(credentials_file=credentials_file)

    if credentials_json:
        return GoogleSheetsClientFromJson(credentials_json=credentials_json)

    # Auto-detect from environment with graceful fallback
    try:
        creds_source, is_json = _get_credentials()

        if is_json:
            return GoogleSheetsClientFromJson(credentials_json=creds_source)
        else:
            return GoogleSheetsClient(credentials_file=creds_source)
    except ValueError as e:
        # Graceful fallback: use mock when credentials not configured
        # This enables local development without Doppler (P#1: Defensive Programming)
        logger.warning(
            f"Google credentials not configured, using mock client. "
            f"For real Sheets: run with 'doppler run --'. Error: {e}"
        )
        return MockGoogleSheetsClient()
