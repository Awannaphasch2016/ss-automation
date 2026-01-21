#!/usr/bin/env python3
"""
Demo: Google Drive Folder Creation

Demonstrates creating client folder structures in Google Drive:
1. Connect to Google Drive API via Service Account
2. Health check (verify access to parent folder)
3. Create client folder with service-type-specific structure

Usage:
    # Health check only
    python demo_drive_integration.py --health

    # Create client folder
    python demo_drive_integration.py --create \
        --client "Acme Corp" \
        --service "WEB_B2B"

Prerequisites:
    1. Service account JSON stored in Doppler as GOOGLE_SERVICE_ACCOUNT_JSON
    2. Parent folder shared with service account email
    3. Parent folder ID set in Doppler as GOOGLE_DRIVE_PARENT_FOLDER_ID

Reference: task-20260117-005 (Auto1: Create client folder structure in Google Drive)
"""

import argparse
import logging
import sys

# Add project root to path
sys.path.insert(0, str(__file__).rsplit('/', 1)[0])

from src.drive import create_drive_client, get_folder_template

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def health_check():
    """Check Google Drive connectivity."""
    print("\n" + "=" * 70)
    print("GOOGLE DRIVE HEALTH CHECK")
    print("=" * 70)

    try:
        client = create_drive_client()

        if client.health_check():
            print("\nSUCCESS: Connected to Google Drive")
            print(f"Parent folder ID: {client.parent_folder_id}")

            # List existing folders
            folders = client.list_folders()
            if folders:
                print(f"\nExisting folders in parent ({len(folders)}):")
                for folder in folders[:10]:  # Show first 10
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
        print("\nSetup steps:")
        print("1. Create service account in Google Cloud Console")
        print("2. Download JSON key file")
        print("3. Store in Doppler: doppler secrets set GOOGLE_SERVICE_ACCOUNT_JSON='<json>'")
        print("4. Create parent folder in Google Drive")
        print("5. Share folder with service account email")
        print("6. Set folder ID: doppler secrets set GOOGLE_DRIVE_PARENT_FOLDER_ID=<id>")
        return False


def create_client_folder(client_name: str, service_type: str):
    """Create a client folder structure."""
    print("\n" + "=" * 70)
    print("GOOGLE DRIVE FOLDER CREATION")
    print("=" * 70)

    try:
        client = create_drive_client()

        if not client.health_check():
            print("\nERROR: Drive health check failed")
            return False

        # Show template structure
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

        # Create the folder structure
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
        description="Demo Google Drive folder creation"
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
        success = health_check()
    elif args.create:
        if not args.client:
            print("ERROR: --client required for --create")
            return 1
        success = create_client_folder(args.client, args.service)
    else:
        parser.print_help()
        return 0

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
