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

import pytest
from fastapi.testclient import TestClient

from src.api.main import app


@pytest.fixture
def client():
    """Create test client with reset global state."""
    # Reset any global state
    import src.pipeline.output_api as output_api
    output_api._output_store.clear()
    return TestClient(app)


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
