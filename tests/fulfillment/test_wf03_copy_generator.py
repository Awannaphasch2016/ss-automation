"""
Tests for WF-03 Copy Generator (Auto3).

Four-Tier Testing Strategy (N18):
- Tier 1: Unit tests for pure logic (mocked LLM)
- Tier 2: Composition tests for function chains
- Tier 3: E2E tests for API contracts (what n8n would call)

Dependencies mocked:
- OpenRouter API (LLM calls)
- Google Drive (optional save)
- ClickUp (optional task creation)

Run:
    pytest tests/fulfillment/test_wf03_copy_generator.py -v
    pytest tests/fulfillment/test_wf03_copy_generator.py -v -k "Tier1"
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# =============================================================================
# Fixtures
# =============================================================================

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "fulfillment"


@pytest.fixture
def sample_brief():
    """Load sample client brief."""
    with open(FIXTURES_DIR / "sample_brief.json") as f:
        return json.load(f)


@pytest.fixture
def sample_messaging():
    """Load sample messaging foundation."""
    with open(FIXTURES_DIR / "sample_messaging.json") as f:
        return json.load(f)


@pytest.fixture
def mock_llm_response():
    """Mock LLM response for messaging foundation."""
    return {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "core_hook": {
                        "headline": "Test Headline",
                        "subheadline": "Test Subheadline",
                        "unique_mechanism": "Test Mechanism"
                    },
                    "value_stack": [
                        {
                            "benefit": "Test benefit",
                            "proof": "Test proof",
                            "emotion": "Test emotion"
                        }
                    ],
                    "objection_handling": [
                        {
                            "objection": "Test objection",
                            "response": "Test response",
                            "proof_point": "Test proof"
                        }
                    ],
                    "proof_angles": [
                        {
                            "type": "testimonial",
                            "content": "Great service!",
                            "usage_context": "hero"
                        }
                    ],
                    "voice_guidelines": {
                        "tone": "Professional",
                        "power_words": ["transform"],
                        "forbidden_words": ["cheap"],
                        "sentence_style": "Active"
                    }
                })
            }
        }],
        "usage": {"total_tokens": 1500}
    }


@pytest.fixture
def mock_landing_page_response():
    """Mock LLM response for landing page copy."""
    with open(FIXTURES_DIR / "sample_landing_page_copy.json") as f:
        copy = json.load(f)
    return {
        "choices": [{
            "message": {"content": json.dumps(copy)}
        }],
        "usage": {"total_tokens": 2000}
    }


# =============================================================================
# Tier 1: Unit Tests (Pure Logic, Mocked LLM)
# =============================================================================

class TestTier1CopyGeneratorUnit:
    """Tier 1: Test CopyGenerator class logic with mocked LLM."""

    def test_init_requires_api_key(self):
        """Should raise RuntimeError if API key not provided."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        with patch("src.fulfillment.generate_strategy.OPENROUTER_API_KEY", None):
            with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY not configured"):
                StrategyGenerator(api_key=None)

    def test_init_accepts_custom_api_key(self):
        """Should accept custom API key."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        assert generator.api_key == "test-key"

    def test_parse_json_handles_clean_json(self):
        """Should parse clean JSON correctly."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        result = generator._parse_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_parse_json_handles_markdown_wrapped(self):
        """Should parse JSON wrapped in markdown code blocks."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        content = "```json\n{\"key\": \"value\"}\n```"
        result = generator._parse_json(content)
        assert result == {"key": "value"}

    def test_parse_json_handles_extra_text(self):
        """Should extract JSON from response with extra text."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        content = 'Here is the JSON:\n{"key": "value"}\nEnd of response.'
        result = generator._parse_json(content)
        assert result == {"key": "value"}

    @patch("requests.post")
    def test_generate_messaging_foundation_calls_llm(
        self, mock_post, sample_brief, mock_llm_response
    ):
        """Should call LLM with correct prompt structure."""
        mock_post.return_value.json.return_value = mock_llm_response
        mock_post.return_value.raise_for_status = MagicMock()

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        result, tokens = generator.generate_messaging_foundation(sample_brief)

        # Verify LLM was called
        assert mock_post.called
        call_args = mock_post.call_args

        # Verify request structure
        json_body = call_args.kwargs.get("json") or call_args[1].get("json")
        assert "messages" in json_body
        assert json_body["model"] is not None

        # Verify prompt contains brief
        prompt_content = json_body["messages"][-1]["content"]
        assert "GreenLeaf" in prompt_content or "company" in prompt_content.lower()

        # Verify output structure
        assert "core_hook" in result
        assert "value_stack" in result
        assert tokens == 1500


