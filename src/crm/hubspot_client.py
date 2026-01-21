"""
HubSpot CRM Client

Fetches deal data from HubSpot CRM API.
Reference: https://developers.hubspot.com/docs/api/crm/deals

Authentication: Private app access token
Free tier limitations:
- 1,000,000 contacts
- Unlimited deals
- 10 custom properties max
- API rate limits apply (100 requests/10 seconds for private apps)
"""

import logging
from datetime import datetime
from typing import Optional

import requests

from src.crm.schemas import (
    Contact,
    DealData,
    DealOwner,
    DealStage,
    DealValidationResult,
    ServiceType,
    validate_deal_data,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Service Type Mapping
# =============================================================================

SERVICE_TYPE_MAPPING: dict[str, ServiceType] = {
    # Common HubSpot deal type names -> canonical service types
    "website": ServiceType.WEB_B2B,
    "web design": ServiceType.WEB_B2B,
    "b2b website": ServiceType.WEB_B2B,
    "landing page": ServiceType.WEB_B2B,
    "lead generation": ServiceType.LEADGEN_FUNNEL,
    "leadgen": ServiceType.LEADGEN_FUNNEL,
    "funnel": ServiceType.LEADGEN_FUNNEL,
    "recruiting": ServiceType.RECRUITING,
    "hr": ServiceType.RECRUITING,
    "talent acquisition": ServiceType.RECRUITING,
    "ecommerce": ServiceType.ECOMMERCE,
    "e-commerce": ServiceType.ECOMMERCE,
    "online store": ServiceType.ECOMMERCE,
    "shopify": ServiceType.ECOMMERCE,
    "branding": ServiceType.BRANDING,
    "brand identity": ServiceType.BRANDING,
    "logo design": ServiceType.BRANDING,
    "consulting": ServiceType.CONSULTING,
    "strategy": ServiceType.CONSULTING,
    "advisory": ServiceType.CONSULTING,
    # New business type
    "newbusiness": ServiceType.NEW_BUSINESS,
    "new business": ServiceType.NEW_BUSINESS,
    "new_business": ServiceType.NEW_BUSINESS,
}


def normalize_service_type(raw_type: str) -> ServiceType:
    """
    Map CRM deal type to canonical ServiceType.

    Implements task-20260117-002 (Normalize service type to internal config).

    Args:
        raw_type: Deal type string from HubSpot

    Returns:
        Canonical ServiceType enum value
    """
    if not raw_type:
        return ServiceType.UNKNOWN

    normalized = raw_type.lower().strip()

    # Direct match
    if normalized in SERVICE_TYPE_MAPPING:
        return SERVICE_TYPE_MAPPING[normalized]

    # Partial match (check if any key is contained in the raw type)
    for key, service_type in SERVICE_TYPE_MAPPING.items():
        if key in normalized:
            return service_type

    logger.warning(f"Could not map service type: '{raw_type}' -> UNKNOWN")
    return ServiceType.UNKNOWN


# =============================================================================
# Deal Stage Mapping
# =============================================================================

DEAL_STAGE_MAPPING: dict[str, DealStage] = {
    # HubSpot default stages
    "closedwon": DealStage.WON,
    "closed won": DealStage.WON,
    "won": DealStage.WON,
    "closedlost": DealStage.LOST,
    "closed lost": DealStage.LOST,
    "lost": DealStage.LOST,
    # Other stages = in progress
    "appointmentscheduled": DealStage.IN_PROGRESS,
    "qualifiedtobuy": DealStage.IN_PROGRESS,
    "presentationscheduled": DealStage.IN_PROGRESS,
    "decisionmakerboughtin": DealStage.IN_PROGRESS,
    "contractsent": DealStage.IN_PROGRESS,
}


def normalize_deal_stage(stage_id: str) -> DealStage:
    """Map HubSpot deal stage to canonical DealStage."""
    if not stage_id:
        return DealStage.UNKNOWN

    normalized = stage_id.lower().strip().replace("_", "").replace("-", "")

    if normalized in DEAL_STAGE_MAPPING:
        return DEAL_STAGE_MAPPING[normalized]

    # Check for partial matches
    if "won" in normalized:
        return DealStage.WON
    if "lost" in normalized:
        return DealStage.LOST

    return DealStage.IN_PROGRESS  # Default to in progress


# =============================================================================
# HubSpot Client
# =============================================================================

class HubSpotClient:
    """
    HubSpot CRM API Client.

    Usage:
        client = HubSpotClient(access_token="your-token")

        # Fetch and validate a deal
        result = client.fetch_deal("123456789")
        if result.is_valid:
            deal = result.deal_data
            print(f"Client: {deal.client_name}")
        else:
            print(f"Validation errors: {result.error_messages}")

        # Health check
        if client.health_check():
            print("HubSpot connection OK")
    """

    BASE_URL = "https://api.hubapi.com"

    def __init__(self, access_token: str):
        """
        Initialize HubSpot client.

        Args:
            access_token: HubSpot private app access token
                Get from: Settings > Integrations > Private Apps
        """
        if not access_token:
            raise ValueError(
                "HubSpot access token is required. "
                "Create a private app in HubSpot and get the access token."
            )

        self.access_token = access_token
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        })

    def _get(self, endpoint: str, params: dict = None) -> dict:
        """Make GET request to HubSpot API."""
        url = f"{self.BASE_URL}{endpoint}"
        response = self._session.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json()

    def health_check(self) -> bool:
        """
        Verify API connectivity by fetching account info.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            # Try to fetch deals with limit 1 to verify access
            self._get("/crm/v3/objects/deals", params={"limit": 1})
            logger.info("HubSpot health check passed")
            return True
        except requests.RequestException as e:
            logger.error(f"HubSpot health check failed: {e}")
            return False

    def get_deal_raw(self, deal_id: str) -> dict:
        """
        Fetch raw deal data from HubSpot.

        Args:
            deal_id: HubSpot deal ID

        Returns:
            Raw deal object from HubSpot API
        """
        # Request deal with all default properties + associations
        params = {
            "properties": ",".join([
                "dealname",
                "dealstage",
                "pipeline",
                "amount",
                "closedate",
                "hubspot_owner_id",
                "dealtype",
                "description",
                "notes_last_updated",
            ]),
            "associations": "contacts,companies",
        }

        return self._get(f"/crm/v3/objects/deals/{deal_id}", params=params)

    def get_contact(self, contact_id: str) -> dict:
        """Fetch contact details."""
        params = {
            "properties": "firstname,lastname,email,phone",
        }
        return self._get(f"/crm/v3/objects/contacts/{contact_id}", params=params)

    def get_company(self, company_id: str) -> dict:
        """Fetch company details."""
        params = {
            "properties": "name,domain,phone,industry",
        }
        return self._get(f"/crm/v3/objects/companies/{company_id}", params=params)

    def get_owner(self, owner_id: str) -> dict:
        """Fetch owner (HubSpot user) details."""
        return self._get(f"/crm/v3/owners/{owner_id}")

    def fetch_deal(self, deal_id: str) -> DealValidationResult:
        """
        Fetch deal data and validate for downstream automation.

        This is the main method for Auto1. It:
        1. Fetches deal from HubSpot
        2. Fetches associated contacts/companies/owner
        3. Maps to canonical DealData schema
        4. Validates required fields

        Args:
            deal_id: HubSpot deal ID

        Returns:
            DealValidationResult with is_valid and deal_data (if valid)
        """
        logger.info(f"Fetching deal {deal_id} from HubSpot")

        try:
            # 1. Fetch raw deal
            raw_deal = self.get_deal_raw(deal_id)
            properties = raw_deal.get("properties", {})
            associations = raw_deal.get("associations", {})

            logger.debug(f"Deal properties: {properties}")

            # 2. Fetch associated contact (primary)
            primary_contact = None
            contact_ids = self._extract_association_ids(associations, "contacts")
            if contact_ids:
                try:
                    raw_contact = self.get_contact(contact_ids[0])
                    contact_props = raw_contact.get("properties", {})
                    primary_contact = Contact(
                        id=contact_ids[0],
                        email=contact_props.get("email", ""),
                        first_name=contact_props.get("firstname", ""),
                        last_name=contact_props.get("lastname", ""),
                        phone=contact_props.get("phone"),
                    )
                except requests.RequestException as e:
                    logger.warning(f"Failed to fetch contact {contact_ids[0]}: {e}")

            # 3. Fetch associated company (for client name)
            client_name = ""
            company_ids = self._extract_association_ids(associations, "companies")
            if company_ids:
                try:
                    raw_company = self.get_company(company_ids[0])
                    company_props = raw_company.get("properties", {})
                    client_name = company_props.get("name", "")
                except requests.RequestException as e:
                    logger.warning(f"Failed to fetch company {company_ids[0]}: {e}")

            # Fallback: use deal name as client name if no company
            if not client_name:
                client_name = properties.get("dealname", "")

            # 4. Fetch owner
            deal_owner = None
            owner_id = properties.get("hubspot_owner_id")
            if owner_id:
                try:
                    raw_owner = self.get_owner(owner_id)
                    deal_owner = DealOwner(
                        id=owner_id,
                        email=raw_owner.get("email", ""),
                        name=f"{raw_owner.get('firstName', '')} {raw_owner.get('lastName', '')}".strip(),
                    )
                except requests.RequestException as e:
                    logger.warning(f"Failed to fetch owner {owner_id}: {e}")

            # 5. Parse close date
            close_date = None
            close_date_str = properties.get("closedate")
            if close_date_str:
                try:
                    # HubSpot returns ISO format: 2026-01-15T00:00:00.000Z
                    close_date = datetime.fromisoformat(
                        close_date_str.replace("Z", "+00:00")
                    )
                except (ValueError, TypeError):
                    pass

            # 6. Build DealData
            deal_data = DealData(
                deal_id=deal_id,
                deal_name=properties.get("dealname", ""),
                client_name=client_name,
                primary_contact=primary_contact,
                service_type=normalize_service_type(properties.get("dealtype", "")),
                deal_owner=deal_owner,
                deal_stage=normalize_deal_stage(properties.get("dealstage", "")),
                amount=self._parse_amount(properties.get("amount")),
                close_date=close_date,
                notes=properties.get("description"),
                raw_properties=properties,
            )

            # 7. Validate
            result = validate_deal_data(deal_data)

            if result.is_valid:
                logger.info(f"Deal {deal_id} fetched and validated successfully")
            else:
                logger.warning(f"Deal {deal_id} validation failed: {result.error_messages}")

            return result

        except requests.RequestException as e:
            logger.error(f"Failed to fetch deal {deal_id}: {e}")
            from src.crm.schemas import ValidationError
            return DealValidationResult(
                is_valid=False,
                errors=[ValidationError("api", f"Failed to fetch deal: {e}")],
            )

    def _extract_association_ids(self, associations: dict, association_type: str) -> list[str]:
        """Extract IDs from HubSpot associations structure."""
        if not associations:
            return []

        type_data = associations.get(association_type, {})
        results = type_data.get("results", [])
        return [r.get("id") for r in results if r.get("id")]

    def _parse_amount(self, amount_str: str) -> Optional[float]:
        """Parse deal amount from string."""
        if not amount_str:
            return None
        try:
            return float(amount_str)
        except (ValueError, TypeError):
            return None


# =============================================================================
# Factory function
# =============================================================================

def create_hubspot_client(access_token: str = None) -> HubSpotClient:
    """
    Create HubSpot client from config or explicit token.

    Args:
        access_token: Optional explicit token (uses config if not provided)

    Returns:
        Configured HubSpotClient instance
    """
    from src.config import HUBSPOT_ACCESS_TOKEN

    token = access_token or HUBSPOT_ACCESS_TOKEN
    if not token:
        raise ValueError(
            "HUBSPOT_ACCESS_TOKEN not configured. "
            "Set it in .env or pass explicitly."
        )

    return HubSpotClient(access_token=token)
