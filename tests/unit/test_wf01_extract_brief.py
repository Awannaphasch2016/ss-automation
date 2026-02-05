"""
Unit tests for WF-01: LLM-Based Client Brief Extraction

Tests cover:
1. Mock mode returns valid structured brief
2. Output schema compatibility with Step 2
3. JSON parsing handles edge cases
4. Missing fields detection
"""

import pytest
from unittest.mock import patch, MagicMock

from src.fulfillment.wf01_extract_brief import (
    extract_brief_from_transcript,
    _parse_json,
    _get_mock_brief,
    BriefExtractionResult,
)


class TestMockBriefExtraction:
    """Test mock mode brief extraction."""

    def test_mock_brief_returns_valid_structure(self):
        """Mock brief should have all required fields."""
        result = extract_brief_from_transcript(
            transcript="Test transcript",
            mock=True,
        )

        assert isinstance(result, BriefExtractionResult)
        assert result.mock is True
        assert result.step == 1
        assert result.step_name == "Client Brief Extracted"
        assert result.client_name is not None
        assert result.client_brief is not None

    def test_mock_brief_has_step2_flat_fields(self):
        """Mock brief should have flat fields for Step 2 compatibility."""
        result = extract_brief_from_transcript(
            transcript="Test transcript",
            mock=True,
        )

        brief = result.client_brief

        # Step 2 required flat fields
        assert "business_name" in brief
        assert "industry" in brief
        assert "core_promise" in brief
        assert "primary_persona" in brief
        assert "pain_points" in brief
        assert "proof_points" in brief
        assert "unique_mechanism" in brief

        # Verify types
        assert isinstance(brief["pain_points"], list)
        assert isinstance(brief["proof_points"], list)

    def test_mock_brief_has_agency_copywriting_fields(self):
        """Mock brief should have extended fields for agency-copywriting skill."""
        result = extract_brief_from_transcript(
            transcript="Test transcript",
            mock=True,
        )

        brief = result.client_brief

        # Agency-copywriting extended fields
        assert "company" in brief
        assert "target_audience" in brief
        assert "outcomes" in brief
        assert "proof" in brief
        assert "mechanism" in brief
        assert "offer" in brief
        assert "differentiator" in brief

        # Verify nested structure
        assert "name" in brief["company"]
        assert "primary_persona" in brief["target_audience"]
        assert "primary" in brief["outcomes"]
        assert "clients_served" in brief["proof"]
        assert "name" in brief["mechanism"]
        assert "included" in brief["offer"]

    def test_mock_brief_uses_client_name_hint(self):
        """Mock brief should use client_name_hint when provided."""
        result = extract_brief_from_transcript(
            transcript="Test transcript",
            mock=True,
            client_name_hint="Custom Client Name",
        )

        assert result.client_name == "Custom Client Name"
        assert result.client_brief["business_name"] == "Custom Client Name"

    def test_mock_brief_to_dict(self):
        """to_dict() should return serializable dict."""
        result = extract_brief_from_transcript(
            transcript="Test transcript",
            mock=True,
        )

        data = result.to_dict()

        assert isinstance(data, dict)
        assert "client_name" in data
        assert "client_brief" in data
        assert "mock" in data
        assert "step" in data
        assert "step_name" in data
        assert data["mock"] is True
        assert data["step"] == 1


class TestJsonParsing:
    """Test JSON parsing from LLM responses."""

    def test_parse_clean_json(self):
        """Parse clean JSON response."""
        content = '{"client_name": "Test", "value": 123}'
        result = _parse_json(content)

        assert result["client_name"] == "Test"
        assert result["value"] == 123

    def test_parse_json_with_markdown_code_block(self):
        """Parse JSON wrapped in markdown code blocks."""
        content = '''```json
{"client_name": "Test", "value": 123}
```'''
        result = _parse_json(content)

        assert result["client_name"] == "Test"

    def test_parse_json_with_leading_text(self):
        """Parse JSON with leading text before the object."""
        content = '''Here is the extracted brief:
{"client_name": "Test", "value": 123}'''
        result = _parse_json(content)

        assert result["client_name"] == "Test"

    def test_parse_json_with_trailing_text(self):
        """Parse JSON with trailing text after the object."""
        content = '''{"client_name": "Test", "value": 123}
I hope this helps!'''
        result = _parse_json(content)

        assert result["client_name"] == "Test"

    def test_parse_invalid_json_raises_error(self):
        """Invalid JSON should raise ValueError."""
        content = "This is not JSON at all"

        with pytest.raises(ValueError, match="LLM returned invalid JSON"):
            _parse_json(content)


