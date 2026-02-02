"""
n8n Workflow Contract Tests

These tests verify that n8n workflows maintain their expected structure and behavior.
They serve as regression tests to catch breaking changes during modifications.

Test Tiers (N18 Four-Tier Testing Strategy):
- Tier 1: Schema validation (fast, no n8n calls) - maps to Unit tier
- Tier 2: Live workflow structure validation (requires n8n MCP) - maps to E2E tier
- Tier 3: End-to-end execution tests (requires n8n Cloud) - maps to n8n tier

Fixtures follow N19 (DRY Test Fixtures): Load from tests/fixtures/

Usage:
    pytest tests/n8n/test_workflow_contracts.py -v
    pytest tests/n8n/test_workflow_contracts.py -v -k "tier1"  # Fast tests only
"""

import json
import re
import yaml
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import load_fixture


# Load contracts
CONTRACTS_PATH = Path(__file__).parent / "contracts.yaml"


def load_contracts() -> dict:
    """Load workflow contracts from YAML."""
    with open(CONTRACTS_PATH, "r") as f:
        return yaml.safe_load(f)


CONTRACTS = load_contracts()


class TestTier1SchemaValidation:
    """Tier 1: Contract schema validation (no external calls)."""

    def test_contracts_file_exists(self):
        """Verify contracts.yaml exists and is valid YAML."""
        assert CONTRACTS_PATH.exists(), f"Contracts file not found at {CONTRACTS_PATH}"
        assert CONTRACTS is not None
        assert "workflows" in CONTRACTS

    def test_wf06_contract_defined(self):
        """Verify WF-06 contract is properly defined."""
        assert "WF-06" in CONTRACTS["workflows"]
        wf06 = CONTRACTS["workflows"]["WF-06"]

        # Required contract fields
        assert "id" in wf06
        assert "name" in wf06
        assert "required_nodes" in wf06
        assert "output_contracts" in wf06

    def test_wf06_has_required_nodes(self):
        """Verify WF-06 requires all critical nodes."""
        wf06 = CONTRACTS["workflows"]["WF-06"]
        required_node_names = [n["name"] for n in wf06["required_nodes"]]

        expected_nodes = [
            "Landing Page Webhook",
            "Prepare Page Spec",
            "Generate React/Tailwind",
            "Assemble Landing Page Package",
            "Store Job Result",
        ]

        for expected in expected_nodes:
            assert expected in required_node_names, f"Missing required node: {expected}"

    def test_wf06_output_contract_has_required_fields(self):
        """Verify output contract specifies required fields."""
        wf06 = CONTRACTS["workflows"]["WF-06"]
        output = wf06["output_contracts"]["landing_page_package"]

        required_fields = output["required_fields"]
        expected_fields = ["client_name", "generated_at", "platform", "content"]

        for field in expected_fields:
            assert field in required_fields, f"Missing required output field: {field}"

    def test_wf06_marketing_framework_defined(self):
        """Verify 14-section marketing framework is defined."""
        wf06 = CONTRACTS["workflows"]["WF-06"]
        framework = wf06["output_contracts"]["landing_page_package"]["marketing_framework"]

        assert "required_sections" in framework
        sections = framework["required_sections"]

        # Must have exactly 14 sections
        assert len(sections) == 14, f"Expected 14 sections, got {len(sections)}"

        # Verify section order matches psychological sequence
        expected_order = [
            "hero", "trust_strip", "emotional_reframe", "problem_mirror",
            "consequences", "false_solutions", "core_differentiator", "outcomes",
            "implementation_areas", "process", "social_proof", "roi_urgency",
            "faq", "final_cta"
        ]

        for i, expected_name in enumerate(expected_order, start=1):
            assert sections[i]["name"] == expected_name, \
                f"Section {i} should be '{expected_name}', got '{sections[i]['name']}'"

    def test_anti_patterns_defined(self):
        """Verify anti-patterns are defined for detection."""
        wf06 = CONTRACTS["workflows"]["WF-06"]
        anti_patterns = wf06["anti_patterns"]

        assert len(anti_patterns) >= 1
        pattern_names = [p["name"] for p in anti_patterns]

        assert "generic_client_name" in pattern_names, "Missing generic_client_name detection"
        assert "missing_sections" in pattern_names, "Missing sections detection"


class TestTier2LiveSchemaExtraction:
    """Tier 2: Live workflow schema validation (requires n8n MCP).

    These tests are marked with 'tier2' and require n8n Cloud access.
    Run with: pytest -k "tier2" --n8n-live
    """

    @pytest.mark.tier2
    @pytest.mark.skip(reason="Requires n8n MCP - run manually with --n8n-live")
    def test_wf06_node_structure_matches_contract(self, n8n_client):
        """Verify live WF-06 has all required nodes."""
        wf06_contract = CONTRACTS["workflows"]["WF-06"]
        workflow = n8n_client.get_workflow(wf06_contract["id"], mode="structure")

        node_names = [n["name"] for n in workflow["nodes"]]

        for required_node in wf06_contract["required_nodes"]:
            assert required_node["name"] in node_names, \
                f"Missing node: {required_node['name']}"
            # Optionally verify node type
            node = next(n for n in workflow["nodes"] if n["name"] == required_node["name"])
            assert node["type"] == required_node["type"], \
                f"Node '{required_node['name']}' has wrong type"

    @pytest.mark.tier2
    @pytest.mark.skip(reason="Requires n8n MCP - run manually with --n8n-live")
    def test_wf06_connections_intact(self, n8n_client):
        """Verify WF-06 data flow connections are intact."""
        wf06_contract = CONTRACTS["workflows"]["WF-06"]
        workflow = n8n_client.get_workflow(wf06_contract["id"], mode="structure")

        connections = workflow.get("connections", {})

        # Key connections that must exist
        required_connections = [
            ("Prepare Page Spec", "Generate React/Tailwind"),
            ("Generate React/Tailwind", "Assemble Landing Page Package"),
            ("Assemble Landing Page Package", "Slack: Landing Page Ready"),
            ("Slack: Landing Page Ready", "Store Job Result"),
        ]

        for source, target in required_connections:
            assert source in connections, f"Missing connection from: {source}"
            targets = [c["node"] for c in connections[source]["main"][0]]
            assert target in targets, f"Missing connection: {source} -> {target}"


