"""
CRM Integration Module

Handles deal data fetching and validation from CRM systems.
Currently supports: HubSpot

Usage:
    from src.crm import HubSpotClient, validate_deal_data

    # With real HubSpot
    client = HubSpotClient(access_token="your-token")
    result = client.fetch_deal("deal-id")

    if result.is_valid:
        deal = result.deal_data
        # Proceed to downstream automation
    else:
        # Handle validation failure
        handler = LoggingValidationHandler()
        handler.handle_validation_failure(result, deal_id, deal_name, owner_email)
"""

from src.crm.schemas import (
    Contact,
    DealData,
    DealOwner,
    DealStage,
    DealValidationResult,
    ServiceType,
    ValidationError,
    validate_deal_data,
)
from src.crm.hubspot_client import HubSpotClient, create_hubspot_client
from src.crm.validation_handler import (
    LoggingValidationHandler,
    ValidationHandler,
    ValidationHandlerResult,
)

__all__ = [
    # Schemas
    "Contact",
    "DealData",
    "DealOwner",
    "DealStage",
    "DealValidationResult",
    "ServiceType",
    "ValidationError",
    "validate_deal_data",
    # HubSpot client
    "HubSpotClient",
    "create_hubspot_client",
    # Validation handler
    "LoggingValidationHandler",
    "ValidationHandler",
    "ValidationHandlerResult",
]
