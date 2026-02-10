"""
Unit tests for Copy Resolution Utility.

Tests that ID references in campaign structures are correctly resolved
to actual text from copy packages.
"""

import pytest
from src.pipeline.copy_resolver import (
    resolve_headline_id,
    resolve_primary_text_id,
    resolve_description_id,
    resolve_campaign_copy,
    validate_copy_resolution,
)


@pytest.fixture
def copy_package():
    """Sample copy package from Step 2."""
    return {
        "headlines": [
            {"id": "h_1", "text": "Transform Your Lawn Today", "headline_type": "A_result", "angle": "PROFIT"},
            {"id": "h_2", "text": "Tired of Brown Patches?", "headline_type": "C_pain", "angle": "TIME"},
            {"id": "h_3", "text": "Our 3-Step Green System", "headline_type": "B_mechanism", "angle": "SYSTEM"},
        ],
        "primary_text_variations": [
            {
                "id": "pt_1",
                "text": "Tired of spending weekends on yard work? Our professional landscaping team transforms your outdoor space.",
                "style": "problem_solution",
                "angle": "TIME",
            },
            {
                "id": "pt_2",
                "text": "Join 500+ Austin homeowners who've reclaimed their weekends with GreenLeaf.",
                "style": "social_proof",
                "angle": "PROFIT",
            },
        ],
        "descriptions": [
            {"id": "d_1", "text": "Free estimates available"},
            {"id": "d_2", "text": "Licensed & insured"},
        ],
    }


@pytest.fixture
def copy_package_nested():
    """Copy package with nested meta_ad_copy structure (as returned by API)."""
    return {
        "messaging_foundation": {"headline": "Transform Your Business"},
        "landing_page_copy": {"hero_headline": "Welcome"},
        "meta_ad_copy": {
            "headlines": [
                {"id": "h_1", "text": "Nested Headline 1"},
                {"id": "h_2", "text": "Nested Headline 2"},
            ],
            "primary_text_variations": [
                {"id": "pt_1", "text": "Nested primary text"},
            ],
            "descriptions": [
                {"id": "d_1", "text": "Nested description"},
            ],
        },
    }


@pytest.fixture
def campaign_package_with_ids():
    """Campaign package from Step 4 with ID references (parent-child structure)."""
    return {
        "meta_ads": {
            "campaign": {
                "name": "GreenLeaf - Lead Gen",
                "objective": "OUTCOME_LEADS",
                "daily_budget": 50,
                "special_ad_categories": [],
            },
            "ad_sets": [
                {
                    "name": "Austin Homeowners 30-65",
                    "billing_event": "IMPRESSIONS",
                    "optimization_goal": "LANDING_PAGE_VIEWS",
                    "bid_amount": 2.00,
                    "targeting": {
                        "geo_locations": {"countries": ["US"]},
                        "age_min": 30,
                        "age_max": 65,
                    },
                    "ads": [
                        {
                            "name": "GreenLeaf - Primary Ad",
                            "creative": {
                                "headline_id": "h_1",
                                "primary_text_id": "pt_1",
                                "description_id": "d_1",
                                "cta": "GET_QUOTE",
                                "image_url": "https://example.com/landscaping-hero.jpg",
                            },
                        },
                        {
                            "name": "GreenLeaf - Social Proof Ad",
                            "creative": {
                                "headline_id": "h_2",
                                "primary_text_id": "pt_2",
                                "description_id": "d_2",
                                "cta": "LEARN_MORE",
                            },
                        },
                    ],
                }
            ],
        }
    }


class TestResolveHeadlineId:
    """Tests for resolve_headline_id function."""

    def test_resolves_existing_id(self, copy_package):
        """Should resolve h_1 to actual text."""
        result = resolve_headline_id("h_1", copy_package)
        assert result == "Transform Your Lawn Today"

    def test_resolves_different_ids(self, copy_package):
        """Should resolve different headline IDs."""
        assert resolve_headline_id("h_2", copy_package) == "Tired of Brown Patches?"
        assert resolve_headline_id("h_3", copy_package) == "Our 3-Step Green System"

    def test_returns_none_for_missing_id(self, copy_package):
        """Should return None for non-existent ID."""
        result = resolve_headline_id("h_99", copy_package)
        assert result is None

    def test_handles_empty_package(self):
        """Should handle empty copy package."""
        result = resolve_headline_id("h_1", {})
        assert result is None

    def test_handles_nested_structure(self, copy_package_nested):
        """Should find headlines in nested meta_ad_copy."""
        result = resolve_headline_id("h_1", copy_package_nested)
        assert result == "Nested Headline 1"


class TestResolvePrimaryTextId:
    """Tests for resolve_primary_text_id function."""

    def test_resolves_existing_id(self, copy_package):
        """Should resolve pt_1 to actual text."""
        result = resolve_primary_text_id("pt_1", copy_package)
        assert "Tired of spending weekends" in result

    def test_returns_none_for_missing_id(self, copy_package):
        """Should return None for non-existent ID."""
        result = resolve_primary_text_id("pt_99", copy_package)
        assert result is None

    def test_handles_nested_structure(self, copy_package_nested):
        """Should find primary text in nested meta_ad_copy."""
        result = resolve_primary_text_id("pt_1", copy_package_nested)
        assert result == "Nested primary text"


