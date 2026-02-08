"""
Instantly.ai Cold Email Provider (API V2)

Implements ColdEmailProvider using Instantly.ai's REST API.
Auth: Bearer token via INSTANTLY_API_KEY from Doppler.

API docs: https://developer.instantly.ai/

Flow:
    POST /campaigns        → create campaign shell
    PATCH /campaigns/{id}  → attach sequences + schedule
    POST /leads            → upload leads (batched in 100s)
    POST /campaigns/{id}/activate → launch
"""

import logging
from dataclasses import dataclass
from typing import Optional

import requests

from src.cold_email.providers.base import ColdEmailProvider
from src.cold_email.schemas import (
    CampaignCreateResult,
    CampaignStatusResult,
    EmailStep,
    LeadInput,
    LeadUploadResult,
)
from src.config import INSTANTLY_API_KEY, INSTANTLY_API_URL

logger = logging.getLogger(__name__)

# Default batch size for lead uploads
LEAD_BATCH_SIZE = 100


@dataclass
class InstantlyConfig:
    """Instantly.ai API configuration from Doppler."""
    api_key: str
    base_url: str

    @classmethod
    def from_env(cls) -> Optional["InstantlyConfig"]:
        """Load config from environment (Doppler-injected)."""
        if not INSTANTLY_API_KEY:
            return None
        return cls(api_key=INSTANTLY_API_KEY, base_url=INSTANTLY_API_URL)


