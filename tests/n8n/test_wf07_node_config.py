"""
Tests for WF-07 Node Configuration Validation.

Two-Layer Architecture (N13):
- Python tests validate n8n node configurations are correct
- Prevents configuration drift and regression after MCP updates

Four-Tier Testing Strategy (N18):
- Tier 1: Unit tests for individual node configuration validation

Why This Test Exists:
- MCP partial updates can accidentally clear required fields
- Node operation types matter (append vs appendOrUpdate)
- Credentials must be valid references

Run:
    pytest tests/n8n/test_wf07_node_config.py -v
"""

import json
import os
import subprocess
from pathlib import Path

import pytest


# =============================================================================
# Fixtures - n8n MCP Integration
# =============================================================================

WORKFLOW_ID = "s5hY6CdT1G8zhB3K"  # WF-07: End-to-End Demo


def get_workflow_via_mcp():
    """
    Fetch workflow from n8n via MCP CLI.

    Returns the full workflow JSON or None if MCP not available.
    """
    try:
        # Use n8n MCP to get workflow
        result = subprocess.run(
            [
                "npx", "-y", "@anakwannapaschaiyong/n8n-mcp",
                "workflow", "get", WORKFLOW_ID, "--mode", "full"
            ],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=Path(__file__).parent.parent.parent,
        )

        if result.returncode == 0:
            return json.loads(result.stdout)
        return None
    except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError):
        return None


@pytest.fixture(scope="module")
def workflow_nodes():
    """
    Fixture that provides workflow nodes.

    First tries to fetch from n8n MCP (live validation),
    falls back to cached fixture for offline testing.
    """
    # Try live fetch first
    workflow = get_workflow_via_mcp()
    if workflow and "data" in workflow and "nodes" in workflow["data"]:
        return workflow["data"]["nodes"]

    # Fallback: load from cached fixture
    fixture_path = Path(__file__).parent / "fixtures" / "wf07_nodes.json"
    if fixture_path.exists():
        with open(fixture_path) as f:
            return json.load(f)

    pytest.skip("No workflow data available (MCP failed and no fixture)")


def find_node_by_name(nodes: list, name: str) -> dict | None:
    """Find a node by its display name."""
    for node in nodes:
        if node.get("name") == name:
            return node
    return None


# =============================================================================
# Tier 1: Node Configuration Validation
# =============================================================================

class TestUpdateDeliverableNodes:
    """
    Validate all Update Deliverable nodes have correct configuration.

    These nodes write to Google Sheets and must use:
    - operation: "append" (NOT "appendOrUpdate" which requires schema)
    - credentials: valid Google Sheets OAuth credential
    """

    DELIVERABLE_NODES = [
        "Update Deliverable Step 1",
        "Update Deliverable Step 2",
        "Update Deliverable Step 3",
        "Update Deliverable Step 4",
        "Update Deliverable Step 5",
        "Update Deliverable Step 6",
        "Update Deliverable Step 7",
        "Update Deliverable Final",
    ]

    VALID_CREDENTIAL_IDS = [
        "c28431swDI9x5I2u",  # Google Sheets account
    ]

    @pytest.mark.parametrize("node_name", DELIVERABLE_NODES)
    def test_deliverable_node_uses_append_operation(self, workflow_nodes, node_name):
        """
        All Update Deliverable nodes should use 'append' operation.

        Why: 'appendOrUpdate' requires columns.schema configuration.
        If missing, execution fails with "Could not get parameter: columns.schema"
        """
        node = find_node_by_name(workflow_nodes, node_name)

        if node is None:
            pytest.skip(f"Node '{node_name}' not found in workflow")

        params = node.get("parameters", {})
        operation = params.get("operation", "")

        # The operation should be "append" for simple row insertion
        # "appendOrUpdate" requires additional schema configuration
        assert operation == "append", (
            f"Node '{node_name}' uses operation='{operation}' but should use 'append'. "
            f"'appendOrUpdate' requires columns.schema which causes runtime errors if missing."
        )

    @pytest.mark.parametrize("node_name", DELIVERABLE_NODES)
    def test_deliverable_node_has_valid_credential(self, workflow_nodes, node_name):
        """
        All Update Deliverable nodes should have valid Google Sheets credential.

        Why: Invalid credential ID causes "Credential with ID 'X' does not exist" error.
        """
        node = find_node_by_name(workflow_nodes, node_name)

        if node is None:
            pytest.skip(f"Node '{node_name}' not found in workflow")

        credentials = node.get("credentials", {})
        sheets_cred = credentials.get("googleSheetsOAuth2Api", {})
        cred_id = sheets_cred.get("id")

        assert cred_id is not None, (
            f"Node '{node_name}' has no Google Sheets credential configured"
        )

        assert cred_id in self.VALID_CREDENTIAL_IDS, (
            f"Node '{node_name}' uses credential ID '{cred_id}' which is not in "
            f"known valid credentials: {self.VALID_CREDENTIAL_IDS}"
        )

    @pytest.mark.parametrize("node_name", DELIVERABLE_NODES)
    def test_deliverable_node_has_document_id_expression(self, workflow_nodes, node_name):
        """
        All Update Deliverable nodes should use dynamic documentId from _tracker.

        Why: The tracker spreadsheet ID is passed through the pipeline,
        not hardcoded.
        """
        node = find_node_by_name(workflow_nodes, node_name)

        if node is None:
            pytest.skip(f"Node '{node_name}' not found in workflow")

        params = node.get("parameters", {})
        doc_id = params.get("documentId", {})

        # Check it's using expression mode
        assert doc_id.get("__rl") is True, (
            f"Node '{node_name}' documentId should use expression mode"
        )

        value = doc_id.get("value", "")

        # Should reference _tracker.spreadsheetId
        assert "_tracker.spreadsheetId" in value, (
            f"Node '{node_name}' documentId should reference _tracker.spreadsheetId, "
            f"got: {value}"
        )


