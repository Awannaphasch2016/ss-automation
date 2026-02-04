#!/usr/bin/env python3
"""
Sync n8n Workflow Registry

Auto-discovers workflows from local and cloud n8n instances,
creates a mapping registry for portable workflow transformations.

Usage:
    # Sync from local n8n only
    python scripts/sync_workflow_registry.py

    # Sync from both local and cloud
    python scripts/sync_workflow_registry.py --include-cloud

The registry enables transformation scripts to resolve workflow IDs
without hardcoding, making exports portable across n8n instances.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import requests
import yaml

REGISTRY_PATH = Path(".claude/registry/n8n-workflows.yaml")


def get_doppler_secret(key: str, config: str) -> str:
    """Get secret from Doppler."""
    result = subprocess.run(
        ["doppler", "secrets", "get", key, "--plain",
         "--project", "ss-automation", "--config", config],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        raise ValueError(f"Failed to get {key} from Doppler: {result.stderr}")
    return result.stdout.strip()


def query_n8n_workflows(env: str) -> list[dict]:
    """Query workflows from an n8n instance."""
    if env == "local":
        api_url = "http://localhost:5678/api/v1"
        api_key = get_doppler_secret("N8N_API_KEY", "dev_anak")
    elif env == "cloud":
        api_url = get_doppler_secret("N8N_API_URL", "dev").rstrip("/api/v1") + "/api/v1"
        api_key = get_doppler_secret("N8N_API_KEY", "dev")
    else:
        raise ValueError(f"Unknown environment: {env}")

    try:
        response = requests.get(
            f"{api_url}/workflows",
            headers={"X-N8N-API-KEY": api_key},
            timeout=10
        )
        response.raise_for_status()
        return response.json().get("data", [])
    except requests.RequestException as e:
        print(f"Warning: Could not query {env} n8n: {e}")
        return []


def extract_workflow_number(name: str) -> int | None:
    """Extract workflow number from name (e.g., 'WF-07: ...' -> 7)."""
    match = re.search(r"WF-(\d+)", name, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def find_by_pattern(workflows: list[dict], pattern: str) -> dict | None:
    """Find workflow matching name pattern."""
    for wf in workflows:
        if pattern.lower() in wf["name"].lower():
            return wf
    return None


def sync_registry(include_cloud: bool = False):
    """Sync workflow registry from n8n instances."""
    print("Querying local n8n...")
    local_workflows = query_n8n_workflows("local")
    print(f"  Found {len(local_workflows)} workflows")

    cloud_workflows = []
    if include_cloud:
        print("Querying cloud n8n...")
        cloud_workflows = query_n8n_workflows("cloud")
        print(f"  Found {len(cloud_workflows)} workflows")

    # Build registry
    registry = {
        "version": "1.0",
        "description": "n8n workflow ID mapping for portable transformations",
        "workflows": []
    }

    # Index cloud workflows by number
    cloud_by_num = {}
    for wf in cloud_workflows:
        num = extract_workflow_number(wf["name"])
        if num:
            cloud_by_num[num] = wf

    # Build entries from local workflows
    for local_wf in local_workflows:
        wf_num = extract_workflow_number(local_wf["name"])
        if not wf_num:
            continue

        cloud_wf = cloud_by_num.get(wf_num)

        entry = {
            "logical_id": f"wf{wf_num:02d}",
            "name_pattern": f"WF-{wf_num:02d}",
            "local": {
                "id": local_wf["id"],
                "name": local_wf["name"],
            }
        }

        if cloud_wf:
            entry["cloud"] = {
                "id": cloud_wf["id"],
                "name": cloud_wf["name"],
            }

        registry["workflows"].append(entry)

    # Sort by workflow number
    registry["workflows"].sort(key=lambda x: x["logical_id"])

    # Save registry
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(REGISTRY_PATH, "w") as f:
        yaml.dump(registry, f, default_flow_style=False, sort_keys=False)

    print(f"\nSynced {len(registry['workflows'])} workflows to {REGISTRY_PATH}")

    # Print summary
    print("\nRegistry contents:")
    for wf in registry["workflows"]:
        local_id = wf["local"]["id"]
        cloud_id = wf.get("cloud", {}).get("id", "N/A")
        print(f"  {wf['logical_id']}: local={local_id}, cloud={cloud_id}")


def main():
    parser = argparse.ArgumentParser(description="Sync n8n workflow registry")
    parser.add_argument(
        "--include-cloud",
        action="store_true",
        help="Include cloud n8n in sync"
    )
    args = parser.parse_args()

    sync_registry(include_cloud=args.include_cloud)


if __name__ == "__main__":
    main()
