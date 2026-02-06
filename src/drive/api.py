"""
REST API for Google Drive Archival

Fulfillment Pipeline Architecture:
- Python orchestrates all steps via pipeline_runner.py
- FastAPI endpoints for individual step testing
- Google Sheets tracking for progress visibility

Endpoints:
- POST /archive - Create client folder structure and deliverables sheet
- GET /health - Health check for Drive API connectivity
- POST /tracker/create - Create progress tracker spreadsheet
- POST /tracker/append - Append row to tracker
"""

import logging
import os
from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.drive.drive_client import create_drive_client, GoogleDriveClient
from src.drive.sheets_client import create_sheets_client, GoogleSheetsClient

logger = logging.getLogger(__name__)

# Create router for mounting in main app
router = APIRouter(prefix="/drive", tags=["drive"])


# =============================================================================
# Request/Response Models
# =============================================================================

class DeliverableItem(BaseModel):
    """Single deliverable item for the spreadsheet."""
    name: str = Field(..., description="Deliverable name")
    type: str = Field(..., description="Type (e.g., 'Landing Page', 'Proposal')")
    url: str = Field(..., description="URL to the deliverable")
    status: str = Field(default="Completed", description="Delivery status")


class ArchiveRequest(BaseModel):
    """Request to archive a client fulfillment."""
    client_name: str = Field(..., description="Client/company name")
    service_type: str = Field(
        default="NEW_BUSINESS",
        description="Service type for folder template (WEB_B2B, LEADGEN_FUNNEL, NEW_BUSINESS)"
    )
    fulfillment_name: Optional[str] = Field(
        default=None,
        description="Subfolder name for this fulfillment (default: auto-generated)"
    )
    deliverables: list[DeliverableItem] = Field(
        default_factory=list,
        description="List of deliverables to add to spreadsheet"
    )


class ArchiveResponse(BaseModel):
    """Response from archive operation."""
    success: bool
    client_name: str
    client_folder_id: str
    client_folder_url: str
    fulfillment_folder_id: str
    fulfillment_folder_url: str
    spreadsheet_id: Optional[str] = None
    spreadsheet_url: Optional[str] = None
    subfolders_created: dict[str, str] = Field(default_factory=dict)
    error: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    drive_connected: bool
    sheets_connected: bool
    parent_folder_id: Optional[str] = None
    parent_folder_name: Optional[str] = None


# Tracker models (pipeline progress tracking)
class TrackerCreateRequest(BaseModel):
    """Request to create a progress tracker spreadsheet."""
    client_name: str = Field(..., description="Client/company name")
    parent_folder_id: Optional[str] = Field(
        default=None,
        description="Optional folder ID to place tracker in"
    )


class TrackerCreateResponse(BaseModel):
    """Response from tracker creation."""
    success: bool
    spreadsheet_id: str
    spreadsheet_url: str


class TrackerInitHeadersRequest(BaseModel):
    """Request to initialize tracker headers."""
    spreadsheet_id: str = Field(..., description="Tracker spreadsheet ID")


class TrackerInitHeadersResponse(BaseModel):
    """Response from tracker header initialization."""
    success: bool


class TrackerAppendRequest(BaseModel):
    """Request to append a row to tracker."""
    spreadsheet_id: str = Field(..., description="Tracker spreadsheet ID")
    step: str = Field(..., description="Step name (e.g., 'Step 1: Client Brief')")
    status: str = Field(default="In Progress", description="Status (e.g., 'Complete')")
    details: str = Field(default="", description="Additional details")
    data_link: str = Field(default="-", description="Link to output data")


class TrackerAppendResponse(BaseModel):
    """Response from tracker append."""
    success: bool
    updated_rows: int = 0


# =============================================================================
# Clients (lazy initialization)
# =============================================================================

_drive_client: Optional[GoogleDriveClient] = None
_sheets_client: Optional[GoogleSheetsClient] = None


def get_drive_client() -> GoogleDriveClient:
    """Get or create Drive client (lazy initialization)."""
    global _drive_client
    if _drive_client is None:
        _drive_client = create_drive_client()
    return _drive_client


