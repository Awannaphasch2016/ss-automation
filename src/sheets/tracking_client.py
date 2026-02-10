"""
Tracking Sheet Client

Creates and manages tracking sheets for client projects using Google Sheets API.
Uses the same service account as Google Drive integration.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import gspread
from google.oauth2 import service_account

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


@dataclass
class CreatedSheet:
    """Result of creating a tracking sheet."""
    sheet_id: str
    sheet_name: str
    url: str
    config_populated: bool


class TrackingSheetClient:
    """
    Google Sheets client for creating and managing tracking sheets.

    Usage:
        client = TrackingSheetClient(
            credentials_file="/path/to/service-account.json",
            folder_id="..."
        )

        # Create tracking sheet for client
        result = client.create_tracking_sheet(
            client_name="Acme Corp",
            service_type="WEB_B2B",
            owner_name="John Doe",
            owner_email="john@agency.com",
        )

        print(f"Created: {result.sheet_name}")
        print(f"URL: {result.url}")
    """

    def __init__(self, credentials_file: str, folder_id: str):
        """
        Initialize tracking sheet client.

        Args:
            credentials_file: Path to service account JSON file
            folder_id: Google Drive folder ID where sheets will be created
        """
        if not credentials_file:
            raise ValueError("Google credentials file path is required.")

        if not folder_id:
            raise ValueError("Folder ID is required for sheet creation.")

        self.folder_id = folder_id

        # Build credentials from file
        credentials = service_account.Credentials.from_service_account_file(
            credentials_file,
            scopes=SCOPES,
        )

        # Initialize gspread client
        self._client = gspread.authorize(credentials)

    def health_check(self) -> bool:
        """Verify API connectivity."""
        try:
            # Try to list spreadsheets (this validates credentials)
            self._client.list_spreadsheet_files(folder_id=self.folder_id)
            logger.info("Sheets health check passed")
            return True
        except Exception as e:
            logger.error(f"Sheets health check failed: {e}")
            return False

    def create_tracking_sheet(
        self,
        client_name: str,
        service_type: str,
        owner_name: Optional[str] = None,
        owner_email: Optional[str] = None,
        deal_url: Optional[str] = None,
        clickup_url: Optional[str] = None,
        drive_url: Optional[str] = None,
    ) -> CreatedSheet:
        """
        Create a tracking sheet for a client project.

        Creates a new spreadsheet with:
        - Config tab: Client metadata
        - Metrics tab: For tracking KPIs
        - Timeline tab: Project milestones

        Args:
            client_name: Client/company name
            service_type: Service type (WEB_B2B, LEADGEN_FUNNEL, etc.)
            owner_name: Project owner name
            owner_email: Project owner email
            deal_url: CRM deal URL
            clickup_url: ClickUp project URL
            drive_url: Google Drive folder URL

        Returns:
            CreatedSheet with sheet info
        """
        sheet_name = f"{client_name} - Tracking Sheet"
        logger.info(f"Creating tracking sheet: {sheet_name}")

        # Create new spreadsheet in folder
        spreadsheet = self._client.create(sheet_name, folder_id=self.folder_id)
        sheet_id = spreadsheet.id
        sheet_url = spreadsheet.url

        logger.info(f"Created spreadsheet: {sheet_id}")

        # Get the default sheet and rename to "Config"
        config_sheet = spreadsheet.sheet1
        config_sheet.update_title("Config")

        # Populate config tab
        config_data = [
            ["CLIENT CONFIGURATION", ""],
            ["", ""],
            ["Client Name", client_name],
            ["Service Type", service_type],
            ["Project Owner", owner_name or ""],
            ["Owner Email", owner_email or ""],
            ["", ""],
            ["LINKED RESOURCES", ""],
            ["CRM Deal", deal_url or ""],
            ["ClickUp Project", clickup_url or ""],
            ["Google Drive", drive_url or ""],
            ["", ""],
            ["METADATA", ""],
            ["Created", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")],
            ["Status", "Active"],
        ]

        config_sheet.update("A1:B15", config_data)

        # Format header rows
        config_sheet.format("A1", {"textFormat": {"bold": True, "fontSize": 14}})
        config_sheet.format("A8", {"textFormat": {"bold": True, "fontSize": 14}})
        config_sheet.format("A13", {"textFormat": {"bold": True, "fontSize": 14}})

        # Set column widths
        config_sheet.set_basic_filter()

        logger.info("Populated Config tab")

        # Create Metrics tab
        metrics_sheet = spreadsheet.add_worksheet(title="Metrics", rows=100, cols=20)
        metrics_header = [
            ["Date", "Metric", "Value", "Notes"],
        ]
        metrics_sheet.update("A1:D1", metrics_header)
        metrics_sheet.format("A1:D1", {"textFormat": {"bold": True}})
        logger.info("Created Metrics tab")

        # Create Timeline tab
        timeline_sheet = spreadsheet.add_worksheet(title="Timeline", rows=50, cols=10)
        timeline_header = [
            ["Milestone", "Target Date", "Actual Date", "Status", "Notes"],
        ]
        timeline_data = [
            timeline_header[0],
            ["Project Kickoff", "", "", "Pending", ""],
            ["Onboarding Call", "", "", "Pending", ""],
            ["Brief Completed", "", "", "Pending", ""],
            ["Copy Approved", "", "", "Pending", ""],
            ["Design Approved", "", "", "Pending", ""],
            ["Launch", "", "", "Pending", ""],
        ]
        timeline_sheet.update("A1:E7", timeline_data)
        timeline_sheet.format("A1:E1", {"textFormat": {"bold": True}})
        logger.info("Created Timeline tab")

        return CreatedSheet(
            sheet_id=sheet_id,
            sheet_name=sheet_name,
            url=sheet_url,
            config_populated=True,
        )

    def list_sheets(self) -> list[dict]:
        """List all spreadsheets in the folder."""
        files = self._client.list_spreadsheet_files(folder_id=self.folder_id)
        return [{"id": f["id"], "name": f["name"]} for f in files]


# =============================================================================
# Factory function
# =============================================================================

def _get_credentials_file_path() -> str:
    """
    Get Google service account credentials file path from environment.

    Environment variable:
        GOOGLE_SERVICE_CREDENTIALS_FILE: Absolute path to service account JSON file

    Returns:
        Path to service account JSON file

    Raises:
        ValueError: If GOOGLE_SERVICE_CREDENTIALS_FILE not set or file doesn't exist
    """
    import os
    from pathlib import Path

    file_path = os.environ.get("GOOGLE_SERVICE_CREDENTIALS_FILE")
    if not file_path:
        raise ValueError(
            "GOOGLE_SERVICE_CREDENTIALS_FILE not configured. "
            "Set it in Doppler to point to service account JSON file."
        )

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Google service account file not found: {file_path}. "
            "Verify file exists and path is correct in Doppler."
        )

    return str(path)


def create_tracking_client(
    credentials_file: str = None,
    folder_id: str = None,
) -> TrackingSheetClient:
    """
    Create tracking sheet client from config or explicit parameters.

    Args:
        credentials_file: Optional explicit path to service account JSON
        folder_id: Optional explicit folder ID

    Returns:
        Configured TrackingSheetClient instance
    """
    import os

    if credentials_file is None:
        credentials_file = _get_credentials_file_path()

    if folder_id is None:
        folder_id = os.environ.get("GOOGLE_DRIVE_PARENT_FOLDER_ID", "")
        if not folder_id:
            raise ValueError(
                "GOOGLE_DRIVE_PARENT_FOLDER_ID not configured. "
                "Set in config/fulfillment.yaml under accounts.google.drive_parent_folder_id"
            )

    return TrackingSheetClient(
        credentials_file=credentials_file,
        folder_id=folder_id,
    )