class TestPollJobStatusNode:
    """Validate Poll Job Status node configuration."""

    def test_poll_job_status_has_adequate_timeout(self, workflow_nodes):
        """
        Poll Job Status should have timeout >= 60s for WF-06 landing page generation.

        Why: WF-06 landing page generation can take 60-180 seconds.
        A 30s timeout causes premature failure.
        """
        node = find_node_by_name(workflow_nodes, "Poll Job Status")

        if node is None:
            pytest.skip("Poll Job Status node not found")

        params = node.get("parameters", {})
        options = params.get("options", {})
        timeout = options.get("timeout", 30000)  # Default 30s

        # Minimum 60s recommended, 180s preferred for safety margin
        assert timeout >= 60000, (
            f"Poll Job Status timeout is {timeout}ms but should be >= 60000ms (60s). "
            f"WF-06 landing page generation can take 60-180 seconds."
        )

    def test_poll_job_status_has_url_configured(self, workflow_nodes):
        """
        Poll Job Status should have URL configured (not empty).

        Why: MCP partial updates can accidentally clear the URL field
        when only updating timeout.
        """
        node = find_node_by_name(workflow_nodes, "Poll Job Status")

        if node is None:
            pytest.skip("Poll Job Status node not found")

        params = node.get("parameters", {})
        url = params.get("url", "")

        assert url, (
            f"Poll Job Status has empty URL. "
            f"This is likely caused by a partial update that cleared the field."
        )

        # Should reference job_id from Step 5
        assert "job_id" in url or "job-status" in url, (
            f"Poll Job Status URL should reference job_id for status polling, "
            f"got: {url}"
        )


