"""
Test configuration and fixtures for all test tiers.

Implements N19 (DRY Test Fixtures): Single source of truth for test data.
All test tiers (unit, composition, api, n8n) load from tests/fixtures/.
"""

import json
from pathlib import Path
from typing import Any

import pytest

# Single source of truth for all test fixtures
FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(path: str) -> Any:
    """
    Load a fixture from the fixtures directory.

    Args:
        path: Relative path from fixtures/ directory (e.g., "wf06/input.json")

    Returns:
        Parsed JSON content

    Raises:
        FileNotFoundError: If fixture doesn't exist
    """
    fixture_path = FIXTURES_DIR / path
    if not fixture_path.exists():
        raise FileNotFoundError(f"Fixture not found: {fixture_path}")
    return json.loads(fixture_path.read_text())


# --- Workflow-Specific Fixtures ---

@pytest.fixture
def wf06_input():
    """WF-06 landing page generation input fixture."""
    return load_fixture("wf06/input.json")


@pytest.fixture
def wf06_expected():
    """WF-06 expected output fixture."""
    return load_fixture("wf06/expected.json")


# --- Common Fixtures ---

@pytest.fixture
def valid_client():
    """Valid client profile for testing."""
    return load_fixture("common/valid_client.json")


# --- WF-07 Step 7 Fixtures (N27 Connection Contracts) ---

@pytest.fixture
def wf10_input():
    """WF-10 Meta Ads creation input fixture."""
    return load_fixture("wf10/input.json")


@pytest.fixture
def wf10_expected():
    """WF-10 expected output fixture."""
    return load_fixture("wf10/expected_output.json")


@pytest.fixture
def canonical_wf10_output():
    """Canonical WF-10 output for contract testing."""
    return load_fixture("wf10/expected_output.json")


# --- Utility Fixtures ---

@pytest.fixture
def fixture_loader():
    """Expose load_fixture function for dynamic fixture loading."""
    return load_fixture
