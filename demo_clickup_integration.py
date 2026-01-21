#!/usr/bin/env python3
"""
Demo: ClickUp Project Creation

Demonstrates creating a project structure in ClickUp:
1. Connect to ClickUp API
2. List workspaces and spaces (to find IDs)
3. Create project folder with tasks from template

Usage:
    # Discovery mode (find workspace/space IDs)
    python demo_clickup_integration.py --discover

    # Create project (requires CLICKUP_WORKSPACE_ID and CLICKUP_SPACE_ID)
    python demo_clickup_integration.py --create \
        --client "Acme Corp" \
        --service "WEB_B2B" \
        --owner "owner@agency.com"

Reference: task-20260117-004 (Auto1: Create project in PM tool from template)
"""

import argparse
import logging
import sys

# Add project root to path
sys.path.insert(0, str(__file__).rsplit('/', 1)[0])

from src.pm.clickup_client import ClickUpClient, create_clickup_client
from src.pm.schemas import get_template_for_service

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def discover_clickup_structure():
    """Discover ClickUp workspace and space IDs."""
    print("\n" + "=" * 70)
    print("CLICKUP DISCOVERY MODE")
    print("=" * 70)

    try:
        client = create_clickup_client()

        if not client.health_check():
            print("ERROR: ClickUp health check failed")
            return False

        # Get workspaces
        workspaces = client.get_workspaces()
        print(f"\nFound {len(workspaces)} workspace(s):\n")

        for ws in workspaces:
            ws_id = ws.get("id")
            ws_name = ws.get("name")
            print(f"  Workspace: {ws_name}")
            print(f"  ID: {ws_id}")
            print(f"  → Set CLICKUP_WORKSPACE_ID={ws_id}")

            # Get spaces in this workspace
            spaces = client.get_spaces(ws_id)
            print(f"\n  Spaces in '{ws_name}':")

            for space in spaces:
                space_id = space.get("id")
                space_name = space.get("name")
                print(f"    - {space_name} (ID: {space_id})")
                print(f"      → Set CLICKUP_SPACE_ID={space_id}")

            print()

        print("-" * 70)
        print("Next steps:")
        print("1. Choose a workspace and space from above")
        print("2. Set in Doppler:")
        print("   doppler secrets set CLICKUP_WORKSPACE_ID=<workspace_id>")
        print("   doppler secrets set CLICKUP_SPACE_ID=<space_id>")
        print("3. Run: python demo_clickup_integration.py --create --client 'Test Client' --service WEB_B2B")
        print("-" * 70)

        return True

    except ValueError as e:
        print(f"ERROR: {e}")
        print("\nTo configure ClickUp:")
        print("1. Go to ClickUp > Settings > Apps > API Token")
        print("2. Generate a personal API token")
        print("3. Set: doppler secrets set CLICKUP_API_TOKEN=pk_...")
        return False


def create_project(client_name: str, service_type: str, owner_email: str = None):
    """Create a project in ClickUp."""
    print("\n" + "=" * 70)
    print("CLICKUP PROJECT CREATION")
    print("=" * 70)

    try:
        from src.config import CLICKUP_WORKSPACE_ID, CLICKUP_SPACE_ID

        if not CLICKUP_WORKSPACE_ID or not CLICKUP_SPACE_ID:
            print("ERROR: CLICKUP_WORKSPACE_ID and CLICKUP_SPACE_ID required")
            print("Run with --discover first to find these IDs")
            return False

        client = create_clickup_client()

        if not client.health_check():
            print("ERROR: ClickUp health check failed")
            return False

        print(f"\nCreating project:")
        print(f"  Client: {client_name}")
        print(f"  Service Type: {service_type}")
        print(f"  Owner: {owner_email or 'Not assigned'}")
        print(f"  Workspace: {CLICKUP_WORKSPACE_ID}")
        print(f"  Space: {CLICKUP_SPACE_ID}")

        # Show template tasks
        template = get_template_for_service(service_type)
        print(f"\n  Template tasks ({len(template.tasks)}):")
        for task in template.tasks:
            due = f"Due: +{task.due_days_offset}d" if task.due_days_offset else ""
            print(f"    - {task.name} {due}")

        print("\nCreating...")

        # Create the project
        project = client.create_project_from_deal(
            space_id=CLICKUP_SPACE_ID,
            workspace_id=CLICKUP_WORKSPACE_ID,
            client_name=client_name,
            service_type=service_type,
            owner_email=owner_email,
        )

        print("\n" + "=" * 70)
        print("SUCCESS!")
        print("=" * 70)
        print(f"\nProject Created:")
        print(f"  Folder: {project.folder_name}")
        print(f"  Folder ID: {project.folder_id}")
        print(f"  List ID: {project.list_id}")
        print(f"  URL: {project.url}")
        print(f"\nTasks Created ({len(project.tasks_created)}):")
        for task in project.tasks_created:
            print(f"  - {task.name} (ID: {task.task_id})")

        return True

    except ValueError as e:
        print(f"ERROR: {e}")
        return False
    except Exception as e:
        logger.exception("Failed to create project")
        print(f"ERROR: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Demo ClickUp project creation"
    )
    parser.add_argument(
        "--discover",
        action="store_true",
        help="Discover workspace and space IDs",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create a project",
    )
    parser.add_argument(
        "--client",
        help="Client name for project",
    )
    parser.add_argument(
        "--service",
        default="WEB_B2B",
        help="Service type (WEB_B2B, LEADGEN_FUNNEL, NEW_BUSINESS, etc.)",
    )
    parser.add_argument(
        "--owner",
        help="Owner email for task assignment",
    )

    args = parser.parse_args()

    if args.discover:
        success = discover_clickup_structure()
    elif args.create:
        if not args.client:
            print("ERROR: --client required for --create")
            return 1
        success = create_project(args.client, args.service, args.owner)
    else:
        parser.print_help()
        return 0

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
