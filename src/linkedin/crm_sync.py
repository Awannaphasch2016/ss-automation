"""
CRM Sync with Deduplication

Per spec Section 6 (CRM Sync):
- Deduplicate via linkedin_url + company
- Primary: HubSpot CRM
- Fallback: Google Sheets
- Create/Update contacts and companies
- Link conversations to contact records

Per spec Section 10.4 (Data Quality):
- Validate before sync
- Handle sync failures gracefully
- Audit all CRM operations
"""

import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field

from .schemas import Lead, LeadStatus
from .events import EventEmitter, CRMUpsertCompletedEvent

logger = logging.getLogger(__name__)


class CRMSyncResult(BaseModel):
    """Result of CRM sync operation."""
    success: bool
    provider: str  # "hubspot" or "sheets"
    contact_id: Optional[str] = None
    company_id: Optional[str] = None
    created: bool = False
    updated: bool = False
    error_message: Optional[str] = None
    deduplication_key: str = Field(..., description="Key used for deduplication")


class CRMSyncConfig(BaseModel):
    """CRM sync configuration."""
    enabled: bool = True
    provider: str = "hubspot"  # "hubspot" or "sheets"
    hubspot_portal_id: Optional[str] = None
    fallback_to_sheets: bool = True
    sheets_spreadsheet_id: Optional[str] = None


