"""
Tests for Pipeline Output API endpoints (WF-07 step output storage).

Two-Layer Architecture: n8n orchestrates pipeline, Python stores step outputs.

WF-07 needs:
1. Store step outputs (client brief, copy package, page spec, etc.)
2. Retrieve step outputs for downstream steps

Test Tiers:
- Tier 1: Request/Response schema validation
- Tier 2: Storage and retrieval logic
- Contract: WF-07 integration tests

Run:
    pytest tests/api/test_output_api.py -v
"""

import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app

TEST_API_KEY = "test-api-key-for-output-tests"


@pytest.fixture(autouse=True)
def _set_api_key():
    """Set TUNNEL_API_KEY for all tests in this module."""
    with patch.dict(os.environ, {"TUNNEL_API_KEY": TEST_API_KEY}):
        yield


@pytest.fixture
def client():
    """Create test client with reset global state and auth headers."""
    # Reset any global state
    import src.pipeline.output_api as output_api
    output_api._output_store.clear()
    return TestClient(app, headers={"X-API-Key": TEST_API_KEY})


# =============================================================================
# Tier 1: Schema Validation Tests
# =============================================================================

class TestTier1OutputStoreSchema:
    """Tier 1: Store output request/response schemas."""

    def test_store_requires_step(self, client):
        """Store requires step field."""
        response = client.post("/output/store", json={
            "step_name": "Client Brief",
            "client_name": "Test"
        })
        assert response.status_code == 422
        assert "step" in str(response.json()["detail"])

    def test_store_requires_step_name(self, client):
        """Store requires step_name field."""
        response = client.post("/output/store", json={
            "step": 1,
            "client_name": "Test"
        })
        assert response.status_code == 422
        assert "step_name" in str(response.json()["detail"])

    def test_store_requires_client_name(self, client):
        """Store requires client_name field."""
        response = client.post("/output/store", json={
            "step": 1,
            "step_name": "Client Brief"
        })
        assert response.status_code == 422
        assert "client_name" in str(response.json()["detail"])

    def test_store_accepts_valid_payload(self, client):
        """Store accepts valid payload with all fields."""
        response = client.post("/output/store", json={
            "step": 1,
            "step_name": "Client Brief",
            "client_name": "GreenLeaf Landscaping",
            "data": {
                "client_brief": {
                    "business_name": "GreenLeaf Landscaping",
                    "industry": "Landscaping Services"
                }
            }
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "output_id" in data


class TestTier1OutputRetrieveSchema:
    """Tier 1: Retrieve output request/response schemas."""

    def test_retrieve_returns_404_for_missing(self, client):
        """Retrieve returns 404 for non-existent output."""
        response = client.get("/output/step/1/nonexistent-client")
        assert response.status_code == 404


# =============================================================================
# Tier 2: Storage and Retrieval Logic Tests
# =============================================================================

class TestTier2OutputStorage:
    """Tier 2: Output storage logic."""

    def test_stores_step_output(self, client):
        """Should store step output and return output_id."""
        response = client.post("/output/store", json={
            "step": 1,
            "step_name": "Client Brief",
            "client_name": "GreenLeaf Landscaping",
            "data": {
                "client_brief": {
                    "business_name": "GreenLeaf Landscaping"
                }
            }
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["output_id"] is not None
        assert data["step"] == 1

    def test_retrieves_stored_output(self, client):
        """Should retrieve previously stored output."""
        # Store first
        store_response = client.post("/output/store", json={
            "step": 1,
            "step_name": "Client Brief",
            "client_name": "GreenLeaf Landscaping",
            "data": {
                "client_brief": {
                    "business_name": "GreenLeaf Landscaping"
                }
            }
        })
        assert store_response.status_code == 200

        # Then retrieve
        retrieve_response = client.get("/output/step/1/GreenLeaf Landscaping")
        assert retrieve_response.status_code == 200
        data = retrieve_response.json()
        assert data["step"] == 1
        assert data["data"]["client_brief"]["business_name"] == "GreenLeaf Landscaping"

    def test_overwrites_existing_output(self, client):
        """Should overwrite output when storing same step+client."""
        # Store initial
        client.post("/output/store", json={
            "step": 1,
            "step_name": "Client Brief",
            "client_name": "GreenLeaf",
            "data": {"version": "v1"}
        })

        # Store updated
        client.post("/output/store", json={
            "step": 1,
            "step_name": "Client Brief",
            "client_name": "GreenLeaf",
            "data": {"version": "v2"}
        })

        # Retrieve should return latest
        response = client.get("/output/step/1/GreenLeaf")
        assert response.status_code == 200
        assert response.json()["data"]["version"] == "v2"


# =============================================================================
# Contract Tests (WF-07 Integration)
# =============================================================================

class TestWF07OutputContract:
    """
    Contract tests ensuring API works correctly when called from WF-07.

    WF-07 stores outputs after:
    - Step 1: Client Brief extraction
    - Step 2: Copy Package generation
    - Step 3: Page Spec generation
    - Step 4: Campaign structures
    - Step 5: Landing page HTML
    - Step 6: Vercel deployment
    - Step 7: Meta ads creation
    """

    def test_wf07_step1_store_contract(self, client):
        """WF-07 stores Step 1 output (client brief)."""
        # Exact payload structure from WF-07 Save Step 1 Output node
        wf07_payload = {
            "step": 1,
            "step_name": "Client Brief",
            "client_name": "GreenLeaf Landscaping",
            "data": {
                "client_brief": {
                    "business_name": "GreenLeaf Landscaping",
                    "industry": "Landscaping Services",
                    "location": "Austin, TX",
                    "years_in_business": 12,
                    "product_service": "Premium residential landscaping design and maintenance",
                    "price_range": "$5,000 - $50,000",
                    "delivery_timeline": "4-8 weeks for design, ongoing for maintenance",
                    "primary_persona": "Affluent homeowners 40-65",
                    "pain_points": [
                        "Yard looks neglected compared to neighbors",
                        "No time to maintain landscaping",
                        "Previous contractors were unreliable"
                    ],
                    "desires": [
                        "Beautiful outdoor living space",
                        "Increase property value",
                        "Low-maintenance design"
                    ],
                    "core_promise": "Transform your yard into a stunning outdoor oasis",
                    "unique_mechanism": "3D design visualization before any work begins",
                    "proof_points": [
                        "500+ completed projects",
                        "4.9 star rating",
                        "Licensed and insured"
                    ],
                    "voice": "Professional yet friendly",
                    "style": "Sophisticated but approachable",
                    "forbidden_words": ["cheap", "basic", "simple"],
                    "completeness_score": 95
                },
                "completeness_score": 95
            }
        }

        response = client.post("/output/store", json=wf07_payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["step"] == 1

    def test_wf07_full_pipeline_outputs(self, client):
        """WF-07 stores all step outputs through pipeline."""
        steps = [
            (1, "Client Brief", {"client_brief": {"business_name": "GreenLeaf"}}),
            (2, "Copy Package", {"copy": {"headlines": ["Transform Your Yard"]}}),
            (3, "Page Spec", {"page_spec": {"sections": ["hero", "features"]}}),
            (4, "Campaign Structures", {"campaigns": {"meta": {}, "google": {}}}),
            (5, "Landing Page", {"html": "<html>...</html>", "platforms": ["vercel"]}),
            (6, "Deployment", {"url": "https://greenleaf.vercel.app"}),
            (7, "Meta Ads", {"campaign_id": "123", "ad_id": "456"}),
        ]

        client_name = "GreenLeaf Landscaping"

        # Store all outputs
        for step, step_name, data in steps:
            response = client.post("/output/store", json={
                "step": step,
                "step_name": step_name,
                "client_name": client_name,
                "data": data
            })
            assert response.status_code == 200

        # Verify all can be retrieved
        for step, _, _ in steps:
            response = client.get(f"/output/step/{step}/{client_name}")
            assert response.status_code == 200
            assert response.json()["step"] == step


# =============================================================================
# Mock Generation Endpoint Tests (Step 4: Campaign Generation)
# =============================================================================

class TestStep4CampaignGenerationMock:
    """
    Tests for /output/generate/campaigns endpoint.

    This mock replaces WF-05's LLM calls to localhost:11434.
    Returns realistic campaign structures for Meta + Google + Tracking.
    """

    def test_generate_campaigns_returns_success(self, client):
        """Should return success with campaign package."""
        response = client.post("/output/generate/campaigns", json={
            "client_name": "GreenLeaf Landscaping",
            "mock": True,  # Use mock mode for testing
            "client_brief": {
                "business_name": "GreenLeaf Landscaping",
                "industry": "Landscaping Services",
                "core_promise": "Transform your yard"
            },
            "copy_package": {
                "meta_ad_variations": [
                    {"headline": "Test Headline", "primary_text": "Test text"}
                ]
            }
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["client_name"] == "GreenLeaf Landscaping"

    def test_generate_campaigns_has_meta_structure(self, client):
        """Should return Meta campaign structure."""
        response = client.post("/output/generate/campaigns", json={
            "client_name": "GreenLeaf Landscaping",
            "mock": True,
            "client_brief": {"industry": "Landscaping"},
            "copy_package": {}
        })

        assert response.status_code == 200
        data = response.json()

        # Verify Meta campaign structure
        assert "campaign_package" in data
        meta = data["campaign_package"]["meta_ads"]
        assert "campaign" in meta
        assert "ad_sets" in meta
        assert "ads" in meta
        # Meta API v22+ objectives use OUTCOME_* format
        valid_objectives = [
            "CONVERSIONS", "TRAFFIC", "AWARENESS",  # Legacy names (some tests)
            "OUTCOME_LEADS", "OUTCOME_TRAFFIC", "OUTCOME_AWARENESS", "OUTCOME_ENGAGEMENT"  # API v22+ format
        ]
        assert meta["campaign"]["objective"] in valid_objectives

    def test_generate_campaigns_has_google_structure(self, client):
        """Should return Google campaign structure."""
        response = client.post("/output/generate/campaigns", json={
            "client_name": "GreenLeaf Landscaping",
            "mock": True,
            "client_brief": {"industry": "Landscaping"},
            "copy_package": {}
        })

        assert response.status_code == 200
        data = response.json()

        # Verify Google campaign structure
        google = data["campaign_package"]["google_ads"]
        assert "campaign" in google
        assert "ad_groups" in google
        assert "responsive_search_ads" in google
        assert google["campaign"]["type"] in ["SEARCH", "DISPLAY", "PMAX"]

    def test_generate_campaigns_has_tracking_setup(self, client):
        """Should return tracking configuration."""
        response = client.post("/output/generate/campaigns", json={
            "client_name": "GreenLeaf Landscaping",
            "mock": True,
            "client_brief": {"industry": "Landscaping"},
            "copy_package": {}
        })

        assert response.status_code == 200
        data = response.json()

        # Verify tracking setup
        tracking = data["campaign_package"]["tracking"]
        assert "meta_pixel" in tracking
        assert "google_tag" in tracking
        assert "utm_templates" in tracking

    def test_generate_campaigns_has_summary(self, client):
        """Should return summary with counts."""
        response = client.post("/output/generate/campaigns", json={
            "client_name": "GreenLeaf Landscaping",
            "mock": True,
            "client_brief": {"industry": "Landscaping"},
            "copy_package": {}
        })

        assert response.status_code == 200
        data = response.json()

        # Verify summary
        assert "summary" in data
        summary = data["summary"]
        assert "meta_ad_sets" in summary
        assert "meta_ads" in summary
        assert "google_ad_groups" in summary
        assert "google_rsas" in summary

    def test_generate_campaigns_contract_wf05(self, client):
        """
        Contract test: Response matches WF-05 executeWorkflow expected output.

        WF-07's Save Step 4 Output expects this structure from WF-05.
        """
        response = client.post("/output/generate/campaigns", json={
            "client_name": "GreenLeaf Landscaping",
            "mock": True,
            "client_brief": {
                "business_name": "GreenLeaf Landscaping",
                "industry": "Landscaping Services",
                "primary_persona": "Affluent homeowners 40-65",
                "core_promise": "Transform your yard"
            },
            "copy_package": {
                "meta_ad_variations": [
                    {"headline": "Transform Your Yard", "primary_text": "Expert landscaping"}
                ]
            },
            "page_spec": {
                "sections": ["hero", "features", "testimonials"]
            }
        })

        assert response.status_code == 200
        data = response.json()

        # Contract: WF-05 Output Campaign Package node structure
        assert data["status"] == "success"
        assert data["workflow"] == "WF-05: Everything → Campaign Structure"
        assert "client_name" in data
        assert "generated_at" in data
        assert "campaign_package" in data
        assert "summary" in data


# =============================================================================
# Step 6: Landing Page Generation Endpoint Tests
# =============================================================================

class TestStep6LandingPageDeployment:
    """
    Tests for /output/deploy/landing-page endpoint.

    Deploys provided HTML to Vercel using per-client credentials.
    """

    @pytest.fixture(autouse=True)
    def _setup_client_store(self):
        """Set up mock client store for deployment tests."""
        from unittest.mock import MagicMock
        from src.multi_tenant.models import ClientCredentials

        mock_store = MagicMock()
        mock_store.get_credentials.return_value = ClientCredentials(
            client_id="test",
            display_name="Test Client",
            vercel_token="test-vercel-token",
        )
        app.state.client_store = mock_store
        yield
        app.state.client_store = None

    @patch("src.multi_tenant.client_factory.build_vercel_client")
    def test_deploy_landing_page_returns_success(self, mock_build_vercel, client):
        """Should return success with valid payload."""
        mock_vercel = MagicMock()
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.url = "https://test-client.vercel.app"
        mock_result.deployment_id = "dpl_123"
        mock_result.project_name = "test-client"
        mock_result.mode = "live"
        mock_result.error = None
        mock_vercel.deploy_html.return_value = mock_result
        mock_build_vercel.return_value = mock_vercel

        response = client.post("/output/deploy/landing-page", json={
            "client_id": "test",
            "client_name": "Test Client",
            "html": "<html><body>Test</body></html>",
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "mode" in data

    @patch("src.multi_tenant.client_factory.build_vercel_client")
    def test_deploy_landing_page_mock_mode_structure(self, mock_build_vercel, client):
        """Mock mode should return expected structure."""
        mock_vercel = MagicMock()
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.url = "https://greenleaf-landscaping.vercel.app"
        mock_result.deployment_id = "dpl_mock_123"
        mock_result.project_name = "greenleaf-landscaping"
        mock_result.mode = "mock"
        mock_result.error = None
        mock_vercel.deploy_html.return_value = mock_result
        mock_build_vercel.return_value = mock_vercel

        response = client.post("/output/deploy/landing-page", json={
            "client_id": "test",
            "client_name": "GreenLeaf Landscaping",
            "html": "<html><body>GreenLeaf Landing Page</body></html>",
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["mode"] == "mock"
        assert "deployment_url" in data
        assert "greenleaf-landscaping" in data["deployment_url"].lower()

    @patch("src.multi_tenant.client_factory.build_vercel_client")
    def test_deploy_landing_page_accepts_full_payload(self, mock_build_vercel, client):
        """Should accept full payload with html content."""
        mock_vercel = MagicMock()
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.url = "https://greenleaf-landscaping.vercel.app"
        mock_result.deployment_id = "dpl_456"
        mock_result.project_name = "greenleaf-landscaping"
        mock_result.mode = "live"
        mock_result.error = None
        mock_vercel.deploy_html.return_value = mock_result
        mock_build_vercel.return_value = mock_vercel

        response = client.post("/output/deploy/landing-page", json={
            "client_id": "test",
            "client_name": "GreenLeaf Landscaping",
            "html": "<html><head><title>GreenLeaf</title></head><body>Landing Page</body></html>",
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