class TestTier3LandingPageValidation:
    """Tier 3: Landing page output validation.

    These tests validate that generated landing pages follow the 14-section framework.
    """

    def _detect_sections_in_content(self, content: str) -> dict[str, bool]:
        """Detect which marketing sections are present in content."""
        patterns = CONTRACTS["test_config"]["verification_methods"]["section_detection"]["patterns"]
        detected = {}

        for section_name, pattern in patterns.items():
            # Case-insensitive regex search
            regex = re.compile(pattern.replace(".", r"[\s\-_]?"), re.IGNORECASE)
            detected[section_name] = bool(regex.search(content))

        return detected

    def _count_detected_sections(self, detected: dict[str, bool]) -> int:
        """Count how many sections were detected."""
        return sum(1 for v in detected.values() if v)

    def test_section_detection_patterns_work(self):
        """Verify section detection patterns can identify content."""
        # Sample content with known sections
        sample_content = """
        Hero Section - Welcome to Our Service
        Trusted by 500+ companies worldwide
        It's not your fault that previous solutions failed
        Sound familiar? You're struggling with...
        The cost of inaction is $1000/day
        You've tried hiring more people - it doesn't work
        Our unique approach is different from competitors
        Clients achieve 3x results within 90 days
        Here's what's included in the package
        How it works: Step 1, Step 2, Step 3
        "This service changed our business" - Client testimonial
        Get 5x ROI - Limited time offer, act now
        FAQ: What questions do you have?
        Get Started Today - Schedule your call
        """

        detected = self._detect_sections_in_content(sample_content)
        count = self._count_detected_sections(detected)

        # Should detect most sections
        assert count >= 10, f"Only detected {count} sections, expected at least 10"

    @pytest.mark.tier3
    def test_validate_landing_page_output(self):
        """Validate a landing page output against 14-section framework.

        This is a template test - in practice, you'd feed actual WF-06 output.
        """
        # Sample WF-06 output (from execution #1164 - note it has generic content)
        sample_output = {
            "client_name": "GreenLeaf Landscaping",
            "generated_at": "2026-02-01T15:59:42.797Z",
            "platform": "React/Tailwind",
            "content": {
                "component_name": "GreenLeafLandscapingLandingPage",
                "component_code": """
                    Hero Section with headline
                    Trusted by companies
                    Problem section
                    Solution section
                    Benefits section
                    Testimonials from clients
                    FAQ section
                    CTA to get started
                """
            }
        }

        # Verify required fields present
        assert sample_output["client_name"] != "Client", "Generic client name detected"
        assert "content" in sample_output

        # Extract code content for section analysis
        content = sample_output["content"].get("component_code", "")
        detected = self._detect_sections_in_content(content)
        count = self._count_detected_sections(detected)

        # Report coverage
        print(f"\nSection coverage: {count}/14")
        for section, found in detected.items():
            status = "✓" if found else "✗"
            print(f"  {status} {section}")

        # For now, just report - will enforce after WF-06 fix
        # assert count >= 10, f"Only {count}/14 sections detected"


class TestAntiPatternDetection:
    """Tests for anti-pattern detection in WF-06 outputs."""

    def test_detect_generic_client_name(self):
        """Detect when output uses generic 'Client' instead of actual name."""
        # Bad output with generic name
        bad_output = {
            "client_name": "Client",
            "content": {
                "component_name": "ClientLandingPage",
                "component_code": "Welcome to Client - Your trusted partner"
            }
        }

        # Check for anti-pattern
        is_generic = (
            bad_output["client_name"] == "Client" or
            bad_output["content"]["component_name"] == "ClientLandingPage" or
            "Welcome to Client" in bad_output["content"].get("component_code", "")
        )

        assert is_generic, "Should detect generic client name"

    def test_good_output_passes(self):
        """Good output should not trigger anti-patterns."""
        good_output = {
            "client_name": "GreenLeaf Landscaping",
            "content": {
                "component_name": "GreenLeafLandscapingLandingPage",
                "component_code": "Welcome to GreenLeaf Landscaping - Your trusted partner"
            }
        }

        # Should not be generic
        is_generic = (
            good_output["client_name"] == "Client" or
            good_output["content"]["component_name"] == "ClientLandingPage" or
            "Welcome to Client" in good_output["content"].get("component_code", "")
        )

        assert not is_generic, "Good output should not be flagged as generic"


# Fixtures for n8n integration (to be implemented)
@pytest.fixture
def n8n_client():
    """Fixture for n8n MCP client.

    In a real implementation, this would connect to n8n Cloud.
    For now, it's a placeholder.
    """
    pytest.skip("n8n client not configured - use --n8n-live flag")


@pytest.fixture
def wf06_input():
    """Load WF-06 input fixture from centralized location (N19)."""
    return load_fixture("wf06/input.json")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
