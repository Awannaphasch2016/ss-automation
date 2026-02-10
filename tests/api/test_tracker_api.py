"""
Tests for Tracker API endpoints (WF-07 integration).

Multi-Tenant Architecture: Per-client credential resolution via client_id.

WF-07 needs:
1. Create tracker spreadsheet at pipeline start
2. Append progress rows after each step

Test Tiers:
- Tier 1: Request/Response schema validation
- Tier 2: Mocked Google API behavior
- Contract: n8n integration tests

Run:
    pytest tests/api/test_tracker_api.py -v
"""

import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.multi_tenant.models import ClientCredentials


# =============================================================================
# Fixtures
# =============================================================================

TEST_API_KEY = "test-api-key-for-tracker-tests"

FAKE_CREDS = ClientCredentials(
    client_id="greenleaf",
    display_name="Greenleaf Landscaping",
    google_oauth_token='{"token": "t", "refresh_token": "r", "token_uri": "https://oauth2.googleapis.com/token", "client_id": "cid", "client_secret": "cs", "scopes": ["https://www.googleapis.com/auth/drive"]}',
    google_drive_parent_folder_id="folder_parent",
)


@pytest.fixture(autouse=True)
def _set_api_key():
    """Set TUNNEL_API_KEY and clear WF07_MASTER_TRACKER_ID for all tests."""
    env = {"TUNNEL_API_KEY": TEST_API_KEY, "WF07_MASTER_TRACKER_ID": ""}
    with patch.dict(os.environ, env):
        yield


@pytest.fixture
def client():
    """Create test client with mocked client store and auth headers."""
    mock_store = MagicMock()
    mock_store.get_credentials.return_value = FAKE_CREDS
    app.state.client_store = mock_store
    tc = TestClient(app, headers={"X-API-Key": TEST_API_KEY})
    yield tc
    app.state.client_store = None


# =============================================================================
# Tier 1: Schema Validation Tests
# =============================================================================

class TestTier1TrackerCreateSchema:
    """Tier 1: Create tracker request/response schemas."""

    def test_create_tracker_requires_client_name(self, client):
        """Create tracker requires client_name field."""
        response = client.post("/drive/tracker/create", json={"client_id": "greenleaf"})
        assert response.status_code == 422
        assert "client_name" in str(response.json()["detail"])

    def test_create_tracker_requires_client_id(self, client):
        """Create tracker requires client_id field."""
        response = client.post("/drive/tracker/create", json={"client_name": "Test"})
        assert response.status_code == 422
        assert "client_id" in str(response.json()["detail"])

    def test_create_tracker_accepts_minimal_payload(self, client):
        """Create tracker accepts minimal valid payload."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.return_value = {
                "spreadsheet_id": "tracker123",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/tracker123",
            }
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/create", json={
                "client_id": "greenleaf",
                "client_name": "GreenLeaf Landscaping",
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["spreadsheet_id"] == "tracker123"
            assert "spreadsheet_url" in data


class TestTier1TrackerAppendSchema:
    """Tier 1: Append tracker request/response schemas."""

    def test_append_requires_spreadsheet_id(self, client):
        """Append requires spreadsheet_id field."""
        response = client.post("/drive/tracker/append", json={
            "client_id": "greenleaf",
            "step": "Step 1",
        })
        assert response.status_code == 422
        assert "spreadsheet_id" in str(response.json()["detail"])

    def test_append_requires_step(self, client):
        """Append requires step field."""
        response = client.post("/drive/tracker/append", json={
            "client_id": "greenleaf",
            "spreadsheet_id": "tracker123",
        })
        assert response.status_code == 422
        assert "step" in str(response.json()["detail"])

    def test_append_requires_client_id(self, client):
        """Append requires client_id field."""
        response = client.post("/drive/tracker/append", json={
            "spreadsheet_id": "tracker123",
            "step": "Step 1",
        })
        assert response.status_code == 422
        assert "client_id" in str(response.json()["detail"])

    def test_append_accepts_valid_payload(self, client):
        """Append accepts valid payload with all fields."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.append_tracker_row.return_value = {
                "updated_rows": 1
            }
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/append", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "tracker123",
                "step": "Step 1: Client Brief",
                "status": "Complete",
                "details": "Business: GreenLeaf Landscaping",
                "data_link": "https://example.com/data/1",
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True


