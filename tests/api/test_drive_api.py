"""
Tests for Drive API endpoint.

Tests the Google Drive archival layer that n8n calls to create
client folders and deliverables sheets (Two-Layer Architecture N13).

Test Tiers:
- Tier 1: Request/Response schema validation (fast, no external calls)
- Tier 2: Mocked Google API behavior (validates logic without real API)
- Tier 3: Integration tests (requires real Google credentials)

Run:
    pytest tests/api/test_drive_api.py -v
    pytest tests/api/test_drive_api.py -v -k "Tier1"  # Schema tests only
"""

import os
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app


@pytest.fixture
def client():
    """Create test client with reset global state."""
    # Reset global clients to ensure clean state between tests
    import src.drive.api as drive_api
    drive_api._drive_client = None
    drive_api._sheets_client = None
    return TestClient(app)


# =============================================================================
# Tier 1: Schema Validation Tests (No External Dependencies)
# =============================================================================

class TestTier1RequestSchemas:
    """Tier 1: Request schema validation."""

    def test_archive_request_requires_client_name(self, client):
        """Archive endpoint requires client_name field."""
        # Missing client_name
        response = client.post("/drive/archive", json={})
        assert response.status_code == 422  # Validation error

        data = response.json()
        assert "client_name" in str(data["detail"])

    def test_archive_request_accepts_minimal_payload(self, client):
        """Archive endpoint accepts minimal valid payload."""
        # Mock the drive client to avoid real API calls
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            # Configure mocks
            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="folder123",
                root_folder_name="Test Client",
                url="https://drive.google.com/drive/folders/folder123",
                subfolders={},
            )
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://drive.google.com/drive/folders/fulfillment456",
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets.return_value = mock_sheets_instance

            response = client.post("/drive/archive", json={
                "client_name": "Test Client"
            })

            # Should succeed
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["client_name"] == "Test Client"

    def test_archive_request_with_deliverables(self, client):
        """Archive endpoint accepts deliverables list."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            # Configure mocks
            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="folder123",
                root_folder_name="GreenLeaf Landscaping",
                url="https://drive.google.com/drive/folders/folder123",
                subfolders={"Fulfillments": "sub123"},
            )
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://drive.google.com/drive/folders/fulfillment456",
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.create_deliverables_sheet.return_value = {
                "spreadsheet_id": "sheet789",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/sheet789",
            }
            mock_sheets.return_value = mock_sheets_instance

            response = client.post("/drive/archive", json={
                "client_name": "GreenLeaf Landscaping",
                "service_type": "NEW_BUSINESS",
                "deliverables": [
                    {
                        "name": "Landing Page",
                        "type": "Landing Page",
                        "url": "https://greenleaf.vercel.app",
                        "status": "Completed",
                    },
                    {
                        "name": "Ad Copy",
                        "type": "Copy Doc",
                        "url": "https://docs.google.com/doc/123",
                        "status": "Completed",
                    },
                ],
            })

            assert response.status_code == 200
            data = response.json()
            assert data["spreadsheet_id"] == "sheet789"
            assert data["spreadsheet_url"] is not None


class TestTier1ResponseSchemas:
    """Tier 1: Response schema validation."""

    def test_archive_response_has_required_fields(self, client):
        """Archive response includes all required fields."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="folder123",
                root_folder_name="Test",
                url="https://drive.google.com/drive/folders/folder123",
                subfolders={},
            )
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://drive.google.com/drive/folders/fulfillment456",
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets.return_value = MagicMock()

            response = client.post("/drive/archive", json={
                "client_name": "Test"
            })

            data = response.json()

            # Required fields per ArchiveResponse
            assert "success" in data
            assert "client_name" in data
            assert "client_folder_id" in data
            assert "client_folder_url" in data
            assert "fulfillment_folder_id" in data
            assert "fulfillment_folder_url" in data

    def test_health_response_has_required_fields(self, client):
        """Health response includes all required fields."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.health_check.return_value = True
            mock_drive_instance.parent_folder_id = "parent123"
            mock_drive_instance._service.files.return_value.get.return_value.execute.return_value = {
                "name": "Client Fulfillments"
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.health_check.return_value = True
            mock_sheets.return_value = mock_sheets_instance

            response = client.get("/drive/health")

            data = response.json()
            assert "status" in data
            assert "drive_connected" in data
            assert "sheets_connected" in data


# =============================================================================
# Tier 2: Mocked Business Logic Tests
# =============================================================================

class TestTier2FolderCreation:
    """Tier 2: Tests for folder creation logic with mocked APIs."""

    def test_finds_existing_client_folder(self, client):
        """Should reuse existing client folder instead of creating new."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            # Simulate existing folder
            mock_drive_instance.list_folders.return_value = [
                {"id": "existing123", "name": "Acme Corp", "webViewLink": "https://..."}
            ]
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://drive.google.com/drive/folders/fulfillment456",
            }
            mock_drive.return_value = mock_drive_instance
            mock_sheets.return_value = MagicMock()

            response = client.post("/drive/archive", json={
                "client_name": "Acme Corp"
            })

            assert response.status_code == 200
            data = response.json()
            assert data["client_folder_id"] == "existing123"

            # Should NOT have called create_client_folder
            mock_drive_instance.create_client_folder.assert_not_called()

    def test_creates_new_client_folder_when_not_exists(self, client):
        """Should create new client folder when none exists."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []  # No existing folders
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="new123",
                root_folder_name="New Client",
                url="https://drive.google.com/drive/folders/new123",
                subfolders={"Fulfillments": "sub1"},
            )
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://...",
            }
            mock_drive.return_value = mock_drive_instance
            mock_sheets.return_value = MagicMock()

            response = client.post("/drive/archive", json={
                "client_name": "New Client",
                "service_type": "WEB_B2B",
            })

            assert response.status_code == 200

            # Should have called create_client_folder
            mock_drive_instance.create_client_folder.assert_called_once_with(
                "New Client", "WEB_B2B"
            )

    def test_creates_fulfillment_subfolder(self, client):
        """Should create fulfillment subfolder inside client folder."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = [
                {"id": "client123", "name": "Test Client"}
            ]
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://...",
            }
            mock_drive.return_value = mock_drive_instance
            mock_sheets.return_value = MagicMock()

            response = client.post("/drive/archive", json={
                "client_name": "Test Client",
                "fulfillment_name": "Campaign Q1 2026",
            })

            assert response.status_code == 200

            # Should have created subfolder with specified name
            mock_drive_instance.create_folder.assert_called_once()
            call_args = mock_drive_instance.create_folder.call_args
            assert call_args[1]["name"] == "Campaign Q1 2026"
            assert call_args[1]["parent_id"] == "client123"