def get_sheets_client() -> GoogleSheetsClient:
    """Get or create Sheets client (lazy initialization)."""
    global _sheets_client
    if _sheets_client is None:
        _sheets_client = create_sheets_client()
    return _sheets_client


# =============================================================================
# Endpoints
# =============================================================================

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Check Drive and Sheets API connectivity.

    Returns status of connections to Google APIs.
    """
    try:
        drive = get_drive_client()
        drive_ok = drive.health_check()

        parent_folder_id = drive.parent_folder_id if drive_ok else None
        parent_folder_name = None

        if drive_ok:
            try:
                # Get parent folder name
                result = drive._service.files().get(
                    fileId=drive.parent_folder_id,
                    fields="name"
                ).execute()
                parent_folder_name = result.get("name")
            except Exception:
                pass

        # Try sheets client
        try:
            sheets = get_sheets_client()
            sheets_ok = sheets.health_check()
        except Exception:
            sheets_ok = False

        return HealthResponse(
            status="healthy" if drive_ok and sheets_ok else "degraded",
            drive_connected=drive_ok,
            sheets_connected=sheets_ok,
            parent_folder_id=parent_folder_id,
            parent_folder_name=parent_folder_name,
        )

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            drive_connected=False,
            sheets_connected=False,
        )


@router.post("/archive", response_model=ArchiveResponse)
async def archive_fulfillment(request: ArchiveRequest):
    """
    Archive a client fulfillment to Google Drive.

    Creates:
    1. Client folder (if not exists) with service-type template
    2. Fulfillment subfolder with timestamp
    3. Deliverables spreadsheet with all links

    Consolidates folder and sheet creation into a single HTTP call.
    """
    try:
        drive = get_drive_client()
        sheets = get_sheets_client()

        logger.info(f"Archiving fulfillment for {request.client_name}")

        # Step 1: Create or find client folder
        # Search for existing client folder first
        client_folder = _find_or_create_client_folder(
            drive=drive,
            client_name=request.client_name,
            service_type=request.service_type,
        )

        # Step 2: Create fulfillment subfolder
        fulfillment_name = request.fulfillment_name or _generate_fulfillment_name()
        fulfillment_folder = drive.create_folder(
            name=fulfillment_name,
            parent_id=client_folder["id"],
        )

        logger.info(f"Created fulfillment folder: {fulfillment_name}")

        # Step 3: Create deliverables spreadsheet if we have deliverables
        spreadsheet_id = None
        spreadsheet_url = None

        if request.deliverables:
            sheet_result = sheets.create_deliverables_sheet(
                client_name=request.client_name,
                parent_folder_id=fulfillment_folder["id"],
                deliverables=[
                    {
                        "name": d.name,
                        "type": d.type,
                        "url": d.url,
                        "status": d.status,
                    }
                    for d in request.deliverables
                ],
            )
            spreadsheet_id = sheet_result.get("spreadsheet_id")
            spreadsheet_url = sheet_result.get("spreadsheet_url")
            logger.info(f"Created deliverables sheet: {spreadsheet_id}")

        return ArchiveResponse(
            success=True,
            client_name=request.client_name,
            client_folder_id=client_folder["id"],
            client_folder_url=client_folder.get("webViewLink", f"https://drive.google.com/drive/folders/{client_folder['id']}"),
            fulfillment_folder_id=fulfillment_folder["id"],
            fulfillment_folder_url=fulfillment_folder.get("webViewLink", f"https://drive.google.com/drive/folders/{fulfillment_folder['id']}"),
            spreadsheet_id=spreadsheet_id,
            spreadsheet_url=spreadsheet_url,
            subfolders_created=client_folder.get("subfolders", {}),
        )

    except ValueError as e:
        # Configuration errors
        logger.error(f"Configuration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    except Exception as e:
        logger.error(f"Archive failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Tracker Endpoints (Pipeline Progress Tracking)
# =============================================================================

@router.post("/tracker/create", response_model=TrackerCreateResponse)
async def create_tracker(request: TrackerCreateRequest):
    """
    Create or return a progress tracker spreadsheet for pipeline tracking.

    Master Tracker Mode (recommended for service accounts):
    - If WF07_MASTER_TRACKER_ID is set, returns the pre-existing shared spreadsheet
    - This bypasses service account 0 GB quota limitation
    - All clients' data appends to the same spreadsheet (filter by Client column)

    Create Mode (requires OAuth or full quota):
    - Creates a new spreadsheet per client
    - "Progress" sheet with headers: Step, Status, Timestamp, Details, Data_Link

    Called by pipeline_runner.py Step 0b to create progress tracker.
    """
    try:
        # Check for Master Tracker mode first
        master_tracker_id = os.environ.get("WF07_MASTER_TRACKER_ID")
        if master_tracker_id:
            logger.info(f"Using master tracker {master_tracker_id} for {request.client_name}")
            return TrackerCreateResponse(
                success=True,
                spreadsheet_id=master_tracker_id,
                spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{master_tracker_id}/edit",
            )

        # Fallback: Create new tracker (requires OAuth or full quota)
        sheets = get_sheets_client()

        logger.info(f"Creating tracker for {request.client_name}")

        result = sheets.create_tracker(
            client_name=request.client_name,
            parent_folder_id=request.parent_folder_id,
        )

        return TrackerCreateResponse(
            success=True,
            spreadsheet_id=result["spreadsheet_id"],
            spreadsheet_url=result["spreadsheet_url"],
        )

    except Exception as e:
        logger.error(f"Tracker creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tracker/init-headers", response_model=TrackerInitHeadersResponse)
async def init_tracker_headers(request: TrackerInitHeadersRequest):
    """
    Initialize headers for a tracker spreadsheet.

    Sets headers: Step, Status, Timestamp, Details, Data_Link

    Initialize headers for tracker spreadsheet.
    """
    try:
        sheets = get_sheets_client()

        logger.info(f"Initializing headers for tracker {request.spreadsheet_id}")

        result = sheets.init_tracker_headers(
            spreadsheet_id=request.spreadsheet_id,
        )

        return TrackerInitHeadersResponse(success=True)

    except Exception as e:
        logger.error(f"Tracker init headers failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tracker/append", response_model=TrackerAppendResponse)
async def append_tracker_row(request: TrackerAppendRequest):
    """
    Append a progress row to a tracker spreadsheet.

    Called by pipeline_runner.py after each step to track progress.
    """
    try:
        sheets = get_sheets_client()

        logger.info(f"Appending to tracker {request.spreadsheet_id}: {request.step}")

        result = sheets.append_tracker_row(
            spreadsheet_id=request.spreadsheet_id,
            step=request.step,
            status=request.status,
            details=request.details,
            data_link=request.data_link,
        )

        return TrackerAppendResponse(
            success=True,
            updated_rows=result.get("updated_rows", 0),
        )

    except Exception as e:
        logger.error(f"Tracker append failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Helper Functions
# =============================================================================

def _find_or_create_client_folder(
    drive: GoogleDriveClient,
    client_name: str,
    service_type: str,
) -> dict:
    """
    Find existing client folder or create new one.

    Returns dict with id, name, webViewLink, and subfolders (if created).
    """
    # Search for existing folder
    existing_folders = drive.list_folders()

    for folder in existing_folders:
        if folder["name"] == client_name:
            logger.info(f"Found existing client folder: {client_name}")
            return folder

    # Create new client folder with structure
    logger.info(f"Creating new client folder: {client_name} ({service_type})")
    structure = drive.create_client_folder(client_name, service_type)

    return {
        "id": structure.root_folder_id,
        "name": structure.root_folder_name,
        "webViewLink": structure.url,
        "subfolders": structure.subfolders,
    }


def _generate_fulfillment_name() -> str:
    """Generate timestamped fulfillment folder name."""
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d")
    return f"Fulfillment {timestamp}"
