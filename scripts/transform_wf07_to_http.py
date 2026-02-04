#!/usr/bin/env python3
"""
Transform WF-07 to use Python API instead of n8n Google Sheets nodes.

Replaces:
- Create Deliverable Tracker (googleSheets.create) -> HTTP POST /drive/tracker/create
- Update Deliverable Step N (googleSheets.append) -> HTTP POST /drive/tracker/append
- Add Deliverable Start Row (googleSheets.appendOrUpdate) -> HTTP POST /drive/tracker/append

Usage:
    python scripts/transform_wf07_to_http.py
"""

import json
from pathlib import Path

INPUT_FILE = Path.home() / "n8n-local/exports/wf07-local.json"
OUTPUT_FILE = Path.home() / "n8n-local/exports/wf07-http-api.json"

# Python API base URL (local FastAPI server)
# n8n runs in Docker, FastAPI runs on host machine.
# Load from config file if exists, otherwise use fallback.
def get_api_base() -> str:
    config_path = Path(__file__).parent.parent / "config/n8n-api.yaml"
    if config_path.exists():
        import yaml
        with open(config_path) as f:
            config = yaml.safe_load(f)
            return config.get("api_base_url", "http://192.168.1.194:8000")
    # Fallback for WSL2/Linux Docker
    return "http://192.168.1.194:8000"

API_BASE = get_api_base()


def create_http_tracker_create_node(original: dict) -> dict:
    """Transform Google Sheets create to HTTP POST /drive/tracker/create."""
    return {
        "id": original["id"],
        "name": original["name"],
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": original["position"],
        "parameters": {
            "method": "POST",
            "url": f"{API_BASE}/drive/tracker/create",
            "sendBody": True,
            "contentType": "json",
            "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ client_name: $json.body?.client_name || 'Demo Client' }) }}",
            "options": {
                "timeout": 30000
            }
        }
    }


def create_http_tracker_append_node(original: dict, step_name: str) -> dict:
    """Transform Google Sheets append to HTTP POST /drive/tracker/append."""
    # For the "start row" node, we need to get spreadsheet_id from create response
    # For step nodes, we get it from _tracker

    if "Start Row" in original["name"]:
        # First append - get ID from Create Deliverable Tracker response
        json_body = """={{ JSON.stringify({
  spreadsheet_id: $('Create Deliverable Tracker').item.json.spreadsheet_id,
  step: 'Pipeline Started',
  status: 'In Progress',
  details: 'Client: ' + ($('Demo Start Webhook').item.json.body?.client_name || 'Demo Client')
}) }}"""
    else:
        # Step appends - get ID from Format Deliverable node's _tracker
        # Need to extract step number from node name
        format_node_name = original["name"].replace("Update Deliverable ", "Format ").replace("Step ", "Step ").replace("Final", "Final Deliverable")

        json_body = f"""={{{{ JSON.stringify({{
  spreadsheet_id: $json._tracker?.spreadsheetId || $('Format Deliverable Start').item.json._tracker?.spreadsheetId,
  step: $json.Step || '{step_name}',
  status: $json.Status || 'Complete',
  details: $json.Details || '',
  data_link: $json.Data_Link || '-'
}}) }}}}"""

    return {
        "id": original["id"],
        "name": original["name"],
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": original["position"],
        "parameters": {
            "method": "POST",
            "url": f"{API_BASE}/drive/tracker/append",
            "sendBody": True,
            "contentType": "json",
            "specifyBody": "json",
            "jsonBody": json_body,
            "options": {
                "timeout": 10000
            }
        }
    }


import yaml

REGISTRY_PATH = Path(__file__).parent.parent / ".claude/registry/n8n-workflows.yaml"

# Cloud workflow ID to logical ID mapping (populated from workflow names in cloud exports)
# This is used when we know the cloud ID but need to find local ID
CLOUD_ID_TO_LOGICAL = {
    "61qxAjTDrUCeELc2": "wf09",  # Archive to Google Drive
    "Bw7q85zqCTFxWIr2": "wf05",  # Campaign Structure
}


def load_workflow_registry() -> dict:
    """Load workflow registry from YAML file."""
    if not REGISTRY_PATH.exists():
        print(f"Warning: Registry not found at {REGISTRY_PATH}")
        print("Run: python scripts/sync_workflow_registry.py")
        return {"workflows": []}

    with open(REGISTRY_PATH) as f:
        return yaml.safe_load(f)


def resolve_cloud_to_local_id(cloud_id: str) -> str | None:
    """Resolve a cloud workflow ID to local workflow ID using registry."""
    logical_id = CLOUD_ID_TO_LOGICAL.get(cloud_id)
    if not logical_id:
        print(f"Warning: Unknown cloud workflow ID: {cloud_id}")
        return None

    registry = load_workflow_registry()
    for wf in registry.get("workflows", []):
        if wf.get("logical_id") == logical_id:
            local_id = wf.get("local", {}).get("id")
            if local_id:
                return local_id
            print(f"Warning: No local ID for {logical_id}")
            return None

    print(f"Warning: Logical ID {logical_id} not in registry")
    return None