class TestTier2DeliverableSheet:
    """Tier 2: Tests for deliverable spreadsheet creation."""

    def test_creates_sheet_only_when_deliverables_provided(self, client):
        """Should only create sheet if deliverables list is non-empty."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="folder123",
                root_folder_name="Test",
                url="https://...",
                subfolders={},
            )
            mock_drive_instance.create_folder.return_value = {"id": "f456"}
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets.return_value = mock_sheets_instance

            # No deliverables
            response = client.post("/drive/archive", json={
                "client_name": "Test"
            })

            assert response.status_code == 200
            data = response.json()
            assert data["spreadsheet_id"] is None

            # Should NOT have called create_deliverables_sheet
            mock_sheets_instance.create_deliverables_sheet.assert_not_called()

    def test_creates_sheet_with_deliverables(self, client):
        """Should create deliverables sheet in fulfillment folder."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="folder123",
                root_folder_name="GreenLeaf",
                url="https://...",
                subfolders={},
            )
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.create_deliverables_sheet.return_value = {
                "spreadsheet_id": "sheet789",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/sheet789",
            }
            mock_sheets.return_value = mock_sheets_instance

            response = client.post("/drive/archive", json={
                "client_name": "GreenLeaf",
                "deliverables": [
                    {"name": "Landing Page", "type": "Page", "url": "https://...", "status": "Done"}
                ],
            })

            assert response.status_code == 200
            data = response.json()
            assert data["spreadsheet_id"] == "sheet789"

            # Verify sheet created in fulfillment folder
            mock_sheets_instance.create_deliverables_sheet.assert_called_once()
            call_kwargs = mock_sheets_instance.create_deliverables_sheet.call_args[1]
            assert call_kwargs["parent_folder_id"] == "fulfillment456"


# =============================================================================
# Tier 2: Error Handling Tests
# =============================================================================

