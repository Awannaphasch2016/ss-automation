"""
Unit tests for Meta Ads targeting sanitizer.

TDD approach: These tests define the expected behavior.
The sanitizer must pass all tests before being wired to n8n.
"""

import pytest

from src.meta_ads.targeting_sanitizer import sanitize_targeting, validate_wf10_input


class TestSanitizeTargeting:
    """Test targeting sanitization logic."""

    def test_interests_with_string_names_are_removed(self):
        """Interests with string names (not IDs) should be removed."""
        targeting = {
            "age_min": 25,
            "age_max": 55,
            "interests": [
                "Entrepreneurship",
                "Small business",
                "Business strategy",
            ],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "interests" not in result
        assert result["age_min"] == 25
        assert result["age_max"] == 55
        assert result["geo_locations"] == {"countries": ["US"]}

    def test_interests_with_numeric_string_ids_are_preserved(self):
        """Interests with numeric string IDs should be preserved."""
        targeting = {
            "age_min": 25,
            "interests": ["6003139626421", "6003107902433"],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "interests" in result
        assert result["interests"] == ["6003139626421", "6003107902433"]

    def test_interests_with_object_format_preserved(self):
        """Interests as objects with id field should be preserved."""
        targeting = {
            "interests": [
                {"id": "6003139626421", "name": "Entrepreneurship"},
                {"id": "6003107902433", "name": "Small business"},
            ],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        # Objects are preserved (not strings, so not removed)
        assert "interests" in result

    def test_genders_all_is_removed(self):
        """Genders ["all"] is invalid and should be removed."""
        targeting = {
            "age_min": 25,
            "genders": ["all"],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "genders" not in result

    def test_empty_genders_is_removed(self):
        """Empty genders array should be removed."""
        targeting = {
            "age_min": 25,
            "genders": [],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "genders" not in result

    def test_valid_genders_preserved(self):
        """Valid genders [1] or [2] should be preserved."""
        targeting = {
            "genders": [1, 2],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "genders" in result
        assert result["genders"] == [1, 2]

    def test_genders_with_string_names_removed(self):
        """Genders with string names like 'male'/'female' should be removed."""
        targeting = {
            "age_min": 40,
            "age_max": 65,
            "genders": ["male", "female"],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "genders" not in result
        assert result["age_min"] == 40
        assert result["age_max"] == 65

    def test_empty_custom_audiences_is_removed(self):
        """Empty custom_audiences array should be removed."""
        targeting = {
            "age_min": 25,
            "custom_audiences": [],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "custom_audiences" not in result

    def test_non_empty_custom_audiences_preserved(self):
        """Non-empty custom_audiences with valid IDs should be preserved."""
        targeting = {
            "custom_audiences": [{"id": "123456789"}],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "custom_audiences" in result

    def test_custom_audiences_with_string_names_removed(self):
        """custom_audiences with string names (not IDs) should be removed."""
        targeting = {
            "age_min": 40,
            "age_max": 65,
            "custom_audiences": [
                "Homeowners in Austin metro",
                "High income households",
            ],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "custom_audiences" not in result
        assert result["age_min"] == 40
        assert result["age_max"] == 65

    def test_custom_audiences_without_id_field_removed(self):
        """custom_audiences objects without id field should be removed."""
        targeting = {
            "custom_audiences": [
                {"name": "My Audience"},  # Missing id field
            ],
            "geo_locations": {"countries": ["US"]},
        }

        result = sanitize_targeting(targeting)

        assert "custom_audiences" not in result

    def test_geo_locations_default_added_if_missing(self):
        """geo_locations should be added with default if missing."""
        targeting = {
            "age_min": 25,
            "age_max": 55,
        }

        result = sanitize_targeting(targeting)

        assert "geo_locations" in result
        assert result["geo_locations"]["countries"] == ["US"]

    def test_none_input_returns_default(self):
        """None input should return default targeting."""
        result = sanitize_targeting(None)

        assert result == {"geo_locations": {"countries": ["US"]}}

    def test_complex_invalid_targeting_fully_sanitized(self):
        """Complex targeting with multiple issues should be fully sanitized."""
        targeting = {
            "age_min": 25,
            "age_max": 55,
            "genders": ["all"],
            "interests": [
                "Entrepreneurship",
                "Small business",
                "Business growth",
            ],
            "custom_audiences": [],
            # geo_locations missing - should be added
        }

        result = sanitize_targeting(targeting)

        # All invalid fields removed
        assert "interests" not in result
        assert "genders" not in result
        assert "custom_audiences" not in result
        # Valid fields preserved
        assert result["age_min"] == 25
        assert result["age_max"] == 55
        # Default geo_locations added
        assert result["geo_locations"] == {"countries": ["US"]}


class TestValidateWF10Input:
    """Test full WF-10 input validation."""

    def test_valid_input_passes(self):
        """Valid input should pass validation."""
        data = {
            "campaign": {
                "name": "GreenLeaf Landscaping - Lead Gen",
                "objective": "OUTCOME_TRAFFIC",
                "status": "PAUSED",
            },
            "adset": {
                "name": "GreenLeaf - Target Audience",
                "daily_budget": 25.00,
                "optimization_goal": "LANDING_PAGE_VIEWS",
                "status": "PAUSED",
                "targeting": {"geo_locations": {"countries": ["US"]}},
            },
            "ad": {
                "name": "GreenLeaf - Hero Ad v1",
                "status": "PAUSED",
                "creative": {
                    "headline": "Transform Your Yard",
                    "message": "Premium landscaping services",
                },
            },
            "landing_page_url": "https://greenleaf.vercel.app",
        }

        result = validate_wf10_input(data)

        assert result["campaign"]["name"] == "GreenLeaf Landscaping - Lead Gen"
        assert result["adset"]["daily_budget"] == "2500"  # Converted to cents
        assert result["page_id"] == "109909195416368"

    def test_missing_campaign_raises_error(self):
        """Missing campaign section should raise ValueError."""
        data = {
            "adset": {"name": "Test", "daily_budget": 25, "optimization_goal": "REACH"},
            "ad": {"name": "Test"},
        }

        with pytest.raises(ValueError, match="Missing section: campaign"):
            validate_wf10_input(data)

    def test_missing_campaign_name_raises_error(self):
        """Missing campaign.name should raise ValueError."""
        data = {
            "campaign": {"objective": "TRAFFIC"},
            "adset": {"name": "Test", "daily_budget": 25, "optimization_goal": "REACH"},
            "ad": {"name": "Test"},
        }

        with pytest.raises(ValueError, match="Missing campaign.name"):
            validate_wf10_input(data)

    def test_targeting_sanitized_in_validation(self):
        """Targeting should be sanitized during validation."""
        data = {
            "campaign": {"name": "Test", "objective": "TRAFFIC"},
            "adset": {
                "name": "Test",
                "daily_budget": 25,
                "optimization_goal": "REACH",
                "targeting": {
                    "age_min": 25,
                    "interests": ["Entrepreneurship", "Small business"],  # Invalid
                    "genders": ["all"],  # Invalid
                },
            },
            "ad": {"name": "Test"},
        }

        result = validate_wf10_input(data)

        # Invalid fields removed
        assert "interests" not in result["adset"]["targeting"]
        assert "genders" not in result["adset"]["targeting"]
        # Valid fields preserved
        assert result["adset"]["targeting"]["age_min"] == 25
        # Default geo_locations added
        assert "geo_locations" in result["adset"]["targeting"]

    def test_page_id_injected_into_creative(self):
        """page_id should be injected into creative if not provided."""
        data = {
            "campaign": {"name": "Test", "objective": "TRAFFIC"},
            "adset": {"name": "Test", "daily_budget": 25, "optimization_goal": "REACH"},
            "ad": {"name": "Test", "creative": {"headline": "Test"}},
        }

        result = validate_wf10_input(data)

        assert result["ad"]["creative"]["page_id"] == "109909195416368"