class TestStep4ExecuteWorkflowNode:
    """
    Validate Step 4 uses Execute Workflow node instead of HTTP Request.

    Why: HTTP Request to WF-05 webhook times out (Cloudflare 524 after ~100s).
    Execute Workflow node calls WF-05 internally, bypassing Cloudflare.
    """

    WF05_WORKFLOW_ID = "Bw7q85zqCTFxWIr2"  # WF-05: Campaign Structure

    def test_step4_uses_execute_workflow_node(self, workflow_nodes):
        """
        Step 4 should use Execute Workflow node, not HTTP Request.

        Why: HTTP Request goes through Cloudflare which has ~100s timeout.
        WF-05 takes ~125s (3 LLM calls), causing 524 timeout errors.
        Execute Workflow bypasses Cloudflare entirely.
        """
        node = find_node_by_name(workflow_nodes, "Step 4: Generate Campaigns")

        if node is None:
            pytest.skip("Step 4: Generate Campaigns node not found")

        node_type = node.get("type", "")

        assert node_type == "n8n-nodes-base.executeWorkflow", (
            f"Step 4 uses type='{node_type}' but should use 'n8n-nodes-base.executeWorkflow'. "
            f"HTTP Request to WF-05 webhook times out after ~100s (Cloudflare 524)."
        )

    def test_step4_targets_correct_workflow(self, workflow_nodes):
        """
        Step 4 should target WF-05 workflow ID.

        Why: Execute Workflow node must reference the correct sub-workflow.
        """
        node = find_node_by_name(workflow_nodes, "Step 4: Generate Campaigns")

        if node is None:
            pytest.skip("Step 4: Generate Campaigns node not found")

        # Skip if not Execute Workflow node (let other test fail)
        if node.get("type") != "n8n-nodes-base.executeWorkflow":
            pytest.skip("Step 4 is not Execute Workflow node yet")

        params = node.get("parameters", {})
        workflow_id = params.get("workflowId", {})

        # Handle both direct value and expression modes
        if isinstance(workflow_id, dict):
            wf_value = workflow_id.get("value", "")
        else:
            wf_value = workflow_id

        assert wf_value == self.WF05_WORKFLOW_ID, (
            f"Step 4 targets workflow '{wf_value}' but should target '{self.WF05_WORKFLOW_ID}' (WF-05). "
            f"Incorrect workflow ID will call wrong sub-workflow."
        )

    def test_step4_waits_for_subworkflow(self, workflow_nodes):
        """
        Step 4 should wait for sub-workflow completion.

        Why: WF-07 needs WF-05's output to continue to Step 5.
        Without waiting, Step 5 would execute with no campaign data.
        """
        node = find_node_by_name(workflow_nodes, "Step 4: Generate Campaigns")

        if node is None:
            pytest.skip("Step 4: Generate Campaigns node not found")

        if node.get("type") != "n8n-nodes-base.executeWorkflow":
            pytest.skip("Step 4 is not Execute Workflow node yet")

        params = node.get("parameters", {})
        options = params.get("options", {})
        # Default is true in n8n, but let's verify it's not explicitly set to false
        # Check both top-level and options.waitForSubWorkflow
        wait_for_sub = options.get("waitForSubWorkflow", params.get("waitForSubWorkflow", True))

        assert wait_for_sub is True, (
            f"Step 4 has waitForSubWorkflow={wait_for_sub} but should be True. "
            f"Without waiting, WF-07 continues before WF-05 completes."
        )


class TestPrepareStep4DataNode:
    """
    Validate the Prepare Step 4 Data node exists and is properly configured.

    Why: This node wraps data from Steps 1-3 in a 'body' structure for
    WF-05 compatibility. WF-05 expects $json.body.{field} format because
    it was designed for webhook calls with HTTP body.
    """

    def test_prepare_step4_data_exists(self, workflow_nodes):
        """
        Prepare Step 4 Data node should exist to format data for WF-05.

        Why: Execute Workflow passes data directly to $json, but WF-05
        expects data in $json.body format from webhook calls.
        """
        node = find_node_by_name(workflow_nodes, "Prepare Step 4 Data")

        assert node is not None, (
            "Prepare Step 4 Data node not found. "
            "This node is required to wrap data for WF-05 compatibility."
        )

    def test_prepare_step4_data_is_code_node(self, workflow_nodes):
        """Prepare Step 4 Data should be a Code node for data transformation."""
        node = find_node_by_name(workflow_nodes, "Prepare Step 4 Data")

        if node is None:
            pytest.skip("Prepare Step 4 Data node not found")

        assert node.get("type") == "n8n-nodes-base.code", (
            f"Prepare Step 4 Data uses type='{node.get('type')}' "
            f"but should use 'n8n-nodes-base.code' for data transformation."
        )

    def test_prepare_step4_data_wraps_in_body(self, workflow_nodes):
        """Prepare Step 4 Data should wrap data in a 'body' structure."""
        node = find_node_by_name(workflow_nodes, "Prepare Step 4 Data")

        if node is None:
            pytest.skip("Prepare Step 4 Data node not found")

        params = node.get("parameters", {})
        code = params.get("jsCode", "")

        # Should create a body structure
        assert "body" in code, (
            f"Prepare Step 4 Data code should create a 'body' wrapper, "
            f"but 'body' not found in code."
        )

        # Should reference data from previous steps
        assert "Save Step 1 Output" in code or "step1" in code, (
            f"Prepare Step 4 Data should reference Step 1 output."
        )