def fix_subworkflow_reference(node: dict) -> dict:
    """Fix sub-workflow references from cloud to local IDs using registry."""
    if node.get("type") == "n8n-nodes-base.executeWorkflow":
        params = node.get("parameters", {})
        if "workflowId" in params:
            wf_ref = params["workflowId"]
            if isinstance(wf_ref, dict) and "value" in wf_ref:
                old_id = wf_ref["value"]
                new_id = resolve_cloud_to_local_id(old_id)
                if new_id:
                    wf_ref["value"] = new_id
                    print(f"Fixed sub-workflow reference: {node['name']} ({old_id} -> {new_id})")
            elif isinstance(wf_ref, str):
                new_id = resolve_cloud_to_local_id(wf_ref)
                if new_id:
                    params["workflowId"] = new_id
                    print(f"Fixed sub-workflow reference: {node['name']} ({wf_ref} -> {new_id})")
    return node


def fix_format_deliverable_node(node: dict) -> dict:
    """Fix Format Deliverable nodes to use new API response format."""
    if node["name"] == "Format Deliverable Start":
        # Update to use snake_case response fields from Python API
        node["parameters"]["jsCode"] = """const tracker = $('Create Deliverable Tracker').first().json;
const webhook = $('Demo Start Webhook').first().json;

return [{
  json: {
    Step: 'Pipeline Started',
    Status: 'In Progress',
    Timestamp: new Date().toISOString(),
    Details: 'Client: ' + (webhook.body?.client_name || 'Demo Client'),
    Data_Link: '-',
    _tracker: {
      spreadsheetId: tracker.spreadsheet_id,
      spreadsheetUrl: tracker.spreadsheet_url
    }
  }
}];"""
        print(f"Fixed: {node['name']} to use snake_case API response")
    return node


def transform_workflow(workflow: dict) -> dict:
    """Transform all Google Sheets nodes to HTTP Request nodes."""
    new_nodes = []

    for node in workflow["nodes"]:
        # Fix sub-workflow references from cloud to local
        node = fix_subworkflow_reference(node)

        # Fix Format Deliverable nodes to use new API response format
        if node["name"] == "Format Deliverable Start":
            new_nodes.append(fix_format_deliverable_node(node))
            continue

        if node["type"] == "n8n-nodes-base.googleSheets":
            name = node["name"]

            if "Create Deliverable Tracker" in name:
                new_nodes.append(create_http_tracker_create_node(node))
                print(f"Transformed: {name} -> HTTP /drive/tracker/create")

            elif "Update Deliverable" in name or "Add Deliverable" in name:
                # Extract step info from name
                if "Step 1" in name:
                    step_name = "Step 1: Client Brief"
                elif "Step 2" in name:
                    step_name = "Step 2: Copy Package"
                elif "Step 3" in name:
                    step_name = "Step 3: Landing Page"
                elif "Step 4" in name:
                    step_name = "Step 4: Publish Page"
                elif "Step 5" in name:
                    step_name = "Step 5: Ads Setup"
                elif "Step 6" in name:
                    step_name = "Step 6: Final Review"
                elif "Step 7" in name:
                    step_name = "Step 7: Archive"
                elif "Final" in name:
                    step_name = "Final: Pipeline Complete"
                elif "Start Row" in name:
                    step_name = "Pipeline Started"
                else:
                    step_name = name

                new_nodes.append(create_http_tracker_append_node(node, step_name))
                print(f"Transformed: {name} -> HTTP /drive/tracker/append")
            else:
                new_nodes.append(node)
        else:
            new_nodes.append(node)

    workflow["nodes"] = new_nodes

    # Update metadata
    workflow["name"] = workflow["name"].replace("LOCAL", "HTTP-API")
    if workflow.get("meta") is None:
        workflow["meta"] = {}
    workflow["meta"]["notes"] = (
        "HTTP-API VERSION: Uses Python FastAPI endpoints instead of n8n Google Sheets nodes.\n"
        "Requires: FastAPI server running at http://localhost:8000\n"
        "Endpoints: POST /drive/tracker/create, POST /drive/tracker/append"
    )

    return workflow


def main():
    # Read workflow
    with open(INPUT_FILE) as f:
        workflow = json.load(f)

    print(f"Loaded workflow: {workflow['name']}")
    print(f"Total nodes: {len(workflow['nodes'])}")

    # Count Google Sheets nodes
    sheets_nodes = [n for n in workflow["nodes"] if n["type"] == "n8n-nodes-base.googleSheets"]
    print(f"Google Sheets nodes to transform: {len(sheets_nodes)}")

    # Transform
    transformed = transform_workflow(workflow)

    # Save
    with open(OUTPUT_FILE, "w") as f:
        json.dump(transformed, f, indent=2)

    print(f"\nSaved transformed workflow to: {OUTPUT_FILE}")
    print(f"Import with: n8n-mcp import {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