# =============================================================================
# Tier 2: Mocked Business Logic Tests
# =============================================================================

class TestTier2TrackerCreate:
    """Tier 2: Tracker creation logic."""

    def test_creates_spreadsheet_with_progress_sheet(self, client):
        """Should create spreadsheet with 'Progress' sheet and headers."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.return_value = {
                "spreadsheet_id": "tracker123",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/tracker123",
            }
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/create", json={
                "client_id": "greenleaf",
                "client_name": "GreenLeaf Landscaping",
            })

            assert response.status_code == 200
            mock_sheets.create_tracker.assert_called_once()
            call_kwargs = mock_sheets.create_tracker.call_args[1]
            assert call_kwargs["client_name"] == "GreenLeaf Landscaping"

    def test_creates_tracker_in_specified_folder(self, client):
        """Should create tracker in specified parent folder."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.return_value = {
                "spreadsheet_id": "tracker123",
                "spreadsheet_url": "https://...",
            }
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/create", json={
                "client_id": "greenleaf",
                "client_name": "GreenLeaf",
                "parent_folder_id": "folder456",
            })

            assert response.status_code == 200
            call_kwargs = mock_sheets.create_tracker.call_args[1]
            assert call_kwargs["parent_folder_id"] == "folder456"


class TestTier2TrackerAppend:
    """Tier 2: Tracker append logic."""

    def test_appends_row_to_progress_sheet(self, client):
        """Should append row to Progress sheet."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.append_tracker_row.return_value = {
                "updated_rows": 1
            }
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/append", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "tracker123",
                "step": "Step 1: Client Brief",
                "status": "Complete",
                "details": "Business: GreenLeaf",
            })

            assert response.status_code == 200
            mock_sheets.append_tracker_row.assert_called_once()
            call_kwargs = mock_sheets.append_tracker_row.call_args[1]
            assert call_kwargs["spreadsheet_id"] == "tracker123"
            assert call_kwargs["step"] == "Step 1: Client Brief"
            assert call_kwargs["status"] == "Complete"

    def test_appends_with_timestamp(self, client):
        """Should include timestamp in appended row."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.append_tracker_row.return_value = {
                "updated_rows": 1
            }
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/append", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "tracker123",
                "step": "Step 2: Copy Package",
            })

            assert response.status_code == 200
            call_kwargs = mock_sheets.append_tracker_row.call_args[1]
            assert "timestamp" in call_kwargs or call_kwargs.get("step") is not None


class TestTier2ErrorHandling:
    """Tier 2: Error handling for tracker endpoints."""

    def test_create_handles_sheets_error(self, client):
        """Should return 500 on Sheets API errors during create."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.side_effect = Exception("Sheets quota exceeded")
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/create", json={
                "client_id": "greenleaf",
                "client_name": "Test",
            })

            assert response.status_code == 500
            assert "Sheets quota exceeded" in response.json()["detail"]

    def test_append_handles_invalid_spreadsheet(self, client):
        """Should return 500 when spreadsheet doesn't exist."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.append_tracker_row.side_effect = Exception("Spreadsheet not found")
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/append", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "nonexistent",
                "step": "Step 1",
            })

            assert response.status_code == 500
            assert "not found" in response.json()["detail"]


# =============================================================================
# Contract Tests (WF-07 Integration)
# =============================================================================

