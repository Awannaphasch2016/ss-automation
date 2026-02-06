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

from src.fulfillment.extract_brief import (
    extract_brief_from_transcript,
    _parse_json,
    BriefExtractionResult,
)


class TestBriefExtraction:
    """Test brief extraction with mocked LLM calls."""

    @patch("src.fulfillment.extract_brief._call_openrouter")
    def test_brief_returns_valid_structure(self, mock_call):
        """Brief should have all required fields."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '''{"client_name": "Test Co", "client_brief": {"business_name": "Test Co", "industry": "Tech", "core_promise": "We help you grow", "primary_persona": "Business owners", "pain_points": ["Pain 1"], "proof_points": ["Proof 1"], "unique_mechanism": "Our process"}, "extraction_confidence": "high", "missing_fields": []}'''
                }
            }],
            "model": "anthropic/claude-sonnet-4",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }

        result = extract_brief_from_transcript(
            transcript="Test transcript",
        )

        assert isinstance(result, BriefExtractionResult)
        assert result.step == 1
        assert result.step_name == "Client Brief Extracted"
        assert result.client_name is not None
        assert result.client_brief is not None

    @patch("src.fulfillment.extract_brief._call_openrouter")
    def test_brief_has_step2_flat_fields(self, mock_call):
        """Brief should have flat fields for Step 2 compatibility."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '''{"client_name": "Test Co", "client_brief": {"business_name": "Test Co", "industry": "Tech", "core_promise": "We help", "primary_persona": "Owners", "pain_points": ["Pain 1", "Pain 2"], "proof_points": ["Proof 1", "Proof 2"], "unique_mechanism": "Process"}, "extraction_confidence": "high", "missing_fields": []}'''
                }
            }],
            "model": "anthropic/claude-sonnet-4",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }

        result = extract_brief_from_transcript(
            transcript="Test transcript",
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

    @patch("src.fulfillment.extract_brief._call_openrouter")
    def test_brief_to_dict(self, mock_call):
        """to_dict() should return serializable dict."""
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
            transcript="Test transcript",
        )

        data = result.to_dict()

        assert isinstance(data, dict)
        assert "client_name" in data
        assert "client_brief" in data
        assert "step" in data
        assert "step_name" in data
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

    @patch("src.fulfillment.extract_brief._call_openrouter")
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
        )

        assert result.client_name == "Test Co"
        assert result.client_brief["business_name"] == "Test Co"
        assert result.extraction_confidence == "high"

    @patch("src.fulfillment.extract_brief._call_openrouter")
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
            )

    @patch("src.fulfillment.extract_brief.OPENROUTER_API_KEY", "")
    def test_live_extraction_no_api_key(self):
        """Missing API key should raise RuntimeError."""
        # Need to reimport to pick up the patched value
        from src.fulfillment.extract_brief import _call_openrouter

        with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY not configured"):
            _call_openrouter("test prompt")


class TestBriefExtractionResult:
    """Test BriefExtractionResult dataclass."""

    def test_default_values(self):
        """Result should have sensible defaults."""
        result = BriefExtractionResult(
            client_name="Test",
            client_brief={"key": "value"},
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
            model="test-model",
            input_tokens=100,
            output_tokens=50,
        )

        data = result.to_dict()

        # Should include public fields
        assert "client_name" in data
        assert "client_brief" in data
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

    @patch("src.fulfillment.extract_brief._call_openrouter")
    def test_step2_compatibility(self, mock_call):
        """Output should be compatible with Step 2's /generate/copy endpoint."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '''{"client_name": "Test Co", "client_brief": {"business_name": "Test Co", "industry": "Tech", "core_promise": "We help", "primary_persona": "Owners", "pain_points": ["Pain 1"], "proof_points": ["Proof 1"], "unique_mechanism": "Process"}, "extraction_confidence": "high", "missing_fields": []}'''
                }
            }],
            "model": "anthropic/claude-sonnet-4",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }

        result = extract_brief_from_transcript(transcript="Test transcript")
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

    @patch("src.fulfillment.extract_brief._call_openrouter")
    def test_pain_points_is_array(self, mock_call):
        """pain_points should be an array for Step 2 iteration."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '''{"client_name": "Test Co", "client_brief": {"business_name": "Test Co", "industry": "Tech", "pain_points": ["Pain 1", "Pain 2", "Pain 3"]}, "extraction_confidence": "high", "missing_fields": []}'''
                }
            }],
            "model": "anthropic/claude-sonnet-4",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }

        result = extract_brief_from_transcript(transcript="Test transcript")
        brief = result.client_brief

        assert isinstance(brief["pain_points"], list)
        assert len(brief["pain_points"]) > 0

    @patch("src.fulfillment.extract_brief._call_openrouter")
    def test_proof_points_is_array(self, mock_call):
        """proof_points should be an array for Step 2 iteration."""
        mock_call.return_value = {
            "choices": [{
                "message": {
                    "content": '''{"client_name": "Test Co", "client_brief": {"business_name": "Test Co", "industry": "Tech", "proof_points": ["Proof 1", "Proof 2", "Proof 3"]}, "extraction_confidence": "high", "missing_fields": []}'''
                }
            }],
            "model": "anthropic/claude-sonnet-4",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }

        result = extract_brief_from_transcript(transcript="Test transcript")
        brief = result.client_brief

        assert isinstance(brief["proof_points"], list)
        assert len(brief["proof_points"]) > 0
