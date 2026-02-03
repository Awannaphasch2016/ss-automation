"""
Test configuration and fixtures for all test tiers.

Implements N19 (DRY Test Fixtures): Single source of truth for test data.
All test tiers (unit, composition, api, n8n) load from tests/fixtures/.

Pattern: Client-based parameterized fixtures
- tests/fixtures/clients/{client}/ contains client-specific mock data
- Parameterized fixtures auto-run tests for all registered clients
"""

import json
from pathlib import Path
from typing import Any

import pytest

# Single source of truth for all test fixtures
FIXTURES_DIR = Path(__file__).parent / "fixtures"
CLIENTS_DIR = FIXTURES_DIR / "clients"

# === Client Registry ===
# Add new clients here to automatically include them in parameterized tests
TEST_CLIENTS = ["greenleaf", "flowstack"]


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


def load_client_fixture(client: str, fixture_name: str) -> dict[str, Any]:
    """
    Load a fixture for a specific client.

    Args:
        client: Client name (e.g., "greenleaf", "flowstack")
        fixture_name: Fixture file name without .json (e.g., "webhook_input")

    Returns:
        Parsed JSON content with _test_client tag added

    Raises:
        FileNotFoundError: If client fixture doesn't exist
    """
    path = CLIENTS_DIR / client / f"{fixture_name}.json"
    if not path.exists():
        raise FileNotFoundError(f"Client fixture not found: {path}")
    data = json.loads(path.read_text())
    data["_test_client"] = client  # Tag for debugging in test output
    return data


# === Parameterized Client Fixtures ===
# These fixtures auto-run tests for ALL registered clients


@pytest.fixture(params=TEST_CLIENTS, ids=TEST_CLIENTS)
def client_name(request) -> str:
    """
    Parameterized client name fixture.

    Usage:
        def test_something(client_name):
            # Runs once per client: "greenleaf", "flowstack"
            ...
    """
    return request.param


@pytest.fixture
def webhook_input(client_name) -> dict[str, Any]:
    """
    Webhook input parameterized by client.

    Usage:
        def test_webhook_processing(webhook_input):
            # Runs for greenleaf, then flowstack
            assert webhook_input["client_name"] is not None
    """
    return load_client_fixture(client_name, "webhook_input")


@pytest.fixture
def wf10_input(client_name) -> dict[str, Any]:
    """
    WF-10 Meta Ads input parameterized by client.

    Usage:
        def test_meta_ads_creation(wf10_input):
            # Runs for greenleaf, then flowstack
            assert wf10_input["campaign"]["name"] is not None
    """
    return load_client_fixture(client_name, "wf10_input")


# === Factory Fixture (for custom scenarios) ===


@pytest.fixture
def load_client():
    """
    Factory to load any client fixture on demand.

    Usage:
        def test_compare_clients(load_client):
            greenleaf = load_client("greenleaf", "webhook_input")
            flowstack = load_client("flowstack", "webhook_input")
            # Compare behavior across clients
    """
    return load_client_fixture


@pytest.fixture
def fixture_loader():
    """Expose load_fixture function for dynamic fixture loading."""
    return load_fixture


# === Legacy Workflow-Specific Fixtures ===
# Kept for backwards compatibility with existing tests


@pytest.fixture
def wf06_input():
    """WF-06 landing page generation input fixture."""
    return load_fixture("wf06/input.json")


@pytest.fixture
def wf06_expected():
    """WF-06 expected output fixture."""
    return load_fixture("wf06/expected.json")


@pytest.fixture
def valid_client():
    """Valid client profile for testing."""
    return load_fixture("common/valid_client.json")


@pytest.fixture
def wf10_expected():
    """WF-10 expected output fixture."""
    return load_fixture("wf10/expected_output.json")


@pytest.fixture
def canonical_wf10_output():
    """Canonical WF-10 output for contract testing."""
    return load_fixture("wf10/expected_output.json")