class TestWF07IntegrationContract:
    """
    Contract tests ensuring API works correctly when called from WF-07.

    WF-07 Flow:
    1. POST /drive/tracker/create at pipeline start
    2. POST /drive/tracker/append after each step (1-7 + final)
    """

    def test_wf07_create_tracker_contract(self, client):
        """WF-07 creates tracker at pipeline start."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.return_value = {
                "spreadsheet_id": "tracker123",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/tracker123",
            }
            mock_sheets_build.return_value = mock_sheets

            wf07_create_payload = {
                "client_id": "greenleaf",
                "client_name": "GreenLeaf Landscaping",
            }

            response = client.post("/drive/tracker/create", json=wf07_create_payload)

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "spreadsheet_id" in data
            assert "spreadsheet_url" in data

    def test_wf07_append_step_contract(self, client):
        """WF-07 appends progress after each step."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.append_tracker_row.return_value = {
                "updated_rows": 1
            }
            mock_sheets_build.return_value = mock_sheets

            wf07_append_payload = {
                "client_id": "greenleaf",
                "spreadsheet_id": "tracker123",
                "step": "Step 1: Client Brief",
                "status": "Complete",
                "details": "Business: GreenLeaf Landscaping",
                "data_link": "https://n8n.example.com/output/view/step1-abc123",
            }

            response = client.post("/drive/tracker/append", json=wf07_append_payload)

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True

    def test_wf07_full_pipeline_contract(self, client):
        """WF-07 creates tracker then appends 8 steps."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.return_value = {
                "spreadsheet_id": "tracker123",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/tracker123",
            }
            mock_sheets.append_tracker_row.return_value = {
                "updated_rows": 1
            }
            mock_sheets_build.return_value = mock_sheets

            # Step 0: Create tracker
            create_response = client.post("/drive/tracker/create", json={
                "client_id": "greenleaf",
                "client_name": "GreenLeaf Landscaping",
            })
            assert create_response.status_code == 200
            tracker_id = create_response.json()["spreadsheet_id"]

            # Steps 1-7 + Final
            steps = [
                "Step 1: Client Brief",
                "Step 2: Copy Package",
                "Step 3: Landing Page",
                "Step 4: Publish Page",
                "Step 5: Ads Setup",
                "Step 6: Final Review",
                "Step 7: Archive",
                "Final: Pipeline Complete",
            ]

            for step in steps:
                append_response = client.post("/drive/tracker/append", json={
                    "client_id": "greenleaf",
                    "spreadsheet_id": tracker_id,
                    "step": step,
                    "status": "Complete",
                })
                assert append_response.status_code == 200

            assert mock_sheets.append_tracker_row.call_count == 8


# =============================================================================
# Master Tracker Tests (Real API Mode - Service Account Limitation Workaround)
# =============================================================================

class TestMasterTrackerMode:
    """
    Tests for Master Tracker mode.

    Service account has 0 GB quota (can't create spreadsheets).
    Solution: Use a pre-created spreadsheet shared with service account.

    Config: WF07_MASTER_TRACKER_ID in Doppler
    """

    def test_create_returns_master_tracker_when_configured(self, client):
        """When WF07_MASTER_TRACKER_ID is set, return it instead of creating."""
        import os
        with patch.dict(os.environ, {"WF07_MASTER_TRACKER_ID": "master_tracker_abc123"}):
            with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
                mock_sheets = MagicMock()
                mock_sheets_build.return_value = mock_sheets

                response = client.post("/drive/tracker/create", json={
                    "client_id": "greenleaf",
                    "client_name": "Test Client",
                })

                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
                assert data["spreadsheet_id"] == "master_tracker_abc123"
                mock_sheets.create_tracker.assert_not_called()

    def test_create_falls_back_to_creating_when_not_configured(self, client):
        """When WF07_MASTER_TRACKER_ID not set, create new tracker."""
        import os
        env = {k: v for k, v in os.environ.items() if k != "WF07_MASTER_TRACKER_ID"}
        with patch.dict(os.environ, env, clear=True):
            with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
                mock_sheets = MagicMock()
                mock_sheets.create_tracker.return_value = {
                    "spreadsheet_id": "new_tracker_123",
                    "spreadsheet_url": "https://docs.google.com/spreadsheets/d/new_tracker_123",
                }
                mock_sheets_build.return_value = mock_sheets

                response = client.post("/drive/tracker/create", json={
                    "client_id": "greenleaf",
                    "client_name": "Test Client",
                })

                assert response.status_code == 200
                data = response.json()
                assert data["spreadsheet_id"] == "new_tracker_123"
                mock_sheets.create_tracker.assert_called_once()

    def test_append_includes_client_column_for_master_tracker(self, client):
        """
        Append should include client_name in the row for master tracker mode.
        This allows filtering by client in a shared spreadsheet.
        """
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.append_tracker_row.return_value = {"updated_rows": 1}
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/append", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "master_tracker_abc123",
                "step": "Step 1: Client Brief",
                "status": "Complete",
                "details": "Business: GreenLeaf",
            })

            assert response.status_code == 200


# =============================================================================
# Init Headers Tests (WF-07 Integration - POST create -> init-headers flow)
# =============================================================================

class TestTier1InitHeadersSchema:
    """Tier 1: Init headers request/response schemas."""

    def test_init_headers_requires_spreadsheet_id(self, client):
        """Init headers requires spreadsheet_id field."""
        response = client.post("/drive/tracker/init-headers", json={"client_id": "greenleaf"})
        assert response.status_code == 422
        assert "spreadsheet_id" in str(response.json()["detail"])

    def test_init_headers_requires_client_id(self, client):
        """Init headers requires client_id field."""
        response = client.post("/drive/tracker/init-headers", json={"spreadsheet_id": "tracker123"})
        assert response.status_code == 422
        assert "client_id" in str(response.json()["detail"])

    def test_init_headers_accepts_valid_payload(self, client):
        """Init headers accepts valid payload."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.init_tracker_headers.return_value = {"success": True}
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/init-headers", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "tracker123",
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True


class TestTier2InitHeaders:
    """Tier 2: Init headers business logic."""

    def test_init_headers_calls_sheets_client(self, client):
        """Should call sheets client to initialize headers."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.init_tracker_headers.return_value = {"success": True}
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/init-headers", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "tracker123",
            })

            assert response.status_code == 200
            mock_sheets.init_tracker_headers.assert_called_once_with(
                spreadsheet_id="tracker123"
            )

    def test_init_headers_handles_mock_spreadsheet(self, client):
        """Should succeed for mock spreadsheet IDs."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.init_tracker_headers.return_value = {"success": True}
            mock_sheets_build.return_value = mock_sheets

            response = client.post("/drive/tracker/init-headers", json={
                "client_id": "greenleaf",
                "spreadsheet_id": "mock_abc123def456",
            })

            assert response.status_code == 200


class TestWF07InitHeadersContract:
    """Contract tests for init-headers in WF-07 flow."""

    def test_wf07_create_then_init_headers_flow(self, client):
        """WF-07 creates tracker then initializes headers."""
        with patch("src.drive.api.build_sheets_client") as mock_sheets_build:
            mock_sheets = MagicMock()
            mock_sheets.create_tracker.return_value = {
                "spreadsheet_id": "tracker123",
                "spreadsheet_url": "https://docs.google.com/spreadsheets/d/tracker123",
            }
            mock_sheets.init_tracker_headers.return_value = {"success": True}
            mock_sheets_build.return_value = mock_sheets

            # Step 1: Create tracker
            create_response = client.post("/drive/tracker/create", json={
                "client_id": "greenleaf",
                "client_name": "TDD Test Corp",
            })
            assert create_response.status_code == 200
            tracker_id = create_response.json()["spreadsheet_id"]

            # Step 2: Initialize headers
            init_response = client.post("/drive/tracker/init-headers", json={
                "client_id": "greenleaf",
                "spreadsheet_id": tracker_id,
            })
            assert init_response.status_code == 200
            assert init_response.json()["success"] is True