class CRMSyncer:
    """
    Syncs leads to CRM with deduplication.

    Primary: HubSpot CRM
    Fallback: Google Sheets

    Deduplication:
    - Key: linkedin_url + company
    - Search existing contacts before create
    - Update if exists, create if new
    """

    def __init__(
        self,
        config: CRMSyncConfig,
        event_emitter: Optional[EventEmitter] = None
    ):
        """
        Initialize CRM syncer.

        Args:
            config: CRM sync configuration
            event_emitter: Event emitter for CRM_UPSERT_COMPLETED events
        """
        self.config = config
        self.event_emitter = event_emitter

        # Initialize HubSpot client if configured
        self.hubspot_client = None
        if config.provider == "hubspot" and config.hubspot_portal_id:
            try:
                from ..crm.hubspot_client import HubSpotClient
                self.hubspot_client = HubSpotClient()
                logger.info("HubSpot client initialized")
            except Exception as e:
                logger.warning(f"HubSpot client initialization failed: {e}")
                if not config.fallback_to_sheets:
                    raise

        # Initialize Google Sheets client if fallback enabled
        self.sheets_client = None
        if config.fallback_to_sheets and config.sheets_spreadsheet_id:
            try:
                from ..google_sheets.client import GoogleSheetsClient
                self.sheets_client = GoogleSheetsClient()
                logger.info("Google Sheets client initialized for CRM fallback")
            except Exception as e:
                logger.warning(f"Google Sheets client initialization failed: {e}")

    def sync_lead(
        self,
        lead: Lead,
        thread_id: str,
        conversation_summary: Optional[str] = None
    ) -> CRMSyncResult:
        """
        Sync lead to CRM with deduplication.

        Deduplication strategy:
        1. Generate dedup key: linkedin_url + company
        2. Search for existing contact
        3. Update if exists, create if new
        4. Link conversation to contact

        Args:
            lead: Lead to sync
            thread_id: Thread ID for linking
            conversation_summary: Optional summary to attach

        Returns:
            CRMSyncResult
        """
        if not self.config.enabled:
            logger.info("CRM sync disabled in config")
            return CRMSyncResult(
                success=True,
                provider="none",
                deduplication_key="sync_disabled"
            )

        # Generate deduplication key
        dedup_key = self._generate_dedup_key(lead)

        try:
            # Try HubSpot first
            if self.hubspot_client:
                result = self._sync_to_hubspot(lead, dedup_key, thread_id, conversation_summary)
                if result.success:
                    self._emit_sync_event(result, lead, thread_id)
                    return result
                else:
                    logger.warning(f"HubSpot sync failed: {result.error_message}")

            # Fallback to Google Sheets
            if self.config.fallback_to_sheets and self.sheets_client:
                logger.info("Falling back to Google Sheets for CRM sync")
                result = self._sync_to_sheets(lead, dedup_key, thread_id, conversation_summary)
                self._emit_sync_event(result, lead, thread_id)
                return result

            # No CRM available
            logger.error("No CRM provider available for sync")
            return CRMSyncResult(
                success=False,
                provider="none",
                error_message="No CRM provider available",
                deduplication_key=dedup_key
            )

        except Exception as e:
            logger.error(f"CRM sync failed: {e}", exc_info=True)
            return CRMSyncResult(
                success=False,
                provider="error",
                error_message=str(e),
                deduplication_key=dedup_key
            )

    def _generate_dedup_key(self, lead: Lead) -> str:
        """
        Generate deduplication key from lead data.

        Key format: linkedin_url|company

        Args:
            lead: Lead to generate key for

        Returns:
            Deduplication key string
        """
        linkedin_url = lead.linkedin_url or "no_linkedin"
        company = (lead.company or "no_company").lower().strip()
        return f"{linkedin_url}|{company}"

    def _sync_to_hubspot(
        self,
        lead: Lead,
        dedup_key: str,
        thread_id: str,
        conversation_summary: Optional[str]
    ) -> CRMSyncResult:
        """
        Sync lead to HubSpot CRM.

        Steps:
        1. Search for existing contact by linkedin_url
        2. If found, update; if not, create
        3. Create/update company if provided
        4. Associate contact with company
        5. Add note with conversation summary

        Args:
            lead: Lead to sync
            dedup_key: Deduplication key
            thread_id: Thread ID
            conversation_summary: Optional conversation summary

        Returns:
            CRMSyncResult
        """
        try:
            # Build contact properties
            contact_props = {
                "firstname": lead.name.split()[0] if lead.name else "Unknown",
                "lastname": " ".join(lead.name.split()[1:]) if lead.name and len(lead.name.split()) > 1 else "",
                "linkedin": lead.linkedin_url,
                "jobtitle": lead.job_title or "",
                "company": lead.company or "",
                "lead_status": lead.status.value,
                "lead_classification": lead.status.value,
                "pain_points": ", ".join(lead.pain_points) if lead.pain_points else "",
                "interest_level": lead.interest_level or "",
                "hs_lead_status": self._map_lead_status_to_hubspot(lead.status)
            }

            # Search for existing contact by LinkedIn URL
            existing_contact = None
            if lead.linkedin_url:
                try:
                    # HubSpot API search by property
                    search_result = self.hubspot_client.search_contacts(
                        property_name="linkedin",
                        property_value=lead.linkedin_url
                    )
                    if search_result:
                        existing_contact = search_result[0]
                        logger.info(f"Found existing contact: {existing_contact['id']}")
                except Exception as e:
                    logger.warning(f"Contact search failed: {e}")

            # Create or update contact
            if existing_contact:
                contact_id = existing_contact["id"]
                self.hubspot_client.update_contact(contact_id, contact_props)
                logger.info(f"Updated HubSpot contact: {contact_id}")
                created = False
                updated = True
            else:
                contact_id = self.hubspot_client.create_contact(contact_props)
                logger.info(f"Created HubSpot contact: {contact_id}")
                created = True
                updated = False

            # Create/update company if provided
            company_id = None
            if lead.company:
                company_id = self._sync_company_to_hubspot(lead.company, existing_contact)
                if company_id and contact_id:
                    # Associate contact with company
                    self.hubspot_client.associate_contact_to_company(contact_id, company_id)

            # Add note with conversation summary
            if conversation_summary:
                note_body = f"LinkedIn Thread: {thread_id}\n\n{conversation_summary}"
                self.hubspot_client.create_note(contact_id, note_body)

            return CRMSyncResult(
                success=True,
                provider="hubspot",
                contact_id=str(contact_id),
                company_id=str(company_id) if company_id else None,
                created=created,
                updated=updated,
                deduplication_key=dedup_key
            )

        except Exception as e:
            logger.error(f"HubSpot sync failed: {e}", exc_info=True)
            return CRMSyncResult(
                success=False,
                provider="hubspot",
                error_message=str(e),
                deduplication_key=dedup_key
            )

    def _sync_company_to_hubspot(self, company_name: str, existing_contact: Optional[Dict]) -> Optional[str]:
        """
        Sync company to HubSpot.

        Args:
            company_name: Company name
            existing_contact: Existing contact data (may have company association)

        Returns:
            Company ID if successful
        """
        try:
            # Search for existing company
            search_result = self.hubspot_client.search_companies(
                property_name="name",
                property_value=company_name
            )

            if search_result:
                company_id = search_result[0]["id"]
                logger.info(f"Found existing company: {company_id}")
                return company_id
            else:
                # Create new company
                company_props = {"name": company_name}
                company_id = self.hubspot_client.create_company(company_props)
                logger.info(f"Created HubSpot company: {company_id}")
                return company_id

        except Exception as e:
            logger.warning(f"Company sync failed: {e}")
            return None

    def _sync_to_sheets(
        self,
        lead: Lead,
        dedup_key: str,
        thread_id: str,
        conversation_summary: Optional[str]
    ) -> CRMSyncResult:
        """
        Sync lead to Google Sheets (fallback).

        Sheet structure:
        - Sheet name: "LinkedIn Leads"
        - Columns: Name, Company, Title, LinkedIn URL, Status, Pain Points,
                   Interest, Thread ID, Last Updated, Dedup Key

        Args:
            lead: Lead to sync
            dedup_key: Deduplication key
            thread_id: Thread ID
            conversation_summary: Optional conversation summary

        Returns:
            CRMSyncResult
        """
        try:
            sheet_name = "LinkedIn Leads"

            # Prepare row data
            row_data = [
                lead.name or "",
                lead.company or "",
                lead.job_title or "",
                lead.linkedin_url or "",
                lead.status.value,
                ", ".join(lead.pain_points) if lead.pain_points else "",
                lead.interest_level or "",
                thread_id,
                datetime.utcnow().isoformat(),
                dedup_key,
                conversation_summary or ""
            ]

            # Check if lead exists by dedup_key (column J)
            existing_rows = self.sheets_client.find_rows(
                spreadsheet_id=self.config.sheets_spreadsheet_id,
                sheet_name=sheet_name,
                search_column=10,  # Column J (dedup_key)
                search_value=dedup_key
            )

            if existing_rows:
                # Update existing row
                row_number = existing_rows[0]
                self.sheets_client.update_row(
                    spreadsheet_id=self.config.sheets_spreadsheet_id,
                    sheet_name=sheet_name,
                    row_number=row_number,
                    values=row_data
                )
                logger.info(f"Updated Google Sheets row {row_number}")
                created = False
                updated = True
            else:
                # Append new row
                self.sheets_client.append_row(
                    spreadsheet_id=self.config.sheets_spreadsheet_id,
                    sheet_name=sheet_name,
                    values=row_data
                )
                logger.info("Appended new row to Google Sheets")
                created = True
                updated = False

            return CRMSyncResult(
                success=True,
                provider="sheets",
                contact_id=dedup_key,
                created=created,
                updated=updated,
                deduplication_key=dedup_key
            )

        except Exception as e:
            logger.error(f"Google Sheets sync failed: {e}", exc_info=True)
            return CRMSyncResult(
                success=False,
                provider="sheets",
                error_message=str(e),
                deduplication_key=dedup_key
            )

    def _map_lead_status_to_hubspot(self, status: LeadStatus) -> str:
        """
        Map internal lead status to HubSpot lead status.

        Args:
            status: Internal lead status

        Returns:
            HubSpot lead status value
        """
        mapping = {
            LeadStatus.HOT: "QUALIFIED",
            LeadStatus.WARM: "IN_PROGRESS",
            LeadStatus.COLD: "UNQUALIFIED",
            LeadStatus.INFO_SEEKER: "OPEN",
            LeadStatus.COMPETITOR: "UNQUALIFIED"
        }
        return mapping.get(status, "OPEN")

    def _emit_sync_event(self, result: CRMSyncResult, lead: Lead, thread_id: str):
        """
        Emit CRM_UPSERT_COMPLETED event.

        Args:
            result: Sync result
            lead: Lead that was synced
            thread_id: Thread ID
        """
        if not self.event_emitter:
            return

        event = CRMUpsertCompletedEvent(
            crm_provider=result.provider,
            contact_id=result.contact_id or "",
            company_id=result.company_id,
            lead_status=lead.status.value,
            created=result.created,
            updated=result.updated,
            thread_id=thread_id,
            metadata={
                "deduplication_key": result.deduplication_key,
                "lead_name": lead.name,
                "company": lead.company
            }
        )

        self.event_emitter.emit(event)
        logger.info(f"Emitted CRM_UPSERT_COMPLETED event for {result.provider}")
