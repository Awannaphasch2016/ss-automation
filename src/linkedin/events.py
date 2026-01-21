"""
LinkedIn Inbox Automation - Event System

Per spec Section 4 (Events Canonical):
8 canonical events for n8n orchestration.

Per spec Section 8 (Migration to n8n):
- Events forwarded to n8n webhooks
- n8n handles orchestration, retries, alerts
- Core logic remains backend-driven
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# Event Types (Canonical)
# ═══════════════════════════════════════════════════════════════════════════


class EventType(str, Enum):
    """
    8 canonical events per spec Section 4.
    """
    # Module A: Inbox & AI Drafting
    LINKEDIN_INBOUND_MESSAGE_RECEIVED = "linkedin.inbound_message.received"
    LINKEDIN_THREAD_UPDATED = "linkedin.thread.updated"
    AI_DRAFT_READY = "ai.draft.ready"

    # Module B: Lead Routing & CRM
    LEAD_CLASSIFIED = "lead.classified"
    LEAD_ENRICHED = "lead.enriched"
    CRM_UPSERT_COMPLETED = "crm.upsert.completed"

    # Module C: Voice → Tasks
    VOICE_COMMAND_RECEIVED = "voice.command.received"
    TASK_CREATED = "task.created"


# ═══════════════════════════════════════════════════════════════════════════
# Base Event Model
# ═══════════════════════════════════════════════════════════════════════════


class BaseEvent(BaseModel):
    """
    Base event structure for all canonical events.
    """
    event_id: str = Field(..., description="Unique event ID")
    event_type: EventType = Field(..., description="Event type")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")

    # Source tracking
    client_id: str = Field(..., description="Client this event belongs to")
    source: str = Field(default="linkedin-automation", description="Event source system")

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "event_id": "evt_abc123",
                "event_type": "linkedin.inbound_message.received",
                "timestamp": "2026-01-19T10:30:00Z",
                "client_id": "client_acme",
                "source": "linkedin-automation"
            }
        }


# ═══════════════════════════════════════════════════════════════════════════
# Module A Events
# ═══════════════════════════════════════════════════════════════════════════


class LinkedInInboundMessageReceivedEvent(BaseEvent):
    """
    Event: LINKEDIN_INBOUND_MESSAGE_RECEIVED

    Triggered when: New message received from LinkedIn lead via Unipile.
    Next action: Classify intent, generate drafts.
    """
    event_type: Literal[EventType.LINKEDIN_INBOUND_MESSAGE_RECEIVED] = EventType.LINKEDIN_INBOUND_MESSAGE_RECEIVED

    # Event-specific data
    thread_id: str = Field(..., description="Thread ID")
    message_id: str = Field(..., description="Message ID")
    unipile_account_id: str = Field(..., description="Unipile account")

    lead_linkedin_url: str = Field(..., description="Lead LinkedIn URL")
    lead_name: Optional[str] = Field(None, description="Lead name")
    message_content: str = Field(..., description="Message content")


class LinkedInThreadUpdatedEvent(BaseEvent):
    """
    Event: LINKEDIN_THREAD_UPDATED

    Triggered when: Thread state changes (intent classified, status updated).
    Next action: Update CRM, trigger lead classification.
    """
    event_type: Literal[EventType.LINKEDIN_THREAD_UPDATED] = EventType.LINKEDIN_THREAD_UPDATED

    # Event-specific data
    thread_id: str = Field(..., description="Thread ID")
    update_type: str = Field(..., description="What was updated (intent, status, etc.)")
    previous_value: Optional[str] = Field(None, description="Previous value")
    new_value: str = Field(..., description="New value")


class AIDraftReadyEvent(BaseEvent):
    """
    Event: AI_DRAFT_READY

    Triggered when: AI generates reply drafts for review.
    Next action: Send to review UI (Slack/web), await human approval.
    """
    event_type: Literal[EventType.AI_DRAFT_READY] = EventType.AI_DRAFT_READY

    # Event-specific data
    thread_id: str = Field(..., description="Thread ID")
    message_id: str = Field(..., description="Inbound message ID")
    draft_ids: List[str] = Field(..., description="Generated draft IDs (3-5 variants)")
    intent_responded_to: str = Field(..., description="Intent being addressed")
    highest_confidence: float = Field(..., description="Highest confidence score among drafts")
    requires_human_review: bool = Field(default=True, description="Whether human review required")


# ═══════════════════════════════════════════════════════════════════════════
# Module B Events
# ═══════════════════════════════════════════════════════════════════════════


class LeadClassifiedEvent(BaseEvent):
    """
    Event: LEAD_CLASSIFIED

    Triggered when: Lead status classified (Hot/Warm/Cold/etc.).
    Next action: Route to appropriate CRM pipeline, trigger enrichment.
    """
    event_type: Literal[EventType.LEAD_CLASSIFIED] = EventType.LEAD_CLASSIFIED

    # Event-specific data
    lead_id: str = Field(..., description="Lead ID")
    thread_id: str = Field(..., description="Thread ID")
    linkedin_url: str = Field(..., description="LinkedIn profile URL")

    classification: str = Field(..., description="Lead status (hot/warm/cold/info_seeker/competitor)")
    confidence: float = Field(..., description="Classification confidence")
    pain_points: List[str] = Field(default_factory=list, description="Identified pain points")


class LeadEnrichedEvent(BaseEvent):
    """
    Event: LEAD_ENRICHED

    Triggered when: Lead data enriched with company/social data.
    Next action: Update CRM with enriched data.
    """
    event_type: Literal[EventType.LEAD_ENRICHED] = EventType.LEAD_ENRICHED

    # Event-specific data
    lead_id: str = Field(..., description="Lead ID")
    enrichment_fields: List[str] = Field(..., description="Fields enriched")
    enrichment_source: str = Field(..., description="Enrichment source (Clearbit, Hunter, etc.)")


class CRMUpsertCompletedEvent(BaseEvent):
    """
    Event: CRM_UPSERT_COMPLETED

    Triggered when: Lead upserted to CRM (created or updated).
    Next action: None (terminal event for Module B).
    """
    event_type: Literal[EventType.CRM_UPSERT_COMPLETED] = EventType.CRM_UPSERT_COMPLETED

    # Event-specific data
    lead_id: str = Field(..., description="Lead ID")
    crm_id: str = Field(..., description="CRM record ID (HubSpot contact ID)")
    crm_system: str = Field(default="hubspot", description="CRM system (hubspot/sheets)")
    action: str = Field(..., description="created or updated")


# ═══════════════════════════════════════════════════════════════════════════
# Module C Events
# ═══════════════════════════════════════════════════════════════════════════


class VoiceCommandReceivedEvent(BaseEvent):
    """
    Event: VOICE_COMMAND_RECEIVED

    Triggered when: WhatsApp voice note received.
    Next action: Transcribe, parse intent, create task.
    """
    event_type: Literal[EventType.VOICE_COMMAND_RECEIVED] = EventType.VOICE_COMMAND_RECEIVED

    # Event-specific data
    voice_note_id: str = Field(..., description="Voice note ID")
    audio_url: str = Field(..., description="Audio file URL")
    whatsapp_sender: str = Field(..., description="WhatsApp sender ID")


class TaskCreatedEvent(BaseEvent):
    """
    Event: TASK_CREATED

    Triggered when: Task created from voice command.
    Next action: Send Slack summary, confirm to user.
    """
    event_type: Literal[EventType.TASK_CREATED] = EventType.TASK_CREATED

    # Event-specific data
    task_id: str = Field(..., description="ClickUp task ID")
    task_title: str = Field(..., description="Task title")
    assignee: Optional[str] = Field(None, description="Assigned user")
    voice_note_id: str = Field(..., description="Source voice note ID")


# ═══════════════════════════════════════════════════════════════════════════
# Event Emitter
# ═══════════════════════════════════════════════════════════════════════════


class EventEmitter:
    """
    Event emitter for n8n webhook integration.

    Per spec Section 8:
    - Events forwarded to n8n webhooks
    - n8n handles orchestration, retries, alerts
    """

    def __init__(self, n8n_webhook_url: Optional[str] = None):
        """
        Initialize event emitter.

        Args:
            n8n_webhook_url: n8n webhook URL (optional for MVP - logs only)
        """
        self.n8n_webhook_url = n8n_webhook_url
        self.emit_to_webhook = bool(n8n_webhook_url)

    def emit(self, event: BaseEvent) -> None:
        """
        Emit event to n8n webhook (or log if webhook not configured).

        Args:
            event: Event to emit
        """
        event_dict = event.model_dump(mode='json')

        logger.info(
            f"Event emitted: {event.event_type.value}",
            extra={
                "event_id": event.event_id,
                "event_type": event.event_type.value,
                "client_id": event.client_id,
                "event_data": event_dict
            }
        )

        if self.emit_to_webhook:
            self._send_to_webhook(event_dict)
        else:
            logger.debug(
                f"n8n webhook not configured - event logged only",
                extra={"event": event_dict}
            )

    def _send_to_webhook(self, event_dict: Dict[str, Any]) -> None:
        """
        Send event to n8n webhook.

        Args:
            event_dict: Event data as dict
        """
        # TODO: Implement HTTP POST to n8n webhook
        # For MVP: just log
        logger.info(
            f"Would send to n8n webhook: {self.n8n_webhook_url}",
            extra={"event": event_dict}
        )


# ═══════════════════════════════════════════════════════════════════════════
# Convenience Functions
# ═══════════════════════════════════════════════════════════════════════════


def emit_inbound_message(
    emitter: EventEmitter,
    event_id: str,
    client_id: str,
    thread_id: str,
    message_id: str,
    unipile_account_id: str,
    lead_linkedin_url: str,
    message_content: str,
    lead_name: Optional[str] = None
) -> None:
    """Emit LINKEDIN_INBOUND_MESSAGE_RECEIVED event."""
    event = LinkedInInboundMessageReceivedEvent(
        event_id=event_id,
        client_id=client_id,
        thread_id=thread_id,
        message_id=message_id,
        unipile_account_id=unipile_account_id,
        lead_linkedin_url=lead_linkedin_url,
        lead_name=lead_name,
        message_content=message_content
    )
    emitter.emit(event)


def emit_thread_updated(
    emitter: EventEmitter,
    event_id: str,
    client_id: str,
    thread_id: str,
    update_type: str,
    new_value: str,
    previous_value: Optional[str] = None
) -> None:
    """Emit LINKEDIN_THREAD_UPDATED event."""
    event = LinkedInThreadUpdatedEvent(
        event_id=event_id,
        client_id=client_id,
        thread_id=thread_id,
        update_type=update_type,
        previous_value=previous_value,
        new_value=new_value
    )
    emitter.emit(event)


def emit_draft_ready(
    emitter: EventEmitter,
    event_id: str,
    client_id: str,
    thread_id: str,
    message_id: str,
    draft_ids: List[str],
    intent_responded_to: str,
    highest_confidence: float,
    requires_human_review: bool = True
) -> None:
    """Emit AI_DRAFT_READY event."""
    event = AIDraftReadyEvent(
        event_id=event_id,
        client_id=client_id,
        thread_id=thread_id,
        message_id=message_id,
        draft_ids=draft_ids,
        intent_responded_to=intent_responded_to,
        highest_confidence=highest_confidence,
        requires_human_review=requires_human_review
    )
    emitter.emit(event)


def emit_lead_classified(
    emitter: EventEmitter,
    event_id: str,
    client_id: str,
    lead_id: str,
    thread_id: str,
    linkedin_url: str,
    classification: str,
    confidence: float,
    pain_points: List[str]
) -> None:
    """Emit LEAD_CLASSIFIED event."""
    event = LeadClassifiedEvent(
        event_id=event_id,
        client_id=client_id,
        lead_id=lead_id,
        thread_id=thread_id,
        linkedin_url=linkedin_url,
        classification=classification,
        confidence=confidence,
        pain_points=pain_points
    )
    emitter.emit(event)


def emit_crm_upsert_completed(
    emitter: EventEmitter,
    event_id: str,
    client_id: str,
    lead_id: str,
    crm_id: str,
    crm_system: str,
    action: str
) -> None:
    """Emit CRM_UPSERT_COMPLETED event."""
    event = CRMUpsertCompletedEvent(
        event_id=event_id,
        client_id=client_id,
        lead_id=lead_id,
        crm_id=crm_id,
        crm_system=crm_system,
        action=action
    )
    emitter.emit(event)
