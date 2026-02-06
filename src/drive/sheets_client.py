"""
Google Sheets API Client

Creates and populates deliverables spreadsheets in Google Drive.
Reference: https://developers.google.com/sheets/api/reference/rest

Authentication: OAuth 2.0 with user consent (spreadsheets owned by user account)
Rate limits: 100 requests/100 seconds per user

Setup:
    1. Run: python scripts/google_oauth_setup.py
    2. Login with your Google account
    3. Token saved to Doppler as GOOGLE_OAUTH_TOKEN
"""

import json
import logging
import os
from typing import Optional

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# Google Sheets API scopes
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class GoogleSheetsClient:
    """
    Google Sheets API Client for spreadsheet management.

    Uses OAuth credentials so spreadsheets are owned by your Google account.

    Usage:
        # Factory function handles OAuth token loading
        client = create_sheets_client()

        result = client.create_deliverables_sheet(
            client_name="Acme Corp",
            parent_folder_id="...",
            deliverables=[
                {"name": "Landing Page", "type": "Website", "url": "https://...", "status": "Completed"}
            ]
        )

        print(f"Spreadsheet: {result['spreadsheet_url']}")
    """

    def __init__(self, credentials: Credentials):
        """
        Initialize Google Sheets client with OAuth credentials.

        Args:
            credentials: OAuth Credentials object
        """
        if not credentials:
            raise ValueError(
                "Google OAuth credentials required. "
                "Run: python scripts/google_oauth_setup.py"
            )

        self._credentials = credentials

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


def create_sheets_client() -> GoogleSheetsClient:
    """
    Create Google Sheets client using OAuth credentials.

    OAuth token is loaded from Doppler (GOOGLE_OAUTH_TOKEN).
    Spreadsheets created will be owned by your Google account.

    Returns:
        Configured GoogleSheetsClient instance

    Raises:
        ValueError: If OAuth token not configured

    Setup:
        1. Run: python scripts/google_oauth_setup.py
        2. Login with your Google account
        3. Token is saved to Doppler automatically
    """
    # Load OAuth credentials (fail fast if not configured)
    credentials = _load_oauth_credentials()

    return GoogleSheetsClient(credentials=credentials)
