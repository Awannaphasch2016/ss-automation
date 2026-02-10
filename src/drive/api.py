"""
REST API for Google Drive Archival

Fulfillment Pipeline Architecture:
- Python orchestrates all steps via pipeline_runner.py
- FastAPI endpoints for individual step testing
- Google Sheets tracking for progress visibility

Endpoints:
- POST /archive - Create client folder structure and deliverables sheet
- POST /health - Health check for Drive API connectivity (requires client_id)
- POST /tracker/create - Create progress tracker spreadsheet
- POST /tracker/append - Append row to tracker
"""

import logging
import os
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src.drive.drive_client import GoogleDriveClient
from src.multi_tenant.client_factory import build_drive_client, build_sheets_client
from src.multi_tenant.models import ClientCredentials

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
    client_id: str = Field(..., description="Client identifier for credential resolution")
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
    client_id: str = Field(..., description="Client identifier for credential resolution")
    spreadsheet_id: str = Field(..., description="Tracker spreadsheet ID")


class TrackerInitHeadersResponse(BaseModel):
    """Response from tracker header initialization."""
    success: bool


class TrackerAppendRequest(BaseModel):
    """Request to append a row to tracker."""
    client_id: str = Field(..., description="Client identifier for credential resolution")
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
# Credential resolution helper
# =============================================================================

