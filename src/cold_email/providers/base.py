"""
Cold Email Provider - Abstract Base Class

All ESP integrations implement this interface.
Campaigns are created in DRAFT state by default (same pattern as Meta Ads PAUSED).
"""

from abc import ABC, abstractmethod

from src.cold_email.schemas import (
    CampaignCreateResult,
    CampaignStatusResult,
    EmailStep,
    LeadInput,
    LeadUploadResult,
)


class ColdEmailProvider(ABC):
    """Abstract base for cold email ESP integrations."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider credentials are available."""
        ...

    @abstractmethod
    def create_campaign(
        self,
        name: str,
        sequences: list[EmailStep],
        email_account_ids: list[str],
        schedule: dict | None = None,
    ) -> CampaignCreateResult:
        """
        Create a campaign in DRAFT state with email sequences.

        Args:
            name: Campaign name
            sequences: Email steps with subjects/bodies
            email_account_ids: Sending account IDs (empty = all)
            schedule: Optional schedule config (days, hours)

        Returns:
            CampaignCreateResult with campaign_id
        """
        ...

    @abstractmethod
    def add_leads_to_campaign(
        self,
        campaign_id: str,
        leads: list[LeadInput],
    ) -> LeadUploadResult:
        """
        Upload leads to an existing campaign.

        Args:
            campaign_id: ESP campaign ID
            leads: Leads to upload (batched internally)

        Returns:
            LeadUploadResult with counts
        """
        ...

    @abstractmethod
    def launch_campaign(self, campaign_id: str) -> CampaignCreateResult:
        """Activate a draft campaign."""
        ...

    @abstractmethod
    def pause_campaign(self, campaign_id: str) -> CampaignCreateResult:
        """Pause an active campaign."""
        ...

    @abstractmethod
    def get_campaign_status(self, campaign_id: str) -> CampaignStatusResult:
        """Get campaign status and analytics."""
        ...

    @abstractmethod
    def list_email_accounts(self) -> list[dict]:
        """List connected sending email accounts."""
        ...