class TestTier2ErrorHandling:
    """Tier 2: Tests for error handling scenarios."""

    def test_handles_drive_api_error(self):
        """Should return 500 on Drive API errors."""
        # Reset and patch BEFORE creating client
        import src.drive.api as drive_api
        drive_api._drive_client = None
        drive_api._sheets_client = None

        # Patch both client factories (endpoint calls both)
        with patch.object(drive_api, "create_drive_client") as mock_drive_create, \
             patch.object(drive_api, "create_sheets_client") as mock_sheets_create:
            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.side_effect = Exception("Drive API error")
            mock_drive_create.return_value = mock_drive_instance
            mock_sheets_create.return_value = MagicMock()

            # Create client inside the patch context
            test_client = TestClient(app)
            response = test_client.post("/drive/archive", json={
                "client_name": "Test"
            })

            assert response.status_code == 500
            assert "Drive API error" in response.json()["detail"]

    def test_handles_sheets_api_error(self, client):
        """Should return 500 on Sheets API errors."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="f123", root_folder_name="Test", url="https://...", subfolders={}
            )
            mock_drive_instance.create_folder.return_value = {"id": "ff456"}
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.create_deliverables_sheet.side_effect = Exception("Sheets error")
            mock_sheets.return_value = mock_sheets_instance

            response = client.post("/drive/archive", json={
                "client_name": "Test",
                "deliverables": [{"name": "X", "type": "Y", "url": "Z", "status": "Done"}],
            })

            assert response.status_code == 500
            assert "Sheets error" in response.json()["detail"]

    def test_handles_missing_credentials(self, client):
        """Should return 500 when credentials not configured."""
        with patch("src.drive.api.get_drive_client") as mock_drive:
            mock_drive.side_effect = ValueError("Credentials not configured")

            response = client.post("/drive/archive", json={
                "client_name": "Test"
            })

            assert response.status_code == 500
            assert "Credentials" in response.json()["detail"]


# =============================================================================
# Tier 2: Health Check Tests
# =============================================================================

class TestTier2HealthCheck:
    """Tier 2: Tests for health check endpoint."""

    def test_health_returns_healthy_when_connected(self, client):
        """Health returns healthy when APIs are accessible."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.health_check.return_value = True
            mock_drive_instance.parent_folder_id = "parent123"
            mock_drive_instance._service.files.return_value.get.return_value.execute.return_value = {
                "name": "Fulfillments Root"
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.health_check.return_value = True
            mock_sheets.return_value = mock_sheets_instance

            response = client.get("/drive/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert data["drive_connected"] is True
            assert data["sheets_connected"] is True

    def test_health_returns_degraded_when_partially_connected(self, client):
        """Health returns degraded when only some APIs work."""
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.health_check.return_value = True
            mock_drive_instance.parent_folder_id = "parent123"
            mock_drive_instance._service.files.return_value.get.return_value.execute.return_value = {}
            mock_drive.return_value = mock_drive_instance

            # Sheets fails
            mock_sheets.side_effect = Exception("Sheets unavailable")

            response = client.get("/drive/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "degraded"
            assert data["drive_connected"] is True
            assert data["sheets_connected"] is False

    def test_health_returns_unhealthy_on_error(self, client):
        """Health returns unhealthy when all APIs fail."""
        with patch("src.drive.api.get_drive_client") as mock_drive:
            mock_drive.side_effect = Exception("Connection failed")

            response = client.get("/drive/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "unhealthy"
            assert data["drive_connected"] is False


# =============================================================================
# Contract Tests (n8n Integration)
# =============================================================================

class TestN8nIntegrationContract:
    """
    Contract tests ensuring API works correctly when called from n8n.

    These tests verify the contract between n8n workflow (WF-09) and the API.
    """

    def test_wf09_archive_contract(self, client):
        """
        WF-09 calls POST /drive/archive with specific payload structure.

        This test ensures the API accepts WF-09's expected input format.
        """
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.list_folders.return_value = []
            mock_drive_instance.create_client_folder.return_value = MagicMock(
                root_folder_id="folder123",
                root_folder_name="GreenLeaf Landscaping",
                url="https://drive.google.com/drive/folders/folder123",
                subfolders={"Fulfillments": "sub123"},
            )
            mock_drive_instance.create_folder.return_value = {
                "id": "fulfillment456",
                "webViewLink": "https://drive.google.com/drive/folders/fulfillment456",
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.create_deliverables_sheet.return_value = {
                "spreadsheet_id": "sheet789",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/sheet789",
            }
            mock_sheets.return_value = mock_sheets_instance

            # Payload that WF-09 sends (based on actual workflow)
            wf09_payload = {
                "client_name": "GreenLeaf Landscaping",
                "service_type": "NEW_BUSINESS",
                "fulfillment_name": "Campaign 2026-02-02",
                "deliverables": [
                    {
                        "name": "Landing Page",
                        "type": "Landing Page",
                        "url": "https://greenleaf-landscaping.vercel.app",
                        "status": "Completed",
                    },
                    {
                        "name": "Page Specification",
                        "type": "Spec Doc",
                        "url": "https://docs.google.com/document/d/spec123",
                        "status": "Completed",
                    },
                    {
                        "name": "Marketing Copy",
                        "type": "Copy Doc",
                        "url": "https://docs.google.com/document/d/copy123",
                        "status": "Completed",
                    },
                ],
            }

            response = client.post("/drive/archive", json=wf09_payload)

            assert response.status_code == 200
            data = response.json()

            # WF-09 expects these fields in response
            assert data["success"] is True
            assert data["client_name"] == "GreenLeaf Landscaping"
            assert data["client_folder_url"] is not None
            assert data["fulfillment_folder_url"] is not None
            assert data["spreadsheet_url"] is not None

    def test_wf09_health_check_contract(self, client):
        """
        WF-09 can check API health before archiving.
        """
        with patch("src.drive.api.get_drive_client") as mock_drive, \
             patch("src.drive.api.get_sheets_client") as mock_sheets:

            mock_drive_instance = MagicMock()
            mock_drive_instance.health_check.return_value = True
            mock_drive_instance.parent_folder_id = "parent123"
            mock_drive_instance._service.files.return_value.get.return_value.execute.return_value = {
                "name": "SS Automation Fulfillments"
            }
            mock_drive.return_value = mock_drive_instance

            mock_sheets_instance = MagicMock()
            mock_sheets_instance.health_check.return_value = True
            mock_sheets.return_value = mock_sheets_instance

            response = client.get("/drive/health")

            # WF-09 checks for "healthy" status before proceeding
            assert response.status_code == 200
            data = response.json()
            assert data["status"] in ["healthy", "degraded"]
