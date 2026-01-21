#!/usr/bin/env python3
"""
Demo: Tracking Sheet Creation

Demonstrates creating tracking sheets in Google Sheets:
1. Connect to Google Sheets API via Service Account
2. Health check (verify access)
3. Create tracking sheet with config populated

Usage:
    # Health check only
    python demo_sheets_integration.py --health

    # Create tracking sheet
    python demo_sheets_integration.py --create \
        --client "Acme Corp" \
        --service "WEB_B2B" \
        --owner "John Doe"

Reference: task-20260117-006 (Auto1: Instantiate tracking sheet)
"""

import argparse
import logging
import sys

# Add project root to path
sys.path.insert(0, str(__file__).rsplit('/', 1)[0])

from src.sheets import create_tracking_client

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def health_check():
    """Check Google Sheets connectivity."""
    print("\n" + "=" * 70)
    print("GOOGLE SHEETS HEALTH CHECK")
    print("=" * 70)

    try:
        client = create_tracking_client()

        if client.health_check():
            print("\nSUCCESS: Connected to Google Sheets")

            # List existing sheets
            sheets = client.list_sheets()
            if sheets:
                print(f"\nExisting sheets in folder ({len(sheets)}):")
                for sheet in sheets[:10]:
                    print(f"  - {sheet.get('name')}")
                if len(sheets) > 10:
                    print(f"  ... and {len(sheets) - 10} more")
            else:
                print("\nNo existing sheets in folder")

            return True
        else:
            print("\nFAILED: Could not access Google Sheets")
            return False

    except ValueError as e:
        print(f"\nERROR: {e}")
        return False


def create_sheet(client_name: str, service_type: str, owner_name: str = None):
    """Create a tracking sheet."""
    print("\n" + "=" * 70)
    print("TRACKING SHEET CREATION")
    print("=" * 70)

    try:
        client = create_tracking_client()

        if not client.health_check():
            print("\nERROR: Sheets health check failed")
            return False

        print(f"\nCreating tracking sheet:")
        print(f"  Client: {client_name}")
        print(f"  Service Type: {service_type}")
        print(f"  Owner: {owner_name or 'Not specified'}")

        print("\nCreating...")

        result = client.create_tracking_sheet(
            client_name=client_name,
            service_type=service_type,
            owner_name=owner_name,
        )

        print("\n" + "=" * 70)
        print("SUCCESS!")
        print("=" * 70)
        print(f"\nSheet Created:")
        print(f"  Name: {result.sheet_name}")
        print(f"  ID: {result.sheet_id}")
        print(f"  URL: {result.url}")
        print(f"  Config Populated: {result.config_populated}")

        return True

    except ValueError as e:
        print(f"\nERROR: {e}")
        return False
    except Exception as e:
        logger.exception("Failed to create sheet")
        print(f"\nERROR: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Demo tracking sheet creation"
    )
    parser.add_argument(
        "--health",
        action="store_true",
        help="Run health check only",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create a tracking sheet",
    )
    parser.add_argument(
        "--client",
        help="Client name for sheet",
    )
    parser.add_argument(
        "--service",
        default="NEW_BUSINESS",
        help="Service type",
    )
    parser.add_argument(
        "--owner",
        help="Project owner name",
    )

    args = parser.parse_args()

    if args.health:
        success = health_check()
    elif args.create:
        if not args.client:
            print("ERROR: --client required for --create")
            return 1
        success = create_sheet(args.client, args.service, args.owner)
    else:
        parser.print_help()
        return 0

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
