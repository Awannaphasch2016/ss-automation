#!/usr/bin/env python3
"""
Demo: CRM Deal Data Fetch and Validation

Demonstrates the Auto1 flow:
1. Fetch deal data from HubSpot (or use mock data)
2. Validate required fields
3. Handle validation failures

Usage:
    # With mock data (no HubSpot token needed)
    python demo_crm_integration.py

    # With real HubSpot (requires HUBSPOT_ACCESS_TOKEN in .env)
    python demo_crm_integration.py --deal-id 12345678

Reference: task-20260117-001 (Auto1: Fetch and validate deal data from CRM)
"""

import argparse
import logging
import sys
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(__file__).rsplit('/', 1)[0])

from src.crm.schemas import (
    Contact,
    DealData,
    DealOwner,
    DealStage,
    ServiceType,
    validate_deal_data,
)
from src.crm.validation_handler import LoggingValidationHandler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================================================================
# Mock Data for Testing
# =============================================================================

def create_valid_mock_deal() -> DealData:
    """Create a valid mock deal with all required fields."""
    return DealData(
        deal_id="mock-deal-001",
        deal_name="Acme Corp B2B Website",
        client_name="Acme Corporation",
        primary_contact=Contact(
            id="contact-001",
            email="john.smith@acmecorp.com",
            first_name="John",
            last_name="Smith",
            phone="+1-555-123-4567",
        ),
        service_type=ServiceType.WEB_B2B,
        deal_owner=DealOwner(
            id="owner-001",
            email="sarah@agency.com",
            name="Sarah Johnson",
        ),
        deal_stage=DealStage.WON,
        amount=15000.00,
        currency="USD",
        close_date=datetime(2026, 1, 15),
        language="en",
        region="US",
        notes="Client wants a modern B2B website with lead capture forms.",
    )


def create_invalid_mock_deal_missing_contact() -> DealData:
    """Create a mock deal with missing contact (validation should fail)."""
    return DealData(
        deal_id="mock-deal-002",
        deal_name="Beta Inc Funnel",
        client_name="Beta Inc",
        primary_contact=None,  # Missing!
        service_type=ServiceType.LEADGEN_FUNNEL,
        deal_owner=DealOwner(
            id="owner-001",
            email="sarah@agency.com",
            name="Sarah Johnson",
        ),
    )


def create_invalid_mock_deal_unknown_service() -> DealData:
    """Create a mock deal with unknown service type."""
    return DealData(
        deal_id="mock-deal-003",
        deal_name="Gamma LLC Project",
        client_name="Gamma LLC",
        primary_contact=Contact(
            id="contact-003",
            email="jane@gammallc.com",
            first_name="Jane",
            last_name="Doe",
        ),
        service_type=ServiceType.UNKNOWN,  # Needs manual classification
        deal_owner=DealOwner(
            id="owner-002",
            email="mike@agency.com",
            name="Mike Brown",
        ),
    )


def create_invalid_mock_deal_missing_owner() -> DealData:
    """Create a mock deal with missing owner."""
    return DealData(
        deal_id="mock-deal-004",
        deal_name="Delta Corp Website",
        client_name="Delta Corp",
        primary_contact=Contact(
            id="contact-004",
            email="bob@deltacorp.com",
            first_name="Bob",
            last_name="Wilson",
        ),
        service_type=ServiceType.WEB_B2B,
        deal_owner=None,  # Missing!
    )


# =============================================================================
# Demo Functions
# =============================================================================

def demo_valid_deal():
    """Demonstrate validation of a valid deal."""
    print("\n" + "=" * 70)
    print("DEMO: Valid Deal")
    print("=" * 70)

    deal = create_valid_mock_deal()
    print(f"\nDeal: {deal.deal_name}")
    print(f"Client: {deal.client_name}")
    print(f"Contact: {deal.primary_contact.full_name} ({deal.primary_contact.email})")
    print(f"Service: {deal.service_type.value}")
    print(f"Owner: {deal.deal_owner.name}")
    print(f"Amount: ${deal.amount:,.2f}")

    result = validate_deal_data(deal)

    print(f"\nValidation Result: {result}")
    if result.warnings:
        print("Warnings:")
        for w in result.warnings:
            print(f"  - {w}")

    return result.is_valid


