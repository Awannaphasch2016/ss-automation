#!/usr/bin/env python3
"""
Demo: Google Drive Folder Creation

Demonstrates creating client folder structures in Google Drive
using multi-tenant credentials from Supabase.

Usage:
    # Health check only
    doppler run -- python demo_drive_integration.py --health --client-id greenleaf

    # Create client folder
    doppler run -- python demo_drive_integration.py --create \
        --client-id greenleaf \
        --client "Acme Corp" \
        --service "WEB_B2B"

Prerequisites:
    1. Client credentials seeded in Supabase (see scripts/seed_client_from_doppler.py)
    2. CLIENT_SECRETS_ENCRYPTION_KEY set in Doppler
    3. SUPABASE_DATABASE_URL set in Doppler

Reference: task-20260117-005 (Auto1: Create client folder structure in Google Drive)
"""

import argparse
import logging
import os
import sys

sys.path.insert(0, str(__file__).rsplit('/', 1)[0])

from src.drive.schemas import get_folder_template
from src.linkedin.models import create_db_engine, get_database_url
from src.multi_tenant.client_factory import build_drive_client
from src.multi_tenant.client_store import ClientStore

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _get_store() -> ClientStore:
    """Initialize ClientStore from Doppler env vars."""
    encryption_key = os.environ.get("CLIENT_SECRETS_ENCRYPTION_KEY", "")
    if not encryption_key:
        print("ERROR: CLIENT_SECRETS_ENCRYPTION_KEY not set in Doppler")
        sys.exit(1)

    db_url = get_database_url()
    if not db_url.startswith("postgres"):
        print("ERROR: SUPABASE_DATABASE_URL must be a PostgreSQL URL")
        sys.exit(1)

    engine = create_db_engine(database_url=db_url)
    return ClientStore(engine=engine, encryption_key=encryption_key)


def health_check(client_id: str):
    """Check Google Drive connectivity for a specific client."""
    print("\n" + "=" * 70)
    print("GOOGLE DRIVE HEALTH CHECK")
    print("=" * 70)

    try:
        store = _get_store()
        creds = store.get_credentials(client_id)
        client = build_drive_client(creds)

        if client.health_check():
            print(f"\nSUCCESS: Connected to Google Drive for client '{client_id}'")
            print(f"Parent folder ID: {client.parent_folder_id}")

            folders = client.list_folders()
            if folders:
                print(f"\nExisting folders in parent ({len(folders)}):")
                for folder in folders[:10]:
                    print(f"  - {folder.get('name')} ({folder.get('id')})")
                if len(folders) > 10:
                    print(f"  ... and {len(folders) - 10} more")
            else:
                print("\nNo existing folders in parent folder")

            return True
        else:
            print("\nFAILED: Could not access Google Drive")
            return False

    except ValueError as e:
        print(f"\nERROR: {e}")
        return False


def create_client_folder(client_id: str, client_name: str, service_type: str):
    """Create a client folder structure."""
    print("\n" + "=" * 70)
    print("GOOGLE DRIVE FOLDER CREATION")
    print("=" * 70)

    try:
        store = _get_store()
        creds = store.get_credentials(client_id)
        client = build_drive_client(creds)

        if not client.health_check():
            print("\nERROR: Drive health check failed")
            return False

        template = get_folder_template(service_type)
        print(f"\nCreating folder structure for:")
        print(f"  Client: {client_name}")
        print(f"  Service Type: {service_type}")
        print(f"\nTemplate folders ({len(template)}):")
        for folder in template:
            print(f"  - {folder.name}")
            for subfolder in folder.subfolders:
                print(f"    - {subfolder.name}")

        print("\nCreating...")

        result = client.create_client_folder(
            client_name=client_name,
            service_type=service_type,
        )

        print("\n" + "=" * 70)
        print("SUCCESS!")
        print("=" * 70)
        print(f"\nFolder Created:")
        print(f"  Name: {result.root_folder_name}")
        print(f"  ID: {result.root_folder_id}")
        print(f"  URL: {result.url}")
        print(f"\nSubfolders ({len(result.subfolders)}):")
        for name, folder_id in list(result.subfolders.items())[:10]:
            print(f"  - {name}")
        if len(result.subfolders) > 10:
            print(f"  ... and {len(result.subfolders) - 10} more")

        return True

    except ValueError as e:
        print(f"\nERROR: {e}")
        return False
    except Exception as e:
        logger.exception("Failed to create folder")
        print(f"\nERROR: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Demo Google Drive folder creation (multi-tenant)"
    )
    parser.add_argument(
        "--client-id",
        required=True,
        help="Client identifier in Supabase (e.g., 'greenleaf')",
    )
    parser.add_argument(
        "--health",
        action="store_true",
        help="Run health check only",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create a client folder",
    )
    parser.add_argument(
        "--client",
        help="Client name for folder",
    )
    parser.add_argument(
        "--service",
        default="NEW_BUSINESS",
        help="Service type (WEB_B2B, LEADGEN_FUNNEL, NEW_BUSINESS, etc.)",
    )

    args = parser.parse_args()

    if args.health:
        success = health_check(args.client_id)
    elif args.create:
        if not args.client:
            print("ERROR: --client required for --create")
            return 1
        success = create_client_folder(args.client_id, args.client, args.service)
    else:
        parser.print_help()
        return 0

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