def _get_client_creds(request: Request, client_id: str) -> ClientCredentials:
    """Resolve ClientCredentials from app.state.client_store."""
    client_store = getattr(request.app.state, "client_store", None)
    if client_store is None:
        raise HTTPException(
            status_code=500,
            detail="ClientStore not initialized. Check CLIENT_SECRETS_ENCRYPTION_KEY.",
        )
    try:
        return client_store.get_credentials(client_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# Endpoints
# =============================================================================

@router.post("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """
    Check Drive and Sheets API connectivity for a specific client.

    Request body:
    - client_id: Client identifier (required)
    """
    body = await request.json()
    client_id = body.get("client_id")
    if not client_id:
        raise HTTPException(status_code=400, detail="client_id is required")

    try:
        creds = _get_client_creds(request, client_id)
        drive = build_drive_client(creds)
        drive_ok = drive.health_check()

        parent_folder_id = drive.parent_folder_id if drive_ok else None
        parent_folder_name = None

        if drive_ok:
            try:
                result = drive._service.files().get(
                    fileId=drive.parent_folder_id,
                    fields="name"
                ).execute()
                parent_folder_name = result.get("name")
            except Exception:
                pass

        try:
            sheets = build_sheets_client(creds)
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

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            drive_connected=False,
            sheets_connected=False,
        )


@router.post("/archive", response_model=ArchiveResponse)
async def archive_fulfillment(request: Request):
    """
    Archive a client fulfillment to Google Drive.

    Request body:
    - client_id: Client identifier (required)
    - client_name: Client/company name (required)
    - service_type: Folder template type (default: NEW_BUSINESS)
    - fulfillment_name: Optional subfolder name
    - deliverables: List of {name, type, url, status} dicts

    Creates:
    1. Client folder (if not exists) with service-type template
    2. Fulfillment subfolder with timestamp
    3. Deliverables spreadsheet with all links
    """
    body = await request.json()
    client_id = body.get("client_id")
    client_name = body.get("client_name")
    service_type = body.get("service_type", "NEW_BUSINESS")
    fulfillment_name = body.get("fulfillment_name")
    deliverables = body.get("deliverables", [])

    if not client_id:
        raise HTTPException(status_code=400, detail="client_id is required")
    if not client_name:
        raise HTTPException(status_code=400, detail="client_name is required")

    try:
        creds = _get_client_creds(request, client_id)
        drive = build_drive_client(creds)
        sheets = build_sheets_client(creds)

        logger.info(f"Archiving fulfillment for {client_name}")

        client_folder = _find_or_create_client_folder(
            drive=drive,
            client_name=client_name,
            service_type=service_type,
        )

        fname = fulfillment_name or _generate_fulfillment_name()
        fulfillment_folder = drive.create_folder(
            name=fname,
            parent_id=client_folder["id"],
        )

        logger.info(f"Created fulfillment folder: {fname}")

        spreadsheet_id = None
        spreadsheet_url = None

        if deliverables:
            sheet_result = sheets.create_deliverables_sheet(
                client_name=client_name,
                parent_folder_id=fulfillment_folder["id"],
                deliverables=deliverables,
            )
            spreadsheet_id = sheet_result.get("spreadsheet_id")
            spreadsheet_url = sheet_result.get("spreadsheet_url")
            logger.info(f"Created deliverables sheet: {spreadsheet_id}")

        return ArchiveResponse(
            success=True,
            client_name=client_name,
            client_folder_id=client_folder["id"],
            client_folder_url=client_folder.get("webViewLink", f"https://drive.google.com/drive/folders/{client_folder['id']}"),
            fulfillment_folder_id=fulfillment_folder["id"],
            fulfillment_folder_url=fulfillment_folder.get("webViewLink", f"https://drive.google.com/drive/folders/{fulfillment_folder['id']}"),
            spreadsheet_id=spreadsheet_id,
            spreadsheet_url=spreadsheet_url,
            subfolders_created=client_folder.get("subfolders", {}),
        )

    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Archive failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Tracker Endpoints (Pipeline Progress Tracking)
# =============================================================================

@router.post("/tracker/create", response_model=TrackerCreateResponse)
async def create_tracker(request: Request, body: TrackerCreateRequest):
    """
    Create or return a progress tracker spreadsheet for pipeline tracking.

    Master Tracker Mode (recommended for service accounts):
    - If WF07_MASTER_TRACKER_ID is set, returns the pre-existing shared spreadsheet

    Create Mode (requires OAuth or full quota):
    - Creates a new spreadsheet per client
    """
    try:
        master_tracker_id = os.environ.get("WF07_MASTER_TRACKER_ID")
        if master_tracker_id:
            logger.info(f"Using master tracker {master_tracker_id} for {body.client_name}")
            return TrackerCreateResponse(
                success=True,
                spreadsheet_id=master_tracker_id,
                spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{master_tracker_id}/edit",
            )

        creds = _get_client_creds(request, body.client_id)
        sheets = build_sheets_client(creds)

        logger.info(f"Creating tracker for {body.client_name}")

        result = sheets.create_tracker(
            client_name=body.client_name,
            parent_folder_id=body.parent_folder_id,
        )

        return TrackerCreateResponse(
            success=True,
            spreadsheet_id=result["spreadsheet_id"],
            spreadsheet_url=result["spreadsheet_url"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tracker creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tracker/init-headers", response_model=TrackerInitHeadersResponse)
async def init_tracker_headers(request: Request, body: TrackerInitHeadersRequest):
    """
    Initialize headers for a tracker spreadsheet.

    Sets headers: Step, Status, Timestamp, Details, Data_Link
    """
    try:
        creds = _get_client_creds(request, body.client_id)
        sheets = build_sheets_client(creds)

        logger.info(f"Initializing headers for tracker {body.spreadsheet_id}")

        sheets.init_tracker_headers(spreadsheet_id=body.spreadsheet_id)

        return TrackerInitHeadersResponse(success=True)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tracker init headers failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tracker/append", response_model=TrackerAppendResponse)
async def append_tracker_row(request: Request, body: TrackerAppendRequest):
    """
    Append a progress row to a tracker spreadsheet.

    Called by pipeline_runner.py after each step to track progress.
    """
    try:
        creds = _get_client_creds(request, body.client_id)
        sheets = build_sheets_client(creds)

        logger.info(f"Appending to tracker {body.spreadsheet_id}: {body.step}")

        result = sheets.append_tracker_row(
            spreadsheet_id=body.spreadsheet_id,
            step=body.step,
            status=body.status,
            details=body.details,
            data_link=body.data_link,
        )

        return TrackerAppendResponse(
            success=True,
            updated_rows=result.get("updated_rows", 0),
        )

    except HTTPException:
        raise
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
    existing_folders = drive.list_folders()

    for folder in existing_folders:
        if folder["name"] == client_name:
            logger.info(f"Found existing client folder: {client_name}")
            return folder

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