class TestLiveExtraction:
    """Test live LLM extraction (mocked API calls)."""

    @patch("src.fulfillment.wf01_extract_brief._call_openrouter")
    def test_live_extraction_success(self, mock_call):
        """Successful LLM extraction should return valid result."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '''{"client_name": "Test Co", "client_brief": {"business_name": "Test Co", "industry": "Tech"}, "extraction_confidence": "high", "missing_fields": []}'''
                }
            }],
            "model": "anthropic/claude-sonnet-4",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }

        result = extract_brief_from_transcript(
            transcript="Interview with Test Co...",
            mock=False,
        )

        assert result.client_name == "Test Co"
        assert result.client_brief["business_name"] == "Test Co"
        assert result.mock is False
        assert result.extraction_confidence == "high"

    @patch("src.fulfillment.wf01_extract_brief._call_openrouter")
    def test_live_extraction_missing_fields(self, mock_call):
        """Missing required fields should raise ValueError."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '{"some_field": "value"}'  # Missing client_name and client_brief
                }
            }],
        }

        with pytest.raises(ValueError, match="Missing required fields"):
            extract_brief_from_transcript(
                transcript="Interview transcript",
                mock=False,
            )

    @patch("src.fulfillment.wf01_extract_brief.OPENROUTER_API_KEY", "")
    def test_live_extraction_no_api_key(self):
        """Missing API key should raise RuntimeError."""
        # Need to reimport to pick up the patched value
        from src.fulfillment.wf01_extract_brief import _call_openrouter

        with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY not configured"):
            _call_openrouter("test prompt")


class TestBriefExtractionResult:
    """Test BriefExtractionResult dataclass."""

    def test_default_values(self):
        """Result should have sensible defaults."""
        result = BriefExtractionResult(
            client_name="Test",
            client_brief={"key": "value"},
            mock=False,
        )

        assert result.step == 1
        assert result.step_name == "Client Brief Extracted"
        assert result.extraction_confidence == "medium"
        assert result.missing_fields == []

    def test_to_dict_serialization(self):
        """to_dict should not include internal fields."""
        result = BriefExtractionResult(
            client_name="Test",
            client_brief={"key": "value"},
            mock=False,
            model="test-model",
            input_tokens=100,
            output_tokens=50,
        )

        data = result.to_dict()

        # Should include public fields
        assert "client_name" in data
        assert "client_brief" in data
        assert "mock" in data
        assert "step" in data
        assert "step_name" in data
        assert "extraction_confidence" in data
        assert "missing_fields" in data

        # Should not include internal fields
        assert "model" not in data
        assert "input_tokens" not in data
        assert "output_tokens" not in data


class TestOutputCompatibility:
    """Test output compatibility with downstream steps."""

    def test_step2_compatibility(self):
        """Output should be compatible with Step 2's /generate/copy endpoint."""
        result = _get_mock_brief()
        brief = result.client_brief

        # Step 2 reads these fields from client_brief.get()
        # See output_api.py:154-270 for Step 2's field access
        required_fields = [
            "industry",
            "core_promise",
            "primary_persona",
            "pain_points",
            "proof_points",
            "unique_mechanism",
            "business_name",
        ]

        for field in required_fields:
            assert field in brief, f"Missing Step 2 required field: {field}"

    def test_pain_points_is_array(self):
        """pain_points should be an array for Step 2 iteration."""
        result = _get_mock_brief()
        brief = result.client_brief

        assert isinstance(brief["pain_points"], list)
        assert len(brief["pain_points"]) > 0

    def test_proof_points_is_array(self):
        """proof_points should be an array for Step 2 iteration."""
        result = _get_mock_brief()
        brief = result.client_brief

        assert isinstance(brief["proof_points"], list)
        assert len(brief["proof_points"]) > 0
