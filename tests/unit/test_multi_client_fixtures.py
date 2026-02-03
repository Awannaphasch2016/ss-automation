"""
Tests for multi-client parameterized fixture pattern.

These tests verify:
1. Fixture loading works for all registered clients
2. Targeting sanitizer handles all client data correctly
3. Both greenleaf and flowstack fixtures pass validation
"""

import pytest

from src.meta_ads.targeting_sanitizer import sanitize_targeting, validate_wf10_input


class TestClientFixtureLoading:
    """Test that fixture pattern works correctly."""

    def test_webhook_input_has_client_name(self, webhook_input):
        """All clients have client_name field."""
        assert "client_name" in webhook_input
        assert webhook_input["client_name"] is not None

    def test_webhook_input_has_client_brief(self, webhook_input):
        """All clients have complete client_brief."""
        assert "client_brief" in webhook_input
        brief = webhook_input["client_brief"]

        # Required fields
        assert brief["business_name"] is not None
        assert brief["industry"] is not None
        assert brief["location"] is not None
        assert len(brief["pain_points"]) > 0
        assert len(brief["desires"]) > 0
        assert brief["core_promise"] is not None

    def test_wf10_input_has_required_sections(self, wf10_input):
        """All clients have campaign, adset, ad sections."""
        assert "campaign" in wf10_input
        assert "adset" in wf10_input
        assert "ad" in wf10_input

    def test_client_tag_added(self, webhook_input):
        """_test_client tag is added for debugging."""
        assert "_test_client" in webhook_input
        assert webhook_input["_test_client"] in ["greenleaf", "flowstack"]


class TestTargetingSanitizerMultiClient:
    """Test targeting sanitizer with all client data."""

    def test_sanitizes_targeting_for_all_clients(self, wf10_input):
        """Targeting sanitization works for all clients."""
        targeting = wf10_input["adset"].get("targeting", {})
        result = sanitize_targeting(targeting)

        # geo_locations must exist after sanitization
        assert "geo_locations" in result

        # Invalid interests (string names) should be removed
        if "interests" in result:
            # All remaining interests should be valid (numeric IDs or objects with id)
            for interest in result["interests"]:
                if isinstance(interest, str):
                    assert interest.isdigit(), f"Invalid interest: {interest}"
                elif isinstance(interest, dict):
                    assert "id" in interest, f"Interest missing id: {interest}"

    def test_validates_wf10_input_for_all_clients(self, wf10_input):
        """Full WF-10 validation passes for all clients."""
        # Remove _test_client before validation (it's not part of the schema)
        input_copy = {k: v for k, v in wf10_input.items() if k != "_test_client"}

        result = validate_wf10_input(input_copy)

        # Validation should succeed
        assert result["campaign"]["name"] is not None
        assert result["adset"]["daily_budget"].isdigit()  # Converted to cents
        assert result["page_id"] == "109909195416368"


class TestClientSpecificBehavior:
    """Tests that verify client-specific expectations."""

    @pytest.mark.parametrize(
        "client,expected_industry",
        [
            ("greenleaf", "Landscaping Services"),
            ("flowstack", "Business Automation Consulting"),
        ],
    )
    def test_client_industry_matches(self, load_client, client, expected_industry):
        """Verify each client has correct industry."""
        data = load_client(client, "webhook_input")
        assert data["client_brief"]["industry"] == expected_industry

    @pytest.mark.parametrize(
        "client,expected_location",
        [
            ("greenleaf", "Austin, TX"),
            ("flowstack", "Munich, Germany"),
        ],
    )
    def test_client_location_matches(self, load_client, client, expected_location):
        """Verify each client has correct location."""
        data = load_client(client, "webhook_input")
        assert data["client_brief"]["location"] == expected_location


class TestFactoryFixture:
    """Test the factory fixture for custom scenarios."""

    def test_can_load_multiple_clients_in_one_test(self, load_client):
        """Factory allows comparing clients side-by-side."""
        greenleaf = load_client("greenleaf", "webhook_input")
        flowstack = load_client("flowstack", "webhook_input")

        # Verify they're different clients
        assert greenleaf["client_name"] != flowstack["client_name"]
        assert greenleaf["client_brief"]["industry"] != flowstack["client_brief"]["industry"]

    def test_can_load_different_fixture_types(self, load_client):
        """Factory can load any fixture type for any client."""
        webhook = load_client("greenleaf", "webhook_input")
        wf10 = load_client("greenleaf", "wf10_input")

        # Same client, different fixture types
        assert webhook["client_name"] == wf10["client_name"]
        assert "client_brief" in webhook
        assert "campaign" in wf10