class InstantlyClient(ColdEmailProvider):
    """
    Instantly.ai API V2 client.

    Creates campaigns in draft state, uploads leads in batches,
    and activates on demand.
    """

    def __init__(self, config: Optional[InstantlyConfig] = None):
        self.config = config or InstantlyConfig.from_env()

    def is_configured(self) -> bool:
        return self.config is not None

    @property
    def _headers(self) -> dict:
        if not self.config:
            raise ValueError(
                "Instantly.ai not configured. "
                "Set INSTANTLY_API_KEY in Doppler."
            )
        return {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

    def _url(self, path: str) -> str:
        return f"{self.config.base_url}{path}"

    def _request(
        self, method: str, path: str, json: dict | None = None, params: dict | None = None
    ) -> dict:
        """Make an authenticated API request with error handling."""
        resp = requests.request(
            method,
            self._url(path),
            headers=self._headers,
            json=json,
            params=params,
            timeout=30,
        )

        if not resp.ok:
            logger.error(
                "Instantly API error: %s %s → %d: %s",
                method, path, resp.status_code, resp.text[:500],
            )
            resp.raise_for_status()

        if resp.status_code == 204 or not resp.text:
            return {}
        return resp.json()

    # -----------------------------------------------------------------
    # ColdEmailProvider implementation
    # -----------------------------------------------------------------

    def create_campaign(
        self,
        name: str,
        sequences: list[EmailStep],
        email_account_ids: list[str],
        schedule: dict | None = None,
    ) -> CampaignCreateResult:
        """Create campaign → attach sequences → attach accounts."""
        logger.info("Creating Instantly campaign: %s", name)

        # 1. Create campaign shell
        create_body: dict = {"name": name}
        data = self._request("POST", "/campaigns", json=create_body)
        campaign_id = data.get("id", "")
        if not campaign_id:
            return CampaignCreateResult(
                success=False, provider="instantly",
                message=f"No campaign ID returned: {data}",
            )
        logger.info("Created campaign shell: %s", campaign_id)

        # 2. Build sequences payload for PATCH
        # Instantly V2 sequences format: list of list of steps
        # Each outer list is a sequence variant; we use one sequence.
        instantly_steps = []
        for step in sequences:
            step_payload: dict = {
                "subject": step.subject,
                "body": step.body,
            }
            if step.delay_days > 0:
                step_payload["delay"] = step.delay_days
            # A/B variants for step 1
            if step.variant_subjects:
                step_payload["variant_subjects"] = step.variant_subjects
            instantly_steps.append(step_payload)

        patch_body: dict = {
            "sequences": [instantly_steps],
        }

        # Attach sending accounts
        if email_account_ids:
            patch_body["email_accounts"] = email_account_ids

        # Schedule (days, hours)
        if schedule:
            sched: dict = {}
            if "days" in schedule:
                sched["days"] = schedule["days"]
            if "start_hour" in schedule:
                sched["start_hour"] = schedule["start_hour"]
            if "end_hour" in schedule:
                sched["end_hour"] = schedule["end_hour"]
            if sched:
                patch_body["schedule"] = sched

        self._request("PATCH", f"/campaigns/{campaign_id}", json=patch_body)
        logger.info("Attached %d sequence steps to campaign %s", len(instantly_steps), campaign_id)

        return CampaignCreateResult(
            success=True,
            campaign_id=campaign_id,
            provider="instantly",
            status="draft",
            message=f"Campaign created with {len(instantly_steps)} steps",
            provider_url=f"https://app.instantly.ai/app/campaign/{campaign_id}",
        )

    def add_leads_to_campaign(
        self,
        campaign_id: str,
        leads: list[LeadInput],
    ) -> LeadUploadResult:
        """Upload leads in batches of LEAD_BATCH_SIZE."""
        logger.info("Uploading %d leads to campaign %s", len(leads), campaign_id)

        total_uploaded = 0
        total_failed = 0
        errors: list[str] = []

        for i in range(0, len(leads), LEAD_BATCH_SIZE):
            batch = leads[i : i + LEAD_BATCH_SIZE]
            batch_num = (i // LEAD_BATCH_SIZE) + 1
            logger.info("Uploading batch %d (%d leads)", batch_num, len(batch))

            leads_payload = []
            for lead in batch:
                lead_data: dict = {
                    "email": lead.email,
                    "campaign": campaign_id,
                }
                if lead.first_name:
                    lead_data["first_name"] = lead.first_name
                if lead.last_name:
                    lead_data["last_name"] = lead.last_name
                if lead.company:
                    lead_data["company_name"] = lead.company
                if lead.title:
                    lead_data["title"] = lead.title
                # Custom variables as top-level keys
                for key, val in lead.custom_variables.items():
                    lead_data[key] = val
                leads_payload.append(lead_data)

            try:
                self._request("POST", "/leads", json=leads_payload)
                total_uploaded += len(batch)
            except requests.HTTPError as exc:
                err_msg = f"Batch {batch_num} failed: {exc}"
                logger.error(err_msg)
                errors.append(err_msg)
                total_failed += len(batch)

        logger.info(
            "Lead upload complete: %d uploaded, %d failed",
            total_uploaded, total_failed,
        )

        return LeadUploadResult(
            success=total_failed == 0,
            campaign_id=campaign_id,
            total_leads=len(leads),
            uploaded=total_uploaded,
            failed=total_failed,
            errors=errors,
        )

    def launch_campaign(self, campaign_id: str) -> CampaignCreateResult:
        """Activate a draft campaign."""
        logger.info("Launching campaign: %s", campaign_id)
        self._request("POST", f"/campaigns/{campaign_id}/activate")
        return CampaignCreateResult(
            success=True,
            campaign_id=campaign_id,
            provider="instantly",
            status="active",
            message="Campaign launched",
        )

    def pause_campaign(self, campaign_id: str) -> CampaignCreateResult:
        """Pause an active campaign."""
        logger.info("Pausing campaign: %s", campaign_id)
        self._request("POST", f"/campaigns/{campaign_id}/pause")
        return CampaignCreateResult(
            success=True,
            campaign_id=campaign_id,
            provider="instantly",
            status="paused",
            message="Campaign paused",
        )

    def get_campaign_status(self, campaign_id: str) -> CampaignStatusResult:
        """Get campaign status and analytics summary."""
        logger.info("Getting status for campaign: %s", campaign_id)
        data = self._request("GET", f"/campaigns/{campaign_id}")
        analytics = data.get("analytics", {})

        return CampaignStatusResult(
            success=True,
            campaign_id=campaign_id,
            status=data.get("status", "unknown"),
            leads_count=analytics.get("leads_count", 0),
            emails_sent=analytics.get("emails_sent", 0),
            opens=analytics.get("opens", 0),
            replies=analytics.get("replies", 0),
            bounces=analytics.get("bounces", 0),
            raw=data,
        )

    def list_email_accounts(self) -> list[dict]:
        """List all connected sending email accounts."""
        logger.info("Listing email accounts")
        data = self._request("GET", "/email-accounts", params={"limit": 100})
        # V2 may return list directly or under a key
        if isinstance(data, list):
            return data
        return data.get("items", data.get("email_accounts", []))