class TestTier1JsonParsing:
    """Tier 1: Test JSON parsing edge cases."""

    def test_parse_handles_nested_json(self):
        """Should handle deeply nested JSON structures."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        nested = {
            "level1": {
                "level2": {
                    "level3": ["a", "b", "c"]
                }
            }
        }
        result = generator._parse_json(json.dumps(nested))
        assert result["level1"]["level2"]["level3"] == ["a", "b", "c"]

    def test_parse_handles_unicode(self):
        """Should handle Unicode characters."""
        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        content = '{"message": "Hello 🌿 GreenLeaf"}'
        result = generator._parse_json(content)
        assert "🌿" in result["message"]


# =============================================================================
# Tier 2: Composition Tests (Multiple Functions Together)
# =============================================================================

class TestTier2CopyPackageComposition:
    """Tier 2: Test full copy package generation with mocked externals."""

    @patch("requests.post")
    def test_generate_full_package_returns_all_components(
        self, mock_post, sample_brief
    ):
        """Should generate all 6 strategy components."""
        # Mock different responses for each LLM call (6 total)
        mock_responses = [
            # Messaging foundation
            {
                "choices": [{"message": {"content": json.dumps({
                    "core_hook": {"headline": "H1", "subheadline": "S1", "unique_mechanism": "M1"},
                    "value_stack": [],
                    "objection_handling": [],
                    "proof_angles": [],
                    "voice_guidelines": {"tone": "Pro", "power_words": [], "forbidden_words": [], "sentence_style": "Active"}
                })}}],
                "usage": {"total_tokens": 1000}
            },
            # Landing page
            {
                "choices": [{"message": {"content": json.dumps({
                    "hero": {"headline": "Hero", "subheadline": "Sub", "cta_text": "CTA"},
                    "problem": {"headline": "Problem", "pain_points": [], "agitation": ""},
                    "solution": {"headline": "Solution", "intro": "", "benefits": []},
                    "proof": {"headline": "Proof", "testimonials": [], "stats": []},
                    "how_it_works": {"headline": "How", "steps": []},
                    "offer": {"headline": "Offer", "description": "", "inclusions": [], "cta_text": ""},
                    "faq": {"headline": "FAQ", "questions": []},
                    "final_cta": {"headline": "Final", "subheadline": "", "cta_text": ""}
                })}}],
                "usage": {"total_tokens": 1500}
            },
            # Meta ads
            {
                "choices": [{"message": {"content": json.dumps({
                    "primary_text_variations": [],
                    "headlines": [],
                    "descriptions": [],
                    "recommended_combinations": [],
                    "creative_directions": []
                })}}],
                "usage": {"total_tokens": 800}
            },
            # Google ads
            {
                "choices": [{"message": {"content": json.dumps({
                    "headlines": [],
                    "descriptions": [],
                    "pinning_recommendations": {},
                    "keyword_themes": [],
                    "ad_extensions": {}
                })}}],
                "usage": {"total_tokens": 700}
            },
            # Design direction
            {
                "choices": [{"message": {"content": json.dumps({
                    "color_palette": {"primary": "#2d5a27"},
                    "typography": {"font_heading": "Playfair Display"},
                    "visual_tone": {"mood": "professional"},
                    "spacing": {},
                    "effects": {},
                    "rationale": "Test rationale"
                })}}],
                "usage": {"total_tokens": 500}
            },
            # Targeting
            {
                "choices": [{"message": {"content": json.dumps({
                    "audiences": {"primary": {"name": "Test"}},
                    "google_keywords": {},
                    "kpis": {},
                    "budget_recommendation": {},
                    "platform_split": {}
                })}}],
                "usage": {"total_tokens": 500}
            },
        ]

        mock_post.return_value.raise_for_status = MagicMock()
        mock_post.return_value.json.side_effect = mock_responses

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        package = generator.generate_full_package("Test Client", sample_brief)

        # Verify all components present
        assert package.messaging_foundation is not None
        assert package.landing_page_copy is not None
        assert package.ad_copy_meta is not None
        assert package.ad_copy_google is not None
        assert package.design_direction is not None
        assert package.targeting is not None

        # Verify metadata
        assert package.client_name == "Test Client"
        assert package.total_tokens == 5000  # Sum of all responses

    @patch("requests.post")
    def test_strategy_package_dataclass_is_complete(self, mock_post, sample_brief):
        """StrategyResult.is_complete should work correctly."""
        from src.fulfillment.generate_strategy import StrategyPackage, StrategyResult

        # Complete package
        complete = StrategyPackage(
            client_name="Test",
            messaging_foundation={"key": "value"},
            landing_page_copy={"key": "value"},
            ad_copy_meta={"key": "value"},
            ad_copy_google={"key": "value"},
            design_direction={"key": "value"},
            targeting={"key": "value"},
        )

        result = StrategyResult(client_name="Test", strategy=complete)
        assert result.is_complete is True

        # Incomplete package (empty messaging_foundation)
        incomplete = StrategyPackage(
            client_name="Test",
            messaging_foundation={},
            landing_page_copy={"key": "value"},
            ad_copy_meta={"key": "value"},
            ad_copy_google={"key": "value"},
            design_direction={"key": "value"},
            targeting={"key": "value"},
        )
        result_incomplete = StrategyResult(client_name="Test", strategy=incomplete)
        assert result_incomplete.is_complete is False


# =============================================================================
# Tier 3: E2E Endpoint Tests (API Contract - What n8n Calls)
# =============================================================================

class TestTier3Auto3Orchestrator:
    """Tier 3: Test the run_auto3 orchestrator function."""

    @patch("src.fulfillment.generate_strategy.OPENROUTER_API_KEY", "test-key")
    @patch("requests.post")
    def test_generate_strategy_returns_result(self, mock_post, sample_brief):
        """generate_strategy should return StrategyResult with strategy package."""
        # Mock all 6 LLM calls
        mock_response = {
            "choices": [{"message": {"content": json.dumps({"key": "value"})}}],
            "usage": {"total_tokens": 500}
        }
        mock_post.return_value.json.return_value = mock_response
        mock_post.return_value.raise_for_status = MagicMock()

        from src.fulfillment.generate_strategy import generate_strategy

        result = generate_strategy(
            client_name="GreenLeaf Landscaping",
            brief=sample_brief,
            save_local=False,  # Don't write to disk in tests
        )

        assert result.client_name == "GreenLeaf Landscaping"
        assert result.strategy is not None

    @patch("src.fulfillment.generate_strategy.OPENROUTER_API_KEY", "test-key")
    @patch("requests.post")
    def test_generate_strategy_returns_none_drive_url(
        self, mock_post, sample_brief
    ):
        """generate_strategy should return None drive_folder_url by default."""
        mock_response = {
            "choices": [{"message": {"content": json.dumps({"key": "value"})}}],
            "usage": {"total_tokens": 500}
        }
        mock_post.return_value.json.return_value = mock_response
        mock_post.return_value.raise_for_status = MagicMock()

        from src.fulfillment.generate_strategy import generate_strategy

        result = generate_strategy(
            client_name="Test",
            brief=sample_brief,
            save_local=False,
        )

        assert result.client_name == "Test"
        assert result.drive_folder_url is None


class TestTier3ContractValidation:
    """Tier 3: Validate output contracts that n8n expects."""

    @patch("requests.post")
    def test_messaging_foundation_has_required_fields(
        self, mock_post, sample_brief, mock_llm_response
    ):
        """Messaging foundation must have all required fields for downstream."""
        mock_post.return_value.json.return_value = mock_llm_response
        mock_post.return_value.raise_for_status = MagicMock()

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")
        messaging, _ = generator.generate_messaging_foundation(sample_brief)

        # Contract: These fields MUST exist for downstream workflows
        assert "core_hook" in messaging
        assert "headline" in messaging["core_hook"]
        assert "value_stack" in messaging
        assert isinstance(messaging["value_stack"], list)
        assert "voice_guidelines" in messaging

    @patch("requests.post")
    def test_landing_page_copy_has_14_section_structure(
        self, mock_post, sample_brief, mock_landing_page_response
    ):
        """Landing page copy should follow 14-section framework."""
        mock_post.return_value.json.return_value = mock_landing_page_response
        mock_post.return_value.raise_for_status = MagicMock()

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")

        # Need to call with messaging too
        with open(FIXTURES_DIR / "sample_messaging.json") as f:
            messaging = json.load(f)

        copy, _ = generator.generate_landing_page_copy(sample_brief, messaging)

        # Contract: Core sections that n8n/Auto4 expects
        required_sections = [
            "hero", "problem", "solution", "proof",
            "how_it_works", "offer", "faq", "final_cta"
        ]

        for section in required_sections:
            assert section in copy, f"Missing required section: {section}"


# =============================================================================
# Tier 3: Error Handling Tests
# =============================================================================

class TestTier3ErrorHandling:
    """Tier 3: Test error handling scenarios."""

    @patch("requests.post")
    def test_handles_llm_timeout(self, mock_post, sample_brief):
        """Should handle LLM timeout gracefully."""
        import requests
        mock_post.side_effect = requests.exceptions.Timeout("LLM timeout")

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")

        with pytest.raises(requests.exceptions.Timeout):
            generator.generate_messaging_foundation(sample_brief)

    @patch("requests.post")
    def test_handles_invalid_json_response(self, mock_post, sample_brief):
        """Should raise on invalid JSON response."""
        mock_post.return_value.json.return_value = {
            "choices": [{"message": {"content": "Not valid JSON at all"}}],
            "usage": {"total_tokens": 100}
        }
        mock_post.return_value.raise_for_status = MagicMock()

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")

        with pytest.raises(json.JSONDecodeError):
            generator.generate_messaging_foundation(sample_brief)

    @patch("requests.post")
    def test_handles_api_error(self, mock_post, sample_brief):
        """Should propagate API errors."""
        import requests
        mock_post.return_value.raise_for_status.side_effect = \
            requests.exceptions.HTTPError("401 Unauthorized")

        from src.fulfillment.generate_strategy import StrategyGenerator

        generator = StrategyGenerator(api_key="test-key")

        with pytest.raises(requests.exceptions.HTTPError):
            generator.generate_messaging_foundation(sample_brief)
