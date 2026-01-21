"""
CRM Data Schemas

Defines data models for deal data fetched from CRM systems.
These schemas are CRM-agnostic - they represent the canonical format
used by downstream automations.

Reference: task-20260117-001 (Auto1: Fetch and validate deal data from CRM)
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ServiceType(str, Enum):
    """
    Canonical service types for internal routing.

    Maps from CRM deal types to internal automation configuration.
    Used by task-20260117-002 (Normalize service type to internal config).
    """
    WEB_B2B = "WEB_B2B"              # B2B website/landing page
    LEADGEN_FUNNEL = "LEADGEN_FUNNEL"  # Lead generation funnel
    RECRUITING = "RECRUITING"          # Recruiting/HR service
    ECOMMERCE = "ECOMMERCE"            # E-commerce setup
    BRANDING = "BRANDING"              # Branding package
    CONSULTING = "CONSULTING"          # Consulting engagement
    NEW_BUSINESS = "NEW_BUSINESS"      # New business acquisition
    UNKNOWN = "UNKNOWN"                # Unmapped - requires manual review


class DealStage(str, Enum):
    """Deal stages we care about for automation triggers."""
    WON = "WON"
    LOST = "LOST"
    IN_PROGRESS = "IN_PROGRESS"
    UNKNOWN = "UNKNOWN"


@dataclass
class Contact:
    """Primary contact for a deal."""
    id: str
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class DealOwner:
    """Internal team member assigned to the deal."""
    id: str
    email: str
    name: str


@dataclass
class DealData:
    """
    Canonical deal data structure for downstream automations.

    This is the output of Auto1 - all downstream automations depend on this schema.

    Required fields (automation will fail without):
    - deal_id: Unique identifier from CRM
    - deal_name: Human-readable deal name
    - client_name: Company/client name
    - primary_contact: Contact with email (for onboarding email)
    - service_type: Determines templates and workflows
    - deal_owner: Internal owner for task assignment

    Optional fields (may be missing, automations should handle gracefully):
    - amount: Deal value
    - close_date: When deal was closed
    - language: Client's preferred language
    - region: Geographic region for localization
    - notes: Additional context from CRM
    """
    # Required fields
    deal_id: str
    deal_name: str
    client_name: str
    primary_contact: Contact
    service_type: ServiceType
    deal_owner: DealOwner
    deal_stage: DealStage = DealStage.WON

    # Optional fields
    amount: Optional[float] = None
    currency: str = "USD"
    close_date: Optional[datetime] = None
    language: str = "en"
    region: str = "US"
    notes: Optional[str] = None

    # CRM metadata
    crm_source: str = "hubspot"
    raw_properties: dict = field(default_factory=dict)
    fetched_at: datetime = field(default_factory=datetime.utcnow)


# =============================================================================
# Validation
# =============================================================================

REQUIRED_FIELDS = [
    "deal_id",
    "deal_name",
    "client_name",
    "primary_contact",
    "service_type",
    "deal_owner",
]

REQUIRED_CONTACT_FIELDS = ["email", "first_name"]
REQUIRED_OWNER_FIELDS = ["email", "name"]


@dataclass
class ValidationError:
    """A single validation error."""
    field: str
    message: str
    severity: str = "error"  # "error" or "warning"

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.field}: {self.message}"


@dataclass
class DealValidationResult:
    """
    Result of deal data validation.

    If is_valid is False, the automation should:
    1. Create a "Fix Deal Data" task in PM tool
    2. Notify deal owner
    3. Stop automation (do not proceed to downstream)
    """
    is_valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)
    deal_data: Optional[DealData] = None

    @property
    def error_messages(self) -> list[str]:
        return [str(e) for e in self.errors]

    @property
    def warning_messages(self) -> list[str]:
        return [str(w) for w in self.warnings]

    def __str__(self) -> str:
        if self.is_valid:
            warnings = f" ({len(self.warnings)} warnings)" if self.warnings else ""
            return f"Valid{warnings}"
        return f"Invalid: {len(self.errors)} errors"


def validate_deal_data(deal: DealData) -> DealValidationResult:
    """
    Validate deal data for downstream automation.

    Checks:
    1. All required fields are present and non-empty
    2. Contact has valid email
    3. Service type is not UNKNOWN (requires manual mapping)
    4. Owner is assigned

    Returns:
        DealValidationResult with is_valid=True if all required fields present
    """
    errors = []
    warnings = []

    # Check deal_id
    if not deal.deal_id:
        errors.append(ValidationError("deal_id", "Deal ID is required"))

    # Check deal_name
    if not deal.deal_name:
        errors.append(ValidationError("deal_name", "Deal name is required"))

    # Check client_name
    if not deal.client_name:
        errors.append(ValidationError("client_name", "Client name is required"))

    # Check primary_contact
    if not deal.primary_contact:
        errors.append(ValidationError("primary_contact", "Primary contact is required"))
    else:
        if not deal.primary_contact.email:
            errors.append(ValidationError(
                "primary_contact.email",
                "Contact email is required for onboarding"
            ))
        if not deal.primary_contact.first_name:
            warnings.append(ValidationError(
                "primary_contact.first_name",
                "Contact first name is missing",
                severity="warning"
            ))

    # Check service_type
    if deal.service_type == ServiceType.UNKNOWN:
        errors.append(ValidationError(
            "service_type",
            "Service type could not be mapped - requires manual classification"
        ))

    # Check deal_owner
    if not deal.deal_owner:
        errors.append(ValidationError("deal_owner", "Deal owner is required"))
    else:
        if not deal.deal_owner.email:
            errors.append(ValidationError(
                "deal_owner.email",
                "Owner email is required for notifications"
            ))

    # Optional field warnings
    if not deal.amount:
        warnings.append(ValidationError(
            "amount",
            "Deal amount is missing",
            severity="warning"
        ))

    if not deal.close_date:
        warnings.append(ValidationError(
            "close_date",
            "Close date is missing",
            severity="warning"
        ))

    is_valid = len(errors) == 0

    return DealValidationResult(
        is_valid=is_valid,
        errors=errors,
        warnings=warnings,
        deal_data=deal if is_valid else None,
    )