class TestResolveDescriptionId:
    """Tests for resolve_description_id function."""

    def test_resolves_existing_id(self, copy_package):
        """Should resolve d_1 to actual text."""
        result = resolve_description_id("d_1", copy_package)
        assert result == "Free estimates available"

    def test_returns_none_for_missing_id(self, copy_package):
        """Should return None for non-existent ID."""
        result = resolve_description_id("d_99", copy_package)
        assert result is None

    def test_handles_nested_structure(self, copy_package_nested):
        """Should find descriptions in nested meta_ad_copy."""
        result = resolve_description_id("d_1", copy_package_nested)
        assert result == "Nested description"


class TestResolveCampaignCopy:
    """Tests for resolve_campaign_copy main function."""

    def test_resolves_all_ids_in_campaign(self, campaign_package_with_ids, copy_package):
        """Should resolve all ID references in campaign package."""
        result = resolve_campaign_copy(campaign_package_with_ids, copy_package)

        # First ad (nested under ad_sets[0])
        ad1 = result["meta_ads"]["ad_sets"][0]["ads"][0]
        assert ad1["creative"]["headline"] == "Transform Your Lawn Today"
        assert "Tired of spending weekends" in ad1["creative"]["primary_text"]
        assert ad1["creative"]["description"] == "Free estimates available"

        # Second ad
        ad2 = result["meta_ads"]["ad_sets"][0]["ads"][1]
        assert ad2["creative"]["headline"] == "Tired of Brown Patches?"
        assert "Join 500+" in ad2["creative"]["primary_text"]
        assert ad2["creative"]["description"] == "Licensed & insured"

    def test_preserves_audit_trail(self, campaign_package_with_ids, copy_package):
        """Should preserve original IDs in _*_id fields."""
        result = resolve_campaign_copy(campaign_package_with_ids, copy_package)

        ad1 = result["meta_ads"]["ad_sets"][0]["ads"][0]
        assert ad1["creative"]["_headline_id"] == "h_1"
        assert ad1["creative"]["_primary_text_id"] == "pt_1"
        assert ad1["creative"]["_description_id"] == "d_1"

    def test_removes_original_id_fields(self, campaign_package_with_ids, copy_package):
        """Should remove headline_id after resolution."""
        result = resolve_campaign_copy(campaign_package_with_ids, copy_package)

        ad1 = result["meta_ads"]["ad_sets"][0]["ads"][0]
        assert "headline_id" not in ad1["creative"]
        assert "primary_text_id" not in ad1["creative"]
        assert "description_id" not in ad1["creative"]

    def test_preserves_other_fields(self, campaign_package_with_ids, copy_package):
        """Should preserve non-ID fields like cta and image_url."""
        result = resolve_campaign_copy(campaign_package_with_ids, copy_package)

        ad1 = result["meta_ads"]["ad_sets"][0]["ads"][0]
        assert ad1["creative"]["cta"] == "GET_QUOTE"
        assert ad1["creative"]["image_url"] == "https://example.com/landscaping-hero.jpg"

    def test_preserves_campaign_and_adset_data(self, campaign_package_with_ids, copy_package):
        """Should not modify campaign or ad_set configuration."""
        result = resolve_campaign_copy(campaign_package_with_ids, copy_package)

        assert result["meta_ads"]["campaign"]["name"] == "GreenLeaf - Lead Gen"
        assert result["meta_ads"]["campaign"]["daily_budget"] == 50
        assert result["meta_ads"]["ad_sets"][0]["billing_event"] == "IMPRESSIONS"
        assert result["meta_ads"]["ad_sets"][0]["bid_amount"] == 2.00

    def test_handles_empty_input(self):
        """Should handle empty campaign package."""
        result = resolve_campaign_copy({}, {})
        assert result == {}

    def test_handles_none_input(self):
        """Should handle None input."""
        result = resolve_campaign_copy(None, {})
        assert result is None

    def test_does_not_mutate_original(self, campaign_package_with_ids, copy_package):
        """Should not mutate the original campaign_package."""
        original_headline_id = campaign_package_with_ids["meta_ads"]["ad_sets"][0]["ads"][0]["creative"]["headline_id"]
        resolve_campaign_copy(campaign_package_with_ids, copy_package)
        assert campaign_package_with_ids["meta_ads"]["ad_sets"][0]["ads"][0]["creative"]["headline_id"] == original_headline_id


class TestValidateCopyResolution:
    """Tests for validate_copy_resolution function."""

    def test_passes_for_resolved_package(self, campaign_package_with_ids, copy_package):
        """Should pass validation for fully resolved package."""
        resolved = resolve_campaign_copy(campaign_package_with_ids, copy_package)
        is_valid, unresolved = validate_copy_resolution(resolved)

        assert is_valid is True
        assert unresolved == []

    def test_fails_for_unresolved_ids(self, campaign_package_with_ids):
        """Should fail validation when IDs are not resolved."""
        is_valid, unresolved = validate_copy_resolution(campaign_package_with_ids)

        assert is_valid is False
        assert "ad_sets[0].ads[0].creative.headline_id" in unresolved
        assert "ad_sets[0].ads[0].creative.primary_text_id" in unresolved

    def test_reports_missing_required_text(self):
        """Should report missing required text fields."""
        package = {
            "meta_ads": {
                "ad_sets": [
                    {
                        "name": "Test Ad Set",
                        "ads": [
                            {"name": "Test Ad", "creative": {"cta": "LEARN_MORE"}}
                        ],
                    }
                ]
            }
        }
        is_valid, unresolved = validate_copy_resolution(package)

        assert is_valid is False
        assert "ad_sets[0].ads[0].creative.headline (missing)" in unresolved
        assert "ad_sets[0].ads[0].creative.primary_text (missing)" in unresolved