def demo_missing_contact():
    """Demonstrate validation failure: missing contact."""
    print("\n" + "=" * 70)
    print("DEMO: Missing Contact (Validation Failure)")
    print("=" * 70)

    deal = create_invalid_mock_deal_missing_contact()
    print(f"\nDeal: {deal.deal_name}")
    print(f"Client: {deal.client_name}")
    print(f"Contact: {deal.primary_contact}")  # None

    result = validate_deal_data(deal)

    print(f"\nValidation Result: {result}")
    print("Errors:")
    for e in result.errors:
        print(f"  - {e}")

    # Handle the failure
    handler = LoggingValidationHandler()
    handler_result = handler.handle_validation_failure(
        validation_result=result,
        deal_id=deal.deal_id,
        deal_name=deal.deal_name,
        owner_email=deal.deal_owner.email if deal.deal_owner else None,
    )
    print(f"\nHandler Result: task_created={handler_result.task_created}")

    return result.is_valid


def demo_unknown_service():
    """Demonstrate validation failure: unknown service type."""
    print("\n" + "=" * 70)
    print("DEMO: Unknown Service Type (Requires Manual Classification)")
    print("=" * 70)

    deal = create_invalid_mock_deal_unknown_service()
    print(f"\nDeal: {deal.deal_name}")
    print(f"Service Type: {deal.service_type.value}")

    result = validate_deal_data(deal)

    print(f"\nValidation Result: {result}")
    print("Errors:")
    for e in result.errors:
        print(f"  - {e}")

    return result.is_valid


def demo_real_hubspot(deal_id: str):
    """Fetch and validate a real deal from HubSpot."""
    print("\n" + "=" * 70)
    print(f"DEMO: Real HubSpot Deal ({deal_id})")
    print("=" * 70)

    try:
        from src.crm.hubspot_client import create_hubspot_client

        client = create_hubspot_client()

        # Health check
        if not client.health_check():
            print("ERROR: HubSpot health check failed")
            return False

        # Fetch deal
        result = client.fetch_deal(deal_id)

        print(f"\nValidation Result: {result}")

        if result.is_valid:
            deal = result.deal_data
            print(f"\nDeal: {deal.deal_name}")
            print(f"Client: {deal.client_name}")
            if deal.primary_contact:
                print(f"Contact: {deal.primary_contact.full_name} ({deal.primary_contact.email})")
            print(f"Service: {deal.service_type.value}")
            if deal.deal_owner:
                print(f"Owner: {deal.deal_owner.name}")
            if deal.amount:
                print(f"Amount: ${deal.amount:,.2f}")
        else:
            print("Errors:")
            for e in result.errors:
                print(f"  - {e}")

        if result.warnings:
            print("Warnings:")
            for w in result.warnings:
                print(f"  - {w}")

        return result.is_valid

    except ValueError as e:
        print(f"ERROR: {e}")
        print("\nTo use real HubSpot data:")
        print("1. Create a private app in HubSpot Settings > Integrations > Private Apps")
        print("2. Grant scopes: crm.objects.deals.read, crm.objects.contacts.read, etc.")
        print("3. Set HUBSPOT_ACCESS_TOKEN in .env")
        return False


# =============================================================================
# Main
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Demo CRM deal data fetch and validation"
    )
    parser.add_argument(
        "--deal-id",
        help="Real HubSpot deal ID to fetch (requires HUBSPOT_ACCESS_TOKEN)",
    )

    args = parser.parse_args()

    print("=" * 70)
    print("CRM Integration Demo - Auto1: Fetch and Validate Deal Data")
    print("=" * 70)

    if args.deal_id:
        # Real HubSpot data
        success = demo_real_hubspot(args.deal_id)
    else:
        # Mock data demos
        results = []
        results.append(("Valid Deal", demo_valid_deal()))
        results.append(("Missing Contact", demo_missing_contact()))
        results.append(("Unknown Service", demo_unknown_service()))

        print("\n" + "=" * 70)
        print("SUMMARY")
        print("=" * 70)
        for name, is_valid in results:
            status = "✅ PASS" if is_valid else "❌ FAIL"
            print(f"  {name}: {status}")

        success = all(r[1] for r in results if "Valid" in r[0])

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