class TestOutputFinalPackageNode:
    """
    Validate Output Final Package includes Meta Ads Manager link.

    Why: Users need direct link to view their created ads in Meta Ads Manager.
    The Step 7 output returns campaign/ad IDs but not the Manager URL.
    """

    # Meta Ad Account ID (from WF-10 configuration)
    META_AD_ACCOUNT_ID = "1088665025943592"

    def test_assemble_final_package_references_step7(self, workflow_nodes):
        """
        Assemble Final Package should reference Step 7 output.

        Why: Step 7 creates Meta Ads and returns campaign_id needed
        to construct the Meta Ads Manager URL.
        """
        node = find_node_by_name(workflow_nodes, "Assemble Final Package")

        if node is None:
            pytest.skip("Assemble Final Package node not found")

        params = node.get("parameters", {})
        code = params.get("jsCode", "")

        # Should reference Step 7 output
        assert "Step 7" in code or "step7" in code.lower(), (
            "Assemble Final Package should reference Step 7 output to include "
            "Meta Ads campaign IDs in the final package."
        )

    def test_assemble_final_package_includes_meta_ads_manager_url(self, workflow_nodes):
        """
        Assemble Final Package should construct meta_ads_manager URL.

        Why: Users need direct link to Meta Ads Manager to view their ads.
        URL format: https://business.facebook.com/adsmanager/manage/campaigns?act={AD_ACCOUNT}&campaign_ids={CAMPAIGN_ID}
        """
        node = find_node_by_name(workflow_nodes, "Assemble Final Package")

        if node is None:
            pytest.skip("Assemble Final Package node not found")

        params = node.get("parameters", {})
        code = params.get("jsCode", "")

        # Should include meta_ads_manager in view_urls
        assert "meta_ads_manager" in code, (
            "Assemble Final Package should include 'meta_ads_manager' URL in view_urls. "
            "This provides users with direct access to their created ads."
        )

        # Should reference business.facebook.com/adsmanager
        assert "business.facebook.com" in code or "adsmanager" in code, (
            "Assemble Final Package should construct Meta Ads Manager URL "
            "using business.facebook.com/adsmanager format."
        )


class TestWorkflowValidation:
    """High-level workflow validation tests."""

    def test_all_google_sheets_nodes_have_credentials(self, workflow_nodes):
        """All Google Sheets nodes should have credential configured."""
        sheets_nodes = [
            n for n in workflow_nodes
            if n.get("type") == "n8n-nodes-base.googleSheets"
        ]

        missing_creds = []
        for node in sheets_nodes:
            creds = node.get("credentials", {})
            if not creds.get("googleSheetsOAuth2Api"):
                missing_creds.append(node.get("name"))

        assert not missing_creds, (
            f"Google Sheets nodes missing credentials: {missing_creds}"
        )

    def test_workflow_has_expected_node_count(self, workflow_nodes):
        """WF-07 should have ~50 nodes (sanity check for structure)."""
        # Allow some flexibility for minor changes
        # 50 nodes after adding Prepare Step 4 Data
        assert 45 <= len(workflow_nodes) <= 55, (
            f"WF-07 has {len(workflow_nodes)} nodes, expected ~50. "
            f"Major structural change detected."
        )


# =============================================================================
# Fixture Caching - For Offline Testing
# =============================================================================

@pytest.fixture(scope="session", autouse=True)
def cache_workflow_fixture():
    """
    Automatically cache workflow data for offline testing.

    Run once per session if MCP is available.
    """
    workflow = get_workflow_via_mcp()
    if workflow and "data" in workflow and "nodes" in workflow["data"]:
        fixture_dir = Path(__file__).parent / "fixtures"
        fixture_dir.mkdir(exist_ok=True)

        fixture_path = fixture_dir / "wf07_nodes.json"
        with open(fixture_path, "w") as f:
            json.dump(workflow["data"]["nodes"], f, indent=2)
